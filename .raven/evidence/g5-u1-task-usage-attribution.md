# G5-U1 task usage attribution

Status: `DONE_LOCAL_FOCUSED`
Scope: one deterministic local normalizer for an explicitly correlated Codex desktop cumulative-counter window. No service, provider call, network, install, host activation, push or merge.

## Implementation

`raven_telemetry.usage.codex_token_window` accepts start/end `token_count` metadata only when both boundaries carry matching session, stream, task and turn IDs. It differences cumulative counters into one stable `turn_usage_delta` event. Missing identity is refused; missing counters, resets and inconsistent subsets remain UNKNOWN. The record carries model and reasoning-effort metadata when explicitly supplied, a bounded counter-window hash, end timestamp and duration. It retains no raw event content.

Input includes cached input, and cached input remains a subset metric. Output includes reasoning, and reasoning remains a subset metric. Codex desktop does not report cache-write or billed cost in this contract, so both remain unknown. The event uses `turn_token_usage`, outside the existing nano-AIU G5 budget bridge; no token-to-credit conversion or billed-usage claim is made. `raven_memory.usage` now includes the event kind in its deterministic incremental packet/aggregate contract.

## Verification

No matching authorized local liaison metadata file was present in the bounded `.raven/evidence`, `runs`, and `.raven/runs` usage/log search, so the real-turn values below are an owner-supplied acceptance vector only, not independently collected host evidence:

- Input: 5,728,628; cached input: 5,506,748; derived uncached input: 221,880.
- Output: 25,681; reasoning subset: 17,133; cache-write: UNKNOWN; billed nano-AIU/UI credits: UNKNOWN.
- Owner-supplied window duration: 538.012 seconds. The deterministic fixture uses matching boundary timestamps for this duration.

The focused fixtures check cumulative subtraction, replay identity, duplicate aggregation/packet deduplication, explicit model/effort, input/cache and output/reasoning subset semantics, missing counters, counter reset, wrong task/turn, and missing stream identity. CPython 3.11 command:

```text
python -m unittest tests.test_usage tests.test_usage_budget -v
```

Result: **19 passed** in 0.121 s. This includes the existing normalization and budget-bridge tests plus the new cumulative-window, replay, identity, reset/missing-counter, and token-only-not-charged regressions. `git diff --check` passed. No live session was read. Provider usage and actual credit/allowance delta: `UNKNOWN`.

## Boundary and next step

This creates replayable task-window token records when a trusted local metadata producer supplies exact correlation IDs. It does not collect desktop events live or prove host ownership/correlation by itself. It is not connected to a token-denominated budget resource or host dispatch enforcement. Dot review is the next step; N6 remains buffer-only. Proposed next local G5 milestone after review: deterministic overlap detection between Codex desktop windows and `codex_exec` turns, refusing ambiguous/double-counted sources when exact turn correlation exists and preserving UNKNOWN when it does not.
