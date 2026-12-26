# G5-U3 deterministic cost estimate and reconciliation

Status: `DONE_LOCAL_FOCUSED` — bounded pilot only. No provider model calls, service start, host activation, network, install, push or merge occurred.

## Scope and implementation

`raven_telemetry.rates` contains immutable, content-addressed rate snapshots retrieved 2026-12-26 for exactly:

- Copilot GPT-6 Luna Standard (per-call input through 272,000) and Long (above 272,000), using the documented uncached/cache-read/cache-write/output USD rates and $0.01 per GitHub AI credit.
- Codex/OpenAI GPT-6 Luna Standard speed, using 2.5/0.25/12.5 ChatGPT credits per million uncached/cached/output tokens. Cache-write has no separate charge in this rate card.

The estimator accepts one explicitly scoped call/turn, partitions inclusive input once, and never adds reasoning (validated as an output subset). It uses Decimal arithmetic and a deterministic estimate identity bound to the source record and rate snapshot. Aggregate/snapshot kinds, missing account scope or token basis, unsupported model, unavailable speed, malformed counters and unresolved U2 overlap return `UNKNOWN`. Callers must pass `overlap_status="ACCEPTED"` after aggregation validation when that check is relevant; `UNKNOWN` overlap is refused. No API combines estimates or provider units.

Actual reconciliation requires the same stable record ID, exact scope/provider/model and unit. It reports `MATCH`, `MISMATCH`, or `ZERO_ACTUAL`; an unavailable or incompatible actual remains `UNKNOWN`. Absolute error is reported, relative error is guarded when actual is zero. Estimates are never represented as actual ledger charges.

Copilot's `nano_aiu` comparison uses the explicitly provider-specific 1,000,000,000 nano-AIU per GitHub AI credit crosswalk recorded in prior Dot-observed one-window evidence. This is a local observed arithmetic basis, not an invoice rule. The 76-call Copilot aggregate is not fed to the per-call estimator because its individual context-tier assignments are unavailable. Codex pricing estimates remain in ChatGPT/OpenAI credits and are not converted to nano-AIU or GitHub credits.

## Verification

Command (existing CPython 3.11.18):

```text
python -m unittest tests.test_rate_estimator tests.test_usage tests.test_usage_memory tests.test_usage_budget -v
```

Final result: **39 run, 37 passed, 2 skipped** in 0.121 seconds. The skips are existing G2 live-persistence tests requiring a loopback service; no service was started. Tests cover both Copilot threshold sides, exact arithmetic and same-unit match, explicit Codex Standard speed, reasoning subset handling, missing/aggregate/overlap/scope/tier refusals, actual UNKNOWN/zero/mismatch/incompatible units, and deterministic recalculation under a changed rate version without model inference. Existing U2 overlap tests also passed. `git diff --check` passed.

An initial focused run exposed a confirmed internal token-category key mismatch (`input_uncached` versus `uncached_input`); the mapping was corrected before the final passing run. No other code changes were made for this slice.

## Limits and usage

Rates cover only these two exact provider/model plans and the listed modes. No historical per-call Copilot tier reconstruction, generalized credit crosswalk, live billing verification, calibration dataset, learning policy, G5 ledger connection or pre-dispatch enforcement is claimed. Dot-observed Codex actual withdrawals remain `UNKNOWN`; the Copilot aggregate match is one read-only observation, not Raven collection. Provider/model usage and allowance delta for this deterministic task: `UNKNOWN`.

Sources and external observations: [official GitHub Copilot pricing](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing), [official ChatGPT rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business), and [read-only observations](g5-credit-estimator-observation.md).
