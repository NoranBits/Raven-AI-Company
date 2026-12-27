# G4 semantic building blocks v6 and frozen batch checkpoint

## v6 bounded loop

This checkpoint adds one versioned counted `while` contract for a mutable signed-i32 counter. The supported form has a nonnegative start and bound, a positive literal step, a strict `<` test, decimal output once per iteration, an explicit update/back-edge/exit, a maximum of 32 iterations, and checked signed-i32 updates. The common IR preserves the loop template; it does not replace the loop with fixture-specific output literals. Python binds at module scope; C++ binds in `main`'s entry block. Negative initial/bound literals, other comparison/update operators, extra statements, unsupported types, malformed references, overflow and excessive iteration counts fail closed.

Pinned Pseudo Atlas `7f4dd29730a9a06b094765748c401f114e9e806a` supplied the Python and C++ parse structures. Existing Python 3.11.18 and MSVC C++20 x64 compiler 19.52.37032 were used. The frozen two-iteration originals emitted exactly `30 0d 0a 32 0d 0a`, empty stderr, exit 0 in both languages; the zero-iteration originals emitted empty stdout/stderr and exit 0. No flush timing was instrumented.

The immutable packets are `v6-zero-python-packet.json`, `v6-zero-cpp-packet.json`, `v6-python-packet.json`, and `v6-cpp-packet.json`. Their SHA-256 values are pinned in `../semantic-batch-v1.json`, which binds adapter source revision `bf07afc598b7ebcb133f20e45ab79c9e4ab50be2`. Raw source, original stdout/stderr, exit records, compile output and packet files remain separate. The combined runtime comparison and output hashes are in `runtime-v6.json`.

## Deterministic batch runner

Run from the repository root:

```powershell
python -m raven_knowledge.semantic_batch .raven/evidence/semantic-batch-v1.json --newline CRLF
```

Manifest v1 freezes one expectation for each shared-IR version 1–5 and paired Python/C++ zero- and two-iteration v6 packets: nine cases total. Each case pins exact packet SHA-256, stdout/stderr bytes, process status and ordered interpreter event names. The runner reports `PASS`, `FAIL`, `BLOCKED`, or `UNKNOWN`; it never recalculates expected output. PASS rows omit diff details; mismatch rows include only differing fields. A deliberately altered valid packet demonstrates `FAIL`; a packet hash mismatch is `BLOCKED`; an explicitly unavailable expected contract remains `UNKNOWN`.

The canonical adapter/version/status matrix and repeatable onboarding checklist are in `operation-catalog-v1.json`; contract definitions remain in `Architecture/Language-Semantic-IR.md`. Output parity and language-level fidelity have separate status fields. The catalog records module versus entry-block scope, Python's unbounded integer domain versus this signed-i32 subset and C++ fixed-width rules, mutability requirements, and modeled versus physically unobserved flush behavior. Unpaired or untested dimensions stay UNKNOWN.

## Verification

Focused CPython 3.11.18 command:

```powershell
python -m unittest tests.test_i32_loop tests.test_semantic_batch tests.test_reference_interpreter tests.test_i32_add_ir tests.test_i32_local_binding tests.test_i32_condition tests.test_python_semantics tests.test_g4_cpp_semantics tests.test_cpp_semantic_dispatch tests.test_unknown_registry -v
```

Result: **77 passed, 0 failed, 0 skipped**. This includes v6 zero/one/multiple interpretation, wrong operator/step/extra-statement source-bound UNKNOWNs, iteration cap and overflow, strict reference/effect tampering, registry capture, frozen earlier packet validation, operation-catalog schema checks, and batch runner PASS/FAIL/BLOCKED/UNKNOWN behavior. The batch CLI returned `PASS` for all 9 frozen cases with manifest SHA-256 `d7ebb6bd6d781069292027c48765526f01dc4eec44602677484ec923e229485f`, bound to adapter revision `bf07afc598b7ebcb133f20e45ab79c9e4ab50be2`. `git diff --check` passed; Git emitted only LF-to-CRLF working-copy warnings.

This establishes only the listed finite parser, IR, interpreter and original-runtime cases. It does not establish general loop semantics, arbitrary signed starts, `break`/`continue`, nested control flow, type or scope equivalence, or physical flush timing. G4 remains PARTIAL overall. Usage and cost are UNKNOWN.
