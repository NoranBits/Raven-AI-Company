"""One local G6 walk-through using the real pipeline and a deliberately fake G2 port."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest

from raven_core.records import verify_packet
from raven_memory.surreal_port import StaleVersion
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


if __name__ == "__main__":
    unittest.main()
