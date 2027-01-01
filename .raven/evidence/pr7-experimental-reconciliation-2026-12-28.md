# PR7 reconciliation with accepted experimental - 2026-12-28

**Status: PARTIAL_LOCAL_SYNTHETIC. No durable G2, real billing, real dispatch, or Host Authority acceptance.**

Accepted experimental base: 606884ad5066f2b3ebb77e78dea4e58628d8ebae (merged PR6). Original PR7 head: f33dbb2a747ad16f52b203328c9419971ffb3fa2. Historical shared base: 5b6e43d901030040da23033069a1ff5e093ad059. Tested staged integration tree: ec0143fb9b5289b38c4f0e032c2c6f881a2cb7dd. Exact Atlas pin: 7f4dd29730a9a06b094765748c401f114e9e806a. Prior [G6 synthetic evidence](g6-local-integrated-acceptance.md) and [hardening backlog](hardening-backlog.md) stay unchanged.

## Conflict and review

Only CONTINUE.md conflicted; preserve all accepted experimental checkpoints and replace the G6 row with the original historically scoped G6 claim, clarifying that the old PR7 evidence was stacked on the earlier PR6 head. All other seven-path changes merged without code conflicts. Added two isolated regression tests for scoped duplicate version and duplicate logical identity rejection before writes, and legacy unscoped import/replay compatibility with a port whose commit signature has no scope keyword. No change to production behavior beyond historical PR7 scoped bootstrap prevalidation. Scope and freshness guards are not weakened.

## Deterministic acceptance

Command: python -m unittest tests.test_integrated_local tests.test_g3_retrieval_live.DurableRetrieverOfflineTests tests.test_operations_live.SnapshotVerifierTests tests.test_knowledge.FlowTests.test_durable_retriever_refresh_preserves_snapshot_on_failure_and_retries_atomically -v

**21/21 PASS, 0 FAIL, 0 SKIP.** Eight G6 local cases (six historical cases plus two new ones), two existing offline G3 freshness/hash/span tests, ten G2 snapshot verifier cases, one durable-retriever refresh atomicity fixture. No live service or provider, no real host, no new dependency install, no external project. Prior source-change, artifact/scope, missing estimate and unknown cases still fail closed. Existing experimental MAP and icon evidence preserved. Usage/cost UNKNOWN; synthetic estimates are not bills.

Gate remains synthetic; further durable reopen/restore and real host enforcement need separate scoped authorization and independent acceptance.
