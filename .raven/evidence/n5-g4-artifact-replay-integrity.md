# N5 G4 artifact replay integrity

Status: `DONE_LOCAL_FOCUSED`
Scope: one disposable multilingual ingest, persisted-artifact replay and publication-integrity fixture. No source execution, service, network, download, dependency, provider or host action.

## Verified replay contract and defect

`flow.load` accepts an artifact only when the final `knowledge/manifest.json` hash matches a `knowledge_ingest_finish/COMPLETED` journal entry and all declared inventory, records, vectors and coverage artifact hashes match. It then verifies records, scope, vector identities and the stored index fingerprint. A partial staging directory is not a finished artifact; a published directory without the matching completion journal entry is rejected.

The focused vector-only query exposed a real HashedTfidf reload defect. Stored document vectors were restored, but the fitted corpus IDF weights used to weight query vectors were not persisted. With an uneven term-frequency fixture, the fitted in-memory query score was `0.764053` and the fresh-load score was `0.760665` for the first hit (delta `0.003388`). Exact and lexical routes did not expose this issue.

The fix stores the compact HashedTfidf query-weight state in the journal-bound manifest and validates/restores it on load without converter calls, document-vector fitting or query-weight fitting. Legacy artifacts without that state rebuild query statistics only from their verified canonical records; they do not rebuild stored document vectors. This preserves current `flow.load` compatibility while making new artifacts replay the fitted vector route.

## Fixture and verification

The disposable fixture ingests pinned C++/TS/TSX sources and Markdown files with uneven common/rare term frequencies. It checks repeated `flow.load` and `Knowledge` exact/lexical citations, canonical identities, index fingerprint, vector-only citations and score parity. Reload runs while source conversion, document-vector fitting and query-weight refitting are guarded to fail. The test also injects a pre-publication failure and a published artifact without a `COMPLETED` journal acknowledgement; neither returns evidence, and the original successful run remains loadable.

Existing CPython 3.11.18 environment:

```text
python -m unittest tests.test_knowledge.FlowTests.test_multilanguage_artifact_replay_integrity_and_vector_parity tests.test_knowledge.FlowTests.test_altered_artifacts_are_refused -v
```

Result: **2 passed** in 1.273 s. `git diff --check` passed. Query vector scores now match the fitted in-memory baseline at the stored six-decimal score precision. Artifact hashes and manifest hash remained unchanged across replay. No provider call was made; provider usage is `UNKNOWN`.

## Boundary and next step

This verifies the local ingest/persist/load/replay and publication boundary, not a resumable interrupted ingest protocol; no resume mechanism was invented. N6 remains a buffer for review: reconcile G4's real cross-revision conversion/index reuse and parser fidelity gaps with its acceptance contract, then propose one measurable independent slice. G4 remains partial; G3/G5/G6 host gates are unchanged.
