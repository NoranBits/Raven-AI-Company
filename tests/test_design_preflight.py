"""Offline cross-contract specimens. No agent, source execution, DB or network.

The adapter below is a test-only mapping; it is not a production import port.
"""
import hashlib
import io
import tokenize
import pathlib
import sys
import os
import unittest
from raven_core.records import Source, build_record, verify_packet, ReadScope, fuse_ranked, digest
from raven_core.capabilities import CapabilityGrant

ROOT = pathlib.Path(__file__).resolve().parents[1]
ATLAS = pathlib.Path(os.environ.get("RAVEN_ATLAS_FIXTURE_ROOT", ROOT / "References/Pseudo-Atlas"))
if (ATLAS / "pseudo_atlas/python_converter.py").is_file():
    sys.path.insert(0, str(ATLAS))
    from pseudo_atlas.python_converter import convert_python
    from pseudo_atlas.linguistic import project_pseudocode
else:
    convert_python = None

def file_specimen(packet, raw, *, project, workspace, revision, path):
    """Proposed G1 mapping in a specimen; exact claim checks precede record build."""
    if (packet.get("schema_version"), packet.get("status"), packet.get("semantic_status")) != (2, "PARSED", "STRUCTURAL_ONLY"):
        raise ValueError("Unsupported or non-parsed Atlas export")
    if (packet.get("project"), packet.get("revision"), packet.get("path")) != (project, revision, path):
        raise ValueError("Atlas source scope mismatch")
    h = hashlib.sha256(raw).hexdigest()
    if h != packet.get("source_sha256"):
        raise ValueError("Atlas source hash mismatch")
    root_id = packet["structure"]["node_id"]
    span = packet["source_map"][root_id]
    lines = raw.decode("utf-8").split("\n")
    for a,b,c,d in packet["source_map"].values():
        if not (1 <= a <= c <= len(lines) and 0 <= b <= len(lines[a-1].encode("utf-8")) and 0 <= d <= len(lines[c-1].encode("utf-8")) and (a < c or b <= d)):
            raise ValueError("Invalid source-map byte span")
    return build_record(project=project,workspace=workspace,revision=revision,kind="FILE",
        anchor=path,adapter="atlas-contract-specimen",extractor_version=packet["parser"],
        source=Source(path,h,start_line=span[0],end_line=span[2]),status="OBSERVED",
        payload={"atlas_provenance":{"logical_id":packet["logical_id"],"version_id":packet["version_id"],
            "root_node_id":root_id,"source_map":packet["source_map"],"mapping_version":packet["mapping_version"],
            "semantic_status":"STRUCTURAL_ONLY"}})

@unittest.skipIf(convert_python is None, "Pinned Pseudo Atlas fixture not materialized; G1 specimen not executed")
class AtlasHandoff(unittest.TestCase):
    path="fixtures/base-languages/f.py"
    def setUp(self):
        self.raw=(ATLAS/self.path).read_bytes()
    def convert(self,raw,revision="r1"):
        return convert_python(raw.decode("utf-8"),self.path,"fixture",revision,raw=raw)
    def record(self,raw,revision="r1",workspace="local"):
        return file_specimen(self.convert(raw,revision),raw,project="fixture",workspace=workspace,revision=revision,path=self.path)
    def test_exact_repeat_and_scope(self):
        a,b=self.record(self.raw),self.record(self.raw)
        self.assertEqual(a,b);self.assertEqual(verify_packet(a.to_json()),a)
        self.assertEqual(fuse_ranked({"exact":[a.to_json(),b.to_json()]},ReadScope("fixture","local","r1"))[0]["version_id"],a.version_id)
        self.assertEqual(fuse_ranked({"exact":[a.to_json()]},ReadScope("fixture","other","r1")),[])
        self.assertEqual(fuse_ranked({"exact":[a.to_json()]},ReadScope("fixture","local","r2")),[])
    def test_line_shift_identity(self):
        a,b=self.record(self.raw),self.record(b"\n"+self.raw,"r2")
        self.assertEqual(a.logical_id,b.logical_id);self.assertNotEqual(a.version_id,b.version_id)
        def provenance(x):return x.to_json()["payload"]["atlas_provenance"]
        self.assertNotEqual(provenance(a)["root_node_id"],provenance(b)["root_node_id"])
        self.assertEqual(b.to_json()["source"]["end_line"],a.to_json()["source"]["end_line"]+1)
    def test_unicode_span_is_byte_not_character(self):
        raw="é = 1; x = é\n".encode();p=self.convert(raw)
        r=file_specimen(p,raw,project="fixture",workspace="local",revision="r1",path=self.path)
        self.assertIn([1,8,1,14],r.to_json()["payload"]["atlas_provenance"]["source_map"].values())
    def test_comment_projection_can_be_linked_to_canonical_record(self):
        raw=b'# WHY: keep bound\nvalue=3\n'
        packet=self.convert(raw)
        projection=project_pseudocode(packet,raw.decode())
        record=file_specimen(packet,raw,project="fixture",workspace="local",revision="r1",path=self.path)
        notes=[e for e in projection["source_order"] if e["kind"]=="COMMENT"]
        self.assertEqual(len(notes),1)
        self.assertEqual(notes[0]["text"]," WHY: keep bound")
        self.assertEqual(notes[0]["source_span"],[1,0,1,17])
        self.assertEqual(projection["record_version_id"],record.to_json()["payload"]["atlas_provenance"]["version_id"])
        self.assertEqual(record.to_json()["source"]["content_sha256"],hashlib.sha256(raw).hexdigest())
        # Test-only provenance match; no database, vector, or production importer.

    def test_wrong_hash_and_not_parsed_block(self):
        p=self.convert(self.raw)
        for bad,raw in ((p,self.raw+b"\n"),(dict(p,status="PARSE_ERROR"),self.raw),(dict(p,revision="wrong"),self.raw)):
            with self.assertRaises(ValueError):
                file_specimen(bad,raw,project="fixture",workspace="local",revision="r1",path=self.path)

class CommentExtractionSpecimen(unittest.TestCase):
    def test_python_comment_tokens_not_strings(self):
        # Isolated standard-library specimen; no production Pseudo Atlas adapter.
        text = '# WHY: preserve original intent\nvalue = "# WHY: decoy"\né = 1  # REF: budget-ledger\n# unmarked author note\n'
        lines = text.splitlines()
        comments = []
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type != tokenize.COMMENT:
                continue
            row, col = token.start
            end_row, end_col = token.end
            # The shared record uses UTF-8 byte columns, unlike tokenize.
            span = (row, len(lines[row-1][:col].encode()), end_row,
                    len(lines[end_row-1][:end_col].encode()))
            comments.append((token.string, span))
        self.assertEqual([x[0] for x in comments],
                         ['# WHY: preserve original intent', '# REF: budget-ledger', '# unmarked author note'])
        self.assertEqual(comments[1][1][1], len('é = 1  '.encode()))
        self.assertNotIn('# WHY: decoy', [x[0] for x in comments])

class MockAgentHostHandoff(unittest.TestCase):
    def test_narrow_scope_and_exact_request_receipt(self):
        parent=CapabilityGrant("root","fixture","local","r1","operator",None,
                               devices=("mock-host",),read_paths=("src",),tools=("inspect",))
        child=parent.narrow(task_id="child",agent_id="mock-agent",devices=("mock-host",),
                            read_paths=("src/sample.py",),tools=("inspect",))
        self.assertTrue(child.allows(device="mock-host",operation="read",target="src/sample.py"))
        self.assertFalse(child.allows(device="mock-host",operation="write",target="src/sample.py"))
        with self.assertRaises(PermissionError):
            child.narrow(task_id="extra",agent_id="mock-agent",read_paths=("outside",))
        request={"mode":"MOCK_AGENT_HOST","grant_id":child.grant_id,"reservation_id":"fixture-reservation",
                 "authority_mandate_id":"fixture-mandate","task_id":"child","attempt_id":"1",
                 "project":"fixture","workspace":"local","revision":"r1","expected":{"result":"sample"}}
        rid=digest(request)
        # Fixed test double response; correlation only, not a signature.
        receipt={"request_id":rid,"mode":"MOCK_AGENT_HOST","result":"sample","usage":None,"evidence_scope":"ISOLATED_CONTRACT_ONLY"}
        self.assertEqual(receipt["request_id"],digest(request))
        self.assertEqual(receipt["result"],request["expected"]["result"])
        self.assertNotEqual(receipt["request_id"],digest(dict(request,revision="r2")))
        self.assertIsNone(receipt["usage"])
        self.assertEqual(receipt["evidence_scope"],"ISOLATED_CONTRACT_ONLY")

if __name__=="__main__":
    unittest.main()
