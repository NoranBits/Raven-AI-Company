# Example regression fixtures and positive feedback

[Machine-readable fixture examples](Regression-Fixtures.json) provide concrete input → expected output cases for every registered logical Raven module, linked from the [generation gates](../.raven/generation-plan.json). They are illustrative success/failure examples, not a restriction or a claim that tests ran. Use as seed fixtures and add real discovered language, tool, project and runtime cases. Do not hardcode production logic around examples.

**Positive feedback** is observed behavior matching independent expected output with correct revision, scope and evidence. A forbidden operation that is actually denied is a successful positive feedback event. Missing evidence or unavailable environment is BLOCKED/UNKNOWN, not PASS; unexpected permission success is FAIL. Syntactically correct pseudocode is not proof of behavioral fidelity; use blind held-out reconstruction.

| Example | Positive feedback |
|---|---|
| Explicit scoped authority transfer to eligible holder | Covered priority decisions allowed without repeated human approval; no new execution permission. |
| Revoked mandate or attempted widening | Block decision; no unauthorized successor or additional budget. |
| Owner cap 20,000; own use 1,000, child reserves 6,000 + 8,000, protected reserve 2,000 | Unallocated 3,000; total still 20,000. |
| Nested child spends 800; grandchild spends 2,000; child cap 6,000 | Child settles 2,800 and returns 3,200; root remains 20,000. |
| Provider usage missing while call is stopping | 600-unit hold remains; actual usage UNKNOWN, no release. |
| Same model call in event, session snapshot and ccusage report | Charge once; preserve source evidence without duplicate accounting. |
| Parent and descendants queried by agent and subtree | Own use and subtree total are distinct; no double counting. |
| Child requests a path not permitted by parent | Denied, no dispatch, no widening. |
| Two retrieval routes hit same immutable version | One result, two route evidence references. |
| Source revision changes from r1 to r2 | r1 evidence is stale; no current verified claim. |
| One leaf changes | Only affected file and ancestors/dependents rebuilt. |
| Blind pseudocode reconstruction of sign-checking function, held-out inputs −3, 0, 4 | Independent evaluator observes outputs 3, 0, 4 and behavior agrees; reconstruction AI did not inspect source or tests. |
| Re-import same Pseudo Atlas symbol into shared contract before storage exists | Same logical/version IDs; opposite meaning stays distinct. |
| Write to disposable DB, exit, reopen from separate process | Actual selected engine/version recorded and original record recovered. |
| Two writes target the same expected version concurrently | Exactly one commit and one conflict, one durable outbox event. |
| Full local source-to-evidence fixture | Exact symbol found, expected output verified, source unchanged, checkpoint survives restart. |
| Bootstrap import interrupted, then replayed | Each event imported once, usage preserved, cutover verified. |
| New session after verified G2 | Resume from canonical run/checkpoint, no new DB or root budget. |
| Attach to separately authorized disposable host | Existing instructions/source unchanged, pinned references and ignored local state verified. |
| Running module with no executed tests | RUNNING and UNTESTED; no verified claim. |
| Implemented offline module with matching isolated evidence | NOT_RUNNING and VERIFIED for ISOLATED scope only. |
| Dependency fingerprint changes after verification | STALE; preserve evidence and rerun affected tests. |
| Parser version changes, identical source/license notice | Update pin and requirements; notice unchanged; affected regression required. |
| Candidate dependency has unknown license | Block adoption, retain accepted pin; independent work may continue. |
| Inject failure in atomic record-edge-outbox write | No partly committed version, edge or outbox; live engine evidence required. |

Generate runnable tests from these examples and task-specific fixtures; record stable test ID, expected/observed result, status, actual revision and adapter/engine version, UTC and monotonic duration, evidence and actual usage or unknown. Deterministic checks require no extra model calls. Preserve failures for regression and aggregate accepted comparable evidence for later cost calibration. Stop dependent operations on unexpected results; continue independent ready gates. Retest affected and dependent cases after correction.

Coverage is computed from the canonical graph, generation plan and example catalogue; the module-view validation fails if any is unassigned. These examples have **not** been executed as a complete suite; separately tested implementation remains documented in [CONTINUE.md](../CONTINUE.md).
