# Raven G0 Telemetry Bootstrap Evidence

## Identity

- Source revision: `fb5f2712d71097e6a49a3cf9ff86c6a833636445`
- Parent: `1a638ff9abd8256b2378f1ee73f424560ae29bb5`
- Branch: `noranbits-exp/telemetry-bootstrap`
- Scope: offline supplied Copilot-shaped baseline/snapshot and call test events only.

## Copilot host availability

- Raven documents `assistant.usage` per-call events and `usage_metrics_snapshot` cumulative session/model snapshots.
- This host exposed no authorized direct event stream to the local normalizer during this step.
- No live subscription or network connection was established.
- Missing host capture is BLOCKED/UNKNOWN, not guessed measurement.
- Manually observed UI session values may be retained as session-only evidence; they are not per-run usage and are never added to call/turn totals.

## Implemented improvement

- Reused `raven_telemetry.usage` and `raven_telemetry.summary`.
- Added explicit `baseline: true` handling for Copilot-shaped usage snapshots.
- Baselines are normalized as session/model snapshot records, not deltas.
- Subsequent `assistant.usage` records remain incremental call records.
- Stable duplicate IDs remain deduplicated by existing summary behavior.
- Restart replay of the same baseline is deduplicated.
- Missing usage remains null/unknown.

## Tests

Command:

- `py -m unittest tests.test_usage -v`
- Exit `0`
- Ran `12` tests in `0.487s`

Added cases:

- Initial baseline plus subsequent delta and missing usage.
- Duplicate/restart replay of the same baseline.

Existing cases preserve Copilot snapshot separation, unknown usage and cumulative model breakdown behavior.

## Limitations

- No UTC/monotonic lifecycle is automatically generated from the host.
- No actual host baseline was captured.
- No historical 9.27 credit or token values were fabricated.
- No ledger, RAG, database or live event flow was created.
- G2 remains unstarted.
