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

## Progress and resource guard

Use the existing deterministic controller and event/ledger records, not another agent or continuously prompted model. Each task declares tolerated heartbeat gap, maximum elapsed time and time without meaningful progress, retry/fingerprint limit, budget cap and protected reserve. Thresholds come from the authorized task policy or comparable verified telemetry, not a universal model-specific guess. A long authorized build/test can continue while its host heartbeat and measurable progress remain current; heartbeat alone is not progress.

`raven_core.control` now provides isolated pure decisions for the repository's repeated-signature, no-progress, device-selection, lease-conflict and committed-outbox replay fixtures. These helpers do not send a stop request, acquire/release a lease, deliver a notification or persist a consumer checkpoint. Host/runtime enforcement remains a G5 integration requirement.

- Compare monotonically timed events and stable task/attempt IDs. Missing heartbeat or lost host yields BLOCKED/STOPPING; fresh heartbeat with no new accepted checkpoint, artifact/evidence or discriminating result for the progress window yields STALLED. Repeated identical action/result/candidate fingerprints without new evidence yield NO_PROGRESS and bounded stop/defer. Do not retry merely because a loop is still alive.
- Recheck active Authority mandate and grant at dispatch and each actual tool boundary. Revocation, expiry, unapproved widening or wrong scope blocks the action and triggers cancellation of affected active work.
- Reconcile actual normalized usage with the canonical reservation, by the same measured resource unit and accounting epoch. Compare compatible usage delta / monotonic elapsed time against the configured rate guard and remaining approved reservation; project depletion only when the evidence supports it. A hard cap always stops new dispatch. Rate anomaly pauses new spend and reevaluates whether the remaining work fits; do not silently raise the cap. Unknown usage is not zero; keep conservative holds and block new uncertain spend.
- Send one scoped stop/cancel request through the Agent Host and persist the last verified checkpoint, exact reason, usage evidence and unresolved work. State remains STOPPING until actual host stop is verified: retain reservation and writer lease, no duplicate attempt, no fake refund. A failed branch must not block independent authorized ready work. Resume only from changed evidence, a confirmed scoped action or an accepted budget/authority decision; preserve the same run identity and remaining budget.

Derive dashboard status from these events and actual evidence; the guard itself uses no additional model calls. The runtime and budget module [quality reference](../../Architecture/Quality-Guide.md) lists illustrative cases. Host enforcement, real stopping and usage adapters must be verified before running a live system.


### Event-driven notification delivery

The same controller evaluates authorized task events and bounded monotonic timers. Event changes carry run/task/attempt, revision, scope, reason, compact evidence reference and severity. A missing heartbeat or unchanged progress can produce a signal from a local timer even when no database write occurs. Safety and hard-budget rules pause/stop deterministically before asking the AI; the Agent Host receives one targeted incident with the concrete check required, and returns verified evidence. Deduplicate by incident ID, coalesce repeated identical alerts, and do not ask a model to continuously read logs, poll memory or validate every heartbeat.

Persist significant events in the existing transactional Raven Memory Engine outbox with stable IDs. After commit, notify the local controller/Agent Host through an in-process Python event queue (for example `asyncio.Queue` with bounded capacity and `time.monotonic_ns` deadlines) or approved host adapter. Use a single deterministic subscriber and independent timer tasks; an in-process queue is only a wake-up hint, not durable delivery. A failed or unsupported notification channel does not lose evidence: the consumer resumes from the last acknowledged durable sequence, reconciles and handles each incident idempotently. Reconnect and verify stop/settlement independently. The Agent Host must expose actual receipt/acknowledgment capabilities; the database does not directly invoke an AI.

[SurrealDB LIVE SELECT](https://surrealdb.com/docs/reference/query-language/statements/live-select) offers reactive database change notifications on supported connections. The [Python SDK live subscription documentation](https://surrealdb.com/docs/reference/python/api/core/live-subscription) specifies WebSocket connectivity and excludes embedded/HTTP connections from that API. The selected local embedded design therefore defaults to the controller's local deterministic event queue and durable outbox, not another database, network listener or paid model. If an explicitly approved local WebSocket/SDK mode is applicable, verify the exact pinned engine and SDK, scoped subscription, commit timing, reconnect and gap replay before adopting it as a wake-up hint; never treat a transient push as the durable record. No Surreal Cloud or new infrastructure required. Delivery latency and actual host compatibility remain unmeasured.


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
