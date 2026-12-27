# Language-independent semantic IR — bounded v1 through v7

## Purpose and boundary

Raven adapters deterministically parse authorized source and normalize only semantics they can prove. Runtime translation may consume this IR, but the parser does not infer intent, call an agent, compile or execute input, or choose an implementation for an unknown construct. Source language, parser version, immutable source hash, source map and comments remain provenance on the source-side evidence object; none enter a blind packet unless the target contract explicitly needs them.

Version 1 is deliberately narrow: one standalone console program, ordered printable-ASCII text output, one line terminator and a final stdout flush, with process exit status zero. Python source encoding is detected using Python's tokenizer rules. The adapter accepts UTF-8 and UTF-8 with BOM; other encoding declarations, invalid encoding names and NUL source bytes fail closed. It then uses the pinned Pseudo Atlas Python AST converter and reparses the exact supplied bytes; the canonical parser record must match byte-for-byte source hash and canonical JSON structure. The first Python projection accepts only one builtin `print` call with one printable-ASCII string literal or `+` tree of such literals and explicit `flush=True`. Control characters and NUL string values are `PARTIAL/UNKNOWN`. The existing C++ exporter contract stays intact; a separate deterministic normalizer maps its supported `std::cout` literal chain ending in `std::endl` into the same IR.

Version 2 adds exactly one integer operation: `integer.add_i32` over two signed 32-bit integer literals, followed by decimal output, newline and modeled flush. Both operands and their mathematical sum must fit `[-2147483648, 2147483647]`; bools, floats, suffixed or otherwise ambiguous literals, out-of-range operands and overflow are `PARTIAL/UNKNOWN`. Python's arbitrary precision is not generalized: only additions satisfying the same signed-i32 bounds are accepted. The C++ adapter requires explicit `static_cast<std::int32_t>` operands and does not infer a width for plain `int`. The operation and typed literal operands remain in the packet for independent interpretation; it is not reduced to a precomputed output literal. Division, modulo, variables, input and wider arithmetic remain unsupported.

Version 3 adds one initialized signed-i32 binding and one read before decimal output. The Python adapter accepts exactly a module-level ASCII identifier assigned one signed-i32 integer literal, then read by one builtin `print(name, flush=True)`. Python's unbounded integer domain is restricted to the signed-i32 interval for this rule. The C++ adapter accepts exactly one `const std::int32_t` local initialized from a signed decimal literal inside parameterless `int main()`, then read once by `std::cout` and terminated with `std::endl`; plain `int`, mutable declarations, other types and ambiguous literal forms are UNKNOWN. The neutral operations preserve binding identity, name, scope, type and literal value, then an exact read dependency. Reassignment, augmented assignment, use before definition, shadowing, extra statements and unresolved or mismatched reads fail closed. This is a finite single-binding rule, not general variable or scope support. The reference interpreter computes decimal output from the bound value; its flush remains modeled only. For byte compatibility, the frozen v3 C++ packet labels this local binding `module`; v4 and v5 C++ packets use the explicit `entry-block` scope.

## Canonical packet shape

The validator accepts only this top-level field set and the operation order below. `PARTIAL` packets contain explicit `unknowns`, a null entry and no operations. They cannot carry a partially trusted executable prefix.

```json
{
  "schema": "raven.semantic-ir",
  "schema_version": 1,
  "status": "READY",
  "target": {"language": "C++", "standard": "C++20", "program_kind": "standalone-console"},
  "entry": {"process_exit_status": 0},
  "operations": [
    {"operation": "stdout.append_text", "operand": {"type": "ascii-text", "segments": ["..."]}, "effects": ["append_text"]},
    {"operation": "stdout.newline_flush", "operand": {"type": "line-terminator", "value": "\n"}, "effects": ["append_line_terminator", "flush_stdout"]}
  ],
  "unknowns": []
}
```

The v2 packet keeps the same envelope with `schema_version: 2` and this exact ordered operation sequence:

```json
[
  {"operation":"integer.add_i32","operand":{"type":"signed-i32-literals","left":-11,"right":8},"effects":["checked_signed_i32_add"]},
  {"operation":"stdout.append_decimal","operand":{"type":"decimal-i32-result","result_of":0},"effects":["format_base10","append_text"]},
  {"operation":"stdout.newline_flush","operand":{"type":"line-terminator","value":"\n"},"effects":["append_line_terminator","flush_stdout"]}
]
```

The independent validator rejects extra fields, unknown operations/reason codes, wrong operand types (including boolean/float values where an exact integer is required), non-printable-ASCII text, missing/reordered operations, altered effects and incomplete `READY` coverage. Language-specific properties such as C++ literal array extent and Python parser record IDs stay outside the neutral packet. Source-side path/project/revision/parser/hash/map and exact supported or unsupported node spans are exposed only after canonical source binding succeeds. Binding failures return a fixed unknown packet and do not echo untrusted map, ID or location data. `stdout.append_text` segments preserve source order while allowing language-specific expressions with the same proven ordered text to normalize to one value sequence.

The Python source-encoding rule follows the [Python 3.11 lexical-analysis reference](https://docs.python.org/3.11/reference/lexical_analysis.html): UTF-8 is the default, an encoding declaration may select another encoding, and an initial UTF-8 BOM is ignored for UTF-8 source. Raven deliberately rejects other encodings in v1. The accepted builtin output shape follows the [Python 3.11 `print` reference](https://docs.python.org/3.11/library/functions.html): one object is written to `sys.stdout` by default, followed by the default newline, and `flush=True` forces a flush. This subset does not model redirected streams, custom builtins, non-default `sep`/`end`/`file`, or encoding/error policy.

The v3 binding packet keeps the envelope and preserves the declaration/read dependency:

```json
[
  {"operation":"local.bind_i32_literal","operand":{"binding_id":0,"name":"value","scope":"module","type":"signed-i32","value":-11},"effects":["bind_single_i32_literal"]},
  {"operation":"local.read_i32","operand":{"binding_id":0,"name":"value","scope":"module","type":"signed-i32"},"effects":["read_bound_i32"]},
  {"operation":"stdout.append_decimal","operand":{"type":"decimal-i32-result","result_of":1},"effects":["format_base10","append_text"]},
  {"operation":"stdout.newline_flush","operand":{"type":"line-terminator","value":"\\n"},"effects":["append_line_terminator","flush_stdout"]}
]
```

Version 5 adds one comparison and one two-arm conditional output contract. It requires the exact sequence `local.bind_i32_literal`, `local.read_i32`, `integer.compare_gt_i32`, and `control.if_else_stdout_i32`. The comparison is signed-i32 `>` between the exact read result and one signed-i32 literal. The final operation carries both decimal i32 arms and a strict reference to the comparison; the interpreter emits a `branch_select` event before only the selected arm's output/newline/flush effects. Other operators, nested or extra statements, unsupported types and malformed dependencies are `PARTIAL/UNKNOWN`.

The v5 packet records source scope (`module` for the supported Python fixture and `entry-block` for C++) but does not encode binding mutability as a separate field. The validated `bind_immutable_i32_literal` effect is explicit. Python source is not language-level `const`; this accepted subset contains one assignment and no reassignment. The accepted C++ source adapter separately requires a `const std::int32_t` binding. The two source scopes are preserved in their packets; only bounded observable output is compared. There is no arithmetic operation or overflow case in v5. As with earlier versions, newline translation is an explicit interpreter environment choice and flush is modeled rather than physically observed.

Version 6 adds one bounded mutable counter loop. Its exact ordered IR has one nonnegative signed-i32 literal binding with `bind_mutable_i32_literal`, a condition read and `<` comparison to one nonnegative signed-i32 literal, a `control.while_test` header with fixed maximum 32, body read, decimal append and newline/flush effects, checked positive i32 addition, assignment to the same binding, a back-edge to the condition read, and a false-condition exit. The loop template is represented once; it is not expanded into a per-program list of output values. The reference interpreter executes this finite template and reports each branch/test/update effect.

The v6 source adapters accept only `counter = nonnegative_literal; while counter < nonnegative_literal: print(counter, flush=True); counter += positive_literal` at Python module scope, or the corresponding parameterless C++ `main` with one mutable `std::int32_t` local, `std::cout << counter << std::endl`, and `counter += static_cast<std::int32_t>(literal)`. Zero iterations and at most 32 iterations are supported. Negative initial/bound literals, nonpositive steps, unsupported operators/shapes, malformed dependencies, update overflow and excess iterations are source-bound `PARTIAL/UNKNOWN`. Python's native integer is unbounded, so the adapter explicitly restricts this contract to signed i32. Python scope remains `module`; C++ scope is `entry-block`. Runtime output equality does not establish full language equivalence, and physical flush timing is uninstrumented.

Version 7 composes the existing mutable-i32 binding/read, `<` loop test, `>` comparison, two-arm output, checked update, assignment, back-edge and false exit operations. Each loop-body read drives both the branch comparison and the update; the selected signed-i32 literal is emitted before the counter update. The grammar is one bounded loop with one non-nested greater-than branch, not an unrolled list of outputs. The cap remains 32, and safety checks include the final update even when the last emitted counter itself fits signed i32. A 33-iteration request or a final update overflow is `PARTIAL/UNKNOWN`. The source adapters preserve Python module scope and C++ main entry-block scope. The branch is evaluated at each iteration, so a held-out case can exercise both arms while also validating zero, one, two and 32 iterations.

The v7 Python form is a module-level nonnegative counter assignment, `while counter < bound`, one `if counter > threshold` with exactly one `print(i32_literal, flush=True)` in each arm, followed by `counter += positive_i32_literal`. The C++ form is parameterless `main`, one mutable `std::int32_t` local, a matching `while`, one matching `if/else` with one `std::cout << static_cast<std::int32_t>(literal) << std::endl` in each arm, one checked `counter += static_cast<std::int32_t>(step)`, then `return 0`. Both parsers fail closed for altered operators, extra or nested statements, unsupported literals/types, malformed references, excess iteration count and overflow. Only the exact v7 contract is supported.

## First-building-block coverage matrix

| Area | v1 status | Required semantic contract before support |
| --- | --- | --- |
| String literals and types | Printable ASCII strings only | Preserve exact value and concatenation order. Controls/NUL and non-ASCII remain UNKNOWN; UTF-8 source encoding is required. |
| Variables and assignment | v3: one initialized signed-i32 literal binding and one exact read; no mutation or shadowing | General binding, reassignment, aliasing, scope and evaluation rules. |
| Arithmetic | v2: two signed-i32 literal operands and checked addition only | Division/modulo rounding and sign, variables, evaluation order and floating-point rules remain UNKNOWN. |
| Comparison and boolean operations | v5: one signed-i32 `>` against a literal | Other comparisons, coercions, boolean operations, short-circuit order and language-specific truth rules. |
| Branching and loops | v5: one `if/else` with one supported output per arm; v6: one bounded `<` counted `while`, positive fixed step, max 32 and one output per iteration | Nested/compound branches, other conditions, unbounded loops, iteration order outside v6, break/continue and mutation beyond one counter. |
| Functions | Entry status only | Call/return values, parameter passing, exceptions, evaluation order and exit behavior. |
| Containers | UNKNOWN | Ordering, mutability, aliasing, indexing and iteration contracts. |
| I/O | One stdout text sequence, newline, flush | Stream identity, encoding, newline translation, buffering and error behavior. |
| Exceptions and control flow | UNKNOWN | Throw/raise, handlers, finally, early return and process status. |
| Classes and modules | UNKNOWN | Construction, dispatch, initialization and module loading. |
| Memory and concurrency | UNKNOWN | Lifetime, ownership, synchronization, scheduling and observable races. |

Each later building block is a separately reviewed bounded adapter slice. Add positive values and boundaries, negative/ambiguous syntax, tampered byte/record cases, semantic-conflict cases, and cross-language packet parity before claiming it. Where Python and C++ differ, normalize only with a written, testable target contract; otherwise return `PARTIAL/UNKNOWN`. Do not infer native semantics from names or comments.

### Independent reference interpreter (v1 through v7)

The tiny deterministic interpreter consumes verified IR only, emits specified stdout bytes and exit status, and is checked against frozen expected results and exporter packets. It does not parse or execute source and does not upgrade UNKNOWN. Version 2 independently computes the checked integer sum. Version 3 resolves the exact binding/read identity and formats the stored i32 value. Version 5 independently evaluates the exact signed-i32 comparison and emits only the selected arm. Version 6 evaluates the bounded loop condition, emits the current counter, performs the checked update and follows the exact back-edge until exit. Version 7 composes those comparison and output semantics inside each loop iteration and retains the selected arm, value, update, assignment, back-edge and exit as typed events. `stdout_flush` remains a modeled event, not an observed flush.

`raven_knowledge.reference_interpreter.interpret_semantic_ir(packet, *, output_encoding="ascii", newline_mode="LF")` supports the bounded v1 through v7 subsets. Before validation it rejects non-JSON Python values, non-string object keys, tuples, cycles and non-finite numbers, then snapshots the packet. It calls the shared strict validator and independently checks the execution subset before producing a `ReferenceResult`. The result contains raw `stdout` and `stderr` bytes, exact process exit status, encoding/newline selection and an ordered typed event trace. `newline_mode` is explicitly `LF` or `CRLF`; the neutral packet's logical newline is translated by this environment choice. `stdout_flush` is a modeled event only: this API does not write or flush a real stream, run a source program, or access the filesystem/network. PARTIAL/UNKNOWN, malformed and unsupported packets fail before any result is returned.

The versioned [operation catalog and onboarding manifest](../.raven/evidence/g4-semantic-building-blocks/operation-catalog-v1.json) keeps language adapter versions, evidence and output-versus-semantic comparison statuses in one place. Batch manifest v1 remains a compatibility format that checks event kinds but not typed effect payloads or evaluated module identity; its output explicitly marks those claims unverified. Batch manifest v2 records full ordered typed event values and was verified at its recorded revision; it now blocks on changed evaluated module hashes. Batch manifest v3 retains the prior v1-v6 packet cases, adds v7 held-out cases, checks exact event payloads, and verifies the runner, independent interpreter, shared validator, both language adapters, common adapter loader and pinned Pseudo Atlas gitlink before execution. Run v3 with `python -m raven_knowledge.semantic_batch .raven/evidence/semantic-batch-v3.json --newline CRLF`. PASS means only that the listed frozen packets, typed effects and raw output expectations match under that newline environment and evaluated module/parser identities match. It does not prove general language fidelity or physically observed flush timing. The onboarding checklist is in the catalog and avoids copying fixture data or per-language runner infrastructure.

## Evidence boundary

Finite parser and validator tests establish only this subset. A blind candidate is evaluated separately against the original fixture using exact raw stdout bytes and exact integer exit status, without formatting normalization. Agreement does not establish general Python or C++ equivalence. Provider/model usage remains UNKNOWN unless an authorized host reports measured usage.
