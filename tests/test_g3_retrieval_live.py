"""Database-backed G3 route evaluation over the frozen synthetic fixture."""
from __future__ import annotations

import os
from copy import deepcopy
from hashlib import sha256
import unittest
import uuid

from raven_core.records import ReadScope, Source, build_record
from tests.g3_retrieval_fixture import MANIFEST, PROJECT, REVISION, WORKSPACE, build_packets, fixture_revision

LIVE = all(os.environ.get(k) for k in (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
try:
    from raven_memory.retrieval import ALL_ROUTES, DurableRetriever, persist_comparison
    from raven_memory.surreal_port import StaleVersion, SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False


if SDK_OK:
    class OfflineHeadPort:
        """Deterministic head and record fixture; source bytes are supplied separately."""

        def __init__(self, packets, heads=None, freshness_error=False):
            self.packets = list(packets)
            self.heads = heads or {packet["logical_id"]: packet["version_id"] for packet in packets}
            self.freshness_error = freshness_error

        def current_records(self, scope, *, limit=1000):
            return self.packets[:limit]

        def head_version(self, logical_id, revision, workspace):
            if self.freshness_error:
                raise ConnectionError("injected head freshness failure")
            return self.heads.get(logical_id)


    class DurableRetrieverOfflineTests(unittest.TestCase):
        raw_source = b"intro line\nneedle rule evidence\nclosing line\n"

        @classmethod
        def packet(cls, *, project="retrieval-offline", revision="r1", source_hash=None,
                   start_line=2, end_line=2):
            source_hash = source_hash or sha256(cls.raw_source).hexdigest()
            return build_record(
                project=project, workspace="local", kind="SYMBOL", anchor="rule_anchor", revision=revision,
                adapter="offline-fixture", extractor_version="1", payload={"text": "needle rule evidence"},
                status="OBSERVED", source=Source("docs/rule.md", source_hash, "rule", start_line, end_line),
            ).to_json()

        def test_same_revision_freshness_suppresses_stale_and_unavailable_heads_return_unknown(self):
            packet = self.packet()
            scope = ReadScope("retrieval-offline", "local", "r1")

            stale_port = OfflineHeadPort([packet], heads={packet["logical_id"]: "newer-version"})
            stale = DurableRetriever(stale_port, scope).search("needle rule evidence", routes=["lexical"])
            self.assertEqual(stale["hits"], [])
            self.assertEqual(stale["answer_status"], "UNKNOWN")

            unavailable = DurableRetriever(OfflineHeadPort([packet], freshness_error=True), scope).search(
                "needle rule evidence", routes=["lexical"])
            self.assertEqual(unavailable["hits"], [])
            self.assertEqual(unavailable["answer_status"], "UNKNOWN")

            current = DurableRetriever(OfflineHeadPort([packet]), scope).search(
                "needle rule evidence", routes=["lexical"])
            self.assertEqual([hit["version_id"] for hit in current["hits"]], [packet["version_id"]])

        def test_foreign_records_are_filtered_and_source_hash_span_are_verified_separately(self):
            foreign = self.packet(project="other-project")
            scope = ReadScope("retrieval-offline", "local", "r1")
            denied = DurableRetriever(OfflineHeadPort([foreign]), scope).search(
                "needle rule evidence", routes=["lexical"])
            self.assertEqual(denied["hits"], [])
            self.assertEqual(denied["answer_status"], "UNKNOWN")

            packet = self.packet()
            fixed_bytes = {"docs/rule.md": self.raw_source}
            checked = DurableRetriever(OfflineHeadPort([packet]), scope, source_bytes=fixed_bytes)
            verified = checked.search("needle rule evidence", routes=["lexical"])
            self.assertEqual(verified["hits"][0]["citation"]["verification"]["status"], "VERIFIED")
            report = checked.compare("needle rule evidence", [packet["version_id"]])
            metrics = report["routes"]["lexical"]
            self.assertEqual(metrics["citation_presence"], 1.0)
            self.assertEqual(metrics["citation_verification_coverage"], 1.0)
            self.assertEqual(metrics["citation_exact_accuracy"], 1.0)

            unverified = DurableRetriever(OfflineHeadPort([packet]), scope).compare(
                "needle rule evidence", [packet["version_id"]])["routes"]["lexical"]
            self.assertEqual(unverified["citation_presence"], 1.0)
            self.assertEqual(unverified["citation_accuracy"], 1.0)  # legacy presence alias
            self.assertEqual(unverified["citation_verification_coverage"], 0.0)
            self.assertIsNone(unverified["citation_exact_accuracy"])

            wrong_hash = self.packet(source_hash="0" * 64)
            bad_hash_result = DurableRetriever(OfflineHeadPort([wrong_hash]), scope,
                                               source_bytes=fixed_bytes).search(
                "needle rule evidence", routes=["lexical"])
            self.assertEqual(bad_hash_result["hits"], [])
            self.assertEqual(bad_hash_result["answer_status"], "UNKNOWN")
            bad_hash_report = DurableRetriever(OfflineHeadPort([wrong_hash]), scope,
                                               source_bytes=fixed_bytes).compare(
                "needle rule evidence", [wrong_hash["version_id"]])
            bad_hash_metrics = bad_hash_report["routes"]["lexical"]
            self.assertEqual(bad_hash_metrics["citation_presence"], 1.0)
            self.assertEqual(bad_hash_metrics["citation_verification_coverage"], 1.0)
            self.assertEqual(bad_hash_metrics["citation_exact_accuracy"], 0.0)

            wrong_span = self.packet(start_line=1, end_line=1)
            bad_span_result = DurableRetriever(OfflineHeadPort([wrong_span]), scope,
                                               source_bytes=fixed_bytes).search(
                "needle rule evidence", routes=["lexical"])
            self.assertEqual(bad_span_result["hits"], [])
            self.assertEqual(bad_span_result["answer_status"], "UNKNOWN")


@unittest.skipUnless(LIVE and SDK_OK, "BLOCKED: loopback SurrealDB and SDK required")
class DurableRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.db_name = os.environ.get("RAVEN_SURREAL_DB", "g2_probe_v2")
        self.workspace = WORKSPACE + "-" + uuid.uuid4().hex[:10]
        self.scope = ReadScope(PROJECT, self.workspace, REVISION)
        self.port = self.open()
        self.packets, self.ids = build_packets(workspace=self.workspace)
        self.commit_fixture()

    def open(self):
        return SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"],
                                 os.environ.get("RAVEN_SURREAL_NS", "raven_g2"), self.db_name,
                                 os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])

    def commit_fixture(self):
        for packet in self.packets:
            self.port.commit(packet, request_id=f"fixture:{packet['version_id']}", scope=self.scope)

    def tearDown(self):
        self.port.close()

    def test_manifest_hashes_and_persisted_exact_lexical_citations(self):
        self.assertEqual(fixture_revision(), REVISION)
        self.assertEqual(set(MANIFEST["files"]), {"src/pricing.py", "docs/billing.md", "settings.json"})
        retriever = DurableRetriever(self.port, self.scope)
        exact = retriever.search("calculate_discount", routes=["exact"])
        self.assertEqual(exact["hits"][0]["version_id"], self.ids["discount_version"])
        self.assertEqual(exact["hits"][0]["citation"]["path"], "src/pricing.py")
        self.assertEqual(exact["hits"][0]["citation"]["start_line"], 7)
        lexical = retriever.search("discounts applied before tax", routes=["lexical"])
        self.assertTrue(any(h["version_id"] == self.ids["guide_version"] for h in lexical["hits"]))
        self.assertTrue(all(h["citation"]["content_sha256"] for h in lexical["hits"]))

    def test_graph_hierarchy_hash_vector_and_hybrid_use_same_database_records(self):
        retriever = DurableRetriever(self.port, self.scope)
        graph = retriever.search("calculate_discount", routes=["graph"])
        self.assertTrue(any(
            h["citation"]["path"] == "docs/billing.md"
            or any(ref["path"] == "docs/billing.md" for ref in h["citation"]["related_sources"])
            for h in graph["hits"]
        ))
        hierarchy = retriever.search("discount subtotal tax", routes=["hierarchy"])
        self.assertTrue(any(h["citation"]["path"] in {"src/pricing.py", "docs/billing.md"}
                            for h in hierarchy["hits"]))
        vector = retriever.search("discount subtotal tax", routes=["vector_nonsemantic"])
        self.assertIn("NON_SEMANTIC", vector["vector"]["model_id"])
        self.assertEqual(vector["vector"]["semantic_status"], "BLOCKED_NO_APPROVED_EMBEDDING_PROVIDER")
        compare = retriever.compare("calculate_discount", [self.ids["discount_version"]])
        self.assertTrue(compare["routes"]["exact"]["accepted"])
        self.assertTrue(compare["routes"]["hybrid"]["hits"])
        self.assertEqual(compare["vector"]["semantic_status"], "BLOCKED_NO_APPROVED_EMBEDDING_PROVIDER")
        graph_compare = retriever.compare("calculate_discount", [self.ids["procedure_version"]])
        self.assertTrue(graph_compare["routes"]["graph"]["accepted"])
        saved = persist_comparison(self.port, self.scope, compare, run_id="g3-run", task_id="route-eval")
        self.assertEqual(saved["quality_outcome"], "PASS")
        reread = self.port.get_version(self.scope, saved["receipt"]["version_id"])
        self.assertEqual(reread["payload"]["fixture_corpus_sha256"], compare["fixture_corpus_sha256"])
        revised = deepcopy(compare)
        revised["routes"]["exact"]["query_ns"] += 1
        advanced = persist_comparison(self.port, self.scope, revised, run_id="g3-run", task_id="route-eval")
        self.assertNotEqual(advanced["receipt"]["version_id"], saved["receipt"]["version_id"])
        self.assertEqual(persist_comparison(
            self.port, self.scope, revised, run_id="g3-run", task_id="route-eval"
        )["receipt"]["version_id"], advanced["receipt"]["version_id"])

    def test_unanswerable_unauthorized_and_stale_revision_return_unknown(self):
        retriever = DurableRetriever(self.port, self.scope)
        no_answer = retriever.search("quantum oscillator calibration")
        self.assertEqual(no_answer["answer_status"], "UNKNOWN")
        self.assertEqual(no_answer["hits"], [])
        other = DurableRetriever(self.port, ReadScope("other-project", self.workspace, REVISION))
        self.assertEqual(other.search("calculate_discount")["hits"], [])
        stale = DurableRetriever(self.port, ReadScope(PROJECT, self.workspace, "g3-fixture-r0"))
        self.assertEqual(stale.search("calculate_discount")["answer_status"], "UNKNOWN")

    def test_superseded_record_is_not_retrieved_but_history_remains_auditable(self):
        old = next(p for p in self.packets if p["version_id"] == self.ids["discount_version"])
        updated = build_record(
            project=PROJECT, workspace=self.workspace, kind="SYMBOL", anchor="calculate_discount",
            revision=REVISION, adapter="g3-frozen-synthetic-fixture", extractor_version="1",
            payload={"text": "Compute cobalt legacy rebate adjustment."},
            status="OBSERVED", source=Source("src/pricing.py", old["source"]["content_sha256"],
                                               "calculate_discount", 7, 9),
            parent_id=old["parent_id"], relations=old["relations"],
        ).to_json()
        self.port.commit(updated, expected_version=old["version_id"],
                         request_id=f"fixture-update:{updated['version_id']}", scope=self.scope)
        latest = DurableRetriever(self.port, self.scope)
        self.assertEqual(latest.search("cobalt legacy rebate", routes=["lexical"])["hits"][0]["version_id"],
                         updated["version_id"])
        self.assertEqual(latest.search("mauve coupon threshold", routes=["lexical"])["hits"], [])
        self.assertEqual([p["version_id"] for p in self.port.search_lexical(self.scope, "Mauve", include_history=True)
                          if p["version_id"] == old["version_id"]], [old["version_id"]])

    def test_reopen_and_replay_do_not_duplicate_fixture_records(self):
        before = len(self.port.current_records(self.scope))
        self.port.close()
        self.port = self.open()
        self.commit_fixture()
        after = len(self.port.current_records(self.scope))
        self.assertEqual(after, before)
        result = DurableRetriever(self.port, self.scope).search("calculate_discount", routes=["exact"])
        self.assertEqual(result["hits"][0]["version_id"], self.ids["discount_version"])
        self.assertEqual(result["model_calls"], 0)
        self.assertEqual(result["provider_cost"], "NOT_APPLICABLE")

    def test_query_and_head_limit_boundaries(self):
        retriever = DurableRetriever(self.port, self.scope)
        with self.assertRaises(ValueError):
            retriever.search("   ")
        with self.assertRaises(ValueError):
            self.port.current_records(self.scope, limit=1)

    def test_progressive_query_stops_before_hash_vector_when_exact_or_lexical_is_sufficient(self):
        retriever = DurableRetriever(self.port, self.scope)
        exact = retriever.search("calculate_discount")
        self.assertEqual(exact["progressive"]["stopped"], "SUFFICIENT")
        self.assertEqual(exact["progressive"]["stages"][0]["routes"], ["exact"])
        self.assertIsNone(retriever.index.vector_build_ns)
        lexical = retriever.search("discounts apply to subtotal before tax")
        self.assertEqual(lexical["progressive"]["stopped"], "SUFFICIENT")
        self.assertNotIn("vector_nonsemantic", lexical["routes"])
        self.assertIsNone(retriever.index.vector_build_ns)
        unknown = retriever.search("quantum oscillator calibration")
        self.assertEqual(unknown["answer_status"], "UNKNOWN")
        self.assertIn("vector_nonsemantic", unknown["progressive"]["stages"][-1]["routes"])
        self.assertIsNotNone(retriever.index.vector_build_ns)


if __name__ == "__main__":
    unittest.main()
