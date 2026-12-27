# G4 single signed-i32 binding checkpoint

- Baseline: `a72121dc863cb736ce8501a56e0d7ece060513a2`, branch `codex/g4-cpp-helloworld-blind`; Pseudo Atlas pin `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Scope: schema v3 adds one initialized signed-i32 literal binding, one exact-identity read, decimal output, newline, modeled flush and exit. It retains `binding_id`, name, scope, type and value instead of folding the read into an output literal. Python accepts a single module binding/read only in `[-2147483648, 2147483647]`; C++ requires `const std::int32_t` in parameterless `main`. Reassignment, augmented assignment, use before definition, extra statements, unsupported types and unbound/mismatched reads stay PARTIAL/UNKNOWN.
- Focused command: existing Python 3.11.18 venv, `python -m unittest tests.test_i32_local_binding tests.test_i32_add_ir tests.test_reference_interpreter tests.test_python_semantics tests.test_unknown_registry -v`: 35 run, all passed, no skips. This final passing invocation ran before evidence-only edits and commit creation.
- The tests use the pinned Python AST and C++ Tree-sitter parsers, verify binding/read dependency and LF/CRLF interpreter bytes, exercise signed-i32 boundaries and failure cases, reject tampered reference IDs/names/scopes/types in both validators, verify Python UNKNOWN origin/cause/version/location/lead registry output, and retain prior v1/v2 tests. Reference-interpreter flush is modeled; it is not an observed flush.

## Runtime observation

One Python and one C++ `-23` fixture were each run using the existing Python 3.11.18 interpreter and installed Visual Studio 2026 Developer Command Prompt v18.13.2, MSVC x64 `/std:c++20 /EHsc /W4`. C++ uses explicit `const std::int32_t`. Both exited 0, emitted 5 stdout bytes with SHA-256 `a784825176e865bc0601ddb5dcf4e9c7ea84e09dbbd007d46d3a916cd297e9ce`, and emitted empty stderr. The exact raw stdout bytes matched. This is one environment/input observation, not general cross-language or portable execution proof. `std::endl` flush behavior was not independently instrumented.

## Blind packet

The fresh source was parsed by pinned Pseudo Atlas and exported from Python to a canonical schema-v3 READY packet. Exact bytes (792 bytes, no trailing newline) are in [packet.json](g4-i32-local-binding-blind/packet.json), SHA-256 `a031a7725c87d3d04ec67ccd48f8c635e6fca1ae51c310378a639537267e55cc`. It contains no source bytes, source paths, source map, comments or expected output. Original source and raw observed output are separate in `g4-i32-local-binding-original/` for the later blind evaluation.

## Remaining boundary

`unknowns.collect_unknowns` recognizes the new Python local-binding ruleset and records bound locations, deterministic origin/cause tags and a pointer-only lead. Its C++ collection path still calls the legacy C++ exporter; this new C++ binding exporter is not integrated into collection, so C++ v3 UNKNOWNs are not claimed to enter the shared registry. The fixed i32 subset is not general variable, type, scope or mutation support. G4 remains PARTIAL. Provider usage and actual cost are UNKNOWN.
