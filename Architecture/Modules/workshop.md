# 04 · Workshop / shared backbone
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** One shared workspace, multiple permission-scoped views.

## Responsibility
Task state, results, evidence, decisions and budget live in one canonical record system. Local workshops expose scoped views, not competing sources of truth. The board sees summaries and references.

## Inputs and outputs
- Input: Task ID, revision, state, evidence
- Output: Shared record and permission-scoped view
- Tools / permissions: Each actor can access only records in their authorized scope

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [CEO / local coordinator](ceo.md): **task contract** — Assignment, state, evidence; return: status
- Outgoing → [Agent / worker unit](agent.md): **task / result** — Scoped record and evidence; bidirectional
- ← Incoming [Hybrid RAG / graph / search](retrieval.md): **evidence packet** — Compact scoped knowledge only
- Outgoing → [Raven Memory Engine](memory.md): **state / result** — Shared canonical backbone, bidirectional
- Outgoing → [CEO / local coordinator](ceo.md): **task status / evidence** — Return task outcomes, conflicts and checkpoint references to coordinator
- ← Incoming [Agent / worker unit](agent.md): **result / checkpoint** — Submit scoped result, failure, actual usage and evidence without duplicating memory
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Task ID, revision, state, evidence) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Shared record and permission-scoped view) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
A worker records actual test results and revision. The CEO sees status and a link; the board sees success/failure and the next decision.

## Failure handling
- Risk: Separate data folders diverge; concurrent writes.
- Mitigation: Transactions, canonical ID, one writer, revision check; mark old records stale.
- OPEN / missing evidence: Actual PMB-inspired memory and operational storage integration remains untested.

## Related sources
- [Organization/contracts/Task-and-Memory.md](../../Organization/contracts/Task-and-Memory.md)
- [Knowledge-Builder/Memory-Formats-and-Categories.md](../../Knowledge-Builder/Memory-Formats-and-Categories.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-workshop)
<!-- END GENERATED QUALITY LINK -->
