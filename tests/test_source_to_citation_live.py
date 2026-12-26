"""One synthetic source-to-durable-citation acceptance path over loopback SurrealDB."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
import uuid

from raven_core.records import ReadScope
from raven_knowledge import flow
from raven_memory.operations import export_snapshot, import_bootstrap, restore_snapshot

LIVE = all(os.environ.get(key) for key in (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS", "RAVEN_SURREAL_DB"))
try:
    from raven_memory.retrieval import DurableRetriever
    from raven_memory.surreal_port import SurrealMemoryPort
except ImportError:
    DurableRetriever = None
    SurrealMemoryPort = None


@unittest.skipUnless(LIVE and DurableRetriever is not None, "BLOCKED: isolated loopback SurrealDB required")
class SourceToCitationLiveTests(unittest.TestCase):
    def setUp(self):
        self.namespace = os.environ.get("RAVEN_SURREAL_NS", "raven_g2")
        self.database = os.environ["RAVEN_SURREAL_DB"] + "_src_" + uuid.uuid4().hex[:8]
        self.restore_database = self.database + "_restore"
        self.port = self.open(self.database)
        self.restore_port = None

    def open(self, database):
        return SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], self.namespace, database,
                                 os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])

    def tearDown(self):
        for port, database in ((self.restore_port, self.restore_database), (self.port, self.database)):
            if port is not None:
                try:
                    port.db.query(f"REMOVE DATABASE {database}").execute()
                finally:
                    port.close()

    def count(self, port, table, version_id):
        rows = port._rows(f"SELECT count() AS n FROM {table} WHERE version_id = $v GROUP ALL", {"v": version_id})
        return rows[0]["n"] if rows else 0

    def test_pseudo_atlas_import_restore_and_verified_citations(self):
        app_bytes = b"from .helper import calculate_rate\n\ndef total(cost):\n    return calculate_rate(cost)\n"
        helper_bytes = b"def calculate_rate(cost):\n    return cost * 7\n"
        fixture_files = {"pkg/app.py": app_bytes, "pkg/helper.py": helper_bytes}
        manifest = {
            "schema_version": 1, "project_id": "source-to-citation-fixture",
            "raven_module_path": ".raven", "source_roots": ["pkg"], "ignore": [],
            "technology": "python", "adapter_hints": [], "memory_backend": "surrealdb",
            "capabilities": ["read_source"], "budget": {"llm_tokens": None, "model_calls": None},
            "activation": "OWNER_REQUEST_ONLY",
        }
        with tempfile.TemporaryDirectory(prefix="raven-source-citation-") as temporary:
            root = Path(temporary) / "project"
            runs = Path(temporary) / "runs"
            for path, content in fixture_files.items():
                target = root / Path(*path.split("/"))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)

            ingested = flow.ingest(manifest, root, run_id="source-citation", runs=runs)
            self.assertEqual(ingested["preflight"]["pseudo_atlas"], "READY")
            summary, local = flow.load("source-citation", runs=runs)
            self.assertEqual(summary["workspace"], "local")
            self.assertEqual(local.scope.workspace, "local")
            self.assertEqual(local.scope.project, manifest["project_id"])
            records_path = runs / "source-citation" / "knowledge" / "records.jsonl"
            records = [json.loads(line) for line in records_path.read_text(encoding="utf-8").splitlines()]
            self.assertTrue(records)
            self.assertTrue(all(packet["workspace"] == "local" for packet in records))
            app = next(packet for packet in records if packet.get("path") == "pkg/app.py")
            helper_file = next(packet for packet in records if packet.get("path") == "pkg/helper.py")
            helper_symbol = next(packet for packet in records if packet.get("kind") == "SYMBOL"
                                 and packet.get("source", {}).get("path") == "pkg/helper.py"
                                 and packet.get("source", {}).get("symbol") == "calculate_rate")
            self.assertEqual(app["relations"], [{
                "type": "IMPORTS", "target_logical_id": helper_file["logical_id"], "status": "OBSERVED",
                "evidence": [f"pkg/app.py@{sha256(app_bytes).hexdigest()}"]}])

            repeated = flow.ingest(manifest, root, run_id="source-citation-repeat", runs=runs)
            self.assertEqual(repeated["preflight"]["pseudo_atlas"], "READY")
            repeated_records = [json.loads(line) for line in
                                (runs / "source-citation-repeat" / "knowledge" / "records.jsonl")
                                .read_text(encoding="utf-8").splitlines()]
            self.assertEqual([p["version_id"] for p in records], [p["version_id"] for p in repeated_records])
            scope = ReadScope(summary["project_id"], summary["workspace"], summary["revision"])
            batch_id = "source-citation-batch-v1"
            first = import_bootstrap(self.port, batch_id, records)
            replay = import_bootstrap(self.port, batch_id, records)
            self.assertEqual(first, {"imported": len(records), "replayed": 0, "conflicts": []})
            self.assertEqual(replay, {"imported": 0, "replayed": len(records), "conflicts": []})
            for packet in records:
                self.assertEqual(self.count(self.port, "record_version", packet["version_id"]), 1)
                self.assertEqual(self.count(self.port, "request", packet["version_id"]), 1)
                self.assertEqual(self.count(self.port, "outbox", packet["version_id"]), 1)
                request_id = f"bootstrap:{batch_id}:{packet['version_id']}"
                self.assertEqual(self.port.request_receipt(request_id)["version_id"], packet["version_id"])

            source_bytes = {path: value for path, value in fixture_files.items()}
            before_retriever = DurableRetriever(self.port, scope, source_bytes=source_bytes)
            before = before_retriever.search("calculate_rate", routes=["exact"])
            before_hit = next(hit for hit in before["hits"] if hit["version_id"] == helper_symbol["version_id"])
            before_ref = before_hit["citation"]["related_sources"][0]
            self.assertEqual(before_ref["version_id"], helper_symbol["version_id"])
            self.assertEqual(before_ref["path"], "pkg/helper.py")
            self.assertEqual(before_ref["verification"]["status"], "VERIFIED")
            self.assertEqual(before_ref["content_sha256"], sha256(helper_bytes).hexdigest())
            helper_lines = helper_bytes.splitlines()
            self.assertEqual(helper_lines[before_ref["start_line"] - 1:before_ref["end_line"]],
                             [b"def calculate_rate(cost):", b"    return cost * 7"])

            snapshot = export_snapshot(self.port)
            self.port.close()
            self.port = self.open(self.database)
            self.assertEqual(export_snapshot(self.port)["manifest"], snapshot["manifest"])
            reopened = DurableRetriever(self.port, scope, source_bytes=source_bytes).search(
                "calculate_rate", routes=["exact"])
            reopened_hit = next(hit for hit in reopened["hits"]
                                if hit["version_id"] == helper_symbol["version_id"])
            self.assertEqual(reopened_hit["citation"], before_hit["citation"])
            self.restore_port = self.open(self.restore_database)
            restore_snapshot(self.restore_port, snapshot)
            restored = export_snapshot(self.restore_port)
            self.assertEqual(restored["manifest"], snapshot["manifest"])
            after_retriever = DurableRetriever(self.restore_port, scope, source_bytes=source_bytes)
            after = after_retriever.search("calculate_rate", routes=["exact"])
            after_hit = next(hit for hit in after["hits"] if hit["version_id"] == helper_symbol["version_id"])
            self.assertEqual(after_hit["citation"], before_hit["citation"])

            denied = DurableRetriever(self.restore_port, ReadScope("foreign-project", scope.workspace, scope.revision),
                                      source_bytes=source_bytes).search("calculate_rate", routes=["exact"])
            stale = DurableRetriever(self.restore_port, ReadScope(scope.project, scope.workspace, "stale-revision"),
                                     source_bytes=source_bytes).search("calculate_rate", routes=["exact"])
            self.assertEqual((denied["answer_status"], denied["hits"]), ("UNKNOWN", []))
            self.assertEqual((stale["answer_status"], stale["hits"]), ("UNKNOWN", []))

            changed_helper = helper_bytes.replace(b"calculate_rate", b"calculate_cost", 1)
            wrong_bytes = {**source_bytes, "pkg/helper.py": changed_helper}
            wrong = DurableRetriever(self.restore_port, scope, source_bytes=wrong_bytes).search(
                "calculate_rate", routes=["exact"])
            self.assertEqual((wrong["answer_status"], wrong["hits"]), ("UNKNOWN", []))
            rejected = next(row for row in wrong["rejected_citations"]
                            if row["version_id"] == helper_symbol["version_id"])
            self.assertEqual(rejected["related_sources"][0]["verification"]["status"], "HASH_MISMATCH")
            self.assertFalse(rejected["related_sources"][0]["verification"]["hash_match"])
            citation_hash = sha256(json.dumps(after_hit["citation"], sort_keys=True,
                                              separators=(",", ":")).encode("utf-8")).hexdigest()
            print("SOURCE_TO_CITATION_EVIDENCE=" + json.dumps({
                "scope": {"project": scope.project, "workspace": scope.workspace, "revision": scope.revision},
                "record_count": len(records), "batch_id": batch_id,
                "app_version_id": app["version_id"], "helper_version_id": helper_symbol["version_id"],
                "helper_logical_id": helper_symbol["logical_id"],
                "source_path": before_ref["path"], "source_sha256": before_ref["content_sha256"],
                "span": [before_ref["start_line"], before_ref["end_line"]],
                "snapshot_manifest": snapshot["manifest"], "restored_manifest": restored["manifest"],
                "verified_citation_sha256": citation_hash,
                "wrong_bytes_status": rejected["related_sources"][0]["verification"]["status"],
            }, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    unittest.main()
