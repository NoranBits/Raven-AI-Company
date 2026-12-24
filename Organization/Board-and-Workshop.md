# Recursive governance: boards, local CEOs and workshops
Status: proposed refinement to the organization model; not deployed.

The entire AI unit from the original visual model is the reusable template. A parent agent can act as the task requester for a child unit, but cannot create new owner authority. The architecture may repeat at further levels without changing the node contract. An execution budget, dependency graph and explicit terminal condition bound real expansion.

## Decision layers
- **Ultimate authority:** the actual human owner at the outer boundary; a designated Authority Agent/person may take over scoped leadership decisions through an [explicit authority mandate](Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession). A local authority is not a new source of permissions.
- **Strategic board:** optional cross-board decisions: resource allocation, accumulated priorities, disagreements and high-impact conflict. A board is a logical coordination group, not automatically a new group of concurrently running expensive models. It may consist of representatives and deterministic rules; convene only when it has a distinct decision.
- **Domain board(s):** optional coordination across several local CEOs, focusing on dependencies between domains, risk and evidence consistency. May be nested only when justified; decisions and budgets are scoped.
- **Local CEO:** manages a specific workload, generates child prompts, assigns skills and verified access, aggregates evidence and stops affected branches on exceptions.
- **Workshop:** the shared workspace at each unit; exposes scoped views of the canonical tasks, evidence, and memory, not duplicated independent truths. An umbrella workspace offers aggregate views for boards. Give each layer the necessary information, not entire lower-level context.
- **Agent workers:** the same node template, with real model, instructions, skill, tool/MCP and evidence. Direct execution tools belong primarily at the lowest appropriate level. A higher layer uses planning/coordination/record tools for its own work, not duplicated search, calculation, file edits or tests already performed below. Independent verification is justified only by specific evidence gaps, conflicts or important risks.

## Flow
Goal and reserved budget flow down; task status, verified evidence, actual usage where exposed, unresolved risk and decision requests flow up. A CEO may generate child prompt contracts; boards can allocate objectives to CEOs. A valid delegated authority may approve decisions within its explicit mandate; human-reserved or expanded scope requires the human. No level grants itself tools or permissions merely by hierarchy.

## Anti-redundancy
Do not duplicate a lower-level tool call when its evidence is current and adequate. Reuse its summary plus exact references. Expand a question only when it can answer a named unknown. Stop on no-progress, usage anomaly, conflicting evidence, inaccessible tools or ownership/gate problem. The higher level must not bypass a stopped branch by launching another worker. A single agent can be its own CEO at small scale; the board layers stay dormant until actual cross-domain coordination requires them.

## Adopt later
Use provider-neutral logical CEO roles with optional scalable boards. It does not activate a board, dispatch agents, or replace existing approved Raven rules. Validate using one controlled task and measure whether an added layer improves decisions per token. See Board-Workshop-Recursive-Governance.pdf.

## Physical device layer (independent of organizational hierarchy)
A device is an execution node, not a rank. The same laptop or desktop can host several different logical agent roles (and bounded subagents) if they have verified session access, authorized tool routes, capacity, task ownership, matching project/revision and budgets. A CEO may also run on either device. Map each task and actor to an execution device at dispatch time using the capability registry; one device may execute many roles sequentially or independently when resource/ownership limits permit. Track CPU/RAM/GPU where needed, connection status, provider quota and task leases separately. Summaries flow upward through CEOs and boards regardless of host. A device going offline pauses only its affected tasks; do not silently duplicate them on another device. No actual device capacity or automatic launch channel has been verified for this design.
