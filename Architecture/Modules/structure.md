# 09 · Organization builder
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Builds a complete unit from a reusable template.

## Responsibility
Agent builder: role, skill, prompt, I/O, tool and stop contract. CEO builder: dependencies, subtasks, allocation. Board builder: shared decision boundaries, scope and budget. Owner Agent builder: representation of approved goals. One configurable reusable template; no automatic agent spawning.

## Inputs and outputs
- Input: Owner goal, proven role/skill contract, available budget
- Output: Proposed unit/topology and task contracts
- Tools / permissions: Canonical role/skill memory, parent coordination; no inherited tool authority

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Agent / worker unit](agent.md): **new subunit** — Optional recursion if subtask warrants it
- Outgoing → [Strategic and technical boards](boards.md): **new scope / board** — Optional return to same organizational pattern
- Outgoing → [CEO / local coordinator](ceo.md): **contract** — Narrow role and task; configurable unit count
- ← Incoming [Raven Memory Engine](memory.md): **role / skill record** — Agent/board builder reuses proven contracts
- Outgoing → [Adapter builder / integration](adapter.md): **capability contract** — Builder plans integration and checks adapter
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Owner goal, proven role/skill contract, available budget) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Proposed unit/topology and task contracts) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
For a new animation task, reuse the known worker contract. Do not create a new board without a genuine cross-domain need.

## Failure handling
- Risk: Self-amplifying recursion and duplicate roles.
- Mitigation: Smallest useful leaf, deterministic dedup, budget/scope, explicit termination.
- OPEN / missing evidence: Builder contracts are designs; concrete topology and schema not implemented.

## Related sources
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)
- [Organization/prompts/01-CEO-Bootstrap.md](../../Organization/prompts/01-CEO-Bootstrap.md)
- [DESIGN-HANDOFF.md](../../DESIGN-HANDOFF.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-structure)
<!-- END GENERATED QUALITY LINK -->
