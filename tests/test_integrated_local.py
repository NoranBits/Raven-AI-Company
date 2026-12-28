"""One local G6 walk-through using the real pipeline and a deliberately fake G2 port."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from raven_core.records import ReadScope, build_record, verify_packet
from raven_knowledge.inventory import ReadRefused
from raven_memory.operations import import_bootstrap
from raven_memory.surreal_port import StaleVersion
from raven_runtime import integrated
from raven_runtime.integrated import run_local_integrated_acceptance


class InMemoryPort:
    """A deterministic test double; it is not evidence for SurrealDB transactions."""

    def __init__(self):
        self.versions = {}
        self.heads = {}
        self.requests = {}

    def _key(self, packet):
        return packet["logical_id"], packet["revision"], packet["workspace"]

    def head_version(self, logical_id, revision, workspace):
        return self.heads.get((logical_id, revision, workspace))

    def request_receipt(self, request_id):
        return self.requests.get(request_id)

    def commit(self, packet, expected_version=None, request_id=None, scope=None):
        record = verify_packet(packet).to_json()
        if scope is not None and (record["project"], record["workspace"], record["revision"]) != (
                scope.project, scope.workspace, scope.revision):
            raise ValueError("scope denied")
        if request_id in self.requests:
            prior = self.requests[request_id]
            if prior["version_id"] != record["version_id"]:
                raise ValueError("request ID reused")
            return {**prior, "replayed": True}
        key = self._key(record)
        current = self.heads.get(key)
        if current != expected_version:
            raise StaleVersion("test-double compare-and-swap mismatch")
        receipt = {"request_id": request_id, "logical_id": record["logical_id"],
                   "version_id": record["version_id"], "replayed": False}
        self.versions[record["version_id"]] = record
        self.heads[key] = record["version_id"]
        self.requests[request_id] = {key: value for key, value in receipt.items() if key != "replayed"}
        return receipt

    def current_records(self, scope, *, limit=1000):
        current = [self.versions[version_id] for (logical_id, revision, workspace), version_id in self.heads.items()
                   if (revision, workspace) == (scope.revision, scope.workspace)
                   and self.versions[version_id]["project"] == scope.project]
        return current[:limit]


class IntegratedLocalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="raven-g6-local-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root, self.runs = self.base / "project", self.base / "runs"
        (self.root / ".raven").mkdir(parents=True)
        (self.root / "src").mkdir()
        manifest = {
            "schema_version": 1, "project_id": "g6-local-fixture", "raven_module_path": ".raven",
            "source_roots": ["src"], "ignore": [], "technology": "python", "adapter_hints": [],
            "memory_backend": "surrealdb", "capabilities": ["read_source"],
            "budget": {"llm_tokens": None, "model_calls": None}, "activation": "OWNER_REQUEST_ONLY",
        }
        (self.root / ".raven" / "project.json").write_text(json.dumps(manifest), encoding="utf-8")
        (self.root / "src" / "app.py").write_text(
            "from .helper import calculate_rate\n\ndef total(cost):\n    return calculate_rate(cost)\n",
            encoding="utf-8")
        (self.root / "src" / "helper.py").write_text(
            "def calculate_rate(cost):\n    return cost * 7\n", encoding="utf-8")
        self.port = InMemoryPort()

    def test_scoped_source_to_citation_to_synthetic_outcome_and_block(self):
        completed = run_local_integrated_acceptance(
            self.root, task_id="fixture-task", query="calculate_rate", memory_port=self.port,
            run_id="g6-success", runs=self.runs)

        self.assertEqual(completed["ingest"]["preflight"]["pseudo_atlas"], "READY")
        self.assertEqual(completed["ingest"]["import"]["conflicts"], [])
        self.assertEqual(completed["retrieval"]["status"], "EVIDENCE_FOUND")
        self.assertGreater(completed["retrieval"]["verified_hit_count"], 0)
        self.assertEqual(completed["work_outcome"]["status"], "SIMULATED_COMPLETED")
        self.assertEqual(completed["cost"]["actual"]["status"], "UNKNOWN")
        self.assertEqual(completed["cost"]["estimate"]["status"], "ESTIMATED")
        self.assertEqual(completed["cost"]["projection_status"], "PROJECTED")
        self.assertEqual(completed["cost"]["eligible_count"], 1)
        self.assertEqual(completed["cost"]["provider_billing"], "NOT_OBSERVED")
        self.assertEqual(completed["cost"]["host_budget_enforcement"], "NOT_TESTED")
        self.assertEqual(completed["continuation"]["status"], "VERIFIED")
        self.assertTrue(all(len(value) == 64 for value in completed["artifacts"].values()))
        checkpoint = self.port.versions[completed["continuation"]["version_id"]]
        self.assertEqual(checkpoint["payload"]["work_outcome"]["status"], "SIMULATED_COMPLETED")

        blocked = run_local_integrated_acceptance(
            self.root, task_id="fixture-task-no-evidence", query="missing_symbol", memory_port=self.port,
            run_id="g6-no-evidence", runs=self.runs)

        self.assertEqual(blocked["retrieval"]["status"], "UNKNOWN")
        self.assertEqual(blocked["retrieval"]["verified_hit_count"], 0)
        self.assertEqual(blocked["work_outcome"]["status"], "BLOCKED")
        self.assertEqual(blocked["work_outcome"]["reason"], "NO_VERIFIED_SOURCE_CITATION")
        self.assertEqual(blocked["continuation"]["status"], "UNKNOWN")
        if os.environ.get("RAVEN_G6_EVIDENCE") == "1":
            print("G6_LOCAL_EVIDENCE=" + json.dumps({
                "success": {"scope": completed["scope"], "outcome": completed["work_outcome"],
                            "retrieval_status": completed["retrieval"]["status"],
                            "continuation_version_id": completed["continuation"]["version_id"],
                            "artifacts": completed["artifacts"], "measurements": completed["measurements"],
                            "cost": completed["cost"]},
                "blocked": {"scope": blocked["scope"], "outcome": blocked["work_outcome"],
                            "retrieval_status": blocked["retrieval"]["status"],
                            "continuation_version_id": blocked["continuation"]["version_id"],
                            "artifacts": blocked["artifacts"], "measurements": blocked["measurements"]},
            }, sort_keys=True, separators=(",", ":")))

    def test_scoped_import_prevalidates_the_complete_batch(self):
        scope = ReadScope("local-project", "local", "rev-1")
        def packet(project, anchor):
            return build_record(project=project, workspace="local", kind="EVENT", anchor=anchor,
                                revision="rev-1", adapter="fixture", extractor_version="1",
                                status="OBSERVED", payload={"text": anchor}).to_json()

        port = InMemoryPort()
        with self.assertRaisesRegex(ValueError, "outside the supplied read scope"):
            import_bootstrap(port, "scope-test", [packet(scope.project, "inside"),
                                                    packet("foreign-project", "outside")], scope=scope)
        self.assertEqual(port.versions, {})
        self.assertEqual(port.requests, {})

    def test_scoped_duplicate_version_or_logical_identity_denied_before_writes(self):
        scope = ReadScope("local-project", "local", "rev-1")
        def packet(text):
            return build_record(project=scope.project, workspace=scope.workspace, kind="EVENT",
                                anchor="same-anchor", revision=scope.revision, adapter="fixture",
                                extractor_version="1", status="OBSERVED", payload={"text": text}).to_json()
        first, changed = packet("first"), packet("changed")
        self.assertEqual(first["logical_id"], changed["logical_id"])
        self.assertNotEqual(first["version_id"], changed["version_id"])
        for pairs in ([first, first], [first, changed]):
            port = InMemoryPort()
            with self.assertRaisesRegex(ValueError, "duplicate scoped identities"):
                import_bootstrap(port, "scope-duplicates", pairs, scope=scope)
            self.assertEqual((port.versions, port.heads, port.requests), ({}, {}, {}))

    def test_legacy_unscoped_import_and_replay_stays_compatible(self):
        class LegacyPort(InMemoryPort):
            def commit(self, packet, expected_version=None, request_id=None):
                return super().commit(packet, expected_version=expected_version, request_id=request_id)
        packet = build_record(project="legacy", workspace="local", kind="EVENT", anchor="a",
                              revision="r1", adapter="fixture", extractor_version="1",
                              status="OBSERVED", payload={"text": "legacy"}).to_json()
        port = LegacyPort()
        self.assertEqual(import_bootstrap(port, "legacy", [packet]),
                         {"imported": 1, "replayed": 0, "conflicts": []})
        self.assertEqual(import_bootstrap(port, "legacy", [packet]),
                         {"imported": 0, "replayed": 1, "conflicts": []})
        self.assertEqual((len(port.versions), len(port.heads), len(port.requests)), (1, 1, 1))

    def test_post_load_record_artifact_change_blocks_before_source_import(self):
        original_load = integrated.flow.load
        def change_after_validation(run_id, *, runs):
            result = original_load(run_id, runs=runs)
            path = Path(runs) / run_id / "knowledge" / "records.jsonl"
            path.write_bytes(path.read_bytes() + b" ")
            return result

        with patch.object(integrated.flow, "load", side_effect=change_after_validation):
            result = run_local_integrated_acceptance(
                self.root, task_id="tamper", query="calculate_rate", memory_port=self.port,
                run_id="g6-tampered-records", runs=self.runs)
        self.assertEqual(result["ingest"]["import"]["status"], "BLOCKED")
        self.assertEqual(result["work_outcome"]["status"], "BLOCKED")
        self.assertEqual(result["work_outcome"]["reason"], "MEMORY_IMPORT_NOT_VERIFIED")
        self.assertEqual(result["retrieval"]["status"], "UNKNOWN")
        source_records = [r for r in self.port.versions.values() if r["kind"] != "EVENT"]
        self.assertEqual(source_records, [])

    def test_atlas_unavailable_blocks_simulated_success(self):
        with patch("raven_knowledge.flow.load_atlas", return_value=None):
            result = run_local_integrated_acceptance(
                self.root, task_id="no-atlas", query="calculate_rate", memory_port=self.port,
                run_id="g6-no-atlas", runs=self.runs)
        self.assertNotEqual(result["ingest"]["preflight"]["pseudo_atlas"], "READY")
        self.assertEqual(result["work_outcome"], {"status": "BLOCKED", "reason": "ATLAS_NOT_READY"})
        self.assertEqual(result["continuation"]["status"], "UNKNOWN")

    def test_missing_unknown_or_empty_estimate_blocks_simulated_success(self):
        bad_projections = (
            {"status": "UNKNOWN", "eligible_count": 0, "unknown_count": 1, "records": []},
            {"status": "PROJECTED", "eligible_count": 0, "unknown_count": 0, "records": []},
            {"status": "PROJECTED", "eligible_count": 1, "unknown_count": 0,
             "records": [{"status": "UNKNOWN", "source_record_id": "other"}]},
        )
        for n, projection in enumerate(bad_projections):
            with self.subTest(projection=projection), patch.object(
                    integrated, "project_budget_estimates", return_value=projection):
                result = run_local_integrated_acceptance(
                    self.root, task_id=f"no-estimate-{n}", query="calculate_rate", memory_port=self.port,
                    run_id=f"g6-no-estimate-{n}", runs=self.runs)
                self.assertEqual(result["work_outcome"], {"status": "BLOCKED",
                                                           "reason": "COST_ESTIMATE_UNKNOWN"})
                self.assertEqual(result["continuation"]["status"], "UNKNOWN")

    def test_changed_source_is_reported_as_blocked_unknown(self):
        original_read = integrated.ProjectReader.read
        calls = 0
        def refuse_after_ingest(reader, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls > 2:
                raise ReadRefused("HASH_MISMATCH")
            return original_read(reader, *args, **kwargs)

        with patch.object(integrated.ProjectReader, "read", refuse_after_ingest):
            result = run_local_integrated_acceptance(
                self.root, task_id="changed-source", query="calculate_rate", memory_port=self.port,
                run_id="g6-changed-source", runs=self.runs)
        self.assertEqual(result["source_reads"]["status"], "BLOCKED")
        self.assertTrue(result["source_reads"]["refusals"])
        self.assertEqual(result["retrieval"]["status"], "UNKNOWN")
        self.assertEqual(result["work_outcome"], {"status": "BLOCKED", "reason": "SOURCE_READ_REFUSED"})
        self.assertEqual(result["continuation"]["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
