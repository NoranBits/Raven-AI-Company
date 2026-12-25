# Raven G2 phase 3 evidence: CAS classification, acceptance gap check, premature G3 slice (uncommitted)

## Revision

- Base commit: `48c87c2` (phase 2). Phase 3 code is uncommitted in the working tree.
- Engine: `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` (4.1.0-nightly), existing binary, SHA256 `B3B6AD7FBD58EF8D8E94AB0F7F50DD7005C53E111E7FBB57FA38D6C39B8CF7FF`; no rebuild.
- SDK `surrealdb==3.0.0`, Python 3.10.6 venv (ignored).

## CAS classification

- Structured classification replaces substring matching: `ThrownError` with our `STALE_EXPECTED_VERSION` text -> `StaleVersion`; `AlreadyExistsError` -> replay or `RequestReused` or `MemoryConflict`; `QueryError.is_transaction_conflict` -> `MemoryConflict`; any other error -> `CommitFailed` (fail closed, nothing published).
- Live focused suite (`tests/test_memory_live.py`, 16 tests, loopback server, fresh database per test): `Ran 16 tests ... OK`. Covers stale and missing CAS, two-writer CAS, injected and unrecognized errors with rollback, replay, cross-scope denial, and the G3 slice below.

## Legacy migration

- Not required. Probe stores are disposable and no canonical Raven data exists. Migration machinery was not built beyond v1 versioning.

## Acceptance gap (generation-plan G2)

- Covered by live tests: write/read, close/reopen across processes, atomic abort, stale CAS rejection, cross-scope denial, idempotent replay, one store, concurrent CAS.
- NOT covered: bootstrap evidence import and verified cutover (`memory.bootstrap_cutover_replay`), backup/export, bounded write queue, maintenance-procedure recovery after replay. G2 is therefore NOT fully passed.

## Premature G3 slice (uncommitted, not accepted)

- Added `search_lexical` (substring match over canonical record text, heads only by default), `citation()`, and three tests (known answer with citation, stale history and unanswerable query, unauthorized scope). Results: passing in the 16-test run.
- This started G3 before G2 acceptance, contrary to the gate. Not checkpointed; keep or discard by owner decision.

## Regression

- Python 3.11.18, `python -m unittest discover -s tests -v`, live env set but SDK absent there: `Ran 124 tests ... OK (skipped=34)`.

## Usage

- Model and token cost: UNKNOWN (not attributable). Compute: test and server runs only.

## Development log

- No existing development log file was found in the repository; this file serves as the G2 milestone summary.
