# G4 semantic building blocks v1-v7 and frozen batch checkpoints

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

Manifest v1 remains a compatibility format with deliberately limited claims: it checks output, exit and event kinds, but neither event payload values nor evaluated module identity. It reports `NOT_VERIFIED_V1` and `EVENT_KINDS_ONLY_LEGACY` so its old `tested_source_revision` field is not presented as verified runtime identity.

Manifest v2 freezes all v1-v6 cases with full ordered `{kind, value}` events. It includes both Python and C++ packets for true and false v5 branches, plus zero- and two-iteration v6 pairs (12 cases). It separates `adapter_baseline_revision` from the observed `evaluated_git_revision` and hashes the exact runner, reference interpreter, and shared validator module bytes. Any missing or mismatched module identity blocks all cases. Event comparison uses canonical JSON bytes so values such as boolean `true` and integer `1` do not compare equal. A same-output/wrong-event-value fixture, malformed typed event, module-hash mismatch, and direct executor-validator check with the shared validator bypassed are covered.

Run the stricter manifest with:

```powershell
python -m raven_knowledge.semantic_batch .raven/evidence/semantic-batch-v2.json --newline CRLF
```

The canonical adapter/version/status matrix and repeatable onboarding checklist are in `operation-catalog-v1.json`; contract definitions remain in `Architecture/Language-Semantic-IR.md`. Output parity and language-level fidelity have separate status fields. The catalog records module versus entry-block scope, Python's unbounded integer domain versus this signed-i32 subset and C++ fixed-width rules, mutability requirements, and modeled versus physically unobserved flush behavior. Unpaired or untested dimensions stay UNKNOWN.

## v7 branch and loop composition

Schema v7 reuses the bounded mutable i32 binding/read, `<` loop test, `>` comparison, selected two-arm output, checked update, assignment, back-edge and false exit operations. The source subset is one exact non-nested `if/else` inside the counted loop. Python scope remains module; C++ scope remains `main` entry-block. The loop stays a template in the packet and interpreter; it is not lowered to an unrolled output list.

The holdout contract was frozen before exporting these cases in `composition-holdout-v3.json` (SHA-256 `fc88fe8a2ff67426d64672d0acf6c30c685d6ae696d9b04c7d5411d559f81956`). It covers 0, 1, 2 and 32 iterations, both branch arms, a 33-iteration rejection and an update-overflow rejection where the final emitted counter still fits. Python and C++ source packets and separate source provenance are in `composition-v3/`; the eight raw original runtime comparisons are in `composition-v3/runtime/runtime-comparison.json`. Python 3.11.18 and MSVC C++20 x64 19.52.37032 emitted exact frozen bytes with empty stderr and exit 0. `stdout_flush` remains a modeled event; physical flush timing was not instrumented.

Batch v3 carries all 12 prior v1-v6 cases plus eight v7 language/count cases. It compares exact ordered typed effects and raw output/exit values, verifies SHA-256 for the runner, interpreter, common validator, both language adapters and loader, checks the clean tracked identity files and requires the pinned Pseudo Atlas gitlink. The manifest is `.raven/evidence/semantic-batch-v3.json`; the captured result is `composition-v3/runtime/runtime-batch-v3.json`. Manifest v2 remains historical and now blocks against changed module hashes.

## Verification

Focused CPython 3.11.18 command:

```powershell
python -m unittest tests.test_i32_loop tests.test_semantic_batch tests.test_reference_interpreter tests.test_i32_add_ir tests.test_i32_local_binding tests.test_i32_condition tests.test_python_semantics tests.test_g4_cpp_semantics tests.test_cpp_semantic_dispatch tests.test_unknown_registry -v
```

Gate A focused CPython 3.11.18 run: `python -m unittest tests.test_semantic_batch -v` — **9 passed**. The v2 CLI reported **12 PASS, 0 FAIL/BLOCKED/UNKNOWN**, `identity_status: VERIFIED`, and observed Git revision `d5ec52602a23ae37c11b24b14e1822489ab69dd9`, separately from baseline `bf07afc598b7ebcb133f20e45ab79c9e4ab50be2`. Its manifest SHA-256 is `6716ab7f33fad3d3392e19316a2564cd7ade20e283a3ba359b795d3f32089f20`. The actual evaluated module hashes and complete result are in `runtime-batch-v2.json`. V1 remains supported as the limited legacy format above. `git diff --check` passed; Git emitted only LF-to-CRLF working-copy warnings.

Gate B focused commands:

```powershell
python -m unittest tests.test_semantic_composition -v
python -m unittest tests.test_semantic_batch -v
python -m raven_knowledge.semantic_batch .raven/evidence/semantic-batch-v3.json --newline CRLF
```

The focused composition suite passed 4 tests, including the 0/1/2/32 heldout packets for both languages, both selected arms, source-bound operator UNKNOWN, the 33-iteration and final-update-overflow rejections, and an independent-validator tamper check. Batch suite results and exact module hashes are in the captured report. This establishes only the listed finite parser, IR, interpreter and original-runtime cases. It does not establish general loop semantics, arbitrary signed starts, `break`/`continue`, nested control flow, full type/scope equivalence, or physical flush timing. G4 remains PARTIAL overall. Usage and cost are UNKNOWN.
