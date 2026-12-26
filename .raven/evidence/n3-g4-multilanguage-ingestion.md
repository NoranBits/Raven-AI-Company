# N3 G4 multilanguage ingestion

Status: `DONE_LOCAL_FOCUSED`
Scope: one local integration slice using the already pinned and installed Pseudo Atlas C++, TypeScript and TSX parsers. No G2 service, host, provider, network or dependency changes.

## Implementation

- `raven_knowledge.adapters` loads the parser suffix mapping from the checked-in Pseudo Atlas registry. It automatically parses registered C++ (`.cpp`, `.cc`, `.cxx`, `.c++`, `.hpp`, `.hh`, `.hxx`, `.inl`, `.ipp`), TypeScript (`.ts`, `.mts`, `.cts`) and TSX (`.tsx`) paths. Ambiguous `.h` is not registered and remains a `PARTIAL` source-text record.
- Successful conversions preserve the original source SHA-256, parser identity, structural tree, source map, operation index, coverage and diagnostics in the file payload. Operation and comment blocks become canonical records with source line spans and parent links.
- Exact quoted local C++ includes and unambiguous relative TS/TSX imports resolve to `OBSERVED` relations. Dynamic, external, ambiguous, missing and out-of-scope targets do not create edges; their specifiers remain in `external_imports`.
- Missing parser packages and syntax-error results fall back to `PARTIAL` source-text records with explicit reasons. The original N3 extraction change advanced the adapter version to `raven-adapters-2`; the review correction below advances it to `raven-adapters-3` for the additional searchable projection.

## Verification

Existing CPython 3.11.18 environment, focused command:

```text
python -m unittest tests.test_knowledge.FlowTests.test_multilanguage_ingestion_is_scoped_cited_and_fail_closed tests.test_knowledge.FlowTests.test_coverage_adds_up_at_every_level tests.test_knowledge.FlowTests.test_import_links_state_their_certainty -v
```

Result: **3 passed** in 0.877 s. `git diff --check` passed.

The new end-to-end `flow.ingest` fixture verified C++/TS/TSX adapter selection; unchanged original-byte source hash; exact local include/import edges; exact and lexical retrieval; comment citation path and line span; ambiguous, dynamic and external import uncertainty; malformed syntax and simulated missing-parser `PARTIAL`; unsupported `.h` behavior; and exclusion of a file outside `source_roots`. Existing Python import certainty and coverage accounting also passed.

No live G2 service, semantic model, provider or external host was used. Provider usage: `UNKNOWN`.

## PR review correction: structural search content

The focused follow-up adds a deterministic bounded semantic-leaf projection (`REFERENCE`, `LITERAL`, `NATIVE_SYNTAX`) to each structural file payload. Each searchable atom is limited to 512 characters, aggregate search text to 32 KiB, and exact reference names to 4,096; an explicit truncation flag records when a bound is reached. It exposes declaration identifiers and body values to exact, lexical and vector retrieval without copying the complete source into the searchable text. Exact lookup uses the projected reference names; the original parser structure and source evidence remain intact. The approved pinned parser and fallback behavior are unchanged.

The end-to-end fixture now verifies `calibrate`, `voltageCalibration` and `Panel` through exact, lexical and vector routes for C++, TS and TSX. It also checks an indented C++ include and an inline Unicode comment citation. Artifact reload preserves exact/lexical/vector citations and scores. The existing `zebraColor` ingest/reload assertion passes unchanged. The adapter version is now `raven-adapters-3`, so records carry the new search projection in their extractor identity. The bounded offline suite result is recorded in `.raven/evidence/pr-publication-audit.md`.

## Acceptance boundary and next task

This verifies a focused local integration slice, not full G4 acceptance. Incremental multilanguage change, move, delete and clean-rebuild parity remain open. N4 is ready to verify affected-record-only updates, reuse of unchanged canonical versions/vectors, stale citation/import removal and exact/lexical parity against a clean rebuild at the same revision.
