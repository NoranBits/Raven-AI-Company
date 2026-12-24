# Recursively composable AI company and inherited budget
Updated from the owner's clarification, 2026-12-24 local. **Design only**. This expands the previous board/workshop model; no execution or provider budget is granted.

## Confirmed concept
The full organizational pattern repeats, not just worker-to-subagent delegation. An Owner Agent is a member of its strategic board; above a board there can be another owner role which carries its mission up or down. A repeating unit can contain owner role(s), strategic board, professional/domain board(s), local CEO(s), workshop(s), and agents. An agent can represent a sub-organization and connect to a further workshop/CEO/boards/owner scope. The true top-level human owner is the ultimate source of authority. Operational authority may pass to a designated holder or board representative through an [explicit scoped transfer](Owner-Agent-and-Strategic-Board.md#explicit-authority-transfer-and-succession); no automatic inheritance. The structure can be assembled from working units upward, and decomposed from a goal downward. The number of owners, boards, CEOs, agents, sub-units and the depth are configurable logical relationships, not hardcoded fixed ranks or an instruction to spawn infinitely. Local owner roles receive a mandate from the parent, never independent human authority; an owner agent can be represented on a strategic board while its parent owner remains responsible for the enclosing scope.

## Repeatable unit, two-way composition
```mermaid
flowchart TD
 H["Actual human owner / ultimate authority"] --> U["Outer unit: accepted Authority holder / Owner Agent(s)"]
 U --> S["Strategic board · owner representation"]
 S --> P["Professional / domain board(s)"]
 P --> C["Local CEO(s)"]
 C --> W["Workshop: tasks, evidence, budget view"]
 W --> A["Agent / worker or sub-organization"]
 A --> O2["Child scope: explicit delegated authority"]
 O2 --> S2["Strategic board"]
 S2 --> P2["Professional board(s)"]
 P2 --> C2["CEO(s)"]
 C2 --> W2["Workshop"]
 W2 --> A2["Agent / worker or next sub-unit"]
 A2 -. "repeat only as needed" .-> O3["Next accepted scoped authority"]
 A2 -. "verified result / summary" .-> W2
 W2 -. "evidence / usage" .-> C2
 C2 -. "decision facts" .-> P2
 P2 -. "cross-domain issues" .-> S2
 S2 -. "scoped result" .-> A
 A -. "aggregate" .-> W
 W -. "evidence" .-> C
 C -. "summary" .-> P
 P -. "risk / decision" .-> S
 S -. "mission status" .-> H
```
This illustrates containment and flow, not a mandatory serialized call on every node. The same unit may be instantiated with zero optional boards, many professional boards, many CEOs or multiple workshops. Exact topology/order can be configured later from the owner's sketch; a leaf is a direct worker and doesn't require a child company. Board/CEO/owner memberships may overlap logically while decision scopes remain explicit. Tasks and budgets flow down; evidence and unused budget flow up. All units share canonical Workshop and record contracts; each scope has an authorized view, not another duplicated memory. As layers rise, avoid repeated file/search/calculation/execution tools; lower agents do concrete work. Every layer can use only its required coordination and own bounded capability.

## Resource conservation: budget is a finite tree, not copied
The owner gives the root a finite budget (example: 1,000 tokens). Each scope receives only a reservation from its parent; it pays its own overhead and reserves the remaining amount among children, with a stop margin. A child may subdivide only its own allocation. Splitting a budget doesn't itself reduce total consumption; more boards can actually add overhead. Real savings require reuse, compact evidence, deterministic steps, no unnecessary calls, and stopping expansion when value is smaller than its overhead.

Invariant per scope and resource:
- allocated cap = consumed + outstanding child reservations + protected reserve + unallocated available (accounted without double counting).
- Child settlement releases only verified unused reservation back to its parent, while actual child consumption becomes accounted spent at the parent, not newly issued credit. Descendant use is charged exactly once within its ancestor allocation. Do not combine incompatible provider credit units; token and model-call limits, monetary caps, time, RAM/GPU/device limits each separately enforced.
- Before a model call, reserve a conservative maximum input + output + any billable reasoning units where measurable, including prompt/context, tool response processing, orchestration, summarization, embeddings or optional LLM indexing. Provider telemetry may be incomplete or non-comparable: when unknown use conservative caps/checks and stop before uncertain overspend; never promise precise usage unavailable to runtime. No automatic top-up or subscription bypass.
- Children can borrow no new budget from the parent without explicit reallocation from unreserved funds. Reassignment/retry must be idempotent and released only after verified stop; no quota duplication across machines or AI platforms. Log expected cap, metered usage or UNKNOWN, reservations, stop reason, evidence and unused balance.
- When a scope's remaining budget cannot complete a minimum useful task, do not split further. Reuse an existing verified record, deterministic lookup, directly finish or return partial/blocked to parent. If actual task needs more, ask real owner to explicitly approve extra allocation.

### Illustrative allocation (not measured or actual spending)
| 1,000-token root reservation | Max units |
|---|---:|
| Owner/strategic coordination | 100 |
| Professional board reconciliation | 80 |
| CEO planning, validation, handoff | 100 |
| Protected reserve / uncertainty | 120 |
| Three bounded work packets × 200 | 600 |
| **Total** | **1,000** |

One 200-unit child may reserve 30 for its own decision, 20 for coordination, 25 for evidence assembly, 25 safety margin, 100 for subordinate work. If the task is simpler, skip all optional model-run layers. It may have only 100 for its next level, never another 1,000. Unused units return upward. Logical units can be unlimited in theory; one run is finite. The numbers are illustrative only; actual overhead may make 1,000 tokens insufficient. For e.g. provider-specific credits the same conservation pattern applies in that provider's unit.

## Data-driven bottom-up estimation and top-down allocation
Estimate atomic task requirements from measured comparable accepted runs, sum child demand and measured coordination overhead upward, then distribute the owner's cap downward subject to the conservation invariant. Example root cap 20,000 tokens is one reservation, not 20,000 per tier. The first phase is automatic local telemetry only: actual provider usage, model ID, run/task/parent/role, time, estimate, quality evidence and unknowns, without extra model calls. Once enough comparable samples exist, deterministically recalibrate medians/p95 and compare organizational structures at equal quality; remove expensive unnecessary tiers. See [usage telemetry and calibration contract](../Architecture/Usage-Telemetry-and-Adaptive-Budget.md). The local event normalizer and summarizer are tested; full runtime ledger and adaptive allocation are still to be built.

## Acceptance experiment (later)
Simulate a tree with nested reservations, two independent siblings, one budget stop, one failed/retried task, one unused reservation returned. Prove total ledger never exceeds root cap, neither cross-device nor cross-provider retry duplicates allocation, final evidence can still return under protected reserve. Compare direct worker, one CEO, nested board arrangement on the same small task; add hierarchy only if it improves correctness, coordination or measured cost. No live agent spawning, installation, or provider operations during the design stage.

Related: [owner/strategic board](Owner-Agent-and-Strategic-Board.md), [board/workshop](Board-and-Workshop.md), [session handoff](../DESIGN-HANDOFF.md).

## Canonical accounting implementation contract
Every logical role/task receives its own reservation reference, even if a single physical agent fills several roles. Use the [canonical task/ledger contract](contracts/Task-and-Memory.md#canonical-budget-record-and-accounting) and [machine-readable schema](contracts/Budget-Ledger.json) for all allocations, queries, settlement, unknown usage and replay. No separate board/CEO budget cache is authoritative. Read actual usage via provider-neutral telemetry, with ccusage only an optional comparison source. The root cap is allocated top-down; estimates and evidence roll up bottom-up. See the [regression examples](../Architecture/Regression-Fixtures.json) for a multi-level settlement, duplicate replay, overlapping usage and unknown holds.
