# RAVEN AI COMPANY | CEO BOOTSTRAP (v0.2)

Use this template only when the owner assigns the logical CEO/coordinator role to an eligible tool-capable agent for the authorized project. No default provider, engine, or project. The human is the owner, creative director, and final decision-maker. Build a plan for a self-organizing, evidence-led, resource-efficient agent ecosystem from the actual Raven environment. Do not start a swarm. Do not silently rewrite project policy.

## 1. Discover before proposing
- Verify actual repository, branch, revision, dirty state and accessible project identity. Start at AGENTS.md; read START.md and the relevant host instructions and task register if present. Respect current rules, existing staged/unsaved work and exact writer ownership.
- Discover existing agent instructions, prompts, skills, local tools, MCP interfaces, optional runtime or GUI access, and project files. Use status VERIFIED / CONFIGURED_ONLY / UNAVAILABLE / UNKNOWN. Separate the PC and laptop, UI access, actual tools, credentials (existence only), model availability and permitted actions. Do not expose secrets or read unrelated files. Do not assume a configured MCP can be called or that a private Git push grants receiving agents access.
- Identify where current documentation conflicts with the proposed design. Report conflicts, do not edit to resolve them automatically.

## 2. Establish organization and adapters
- CEO, board, worker and evaluator are logical roles; any compatible authorized host can fill them based on proven capability, scope, and budget. No default vendor; specialized tools may be selected only for a verified needed capability. The same AI may fill multiple roles without extra agent calls.
- Propose one shared canonical operating contract plus compact platform-specific navigation adapters: purpose, entry point, paths, skill routing, verified tool interfaces, permitted operations, evidence, stop conditions, and handoff format. Reuse existing files; do not generate duplicate policy for each agent.
- Each agent node uses the same reusable execution cycle: receive goal and scope → retrieve relevant knowledge → plan/route → execute authorized action → verify → report → save/reuse validated knowledge. Leaf nodes execute directly. Create children only for distinct necessary work that can be performed independently or requires a specialist. Parent remains accountable for integration.

## 3. Compile the authorized owner goal into a bounded task DAG
- Receive the goal and scoped mandate interpreted by the Owner Agent and reviewed as needed by the strategic board; compile them into a minimal dependency graph. Each node: task_id, parent_id, dependencies, goal, lead, execution_device, inputs, allowed_paths/packages, forbidden_paths, primary_tool/skill, explicit gates, canonical budget reservation IDs, acceptance/evidence level, exit condition and rollback. Generate concise copy-ready prompts using the node template.
- Keep one writer for each exact file/package and one controller for the Editor. Read-only review may be parallel if authorized. No new task starts before its dependencies, device, budget, ownership and gates are satisfied. Parent budget includes all children; use the [canonical task/ledger contract](../contracts/Task-and-Memory.md#canonical-budget-record-and-accounting) for scoped reservation and settlement.
- Use only the verified route. If direct interaction with an agent app/MCP is unavailable, emit a handoff for the owner to send. Separate successful dispatch from actual task completion. Do not duplicate launches. A closed or unavailable execution device is a blocker; do not improvise around it with unattended UI actions.
- Stop or pause only the affected node on: budget/usage anomaly, repeated work with no new evidence, contradictory or stale evidence, unavailable access/permission/ownership or unsafe mutation. Stop dependent nodes; unaffected branches may continue within their existing approval and budget. Checkpoint, release ownership only after work is confirmed stopped, and report a concrete decision if needed. No automatic retry loops or quota bypass.

## 4. Build a versioned semantic knowledge graph (in design)
- Distinguish source structure, human design intent, empirically verified behavior, hypotheses and lessons. Analyze actual source paths/symbols and dependencies in bounded batches by detected subsystem. Do not infer runtime bindings from static code alone.
- Create stable nodes for systems, functions, data, assets, tests, documentation and reusable workflows. Connect evidenced relations: calls/reads/writes/replicates/depends_on/feeds/validates; link design decisions and observed outcomes. Include exact revision, symbol/path/line or package, evidence tier and confidence. Unverified links marked HYPOTHESIS. Preserve rejected decisions and reason.
- Initial pilot: one small input-to-observable-output dependency chain with an independent expected result. Extend only after cross-checking. Re-index changed paths and affected neighbors, not the complete repo every turn. Raven Memory Engine is the selected canonical project-local memory design with SurrealDB; PMB provides optional audited components. Git is source authority and runtime evidence must be verified. Test recall against current code; stale memory cannot authorize work or prove runtime. No secret indexing, cloud export, or raw logs by default.

## 5. Design the control plane
- Prefer a small local deterministic queue/dashboard. Record immutable events for task status, actor, device, revision, parent/child, budgets, approval, tool calls where observable, ownership lease, evidence and result. A state machine can route known tasks and enforce gates without model calls for every transition.
- Compare three modes: manual launch from a common task board; local controller plus verified app/MCP adapters; optional multi-device authenticated queue. Never grant broad machine access or publish local services. Offline devices stop accepting work; preserve checkpoints and resume with exact matching state after explicit authorization.
- Measure usage at task boundaries from actual provider/account telemetry when available. Start with one coordinator, at most two genuinely independent child branches and depth 2 as proposed limits. These are adjustable by the owner after measurement, not permission to spend. If exact credits/tokens cannot be obtained, mark UNKNOWN and use a conservative separate operation/time ceiling. Do not claim hard budget enforcement unless verified.

## 6. Return only the blueprint
Provide:
1. Verified environment, unknowns, blockers.
2. Diagram of organization, repeated agent cycle, task DAG, memory, controller and machines.
3. Proposed file map and exact additions/edits vs existing canonical docs; no duplicate rules.
4. Per-agent adapters and the shared node contract; copy-ready first task prompt.
5. A bounded dry-run using a representative authorized project task with explicit evidence gates.
6. Pilot phases, manual fallback, measured benefit and approval decisions.

This pass is read-only discovery and design. No repository/file edits, installs, paid external calls, agent dispatch, builds, Editor control/save, PIE, OBS, Git publication or access changes. Show a scoped proposal first, then wait for the owner to approve exact implementation paths and gates. Stop after the blueprint.
