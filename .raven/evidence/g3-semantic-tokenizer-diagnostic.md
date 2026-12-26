# G3 semantic tokenizer truncation diagnostic

**Observed:** 2026-12-26. **Scope:** Diagnose and narrowly fix long-document token extraction in the existing local semantic embedder. No G2 service or live semantic acceptance query was used.

## Reproduction

Using the existing cached `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` snapshot `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, CPython 3.11.18, CPU and offline flags, a synthetic long document contained 12,629 untruncated tokens and a unique tail marker beyond the model limit. The model backend tokenizer already had truncation configured at 128 tokens before a short `model.encode`; it remained configured at 128 afterward. Direct backend tokenization therefore returned 128 tokens and the old chunk path produced two chunks without the tail marker. A serialized tokenizer clone with truncation disabled returned all 12,629 tokens. This reproduces the silent-loss mechanism; root-cause confidence is **high**.

## Change

`SentenceTransformerEmbedder` now creates an instance-local clone of the backend tokenizer from its serialized tokenizer configuration and disables truncation only on that clone. Document token extraction, chunk sizing and decoding use the clone; model inference keeps its original tokenizer and configured maximum. This avoids shared tokenizer-state mutation and makes extraction independent of whether model inference has already occurred. Because the embedding chunk semantics changed, the embedder ID now ends in `untruncated-v2`; cached vectors from the previous chunking fingerprint cannot be reused under the new ID.

The deterministic mechanics regression uses a stateful fake model-facing tokenizer. It confirms full token visibility, tail-marker retention, chunk capacity, 16-token overlap, and identical chunk output before and after a short model encode.

## Verification

- Focused command: `.raven/cache/g3-semantic-venv/Scripts/python.exe -m unittest discover -s tests -p 'test_semantic_index.py' -v` — **4 passed**.
- Offline cached-model order probe: raw model tokenizer stayed at 128 tokens before/after short encode; independent no-truncation path remained at 12,629 tokens; **139 chunks** before and after inference, identical and tail marker retained. Chunk inputs including special tokens ranged from 73 to 128, within the model's 128-token limit. The existing model encoded all 139 chunks to 384-dimensional vectors without a long-input warning. End-to-end local probe duration was 6,679.90 ms including model load and embeddings; per-operation CPU/RAM deltas were not measured.
- Frozen query and 0.4 threshold were not changed. No G2 service, live retrieval test, additional download, provider model call, credential change, push or merge occurred. Provider credit delta: **UNKNOWN**.
- After Dot reviewed the fix, the exact frozen six-test live suite ran once on the same existing G2 store, cached model and loopback service: **6 passed** in 34.841 s. The unchanged real-source query found the expected `raven_core/budget.py` FILE at semantic rank 1, similarity **0.430564**, precision@8 **0.333333**, recall@8 **1.0**; semantic and hybrid routes accepted. The original 0.4 threshold was unchanged. The model fingerprint was `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2@e8f8c211226b894fcb81acc59f3b34ba3efd5f42:d384:chunk128-overlap16-untruncated-v2:l2`. Across this six-test process, the embedder recorded 33 documents, 490 chunks, 10 queries and 22,246,260,500 ns total embedding time; the real-source query reported 21,930,952,600 ns. Unauthorized and stale hit counts were 0; the unanswerable query returned UNKNOWN. Full output: `.raven/runs/g3-retrieval-1/semantic-codex-postfix-measurement.log`.
- Preflight before that run measured 7,201,148,928 bytes free RAM and 49,598,836,736 bytes free disk. Per-run CPU/RAM deltas and actual provider credit delta remain **UNKNOWN**. Local model inference made no provider calls. The exact owned service PID was stopped in `finally` and port 8011 was verified closed. No code change followed the test.
