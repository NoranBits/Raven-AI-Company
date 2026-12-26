"""G3 real-repository slice: exact/lexical/graph/hierarchy and curated-main-memory revalidation.

Only manifest-allowlisted, unchanged, tracked Raven files are read. The G2 test database is shared
with isolated G3 workspaces; no second database system, external repo, install or model call is used.
"""
import os
import json
from pathlib import Path
import unittest

from raven_core.records import ReadScope
from raven_knowledge.index import SentenceTransformerEmbedder
from raven_memory.main_memory import find_reusable, revalidate_reusable
from tests.g3_real_repo_fixture import (
    MANIFEST, PROJECT, REVISION, WORKSPACE, ROOT as REAL_ROOT, build_packets, read_file,
)

try:
    from raven_memory.retrieval import DurableRetriever, persist_comparison
    from raven_memory.surreal_port import SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False

LIVE = SDK_OK and all(os.environ.get(k) for k in (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
SCOPE = ReadScope(PROJECT, WORKSPACE, REVISION)
MANIFEST_ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(LIVE, "BLOCKED: loopback SurrealDB required")
class RealRepositoryRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_name = os.environ.get("RAVEN_SURREAL_DB", "builder_maintainer")
        cls.port = SurrealMemoryPort(
            os.environ["RAVEN_SURREAL_URL"], os.environ.get("RAVEN_SURREAL_NS", "raven_internal_dev"),
            cls.db_name, os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])
        cls.packets, cls.ids = build_packets()
        for packet in cls.packets:
            cls.port.commit(packet, request_id=f"real-repo:{packet['version_id']}", scope=SCOPE)

    @classmethod
    def tearDownClass(cls):
        cls.port.close()

    def test_manifest_revision_hashes_and_real_source_citations(self):
        self.assertEqual(MANIFEST["source_revision"], REVISION)
        self.assertEqual(len(MANIFEST["files"]), 8)
        rows = self.port.current_records(SCOPE)
        self.assertEqual(len(rows), len(self.packets))
        retriever = DurableRetriever(self.port, SCOPE)
        self.assertIsNone(retriever.index.vectors)
        result = retriever.search("rate_guard", routes=["exact"])
        self.assertTrue(result["hits"])
        self.assertEqual(result["hits"][0]["citation"]["path"], "raven_core/budget.py")
        self.assertEqual(result["hits"][0]["citation"]["content_sha256"],
                         MANIFEST["files"]["raven_core/budget.py"]["sha256"])
        self.assertEqual(result["model_calls"], 0)
        self.assertIsNone(retriever.index.vector_build_ns)

    def test_real_repo_route_matrix_and_persisted_evaluation(self):
        retriever = DurableRetriever(self.port, SCOPE)
        questions = [
            ("exact-rate-guard", "rate_guard", [self.ids["rate_guard"]], "exact"),
            ("graph-baseline-helper", "baseline snapshots", [self.ids["_apply"]], "graph"),
            ("lexical-usage-bridge", "incremental call records snapshots",
             [self.ids["apply_usage_records"]], "lexical"),
            ("hierarchy-budget-module", "budget reservation settlement parent child",
             [self.ids["file:raven_core/budget.py"]], "hierarchy"),
        ]
        comparisons = []
        evaluation_scope = ReadScope("raven-g3-evaluation", WORKSPACE, REVISION)
        for task_id, query, expected, required_route in questions:
            result = retriever.compare(query, expected)
            self.assertTrue(result["routes"][required_route]["accepted"], task_id)
            receipt = persist_comparison(
                self.port, evaluation_scope, result, run_id="g3-real-raven-evaluation",
                task_id=task_id,
            )
            self.assertEqual(receipt["quality_outcome"], "PASS")
            comparisons.append({
                "task_id": task_id, "query": query, "expected_ids": expected,
                "required_route": required_route,
                "required_route_accepted": result["routes"][required_route]["accepted"],
                "route_metrics": {
                    name: {k: v for k, v in row.items() if k != "hits"}
                    for name, row in result["routes"].items()
                },
                "fixture_fingerprint": result["fixture_corpus_sha256"],
                "semantic_vector_status": result["vector"]["semantic_status"],
            })
        self.assertTrue(all(c["semantic_vector_status"] == "BLOCKED_NO_APPROVED_EMBEDDING_PROVIDER"
                            for c in comparisons))
        report_dir = REAL_ROOT / ".raven" / "runs" / "g3-real-workingtree-1"
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "real-evaluation.json").write_text(
            json.dumps({
                "manifest": MANIFEST,
                "scope": {"project": PROJECT, "workspace": WORKSPACE, "revision": REVISION},
                "record_count": len(self.port.current_records(SCOPE)),
                "index_build_ns": retriever.index_build_ns,
                "comparisons": comparisons,
                "plain_model_baseline": "NOT_RUN_NO_MODEL_CALLS",
                "provider_cost": "NOT_APPLICABLE_FOR_DETERMINISTIC_RETRIEVAL",
                "hardware_metrics": "UNKNOWN",
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def test_semantic_route_on_existing_raven_source_snapshot(self):
        model_path = os.environ.get("RAVEN_SEMANTIC_MODEL_PATH")
        if not model_path:
            self.skipTest("BLOCKED: local semantic model path is unavailable")
        retriever = DurableRetriever(
            self.port, SCOPE, embedder=SentenceTransformerEmbedder(model_path),
        )
        query = "How does a worker's unused allowance flow back up after actual charges are settled?"
        expected = [self.ids["file:raven_core/budget.py"]]
        report = retriever.compare(query, expected)
        semantic = report["routes"]["vector_semantic"]
        self.assertTrue(semantic["accepted"], semantic)
        self.assertTrue(report["routes"]["hybrid"]["accepted"])
        self.assertEqual(report["vector"]["semantic_status"], "READY_LOCAL")
        hit = next(h for h in semantic["hits"] if h["version_id"] == expected[0])
        self.assertEqual(hit["citation"]["path"], "raven_core/budget.py")

        saved = persist_comparison(
            self.port,
            ReadScope("raven-g3-evaluation", WORKSPACE, REVISION),
            report,
            run_id="g3-semantic-real-source-1",
            task_id="budget-parent-return-paraphrase",
        )
        self.assertEqual(saved["quality_outcome"], "PASS")
        result_dir = REAL_ROOT / ".raven" / "runs" / "g3-real-workingtree-1"
        result_dir.mkdir(parents=True, exist_ok=True)
        (result_dir / "semantic-evaluation.json").write_text(
            json.dumps({
                "manifest_revision": MANIFEST["source_revision"],
                "scope": {"project": PROJECT, "workspace": WORKSPACE, "revision": REVISION},
                "query": query,
                "expected_version_ids": expected,
                "semantic_route": {k: v for k, v in semantic.items() if k != "hits"},
                "hybrid_route": {k: v for k, v in report["routes"]["hybrid"].items() if k != "hits"},
                "vector": report["vector"],
                "persisted_evaluation": saved["quality_outcome"],
                "model_calls": 0,
                "provider_cost": "NOT_APPLICABLE_LOCAL_MODEL",
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def test_real_repo_unanswerable_scope_and_stale_revision(self):
        query = "quantum turbine resonance wavelength"
        retriever = DurableRetriever(self.port, SCOPE)
        self.assertEqual(retriever.search(query)["answer_status"], "UNKNOWN")
        other = DurableRetriever(self.port, ReadScope("other-project", WORKSPACE, REVISION))
        self.assertEqual(other.search("rate_guard")["hits"], [])
        stale = DurableRetriever(self.port, ReadScope(PROJECT, WORKSPACE, "not-" + REVISION))
        self.assertEqual(stale.search("rate_guard")["answer_status"], "UNKNOWN")

    def test_new_project_scope_can_revalidate_shared_lesson_without_importing_project_data(self):
        main_namespace = os.environ.get("RAVEN_MAIN_SURREAL_NS", "raven_shared")
        main_database = os.environ.get("RAVEN_MAIN_SURREAL_DB", "main_memory")
        main = SurrealMemoryPort(
            os.environ["RAVEN_SURREAL_URL"], main_namespace, main_database,
            os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])
        try:
            lessons = find_reusable(main, "unknown budget authority", repo_root=MANIFEST_ROOT)
            self.assertTrue(lessons)
            self.assertTrue(all(r["payload"]["reuse_scope"] == "CROSS_PROJECT" for r in lessons))
            checked = revalidate_reusable(lessons[0], MANIFEST_ROOT)
            self.assertEqual(checked["version_id"], lessons[0]["version_id"])
            self.assertNotIn(PROJECT, json.dumps([r["payload"] for r in lessons]))
        finally:
            main.close()


class PlainSourceBaselineTests(unittest.TestCase):
    def test_fixed_questions_find_expected_source_with_allowlisted_keyword_search(self):
        packets, ids = build_packets()
        by_version = {packet["version_id"]: packet for packet in packets}
        questions = [
            ("rate_guard", [ids["rate_guard"]]),
            ("baseline snapshots", [ids["_apply"]]),
            ("incremental call records snapshots", [ids["apply_usage_records"]]),
            ("budget reservation settlement parent child", [ids["file:raven_core/budget.py"]]),
        ]
        outcomes = []
        for query, expected_ids in questions:
            terms = set(query.casefold().split())
            ranked = []
            for path in sorted(MANIFEST["files"]):
                raw, _ = read_file(path)
                text = raw.decode("utf-8").casefold()
                score = sum(text.count(term) for term in terms)
                if score:
                    ranked.append((score, path))
            ranked.sort(key=lambda row: (-row[0], row[1]))
            expected_paths = {by_version[item]["source"]["path"] for item in expected_ids}
            found_paths = {path for _, path in ranked[:8]}
            outcomes.append(bool(expected_paths) and expected_paths <= found_paths)
        self.assertEqual(outcomes, [True, True, True, True])


if __name__ == "__main__":
    unittest.main()
