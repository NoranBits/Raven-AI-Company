# 05 · Agent / worker unit
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** The smallest reusable AI unit.

## Responsibility
Input, model, instruction, skill, tool/MCP, memory, controlled cycle, output and evidence. Higher-level agents coordinate; leaf workers use tools. The builder creates another logical unit from the same contract only when needed.

Each task receives a generated [least-privilege capability grant](../Capability-Grants.md). Read/write roots, devices, tool IDs, exact CLI argument vectors and permitted destinations are distinct. No role grants privileges; narrow inherited scopes, default deny. The pure policy helper, limited isolated POSIX file broker and independent retest method are tested; full host enforcement remains open.

## Inputs and outputs
- Input: Goal, scope, concrete acceptance, budget
- Output: Result, evidence, status, unknowns
- Tools / permissions: Only authorized file/search/Editor APIs; no automatic access

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Workshop / shared backbone](workshop.md): **task / result** — Scoped record and evidence; bidirectional
- Outgoing → [Organization builder](structure.md): **new subunit** — Optional recursion if subtask warrants it
- ← Incoming [Budget and tool authority](budget.md): **before action** — Budget and permission gate; not a new quota
- Outgoing → [Decision cycle / CoALA](runtime.md): **decision cycle** — Action state, checkpoint, stop
- ← Incoming [Execution devices and platforms](devices.md): **execution capability** — Verified platform and session only
- Outgoing → [Pseudo Atlas / code interpretation](pseudo.md): **source discovery** — Assigned builder worker
- Outgoing → [Workshop / shared backbone](workshop.md): **result / checkpoint** — Submit scoped result, failure, actual usage and evidence without duplicating memory
- Outgoing → [Execution devices and platforms](devices.md): **capability / lease request** — Request only needed verified device, tool and exclusive resource; deny if unavailable
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Goal, scope, concrete acceptance, budget) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Result, evidence, status, unknowns) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
The source worker locates the relevant animation data path; the Editor worker examines runtime only with separate approved access.

## Failure handling
- Risk: Unauthorized operation; confusion between source and runtime.
- Mitigation: Gate first, label evidence type and revision, stop affected branch.
- OPEN / missing evidence: Any compatible authorized agent or deterministic worker can fill any capability-matched logical role. Actual live platform interfaces and telemetry remain open; isolated usage adapters are tested.

## Related sources
- [Organization/prompts/02-Node-Execution.md](../../Organization/prompts/02-Node-Execution.md)
- [Organization/CoALA-Integration.md](../../Organization/CoALA-Integration.md)
- [Organization/Runtime-Reference-Principles.md](../../Organization/Runtime-Reference-Principles.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-agent)
<!-- END GENERATED QUALITY LINK -->
