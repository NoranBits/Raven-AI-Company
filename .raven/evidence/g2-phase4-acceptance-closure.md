# Raven G2 phase 4 evidence: acceptance closure (bootstrap, snapshot, bounded queue, procedure recovery)

## Revisions

- Base: `340bef3` (phase 3 docs). Classification-only commit: `86768c3`. Operations commit: recorded in git log as `docs/feat(memory): G2 operations`.
- Premature G3 slice preserved, not committed: `C:\Users\nono\.copilot\session-state\d20074e4-49bb-4a41-a1c5-e5f8e4391839\files\g3-premature-slice.patch` (reverse-applies cleanly).
- Engine: `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` (4.1.0-nightly), existing binary, SHA256 `B3B6AD7FBD58EF8D8E94AB0F7F50DD7005C53E111E7FBB57FA38D6C39B8CF7FF`. No rebuild.
- SDK `surrealdb==3.0.0`, Python 3.10.6 venv (ignored).

## Decisions

- Structured CAS classification: `ThrownError` (our `STALE_EXPECTED_VERSION`), `AlreadyExistsError`, `QueryError.is_transaction_conflict`; everything else fails closed as `CommitFailed`.
- Legacy probe migration not built: probe stores are disposable; no canonical Raven data exists.
- Schema migration v2 adds `write_queue` (v1 -> v2 upgrade exercised by the restart check).
- Operations live in `raven_memory/operations.py` on top of the existing port; no second store.

## Acceptance items and tests

1. Bootstrap import and cutover (`test_operations_live`): positive import and cutover; idempotent replay (`replayed=2`, no duplicate versions); no overwrite of a different head (conflict reported, head unchanged); empty batch; cutover refused before import; interrupted import recovers without duplicates.
2. Snapshot export and verified restore: round trip with identical manifest and head; tampered snapshot refused; non-empty target refused; empty-store boundary; restored store replays an original request ID without duplicating.
3. Bounded durable write queue: positive drain; capacity boundary and backpressure (`QueueFull`, then accepted after drain); duplicate enqueue -> `DUPLICATE`; stale write -> `REJECTED` (not retried); unrecognized failure stays `PENDING`, then new connection completes once; three failures -> `FAILED`; commit-then-crash-before-mark replays, no duplicate.
4. Maintenance procedure recovery: a `PROCEDURE` record with exact source path and evidence survives snapshot restore, bootstrap replay and queue drain with one head and one logical identity.

## Results

- Live memory suite (`tests.test_memory_live`, loopback server): `Ran 13 tests ... OK`.
- Live operations suite (`tests.test_operations_live`): `Ran 16 tests ... OK`.
- Server-restart check (`.raven/state/.../restart_ops.py`, persistent database `g2_restart`): write phase (enqueue `QUEUED`, bootstrap `imported=1`), server stopped by PID, restarted, read phase in a new process: drain `done=1`, bootstrap replay `replayed=1` (no duplicate), cutover recorded, queue row `DONE`, record versions `2`, schema version `2`, snapshot verified (manifest `d7040f2cc77da92b435a9b7f22caeb74a6fd376a992af6ab0bb897e0f0e4c436`).
- Python 3.11.18 full suite: `Ran 137 tests ... OK (skipped=47)`; live tests skip there because the SDK is absent.

## Status

- G2 local internal acceptance (generation-plan items above, on the pinned engine): PASS with the tests listed.
- Open, separate from G2 acceptance: BUSL-1.1 distribution review of the engine; no push, merge, or production activation.
- G3 is not started in this phase.

## Usage

- Model and token cost: UNKNOWN (not attributable). Compute: test and server runs only; no rebuild.
