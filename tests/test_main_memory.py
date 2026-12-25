"""Curated cross-project main memory accepts only reusable, evidence-backed Raven lessons."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from raven_core.records import build_record
from raven_memory.main_memory import (
    MainMemoryStale, PROJECT, REVISION, WORKSPACE, curated_seed, find_reusable,
    quality_metrics_from_report, revalidate_reusable, scope, validate_reusable,
)

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / ".raven" / "runs" / "g3-retrieval-1" / "g3-evaluation.json"


def example_metrics():
    return {
        "positive_cases": [{"case": "exact", "result": "PASS"}],
        "negative_cases": [{"case": "unanswerable", "result": "UNKNOWN"}],
        "boundary_cases": [{"case": "scope", "result": "PASS"}],
        "failure_lessons": [{"title": "Fail closed", "lesson": "Unknown is not supported."}],
        "metrics": {
            "validation_status": "PASS",
            "fixture_scope": "SYNTHETIC_ONLY",
            "model_calls": 0,
            "routes": {"exact": {"accepted_count": 1}},
        },
    }


class MainMemoryPolicyTests(unittest.TestCase):
    def test_curated_seed_is_cross_project_and_source_backed(self):
        packets = curated_seed(ROOT, quality_metrics=example_metrics())
        self.assertEqual(len(packets), 5)
        for packet in packets:
            validated = validate_reusable(packet)
            self.assertEqual(validated["project"], PROJECT)
            self.assertEqual(validated["workspace"], WORKSPACE)
            self.assertEqual(validated["revision"], REVISION)
            self.assertEqual(validated["payload"]["reuse_scope"], "CROSS_PROJECT")
            self.assertTrue(validated["source"]["content_sha256"])

    def test_main_memory_waits_for_positive_negative_boundary_and_measured_success(self):
        for bad in ({}, {**example_metrics(), "negative_cases": []},
                    {**example_metrics(), "metrics": {**example_metrics()["metrics"],
                                                       "validation_status": "PARTIAL"}},
                    {**example_metrics(), "metrics": {**example_metrics()["metrics"],
                                                       "fixture_scope": "LIVE_UNVERIFIED"}}):
            with self.assertRaises(ValueError):
                curated_seed(ROOT, quality_metrics=bad)

    def test_project_specific_payload_is_rejected(self):
        packet = curated_seed(ROOT, quality_metrics=example_metrics())[0]
        packet["payload"]["session_id"] = "not-for-main-memory"
        with self.assertRaisesRegex(ValueError, "session_id"):
            validate_reusable(packet)

    def test_nonportable_kind_and_scope_are_rejected(self):
        packet = build_record(
            project=PROJECT, workspace=WORKSPACE, kind="EVENT", anchor="usage-event",
            revision=REVISION, adapter="fixture", extractor_version="1",
            payload={"reuse_scope": "CROSS_PROJECT", "data_class": "RAVEN_REUSABLE"},
            status="OBSERVED",
        ).to_json()
        with self.assertRaisesRegex(ValueError, "LESSON and PROCEDURE"):
            validate_reusable(packet)
        wrong = dict(curated_seed(ROOT, quality_metrics=example_metrics())[0])
        wrong["project"] = "external-project"
        with self.assertRaisesRegex(ValueError, "outside the curated shared scope"):
            validate_reusable(wrong)

    def test_source_revalidation_detects_changed_contract(self):
        packet = curated_seed(ROOT, quality_metrics=example_metrics())[0]
        source_path = packet["source"]["path"]
        with tempfile.TemporaryDirectory() as temp:
            copied = Path(temp) / Path(*source_path.split("/"))
            copied.parent.mkdir(parents=True)
            copied.write_bytes((ROOT / Path(*source_path.split("/"))).read_bytes())
            self.assertEqual(revalidate_reusable(packet, temp)["version_id"], packet["version_id"])
            copied.write_text("changed contract", encoding="utf-8")
            with self.assertRaises(MainMemoryStale):
                revalidate_reusable(packet, temp)


try:
    from raven_memory.main_memory import publish_curated
    from raven_memory.surreal_port import SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False

LIVE = SDK_OK and REPORT.exists() and all(os.environ.get(k) for k in (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))


@unittest.skipUnless(LIVE, "BLOCKED: needs the loopback server, SDK and a passing G3 report")
class LiveMainMemoryTests(unittest.TestCase):
    def setUp(self):
        namespace = os.environ.get("RAVEN_MAIN_SURREAL_NS", "raven_shared")
        database = os.environ.get("RAVEN_MAIN_SURREAL_DB", "main_memory")
        self.port = SurrealMemoryPort(
            os.environ["RAVEN_SURREAL_URL"], namespace, database,
            os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"],
        )

    def tearDown(self):
        self.port.close()

    def test_only_curated_success_failure_and_metric_lessons_feed_main_memory(self):
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        metrics = quality_metrics_from_report(
            report,
            boundary_cases=report["boundary_cases"],
            failure_lessons=report["quality_metrics"]["failure_lessons"],
        )
        self.assertEqual(metrics["metrics"]["validation_status"], "PASS")
        packets = curated_seed(ROOT, quality_metrics=metrics)
        first = publish_curated(self.port, packets)
        again = publish_curated(self.port, packets)
        self.assertEqual(first["published"] + first["replayed"], 5)
        self.assertEqual(again, {"published": 0, "replayed": 5})
        records = self.port.current_records(scope())
        self.assertEqual(len(records), 5)
        self.assertTrue(all(r["payload"]["reuse_scope"] == "CROSS_PROJECT" for r in records))
        self.assertTrue(all(revalidate_reusable(r, ROOT)["version_id"] == r["version_id"] for r in records))
        self.assertTrue(all("run_id" not in json.dumps(r["payload"]) for r in records))
        self.assertTrue(find_reusable(self.port, "unknown budget dispatch", repo_root=ROOT))
        self.assertTrue(find_reusable(self.port, "graph descendant citation", repo_root=ROOT))


if __name__ == "__main__":
    unittest.main()
