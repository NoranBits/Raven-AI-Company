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
