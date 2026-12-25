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
        self.versions={}
        self.heads={}
        self.requests={}
        self.outbox=[]

    def commit(self, packet, expected_version=None, request_id=None):
        record=verify_packet(packet)
        key=(record.logical_id,packet["revision"],packet["workspace"])
        if request_id in self.requests:
            return self.requests[request_id]
        current=self.heads.get(key)
        if expected_version is not None and current != expected_version:
            raise ValueError("Stale expected version")
        version=record.version_id
        if current is not None and current != version:
            raise ValueError("Concurrent version conflict")
        self.versions[version]=packet
        self.heads[key]=version
        receipt={"request_id":request_id,"logical_id":record.logical_id,"version_id":version}
        self.requests[request_id]=receipt
        self.outbox.append(receipt)
        return receipt


class G2MemoryBoundaryTests(unittest.TestCase):
    def test_commit_readback_and_idempotent_retry(self):
        port=InMemoryG2Port()
        packet=make().to_json()
        first=port.commit(packet,expected_version=None,request_id="req-1")
        replay=port.commit(packet,expected_version=first["version_id"],request_id="req-1")
        self.assertEqual(first,replay)
        self.assertEqual(port.versions[first["version_id"]],packet)
        self.assertEqual(len(port.outbox),1)

    def test_stale_expected_version_rejected(self):
        port=InMemoryG2Port()
        packet=make().to_json()
        first=port.commit(packet,request_id="req-1")
        stale=make(payload={"returns":False}).to_json()
        with self.assertRaises(ValueError):
            port.commit(stale,expected_version="not-current",request_id="req-2")
        self.assertEqual(port.heads[(first["logical_id"],packet["revision"],packet["workspace"])],first["version_id"])

    def test_concurrent_version_conflict_preserves_head(self):
        port=InMemoryG2Port()
        packet=make().to_json()
        first=port.commit(packet,request_id="req-1")
        competing=make(payload={"returns":False}).to_json()
        with self.assertRaises(ValueError):
            port.commit(competing,expected_version=first["version_id"],request_id="req-2")
        self.assertEqual(port.heads[(first["logical_id"],packet["revision"],packet["workspace"])],first["version_id"])
        self.assertEqual(len(port.outbox),1)

    def test_failed_commit_has_no_partial_outbox(self):
        port=InMemoryG2Port()
        packet=make().to_json()
        stale=make(payload={"returns":False}).to_json()
        with self.assertRaises(ValueError):
            port.commit(stale,expected_version="missing",request_id="req-failed")
        self.assertEqual(port.outbox,[])
        self.assertEqual(port.requests,{})

if __name__=="__main__":unittest.main()
