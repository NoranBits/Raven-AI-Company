# G4 v5 signed-i32 condition slice

## Scope and result

Added a versioned semantic-IR v5 slice for one signed-i32 literal binding, one exact read, signed `>` against one signed-i32 literal, and a single `if/else` with one supported decimal-output statement in each arm. The packet preserves the selected branch dependency and both arm values. The reference interpreter independently evaluates the comparison and emits `branch_select` followed by only the chosen output, newline, modeled flush and exit effects.

Python fixtures preserve `module` scope; C++ fixtures preserve `entry-block` scope. The v5 packet has no mutability field. The accepted C++ source subset requires a `const std::int32_t` binding. The fixture has no arithmetic operation or overflow case. Flush is modeled, not physically instrumented.

## Verification

Focused command, using the existing Python 3.11.18 environment and pinned local parsers:

```powershell
python -m unittest tests.test_i32_condition tests.test_cpp_semantic_dispatch tests.test_i32_local_binding tests.test_i32_add_ir tests.test_reference_interpreter tests.test_python_semantics tests.test_unknown_registry -q
```

Result: 57 passed, 0 failed, 0 skipped. `git diff --check` passed (Git emitted only existing LF-to-CRLF working-copy warnings). The tests exercise both outcomes from both parser adapters, exact dependency/effect validation, strict malformed-reference rejection, source-bound UNKNOWN for unsupported operator/type/statement shapes, registry capture, and frozen v3/v4 compatibility.

Four canonical packets and source-side evidence are retained in `packets/`, `sources/` and `source-evidence/`. Packet byte lengths and SHA-256 values:

| Packet | Branch | Scope | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| `packets/python-true.json` | then | module | 1007 | `ce0d78d1136afe74b83654d0394108ef0add055665883ff92e011270e13cb61a` |
| `packets/python-false.json` | else | module | 1007 | `06143c126effee5eecfa5fa3dcaff7e3a3ce7345cea29ea757fd227ea393f5d4` |
| `packets/cpp-true.json` | then | entry-block | 1017 | `393b957f90e828a8da0dc0c6657b948265c8b4926ad5bc3f05ea8bcddea13a96` |
| `packets/cpp-false.json` | else | entry-block | 1017 | `8c3519d1a73fb18240cf7d05d5299e040430b64fd9f98cc12d46b790d8865e84` |

Each frozen packet was read back from disk and interpreted with both LF and CRLF output modes. Then-arm output was `41\n` (LF bytes `34310a`, CRLF `34310d0a`), exit 0, selected branch `then`; else-arm output was `17\n` (LF `31370a`, CRLF `31370d0a`), exit 0, selected branch `else`. The Python originals ran once each on Windows and emitted CRLF; exact stdout, empty stderr and exit 0 matched the interpreter's CRLF result. Raw details and hashes are in `acceptance.json` and `interpretations/`.

The unsupported `<` near-miss returns `PARTIAL` with `I32_CONDITION_OPERATOR_UNSUPPORTED`; both pinned parser tests require a verified source location. No C++ original was compiled or run for this slice: `cl` was absent from the current PATH and no compiler environment was activated. The reference output from C++ packets is therefore interpreter evidence, not C++ runtime evidence.

## Prior blind failure evidence correction

The prior v4 candidate declares three variables (`meter`, `read_result`, `result`), not two. Its packet has one binding. The packet does not encode mutability; the accepted C++ source subset separately requires a `const` binding. The unchanged failing candidate, corrected score and narrow reusable avoid rule remain in [the prior v4 evidence](../g4-i32-binding-add-blind-roundtrip/README.md).

No new blind reconstruction was run for v5. G4 remains PARTIAL; usage and cost are UNKNOWN.
