# G6 local integrated acceptance — PARTIAL_LOCAL_SYNTHETIC

## Revision and local dependencies

- Stacked base: PR #6 head `5b6e43d901030040da23033069a1ff5e093ad059` on branch `codex/g4-cpp-helloworld-blind`; base branch is not `main`.
- G6 starting revision for this correction: `c7c4abd2aed8c499f8dbc180927e8c4255836e58`, branch `codex/g6-integrated-raven-local`.
- Pseudo Atlas gitlink and checked-out HEAD: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Existing interpreter: Python `3.11.18`; installed `surrealdb==3.0.0`, `tree-sitter==0.25.2`, and `tree-sitter-cpp==0.23.4`. No SDK connection or server was used. Atlas source was materialized from the already-present exact local G4 checkout; no network or dependency installation.

## Implemented path

`raven_runtime.integrated.run_local_integrated_acceptance` loads an explicit local `.raven/project.json`, runs the existing pinned Atlas `flow.ingest`, validates its artifacts with `flow.load`, imports the resulting records through existing `import_bootstrap`, and retrieves through the existing `DurableRetriever`. The integration test injects an in-memory G2 port. It is a test double, not a SurrealDB implementation or transaction proof.

The runner reads only sources listed in scoped canonical records using the existing project reader. It binds the exact `records.jsonl` byte snapshot it imports to the digest accepted by `flow.load`, verifies each canonical packet and scope before any import write, then forwards that scope through the bootstrap boundary. Refused/stale source reads become a structured `BLOCKED` / `UNKNOWN` result. A simulated success requires Atlas `READY`, a verified source-backed citation, and one eligible `ESTIMATED` projection row for the expected synthetic usage record. A missing-symbol query returns `BLOCKED` / `NO_VERIFIED_SOURCE_CITATION` and stores an `UNKNOWN` continuation record.

| Component | Result in this run |
| --- | --- |
| Project discovery/scope | Actual local manifest and project-reader path, fixture only |
| Atlas ingestion | Actual pinned local adapter, preflight `READY` |
| G2 import/retrieval backing | In-memory test port; no durable store |
| G3 search/citation checks | Actual `DurableRetriever` over that test port and local bytes |
| G5 cost projection | Actual estimator over synthetic unreported usage |
| Work result | Synthetic fixture outcome; no execution or host dispatch |
| Billing/enforcement | Billing `NOT_OBSERVED`; host enforcement `NOT_TESTED` |

## Focused result and measurements

Correction evidence invocation: `python -m unittest tests.test_integrated_local -v` with the existing Python 3.11.18 venv. Result: **6 tests passed**. The suite covers the positive source-backed simulated result and missing-evidence block, complete-batch scope prevalidation, post-`flow.load` artifact alteration, Atlas unavailable, missing/unknown/empty estimate projections, and a refused changed-source read. The evidence-output environment flag was not enabled, so this run records test outcomes rather than new performance/artifact measurements.

Successful fixture scope revision: `tree:4fab92df34d1323df671af4e0b6d4e78d8f28150861939347a6b17f65216658f`.

- Outcome: `SIMULATED_COMPLETED`; retrieval `EVIDENCE_FOUND`; continuation record `d77479ac08b113c72790e232e1097212cb8d2d7c076b91c3ea8497be5444fb15`.
- Cost actual: `UNKNOWN` (`not_reported`). Cost estimate: `ESTIMATED`, `nano_aiu` `305000` from the pinned rate snapshot. This is a local estimate over a synthetic usage row, not a billed amount.
- Measurements: end-to-end `263,240,300 ns`; ingest `247,000,700 ns`; in-memory import `1,139,500 ns`; model calls `0`; provider cost `NOT_APPLICABLE`.
- Artifact SHA256: `coverage.json` `acb95821187d882db5a99680d06c4201736ad28c3529eba967245042f0bc0f98`; `inventory.json` `981de9a47968895e07adbb2aa867359c7c3d9ac7ffd9d224f469869b6c102f86`; `manifest.json` `e456a54636e75b77b986b80f8e004473a12b86ddb7f3c994d1354ff6cdcf4d81`; `records.jsonl` `1ef5ebd160eeaeccafe191639104eb999b5c4f94d158579d4563fb6bda1a2e2d`; `vectors.jsonl` `a2116f87e46d2b1e6e05890177ccfac1b201555ad419bbc0f544823bab61a880`.

Fail-closed fixture: retrieval `UNKNOWN`, zero verified hits, outcome `BLOCKED` / `NO_VERIFIED_SOURCE_CITATION`, continuation `UNKNOWN`; continuation version `bac59db98286744c810c085df16d3f190f3b0c0bdbcd7296ec88ed5601bd59c4`. Its run manifest SHA256 was `f1e4c841a59316d91faed2c101f09d9eb332f8f76b9145cd09aa9269060c572c`; other fixture artifact hashes matched the successful run above.

An initial attempt found that the new Git worktree had an uninitialized Atlas submodule. The test used the exact local pinned checkout and passed; the superproject gitlink stayed unchanged. PR #7 remains stacked on the older PR #6 base above; later #6 changes are not represented in this G6 checkpoint.

## Relationship to prior live evidence and limitations

This focused G6 run did not repeat the prior live source-to-citation test. Earlier G2 durable-memory evidence remains in [G2 live memory evidence](g2-live-memory-fdf4d53.md), and earlier G3 live retrieval evidence remains in [G3 retrieval evidence](g3-live-retrieval-main-memory.md); the prior integration specimen is [tests/test_source_to_citation_live.py](../../tests/test_source_to_citation_live.py). Those historical results do not turn this in-memory G6 run into live G6 acceptance.

The integrated flow does not verify durable reopen/restart, interrupted-run resume, incremental invalidation after changed source, actual provider billing, authenticated owner authority, host budget blocking, or real task dispatch. No service, provider, external project, or real source was used. G6 remains `PARTIAL_LOCAL_SYNTHETIC` pending a separately approved isolated durable G2/G3 acceptance and later host authorization/enforcement. See the [chronological hardening backlog](hardening-backlog.md).
