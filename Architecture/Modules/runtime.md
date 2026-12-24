# 06 · Decision cycle / CoALA
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Prevent uncontrolled task loops.

## Responsibility
Observe → targeted recall → propose → evaluate → choose → authorized action → verified outcome → lesson. Choose the simplest sufficient step. Agentloop inspiration: pause, step, resume, stop; no upstream code copied.

## Inputs and outputs
- Input: Current state, question tree, authorized actions
- Output: One verified step or stop
- Tools / permissions: Deterministic controller; LLM only for interpretation or genuine decisions

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Agent / worker unit](agent.md): **decision cycle** — Action state, checkpoint, stop
- Outgoing → [Hybrid RAG / graph / search](retrieval.md): **targeted recall** — Only when information gap warrants it
- Outgoing → [Evidence, QA and pilot](proof.md): **operation result** — Verifiable feedback and stop reason
- ← Incoming [Evidence, QA and pilot](proof.md): **verification feedback** — Observed acceptance or failure determines finish, bounded correction or stop
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Current state, question tree, authorized actions) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (One verified step or stop) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
If the retarget checklist and fresh proof are available, do not search again. If runtime evidence is missing, flag it and request only an authorized test.

## Failure handling
Use the [central progress and resource guard](../../Organization/contracts/Control-Plane.md#progress-and-resource-guard) to distinguish heartbeat, new evidence, repeated attempts, authority loss and usage rate. Do not build a parallel watchdog.
- Risk: Repeated loop, stale feedback, pause fails to stop.
- Mitigation: Check limits before each action, checkpoint, no-progress stop, STOPPING until actually stopped.
- OPEN / missing evidence: Cost efficiency is unmeasured; original Agentloop stepping is not reused.

## Related sources
- [Organization/CoALA-Integration.md](../../Organization/CoALA-Integration.md)
- [Organization/Runtime-Reference-Principles.md](../../Organization/Runtime-Reference-Principles.md)
- [Knowledge-Builder/Question-Trees.md](../../Knowledge-Builder/Question-Trees.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-runtime)
<!-- END GENERATED QUALITY LINK -->
