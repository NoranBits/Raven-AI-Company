# Semantic IR v1 reference interpreter

- Baseline: `c6c5cd5279135012dcb4ed7c4a4723bc938e5719`; branch `codex/g4-cpp-helloworld-blind`, existing draft PR #6.
- Pseudo Atlas pin: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- API: `raven_knowledge.reference_interpreter.interpret_semantic_ir(packet, *, output_encoding="ascii", newline_mode="LF")`.
- Focused command: `python -m unittest tests.test_reference_interpreter -v` using existing Python 3.11.18 environment and pinned local parser. Result: 5 passed, 0 failed, 0 skipped, 0.079 s.
- Coverage: different printable ASCII strings, multiple segments, empty string, LF/CRLF, modeled append/newline/flush/exit event order, exact typed exit, invalid encoding/environment, malformed/tampered operation shape/effects/operand/exit, and PARTIAL rejection. Real pinned Python and C++ exporter packets produce the same varied `Raven semantic probe 54!` bytes.
- Frozen output comparison: packet segments `second` and ` then first`, translated as MSVC Windows CRLF, produce exactly 19 bytes `second then first\r\n`, SHA-256 `c3f0cc1cd49ead37bf3749e0006091445e1bd54fed90e4a975f81d779d165259`; stderr is empty (SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`), exit status is 0. This matches the previously captured exact MSVC comparison evidence; the source program was not run again.
- The oracle returns bytes and modeled events only. Source execution in this checkpoint: NOT RUN; the frozen verified raw output comparison was reused with explicit MSVC CRLF behavior. The interpreter does not perform an actual flush or prove general language equivalence. G4 remains PARTIAL. No database/service/provider call, installation, external model or paid resource was used; actual usage/cost UNKNOWN.
