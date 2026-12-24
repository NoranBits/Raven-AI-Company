# 15 · Evidence, QA and pilot
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Verify results before treating them as knowledge.

## Responsibility
Separate source, build, runtime and device evidence. Pilot: small folder, condition, loop, interfile dependency and matching official docs. Import readback, search timing, changes/deletion, repeat import, pause/stop. Expand only on measured value.

## Inputs and outputs
- Input: Artifact, task acceptance, revision, test conditions
- Output: Verified / failed / partial / unknown; lesson and new question
- Tools / permissions: Separate QA worker only for authorized test; board receives evidence reference

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Decision cycle / CoALA](runtime.md): **operation result** — Verifiable feedback and stop reason
- Outgoing → [Raven Memory Engine](memory.md): **lesson / fact** — Proven result; procedural only if approved
- Outgoing → [CEO / local coordinator](ceo.md): **acceptance / blocker** — Summary and reference
- Outgoing → [Budget and tool authority](budget.md): **reconciliation** — Verified consumption, released remainder
- Outgoing → [Decision cycle / CoALA](runtime.md): **verification feedback** — Observed acceptance or failure determines finish, bounded correction or stop
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Artifact, task acceptance, revision, test conditions) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Verified / failed / partial / unknown; lesson and new question) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Successful turn clip proves only its build/revision. Multiplayer is a distinct test, not inferred from a screenshot.

## Failure handling
- Risk: Test passes for a different build/asset/client; false done.
- Mitigation: Match revision, replay/log, acceptance criteria, missing evidence explicitly flagged.
- OPEN / missing evidence: At the original design checkpoint there was no working builder prototype, PMB test or live runtime. Later isolated tests are recorded in [CONTINUE.md](../../CONTINUE.md); end-to-end integration is still unverified.

## Related sources
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)
- [Organization/examples/Movement-Dry-Run.json](../../Organization/examples/Movement-Dry-Run.json)
- [DESIGN-HANDOFF.md](../../DESIGN-HANDOFF.md)

[Module status and evidence](../../Organization/contracts/Task-and-Memory.md#module-status-and-evidence-projection): runtime RUNNING is not verification, and verified isolated code is not an integrated runtime. Check current evidence, scope, revision and dependency fingerprint before changing any status badge.

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-proof)
<!-- END GENERATED QUALITY LINK -->
