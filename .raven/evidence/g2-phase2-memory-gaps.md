# Raven G2 phase 2 evidence: head-only retrieval, test-boundary fault hook, fail-closed CAS, migrations

## Identity

- Checkpoint: `e1c8733` (live G2 result, evidence `g2-live-memory-fdf4d53.md`); phase-2 changes are uncommitted until the following commit.
- Engine: NoranBits/surrealdb `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` (4.1.0-nightly), already built; not rebuilt in phase 2.
- `surreal.exe` SHA256 `B3B6AD7FBD58EF8D8E94AB0F7F50DD7005C53E111E7FBB57FA38D6C39B8CF7FF`, unchanged.
- SDK `surrealdb==3.0.0`, Python 3.10.6 venv (`.raven/cache/g2-dependency/venv`, ignored).

## Changes

- Default `search_exact` returns current heads only; `include_history=True` returns non-stale history. Head records now carry `anchor`, with a `head_anchor` index.
- Fault injection removed from the production signature; tests use a `FaultPort` subclass that adds one fixed `THROW` to the same transaction.
- Unrecognized engine errors raise `CommitFailed` (fail closed) instead of re-raising as a generic error. Only stale, duplicate and conflict/retry errors map to `MemoryConflict` subclasses.
- Migration versioning: `meta:schema` version, `MIGRATIONS` table, one atomic transaction per migration, and refusal to open a store with a newer schema (`MigrationError`).

## Commands and results

- Live suite (venv, SDK 3.0.0, server on 127.0.0.1:8011, fresh data directory): `python -m unittest tests.test_memory_live -v` -> `Ran 13 tests ... OK`.
- Restart check: write on database `g2_probe_v2` in one process; server stopped by PID (port closed); restarted on the same data directory (health 200); read in a new process. Result: versions verified, head = v2, lesson evidence preserved, default lookup = `[v2]`, history lookup = `[v1, v2]`.
- Regression (Python 3.11.18, live env set): `python -m unittest discover -s tests -v` -> `Ran 121 tests ... OK (skipped=31)`. Skips are the live tests that need the SDK in that interpreter, plus the earlier BLOCKED set.

## Limitations (still open)

- Legacy probe databases without `meta:schema` or anchored heads are not migrated; this phase used fresh databases only.
- Concurrency and conflict classification still depends on engine error text (`conflict`/`retry`/`already exists`); verified once against this engine/SDK pair.
- Distribution review of BUSL-1.1 for the engine remains open and is separate from this work.
- No production activation, no push, no merge, no G3.

## Usage

- Model and token cost: UNKNOWN (not attributable from this session's telemetry).
- Compute: one locked release build (previous phase, 3933 s); phase 2 used no rebuild, only test and server runs.
