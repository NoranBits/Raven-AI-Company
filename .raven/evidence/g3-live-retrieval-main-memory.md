# G3 live retrieval and curated main-memory milestone

## State

- Base checkpoint: `9c3be2201d699a6140a917662470d4e75afd0758` on `noranbits-exp/telemetry-bootstrap`.
- G2 remains accepted locally on the pinned engine. No engine rebuild, package installation, push, merge or production activation occurred.
- G3 is **MOSTLY COMPLETE for local/internal scope**, not a full G3 or production acceptance. The owner accepted this scope without an external check.
- Current source base: `e942a2ea520dffa7f817658648bf037e5ca3a0cb` on `noranbits-exp/telemetry-bootstrap`; local G3 edits are in the working tree. No push, merge or production activation was performed in this acceptance.
- Structured data and route detail: `g3-live-retrieval-main-memory.json`. Run-level reports and logs are local under `.raven/runs/` (ignored).

## Decisions

- Reused the existing G2 SurrealDB port and one local engine. Synthetic retrieval records live in isolated `raven_internal_dev/builder_maintainer`; curated shared lessons live separately in `raven_shared/main_memory`. No external repository data or raw session telemetry was fed into shared memory.
- Exact, lexical, graph, hierarchy, hash-vector and hybrid results are computed only from records read through the G2 current-head scope. Hash-TF-IDF is explicitly **NON_SEMANTIC**; a semantic embedding provider is unavailable and that route remains BLOCKED.
- Durable G5 events use the canonical G2 store and expected-head CAS. Dispatch requires a durable explicit grant/hold; tests use a synthetic cap only. No live host dispatcher or authorization adapter was available, so no live AI call was authorized through this gate.
- Lifecycle completion/failure/intervention records use the G2 EVENT/outbox, but no delivery worker or coordinator host adapter is connected. This is durable notification evidence, not proof of an external notification.
- The isolated shared main memory accepts only curated `LESSON`/`PROCEDURE` records with content-addressed Raven source and passing positive/negative/boundary evidence. It retains reusable successes and failure-hardening lessons, not raw events, fixture source, session IDs or per-run records.

## Verified results

- SurrealDB pin `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619`, version `4.1.0-nightly`; Python SDK `surrealdb==3.0.0`; existing binary SHA256 `B3B6AD7FBD58EF8D8E94AB0F7F50DD7005C53E111E7FBB57FA38D6C39B8CF7FF`. No rebuild.
- Frozen fixture `g3-fixture-r1`: 10 current canonical heads across Python, Markdown and JSON. Exact, lexical, graph, hierarchy, non-semantic vector and hybrid comparisons all use the same fixture/scope. Query counts: 3; cold index build 17.16 ms. Warm one-shot p50: exact 0.42 ms, lexical 0.55 ms, graph 0.39 ms, hierarchy 0.53 ms, hash-vector 0.83 ms, hybrid 1.69 ms. These timings are fixture-local (n=3), not performance targets.
- Expected-result acceptance: exact 1/3, lexical 2/3, graph 1/3, hierarchy 2/3, hash-vector 3/3 (non-semantic), hybrid 3/3. This is the fixed test question matrix, not semantic retrieval quality. Positive citations resolve to direct or source-bearing descendant evidence. Unanswerable, unauthorized and stale-revision queries return UNKNOWN without supported hits.
- Live tests against the existing loopback server: durable budget 5/5, notifications 2/2, G3 retrieval 6/6, shared main memory 5/5. Full Python 3.11 regression: 164 tests run, 0 failures, 63 environment/SDK-gated skips. `compileall` passed.
- Real Raven source evaluation: eight allowlisted, hash-verified files at manifest revision `sha256:dae9ddc24359728403659a6a914da254befd97f0c25cdae48d0507b20ae6daec`, 22 canonical records and four fixed questions. The designated exact, graph, lexical and hierarchy route passed its respective question; hybrid passed 4/4. Across the same four expected source paths, a deterministic raw-file keyword baseline found each expected path within its top eight. This baseline test is local-only and does not use a model. A previously executed live G2 run persisted the route comparisons and citations.
- Latest Python 3.11 regression after the replay-stability fix and plain-source baseline: 174 run, 0 failures, 70 skipped. Focused usage/record/budget suite: 33 run, 0 failures, 8 skipped. The new usage-packet test proves that collector-clock changes do not change a replayed event version; the existing G2 live suite was exercised before the server was stopped.
- Historical initial seven G0 windows had 111 calls and 103,029,200,000 nano-AIU; those window totals are not the full-session aggregate. Their earlier cumulative snapshots are retained in the JSON as historical context, not summed with the full-cursor scan.
- Across the prefix-verified scan, the source was Copilot/GPT-6 Luna. Input includes cached tokens and must not be added to cache a second time. nano-AIU is a provider unit, not USD/billed cost. Agent/role, effort, exact per-call task attribution, CPU/RAM/GPU, and cost per accepted model answer are UNKNOWN; retrieval itself made zero model calls.
- A final read-only G0 scan resumed from the first lifecycle cursor and verified its stored log-prefix hash. At cursor offset `25508678`, it found 325 complete call events (349,982,487,000 nano-AIU; input 156,373,072, output 389,975, cache-read 155,855,434, cache-write 516,627, reasoning 257,850), one separate compaction event (3,216,993,000 nano-AIU), two checkpoint records, and zero duplicate, foreign-session or malformed events. The call and compaction series are not combined. This full-cursor scan is not yet backfilled to G2: the loopback server was already stopped and its existing data-directory/connection configuration was unavailable, so no replacement database was created.
- Five current shared main-memory records passed the curation gate and replayed without duplicate records. Six hardening lessons include unknown vector candidates, descendant citations, CAS conflict retry, expected-head evaluation updates, exact telemetry session identity, and matching tool side effect to requested outcome. Main-memory records contain 0 raw usage records and 0 fixture source contents.
- The accidental idle session/worktree caused by using a session-creation action for a local file task was archived before dispatch; its orphan branch was removed. Its generalized, host-scoped lesson is recorded in `g3-tool-effect-alignment.md`.

## Remaining boundaries

1. Semantic vectors remain BLOCKED without an approved inference runtime. Hashed TF-IDF remains explicitly NON_SEMANTIC.
2. The G5 durable reducer/gate is not wired to an authenticated host dispatcher or owner grant; it does not enforce global AI spend.
3. Durable notification records are not delivered to a coordinator until an authorized host delivery adapter exists.
4. No external repository or host process was activated. The local Raven source slice is evidence for this repository only, not external-project acceptance.
5. Full-cursor G0 events are source-verified but not durably backfilled to G2; task/agent attribution, billed USD, hardware metrics and cost per accepted model answer remain UNKNOWN.

## Next three steps

1. For full G3 acceptance, approve the minimal inference runtime in the isolated G2 environment, reuse the already cached 384-dimensional MiniLM weights, and run the semantic quality/staleness/scope tests; do not treat the hash route as semantic.
2. Provide the existing authenticated host dispatch/notification adapter and owner-authorized budget capability so the persisted gate and outbox can be tested at the actual host boundary.
3. Reopen the existing G2 store and persist/replay the full-cursor G0 backfill, then rerun the focused live suite; retain MOSTLY COMPLETE until all mandatory external boundaries pass.

## Internal technical acceptance attempt from `0a9da37513d9ee696ada7159de5aec42cf18fca3`

The checkout was clean on `noranbits-exp/telemetry-bootstrap`. No source code or accepted G2 behavior was changed. The G3 state remains **MOSTLY COMPLETE**, not PASS.

| Required criterion | Result | Evidence / exact remaining gap |
|---|---|---|
| Genuine semantic retrieval | BLOCKED | The cached `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` snapshot `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` is present: 470,641,600 weight bytes, 384 dimensions, Apache-2.0. CPython 3.11.18 has none of `torch`, `transformers`, `sentence_transformers`, `tokenizers`, or `onnxruntime`; no inference, paraphrase, dimension, stale-revision, scope, or incremental-refresh test was run. CPU: AMD Ryzen 7 2700X; GPU: NVIDIA GeForce GTX 1660 Ti; system RAM and measured inference resources UNKNOWN. Hash-TF-IDF remains NON_SEMANTIC. |
| Authenticated Agent Host enforcement and delivery | BLOCKED | The durable ledger and outbox remain G2 records. No authenticated host dispatch/authorization adapter, owner-approved live cap, or coordinator delivery/acknowledgement adapter is present in the inspected local contracts/runtime. No live dispatch or delivery was attempted; mocks are not accepted as host evidence. |
| Full-cursor G0 usage import and durable reopen | BLOCKED | The prior prefix-verified scan reports 325 calls plus one separate compaction, but its individual event IDs are not present in the saved repository evidence. The ignored `.raven/runs/g3-retrieval-1/bootstrap.jsonl` is a different, hash-chain-valid four-entry journal with 48 call records, no compaction records, and 17 earlier matching checkpoints; its 48 calls total 39,266,247,000 nano-AIU. Deterministic packet construction produced 48 packets (version-set SHA256 `e43a468a717e761c3b948379cc90046c1942d978d79148c13812bee15c05aacd`; record-ID-set SHA256 `e46a6556b1b1790202cb50d7a83f1afac4de5a00d912f81f7cba79a6fda898d3`). These are not substituted for the requested 325-call import. No G2 URL/credentials are configured, no SurrealDB process is running, and `surrealdb` is absent from CPython 3.11.18; therefore no G2 write, replay, or separate-process reopen was performed. |

Focused local command: `C:\Users\nono\AppData\Roaming\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe -m unittest discover -s tests -p "test_usage_*.py" -v` — 14 run, 12 passed, 0 failed, 2 skipped because the loopback server and SDK were unavailable. This covers deterministic usage aggregation, replay identity, missing-data behavior and budget-unit/scope checks only; it does not establish live G2 or host acceptance. Current-run model/token/provider usage attribution is UNKNOWN.

No engine rebuild, package installation, database creation, test service startup, push, merge, external repository access or production activation occurred.
