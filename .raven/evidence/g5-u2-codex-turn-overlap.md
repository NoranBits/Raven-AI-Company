# G5-U2 Codex turn usage overlap

Status: `DONE_LOCAL_FOCUSED`
Scope: one deterministic aggregation guard for explicitly scoped Codex desktop token windows and `codex_exec` turn records. No live session collection, service, provider call, dependency, host action, push or merge.

## Change

Codex `turn.completed` / `turn.failed` normalization now preserves an explicit envelope `turn_id` when present. `raven_memory.usage.aggregate` includes both incremental Codex turn kinds and reconciles them within the same provider account, session and stream:

- Disjoint explicit turn IDs remain independent and add once.
- Matching same-turn records with identical scope, model, typed counters, input basis and cost unit/value keep one aggregate source (desktop preferred). Both source records remain in the packet-ready/raw record list.
- Conflicting same-turn values or scope/model, repeated same-source turn records that differ, or mixed sources without explicit turn IDs are excluded and surfaced under `_overlap` with status `UNKNOWN` and opaque record IDs only.
- Exact replay of the same stable record ID remains idempotent. `cost_per_accepted` returns `UNKNOWN` when overlap is unresolved.

The G5 budget bridge was not changed: desktop `turn_token_usage` remains outside nano-AIU metering, provider cost units are untouched, and unresolved Codex usage cannot be represented as a measured credit charge. The exact Codex `turn_usage` unit path remains as existing ledger behavior; no conversion was introduced.

The first focused run exposed that `turn_usage` from `codex_exec` was not included in the memory incremental-kind set, so the proposed overlap guard could not see both sources. The confirmed defect was fixed by including `turn_usage`; the focused rerun then passed.

## Verification

```text
python -m unittest tests.test_usage tests.test_usage_memory tests.test_usage_budget -v
```

Final result: **34 tests run, 32 passed, 2 skipped** in 0.129 s. The two existing live-persistence cases remained skipped because they require the G2 loopback server and SDK; no service was started. Focused synthetic cases cover exact same-turn deduplication and packet preservation, disjoint-turn addition, conflicting same-turn counters, missing turn ID across mixed sources, replay, and existing counter reset/scope-mismatch behavior. `git diff --check` passed.

No native session data was read or collected for this task; actual token and credit deltas are `UNKNOWN`. Provider usage/allowance delta is `UNKNOWN`.

## Context observability and next step

The future G5 plan/evidence now requires separate fields for effective model context window or client max-prompt limit, per-call and peak input/utilization, model/mode/speed/reasoning effort, compaction/reset, and pricing-tier threshold crossing. Observed Dot metadata includes Copilot `maxPromptTokens=872,000`, peak input `516,285` (59.21% of that limit), and Codex native effective window `258,400`, peak input `244,477` (94.61%). These are read-only external metadata observations; they were not collected by Raven in this task. Model capacity, client limit, observed input and pricing tier stay distinct.

Proposed next G5-only slice, pending review: a small deterministic context-boundary metadata fixture/validator preserving per-turn limit, peak and compaction/reset evidence. Issue #5 rate estimation remains planned and unassigned; N6 remains buffer-only.
