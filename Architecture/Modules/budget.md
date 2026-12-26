# 07 · Budget and tool authority
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**LOCAL G2-BACKED BUDGET REDUCER TESTED / HOST DISPATCH ENFORCEMENT NOT RUNNING.** Budget is inherited, not multiplied.

## Responsibility
The parent reserves its own cost and reserve before allocating to children. Tokens, provider credits, time and RAM/GPU are separate units. No automatic top-up. Higher levels see results, not automatic operator tools.

## Inputs and outputs
- Input: Owner maximum, measured/known usage
- Output: Reservation, reconciliation, remainder, stop
- Tools / permissions: Deterministic budget ledger; separate permission gate

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Ultimate authority](owner.md): **finite budget** — Total cap and authority
- Outgoing → [Strategic and technical boards](boards.md): **reservation** — Budget downward, verified remainder upward
- Outgoing → [Agent / worker unit](agent.md): **before action** — Budget and permission gate; not a new quota
- ← Incoming [Evidence, QA and pilot](proof.md): **reconciliation** — Verified consumption, released remainder
- Outgoing → [Ultimate authority](owner.md): **accounting / decision** — Return verified root balance, unknown usage and any genuine budget decision
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Owner maximum, measured/known usage) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Reservation, reconciliation, remainder, stop) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
From 1,000 units: 100 strategy, 80 technical coordination, 100 CEO, 120 reserve, 3×200 workers. No child receives a fresh 1,000. Illustrative only.

## Failure handling
Use the [central estimator and model comparison](../Usage-Telemetry-and-Adaptive-Budget.md#central-budget-estimator-and-model-comparison) from measured usage and verified outcomes; no separate agent budgets or estimation services beyond inherited reservations.
- Risk: Unknown provider usage, double reservation, operation still stopping.
- Mitigation: Require an explicit root grant, persist reducer events through G2 CAS, deny unknown/exhausted holds, preserve idempotency and release only after verified stop.
- OPEN / missing evidence: Durable local ledger gate has five live tests; host capability validation, automatic pre-dispatch enforcement, coordinator delivery, actual owner cap and calibration remain unverified. Synthetic caps are test-only.

## Related sources
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)
- [Organization/contracts/Control-Plane.md](../../Organization/contracts/Control-Plane.md)

## Canonical schema and retrieval
See [Budget-Ledger JSON Schema](../../Organization/contracts/Budget-Ledger.json) and [task ledger contract](../../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting). Every task/attempt has explicit resource reservations; deterministic queries provide per-agent own consumption, per-task remaining allowance and root/subtree accounting without duplicated totals. The local durable reducer is implemented; provider/host dispatch linkage remains a separate G5 acceptance requirement.

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-budget)
<!-- END GENERATED QUALITY LINK -->
