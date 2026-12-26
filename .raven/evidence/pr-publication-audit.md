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

No live provider call, service start, dependency change or host activation was performed as part of this audit. Actual provider usage is UNKNOWN.

## G4 review follow-up

Owner-approved review fixes address both reproduced defects. Structural file payloads now expose bounded semantic leaves and reference names to exact, lexical and vector routes without a raw source dump; the original structure, source hashes and citations remain present. Search atoms are capped at 512 characters, aggregate text at 32 KiB and exact names at 4,096, with a truncation flag. The adapter version is `raven-adapters-3`, so changed extraction output is not silently reused under the previous extractor identity. Same-line byte spans now apply the end column relative to the original line, while multiline spans retain start/end byte columns. Unicode and indented/inline cases are covered.

Focused CPython 3.11.18 command: `python -m unittest tests.test_knowledge.FlowTests.test_ingest_reload_and_query_round_trip tests.test_knowledge.FlowTests.test_structural_byte_spans_are_exact_for_inline_unicode_and_multiline tests.test_knowledge.FlowTests.test_structural_search_projection_is_bounded_and_keeps_reference_names tests.test_knowledge.FlowTests.test_multilanguage_ingestion_is_scoped_cited_and_fail_closed tests.test_knowledge.FlowTests.test_multilanguage_artifact_replay_integrity_and_vector_parity tests.test_knowledge.FlowTests.test_multilanguage_incremental_refresh_matches_clean_rebuild -v` — **6 passed**.

The same bounded offline suite described above now runs **113 tests: 105 passed, 0 failed, 8 skipped**. The skips remain the existing SurrealDB/live-persistence cases. No service or provider call was made. This supersedes the earlier one-failure result for the current branch; that earlier result is retained as publication-audit history.

The owner authorized this exact PR #4 branch update and normal push. This records no authorization for a merge or other future push. The worktree was clean after commit; actual provider usage for the G4 correction is UNKNOWN.
