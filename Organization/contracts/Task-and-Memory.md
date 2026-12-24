# Shared task, evidence and knowledge contracts

This is a protocol design; the shared record identity and usage telemetry helpers are isolated tested implementations. Durable task state, permissions, ledger and dispatch remain unimplemented.

## Task DAG
Each node has a unique ID, parent, dependency IDs, goal, owner agent, eligible device, revision/build identity, approved paths and gates, primary skill/tools, budget reservation, acceptance criterion, proof tier, checkpoint, result, state and rollback. Child tasks can refine but not broaden a parent scope. Attach the [machine-readable least-privilege capability grant](../../Architecture/Capability-Grants.md) to every task; deny anything not granted, and require actual host enforcement. A dependency graph is acyclic; a feedback correction creates a bounded new attempt rather than a hidden infinite loop. State: PLANNED → READY → RUNNING → VERIFYING → PASS / FAIL / BLOCKED / UNTESTED / CANCELLED. PAUSED can resume from checkpoint only after authority, device, budget and revision are reconfirmed.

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
