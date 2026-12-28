# Reusable blind reconstruction rule: preserve the packet's operation budget

**Kind:** local FAILURE / FIX rule, evidence-backed and advisory. It is not a promoted G2 record.

**Evidence:** frozen [v4 packet](../g4-i32-binding-add-blind/packet.json), SHA-256 `71238ea2171ac8f47666ccae5a7342670b8b5c2234dad4011179c536e10e707e`; one-shot [runtime evaluation](evaluation.json); unchanged failed candidate [source](candidate.cpp), SHA-256 `06c6aaad27db4e5fc14f28c861c200b8c992c4145ba44fd9b9a630e5de0c5371`.

## Avoid

- Do not synthesize branches, return paths, or temporary bindings absent from a proven constant operation sequence. Keep binding count and dependency references aligned with the packet.
- Do not assume a runtime overflow check is needed after a deterministic validator has already established that a fixed-width result is representable. If a guard is part of a candidate, check every operation in the guard against the same range; `INT32_MIN - 12` is itself outside signed-i32 range.
- Score the explicit packet contract separately from restrictions imposed by a particular source adapter. The v4 packet does not encode mutability. The existing C++ adapter accepts a `const` binding, but mutability cannot be scored as an explicit packet-field mismatch until a future schema says so.

## Observed result

The candidate declared three variables (`meter`, `read_result`, `result`), added an overflow branch and early return, and then exited 1 before output for the supplied negative value. It compiled successfully; the single execution produced empty stdout and stderr. This failed case identifies a repair direction; it does not demonstrate general blind reconstruction accuracy.
