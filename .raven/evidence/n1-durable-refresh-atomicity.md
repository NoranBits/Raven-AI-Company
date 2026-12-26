# N1 DurableRetriever refresh atomicity

**Observed:** 2026-12-26. **Scope:** Existing local G4 retrieval wrapper and deterministic in-memory test doubles. No G2 service, semantic model, provider request, install, or host activation.

## Defect and fix

`DurableRetriever.refresh` previously replaced `self.packets` and `self.packet_by_version` before `KnowledgeIndex.refresh` completed. If the embedder raised or returned too few vectors, the wrapper exposed its candidate map beside the previous index and child links. Retrieval could then fail to resolve an old index hit, and hierarchical citations could disagree with the index.

Refresh now stages a scope-filtered packet list, rejects duplicate version IDs, builds the candidate version map, refreshed index, and child links, and verifies that the candidate index contains exactly the same packets before publishing any wrapper fields. The existing snapshot remains intact when packet retrieval, embedding, count validation, or index consistency fails.

## Verification

- Regression: `tests.test_knowledge.FlowTests.test_durable_retriever_refresh_preserves_snapshot_on_failure_and_retries_atomically` covers an embedder exception, short vector return, unchanged old map/index/child-link identities and old citation after each failure, successful retry, removal of stale citation, foreign-scope filtering, and duplicate-version rejection.
- Focused command: `.raven/cache/g3-semantic-venv/Scripts/python.exe -m unittest tests.test_knowledge.FlowTests.test_durable_retriever_refresh_preserves_snapshot_on_failure_and_retries_atomically tests.test_knowledge.FlowTests.test_refresh_is_atomic_idempotent_and_scope_filtered tests.test_knowledge.FlowTests.test_g4_incremental_fixture_change_delete_and_move tests.test_knowledge.FlowTests.test_g4_dependency_refresh_retargets_moved_source_and_matches_clean_rebuild -v` — **4 passed** in 0.538 s.
- `git diff --check` passed. No provider model calls were made; provider usage/credit delta: **UNKNOWN**.
