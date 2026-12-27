# N6-RV1 — cross-revision vector reuse

Status: `DONE_LOCAL_FOCUSED`; G4 remains partial. Provider usage: `UNKNOWN` (no provider call was made).

## Change

`KnowledgeIndex.refresh` accepts an explicit target `ReadScope` for cross-revision refreshes within the same project/workspace. It filters to that scope and rebuilds target packets, lexical state, links, citations and source evidence. A vector is eligible only when the old and target records have the same logical ID and exact `record_text`, matching source presence and (when source-backed) a non-empty matching source content hash, and an identical derived embedder fingerprint. Eligible vectors are deep-copied under the target record's new version ID. Changed, moved, newly added, stale, or model-mismatched records are embedded. Non-incremental `HashedTfidf` gets a fresh target embedder and refits the target corpus. Cross-revision refresh rejects a shared mutable embedder and requires an explicit target scope when no current-revision candidates identify the target as same-revision.

## Focused evidence

The single focused unittest used two disposable source snapshots through actual `take_inventory`, pinned Pseudo Atlas `convert_file`, and Raven `build_packets`. The source shape covers C++, TypeScript and TSX; changed files, moved identical files with retargeted imports, a deleted file, an unchanged file whose old dependency becomes unresolved, and a steady file.

- r1 revision: `tree:cc640f42413a6cb9b6d3d3b486320ebdb88cbb0dc84a2e7baaffd8369168c341`; 7 files converted, 16 packets.
- r2 revision: `tree:6e4317f3573a4d1b86bfb292b997bf2bdd1c98617716481ccdda1318def8e92a`; 6 files converted, 17 packets.
- Deterministic content-sensitive embedder: 4 target vectors reused and re-keyed; 13 target embeddings performed. A changed model ID/fingerprint caused 17 target embeddings.
- Refreshed r2 vector values match a clean rebuild. Exact, lexical, vector and graph query results match the clean target including hit identities/scores and each hit packet's source, evidence and relations. Retargeted imports point at the moved modules; deleted and moved old paths are absent; the stale TSX edge is gone. The old r1 index returns its saved old results after refresh.
- A target in another project/workspace is rejected. HashedTfidf builds a separate target embedder and matches a clean r2 fit/query state; old query state remains unchanged.

Command: `.raven/cache/g3-semantic-venv/Scripts/python.exe -m unittest tests.test_n6_revision_reuse -v` (the existing cache is in the parent shared checkout; no environment was created). Result: 1 test passed, 0 failures, 0.164 s. `git diff --check` is recorded with the checkpoint.

This verifies vector reuse only. Source conversion still ran for every READY fixture file (7 and 6); it is not an affected-only conversion result. It uses a deterministic synthetic embedder and local fixture, not a live database or external model. It does not complete the separate G4 language-fidelity or full runtime gates. The pinned Atlas checkout was `7f4dd29730a9a06b094765748c401f114e9e806a`.
