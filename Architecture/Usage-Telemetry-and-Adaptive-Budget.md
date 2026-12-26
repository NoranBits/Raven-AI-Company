# Automatic usage telemetry and adaptive budget calibration

**Status:** local provider-neutral normalization/reporting core implemented, eight synthetic tests passing. No live provider connection, actual account usage collection, agent dispatch, or paid model call has been tested. The logger consumes metadata already emitted by the host; it does not ask an AI to count its own usage.

## Provider adapters

| Host / supported input | Scope and available data | Important limit |
|---|---|---|
| [Codex CLI exec JSON](https://developers.openai.com/blog/eval-skills) | `turn.completed` usage, input/output and optional cached tokens; host supplies actual model and task identifiers | No guessed plan credits or prices. Failure without usage reports null. |
| Codex desktop `token_count` window | A paired, explicitly correlated task/turn window can difference cumulative input, cached-input, output and reasoning counters into one stable `turn_usage_delta` record. Reasoning remains a subset of output; cache-read remains a subset of input. | Both boundaries must carry matching session, stream, task and turn IDs. Missing IDs/counters, reset or inconsistent subsets stay UNKNOWN/fail closed. Cache-write and billed cost are unavailable. `raven_memory.usage.aggregate` counts exact same-turn matches against `codex_exec` once; conflicting counters or mixed-source records without turn IDs are excluded as UNKNOWN. No new cost conversion or G5 charge is introduced. |
| [GitHub Copilot SDK](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/usage-and-billing) [event reference](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/streaming-events) | `assistant.usage` per call and `session.usage.getMetrics` cumulative session/per-model totals. Host wraps the latter as `usage_metrics_snapshot`. | Event `cost` is a premium-request multiplier, not AI credits. Preserve nano-AIU raw; only convert via current confirmed billing definition. Cumulative totals are never added to per-call counts. |
| [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/cost-tracking) | Result `modelUsage`/Python `model_usage`, token/cache counters and SDK cost estimate | Cumulative includes resumed sessions and subagents; snapshot only, not an invoice. Single-turn main-agent usage omits subagents. Reset and resume require new accounting epoch or verified baseline subtraction. |
| Other providers / local models | Adapter receives documented events, exposes capability and actual model identity; generic unknowns remain null | No scraping private sessions, credentials or inferred billing. |

Documented live integration points are future host connectors; the implemented CLI accepts a supplied authorized JSONL stream, and the desktop paired-window normalizer accepts only metadata carrying explicit scope IDs. Do not turn an aggregate session total into a fabricated per-task charge. Use a dedicated Raven task session or exact provider call correlation, otherwise mark session/unknown attribution. Separate exact model IDs, provider/account scope, price snapshot timestamp, client/runtime version and measured token intensity. Token-only desktop windows are deliberately outside the nano-AIU budget bridge until a compatible explicit token resource is approved. Discover available models from supported host APIs (e.g. Copilot `models.list`) and record actual resolved model; do not hardcode availability, prices or provider credits. A model catalogue is capability metadata, not an automatic dispatch policy.

## Reference tools (not installed or forked)

- [ccusage](https://github.com/ccusage/ccusage) / [documentation](https://ccusage.com/guide/): multi-agent local usage reports and JSON output; useful as an optional comparison/import reference, including Codex, Claude Code and Copilot CLI. Its price-based cost is an estimate, and official releases may emit telemetry unless offline/disabled. Review exact version/license and privacy before use; do not read unauthorized private session data.
- [Copilot CLI extension tutorial](https://docs.github.com/en/copilot/tutorials/create-an-extension): demonstrates listening to runtime usage events rather than prompting an agent. The SDK/event listener approach fits Raven's local collector.
- [Copilot billing report documentation](https://docs.github.com/en/billing/reference/billing-reports): account/model aggregate reconciliation, not exact task attribution.
- [Claude Agent SDK OpenTelemetry](https://code.claude.com/docs/en/agent-sdk/observability): evaluate optional local metrics exporter, never export raw prompts or secrets.
- [CodexBar](https://github.com/steipete/codexbar): useful visual quota reference, but not necessary for the project-owned usage ledger; no external account integration or cookies requested.

## Local core

```sh
python -m raven_telemetry.usage --provider codex --input approved-usage.jsonl --project demo --revision v1 --run-id r1 --task-id t1 --session-id s1 --stream-id stream1 --model actual-model-id
python -m raven_telemetry.summary normalized-usage.jsonl
python -m unittest discover -s tests -v
```

Run from Raven's repository root. Feed the allowed metadata stream through stdin or an explicitly named file; persist normalized JSONL under ignored `runs/<run_id>/`. No model, third-party library, network, database, or account credential is required for these stages. The CLI writes normalized records to stdout for the caller to capture. A future host subscribes to its own usage event stream automatically; one owner of the local log, stable stream identifiers and sequence, deduplicated record IDs. Do not replay multiple overlapping sources for the same underlying request; keep per-call versus session/model snapshot series separate. For cumulative snapshots, latest snapshot in an ordered accounting epoch replaces previous; record unknown coverage if gaps/crashes, don't sum snapshots, don't mix parent/child model totals. No raw provider events, prompt text, source, responses or reasoning in telemetry. Record estimated and actual units separately; do not hardcode pricing or sum unrelated credit units.

## One real G0 collection (2026-12-25)

The Windows local collector ran `start`/baseline, then `finish` for this session
only against its explicitly supplied Copilot `events.jsonl`. It did not subscribe
to the host SDK and did not read other sessions. The finished local journal is
`runs/g0-real-1/bootstrap.jsonl`; it contains hashes, scope and normalized
metadata, not message content.

- Finished with 39 new `session.usage_record` calls, three separate compaction
  usage records, 52 deduplicated journal events, zero duplicates, malformed
  records or other-session records.
- `claude-opus-5.6` call records reported 5,587,122 input, 100,699 output,
  5,292,320 cache-read, 294,718 cache-write tokens and 454,637,000,000
  nano-AIU. These are host-reported units, not dollars.
- The sum of the 39 calls matches the session cost delta exactly:
  454,637,000,000 nano-AIU (`run_consistency=MATCH`). Three compaction records
  (58,486,340,000 nano-AIU) stay in their own series and are not added to that
  call-vs-delta comparison.
- For this bounded run, the two non-overlapping measured event categories sum
  to 513,123,340,000 nano-AIU (calls plus compactions); they are shown
  separately so later snapshots or duplicate sources cannot be counted twice.
- No later checkpoint was present at finish, so checkpoint reconciliation is
  `UNKNOWN_NO_NEW_CHECKPOINT`; the earlier baseline checkpoint matches do not
  prove compaction coverage.
- `ccusage` was not installed or run. The optional JSON importer was not tested
  against a real export. Reading the app's displayed usage was blocked by the
  Computer Use safety policy, so UI-to-journal comparison remains UNKNOWN.
- A static HTML report generated from the saved PMB coverage/evaluation and G0
  journal opened in the in-app browser; its visible counts match the JSON. It
  labels storage as rebuildable/non-durable and the hash vectors non-semantic.

This validates one bounded event-log collection path, not an always-on live
host connector, billing statement, durable budget ledger, or database-backed
usage service. `finish` closes this run; a later checkpoint or new bounded run
must use its own new run ID and authorization.

`raven_telemetry.session_budget` now rebuilds a local session guard from the
authorized event log: it meters provider call/turn and compaction events in
their exact compatible unit, ignores cumulative snapshots, passes them through
the G5 ledger reducer, and reserves only the amount left after a protected
reserve. It blocks an allowance when usage is missing, sources overlap, or the
cap is exceeded. This is a rebuildable projection, not G2 persistence; the
Copilot host does not yet consult it before dispatch, so do not claim automatic
prevention until that host boundary is wired and tested.

## Budget learning: collect first, calibrate only after memory and usage gates

The owner initially deferred learning/counting until memory and usage worked,
then explicitly requested session usage counting and a budget guard now. Raw
G0 event metering and a local deterministic guard may therefore run now. Do not
start adaptive learning or claim host-level pre-dispatch enforcement until G0
usage integration and G2 durable memory/reopen have passed real checks. A local
event log alone is not a completed usage service, and a rebuildable knowledge
index is not durable memory. Synthetic fixture medians are tests, not learned
production policy.

The acceptance target is to measure every provider-reported usage/credit event
by the actual model and task, and to distinguish goal-derived work classes.
`FIX` and `DEVELOP` are the current requested labels, not a closed global
taxonomy. Keep input, output, cached input, provider-reported
credit unit, call/compaction series and source event IDs distinct; reconcile
session snapshots without adding them to per-call usage. Use a task's existing
ID and category plus the actual host correlation where available. If model,
task, category, cost unit or event correlation is missing or ambiguous, mark
that slice UNKNOWN and do not claim it stayed under a token ceiling. The
threshold `X` is an owner-set limit, not a value to guess; enforce it before
dispatch with the canonical reservation ledger, then compare actual measured
usage to the same unit/limit. Current `g0-real-1` evidence is session-only and
does not yet prove `FIX`/`DEVELOP` attribution or a per-task under-X claim.

1. Decompose from goal top-down to meaningful leaf tasks. Estimate leaf demands from comparable completed runs (task class, actual model, provider, task complexity, context/cache, revision, role/depth, toolchain and acceptance); sum bottom-up with actual coordination overhead and protected reserve. Allocate top-down within owner cap. No duplicated descendant consumption.
2. Keep each run's task DAG, parent/child and node role, allocated/reserved/settled amounts, estimator revision, predicted and metered consumption, timestamps/monotonic durations, measured result/quality, retry and stop reason. Use deterministic validation outcome, not an extra AI grader by default. Map actual event IDs to the task or declare unattributed. Never record unknown usage as zero.
3. Accumulate comparable samples; no per-task AI feedback loop. Periodically compute deterministic median/p95 and prediction error grouped by provider/model/task class and hierarchy structure, only once enough comparable verified accepted runs exist (sample threshold configurable and owner-controlled). Compare direct, shallow and nested versions under the same fixture and acceptance criteria. Keep uncertainty, failure and censored runs separate, account for context caching, and use conservative reserve. Cost efficiency cannot justify lower correctness or unauthorized changes.
4. Persist aggregate statistics and candidate allocation-policy revisions; adopt only tested improvements, reject regressions and roll back, retain the original evidence. No automatic cap increase, model spend or self-edit controlling instructions. Unknown credits require conservative reserve or a block, not a fake estimate.
5. No LLM tokens for deterministic normalization, logging and aggregation. The original model execution still consumes its own provider usage. Until both gates pass, retain raw measured data and mark learning/calibration NOT_STARTED; do not make automated policy decisions or claim trained estimates. Treat unattributed or unreported usage as UNKNOWN and block a below-X claim. Runtime integration, durable transactional ledger, per-task attribution, calibration sample collection and acceptance-quality comparisons remain open.

See [recursive budget](../Organization/Recursive-Company-and-Budget.md) and [implementation runbook](Implementation-Runbook.md).

## Central budget estimator and model comparison

The Budget Ledger remains the single authority for grants, reservations, actual charges, settlements and returned amounts. Usage Telemetry is the measured input, and one deterministic central estimator derives planning statistics from it. Agents do not maintain individual estimation or accounting systems: they request a scoped allocation for the task, report the actual model/host via trusted usage events and return evidence. The controller estimates leaf demand from the central aggregates, rolls up coordination overhead, and allocates top-down within the unchanged root cap.

Group only comparable task types, acceptance criteria, project/fixture revision class, model identity, host/provider, actual resource unit, context/cache conditions and estimator version. Store sample count, accepted/failed/blocked outcomes, median and conservative upper quantile of metered usage and duration, and reliability/uncertainty. Build a model leaderboard per task class from verification rate, comparable measured cost and latency; separate incompatible credit units and unverified or sparse samples. Prefer the least-cost eligible model that satisfies the required evidence threshold; no universal model ranking by raw token count. Model choice remains within the available and authorized host capabilities.

Cache and update these compact statistics only when meaningful new comparable evidence accumulates or a price/model/host/fixture changes. Query the derived aggregate by task class instead of rereading full histories or asking an AI to estimate every allocation. Initial allocations use conservative approved defaults or block when evidence is insufficient. Calibrated estimates never replace measured usage or authorize spending: keep cheap host events for reconciliation, reserve for uncertainty, hold unknown usage, and cap actual allocations. The estimator and ranking are derived views of the one ledger, not duplicate balances or a second datastore. No extra model call, continuous polling or self-increased budget is required.

### Rate snapshots and credit reconciliation — bounded pilot implemented

Issue [Raven-AI-Company #5](https://github.com/NoranBits/Raven-AI-Company/issues/5) has a bounded local pilot in `raven_telemetry.rates`: immutable typed per-call/turn counters are estimated against deterministic versioned snapshots for Copilot GPT-6 Luna Standard/Long and Codex GPT-6 Luna Standard. Snapshots retain exact model, plan, threshold or speed, category rates/units, retrieval date and source. Old snapshots remain addressable for deterministic replay. Aggregate records are refused because Copilot context tier must be selected per call. This pilot does not provide the full rate catalogue, learning, calibration, or host enforcement.

G5-U4 adds `raven_telemetry.context.summarize_context_observations` for explicitly scoped, stable-ID per-request context observations. Each row supplies a client limit and input with matching unit and semantic metric, plus explicit provider/model/speed/reasoning effort. The summary deduplicates identical replay, rejects conflicting IDs or incompatible/missing scope and metric, reports peak input and utilization, and reuses the Copilot GPT-6 Luna threshold from the rate snapshot contract (`>272,000` selects Long). It never treats a cumulative token snapshot as a request observation. Compaction and reset appear only as separately identified explicit boundary events; a smaller later input alone does not imply either event. Historical aggregate Dot observations remain evidence, not fabricated request rows.

Estimate each uniquely scoped call/turn from raw typed token counts, then compare with a measured actual only when both use the same provider credit unit. Report absolute and relative error, and retain actual `UNKNOWN` rather than treating an estimate as spend. Recalibration and backtests use deterministic arithmetic over existing records without new AI calls. GitHub AI credits, ChatGPT/OpenAI credits, nano-AIU, dollars and plan allowances are distinct units; never combine them. Partition inclusive input into uncached and cached components once; treat cache-write according to its provider rate; reasoning remains a subset metric and is never added twice. If task, source, tier or speed is ambiguous, bound the estimate explicitly or return `UNKNOWN`.

Dot's read-only observations and arithmetic cross-checks are recorded in [G5 credit estimate evidence](../.raven/evidence/g5-credit-estimator-observation.md), and implementation boundaries/results in [G5-U3 evidence](../.raven/evidence/g5-u3-cost-estimator-reconciliation.md) and [G5-U4 evidence](../.raven/evidence/g5-u4-context-observability.md). They are not Raven live collection or proof of a generally valid rate mapping. G5-U6 verified the exact Long-tier tariff against all 76 per-call usage counters in one Copilot session window; this is stronger arithmetic evidence than the earlier aggregate-only comparison but does not provide complete Raven project/task/account scope or prove an invoice. Its observed `maxPromptTokens` and peak input have different metric bases, so no utilization fraction is inferred from them. For Codex, Standard GPT-6 Luna rate estimates are not actual allowance withdrawals. The Copilot nano-AIU crosswalk remains provider-specific, not an invoice rule. Model capacity, client limits, observed per-request input and billing thresholds remain separate fields. Broader rate coverage and scoped historical calibration remain unassigned.

G5-U5 adds `raven_telemetry.budget_estimate.project_budget_estimates` as a read-only per-task projection over immutable usage rows. The caller must pass the exact `accepted_record_ids` selection. It reuses U2's replay/overlap decisions and U3's versioned estimate/reconciliation functions; explicit U4 context observations are summarized separately by exact scope. Only selected, retained, fully scoped persisted call/turn records are eligible. Conflicting same-turn rows are UNKNOWN and exact overlap duplicates are excluded. Estimates and measured totals remain separate, grouped by the full task scope, provider, model and unit; different provider units are never added together. Replaying a different rate snapshot changes the projection identity but cannot mutate source records or ledger balances. This is not a reservation/settlement path and does not authorize dispatch. The U6 Copilot evidence is not submitted to this projection because it lacks full Raven scope; a paired synthetic fixture only verifies projection arithmetic and same-record reconciliation.

## Ledger linkage and deterministic queries
The [central progress and resource guard](../Organization/contracts/Control-Plane.md#progress-and-resource-guard) consumes these normalized events and compatible time/usage deltas for bounded stop decisions; it does not estimate unknown credits or use a separate monitoring AI. `raven_core/budget.py` now has a pure, replayable reducer for the canonical budget invariant, including idempotent usage, UNKNOWN holds, overrun incidents, nested settlement and a deterministic estimator. Its fixture-driven tests are isolated code evidence; it does not yet persist, authorize or control dispatch. Durable ledger operation remains blocked on G2.
The authoritative per-task balances follow the [canonical task/ledger contract](../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting) and [Budget-Ledger schema](../Organization/contracts/Budget-Ledger.json). Telemetry event IDs support reconciliation, not issuance of new quota; only attribution to a uniquely identified reservation and compatible resource permits settlement. A session aggregate or ccusage import with ambiguous task attribution remains session/unknown; it must not be counted again alongside the same model calls. Query root, scope/subtree and agent-own usage separately, never add overlapping totals. Queries and rollups run in ordinary code against the one canonical ledger. No live ccusage integration is required, and no new provider calls are authorized.
