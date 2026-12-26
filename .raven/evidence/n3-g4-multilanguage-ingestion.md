# N3 G4 multilanguage ingestion

Status: `DONE_LOCAL_FOCUSED`
Scope: one local integration slice using the already pinned and installed Pseudo Atlas C++, TypeScript and TSX parsers. No G2 service, host, provider, network or dependency changes.

## Implementation

- `raven_knowledge.adapters` loads the parser suffix mapping from the checked-in Pseudo Atlas registry. It automatically parses registered C++ (`.cpp`, `.cc`, `.cxx`, `.c++`, `.hpp`, `.hh`, `.hxx`, `.inl`, `.ipp`), TypeScript (`.ts`, `.mts`, `.cts`) and TSX (`.tsx`) paths. Ambiguous `.h` is not registered and remains a `PARTIAL` source-text record.
- Successful conversions preserve the original source SHA-256, parser identity, structural tree, source map, operation index, coverage and diagnostics in the file payload. Operation and comment blocks become canonical records with source line spans and parent links.
- Exact quoted local C++ includes and unambiguous relative TS/TSX imports resolve to `OBSERVED` relations. Dynamic, external, ambiguous, missing and out-of-scope targets do not create edges; their specifiers remain in `external_imports`.
- Missing parser packages and syntax-error results fall back to `PARTIAL` source-text records with explicit reasons. The adapter version is now `raven-adapters-2` so prior records are not silently reused across this extraction change.

## Verification

Existing CPython 3.11.18 environment, focused command:

```text
python -m unittest tests.test_knowledge.FlowTests.test_multilanguage_ingestion_is_scoped_cited_and_fail_closed tests.test_knowledge.FlowTests.test_coverage_adds_up_at_every_level tests.test_knowledge.FlowTests.test_import_links_state_their_certainty -v
```

Result: **3 passed** in 0.877 s. `git diff --check` passed.

The new end-to-end `flow.ingest` fixture verified C++/TS/TSX adapter selection; unchanged original-byte source hash; exact local include/import edges; exact and lexical retrieval; comment citation path and line span; ambiguous, dynamic and external import uncertainty; malformed syntax and simulated missing-parser `PARTIAL`; unsupported `.h` behavior; and exclusion of a file outside `source_roots`. Existing Python import certainty and coverage accounting also passed.

No live G2 service, semantic model, provider or external host was used. Provider usage: `UNKNOWN`.

## Acceptance boundary and next task

This verifies a focused local integration slice, not full G4 acceptance. Incremental multilanguage change, move, delete and clean-rebuild parity remain open. N4 is ready to verify affected-record-only updates, reuse of unchanged canonical versions/vectors, stale citation/import removal and exact/lexical parity against a clean rebuild at the same revision.
