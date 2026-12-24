# CoALA inside the recursive Raven AI Company
Design research, 2026-12-24 local. Source: Sumers, Yao, Narasimhan & Griffiths, [Cognitive Architectures for Language Agents](https://arxiv.org/abs/2309.02427v3), TMLR version, March 2024; [full text](https://arxiv.org/html/2309.02427v3). Sections 4–6 are the main design references. The following is our proposed architecture adaptation, not a claim that the paper specifies Raven, proves its performance, or supplies a production implementation.

## 1. Separate company architecture from cognitive architecture
The recursive company determines **who owns and delegates work**, its scope and available resources. CoALA determines **how one agent handles its state and chooses an action**. Each active logical unit (Owner Agent, board representative, CEO, worker) may use the same minimal cognitive cycle, instantiated with a different action space and appropriately bounded context. A board can be deterministic aggregation or a few decision perspectives in one agent, not necessarily fresh models. No extra agents required for the four memory categories. See [recursive company and budget](Recursive-Company-and-Budget.md).

## 2. Memory placement (paper §4.1 + Raven design)
| CoALA concept | Raven realization | Scope and persistence |
|---|---|---|
| Working memory | Minimal task packet, current observation, current goal and state, relevant retrieved evidence, available actions and budget | Per task/agent view; compact checkpoint, not raw conversation. Compose model prompt from only relevant fields. |
| Episodic | Prior task outcome, evidence, attempt, what worked/failed and applicability | Canonical scoped Workshop records; proven lessons tagged by source/revision, recall as needed |
| Semantic | Project map, pseudocode, docs, verified facts and typed links | Knowledge Builder; exact/lexical/vector/graph/hierarchy retrieval, version-controlled provenance |
| Procedural | Role instructions, known skills/workflows, tool adapters and decision policy; base model has its own learned capabilities | Approved versioned Markdown/structured contract and trusted runtime rules; separate candidates from published skills, no automatic modification of authority |
| Operational (Raven addition) | Task graph, leases, budgets, owner permission references, events, stop state, revision, accepted result | Deterministic canonical control plane, exact queries/transactions; not approximate semantic memory |

One canonical Raven Memory Engine with selected local SurrealDB and filtered views; PMB components are optional audited references, not a second store. [Memory formats](../Knowledge-Builder/Memory-Formats-and-Categories.md) define storage and views; [NPC-memory comparison](../Knowledge-Builder/Memory-Fork-Comparison.md) is a practical reference. Procedure retrieval never overrides active authority or grants access.

## 3. Action space (paper §§4.2–4.5, 6)
Define what each role may do; role + scope + authorization + resource checks gate every action.
| Action family | Raven example | Constraint |
|---|---|---|
| Retrieval | Load a current verified instruction, prior lesson, folder summary, exact source span | Query narrowly; return compact evidence packet, not all history |
| Reasoning | Interpret goal, propose alternative actions, compare existing evidence | Model only when deterministic rule insufficient; output concise decision/evidence, not private reasoning traces |
| Grounding/execution | Read authorized source, run authorized test, inspect editor, dispatch controlled task, ask owner | Lowest appropriate worker; higher layer coordinates using scoped summaries; actual system mutation/spend requires explicit authorization |
| Learning | Write verified result to episodic record; add proven fact to semantic knowledge; propose reusable procedure/skill | Distinguish observation from inference. Skill change is proposal → independent validation → authorized versioned promotion; immutable permission/budget policy. No weight training or autonomous policy rewrites in the pilot. |
| Stop/escalation (Raven guard) | Sufficient evidence, budget exhaustion, contradictory result, missing scope or no progress | Deterministic; return partial evidence/checkpoint to parent. |

Make the available action set small for each role; no reason for a board to have lower-level file tools. Question tree selects the next information gap, not an unlimited search tree.

## 4. Decision loop for every active unit (paper §4.6)
```mermaid
flowchart TD
 A["Goal + task state + scoped budget"] --> B["Observe current evidence"]
 B --> C["Retrieve exact relevant facts / prior procedure"]
 C --> D["Propose allowed action(s)"]
 D --> E["Evaluate evidence, permission, cost, benefit"]
 E --> F{"Useful and within cap?"}
 F -- "No: enough, no progress, risk, budget" --> S["Return verified result / blocker / checkpoint"]
 F -- "Yes" --> G["Select smallest useful action"]
 G --> H["Execute via deterministic tool or bounded agent"]
 H --> I["Observe actual feedback"]
 I --> J["Verify and record outcome"]
 J --> K{"Done?"}
 K -- "Yes" --> S
 K -- "No" --> B
```
For a simple known step, retrieve an approved procedure, check it and execute: no multi-model planning or mandatory alternative generation. If more work is justified, the parent can delegate a child unit with a *reservation*, not replicate its full budget. On return, evaluate the actual evidence, settle reservation and report only required results.

## 5. Metareasoning and token conservation (paper §6)
CoALA explicitly identifies the cost–benefit balance of additional model deliberation as a research direction. Raven's concrete proposal is deterministic gates around that choice:
1. Is answer/current evidence sufficient? Stop. Can a known approved rule or exact lookup fulfill it? Do that first.
2. Is an unknown worth resolving? A new action must have a named information gap, clear expected output, acceptable scope/permission, non-overlapping responsibility, estimated resource cost and terminal condition. Compare direct action vs delegation; no additional board without distinct coordination value.
3. Is the parent budget ledger sufficient, including overhead, reservations and return reserve? If not, stop or return for approval. Never treat a lower-level allocation as new quota.
4. Escalate from deterministic lookup to targeted model call, from one agent to multiple only when independent evidence/tasks warrant it. Cache/reuse approved procedures and source-derived records. Stop on no fresh information or repeated question.
5. Log action ID, evidence, rationale in one sentence, estimated and measured/unknown consumption, state transition and next owner. Do not retain hidden reasoning or duplicate entire prompts.
This is our proposed implementation pattern; no guaranteed token saving from the CoALA framework itself. Use actual measured utilization/change in task accuracy to validate.

## 6. Concrete illustrative example: Raven animation investigation
Human goal: determine whether a requested weight/acceleration change could affect animation selection (illustrative, no actual source claim).
- Owner Agent/board select bounded objective and protected budget; CEO assigns one investigation only if necessary.
- Working view: current task, accepted source revision, exact scope and evidence needed.
- Retrieve semantic record: relevant weight, movement, trajectory and animation nodes plus versioned docs; retrieve episodic record: prior verified related outcome; retrieve procedural approved inspection checklist if applicable.
- Propose exact source inspection vs relying on current verified record; evaluate currentness/authority/cost, select the cheaper adequate action. If runtime evidence missing, mark rather than assert; execution requires its own separate approval.
- Verify and save what was found, relation evidence and tested vs unknown status. If reusable, propose an updated skill separately. Parent receives short summary/links, not copied source. Unused budget returns to parent. No source modification or agent execution in this example.

## 7. Validation before adoption
Same small authorized source+docs fixture and identical questions with direct baseline vs memory retrieval vs gated CoALA-inspired decision cycle; optionally later compare a bounded child with direct agent. Measure evidence correctness, stale/duplicate records, success, actual model calls/consumption, latency, peak RAM and retained token context. Test stop, no-progress, conflicting evidence, expired revision, missing permission and unused reservation accounting. Do not deploy whole organization or require all modules per task. Begin with simplest single unit and scale only when useful.
