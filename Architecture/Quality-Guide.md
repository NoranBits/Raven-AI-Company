# Raven quality reference

<!-- Generated from the canonical graph, glossary, generation plan and regression fixtures. Do not edit. -->

Design reference only. Check the current gate and affected modules; do not rerun unrelated checks. Read the actual contract and use the listed examples as seed cases, not proof of execution. Missing evidence is BLOCKED or UNKNOWN, never PASS. Authorized real tests remain separate.

Before G2, read the versioned repository. After verified G2 cutover, index these same documents, stable IDs and exact source revisions in the sole Raven Memory Engine. Resolve current authorized revision and scope; do not create or maintain a second glossary database.

Reusable prompt: [Quality Check](../Organization/prompts/05-Quality-Check.md). Open only the relevant checklist and its evidence.

## Glossary

| Term | Canonical definition | Related modules |
|---|---|---|
| Authority mandate | [Definition](../Organization/Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession) | [Ultimate authority](#module-owner), [Strategic and technical boards](#module-boards), [CEO / local coordinator](#module-ceo) |
| Agent Host / Mock Agent Host | [Definition](../Organization/contracts/Control-Plane.md#agent-host-contract-provider-neutral) | [Agent / worker unit](#module-agent), [Adapter builder / integration](#module-adapter), [Execution devices and platforms](#module-devices) |
| Capability grant | [Definition](Capability-Grants.md#one-permission-pipeline-and-regression-method) | [Agent / worker unit](#module-agent), [Execution devices and platforms](#module-devices), [Adapter builder / integration](#module-adapter) |
| Budget ledger | [Definition](../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting) | [Budget and tool authority](#module-budget), [CEO / local coordinator](#module-ceo) |
| Usage telemetry | [Definition](Usage-Telemetry-and-Adaptive-Budget.md#ledger-linkage-and-deterministic-queries) | [Budget and tool authority](#module-budget), [Adapter builder / integration](#module-adapter) |
| Task DAG | [Definition](../Organization/contracts/Task-and-Memory.md#task-dag) | [CEO / local coordinator](#module-ceo), [Organization builder](#module-structure), [Decision cycle / CoALA](#module-runtime) |
| Decision cycle | [Definition](../Organization/CoALA-Integration.md) | [Decision cycle / CoALA](#module-runtime) |
| Checkpoint / resume | [Definition](Generation-State-and-Handoff.md#resume-and-regression) | [Decision cycle / CoALA](#module-runtime), [Raven Memory Engine](#module-memory), [Evidence, QA and pilot](#module-proof) |
| Canonical record | [Definition](../Knowledge-Builder/Record-Contract.md) | [Raven Memory Engine](#module-memory), [Pseudo Atlas / code interpretation](#module-pseudo), [File, folder and project builder](#module-rollup) |
| Memory cutover | [Definition](Generation-State-and-Handoff.md#g2-verified-transition-to-the-sole-canonical-memory) | [Raven Memory Engine](#module-memory), [Workshop / shared backbone](#module-workshop) |
| Module status / evidence | [Definition](../Organization/contracts/Task-and-Memory.md#module-status-and-evidence-projection) | [Evidence, QA and pilot](#module-proof), [Decision cycle / CoALA](#module-runtime) |
| Retrieval / context | [Definition](Modules/retrieval.md) | [Hybrid RAG / graph / search](#module-retrieval), [Vector index / alternative database](#module-vector) |
| Source fidelity / blind reconstruction | [Definition](Regression-Fixtures.md) | [Pseudo Atlas / code interpretation](#module-pseudo), [Evidence, QA and pilot](#module-proof) |
| License gate | [Definition](License-Tier-and-Gate.md) | [Adapter builder / integration](#module-adapter), [Documentation builder / crawler](#module-acquire) |
| Module onboarding | [Definition](Module-Onboarding.md) | [Organization builder](#module-structure), [Adapter builder / integration](#module-adapter), [File, folder and project builder](#module-rollup) |
| Host attachment | [Definition](Project-Entrypoint-Template.md) | [Adapter builder / integration](#module-adapter), [Execution devices and platforms](#module-devices), [Ultimate authority](#module-owner) |
| Generated code and comments | [Definition](../AGENTS.md#generated-code-and-comments) | [Agent / worker unit](#module-agent), [Evidence, QA and pilot](#module-proof) |
| Searchable comment markers | [Definition](../Knowledge-Builder/Record-Contract.md#searchable-code-comments) | [Agent / worker unit](#module-agent), [Pseudo Atlas / code interpretation](#module-pseudo), [Hybrid RAG / graph / search](#module-retrieval), [Evidence, QA and pilot](#module-proof) |
| Pseudo Atlas maintenance responsibility | [Definition](Generation-State-and-Handoff.md#reusable-pseudo-atlas-maintenance-knowledge) | [Pseudo Atlas / code interpretation](#module-pseudo), [Decision cycle / CoALA](#module-runtime), [Raven Memory Engine](#module-memory) |
| Progress and resource guard | [Definition](../Organization/contracts/Control-Plane.md#progress-and-resource-guard) | [Decision cycle / CoALA](#module-runtime), [Budget and tool authority](#module-budget), [Ultimate authority](#module-owner), [Evidence, QA and pilot](#module-proof) |
| Central budget estimator / model comparison | [Definition](Usage-Telemetry-and-Adaptive-Budget.md#central-budget-estimator-and-model-comparison) | [Budget and tool authority](#module-budget), [CEO / local coordinator](#module-ceo), [Evidence, QA and pilot](#module-proof) |

## Generation gates

- [Discovery & scope](#gate-g0-discovery)
- [Canonical records](#gate-g1-shared)
- [Memory Engine](#gate-g2-memory)
- [Hybrid retrieval](#gate-g3-search)
- [Pseudo Atlas & knowledge](#gate-g4-atlas)
- [Control Core & budgets](#gate-g5-control)
- [Integrated Raven](#gate-g6-integrate)
- [Host attachment](#gate-g7-attach)

### Gate g0-discovery

**Discovery & scope**

Acceptance (read against actual evidence):

- [ ] reject absent scope; no implicit access
- [ ] exact source and dependency versions
- [ ] register only confirmed host capabilities
- [ ] no unapproved installs, requests or execution

Contracts and templates: [START.md](../START.md), [.raven/bootstrap.json](../.raven/bootstrap.json), [Architecture/Project-Entrypoint-Template.md](Project-Entrypoint-Template.md), [Architecture/License-Tier-and-Gate.md](License-Tier-and-Gate.md), [Organization/Owner-Agent-and-Strategic-Board.md](../Organization/Owner-Agent-and-Strategic-Board.md)

Modules: [Ultimate authority](#module-owner), [Adapter builder / integration](#module-adapter), [Execution devices and platforms](#module-devices)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `owner.specify_goal`
- `owner.missing_scope`
- `devices.select_capability`
- `adapter.verify_registration`
- `adapter.missing_license`
- `owner.scoped_authority_transfer`
- `owner.authority_revoked_or_widened`

### Gate g1-shared

**Canonical records**

Acceptance (read against actual evidence):

- [ ] same source yields same identity
- [ ] opposite meanings not merged
- [ ] reject mismatched revision/scope and tampered record
- [ ] child grant cannot widen
- [ ] positive and negative capability retest

Contracts and templates: [Knowledge-Builder/Record-Contract.md](../Knowledge-Builder/Record-Contract.md), [Organization/contracts/Task-and-Memory.md](../Organization/contracts/Task-and-Memory.md), [Architecture/Capability-Grants.md](Capability-Grants.md), [Organization/contracts/Module-Status.json](../Organization/contracts/Module-Status.json)

Modules: [Agent / worker unit](#module-agent), [Raven Memory Engine](#module-memory), [Evidence, QA and pilot](#module-proof)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `agent.narrow_grant`
- `agent.deny_widening`
- `proof.matching_revision`
- `proof.wrong_revision`
- `pseudo.canonical_import_identity` — Source export identity is verified by the shared record contract before memory integration.
- `proof.running_not_verified`
- `proof.verified_not_running`
- `proof.dependency_changed`

### Gate g2-memory

**Memory Engine**

Acceptance (read against actual evidence):

- [ ] exact engine and SDK license/capability verified
- [ ] write/read/close/reopen
- [ ] atomic abort and stale expected-version rejection
- [ ] cross-scope denial
- [ ] replay idempotent
- [ ] single canonical store; no dual write
- [ ] separate-process reopen and concurrent expected-version writes against actual selected local engine/SDK
- [ ] exact event IDs and evidence survive interrupted import and restart; no new root budget or duplicate state
- [ ] maintenance procedure versions and exact source references recover after G2 replay; no duplicate maintenance database

Contracts and templates: [Knowledge-Builder/SurrealDB-PMB-Integration.md](../Knowledge-Builder/SurrealDB-PMB-Integration.md), [Knowledge-Builder/Memory-Component-Provenance.json](../Knowledge-Builder/Memory-Component-Provenance.json), [Architecture/License-Tier-and-Gate.md](License-Tier-and-Gate.md), [Architecture/Generation-State-and-Handoff.md](Generation-State-and-Handoff.md)

Modules: [Raven Memory Engine](#module-memory), [Workshop / shared backbone](#module-workshop)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `workshop.shared_view`
- `memory.persist_reopen`
- `memory.stale_write`
- `memory.atomic_abort`
- `memory.process_restart`
- `memory.concurrent_version_write`
- `memory.bootstrap_cutover_replay`

### Gate g3-search

**Hybrid retrieval**

Acceptance (read against actual evidence):

- [ ] known results with exact scopes/versions
- [ ] exclude stale and unauthorized hits
- [ ] no duplicate exact record-version
- [ ] measure comparable recall/precision latency and tokens
- [ ] derived indexes rebuild; no new canonical store

Contracts and templates: [Knowledge-Builder/Acquisition-and-RAG.md](../Knowledge-Builder/Acquisition-and-RAG.md), [Knowledge-Builder/Memory-Formats-and-Categories.md](../Knowledge-Builder/Memory-Formats-and-Categories.md), [Knowledge-Builder/SurrealDB-PMB-Integration.md](../Knowledge-Builder/SurrealDB-PMB-Integration.md)

Modules: [Hybrid RAG / graph / search](#module-retrieval), [Vector index / alternative database](#module-vector)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `retrieval.exact_fusion`
- `retrieval.stale_scope_filter`
- `vector.dimension_match`
- `vector.dimension_mismatch`

### Gate g4-atlas

**Pseudo Atlas & knowledge**

Acceptance (read against actual evidence):

- [ ] known language converts without extra model calls
- [ ] unsupported language/construct explicitly tracked
- [ ] held-out reconstruction and behavior check for claimed fidelity
- [ ] one changed source invalidates only affected nodes
- [ ] source spans and documentation anchors verified
- [ ] no original source modifications or duplicate store
- [ ] extract real comments including unmarked author notes, keep source spans and scope; never infer author intent from code alone, treat string literal decoys as strings
- [ ] resolve explicit references or mark unresolved; keep structural pseudocode and blind input independent of comments and AI interpretations

Contracts and templates: [Knowledge-Builder/Deterministic-Linguistic-Converter.md](../Knowledge-Builder/Deterministic-Linguistic-Converter.md), [Knowledge-Builder/Documentation-Binding.md](../Knowledge-Builder/Documentation-Binding.md), [Architecture/Builder-Operating-Contract.md](Builder-Operating-Contract.md), [References/README.md](../References/README.md), [Knowledge-Builder/Record-Contract.md](../Knowledge-Builder/Record-Contract.md), [Architecture/Generation-State-and-Handoff.md](Generation-State-and-Handoff.md)

Modules: [Pseudo Atlas / code interpretation](#module-pseudo), [File, folder and project builder](#module-rollup), [Documentation builder / crawler](#module-acquire)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `acquire.version_bound_doc`
- `acquire.mismatched_doc`
- `pseudo.reconstruct_condition`
- `pseudo.unknown_construct`
- `rollup.incremental_change`
- `rollup.unresolved_edge`
- `pseudo.canonical_import_identity`
- `adapter.version_only_notice_stable` — Parser dependency maintenance crosses the adapter and pseudocode boundary.
- `pseudo.comment_marker_extraction`

### Gate g5-control

**Control Core & budgets**

Acceptance (read against actual evidence):

- [ ] any eligible agent can fill any role; no mandatory vendor
- [ ] DAG acyclic, recursion bounded, no double dispatch
- [ ] grant narrowing actually enforced at host boundary
- [ ] positive and negative adapter probes
- [ ] parent/child budget never multiplied
- [ ] cancel/retry/idempotency and offline host
- [ ] actual telemetry or explicit unknown, no extra LLM calls for logging
- [ ] every task/resource snapshot conserves allocation; nested settlement and unknown holds tested; query totals do not double count
- [ ] distinguish live heartbeat from meaningful progress; stop repeated or stalled work, revoked authority, hard cap and anomalous metered rate; retain lease/reservation until confirmed stop
- [ ] deliver one targeted incident after durable commit; deduplicate, replay missed alerts after reconnect, never depend on an embedded SDK supporting LIVE SELECT or on AI polling
- [ ] use comparable accepted samples and conservative estimates to allocate within the same root cap; do not merge incompatible resource units or treat estimates as actual usage
- [ ] collect/reconcile provider-reported usage now at the narrowest available model/task/resource scope; keep missing attribution UNKNOWN, not zero
- [ ] after G0/G2 pass, enforce the owner-approved token ceiling at the host dispatch boundary; compare measured usage in the same unit, and never claim under-limit when any required measurement is unknown
- [ ] evaluate task success from the applicable gate/check matrix and its evidence; keep task outcome separate from model/provider cost and avoid a universal blended score
- [ ] keep adaptive learning/calibration NOT_STARTED until both G0 usage integration and G2 durable memory/reopen pass

Contracts and templates: [Organization/Recursive-Company-and-Budget.md](../Organization/Recursive-Company-and-Budget.md), [Organization/contracts/Control-Plane.md](../Organization/contracts/Control-Plane.md), [Organization/contracts/Task-and-Memory.md](../Organization/contracts/Task-and-Memory.md), [Architecture/Capability-Grants.md](Capability-Grants.md), [Architecture/Usage-Telemetry-and-Adaptive-Budget.md](Usage-Telemetry-and-Adaptive-Budget.md), [Organization/contracts/Budget-Ledger.json](../Organization/contracts/Budget-Ledger.json), [Organization/contracts/Module-Status.json](../Organization/contracts/Module-Status.json), [Organization/Owner-Agent-and-Strategic-Board.md](../Organization/Owner-Agent-and-Strategic-Board.md)

Modules: [Ultimate authority](#module-owner), [Agent / worker unit](#module-agent), [Strategic and technical boards](#module-boards), [Budget and tool authority](#module-budget), [CEO / local coordinator](#module-ceo), [Execution devices and platforms](#module-devices), [Organization builder](#module-structure), [Decision cycle / CoALA](#module-runtime), [Workshop / shared backbone](#module-workshop), [Evidence, QA and pilot](#module-proof), [Adapter builder / integration](#module-adapter)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `owner.specify_goal`
- `owner.missing_scope`
- `agent.narrow_grant`
- `agent.deny_widening`
- `boards.no_board_needed`
- `boards.conflict`
- `budget.conserve`
- `budget.deny_overallocation`
- `budget.settle_once`
- `ceo.decompose`
- `ceo.cycle`
- `devices.select_capability`
- `devices.offline_lease`
- `structure.minimal_roles`
- `structure.depth_stop`
- `runtime.checkpoint_resume`
- `runtime.repeat_stop`
- `workshop.shared_view`
- `workshop.lease_conflict`
- `proof.matching_revision`
- `proof.wrong_revision`
- `adapter.verify_registration`
- `adapter.missing_license`
- `budget.nested_settlement`
- `budget.unknown_hold`
- `budget.duplicate_usage_sources`
- `budget.query_agent_and_subtree`
- `proof.running_not_verified`
- `proof.verified_not_running`
- `proof.dependency_changed`
- `owner.authority_revoked_or_widened`
- `runtime.heartbeat_without_progress`
- `budget.usage_rate_guard`
- `runtime.notification_replay`
- `budget.central_estimator`

### Gate g6-integrate

**Integrated Raven**

Acceptance (read against actual evidence):

- [ ] source-to-record-to-memory-to-context-to-task-to-evidence run
- [ ] all permissions and actual costs reconciled
- [ ] restart/resume with unchanged hashes and correct invalidation
- [ ] deterministic regression; no manufactured success
- [ ] report blocked capabilities and exact tested revision
- [ ] after G2/G3 verification, retrieve exact scoped author-comment evidence and resolved references through existing memory/search; invalidate on source revision change; optional measured vector indexing, no second store
- [ ] resume a maintenance issue with the same scope, checkpoint, prior attempts and budget; reuse accepted rules, not a new unbounded learning loop
- [ ] report each gate-matrix check with revision-bound evidence and measured model/task/resource usage; keep FIX/DEVELOP (or other goal-specific work class) as task metadata, not a fixed vendor policy
- [ ] pass an under-X claim only when the owner-set X and all relevant usage measurements use the same compatible token/resource unit

Contracts and templates: [Architecture/Implementation-Runbook.md](Implementation-Runbook.md), [Architecture/Builder-Operating-Contract.md](Builder-Operating-Contract.md), [Architecture/Module-Boundary-Review.md](Module-Boundary-Review.md), [Architecture/Generation-State-and-Handoff.md](Generation-State-and-Handoff.md), [Organization/contracts/Module-Status.json](../Organization/contracts/Module-Status.json)

Modules: [Decision cycle / CoALA](#module-runtime), [Evidence, QA and pilot](#module-proof), [Workshop / shared backbone](#module-workshop)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `runtime.checkpoint_resume`
- `runtime.repeat_stop`
- `workshop.shared_view`
- `workshop.lease_conflict`
- `proof.matching_revision`
- `proof.wrong_revision`
- `proof.integrated_source_to_evidence`
- `runtime.resume_verified_generation`
- `proof.running_not_verified`
- `proof.verified_not_running`
- `proof.dependency_changed`
- `proof.unreviewed_dependency_blocked`
- `runtime.resume_pseudo_maintenance`

### Gate g7-attach

**Host attachment**

Acceptance (read against actual evidence):

- [ ] existing host instructions preserved
- [ ] no surprise host code edits or paid calls
- [ ] one project-local memory store
- [ ] host-specific actual evidence before declaring usable

Contracts and templates: [Architecture/Project-Entrypoint-Template.md](Project-Entrypoint-Template.md), [START.md](../START.md), [.raven/bootstrap.json](../.raven/bootstrap.json)

Modules: [Adapter builder / integration](#module-adapter), [Execution devices and platforms](#module-devices)

Example IDs (expected results in the [fixture catalog](Regression-Fixtures.json)):

- `devices.select_capability`
- `devices.offline_lease`
- `adapter.verify_registration`
- `adapter.missing_license`
- `owner.host_attachment_preserves_scope` — Host attachment requires separate owner authorization.

## Modules

### Module owner

**[Ultimate authority](Modules/owner.md)** — Actual human owner at the outer boundary; operational authority is explicitly transferable.

Inputs: Goal, budget, approval boundaries

Outputs: Owner goal record and priority

Gate checks: [Discovery & scope](#gate-g0-discovery), [Control Core & budgets](#gate-g5-control)

Relevant definitions: [Authority mandate](../Organization/Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession), [Host attachment](Project-Entrypoint-Template.md), [Progress and resource guard](../Organization/contracts/Control-Plane.md#progress-and-resource-guard)

Example IDs: `owner.specify_goal`, `owner.missing_scope`, `owner.host_attachment_preserves_scope`, `owner.scoped_authority_transfer`, `owner.authority_revoked_or_widened`

Related sources: [Organization/Owner-Agent-and-Strategic-Board.md](../Organization/Owner-Agent-and-Strategic-Board.md), [Organization/Recursive-Company-and-Budget.md](../Organization/Recursive-Company-and-Budget.md)

### Module boards

**[Strategic and technical boards](Modules/boards.md)** — Brings together owner and technical perspectives.

Inputs: Goal, verified summaries, remaining budget

Outputs: Assigned goal, boundaries, decision record

Gate checks: [Control Core & budgets](#gate-g5-control)

Relevant definitions: [Authority mandate](../Organization/Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession)

Example IDs: `boards.no_board_needed`, `boards.conflict`

Related sources: [Organization/Board-and-Workshop.md](../Organization/Board-and-Workshop.md), [Organization/Recursive-Company-and-Budget.md](../Organization/Recursive-Company-and-Budget.md)

### Module ceo

**[CEO / local coordinator](Modules/ceo.md)** — Turns the desired outcome into independent work packages.

Inputs: Goal, task contract, budget, evidence

Outputs: Subtasks, dependencies, acceptance tests

Gate checks: [Control Core & budgets](#gate-g5-control)

Relevant definitions: [Authority mandate](../Organization/Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession), [Budget ledger](../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting), [Task DAG](../Organization/contracts/Task-and-Memory.md#task-dag), [Central budget estimator / model comparison](Usage-Telemetry-and-Adaptive-Budget.md#central-budget-estimator-and-model-comparison)

Example IDs: `ceo.decompose`, `ceo.cycle`

Related sources: [Organization/prompts/01-CEO-Bootstrap.md](../Organization/prompts/01-CEO-Bootstrap.md), [Organization/contracts/Control-Plane.md](../Organization/contracts/Control-Plane.md)

### Module workshop

**[Workshop / shared backbone](Modules/workshop.md)** — One shared workspace, multiple permission-scoped views.

Inputs: Task ID, revision, state, evidence

Outputs: Shared record and permission-scoped view

Gate checks: [Memory Engine](#gate-g2-memory), [Control Core & budgets](#gate-g5-control), [Integrated Raven](#gate-g6-integrate)

Relevant definitions: [Memory cutover](Generation-State-and-Handoff.md#g2-verified-transition-to-the-sole-canonical-memory)

Example IDs: `workshop.shared_view`, `workshop.lease_conflict`

Related sources: [Organization/contracts/Task-and-Memory.md](../Organization/contracts/Task-and-Memory.md), [Knowledge-Builder/Memory-Formats-and-Categories.md](../Knowledge-Builder/Memory-Formats-and-Categories.md)

### Module agent

**[Agent / worker unit](Modules/agent.md)** — The smallest reusable AI unit.

Inputs: Goal, scope, concrete acceptance, budget

Outputs: Result, evidence, status, unknowns

Gate checks: [Canonical records](#gate-g1-shared), [Control Core & budgets](#gate-g5-control)

Relevant definitions: [Agent Host / Mock Agent Host](../Organization/contracts/Control-Plane.md#agent-host-contract-provider-neutral), [Capability grant](Capability-Grants.md#one-permission-pipeline-and-regression-method), [Generated code and comments](../AGENTS.md#generated-code-and-comments), [Searchable comment markers](../Knowledge-Builder/Record-Contract.md#searchable-code-comments)

Example IDs: `agent.narrow_grant`, `agent.deny_widening`

Related sources: [Organization/prompts/02-Node-Execution.md](../Organization/prompts/02-Node-Execution.md), [Organization/CoALA-Integration.md](../Organization/CoALA-Integration.md), [Organization/Runtime-Reference-Principles.md](../Organization/Runtime-Reference-Principles.md)

### Module runtime

**[Decision cycle / CoALA](Modules/runtime.md)** — Prevent uncontrolled task loops.

Inputs: Current state, question tree, authorized actions

Outputs: One verified step or stop

Gate checks: [Control Core & budgets](#gate-g5-control), [Integrated Raven](#gate-g6-integrate)

Relevant definitions: [Task DAG](../Organization/contracts/Task-and-Memory.md#task-dag), [Decision cycle](../Organization/CoALA-Integration.md), [Checkpoint / resume](Generation-State-and-Handoff.md#resume-and-regression), [Module status / evidence](../Organization/contracts/Task-and-Memory.md#module-status-and-evidence-projection), [Pseudo Atlas maintenance responsibility](Generation-State-and-Handoff.md#reusable-pseudo-atlas-maintenance-knowledge), [Progress and resource guard](../Organization/contracts/Control-Plane.md#progress-and-resource-guard)

Example IDs: `runtime.checkpoint_resume`, `runtime.repeat_stop`, `runtime.resume_verified_generation`, `runtime.resume_pseudo_maintenance`, `runtime.heartbeat_without_progress`, `runtime.notification_replay`

Related sources: [Organization/CoALA-Integration.md](../Organization/CoALA-Integration.md), [Organization/Runtime-Reference-Principles.md](../Organization/Runtime-Reference-Principles.md), [Knowledge-Builder/Question-Trees.md](../Knowledge-Builder/Question-Trees.md)

### Module budget

**[Budget and tool authority](Modules/budget.md)** — Budget is inherited, not multiplied.

Inputs: Owner maximum, measured/known usage

Outputs: Reservation, reconciliation, remainder, stop

Gate checks: [Control Core & budgets](#gate-g5-control)

Relevant definitions: [Budget ledger](../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting), [Usage telemetry](Usage-Telemetry-and-Adaptive-Budget.md#ledger-linkage-and-deterministic-queries), [Progress and resource guard](../Organization/contracts/Control-Plane.md#progress-and-resource-guard), [Central budget estimator / model comparison](Usage-Telemetry-and-Adaptive-Budget.md#central-budget-estimator-and-model-comparison)

Example IDs: `budget.conserve`, `budget.deny_overallocation`, `budget.settle_once`, `budget.nested_settlement`, `budget.unknown_hold`, `budget.duplicate_usage_sources`, `budget.query_agent_and_subtree`, `budget.usage_rate_guard`, `budget.central_estimator`

Related sources: [Organization/Recursive-Company-and-Budget.md](../Organization/Recursive-Company-and-Budget.md), [Organization/contracts/Control-Plane.md](../Organization/contracts/Control-Plane.md), [Organization/contracts/Budget-Ledger.json](../Organization/contracts/Budget-Ledger.json), [Architecture/Usage-Telemetry-and-Adaptive-Budget.md](Usage-Telemetry-and-Adaptive-Budget.md), [Architecture/Regression-Fixtures.json](Regression-Fixtures.json)

### Module devices

**[Execution devices and platforms](Modules/devices.md)** — A computer is an execution node, not an organizational rank.

Inputs: Actor, device, revision, tool and credit status

Outputs: Lease, verified execution route, tool log

Gate checks: [Discovery & scope](#gate-g0-discovery), [Control Core & budgets](#gate-g5-control), [Host attachment](#gate-g7-attach)

Relevant definitions: [Agent Host / Mock Agent Host](../Organization/contracts/Control-Plane.md#agent-host-contract-provider-neutral), [Capability grant](Capability-Grants.md#one-permission-pipeline-and-regression-method), [Host attachment](Project-Entrypoint-Template.md)

Example IDs: `devices.select_capability`, `devices.offline_lease`

Related sources: [Organization/Board-and-Workshop.md](../Organization/Board-and-Workshop.md), [Organization/contracts/Control-Plane.md](../Organization/contracts/Control-Plane.md)

### Module structure

**[Organization builder](Modules/structure.md)** — Builds a complete unit from a reusable template.

Inputs: Owner goal, proven role/skill contract, available budget

Outputs: Proposed unit/topology and task contracts

Gate checks: [Control Core & budgets](#gate-g5-control)

Relevant definitions: [Task DAG](../Organization/contracts/Task-and-Memory.md#task-dag), [Module onboarding](Module-Onboarding.md)

Example IDs: `structure.minimal_roles`, `structure.depth_stop`

Related sources: [Organization/Recursive-Company-and-Budget.md](../Organization/Recursive-Company-and-Budget.md), [Organization/prompts/01-CEO-Bootstrap.md](../Organization/prompts/01-CEO-Bootstrap.md), [DESIGN-HANDOFF.md](../DESIGN-HANDOFF.md)

### Module pseudo

**[Pseudo Atlas / code interpretation](Modules/pseudo.md)** — Local parser → structured JSON, source map, pseudocode.

Inputs: Source snapshot, blocks, language, parser, exact span

Outputs: Structured pseudocode record, evidence, status

Gate checks: [Pseudo Atlas & knowledge](#gate-g4-atlas)

Relevant definitions: [Canonical record](../Knowledge-Builder/Record-Contract.md), [Source fidelity / blind reconstruction](Regression-Fixtures.md), [Searchable comment markers](../Knowledge-Builder/Record-Contract.md#searchable-code-comments), [Pseudo Atlas maintenance responsibility](Generation-State-and-Handoff.md#reusable-pseudo-atlas-maintenance-knowledge)

Example IDs: `pseudo.reconstruct_condition`, `pseudo.unknown_construct`, `pseudo.canonical_import_identity`, `pseudo.comment_marker_extraction`

Related sources: [Knowledge-Builder/Builder-Prompt.md](../Knowledge-Builder/Builder-Prompt.md), [Knowledge-Builder/Record-Contract.md](../Knowledge-Builder/Record-Contract.md), [Knowledge-Builder/Deterministic-Linguistic-Converter.md](../Knowledge-Builder/Deterministic-Linguistic-Converter.md), [References/README.md](../References/README.md)

### Module rollup

**[File, folder and project builder](Modules/rollup.md)** — Bottom-up summaries of summaries.

Inputs: Validated child records, parent tree, cross-folder relations

Outputs: Folder/system summary and typed edges

Gate checks: [Pseudo Atlas & knowledge](#gate-g4-atlas)

Relevant definitions: [Canonical record](../Knowledge-Builder/Record-Contract.md), [Module onboarding](Module-Onboarding.md)

Example IDs: `rollup.incremental_change`, `rollup.unresolved_edge`

Related sources: [Knowledge-Builder/README.md](../Knowledge-Builder/README.md), [Knowledge-Builder/Record-Contract.md](../Knowledge-Builder/Record-Contract.md), [Knowledge-Builder/Builder-Experiment.md](../Knowledge-Builder/Builder-Experiment.md), [Architecture/Module-Boundary-Review.md](Module-Boundary-Review.md)

### Module acquire

**[Documentation builder / crawler](Modules/acquire.md)** — Links only relevant, version-matched documentation.

Inputs: Technology/version, public URL, depth/page/time limit

Outputs: Documentation record: URL, section, date, hash, limitations

Gate checks: [Pseudo Atlas & knowledge](#gate-g4-atlas)

Relevant definitions: [License gate](License-Tier-and-Gate.md)

Example IDs: `acquire.version_bound_doc`, `acquire.mismatched_doc`

Related sources: [Knowledge-Builder/Documentation-Binding.md](../Knowledge-Builder/Documentation-Binding.md), [Knowledge-Builder/Acquisition-and-RAG.md](../Knowledge-Builder/Acquisition-and-RAG.md), [Knowledge-Builder/Builder-Experiment.md](../Knowledge-Builder/Builder-Experiment.md)

### Module memory

**[Raven Memory Engine](Modules/memory.md)** — One shared knowledge store with categorized, scoped views.

Inputs: Validated knowledge, record type, evidence, scope, revision

Outputs: Persistent record, index status, reference

Gate checks: [Canonical records](#gate-g1-shared), [Memory Engine](#gate-g2-memory)

Relevant definitions: [Checkpoint / resume](Generation-State-and-Handoff.md#resume-and-regression), [Canonical record](../Knowledge-Builder/Record-Contract.md), [Memory cutover](Generation-State-and-Handoff.md#g2-verified-transition-to-the-sole-canonical-memory), [Pseudo Atlas maintenance responsibility](Generation-State-and-Handoff.md#reusable-pseudo-atlas-maintenance-knowledge)

Example IDs: `memory.persist_reopen`, `memory.stale_write`, `memory.atomic_abort`, `memory.process_restart`, `memory.concurrent_version_write`, `memory.bootstrap_cutover_replay`

Related sources: [Knowledge-Builder/Memory-Formats-and-Categories.md](../Knowledge-Builder/Memory-Formats-and-Categories.md), [Knowledge-Builder/Memory-Fork-Comparison.md](../Knowledge-Builder/Memory-Fork-Comparison.md), [Knowledge-Builder/Record-Contract.md](../Knowledge-Builder/Record-Contract.md), [Knowledge-Builder/Temporal-Agent-Memory-Pattern.md](../Knowledge-Builder/Temporal-Agent-Memory-Pattern.md), [Knowledge-Builder/PMB-Backend-Adapter.md](../Knowledge-Builder/PMB-Backend-Adapter.md), [Knowledge-Builder/SurrealDB-PMB-Integration.md](../Knowledge-Builder/SurrealDB-PMB-Integration.md)

### Module retrieval

**[Hybrid RAG / graph / search](Modules/retrieval.md)** — Selects the smallest sufficient context for a question.

Inputs: Question, project, revision, scope, context cap

Outputs: Small evidence packet, reference, unknowns

Gate checks: [Hybrid retrieval](#gate-g3-search)

Relevant definitions: [Retrieval / context](Modules/retrieval.md), [Searchable comment markers](../Knowledge-Builder/Record-Contract.md#searchable-code-comments)

Example IDs: `retrieval.exact_fusion`, `retrieval.stale_scope_filter`

Related sources: [Knowledge-Builder/Acquisition-and-RAG.md](../Knowledge-Builder/Acquisition-and-RAG.md), [Knowledge-Builder/Question-Trees.md](../Knowledge-Builder/Question-Trees.md), [Knowledge-Builder/Hybrid-Memory-and-RAG.pdf](../Knowledge-Builder/Hybrid-Memory-and-RAG.pdf), [Knowledge-Builder/Deterministic-Linguistic-Converter.md](../Knowledge-Builder/Deterministic-Linguistic-Converter.md), [Knowledge-Builder/Temporal-Agent-Memory-Pattern.md](../Knowledge-Builder/Temporal-Agent-Memory-Pattern.md)

### Module proof

**[Evidence, QA and pilot](Modules/proof.md)** — Verify results before treating them as knowledge.

Inputs: Artifact, task acceptance, revision, test conditions

Outputs: Verified / failed / partial / unknown; lesson and new question

Gate checks: [Canonical records](#gate-g1-shared), [Control Core & budgets](#gate-g5-control), [Integrated Raven](#gate-g6-integrate)

Relevant definitions: [Checkpoint / resume](Generation-State-and-Handoff.md#resume-and-regression), [Module status / evidence](../Organization/contracts/Task-and-Memory.md#module-status-and-evidence-projection), [Source fidelity / blind reconstruction](Regression-Fixtures.md), [Generated code and comments](../AGENTS.md#generated-code-and-comments), [Searchable comment markers](../Knowledge-Builder/Record-Contract.md#searchable-code-comments), [Progress and resource guard](../Organization/contracts/Control-Plane.md#progress-and-resource-guard), [Central budget estimator / model comparison](Usage-Telemetry-and-Adaptive-Budget.md#central-budget-estimator-and-model-comparison)

Example IDs: `proof.matching_revision`, `proof.wrong_revision`, `proof.integrated_source_to_evidence`, `proof.running_not_verified`, `proof.verified_not_running`, `proof.dependency_changed`, `proof.unreviewed_dependency_blocked`

Related sources: [Knowledge-Builder/Builder-Experiment.md](../Knowledge-Builder/Builder-Experiment.md), [Organization/examples/Movement-Dry-Run.json](../Organization/examples/Movement-Dry-Run.json), [DESIGN-HANDOFF.md](../DESIGN-HANDOFF.md), [Organization/contracts/Module-Status.json](../Organization/contracts/Module-Status.json)

### Module adapter

**[Adapter builder / integration](Modules/adapter.md)** — Verified process for incorporating tools.

Inputs: Scope, capability inventory, API version, rule, test fixture

Outputs: Adapter contract, capability status, import/readback proof

Gate checks: [Discovery & scope](#gate-g0-discovery), [Control Core & budgets](#gate-g5-control), [Host attachment](#gate-g7-attach)

Relevant definitions: [Agent Host / Mock Agent Host](../Organization/contracts/Control-Plane.md#agent-host-contract-provider-neutral), [Capability grant](Capability-Grants.md#one-permission-pipeline-and-regression-method), [Usage telemetry](Usage-Telemetry-and-Adaptive-Budget.md#ledger-linkage-and-deterministic-queries), [License gate](License-Tier-and-Gate.md), [Module onboarding](Module-Onboarding.md), [Host attachment](Project-Entrypoint-Template.md)

Example IDs: `adapter.verify_registration`, `adapter.missing_license`, `adapter.version_only_notice_stable`

Related sources: [Knowledge-Builder/Builder-Experiment.md](../Knowledge-Builder/Builder-Experiment.md), [Knowledge-Builder/Record-Contract.md](../Knowledge-Builder/Record-Contract.md), [Organization/prompts/03-Knowledge-Mapper.md](../Organization/prompts/03-Knowledge-Mapper.md), [Architecture/License-Tier-and-Gate.md](License-Tier-and-Gate.md)

### Module vector

**[Vector index / alternative database](Modules/vector.md)** — One index is enough until measurement shows otherwise.

Inputs: Text/pseudocode, embedding model version, record ID

Outputs: Vector and record ID, ranking, latency

Gate checks: [Hybrid retrieval](#gate-g3-search)

Relevant definitions: [Retrieval / context](Modules/retrieval.md)

Example IDs: `vector.dimension_match`, `vector.dimension_mismatch`

Related sources: [Knowledge-Builder/Memory-Fork-Comparison.md](../Knowledge-Builder/Memory-Fork-Comparison.md), [Knowledge-Builder/Memory-Formats-and-Categories.md](../Knowledge-Builder/Memory-Formats-and-Categories.md), [Knowledge-Builder/Acquisition-and-RAG.md](../Knowledge-Builder/Acquisition-and-RAG.md), [Architecture/Database-Engine-Catalog.md](Database-Engine-Catalog.md), [Knowledge-Builder/Local-Concurrency-Options.md](../Knowledge-Builder/Local-Concurrency-Options.md), [Architecture/License-Tier-and-Gate.md](License-Tier-and-Gate.md), [Knowledge-Builder/SurrealDB-PMB-Integration.md](../Knowledge-Builder/SurrealDB-PMB-Integration.md)

