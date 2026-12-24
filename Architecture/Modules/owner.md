# 01 · Ultimate authority
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Actual human owner at the outer boundary; operational authority is explicitly transferable.

## Responsibility
The human defines the goal, budget and reserved decisions. A designated authority holder can take over scoped decisions and represent the mandate on a leadership board; no self-granted authority.

## Inputs and outputs
- Input: Goal, budget, approval boundaries
- Output: Owner goal record and priority
- Tools / permissions: Authority holder: scoped decision and mandate records; no automatic execution tools

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- Outgoing → [Strategic and technical boards](boards.md): **goal, mandate** — Required goal and authority; return: decision point
- Outgoing → [Budget and tool authority](budget.md): **finite budget** — Total cap and authority
- ← Incoming [Strategic and technical boards](boards.md): **decision / mission status** — Evidence, unresolved decisions and achieved goal return to the human owner
- ← Incoming [Budget and tool authority](budget.md): **accounting / decision** — Return verified root balance, unknown usage and any genuine budget decision
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Goal, budget, approval boundaries) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Owner goal record and priority) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
The human approves a bounded goal and priority policy, then transfers covered decision authority to a designated board representative.

## Failure handling
- Risk: Unclear intent or desired outcome.
- Mitigation: Ask for one precise acceptance criterion; do not infer new authority.
- OPEN / missing evidence: Mandate transfer, expiry, revocation and scoped authority validation remain to be implemented.

## Related sources
- [Organization/Owner-Agent-and-Strategic-Board.md](../../Organization/Owner-Agent-and-Strategic-Board.md)
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-owner)
<!-- END GENERATED QUALITY LINK -->
