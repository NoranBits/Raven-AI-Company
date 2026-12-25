# Milestone: G2 usage measurement integration

Structured data: `milestone-g2-usage-measurement.json` (same folder).

## Decisions

- The G0 lifecycle is the only host collector; usage is persisted as EVENT records in the G2 port, keyed by record ID so restarts replay instead of duplicating.
- Unknown values are never summed as zero; snapshots never count toward incremental totals.
- G3 route comparison is deferred in this phase.

## Results

- In-run measurement window: 0 incremental calls, delta 0, consistent with the session baseline (`MATCH`).
- Session cumulative (authorized log, read-only): 15 checkpoints matched their call totals; no compaction yet.
- Deterministic unit tests: 9 OK. Live persistence (loopback server, pinned engine): 9 OK, including replay, reopen, and the real journal.

## Failures

- None in the final runs. An earlier stderr message from the runner was progress output, not a failure.

## Unknowns

- Per-task, agent and role attribution; cost per accepted result for this window; compaction usage.
- Budget enforcement, coordinator notification, model qualification, and G3 comparison were not implemented.

## Next steps

1. Wire budget ledger enforcement with budget-exhaustion tests.
2. Add coordinator notification on lifecycle completion or failure.
3. Run the G3 route comparison on identical fixtures with measured resource use.
