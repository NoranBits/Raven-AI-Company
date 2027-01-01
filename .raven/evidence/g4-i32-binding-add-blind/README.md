# G4 binding/read/add/output composition checkpoint

## Contract

IR v4 composes five existing typed operations in order: bind one signed-i32 literal, read that exact binding identity, checked-add one signed-i32 literal to the read result, append the decimal add result, then append newline and model stdout flush. The two references are explicit (`read_result_of: 1`, decimal `result_of: 2`). The independent reference interpreter checks exact fields, types, order, effects, dependency IDs and i32 bounds before producing output. Branches, reassignment, shadowing, use-before-definition, reversed/additional expressions, unsupported literals, malformed dependencies and overflow remain PARTIAL/UNKNOWN.

Both source adapters use pinned parsers and bind to exact source bytes. Python accepts `name = signed_i32_literal` followed by `print(name + signed_i32_literal, flush=True)`. C++ accepts one `const std::int32_t` binding in parameterless `main`, `std::cout << (name + static_cast<std::int32_t>(literal)) << std::endl`, and `return 0`. Both preserve identity and operation dependencies; the adapters retain their existing v1–v3 behavior and frozen packet byte tests.

## Frozen fixture

The exact canonical C++ target packet is [packet.json](packet.json), 953 bytes, SHA-256 `71238ea2171ac8f47666ccae5a7342670b8b5c2234dad4011179c536e10e707e`. It contains no source bytes, expected output, comments, source path or source map. Original Python/C++ sources, raw output/error bytes and pinned parser/source hashes are separate artifacts in this directory and summarized by [source-evidence.json](source-evidence.json). This packet is frozen for an independent blind receiver; no reconstruction has been performed by this worker.

## Bounded evidence

| Check | Result | Boundary |
|---|---:|---|
| Source-to-IR | 2/2 source adapters produced verified READY v4 packets | One Python and one C++ fixture only |
| Operation structure | 5/5 ordered operations and dependencies validated | This bind/read/add/output subset only |
| Raw output | 1/1 Python/C++ comparison matched; both emitted 5 bytes, SHA-256 `d0f72a71772d4172a1e89584554c27c4c4e1a0f448384b71ade71a0c3bd5d3e8`; both exited 0 with empty stderr | One execution per original under local Python 3.11.18 and installed MSVC x64 C++20 v18.13.2 |
| Type fidelity | Signed-i32 binding/read/add contract retained | Python source uses native `int`, constrained to the signed-i32 range; C++ source uses explicit `std::int32_t` |
| Scope fidelity | 1/2 exact source scopes | The C++ packet retains `entry-block`; the Python packet retains `module`. For cross-language output comparison only, module binding is explicitly treated as equivalent to this C++ local binding; no source/packet rewrite is performed, so strict cross-language scope preservation is not established |
| Effects | 5/5 modeled operation effect lists validated | Flush is represented by `std::endl` / `flush=True` and interpreter trace; physical flush timing was not instrumented |

The focused existing-venv suite ran once after the final code edits: `python -m unittest tests.test_cpp_semantic_dispatch tests.test_i32_local_binding tests.test_i32_add_ir tests.test_reference_interpreter tests.test_python_semantics tests.test_unknown_registry -v` — **51 passed, 0 failed, 0 skipped**. It covers meaningful `-13 + 5`, signed-i32 boundary/overflow cases, malformed dependencies, Python/C++ parity, registry ready exclusion and one located overflow occurrence per language. The interpreter is a deterministic contract oracle; the raw execution comparison is one local fixture, not general behavior or timing proof.

G4 remains PARTIAL. Provider usage and actual cost are UNKNOWN.
