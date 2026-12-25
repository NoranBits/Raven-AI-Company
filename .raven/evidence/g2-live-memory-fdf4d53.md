# Raven G2 live memory evidence (SurrealDB pin 1b73f91)

## Identity

- Branch: `noranbits-exp/telemetry-bootstrap`; checkpoint `fdf4d5341abf72c6933e42a28fd5da6887f54f9d` (uncommitted G2 changes on top).
- Engine source: `References/SurrealDB` at `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` (`Cargo.toml` 4.1.0-nightly; `--locked`). License BUSL-1.1 + Additional Use Grant; legal review still required before any distribution.
- Toolchain: Rust/Cargo `1.95.0` (pinned by `rust-toolchain.toml`); MSVC 14.52.
- SDK: `surrealdb==3.0.0` (Apache-2.0), Python 3.10.6 venv in `.raven/cache/g2-dependency/venv`; wheel SHA256 and versions in ignored `.raven/cache/g2-dependency/lock.json`.

## Build

- Command: `cargo +1.95 build --release --locked --target x86_64-pc-windows-msvc -p surreal-db --bin surreal` (default features, existing target cache).
- Exit 0; duration 3933.3 s (65.5 min); log `.raven/cache/g2-dependency/build-fdf4d53.log` (ignored).
- Binary `surreal.exe` 124.5 MB, SHA256 `B3B6AD7FBD58EF8D8E94AB0F7F50DD7005C53E111E7FBB57FA38D6C39B8CF7FF`, reports `4.1.0-nightly for windows on x86_64`.
- Resources during build: RAM free fell to 2.8 GB of 23.9 GB during the final link; C: free about 53 GB.

## Server and SDK check

- `surreal start` bound to `127.0.0.1:8011` only, `surrealkv://` disposable path under `.raven/state/g2-dependency-probe/` (ignored). Credential in ignored file, passed by env.
- SDK connect, signin, `use`, version: `surrealdb-4.1.0-nightly`.
- Transaction probe: two-statement commit applied together; `THROW` inside `BEGIN/COMMIT` rolled back the write; `batch()` THROW also rolled back.

## Port and tests

- `raven_memory/surreal_port.py`: one SurrealQL transaction per commit; request replay pre-check; head CAS compared inside the transaction; version, head, edges, request and outbox written together; root-cause error extraction; canonical JSON stored and re-verified on read.
- `tests/test_memory_live.py`: 10 live tests (write/readback, replay, request-ID reuse, stale/missing CAS, concurrent CAS with two connections, rollback after outbox fault, cross-scope denial, evidence/lesson/edge persistence, exact retrieval with scope). Each test uses a fresh, removed database.
- Live result: `Ran 10 tests ... OK` (venv, SDK 3.0.0 against 4.1 nightly).
- Restart check: `write` phase in one process; server stopped by PID; restarted on same data path; `read` phase in a new process: versions verified, head = v2, lesson evidence preserved, exact lookup returns both versions (history included).
- Regression: Python 3.11.18 full suite `Ran 118 tests ... OK (skipped=28)`; memory live tests skip as BLOCKED without SDK/server. Pre-existing: `raven_knowledge` needs Python 3.11+ (`tomllib`); the 3.10 venv/system `py -3` fails those two modules, unrelated to G2.
- Server stopped by PID; port 8011 no longer listening.

## Gaps and caveats

- `search_exact` returns all non-stale versions with the anchor, including history; head-only retrieval is not implemented yet.
- `_fault` is a test-only injection parameter inside the production port; it inserts a fixed `THROW` only.
- Concurrent-CAS outcome classification relies on SDK/engine error text (`conflict`/`retry`); verified once against this pair.
- Engine/SDK pairing is tested for the features used only; not a full compatibility claim.
- Stored data is synthetic; no project, private, or host data was used.
- Not done: G3, push, merge, stable-branch changes, host activation, production migration.
