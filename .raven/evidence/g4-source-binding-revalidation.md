# G4 C++ source-binding revalidation

## Revision and scope

- PR #6 branch: `codex/g4-cpp-helloworld-blind`.
- Starting head: `5b6e43d901030040da23033069a1ff5e093ad059`.
- Pseudo Atlas gitlink: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Changed files: `raven_knowledge/cpp_semantics.py`, `tests/test_g4_cpp_semantics.py`, this evidence, and the G4 status row in `CONTINUE.md`.
- Existing Python 3.11.18 environment and already-installed pinned Tree-sitter packages were used. No installation, service, provider or external project was involved.

## Correction

`export_cpp_semantics` now verifies the exact source SHA-256, then reparses those exact UTF-8 bytes with the existing pinned Pseudo Atlas C++ converter and the record's explicit path/project/revision. It emits semantic output only when deterministic JSON for the complete supplied record exactly matches the fresh parser result. This checks native structure, child order, source map, parser/version metadata, status, diagnostics, coverage and identity together; JSON comparison preserves the distinction between booleans and integers. Parser absence/failure, unavailable identity or mismatched/malformed parser output returns a PARTIAL packet with no semantic actions. The byte-span bounds also exclude both bytes of CRLF terminators.

## Malformed-record and line-ending guard

Binding failures now create the UNKNOWN entry from a fixed empty node, so untrusted root `node_id` or `syntax` values are not copied into blind input. A non-dictionary record is rejected before field access. Span extraction now splits rows only at LF, matching Tree-sitter; bare CR remains an in-row byte column, while CRLF retains the CR byte before the LF row break.

## Focused result

Final focused command after the malformed-record guard: `python -m unittest tests.test_g4_cpp_semantics -v` with the existing Python 3.11.18 venv.

Result: **10 tests passed**. Coverage includes distinct literal values and order under LF, CRLF and bare CR; in-range swapped `string_literal` and `string_content` spans; malformed child structure and null/list roots; untrusted node metadata suppression; changed child order; a `bool` field changed to integer `1`; unavailable parser; non-dictionary records; source-hash mismatch/missing hash/map; comments kept outside blind input; and unsupported literal/operand cases.

`git diff --check` passed before the run. The parser-level suite exercised the real installed pinned parser; no test-only semantic substitute was used.

## Limits

This verifies record identity against a fresh run of the same pinned parser and exact bytes. It does not prove that the parser or grammar is correct for arbitrary C++, nor that the bounded semantic exporter understands syntax outside its declared subset. G4 remains partial. N6 cross-revision vector reuse and affected-only conversion are still open; broader runtime, malformed-grammar resilience and host integration are not established here.
