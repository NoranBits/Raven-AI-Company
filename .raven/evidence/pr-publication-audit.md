# PR #4 publication audit

Date: 2026-12-26

## Scope and branch

This publication audit covers the already approved local G1/G2/G3/G4 N1–N6/G5 U1–U6 work on `noranbits-exp/telemetry-bootstrap`, for the existing draft PR #4 targeting `experimental`. It adds no product implementation. N6 remains a read-only preflight; cross-revision vector reuse and affected-only source conversion are not implemented. Host dispatch/delivery, live G5 enforcement, complete G4 fidelity, and production activation remain outside the verified acceptance.

## Offline validation

Command, using the existing isolated CPython 3.11.18 environment:

```text
python -m unittest tests.test_records tests.test_knowledge tests.test_usage tests.test_usage_memory tests.test_usage_budget tests.test_rate_estimator tests.test_context_observability tests.test_budget_estimate_projection tests.test_semantic_index -v
```

Result: 111 tests run, 102 passed, 1 failed, and 8 skipped. The skips are existing SurrealDB/live-persistence cases; this audit did not start a service. The failure is `tests.test_knowledge.FlowTests.test_ingest_reload_and_query_round_trip`: after the pinned TypeScript structural adapter ingests `web/view.ts`, querying `zebraColor` does not retrieve that file. Inspection confirmed the structural payload carries the identifier under its parser structure while the current retrieval text builder indexes only the source path for that packet. This remains an unresolved retrieval regression; the assertion was not weakened and no fix was added within the publication-only scope.

An initial attempt with the system CPython 3.10 ran 84 tests before the knowledge module failed to import because that interpreter lacks stdlib `tomllib`. The same selected suite was then run once under the intended CPython 3.11.18 environment; the result above is authoritative for this audit.

## Limits

Previously recorded focused evidence remains separately scoped: the frozen G3 semantic live regression passed 6/6 at the unchanged query and 0.4 threshold; N4/N5 cover same-revision incremental and immutable-artifact replay cases; N6 has not implemented cross-revision reuse. G5 usage/rate/context helpers remain local and deterministic, and the 76-call Copilot arithmetic comparison is not invoice proof or full Raven task/account attribution. Actual provider usage for this publication audit is UNKNOWN.

No live provider call, service start, dependency change, host activation, push, or merge was performed as part of this audit. Actual post-push state is recorded in the PR and final handoff.
