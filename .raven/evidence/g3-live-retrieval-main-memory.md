# G3 live retrieval and curated main-memory milestone

## State

- Base checkpoint: `9c3be2201d699a6140a917662470d4e75afd0758` on `noranbits-exp/telemetry-bootstrap`.
- G2 remains accepted locally on the pinned engine. No engine rebuild, package installation, push, merge or production activation occurred.
- G3 is **PARTIAL**, not a production or external-project acceptance.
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
- G0 used the explicitly authorized local Copilot event log. Seven sequential windows had 111 deduplicated call events, each with MATCH between its event sum and its own baseline delta. First-to-last cumulative snapshots show 180,637,477,000 provider-reported nano-AIU; windowed call records sum to 103,029,200,000. The 77,608,277,000 difference is cumulative usage between windows and is not attributable to individual call/task events. This discrepancy is kept explicit, not double-counted or assigned.
- Across the captured session interval, provider/model was Copilot/GPT-6 Luna. The windowed token totals, cache counts and cumulative deltas are in the JSON report; input includes cached tokens and must not be added to cache a second time. nano-AIU is a provider unit, not USD/billed cost. Agent/role, effort, exact per-call task attribution, CPU/RAM/GPU, and cost per accepted model answer are UNKNOWN; retrieval itself made zero model calls.
- Five current shared main-memory records passed the curation gate and replayed without duplicate records. Six hardening lessons include unknown vector candidates, descendant citations, CAS conflict retry, expected-head evaluation updates, exact telemetry session identity, and matching tool side effect to requested outcome. Main-memory records contain 0 raw usage records and 0 fixture source contents.
- The accidental idle session/worktree caused by using a session-creation action for a local file task was archived before dispatch; its orphan branch was removed. Its generalized, host-scoped lesson is recorded in `g3-tool-effect-alignment.md`.

## Remaining boundaries

1. Semantic vectors remain BLOCKED without an approved embedding provider; no substitute is called semantic.
2. The G5 durable reducer/gate is not wired to the live Copilot dispatcher or a host-authenticated owner grant, so no global AI spend-blocking claim is made.
3. Durable notification records are not delivered to a coordinator until an authorized host delivery adapter exists.
4. No external repository process was activated. The synthetic fixture cannot establish quality or break-even for real external projects.
5. Session cumulative usage exceeds window-attributed call events; the gap and agent/task attribution remain UNKNOWN. No actual billed money or hardware measurements are reported.

## Next three steps

1. Bind the durable budget gate and notification outbox to a verified, authenticated host dispatcher/observer and an owner-approved resource cap before further metered work.
2. Use an already approved semantic embedding capability, or keep that route BLOCKED; rerun the same route matrix without substituting hashed vectors.
3. After explicit external project/scope approval, run the evidence, failure, boundary and resource matrix on a non-sensitive real repository before revising G3 or production status.
