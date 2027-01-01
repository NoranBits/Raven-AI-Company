# Raven Offline G2 Control Evidence

## Identity

- Source revision: `fb5f2712d71097e6a49a3cf9ff86c6a833636445`
- Branch: `noranbits-exp/telemetry-bootstrap`
- Parent telemetry checkpoint: `82dfea2b1d64d510a39354001a853464719ca6a6`
- Scope: standard-library test-double for G2 commit semantics; no database.

## Executed test-double

`InMemoryG2Port` in `tests/test_records.py` models:

- immutable record versions
- conditional record-head updates
- stable request-id replay
- one durable outbox receipt
- stale expected-version denial
- concurrent version conflict preservation
- failed commit with no partial outbox

This is explicitly a test double. It is not a canonical store, SurrealDB adapter or persistence implementation.

## Contract sources

- `raven_core/records.py:65-145`
- `Organization/contracts/Task-and-Memory.md:5-12`
- `Organization/contracts/Task-and-Memory.md:21-37`
- `Knowledge-Builder/SurrealDB-PMB-Integration.md:90-107`
- `.raven/generation-plan.json` G2 acceptance: exact version, replay, concurrency, atomic abort and reopen.

## Commands and results

- `py -m unittest tests.test_records.G2MemoryBoundaryTests tests.test_records.RecordTests -v`
- Exit `0`
- Ran `11` tests in `0.053s`
- Passed: commit/readback, idempotent retry, stale expected-version rejection, concurrent conflict, no partial outbox, canonical identity/scope/tampering.

## Failure evidence

No runtime failure occurred in the final G2 test set.
The earlier malformed G2 hash and G5 command syntax failures remain preserved historical failures, not this test-double result.

## NOT RUN / unresolved

- Real SurrealDB engine/SDK and license compatibility
- Persistent schema and migration
- Independent-process reopen
- Real atomic transaction/outbox
- Actual concurrent database writes
- Retrieval and evidence ingestion
- Live host usage collection

The SurrealDB version claim remains unresolved: the pinned commit declares `4.1.0-nightly`, while Raven integration text refers to SurrealDB 3.0/Python SDK 3.0.0 and engine 4.0.
