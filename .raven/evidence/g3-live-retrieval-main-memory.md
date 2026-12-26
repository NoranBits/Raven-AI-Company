# G3 live retrieval and curated main-memory milestone

## State

- Original G3 milestone base: `9c3be2201d699a6140a917662470d4e75afd0758` on `noranbits-exp/telemetry-bootstrap`.
- G2 remains accepted locally on the pinned engine. No engine rebuild, package installation, push, merge or production activation occurred.
- G3 is **MOSTLY COMPLETE for local/internal scope**, not a full G3 or production acceptance. The owner accepted this scope without an external check.
- Original G3 source base: `e942a2ea520dffa7f817658648bf037e5ca3a0cb`. The focused continuation started from local checkpoint `df0bdcb79dc788370f9e67fe67a45dee7b3c32dd`, above the requested `0a9da37513d9ee696ada7159de5aec42cf18fca3`. No push, merge or production activation was performed.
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
- At the original G3 checkpoint, the final read-only G0 scan had not yet been backfilled. The focused continuation below reproduced and imported that exact set into the verified existing G2 database, then reopened and replayed it. The two usage series remain separate.
- Five current shared main-memory records passed the curation gate and replayed without duplicate records. Six hardening lessons include unknown vector candidates, descendant citations, CAS conflict retry, expected-head evaluation updates, exact telemetry session identity, and matching tool side effect to requested outcome. Main-memory records contain 0 raw usage records and 0 fixture source contents.
- The accidental idle session/worktree caused by using a session-creation action for a local file task was archived before dispatch; its orphan branch was removed. Its generalized, host-scoped lesson is recorded in `g3-tool-effect-alignment.md`.

## Remaining boundaries

1. Semantic vectors remain BLOCKED without an approved inference runtime. Hashed TF-IDF remains explicitly NON_SEMANTIC.
2. The G5 durable reducer/gate is not wired to an authenticated host dispatcher or owner grant; it does not enforce global AI spend.
3. Durable notification records are not delivered to a coordinator until an authorized host delivery adapter exists.
4. No external repository or host process was activated. The local Raven source slice is evidence for this repository only, not external-project acceptance.
5. At this initial milestone, full-cursor G0 events were not durably backfilled. The follow-up below completed that import and replay; task/agent attribution, billed USD, hardware metrics and cost per accepted model answer remain UNKNOWN.

## Next three steps

1. Approve the revised 231,425,450-byte CPU-only inference dependency set before installing it in an isolated environment; then measure available RAM and run the semantic quality/staleness/scope tests with the cached MiniLM weights.
2. Keep host integration BLOCKED until an authenticated dispatch/notification adapter and owner-authorized budget capability are available.
3. Keep G3 MOSTLY COMPLETE until semantic retrieval and host integration pass; external-project generalization remains separate and is not required for this local milestone.

## Internal technical acceptance attempt from `0a9da37513d9ee696ada7159de5aec42cf18fca3`

The checkout was clean on `noranbits-exp/telemetry-bootstrap`. No source code or accepted G2 behavior was changed. The G3 state remains **MOSTLY COMPLETE**, not PASS.

| Required criterion | Result | Evidence / exact remaining gap |
|---|---|---|
| Genuine semantic retrieval | BLOCKED | The cached `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` snapshot `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` is present: 470,641,600 weight bytes, 384 dimensions, Apache-2.0. CPython 3.11.18 has none of `torch`, `transformers`, `sentence_transformers`, `tokenizers`, or `onnxruntime`; no inference, paraphrase, dimension, stale-revision, scope, or incremental-refresh test was run. CPU: AMD Ryzen 7 2700X; GPU: NVIDIA GeForce GTX 1660 Ti; system RAM and measured inference resources UNKNOWN. Hash-TF-IDF remains NON_SEMANTIC. |
| Authenticated Agent Host enforcement and delivery | BLOCKED | The durable ledger and outbox remain G2 records. No authenticated host dispatch/authorization adapter, owner-approved live cap, or coordinator delivery/acknowledgement adapter is present in the inspected local contracts/runtime. No live dispatch or delivery was attempted; mocks are not accepted as host evidence. |
| Full-cursor G0 usage import and durable reopen | BLOCKED | The prior prefix-verified scan reports 325 calls plus one separate compaction, but its individual event IDs are not present in the saved repository evidence. The ignored `.raven/runs/g3-retrieval-1/bootstrap.jsonl` is a different, hash-chain-valid four-entry journal with 48 call records, no compaction records, and 17 earlier matching checkpoints; its 48 calls total 39,266,247,000 nano-AIU. Deterministic packet construction produced 48 packets (version-set SHA256 `e43a468a717e761c3b948379cc90046c1942d978d79148c13812bee15c05aacd`; record-ID-set SHA256 `e46a6556b1b1790202cb50d7a83f1afac4de5a00d912f81f7cba79a6fda898d3`). These are not substituted for the requested 325-call import. No G2 URL/credentials are configured, no SurrealDB process is running, and `surrealdb` is absent from CPython 3.11.18; therefore no G2 write, replay, or separate-process reopen was performed. |

Focused local command: `python\cpython-3.11.18-windows-x86_64-none\python.exe -m unittest discover -s tests -p "test_usage_*.py" -v` — 14 run, 12 passed, 0 failed, 2 skipped because the loopback server and SDK were unavailable. This covers deterministic usage aggregation, replay identity, missing-data behavior and budget-unit/scope checks only; it does not establish live G2 or host acceptance. Current-run model/token/provider usage attribution is UNKNOWN.

No engine rebuild, package installation, database creation, test service startup, push, merge, external repository access or production activation occurred.

## G3 focused continuation

The continuation resumed on `noranbits-exp/telemetry-bootstrap` from local documentation checkpoint `df0bdcb79dc788370f9e67fe67a45dee7b3c32dd`, directly above the requested `0a9da37513d9ee696ada7159de5aec42cf18fca3`. The two usage source/test edits were preserved. G3 remains **MOSTLY COMPLETE**, not PASS.

### Usage aggregation

- `raven_memory.usage.aggregate` retains the existing `provider/model` keys and total fields for compatibility, while adding event-kind series and accounting-window subgroups. Duplicate record IDs count once, cumulative snapshots remain excluded, and unscoped records receive separate UNKNOWN windows.
- Focused command: `python\cpython-3.11.18-windows-x86_64-none\python.exe -m unittest discover -s tests -p "test_usage_*.py" -v` — 17 run, 15 passed, 0 failed, 2 live persistence tests skipped because the global Python 3.11 environment lacks the SDK/server. The G2-backed import and reopen were separately exercised using the original Python 3.10.6 G2 venv.

### G0 usage import through the existing G2 store

- The original authorized G0 lifecycle journal bound the event-log path and start cursor (`offset=5823477`); that saved prefix verified. The bounded target prefix ends at byte offset `25508678`, SHA256 `cc3577d2bbbb5066a37a0dcc2375ba2e978d9a35dfe6c03f499fdbc119906a4f`, and reproduces the previously reported event set: 325 calls, one separate compaction event, and two normalized checkpoint records. Duplicates, foreign-session events and malformed events: 0.
- Calls total 349,982,487,000 nano-AIU; input 156,373,072 (inclusive of cache), output 389,975, cache-read 155,855,434, cache-write 516,627, reasoning 257,850. Compaction totals 3,216,993,000 nano-AIU and remain a separate series. These are provider units, not billed USD. Per-event task attribution is SESSION_ONLY; agent/role, billed USD and current-run usage are UNKNOWN.
- The exact existing G2 store was identified from the original run artifacts: SurrealKV at `.raven/state/g2-dependency-probe/run-20261225-205112/data2`, loopback service port 8011, namespace `raven_internal_dev`, database `builder_maintainer`, pinned engine 4.1.0-nightly and SDK `surrealdb==3.0.0`. Read-only preflight verified schema version 2 and a nonempty store before writes. Credentials stayed in the existing environment/file mechanism, not arguments or logs.
- The original G2 script used the established local account and credential mechanism. A first diagnostic used an incorrect account binding and failed; one retry with the historical binding succeeded. The ignored local credential file was readable and nonempty. No password reset or authentication bypass occurred.
- 328 normalized usage packets cover the exact set. Of these, 48 existing call heads had different version IDs only because `observed_at_utc` differed; their stable event content, IDs and receipts matched. They were preserved, not rewritten. The remaining 280 packets were committed. An initial post-write count assertion included 12 pre-existing G0 span heads; read-only reconciliation isolated 328 target heads (340 G0-lifecycle heads total) and confirmed all target totals, with no duplicate or corrective rewrite.
- A separate Python process reopened the database, replayed all 328 stored canonical heads, and confirmed the record-version count did not change. The normalized checkpoint records include one cumulative `639,733,093,500` nano-AIU checkpoint that reconciles to cumulative call usage with status `MATCH_NO_COMPACTION_YET`; this snapshot is not added to the incremental call or compaction totals. The stored evaluation EVENT links all 328 effective versions and records PASS for the usage-import criterion. Record-ID set SHA256 `16ef7647aa81c1c9e007c824a27bf630a1d3de64c0d0fd1538821f8fff8ad92f`; incoming packet-version set SHA256 `6a7e6a1ea787fc580e4827ed15a9cb1373b7fa87b06b700b2a529e76b905b237`; effective stored-version set SHA256 `31d1fdcad2ac0d39b077bfc705f4b54b2d6b35c8dae46c6638f6e3d4fbca944b`. Compact machine-readable result: ignored `.raven/runs/g3-retrieval-1/usage-import-result.json`.
- The disposable service was stopped after verification. No replacement database was created, and no raw event log, credentials or packet staging file is committed.

### Remaining G3 gates

- Semantic inference: no model runtime was installed. The cached 384-dimensional MiniLM weights remain 470,641,600 bytes, Apache-2.0. The CPU-only `sentence-transformers==5.6.1` wheel is 596,677 bytes; its 47-package dependency set totals 231,425,450 bytes (220.7 MiB), exceeding the previously approved 172,500,000-byte estimate by 58,925,450 bytes. It includes `torch==2.16.0+cpu` (132,022,918 bytes) and no CUDA/NVIDIA packages. All 47 license records were checked: 41 provide license expressions and six missing expressions were checked against official PyPI OSI classifiers (Apache, BSD and MIT). No distribution-license opinion is implied. No model inference tests ran.
- Authenticated Agent Host dispatch, cancellation/settlement and coordinator delivery remain BLOCKED because the adapter is unavailable. No mock is presented as live enforcement.

The only requested decision is approval or decline of the revised 231,425,450-byte CPU-only dependency download. If approved, installation remains isolated, the cached model weights are reused without download, and semantic tests will run only after checking available RAM. G3 stays MOSTLY COMPLETE meanwhile.

## Frozen semantic regression follow-up — 2026-12-26

- The approval request at the end of the preceding checkpoint is historical and superseded by this follow-up.
- The approved CPU-only semantic environment is now present at `.raven/cache/g3-semantic-venv`; its installed `sentence_transformers` and `torch` modules and the pinned local model snapshot were verified. The model revision is `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, 384 dimensions; the acceptance threshold remains `0.4`.
- The last saved focused run (`semantic-final-measurement.log`, `semantic-evaluation-real-source-final.json`) ran 6 tests: 5 passed and `test_semantic_route_on_existing_raven_source_snapshot` failed at `tests/test_g3_semantic_live.py:188` (`semantic["accepted"]` was false). The frozen query was unchanged: “How does a worker's unused allowance flow back up after actual charges are settled?” The expected `raven_core/budget.py` FILE version was absent from results (precision@8 0.0, recall@8 0.0); 22 records and 38 chunks were indexed. The reported route time was 2,050,837,600 ns. Raw target similarity was not present in the saved failure, so whether threshold filtering alone excluded it is unverified. No query, threshold, or code was changed in response.
- No confirmed defect or narrow fix was established. A retest was **BLOCKED / NOT RUN**: the existing `data2` directory is present, but loopback port 8011 has no listener and the approved semantic environment lacks the `surrealdb` SDK. Starting a service was explicitly out of scope; no replacement service or substitute test was started.
- Current checkout at evidence update: branch `noranbits-exp/telemetry-bootstrap`, HEAD `2d764a293270e76a2a81f4b5c2694b455b0c700a`, three commits ahead of origin; four modified and two untracked semantic/retrieval/test files remain user-owned and preserved. No code fix, commit, push, or merge was made.
- Final worktree after recording this result: six modified files (the two evidence files here plus the four pre-existing source/test edits) and two untracked semantic tests; all preserved.
- The saved failed run reports zero provider model calls and `provider_cost: NOT_APPLICABLE` for its local inference. Actual provider usage/credit delta for the current continuation is **UNKNOWN** (not directly available).
- At this saved checkpoint, I did not start the service because no existing interpreter could run the test: the G2 Python 3.10.6 venv had `surrealdb` but lacked `sentence_transformers`/`torch`; the semantic Python 3.11.18 venv had those inference packages but lacked `surrealdb`. Exposing the G2 venv's site-packages to Python 3.11 failed on the Python-version-specific `pydantic_core` extension (`ImportError: cannot import name 'ArgsKwargs'`), and installation was then prohibited. The SDK blocker was later resolved under Dot's exact approval. A subsequent Dot-approved one-shot service attempt stopped at SDK authentication before live retrieval; see `.raven/evidence/g3-semantic-sdk-compatibility.md` for current status. No semantic acceptance is claimed.

## Post-fix frozen semantic regression — 2026-12-26

- The prior 5/6 failure above is historical. After the confirmed tokenizer truncation fix and Dot's one-run approval, the unchanged six-test suite passed **6/6** against the same existing G2 store and cached local CPU model. The frozen query and threshold `0.4` were preserved.
- The expected `raven_core/budget.py` FILE ranked first with similarity `0.430564`, precision@8 `0.333333`, recall@8 `1.0`. Semantic and hybrid routes accepted. The suite recorded 33 documents, 490 chunks, 10 queries, and 22,246,260,500 ns total embedding time. Unauthorized/stale hit counts were zero; the unanswerable query returned UNKNOWN.
- The owned server process was stopped in `finally`; loopback port 8011 was verified closed. Local model inference made no provider calls; actual provider credit delta and per-run CPU/RAM deltas remain UNKNOWN. Full measurement: `.raven/runs/g3-retrieval-1/semantic-codex-postfix-measurement.log`; tokenizer implementation and focused evidence: `.raven/evidence/g3-semantic-tokenizer-diagnostic.md`.
- This closes the frozen local semantic regression gate, but G3 remains MOSTLY COMPLETE because authenticated host dispatch/delivery is still unverified.
