from threading import Barrier, Lock, Thread
import unittest
from raven_core.records import Source, build_record, verify_packet, ReadScope, fuse_ranked

S=Source("source/logic.py","a"*64,"check",3,5)
def make(**kwargs):
    args=dict(project="p",workspace="w",kind="SYMBOL",anchor="check",
              revision="r1",adapter="atlas",extractor_version="1",payload={"returns":True},
              status="OBSERVED",source=S)
    args.update(kwargs)
    return build_record(**args)

class RecordTests(unittest.TestCase):
    def test_identity_and_idempotency(self):
        a=make(); b=make()
        self.assertEqual(a,b)
        self.assertEqual(verify_packet(a.to_json()),a)

    def test_exact_versions_not_semantic_merge(self):
        a=make(); b=make(payload={"returns":False})
        self.assertEqual(a.logical_id,b.logical_id)
        self.assertNotEqual(a.version_id,b.version_id)
        self.assertEqual(len(fuse_ranked({"vector":[a.to_json(),b.to_json()]},ReadScope("p","w","r1"))),2)

    def test_scope_and_revision(self):
        a=make()
        wrong=make(workspace="other")
        stale=make(revision="older")
        self.assertNotEqual(a.logical_id,wrong.logical_id)
        self.assertEqual(a.logical_id,stale.logical_id)
        result=fuse_ranked({"text":[wrong.to_json(),stale.to_json(),a.to_json(),a.to_json()],
                           "graph":[a.to_json()]},ReadScope("p","w","r1"))
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["routes"],["graph","text"])

    def test_tampering_rejected(self):
        p=make().to_json();p["payload"]["returns"]=False
        with self.assertRaises(ValueError):verify_packet(p)

    def test_immutable_payload(self):
        payload={"items":[1]};r=make(payload=payload);payload["items"].append(2)
        p=r.to_json();p["payload"]["items"].append(3)
        self.assertEqual(r.to_json()["payload"]["items"],[1])

    def test_evidence_and_span(self):
        with self.assertRaises(ValueError):make(status="VERIFIED")
        self.assertEqual(make(status="VERIFIED",evidence=["test-1"]).to_json()["status"],"VERIFIED")
        with self.assertRaises(ValueError):make(source=Source("../outside.py","a"*64))
        with self.assertRaises(ValueError):make(source=Source("s.py","bad"))
        with self.assertRaises(ValueError):make(source=Source("s.py","a"*64,start_line=3,end_line=2))

    def test_no_evidence_verified_edge(self):
        with self.assertRaises(ValueError):make(relations=[{"type":"CALLS","target_logical_id":"x","status":"VERIFIED"}])


class InMemoryG2Port:
    """Test double for G2 commit semantics; not a database or canonical store."""
    def __init__(self):
        self.lock=Lock()
        self.versions={}
        self.heads={}
        self.requests={}
        self.outbox=[]

    def commit(self, packet, expected_version=None, request_id=None):
        """Compare-and-set the head; `None` means that no head may exist yet."""
        record=verify_packet(packet)
        key=(record.logical_id,packet["revision"],packet["workspace"])
        version=record.version_id
        with self.lock:
            known=self.requests.get(request_id)
            if known:
                if known["version_id"]!=version:
                    raise ValueError("Request ID was reused with different content")
                return known
            if self.heads.get(key)!=expected_version:
                raise ValueError("Stale expected version")
            receipt={"request_id":request_id,"logical_id":record.logical_id,"version_id":version}
            # The outbox write is the only fallible publication step in this test
            # double; perform it before publishing the version and head.
            self.outbox.append(receipt)
            self.versions[version]=packet
            self.heads[key]=version
            if request_id is not None:
                self.requests[request_id]=receipt
            return receipt


class MemoryPortContract:
    """Commit rules that every G2 port must meet; subclasses supply the port."""
    def setUp(self):
        self.port=self.make_port()
        self.packet=make().to_json()
        self.other=make(payload={"returns":False}).to_json()
        self.key=(self.packet["logical_id"],self.packet["revision"],self.packet["workspace"])

    def test_commit_readback_and_idempotent_retry(self):
        first=self.port.commit(self.packet,request_id="req-1")
        self.assertEqual(first,self.port.commit(self.packet,request_id="req-1"))
        self.assertEqual(self.port.versions[first["version_id"]],self.packet)
        self.assertEqual(len(self.port.outbox),1)

    def test_correct_expected_version_advances_the_head(self):
        first=self.port.commit(self.packet,request_id="req-1")
        second=self.port.commit(self.other,expected_version=first["version_id"],request_id="req-2")
        self.assertEqual(self.port.heads[self.key],second["version_id"])
        self.assertEqual(self.port.versions[first["version_id"]],self.packet)

    def test_stale_or_missing_expected_version_changes_nothing(self):
        first=self.port.commit(self.packet,request_id="req-1")
        for expected in ("not-current",None):
            with self.assertRaises(ValueError):
                self.port.commit(self.other,expected_version=expected,request_id="req-2")
        self.assertEqual(self.port.heads[self.key],first["version_id"])
        self.assertNotIn(self.other["version_id"],self.port.versions)
        self.assertEqual(len(self.port.outbox),1)

    def test_request_id_cannot_carry_other_content(self):
        self.port.commit(self.packet,request_id="req-1")
        with self.assertRaises(ValueError):
            self.port.commit(self.other,request_id="req-1")

    def test_one_of_two_concurrent_writers_wins(self):
        first=self.port.commit(self.packet,request_id="req-1")
        gate,results=Barrier(2),[]
        def write(name):
            packet=make(payload={"writer":name}).to_json()
            gate.wait()
            try:results.append(self.port.commit(packet,expected_version=first["version_id"],request_id=name))
            except ValueError:results.append(None)
        threads=[Thread(target=write,args=(n,)) for n in ("a","b")]
        for thread in threads:thread.start()
        for thread in threads:thread.join()
        won=[r for r in results if r]
        self.assertEqual((len(results),len(won),len(self.port.outbox)),(2,1,2))
        self.assertEqual(self.port.heads[self.key],won[0]["version_id"])

    def test_failed_outbox_does_not_publish_partial_state(self):
        class FailingOutbox(list):
            def append(self, value):
                raise OSError("injected outbox failure")

        self.port.outbox=FailingOutbox()
        with self.assertRaises(OSError):
            self.port.commit(self.packet,request_id="req-failed")
        self.assertEqual((self.port.versions,self.port.heads,self.port.requests,list(self.port.outbox)),
                         ({},{},{},[]))


class InMemoryPortTests(MemoryPortContract,unittest.TestCase):
    """Checks the contract suite and the double; proves nothing about an engine."""
    make_port=InMemoryG2Port


@unittest.skip("BLOCKED: the pinned SurrealDB fork and SDK are not approved or built")
class SurrealEngineTests(MemoryPortContract,unittest.TestCase):
    """Must also cover restart, atomic abort and cutover before G2 can pass."""


if __name__=="__main__":unittest.main()
