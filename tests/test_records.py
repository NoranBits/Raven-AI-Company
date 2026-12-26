from threading import Barrier, Lock, Thread
import json
from pathlib import Path
import unittest
from raven_core.records import (
    Source, build_record, encode, export_jsonl, import_jsonl, verify_packet,
    verify_packet_json, ReadScope, fuse_ranked,
)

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

    def test_json_text_import_accepts_canonical_packet_with_scope(self):
        record=make()
        self.assertEqual(verify_packet_json(record.canonical_json,ReadScope("p","w","r1")),record)

    def test_json_text_import_rejects_duplicate_and_noncanonical_json(self):
        canonical=make().canonical_json
        with self.assertRaisesRegex(ValueError,"Duplicate JSON key"):
            verify_packet_json('{"a":1,"a":1}')
        with self.assertRaisesRegex(ValueError,"not canonical"):
            verify_packet_json(" " + canonical)
        packet=make().to_json()
        with self.assertRaisesRegex(ValueError,"not canonical"):
            verify_packet_json(json.dumps(
                dict(reversed(list(packet.items()))),
                ensure_ascii=False,separators=(",",":"),allow_nan=False,
            ))

    def test_json_text_import_rejects_malformed_invalid_and_tampered_packets(self):
        with self.assertRaisesRegex(ValueError,"Malformed"):
            verify_packet_json('{"schema_version":')
        with self.assertRaisesRegex(ValueError,"Invalid JSON constant"):
            verify_packet_json('{"value":NaN}')
        packet=make().to_json()
        packet["schema_version"]=2
        with self.assertRaisesRegex(ValueError,"Invalid or tampered"):
            verify_packet_json(encode(packet))
        packet=make().to_json()
        packet["payload"]["returns"]=False
        with self.assertRaisesRegex(ValueError,"Invalid or tampered"):
            verify_packet_json(encode(packet))

    def test_json_text_import_fails_closed_on_scope_denial(self):
        with self.assertRaisesRegex(ValueError,"outside"):
            verify_packet_json(make().canonical_json,ReadScope("other","w","r1"))

    def test_schema_v1_golden_packet_jsonl_round_trip(self):
        fixture=Path(__file__).parent/"fixtures"/"records"/"schema-v1-golden.json"
        golden=fixture.read_text(encoding="utf-8")
        packet=json.loads(golden)
        self.assertEqual(encode(packet),golden.rstrip("\n"))
        scope=ReadScope("golden-project","fixture","rev-1")
        imported=import_jsonl(export_jsonl([packet]),scope)
        self.assertEqual(len(imported),1)
        self.assertEqual(imported[0].to_json(),packet)
        self.assertEqual(imported[0].version_id,packet["version_id"])

    def test_jsonl_is_deterministic_across_mapping_order(self):
        packet=make().to_json()
        reordered=dict(reversed(list(packet.items())))
        self.assertEqual(export_jsonl([packet]),export_jsonl([reordered]))

    def test_jsonl_batch_is_all_or_nothing_for_invalid_lines(self):
        valid=make().canonical_json
        cases=(
            valid+"\n"+'{"payload":',
            valid+"\n"+'{"schema_version":1,"schema_version":1}',
            valid+"\n"+valid,
        )
        for content in cases:
            with self.subTest(content=content[-40:]):
                with self.assertRaises(ValueError):
                    import_jsonl(content,ReadScope("p","w","r1"))
        with self.assertRaisesRegex(ValueError,"outside"):
            import_jsonl(valid+"\n"+make(workspace="other").canonical_json,
                         ReadScope("p","w","r1"))

    def test_g3_knowledge_records_survive_jsonl_retrieval_with_citations(self):
        from raven_knowledge.index import KnowledgeIndex
        from tests.g3_retrieval_fixture import (
            PROJECT, REVISION, WORKSPACE, build_packets,
        )

        packets, ids=build_packets()
        scope=ReadScope(PROJECT,WORKSPACE,REVISION)
        restored=import_jsonl(export_jsonl(packets),scope)
        restored_packets=[record.to_json() for record in restored]
        index=KnowledgeIndex(restored_packets,scope,build_vectors=False)
        pricing_source=next(
            packet["source"] for packet in packets
            if packet["kind"]=="FILE" and packet["path"]=="src/pricing.py"
        )

        exact=index.search("calculate_discount",routes={"exact"})["hits"]
        exact_packet=index.packets[exact[0]["version_id"]]
        self.assertEqual(exact[0]["version_id"],ids["discount_version"])
        self.assertEqual(exact_packet["project"],PROJECT)
        self.assertEqual(exact_packet["workspace"],WORKSPACE)
        self.assertEqual(exact_packet["revision"],REVISION)
        self.assertEqual(exact_packet["source"]["path"],"src/pricing.py")
        self.assertEqual(exact_packet["source"]["content_sha256"],pricing_source["content_sha256"])
        self.assertEqual(
            (exact_packet["source"]["start_line"],exact_packet["source"]["end_line"]),(7,9),
        )

        lexical=index.search("discounts applied before tax",routes={"lexical"})["hits"]
        guide=next(hit for hit in lexical if hit["version_id"]==ids["guide_version"])
        cited=index.packets[guide["version_id"]]
        self.assertEqual(cited["source"]["path"],"docs/billing.md")
        self.assertTrue(cited["source"]["content_sha256"])
        self.assertEqual((cited["source"]["start_line"],cited["source"]["end_line"]),(1,4))

        foreign=build_record(
            project="foreign-project",workspace=WORKSPACE,kind="DOCUMENTATION",
            anchor="foreign-note",revision=REVISION,adapter="fixture",extractor_version="1",
            payload={"text":"outside scope"},status="OBSERVED",
        ).to_json()
        with self.assertRaisesRegex(ValueError,"outside"):
            import_jsonl(export_jsonl([*packets,foreign]),scope)
        with self.assertRaises(ValueError):
            import_jsonl(export_jsonl(packets)+"{malformed",scope)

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
