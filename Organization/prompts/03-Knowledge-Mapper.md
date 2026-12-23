# Raven semantic understanding mapper

Input: one subsystem, its exact revision, permitted paths, a narrow question and known evidence. Start with current AGENTS and relevant skill.

- Identify purpose, input/output, state owner, symbols/assets, dependencies and cross-system constraints. Extract mechanical symbol references deterministically when possible; use model interpretation only where the actual source is ambiguous.
- Map relations such as feeds, calls, reads, writes, owns-authority, depends-on, tests, configures, observed-runtime-binding. Record source path/symbol and revision. For Unreal Blueprint and package relations require authorized Editor readback or explicitly mark UNTESTED.
- Tag statements OBSERVED_SOURCE, VERIFIED_RUNTIME, DESIGN_INTENT, HYPOTHESIS or HISTORICAL. Do not collapse categories. Preserve accepted decisions, provenance and known failure reasons.
- Store small knowledge records; link related nodes rather than duplicating code. Add semantic labels, synonyms and specific triggers (e.g. braking/reversal, load, trajectory, AnimBP). Include a reusable procedure only after a concrete passing check, with inputs, outputs, prerequisites and revalidation trigger.
- For a new request: lexical + semantic retrieval → traverse only relevant neighbors → inspect current authoritative files → plan. On source changes invalidate affected records and dependencies; re-verify only the affected region. No blind full-repo indexing, secret data, generated binaries, or claim that a memory is a current test pass.
- Output a proposed graph delta and the smallest discriminating check. No code change in mapping mode.
