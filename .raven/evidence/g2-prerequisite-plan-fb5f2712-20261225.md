# Raven G2 Prerequisite Plan

## State

- Branch: `noranbits-exp/telemetry-bootstrap`
- Parent telemetry checkpoint: `82dfea2b1d64d510a39354001a853464719ca6a6`
- Source revision: `fb5f2712d71097e6a49a3cf9ff86c6a833636445`
- Offline G2 test-double checkpoint: `0b5d494471c9e659c7c24242a406e853645af49c`
- Status: real G2 implementation is BLOCKED, not partially implemented.

## Highest-impact gap

No production memory package, SurrealDB adapter, schema, migration, storage port or
database lifecycle exists in tracked Python source. `raven_core/` contains record
identity and capability helpers only.

Evidence:
- `.raven/generation-plan.json:220-280`
- `CONTINUE.md:15-25`
- `Knowledge-Builder/SurrealDB-PMB-Integration.md:76-111`
- `Architecture/Modules/memory.md:1-43`

## Exact prerequisites

1. Resolve the engine/source version.
   - Pinned gitlink: NoranBits/surrealdb
   - Exact pin: `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619`
   - Contract also refers to SurrealDB 3.0/Python SDK 3.0.0 and engine 4.0.
   - Public pinned commit metadata declares crate `4.1.0-nightly`.
   - Compatibility is UNKNOWN until exact engine and SDK matrix is verified.

2. Resolve license.
   - Pinned LICENSE is SurrealDB BSL 1.1.
   - Licensed Work identifies SurrealDB 3.0.
   - Additional Use Grant forbids use as a Database Service for third parties that
     allow schema/table control.
   - License compatibility for the intended local project use requires review.

3. Select one isolated setup source.
   - Candidate: pinned SurrealDB source/SKV or a verified Windows artifact.
   - Exact SDK package/version and package hashes remain UNKNOWN.
   - No download or install is authorized now.

4. Implement one provider-neutral memory/storage port.
   - One project-local `.raven/state/memory/`.
   - One canonical SurrealDB backend only.
   - No SQLite/LanceDB/PGlite truth store.
   - Scope, project, workspace, revision, request ID and expected version on writes.

## Required bounded experiment

Run no broader system before this isolated G2 gate passes:

- write one fixture record and exact source/evidence relation;
- close and reopen from a separate process;
- replay the same request ID and read back one record;
- stale expected-version write rejects;
- concurrent expected-version writes yield exactly one success and one conflict;
- inject failure into record/head/edge/outbox commit;
- verify no partial state;
- verify close/reopen and export/readback.

Positive criteria: exact IDs, source hashes and scope recover; replay is
idempotent; stale/conflicting writes preserve the existing head; rollback leaves
no partial record, edge or outbox.

Failure criteria: missing engine/SDK/license evidence, ambiguity, partial commit,
scope leakage or stale overwrite blocks G2 and dependent G3/G6/G7.

## Deferred gates

- G2 real persistence: BLOCKED.
- G3 retrieval/database: BLOCKED on G2.
- G6 integrated flow: BLOCKED on G2/G3/G4/G5.
- G7 host attachment: NOT AUTHORIZED.
- Automatic G0-G7 generation: NOT READY.

## Compatibility clarification

The required final engine remains NoranBits/surrealdb pin
`1b73f91bc12f462ba6eb9cd792d3e8f3336fb619`; upstream SurrealDB v3.0.0 is only
a diagnostic candidate. It must not silently replace the required fork.

Documented facts:

- Pinned source Cargo metadata: `4.1.0-nightly`, Rust `1.95`.
- SDK candidate: `surrealdb==3.0.0`, tag/commit
  `v3.0.0` / `85cbd64abbd419d017426f6e46773805afa8f969`,
  Python `>=3.10`, Apache-2.0.
- SDK v3.0.0 documents remote support for SurrealDB 2.x/3.x/4.x and embedded
  SurrealDB 4.0. It has an embedded extra pin `surrealdb-embedded==3.0.0`.
- SDK v3.0.0 documents `BEGIN`/transaction APIs, `CANCEL`, `COMMIT`, `db.batch`
  transaction batching and reconnection behavior.
- SDK v3.0.0 says HTTP/embedded sessions and transactions are unsupported;
  client-side cancellation does not prove server rollback.
- SDK v3.0.0 has no verified native Raven CAS primitive. `expected_version`
  remains an application transaction invariant until exact version-matched
  SurrealQL is tested.
- Diagnostic Windows artifact: `surreal-v3.0.0.windows-amd64.exe`,
  SHA256 `c88b107dceefab47b95bb3a3bc837f428242605b71c3bf55d930ae6e1c4dc7d4`.
- No pinned-fork published Windows binary/hash was verified.

Unknown compatibility facts:

- Pinned 1b73/SDK 3.0.0 interoperability: UNKNOWN; source indications exist,
  but no real pair test exists.
- Exact engine/SDK package matrix and transitive dependencies: UNKNOWN.
- Native or SurrealQL CAS syntax: UNKNOWN until versioned testing.
- Pinned-fork license applicability to the final local/host use: review required.
- Exact pinned-fork Windows binary/hash: UNKNOWN.

Smallest real test after approved dependency access:

1. Use a disposable namespace/database and one local nonsensitive fixture.
2. Start the selected engine on Windows or in embedded mode only after the
   exact engine/SDK pair is reviewed.
3. Create/write/read/close/reopen one canonical record and evidence relation.
4. Replay the same request ID and verify no duplicate version/outbox.
5. Rejected stale expected-version write and exactly-one-winner concurrent
   expected-version pair.
6. Inject an induced rollback/commit failure and verify no partial
   record/head/edge/outbox state.

These steps remain approval-blocked. They have not been downloaded, installed,
executed or run.

## Repo-local reproducible setup audit

### Audit state and consumers

- Revision audited: `fb5f2712d71097e6a49a3cf9ff86c6a833636445`.
- The root worktree was clean before setup preparation.
- `START.md` validates launch, inventories exact source/capability state, resolves
  missing capabilities and reserves `.raven/state/memory/` for the eventual
  selected local backend.
- `Architecture/Generation-State-and-Handoff.md` requires every later gate to
  verify revision, source and capability scope before reuse. Its G2 transition
  requires exact SDK/engine/license verification, restart proof and idempotent
  cutover before canonical-state claims.
- `Knowledge-Builder/Question-Trees.md` is the canonical question and evidence
  record. `raven_core/records.py:14-15` permits `QUESTION`, `LESSON` and
  `PROCEDURE` record kinds, but `raven_core/` has no implemented question lookup,
  stale-question invalidation or memory-backed lesson consumer.
- Existing tests verify generic record identity/evidence and rank fusion only.
  They do not test question consultation, prerequisite reuse, revalidation or a
  per-new-system gate. This behavior remains design-only/UNVERIFIED.

### Declared source inventory

All four sources are owner-declared gitlinks in `.gitmodules`; none was changed:

| Local path | Exact source | Recorded HEAD | Initialized status |
|---|---|---|---|
| `References/Crawl4AI` | `https://github.com/NoranBits/crawl4ai.git` | `7fc14a5a715636cebb0cb1620be55b292f3db910` | clean; initialized; no nested submodule |
| `References/PMB` | `https://github.com/NoranBits/pmb.git` | `0254fa12b6c0918649743cebd7d1e629bcdf86f9` | clean; initialized; no nested submodule |
| `References/Pseudo-Atlas` | `https://github.com/NoranBits/Pseudo-Atlas.git` | `7f4dd29730a9a06b094765748c401f114e9e806a` | clean; initialized; no nested submodule |
| `References/SurrealDB` | `https://github.com/NoranBits/surrealdb.git` | `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` | clean; initialized; no nested submodule |

Observed checked-out working-tree file totals (excluding the parent worktree's
shared submodule Git object stores) are 28.45 MB, 41.56 MB, 0.55 MB and 86.65 MB
respectively. No `--remote`, gitlink rewrite, push or merge was used.
Initialization is source acquisition only; no downloaded source was executed
or installed.

### Exact G2 candidates and build prerequisites

- **Required engine source:** `References/SurrealDB` at
  `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619`; source still takes precedence over
  an upstream binary. `Cargo.toml:62-67` declares `4.1.0-nightly`; the embedded
  crate is `4.1.0-nightly` at `Cargo.toml:89`. `rust-toolchain.toml` requests
  Rust `1.95`, `rustfmt`, `clippy` and the `wasm32-unknown-unknown` target.
- **Windows source-level indication:** `.github/actions/build-windows/action.yml`
  defines an `x86_64-pc-windows-msvc` build with `cargo build --locked`, default
  features, optional `jwks`, vcpkg integration, release mode and a generated
  SHA256 text artifact. `.cargo/config.toml` adds static CRT linker flags. This
  is build guidance, not a published pin-specific executable or hash.
- **SDK candidate only:** `surrealdb==3.0.0`, candidate tag
  `85cbd64abbd419d017426f6e46773805afa8f969`, Python `>=3.10`, Apache-2.0,
  with `surrealdb-embedded==3.0.0`. It is not installed or verified against the
  pinned 4.1 nightly source.
- **Diagnostic engine candidate only:** upstream
  `surreal-v3.0.0.windows-amd64.exe` with recorded SHA256
  `c88b107dceefab47b95bb3a3bc837f428242605b71c3bf55d930ae6e1c4dc7d4`.
  It does not replace the required fork.
- **Local interpreter tooling observed:** Python `3.12.7` through the Windows
  `py` launcher at the environment's `.python-runtime`, `uv 0.12.5`, and Git
  `2.56.1`. A bare `python`, `pip`, Poetry, Cargo/Rust, Rustup, CMake, Clang,
  MSVC `cl`, and MSBuild were not available on PATH. Visual Studio/vcpkg
  availability remains UNKNOWN because no build discovery or installation was
  performed.

### Review-only setup draft

The non-executing machine-readable candidate is
`.raven/g2-dependency-setup.example.json`. It is not referenced by bootstrap or
generation code, does not install anything, and has no authority to select a
dependency. Its required source remains the initialized fork. SDK, artifact,
protocol and license compatibility are candidates or UNKNOWN.

Proposed isolated paths, not yet created:

| Purpose | Path |
|---|---|
| Disposable dependency lock/build/cache inputs | `.raven/cache/g2-dependency/` |
| Local virtual environment, if approved | `.raven/cache/g2-dependency/venv/` |
| Pinned-source build output, if approved | `.raven/cache/g2-dependency/surrealdb-build/` |
| Probe database | `.raven/state/g2-dependency-probe/` |
| Run manifest and JSONL evidence | `.raven/runs/<approved-g2-run-id>/` |
| Canonical runtime target only after G2 acceptance | `.raven/state/memory/` |

### Smallest next gated step

After dependency access and license/package review are explicitly approved,
create only the isolated cache/run directories and record an exact toolchain
and dependency fingerprint. Then choose one route:

1. build the pinned fork from `References/SurrealDB` with its locked Rust
   graph, or
2. prove a separately approved SDK/embedded artifact is byte-for-byte and
   behaviorally compatible with the required pin.

No install, build, service startup, SDK download, database creation or
compatibility execution occurred in this audit. Exact CAS/transaction syntax,
rollback proof, concurrent-write behavior, package hashes, Windows pinned-fork
artifact hash and final license applicability remain UNKNOWN/UNVERIFIED.
