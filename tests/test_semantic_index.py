"""Deterministic boundary tests for semantic-index dimensions and refresh behavior.

The test embedder below verifies index mechanics only; model-quality claims require the live
Sentence Transformers tests in test_g3_semantic_live.py.
"""
import unittest
from types import SimpleNamespace

from raven_core.records import ReadScope, build_record
from raven_knowledge.index import KnowledgeIndex, SentenceTransformerEmbedder, sufficient


class DeterministicDenseTestEmbedder:
    semantic = True
    dense = True
    incremental = True
    dimensions = 3
    minimum_similarity = 0.7
    model_id = "test-only-dense-embedder-v1"

    def __init__(self, *, dimensions=None):
        self.output_dimensions = dimensions or self.dimensions
        self.documents_embedded = 0
        self.queries_embedded = 0
        self.embedding_time_ns = 0

    def _vector(self, text):
        slot = 0 if "alpha" in text.lower() else 1
        values = [0.0] * self.output_dimensions
        values[slot] = 1.0
        return dict(enumerate(values))

    def fit(self, texts):
        self.documents_embedded += len(texts)
        return [self._vector(text) for text in texts]

    def embed(self, text):
        self.queries_embedded += 1
        return self._vector(text)


def packet(anchor, text, *, project="p", workspace="w", revision="r1"):
    return build_record(
        project=project,
        workspace=workspace,
        kind="DOCUMENTATION",
        anchor=anchor,
        revision=revision,
        adapter="semantic-index-unit-test",
        extractor_version="1",
        payload={"text": text},
        status="OBSERVED",
    ).to_json()


class SemanticIndexMechanicsTests(unittest.TestCase):
    def setUp(self):
        self.scope = ReadScope("p", "w", "r1")

    def test_chunking_uses_untruncated_clone_after_model_encode(self):
        try:
            from tokenizers import Tokenizer, models, pre_tokenizers
        except ImportError:
            self.skipTest("tokenizers is installed only in the approved semantic environment")

        vocab = {"[UNK]": 0, "file": 1, "budget": 2, "summary": 3, "allowance": 4}
        vocab.update({f"token{i}": i + 5 for i in range(80)})
        vocab["endmarker"] = 85
        backend = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
        backend.pre_tokenizer = pre_tokenizers.Whitespace()
        backend.enable_truncation(max_length=32)
        model_tokenizer = SimpleNamespace(backend_tokenizer=backend)

        embedder = SentenceTransformerEmbedder.__new__(SentenceTransformerEmbedder)
        embedder.chunk_tokenizer = SentenceTransformerEmbedder._untruncated_tokenizer(model_tokenizer)
        embedder.max_sequence_length = 32
        text = "file budget\nsummary allowance\n" + " ".join(
            [*(f"token{i}" for i in range(80)), "endmarker"],
        )

        class Model:
            def encode(self, _texts):
                backend.enable_truncation(max_length=32)

        before = embedder._text_chunks(text)
        Model().encode(["short input"])
        after = embedder._text_chunks(text)

        self.assertEqual(len(SentenceTransformerEmbedder._token_ids(backend, text)), 32)
        self.assertEqual(len(SentenceTransformerEmbedder._token_ids(embedder.chunk_tokenizer, text)), 85)
        self.assertGreater(len(after), 2)
        self.assertEqual(before, after)
        self.assertIn("endmarker", after[-1])
        chunk_ids = [SentenceTransformerEmbedder._token_ids(embedder.chunk_tokenizer, chunk)
                     for chunk in after]
        self.assertTrue(all(len(ids) <= embedder.max_sequence_length for ids in chunk_ids))
        for left, right in zip(chunk_ids, chunk_ids[1:]):
            next_body = right[4:]
            overlap = min(16, len(next_body))
            self.assertEqual(left[-overlap:], next_body[:overlap])

    def test_dense_dimension_mismatch_is_rejected(self):
        embedder = DeterministicDenseTestEmbedder(dimensions=2)
        with self.assertRaisesRegex(ValueError, "dimensions"):
            KnowledgeIndex([packet("a", "alpha")], self.scope, embedder=embedder)

    def test_refresh_reuses_current_versions_and_drops_stale_or_foreign_records(self):
        original_alpha = packet("alpha", "alpha material")
        original_beta = packet("beta", "beta material")
        embedder = DeterministicDenseTestEmbedder()
        index = KnowledgeIndex([original_alpha, original_beta], self.scope, embedder=embedder)
        self.assertEqual(embedder.documents_embedded, 2)

        updated_beta = packet("beta", "alpha replacement material")
        added = packet("gamma", "gamma material")
        stale = packet("stale", "stale revision material", revision="r0")
        foreign = packet("foreign", "foreign project material", project="other")
        refreshed = index.refresh([original_alpha, updated_beta, added, stale, foreign])

        self.assertEqual(embedder.documents_embedded, 4)
        self.assertEqual(set(refreshed.order), {
            original_alpha["version_id"], updated_beta["version_id"], added["version_id"],
        })
        self.assertNotIn(original_beta["version_id"], refreshed.vectors)
        self.assertIsNotNone(refreshed.vector_build_ns)
        self.assertEqual(refreshed.vectors[original_alpha["version_id"]],
                         index.vectors[original_alpha["version_id"]])

    def test_semantic_sufficiency_requires_a_measured_threshold(self):
        hit = {"exact": False, "coverage": 0.0, "semantic_similarity": 0.81}
        unrelated = {"exact": False, "coverage": 0.0, "semantic_similarity": 0.12}
        self.assertTrue(sufficient([hit], minimum_semantic_similarity=0.7))
        self.assertFalse(sufficient([unrelated], minimum_semantic_similarity=0.7))
        self.assertFalse(sufficient([unrelated]))


if __name__ == "__main__":
    unittest.main()
