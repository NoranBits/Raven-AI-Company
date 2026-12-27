# G4 v4 blind reconstruction runtime result

The frozen packet and blind receiver were kept separate from source-side evidence. The receiver thread was projectless and received only the 953-byte canonical packet. Candidate source was preserved unchanged at `candidate.cpp`; its SHA-256 is recorded in `evaluation.json`.

## One-shot toolchain result

MSVC x64, Visual Studio 2026 Developer Command Prompt v18.13.2, compiler 19.52.37032 and linker 14.52.37032.0; `/std:c++20 /EHsc /W4 /diagnostics:column`. Compilation ran once and succeeded (exit 0). The candidate then ran once and exited 1. Its stdout and stderr were both empty; both separately stored originals exited 0, emitted the same 5-byte stdout, and had empty stderr. Raw byte lengths and SHA-256 values are in `evaluation.json`; compile diagnostics are retained in `compile.stdout` and `compile.stderr`.

The failure is observed, not inferred: with `read_result = -29`, this MSVC run took the early-return guard before output. The expression `std::numeric_limits<std::int32_t>::min() - 12` computes -2147483660, below signed-i32 minimum -2147483648. That signed overflow has undefined behavior in C++. MSVC emitted no warning/error match for this build.

## Fidelity scores

| Dimension | Result |
|---|---|
| Runtime behavior | FAIL: exit 1 and empty stdout versus both original exit 0 and 5-byte stdout |
| Fixed-width type | PARTIAL: the candidate spells all three variables as `std::int32_t`, and `12` is not explicitly cast. The v4 packet has no mutability field; the existing C++ source adapter's accepted subset separately requires a `const` binding |
| Entry-block scope | MATCH: locals are in `main`'s entry block, matching the packet |
| Binding count | MISMATCH: candidate declares three variables (`meter`, `read_result`, and `result`); packet specifies one binding |
| Operations, dependencies and effects | PARTIAL: add and output code are present, but branch/early return are extra; observed run never reached output |
| Flush | NOT OBSERVED: execution returned before `std::flush`; flush timing is uninstrumented |

The non-passing candidate is retained as reusable failure evidence. It was not repaired or rerun, and it was not promoted to G2 memory. Usage and cost remain UNKNOWN.

## Reusable reconstruction rule

See [reconstruction-rules.md](reconstruction-rules.md). It links this packet and evaluation to a narrow avoid rule: preserve only the operations and dependencies actually specified; do not add branches, return paths, or temporary bindings. Check any defensive guard arithmetic itself. The frozen v4 packet has no explicit mutability field, so its score must not invent one.
