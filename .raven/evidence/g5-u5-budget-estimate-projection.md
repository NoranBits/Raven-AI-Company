# G5-U5 read-only budget estimate projection

Status: `DONE_LOCAL_FOCUSED` — derived reporting view only. No ledger, reservation, service, provider, network, installation, host, push or merge action occurred. Provider usage/cost of this deterministic task: `UNKNOWN`.

## Implementation

Added `raven_telemetry.budget_estimate.project_budget_estimates` over the existing local contracts. The caller must pass an explicit `accepted_record_ids` set; unselected source rows are ineligible:

- Stable usage-event replay and U2 Codex same-turn overlap use `raven_memory.usage.aggregate` decisions. The projection makes a private copy for that aggregate's overlap check so string-valued provider costs can be compared without mixing/summing provider units; it consumes only the overlap result, never the temporary aggregate totals.
- Only explicitly selected, unique, exact-scope persisted Copilot calls and Codex turns are estimated. Same-turn exact duplicates are identified and excluded; conflicting/missing-identity overlaps are `UNKNOWN`. Snapshots, compactions and unsupported event kinds are counted as ineligible.
- U3's content-addressed rate estimator and same-record reconciliation remain the source of estimates and matches. Each row retains the measured-cost object separately. Estimates and measured totals are grouped by complete scope, provider, model and unit; incompatible actual units remain separately labeled and reconciliation is `UNKNOWN`.
- Explicit U4 `host_event.context_observation` rows are summarized by full scope. No context observations are inferred from token totals.
- The projection and source records are unchanged on replay. A different rate snapshot yields a different derived estimate/projection identity, without rewriting raw events or measured actuals. No ledger, budget bridge, reservation or settlement API is called.

## Verification

Existing CPython 3.11.18 command:

```text
python -m unittest tests.test_budget_estimate_projection tests.test_context_observability tests.test_rate_estimator tests.test_usage tests.test_usage_memory tests.test_usage_budget -v
```

Result: **52 run, 50 passed, 2 skipped** in 0.128 seconds. Both skips are existing G2 live-persistence cases that require the stopped loopback server and SDK. `git diff --check` passed.

The seven new deterministic tests cover the explicit acceptance-ID gate, paired synthetic estimated/actual MATCH and actual UNKNOWN, immutable source/replay, exact same-turn deduplication and conflicting overlap refusal, cross-provider units and task scopes, duplicate-ID conflict, aggregate-only historical evidence refusal, rate-version replay, and separate explicit context summaries/boundaries. The synthetic exact match checks arithmetic/reconciliation only; it is not a calibration sample.

## Historical evidence and limits

The later G5-U6 check verified a Dot-observed Copilot session window at per-call granularity, but the native rows still lack full Raven project/revision/run/task/provider-account scope required by this projection. Codex observations do not have matching actual withdrawals. Neither is fed into this API as a fabricated canonical record; `calibration_status` remains `INSUFFICIENT_REAL_SCOPED_SAMPLES`.

This projection is not a canonical budget ledger, does not reserve or settle spend, and cannot authorize dispatch. It does not claim Raven live usage collection, actual billing, calibrated rates, complete provider coverage or host enforcement. Existing G5 host/dispatcher blockers remain unchanged.
