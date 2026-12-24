# 03 · CEO / local coordinator
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Turns the desired outcome into independent work packages.

## Responsibility
Each local CEO receives a goal, plans dependency order and task prompts. A worker can lead a nested unit. The parent verifies results and receives only the necessary summary.

## Inputs and outputs
- Input: Goal, task contract, budget, evidence
- Output: Subtasks, dependencies, acceptance tests
- Tools / permissions: Task distribution, memory view, status; execution tools only with a separate mandate

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Strategic and technical boards](boards.md): **priority, focus** — Technical boundary → local task; return: summary
- Outgoing → [Workshop / shared backbone](workshop.md): **task contract** — Assignment, state, evidence; return: status
- ← Incoming [Organization builder](structure.md): **contract** — Narrow role and task; configurable unit count
- ← Incoming [Evidence, QA and pilot](proof.md): **acceptance / blocker** — Summary and reference
- Outgoing → [Strategic and technical boards](boards.md): **verified summary** — Scoped result and conflict/decision request return to the board
- ← Incoming [Workshop / shared backbone](workshop.md): **task status / evidence** — Return task outcomes, conflicts and checkpoint references to coordinator
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Goal, task contract, budget, evidence) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Subtasks, dependencies, acceptance tests) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
The CEO plans separate read-only source inspection, Editor asset verification and evidence aggregation; launches only authorized branches.

## Failure handling
- Risk: Multiple workers receive the same task; waiting.
- Mitigation: Unique task ID, one writer, dependency queue, lease, verified handoff.
- OPEN / missing evidence: CEO is a logical role assignable to any capable authorized host; no vendor-default leadership. Actual host capability and cost remain to verify.

## Related sources
- [Organization/prompts/01-CEO-Bootstrap.md](../../Organization/prompts/01-CEO-Bootstrap.md)
- [Organization/contracts/Control-Plane.md](../../Organization/contracts/Control-Plane.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-ceo)
<!-- END GENERATED QUALITY LINK -->
