# Directed connection and feedback audit

**Design audit only.** The visual atlas of the previous revision showed 21 connected nodes and 45 directed edges, with four sources having no incoming arrow. We checked the meaning of each arrow against the canonical contracts, rather than adding arbitrary reverse edges to every relationship.

| Finding | Design resolution |
|---|---|
| Execution device accepted capability output but no request arrow | Agent requests a verified capability/lease; the device returns its route or denial. No role grants entitlement. |
| Write queue emitted status, budget reservation and write gate without incoming request/receipt | Workshop enqueues scoped work, budget returns reservation decision, memory returns commit/conflict receipt. Never release on unverified stop. |
| License gate emitted authorization conditions, but no dependency request | Adapter or documentation acquisition submits the exact source pin and intended use when incorporation requires review. |
| Context Builder received question/cap but no result arrow to agent | Return a compact source-linked context packet with explicit unknowns. |
| Owner, board, coordinator, Workshop and agent had implicit return messages in descriptions rather than explicit arrows | Make scoped results, checkpoints, summaries and owner decisions visible as directed feedback. |
| Budget and runtime lacked explicit returned status | Budget returns root accounting and real decisions; QA returns verification to runtime for bounded retry, finish or stop. |
| Three primary components has outgoing classification arrows only | Intentional architecture annotation: it is not a runtime task, source of authority or worker. No artificial reverse arrow required. |

The core graph now contains 17 modules and 40 directed relationships with reciprocal document references. The extended map contains 21 visual nodes and 58 relationships (including four cross-cutting annotations). Every node has a path into the connected system. Exact direction and behavior are design contracts; the later generating agent must prove actual queue, lease, permission, license, context, memory and budget feedback using the existing [regression examples](Regression-Fixtures.json) and actual host/engine evidence where applicable. Do not equate graph reachability with functional correctness.

[Core graph](Architecture-Graph.json) · [Architecture index](README.md) · [Visual projection](../Documentation/src/data/architecture-map.json) · [Capability grants](Capability-Grants.md) · [Task and memory contract](../Organization/contracts/Task-and-Memory.md) · [Control plane](../Organization/contracts/Control-Plane.md) · [License policy](License-Policy.json).
