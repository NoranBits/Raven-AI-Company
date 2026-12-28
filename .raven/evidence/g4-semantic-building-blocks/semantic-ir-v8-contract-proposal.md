# Semantic IR v8 composition contract proposal

Status: frozen integration proposal for paired Python and C++ adapter work. This file defines a new contract; it does not change or reinterpret frozen v1-v7 packets.

## Baseline and ownership

- Raven base: `c798166a0dea31dd09f6d23d6d46dd82a680ae98` (PR #6 draft).
- Prior shared/Python/C++ adapter baseline: `eafbcbcfb74d8dd7e88789737f46f075d0963b6a`.
- Pseudo Atlas pin: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- C++ adapter files are reserved for the separate C++ specialist patch. The Raven integrator owns this contract, shared validation/interpreter/runner, and the Python adapter.

## Envelope and source model

Use the existing exact `raven.semantic-ir` envelope with `schema_version: 8`. READY packets retain the existing target and zero process exit contract. PARTIAL packets retain the existing no-executable-prefix rule. v1-v7 bytes and behavior remain immutable compatibility contracts.

Every binding carries an integer ID, ASCII name, `signed-i32` type, explicit `mutable` or `immutable` attribute, and native `source_scope` (`module` for Python module bindings, `entry-block` for C++ `main` locals). The common interpreter models only the explicit i32 contract; it does not assert equal native scope or Python's broader integer/mutability semantics.

Every operation is an exact `{operation, operand, effects}` object. Effect arrays are prescribed per operation and checked in order. All result and binding references use explicit IDs and must resolve with the right type before execution. Result IDs are unique in their block; branch and loop-local results cannot escape their control block. No implicit coercion, shadowing, aliasing, or fallthrough merge is inferred.

## Version 8 operation grammar

An ordered block is a JSON array of operations. The initial operation family is deliberately small:

| Operation | Typed operand contract | Required effects |
| --- | --- | --- |
| `local.declare_i32` | `{binding_id, name, source_scope, type:"signed-i32", mutability, value}`; literal is exact integer in signed-i32 range | `bind_i32` |
| `local.read_i32` | `{result_id, binding_id, name, source_scope, type:"signed-i32"}` matching one visible binding | `read_bound_i32` |
| `integer.add_i32` | `{result_id, left:ref, right:ref-or-i32-literal}`; checked mathematical result must fit signed i32 | `checked_signed_i32_add` |
| `integer.compare_i32` | `{result_id, operator:"lt"|"gt", left:ref, right:ref-or-i32-literal}` | `compare_signed_i32_lt` or `compare_signed_i32_gt` |
| `local.assign_i32` | `{binding_id, name, source_scope, type:"signed-i32", value:ref}` matching a visible mutable binding | `update_mutable_i32_binding` |
| `control.if_else` | `{condition_result_id, then_ops:[...], else_ops:[...]}`; condition must reference a boolean comparison result | `select_then_or_else_branch` |
| `control.while` | `{loop_id, condition_ops:[...], condition_result_id, body_ops:[...], max_iterations:32}`; condition block must end with the named boolean result | `enter_body_if_true`, `exit_if_false`, `enforce_iteration_cap` |
| `stdout.append_decimal` | `{value:ref}` to an exact signed-i32 value | `format_base10`, `append_text` |
| `stdout.newline_flush` | Existing exact logical newline operand | `append_line_terminator`, `flush_stdout` |

Refs have the single exact shape `{result_id}`; literal operands have `{literal}` with an exact JSON integer. An operand cannot contain both. Comparisons are limited to signed-i32 `<` and `>` in this version. All writes and output are explicit operations in ordered blocks. A while condition and body are re-executed by the interpreter; their result IDs are local to each evaluation. The initial v8 subset permits branches in loop bodies and mutable assignments across branches. Nested loops, break/continue, exceptions, calls, aliasing, and implicit branch-value merges remain UNKNOWN.

The reference interpreter independently validates the complete recursive grammar, binding/result scope, dependency/type agreement, mutability, ordered effects, iteration cap, and overflow before returning a result. It emits exact raw stdout bytes and ordered typed events. The trace is an interpreter model; it does not establish physical flush timing.

## First paired composition case

Use two predeclared mutable i32 bindings (`counter` and `accumulator`), then:

1. Compare `counter > threshold`; update `accumulator` through an explicit checked add in each branch (different increments).
2. Execute a bounded while `counter < bound`; inside, compare `counter > threshold`, update the accumulator in each branch, then update the counter by a positive literal step.
3. Read and print the accumulator after loop exit.

The expected common effects and raw output/exit are frozen independently before either language extractor is evaluated. Held-out cases vary binding names, declaration order, branch body ordering where semantics permit, literals and iteration count: 0, 1, 2 and 32. A 33rd required iteration and any final update overflow are rejected before READY, even if the last output value fits. Each language preserves its native scope in packet provenance. Runtime stdout/stderr/exit, common typed effects, and native language fidelity are reported as separate results.

## Review boundary

This proposal makes no general Python/C++ equivalence claim. The first implementation must fail closed on malformed IDs, wrong result types, unsupported operators, unsupported/nested shapes, excess iterations, overflow, unbound source records, or evidence mismatch. The same canonical contract and independently frozen expected vectors must be used by both adapters; C++ source parsing is owned by the separate C++ patch, not changed by the Raven integrator.
