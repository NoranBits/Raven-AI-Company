# N4 G4 multilanguage incremental refresh

Status: `DONE_LOCAL_FOCUSED` (Dot-approved N4-R1 extension included)
Scope: one deterministic local C++/TypeScript/TSX change, move, delete and refresh fixture. No source execution, service, network, download, dependency, provider or host action.

## Fixture and result

The focused test first ran the actual `flow.ingest` path over a temporary allowlisted `src` tree and verified that the pinned adapters produced C++, TypeScript and TSX file records. It then built two synthetic `flow.build_packets` snapshots at explicit fixture revision `n4-multilanguage-fixture-target-r1`:

- Changed `src/cpp/main.cpp` and `src/web/app.ts`.
- Moved `src/cpp/rates.hpp` to `src/cpp/include/rates.hpp` and retargeted the quoted include.
- Moved `src/web/rates.ts` byte-identically to `src/web/lib/rates.ts`; `app.ts` retargeted, while `view.tsx` remained byte-identical with its old `./rates` import.
- Deleted `src/web/stale.ts`.
- Kept `src/web/view.tsx` byte-identical and `src/web/steady.ts` unchanged as the actual reuse control.

`KnowledgeIndex.refresh` matched a clean rebuild for exact and lexical citation identities and relations. The old C++ include target, moved TS path and deleted path disappeared. `app.ts` linked to the new `lib/rates.ts`; the unchanged `view.tsx` no longer had a relation to either old or moved path and retained `./rates` as unresolved external metadata. Its source hash stayed identical while its canonical version changed with the relation set. C++ and TS/TSX current edges, original-byte SHA-256 and a precise unchanged comment line citation were checked. Wrong-project and wrong-revision scopes produced empty indexes.

Measured fixture counts: 7 source conversions in the before snapshot and 6 in the after snapshot; 16 canonical records before and 17 after; 3 unchanged version/vector entries reused; 14 new version IDs embedded. Both snapshots converted every in-scope file, so this is not evidence of stage-specific conversion reuse.

The index-delta fixture holds one explicit synthetic target revision constant so same-scope refresh can be compared with a clean rebuild. It does not claim that vectors can be reused across a real repository revision change. The actual `flow.ingest` path separately generated its normal inventory revision.

## Verification

Existing CPython 3.11.18 environment:

```text
python -m unittest tests.test_knowledge.FlowTests.test_multilanguage_incremental_refresh_matches_clean_rebuild -v
```

Result after N4-R1 extension: **1 passed** in 0.406 s. `git diff --check` passed. No provider or paid call was made; provider usage is `UNKNOWN`.

## Boundary and next step

This verifies the local same-revision index refresh behavior and its scope boundary, not full G4 acceptance or cross-revision vector reuse. N5 and N6 are buffers pending review, not approved execution: N5 is a read-only preflight for full flow/persist/load/citation replay using a real existing resume or exact-record replay contract if one exists; N6 reconciles cross-revision conversion/index reuse and fidelity gaps against G4 acceptance and proposes one measurable independent slice.
