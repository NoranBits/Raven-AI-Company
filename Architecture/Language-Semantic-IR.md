# Language-independent semantic IR — bounded v1

## Purpose and boundary

Raven adapters deterministically parse authorized source and normalize only semantics they can prove. Runtime translation may consume this IR, but the parser does not infer intent, call an agent, compile or execute input, or choose an implementation for an unknown construct. Source language, parser version, immutable source hash, source map and comments remain provenance on the source-side evidence object; none enter a blind packet unless the target contract explicitly needs them.

Version 1 is deliberately narrow: one standalone console program, ordered ASCII text output, one line terminator and a final stdout flush, with process exit status zero. Python is parsed by the pinned Pseudo Atlas Python AST converter and then reparsed from the exact supplied bytes; the canonical parser record must match byte-for-byte source hash and canonical JSON structure. The first Python projection accepts only one builtin `print` call with one ASCII string literal or `+` tree of ASCII string literals and explicit `flush=True`. The existing C++ exporter contract stays intact; a separate deterministic normalizer maps its supported `std::cout` literal chain ending in `std::endl` into the same IR.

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

The independent validator rejects extra fields, unknown operations, wrong operand types, non-ASCII text, missing/reordered operations, altered effects and incomplete `READY` coverage. Language-specific properties such as C++ literal array extent and Python parser record IDs stay outside the neutral packet. `stdout.append_text` segments preserve source order while allowing language-specific expressions with the same proven ordered text to normalize to one value sequence.

## First-building-block coverage matrix

| Area | v1 status | Required semantic contract before support |
| --- | --- | --- |
| String literals and types | ASCII strings only | Preserve exact value, encoding and concatenation order; escapes and non-ASCII remain UNKNOWN until byte behavior is specified. |
| Variables and assignment | UNKNOWN | Binding identity, initialization, mutation and evaluation order. |
| Arithmetic | UNKNOWN | Signedness/width, overflow, integer division rounding, modulo sign, evaluation order and floating-point rules. |
| Comparison and boolean operations | UNKNOWN | Operand coercions, short-circuit order and language-specific truth rules. |
| Branching and loops | UNKNOWN | Condition evaluation, branch selection, iteration order and break/continue effects. |
| Functions | Entry status only | Call/return values, parameter passing, exceptions, evaluation order and exit behavior. |
| Containers | UNKNOWN | Ordering, mutability, aliasing, indexing and iteration contracts. |
| I/O | One stdout text sequence, newline, flush | Stream identity, encoding, newline translation, buffering and error behavior. |
| Exceptions and control flow | UNKNOWN | Throw/raise, handlers, finally, early return and process status. |
| Classes and modules | UNKNOWN | Construction, dispatch, initialization and module loading. |
| Memory and concurrency | UNKNOWN | Lifetime, ownership, synchronization, scheduling and observable races. |

Each later building block is a separately reviewed bounded adapter slice. Add positive values and boundaries, negative/ambiguous syntax, tampered byte/record cases, semantic-conflict cases, and cross-language packet parity before claiming it. Where Python and C++ differ, normalize only with a written, testable target contract; otherwise return `PARTIAL/UNKNOWN`. Do not infer native semantics from names or comments.

## Evidence boundary

Finite parser and validator tests establish only this subset. A blind candidate is evaluated separately against the original fixture using exact raw stdout bytes and exact integer exit status, without formatting normalization. Agreement does not establish general Python or C++ equivalence. Provider/model usage remains UNKNOWN unless an authorized host reports measured usage.
