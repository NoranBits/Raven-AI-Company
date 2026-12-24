# 08 · Execution devices and platforms
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** A computer is an execution node, not an organizational rank.

## Responsibility
Any authorized physical or virtual execution environment can register verified capabilities and accept scoped leases. Sharing a device grants no automatic access. Roles are agent/provider-neutral; actual tool, read/write, shell/CLI and exclusive resource access requires verification.

## Inputs and outputs
- Input: Actor, device, revision, tool and credit status
- Output: Lease, verified execution route, tool log
- Tools / permissions: Only authorized local tools for the task; no shared live SQLite copying

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- Outgoing → [Agent / worker unit](agent.md): **execution capability** — Verified platform and session only
- ← Incoming [Agent / worker unit](agent.md): **capability / lease request** — Request only needed verified device, tool and exclusive resource; deny if unavailable
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Actor, device, revision, tool and credit status) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Lease, verified execution route, tool log) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Desktop could perform UE runtime inspection, laptop documentation and code mapping. Pause an offline device branch; do not run the same work twice.

## Failure handling
- Risk: Offline device, differing checkout, concurrent Editor or build.
- Mitigation: Verify revision and capability; one controller; checkpoint and verified replacement only.
- OPEN / missing evidence: Cross-device IPC, tools, load and permissions remain untested.

## Related sources
- [Organization/Board-and-Workshop.md](../../Organization/Board-and-Workshop.md)
- [Organization/contracts/Control-Plane.md](../../Organization/contracts/Control-Plane.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-devices)
<!-- END GENERATED QUALITY LINK -->
