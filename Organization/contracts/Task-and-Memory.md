# Shared task, evidence and knowledge contracts

This is a protocol design; the shared record identity and usage telemetry helpers are isolated tested implementations. Durable task state, permissions, ledger and dispatch remain unimplemented.

## Task DAG
Each node has a unique ID, parent, dependency IDs, goal, owner agent, eligible device, revision/build identity, approved paths and gates, primary skill/tools, budget reservation, applicable authority mandate ID/version, acceptance criterion, proof tier, checkpoint, result, state and rollback. Child tasks can refine but not broaden a parent scope. Decision records reference the accepted [authority mandate](../Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession), its current holder, decision class and evidence; it never replaces execution grants. Attach the [machine-readable least-privilege capability grant](../../Architecture/Capability-Grants.md) to every task; deny anything not granted, and require actual host enforcement. A dependency graph is acyclic; a feedback correction creates a bounded new attempt rather than a hidden infinite loop. State: PLANNED → READY → RUNNING → VERIFYING → PASS / FAIL / BLOCKED / UNTESTED / CANCELLED. PAUSED can resume from checkpoint only after authority, device, budget and revision are reconfirmed.

## Append-only events
event_id · utc timestamp · task_id · parent_id · actor/device · event_type · state_from/to · revision · allowed_scope · approval_ref (if any) · usage {provider, metric, value, status=MEASURED/ESTIMATED/UNKNOWN} · evidence_ref · reason. Unique event and idempotency IDs prevent double dispatch / duplicate completion. Device heartbeat is operational metadata, not AI polling. Agent result is a claim until reconciled with evidence; reporting PASS does not count as a second independent check.

## Semantic graph
Nodes: subsystem, file/symbol, UE asset, data/tag, test, design decision, lesson, procedure, evidence. Edges: CALLS, READS, WRITES, FEEDS, OWNS_AUTHORITY, DEPENDS_ON, CONFIGURES, VALIDATES, OBSERVED_BINDING, HAS_LESSON. Each has source path/symbol/package, revision, evidence tier, verification date and status. Separate confirmed source and runtime from design intent, historical findings and hypotheses. Build graph from narrow code/source passes plus individually approved Editor observations. Never include secret values or infer a runtime binding from a static file.

Example (illustrative, not a verified Raven runtime):
movement input → CMC movement state → measured velocity / prediction snapshots → RavenAnimInstance → active AnimBP / Chooser (requires live verification) → observed pose.
A load/attribute change can affect acceleration and prediction, and a skill maps the specific review path. Different observers require separate multiplayer proof. Each link must be verified or marked unknown.

## Reusable knowledge unit
id / name / trigger / problem / why / inputs / contract / steps / output / validated evidence / revision / known limits / revalidation trigger / related nodes / owner. Record failures and constraints, not private reasoning traces. Promote to a skill only if the procedure is useful more than once, verified in a clear domain, and not a duplication of an existing skill. Use Git-reviewed skill and canonical record. Raven Memory Engine is the shared canonical authority using the selected local SurrealDB design; PMB supplies audited reusable components, not a competing store. References link back to canonical sources.

## Budget ledger
Owner fixes allowed total before execution. Reserve parent and children atomically; never duplicate reservations on handoff. Track remaining quota per provider/plan and token cost per task where observable. Time/operation caps are separate proxies, not actual token metrics. Missing or stale consumption data means UNKNOWN; stop or require a conservative explicit cap. Cheap deterministic operations (file lists, hash, schema checks, log extraction) should not call a model. Reconcile actual usage when provider reports it. No paid overages, bypass or automatic session reset without authority.

### Canonical budget record and accounting
The versioned [Budget-Ledger JSON Schema](Budget-Ledger.json) is the single field definition for one task/attempt/reservation/resource snapshot. A task references its reservation IDs rather than copying balances into instructions or knowledge records. Every logical worker, including a coordinator using the same physical agent, has a distinct task/reservation identity. One owner-approved root per resource and accounting scope; incomparable units never sum. Use integer atomic units (e.g. tokens or currency micros) without rounding provider credit values to invented units.

At every ledger sequence, enforce:
```
allocated_cap = own_accounted_spend + settled_child_accounted_spend
              + active_child_reserved + inflight_call_reserved
              + protected_reserve + available + returned_to_parent
```
Root has no parent and never returns to one. For each active child its full unsettled reservation remains held at the parent; do not also charge its interim usage to the parent. When the child is verified stopped, atomically remove its reservation, book its final accounted amount once, and return the verified unspent amount. Child closes with no active children or in-flight calls; protected funds may only be released according to the owner policy. On uncertain usage, retain the conservative hold and mark observed usage UNKNOWN/null; do not release funds until verified settlement or explicit owner reconciliation. If actual usage exceeds a reservation, record the true amount and incident, block further dispatch, and reconcile; never hide an overrun by clamping measured usage. Unknown is not free.

All ledger mutations use expected ledger sequence, stable event/idempotency IDs, exact resource key and parent relation; reserve in the same transaction as dispatch eligibility, verify cancellation before release, and make retries new attempts within existing unspent authority. Do not mix provider cumulative and per-call event series; link reconciled evidence IDs using the [telemetry contract](../../Architecture/Usage-Telemetry-and-Adaptive-Budget.md). ccusage is an optional authorized comparison/import, not a second balance authority or proof of account credits.

**Read API generation requirements:** query one reservation, a task's resource balances, an agent's own attributed spend across its tasks, a parent subtree's allocated/held/settled/available amounts, and the root's cap and current remaining balance; scoped by project/run/resource/sequence. A subtree view traverses only authorized descendants; do not sum overlapping ancestor/child aggregates. Expose measured usage separately from conservative accounted amounts and show unknown attribution explicitly. Read from the same authoritative ledger in the selected single datastore; no model call or second ledger. Record grant, reserve, consumption, settlement, return, deny, stop and reconciliation events with UTC timestamps and evidence. Generate tests in G5; no ledger runtime is claimed here.

## Module status and evidence projection

Use the [module status schema](Module-Status.json). Task state and module implementation, runtime and verification are distinct; a generation task can run while its target module remains DESIGN_ONLY/NOT_RUNNING/UNTESTED. An implemented module may be NOT_RUNNING and VERIFIED at a named isolated or integration scope. A live RUNNING module may still be UNTESTED or FAILED. Only independent matching test evidence, expected/observed results, revision, dependency fingerprint and actual scope warrant VERIFIED; isolated tests do not imply host acceptance. When relevant source, configuration, schema, capability or dependency changes, mark old evidence STALE before reuse, and rerun affected tests. Unknowns and blockers remain explicit.

Record state transitions in the single canonical run ledger after G2, or provisional bootstrap evidence before verified cutover. The visual runtime view reads the latest authorized module snapshot; static architecture and generation-plan state are baseline design annotations, not automatically overwritten by ongoing execution. A committed checkpoint can update their evidence label only after an actual verified change. Do not copy separate mutable status balances into multiple documents.
