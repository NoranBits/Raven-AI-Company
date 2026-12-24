# Local control plane and multiple machines (design)

## Roles are logical; devices are physical
- Ultimate authority: actual human owner at the outer boundary; a designated Authority holder may approve covered decisions under the [accepted authority mandate](../Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession).
- Any compatible authorized agent, model or deterministic worker can assume Owner Agent, CEO, board, workshop, engineer, evaluator or worker roles according to capability, scope, evidence and budget. The same host may fill multiple logical roles; no role is permanently tied to Copilot, Codex, Claude, Dot, Ludus or other vendors. Specialized tools may be registered only for a proven capability and approved purpose. Human owner remains ultimate authority.
- Workstation: resource-intensive approved builds/tests or other verified tools; can host the lightweight controller.
- Secondary computer: documentation, source analysis and light checks when suitable.
- Tablet/phone: dashboard, input and decisions if supported.
Actual device capabilities, connectivity, checkout and permissions are verified per task. Exclusive tool or resource control remains leased to one actor.

## Agent Host Contract (provider-neutral)
An **Agent Host** is the authorized execution port, independent of logical role and model/provider. A real Agent Host implements supported discovery, grant enforcement, task dispatch, cancellation and result/usage evidence. A **Mock Agent Host** is a deterministic offline test double: fixed requests/results, no AI calls, no tool execution, no account, database, network or host-project access. Both use the same contract. A mock pass is isolated contract evidence, never actual provider compatibility or runtime acceptance.

For a handoff, correlate run/task/attempt ID, project/workspace/revision, authority mandate reference, capability grant ID, budget reservation ID, expected result and evidence tier. Host readback acknowledges the exact request identity before a result can be accepted; verify returned scope, grant, expected result and measured/UNKNOWN usage. Correlation hashes are not cryptographic authorization signatures. A real host must independently authenticate the issuer, enforce the grant, and expose confirmed stop/settlement. Mock fixtures identify themselves as MOCK and must not register as an available live host.

The [offline handoff tests](../../tests/test_design_preflight.py) exercise existing source conversion, record identity/scope, capability checks and simulated host acknowledgment without executing source or starting Raven. Actual durable queue, authority transfer, budget settlement and live host enforcement remain later gates.

## Per-task capability grant
[Least-privilege grant contract](../../Architecture/Capability-Grants.md): assign only required devices, file-read and file-write roots, exact tools and CLI argv, network destinations, task/project/revision and parent grant. Child grants cannot widen scope. Grant generation, narrowing, an isolated POSIX broker read/create boundary and independent regression harness are tested. Actual host enforcement, OS isolation, executable/MCP/network and leases remain implementation gates.

## Three implementation options
A. Manual first (recommended): existing Git/Task Board plus copy-ready handoffs. CEO prepares task; owner launches when needed. No extra service cost and small changes. Proof: one task, one handoff, same revision, one documented result.
B. Local deterministic controller: own Raven Memory Engine / selected SurrealDB transactional state and event records + small local dashboard + adapter registry. Exactly one active controller. No always-on LLM; a model only interprets complex goals or solves work. Agent adapters may use verified supported interfaces or human-operated UI; not arbitrary automated click routing. Stop/cancel must be verified before freeing writer leases.
C. Multi-device: authenticated local-network or approved private transport, device registry, heartbeat, bounded lease, queue, explicit agent availability, and idempotent result submission. One controller/authority for task state. Never copy a live database across devices; use an authenticated service or explicit offline snapshot/export if supported. No public exposure, automatic remote control, new keys or cloud service without approval. Use Git for approved text/code changes and Lore/local workflow for project assets where established; verify asset/build identity independently.

Dashboard: goal + active subtree, device health, owner/lease, revision, gates, progress, evidence tiers, budget reserve/actual/provider status, blockers and next action. Show event stream by UTC and immutable task/attempt IDs. Stop/pause action records the request and waits for verified stopped state; never claim it stopped just because a message was sent.

## Local knowledge architecture
Source of truth = Git/current files and verified runtime evidence; semantic retrieval and operational records = one canonical project-local SurrealDB datastore behind Raven Memory Engine. Audited PMB components may inform memory policy; no separate PMB SQLite runtime is required. Derived indexes may be rebuilt. A local model or embedded search may consume CPU/RAM; no paid LLM call is needed for deterministic retrieval itself, but retrieved context still consumes model tokens. Optional model-based summaries/consolidation need separate budget checks. Share memory between agents only via verified access to same workspace or approved authenticated route. Do not give memory authority to alter project rules.

## Incremental pilot
0. Authorized host inventory and exact scope/limits; routine implementation and tests proceed within approved scope, owner decides only material unresolved changes.
1. One simple task (one agent, no worker launch), explicit input→output and evidence.
2. Add one verified handoff, preserve exact revision and ownership.
3. Prove the selected Raven Memory Engine with a non-sensitive Raven lesson, compare recall against current source in a fresh session. Test unrelated request should not retrieve it; mark actual benefit.
4. Demonstrate a limited knowledge graph for one subsystem; test stale source detection after approved edit.
5. Local controller dry-run with synthetic jobs, no real external agents. Check budget reservation, failed dependency, duplicate result, cancellation and offline device without any paid call.
6. Only then add one verified agent/device pair, with explicit budget and gate. Demonstrate that an offline device pauses its own jobs while another available device can complete independent authorized work. If this fails, remain in manual mode.

No implementation, installation, billing, Editor action, publishing, or machine connection is authorized by this document.

## Budget boundary
Before scheduling or dispatch, require a valid scoped reservation from the [canonical ledger](Task-and-Memory.md#canonical-budget-record-and-accounting). The dashboard reads per-agent own use, per-task allowance and root/subtree totals through deterministic queries; settlement and lease release require verified stopping. Do not duplicate budget balances in device or agent state.
