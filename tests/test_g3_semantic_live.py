"""Real local MiniLM retrieval against the existing G2 synthetic fixture.

This test is opt-in through local model/G2 environment variables; it never creates a database.
"""
import os
import unittest
from pathlib import Path

from raven_core.records import ReadScope, Source, build_record
from raven_knowledge.index import SentenceTransformerEmbedder
from tests.g3_real_repo_fixture import (
    MANIFEST as REAL_MANIFEST,
    PROJECT as REAL_PROJECT,
    REVISION as REAL_REVISION,
    WORKSPACE as REAL_WORKSPACE,
)
from tests.g3_retrieval_fixture import PROJECT, REVISION, WORKSPACE, build_packets

REQUIRED_ENV = (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_NS", "RAVEN_SURREAL_DB",
    "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS", "RAVEN_SEMANTIC_MODEL_PATH",
)
try:
    from raven_memory.retrieval import DurableRetriever, persist_comparison
    from raven_memory.surreal_port import SurrealMemoryPort
    G2_SDK_OK = True
except ImportError:
    G2_SDK_OK = False


@unittest.skipUnless(
    G2_SDK_OK and all(os.environ.get(key) for key in REQUIRED_ENV),
    "BLOCKED: requires the existing G2 SDK/store credentials and cached model path",
)
class LiveSemanticRetrievalTests(unittest.TestCase):
    semantic_metrics = {}

    @classmethod
    def setUpClass(cls):
        cls.scope = ReadScope(PROJECT, WORKSPACE, REVISION)
        cls.port = SurrealMemoryPort(
            os.environ["RAVEN_SURREAL_URL"],
            os.environ["RAVEN_SURREAL_NS"],
            os.environ["RAVEN_SURREAL_DB"],
            os.environ["RAVEN_SURREAL_USER"],
            os.environ["RAVEN_SURREAL_PASS"],
        )
        cls.embedder = SentenceTransformerEmbedder(os.environ["RAVEN_SEMANTIC_MODEL_PATH"])
        expected_packets, cls.ids = build_packets()
        stored = cls.port.current_records(cls.scope, limit=1000)
        if {p["version_id"] for p in expected_packets} - {p["version_id"] for p in stored}:
            cls.port.close()
            raise unittest.SkipTest("BLOCKED: frozen G3 records are absent from the existing G2 scope")
        cls.retriever = DurableRetriever(cls.port, cls.scope, embedder=cls.embedder)

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "port", None):
            cls.port.close()

    def test_semantic_relevance_scope_citations_and_incremental_refresh(self):
        query = "A price concession is removed from the pre-tax base before the government levy is computed."
        semantic = self.retriever.search(query, routes=["vector_semantic"], limit=8)
        self.assertEqual(semantic["vector"]["semantic_status"], "READY_LOCAL")
        self.assertEqual(semantic["vector"]["dimensions"], 384)
        self.assertIn(SEMANTIC_REVISION, semantic["vector"]["model_id"])
        self.assertEqual(semantic["vector"]["source_revision"], REVISION)
        self.assertTrue(all(
            hit["semantic_similarity"] >= self.embedder.minimum_similarity
            for hit in semantic["hits"]
        ))
        guide = next(hit for hit in semantic["hits"] if hit["version_id"] == self.ids["guide_version"])
        self.assertGreaterEqual(guide["semantic_similarity"], self.embedder.minimum_similarity)
        self.assertEqual(guide["citation"]["path"], "docs/billing.md")

        alternate = self.retriever.search(
            "A rebate reduces the base charge before sales tax is added.",
            routes=["vector_semantic"],
            limit=8,
        )
        relevant_versions = {self.ids["guide_version"], self.ids["discount_version"]}
        self.assertTrue(relevant_versions & {hit["version_id"] for hit in alternate["hits"]})

        documents_before_refresh = self.embedder.documents_embedded
        unchanged = self.retriever.refresh()
        self.assertEqual(unchanged["added_versions"], 0)
        self.assertEqual(unchanged["removed_versions"], 0)
        self.assertEqual(unchanged["reused_embeddings"], len(self.retriever.packets))
        self.assertEqual(self.embedder.documents_embedded, documents_before_refresh)

        unrelated = self.retriever.search(
            "A spacecraft orbits Saturn among distant stars.", routes=["vector_semantic"],
        )
        self.assertEqual(unrelated["answer_status"], "UNKNOWN")
        self.assertEqual(unrelated["hits"], [])

        unauthorized = DurableRetriever(
            self.port, ReadScope("unauthorized-project", WORKSPACE, REVISION), embedder=self.embedder,
        ).search(query, routes=["vector_semantic"])
        stale = DurableRetriever(
            self.port, ReadScope(PROJECT, WORKSPACE, "g3-fixture-r0"), embedder=self.embedder,
        ).search(query, routes=["vector_semantic"])
        self.assertEqual(unauthorized["answer_status"], "UNKNOWN")
        self.assertEqual(unauthorized["hits"], [])
        self.assertEqual(stale["answer_status"], "UNKNOWN")
        self.assertEqual(stale["hits"], [])

        comparison = self.retriever.compare(query, [self.ids["guide_version"]])
        self.assertTrue(comparison["routes"]["vector_semantic"]["accepted"])
        self.assertTrue(comparison["routes"]["hybrid"]["accepted"])
        self.assertTrue(all(hit["citation"]["related_sources"] for hit in comparison["routes"]["hybrid"]["hits"]))
        hashed = DurableRetriever(self.port, self.scope).compare(query, [self.ids["guide_version"]])
        self.assertEqual(hashed["vector"]["semantic_status"], "BLOCKED_NO_APPROVED_EMBEDDING_PROVIDER")
        self.assertIn("vector_nonsemantic", hashed["routes"])
        saved = persist_comparison(
            self.port,
            ReadScope("raven-g3-evaluations", "g3-semantic-local", REVISION),
            comparison,
            run_id="g3-semantic-local",
            task_id="semantic-paraphrase",
        )
        self.assertEqual(saved["quality_outcome"], "PASS")

        old_version = self.ids["discount_version"]
        old_packet = self.retriever.packet_by_version[old_version]
        updated = build_record(
            project=old_packet["project"],
            workspace=old_packet["workspace"],
            kind=old_packet["kind"],
            anchor=old_packet["anchor"],
            revision=old_packet["revision"],
            adapter=old_packet["adapter"],
            extractor_version=old_packet["extractor_version"],
            payload={"text": "A telescope observes an asteroid with adaptive optics."},
            status=old_packet["status"],
            source=Source(
                old_packet["path"],
                old_packet["source"]["content_sha256"],
                old_packet["source"]["symbol"],
                old_packet["source"]["start_line"],
                old_packet["source"]["end_line"],
            ),
            parent_id=old_packet["parent_id"],
            relations=old_packet["relations"],
        ).to_json()
        documents_before = self.embedder.documents_embedded
        refreshed = self.retriever.index.refresh(
            [p for p in self.retriever.packets if p["version_id"] != old_version] + [updated],
        )
        self.assertEqual(self.embedder.documents_embedded - documents_before, 1)
        self.assertNotIn(old_version, refreshed.vectors)
        self.assertIn(updated["version_id"], refreshed.vectors)
        self.assertEqual(refreshed.packets[updated["version_id"]]["revision"], REVISION)
        self.__class__.semantic_metrics.update({
            "model_id": self.embedder.model_id,
            "dimensions": self.embedder.dimensions,
            "device": "cpu",
            "minimum_similarity": self.embedder.minimum_similarity,
            "positive_similarity": guide["semantic_similarity"],
            "positive_citation": guide["citation"]["path"],
            "alternate_paraphrase_supported": True,
            "semantic_route_supported": True,
            "hybrid_route_accepted": comparison["routes"]["hybrid"]["accepted"],
            "hash_vector_semantic_status": hashed["vector"]["semantic_status"],
            "unrelated_status": unrelated["answer_status"],
            "unauthorized_hits": len(unauthorized["hits"]),
            "stale_revision_hits": len(stale["hits"]),
            "evaluation_persisted": saved["quality_outcome"],
            "documents_embedded": self.embedder.documents_embedded,
            "queries_embedded": self.embedder.queries_embedded,
            "embedding_time_ns": self.embedder.embedding_time_ns,
            "incremental_documents_embedded": self.embedder.documents_embedded - documents_before,
        })

    def test_semantic_route_on_existing_raven_source_snapshot(self):
        scope = ReadScope(REAL_PROJECT, REAL_WORKSPACE, REAL_REVISION)
        packets = self.port.current_records(scope, limit=1000)
        self.assertEqual(len(packets), 22)
        self.assertEqual(REAL_MANIFEST["source_revision"], REAL_REVISION)
        expected = next(
            p["version_id"] for p in packets
            if p.get("kind") == "FILE" and p.get("path") == "raven_core/budget.py"
        )
        retriever = DurableRetriever(self.port, scope, embedder=self.embedder)
        query = "How does a worker's unused allowance flow back up after actual charges are settled?"
        report = retriever.compare(query, [expected])
        semantic = report["routes"]["vector_semantic"]
        self.assertTrue(semantic["accepted"], semantic)
        self.assertTrue(all(
            hit["semantic_similarity"] >= self.embedder.minimum_similarity
            for hit in semantic["hits"]
        ))
        self.assertTrue(report["routes"]["hybrid"]["accepted"])
        self.assertEqual(report["vector"]["source_revision"], REAL_REVISION)
        semantic_rank = next(
            rank for rank, hit in enumerate(semantic["hits"], 1) if hit["version_id"] == expected
        )
        semantic_hit = next(hit for hit in semantic["hits"] if hit["version_id"] == expected)
        self.assertTrue(any(
            hit["citation"]["path"] == "raven_core/budget.py"
            or any(ref["path"] == "raven_core/budget.py" for ref in hit["citation"]["related_sources"])
            for hit in semantic["hits"]
        ))
        unknown = retriever.search(
            "How do I teach a whale to play chess?", routes=["vector_semantic"],
        )
        self.assertEqual(unknown["answer_status"], "UNKNOWN")
        self.assertEqual(unknown["hits"], [])
        saved = persist_comparison(
            self.port,
            ReadScope("raven-g3-evaluation", "g3-semantic-real-source-1", REAL_REVISION),
            report,
            run_id="g3-semantic-real-source-1",
            task_id="budget-parent-return-paraphrase",
        )
        self.assertEqual(saved["quality_outcome"], "PASS")
        self.__class__.semantic_metrics.update({
            "real_raven_source_records": len(packets),
            "real_raven_manifest_revision": REAL_REVISION,
            "real_raven_semantic_route_accepted": semantic["accepted"],
            "real_raven_semantic_rank_at_8": semantic_rank,
            "real_raven_semantic_precision_at_8": semantic["precision_at_k"],
            "real_raven_semantic_recall_at_8": semantic["recall_at_k"],
            "real_raven_semantic_query_ns": semantic["query_ns"],
            "real_raven_semantic_expected_similarity": semantic_hit["semantic_similarity"],
            "real_raven_hybrid_route_accepted": report["routes"]["hybrid"]["accepted"],
            "real_raven_unanswerable_status": unknown["answer_status"],
            "real_raven_persisted_evaluation": saved["quality_outcome"],
            "documents_embedded": self.embedder.documents_embedded,
            "queries_embedded": self.embedder.queries_embedded,
            "embedding_time_ns": self.embedder.embedding_time_ns,
        })


SEMANTIC_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"


if __name__ == "__main__":
    unittest.main()
