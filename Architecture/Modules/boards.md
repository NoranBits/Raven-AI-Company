# 02 · Strategic and technical boards
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Brings together owner and technical perspectives.

## Responsibility
Strategic board: goals, priorities, resources. Technical board: dependencies, technical decisions, quality. Additional owner or board units can be nested using the same structure; simple tasks do not require every layer.

## Inputs and outputs
- Input: Goal, verified summaries, remaining budget
- Output: Assigned goal, boundaries, decision record
- Tools / permissions: Scoped shared memory and coordination; does not reread every file

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Ultimate authority](owner.md): **goal, mandate** — Required goal and authority; return: decision point
- Outgoing → [CEO / local coordinator](ceo.md): **priority, focus** — Technical boundary → local task; return: summary
- ← Incoming [Organization builder](structure.md): **new scope / board** — Optional return to same organizational pattern
- ← Incoming [Budget and tool authority](budget.md): **reservation** — Budget downward, verified remainder upward
- Outgoing → [Ultimate authority](owner.md): **decision / mission status** — Evidence, unresolved decisions and achieved goal return to the human owner
- ← Incoming [CEO / local coordinator](ceo.md): **verified summary** — Scoped result and conflict/decision request return to the board
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Goal, verified summaries, remaining budget) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Assigned goal, boundaries, decision record) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
The strategic board prioritizes working movement. The technical board coordinates animation, movement and multiplayer validation.

## Failure handling
- Risk: Every small decision launches multiple models; conflicting results.
- Mitigation: Use a board only for genuine technical conflict; STOP without evidence, scope and budget.
- OPEN / missing evidence: Exact board depth and membership must be validated during implementation.

## Related sources
- [Organization/Board-and-Workshop.md](../../Organization/Board-and-Workshop.md)
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-boards)
<!-- END GENERATED QUALITY LINK -->
