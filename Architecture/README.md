# Raven AI Company — Architecture map

[↑ Root README](../README.md) · [Docusaurus visual view](../Documentation/README.md)

Design-only snapshot. **Markdown is the AI-readable design contract; Docusaurus is the primary visual projection.** No deployment or authorization.

[Quality reference and glossary](Quality-Guide.md) · [Machine-readable glossary](Glossary.json)

<!-- BEGIN GENERATED MODULE INDEX -->

## 01 · Organizational hierarchy

- [01 Ultimate authority](Modules/owner.md) – Actual human owner at the outer boundary; operational authority is explicitly transferable.
- [02 Strategic and technical boards](Modules/boards.md) – Brings together owner and technical perspectives.
- [03 CEO / local coordinator](Modules/ceo.md) – Turns the desired outcome into independent work packages.
- [04 Workshop / shared backbone](Modules/workshop.md) – One shared workspace, multiple permission-scoped views.
- [05 Agent / worker unit](Modules/agent.md) – The smallest reusable AI unit.

## 02 · Execution and control

- [06 Decision cycle / CoALA](Modules/runtime.md) – Prevent uncontrolled task loops.
- [07 Budget and tool authority](Modules/budget.md) – Budget is inherited, not multiplied.
- [08 Execution devices and platforms](Modules/devices.md) – A computer is an execution node, not an organizational rank.
- [15 Evidence, QA and pilot](Modules/proof.md) – Verify results before treating them as knowledge.

## 03 · Builder pipeline

- [09 Organization builder](Modules/structure.md) – Builds a complete unit from a reusable template.
- [10 Pseudo Atlas / code interpretation](Modules/pseudo.md) – Local parser → structured JSON, source map, pseudocode.
- [11 File, folder and project builder](Modules/rollup.md) – Bottom-up summaries of summaries.
- [12 Documentation builder / crawler](Modules/acquire.md) – Links only relevant, version-matched documentation.
- [16 Adapter builder / integration](Modules/adapter.md) – Verified process for incorporating tools.

## 04 · Memory and retrieval

- [13 Raven Memory Engine](Modules/memory.md) – One shared knowledge store with categorized, scoped views.
- [14 Hybrid RAG / graph / search](Modules/retrieval.md) – Selects the smallest sufficient context for a question.
- [17 Vector index / alternative database](Modules/vector.md) – One index is enough until measurement shows otherwise.

## Connection map

| From | To | Relation | Meaning |
|---|---|---|---|
| [Ultimate authority](Modules/owner.md) | [Strategic and technical boards](Modules/boards.md) | goal, mandate | Required goal and authority; return: decision point |
| [Strategic and technical boards](Modules/boards.md) | [CEO / local coordinator](Modules/ceo.md) | priority, focus | Technical boundary → local task; return: summary |
| [CEO / local coordinator](Modules/ceo.md) | [Workshop / shared backbone](Modules/workshop.md) | task contract | Assignment, state, evidence; return: status |
| [Workshop / shared backbone](Modules/workshop.md) | [Agent / worker unit](Modules/agent.md) | task / result | Scoped record and evidence; bidirectional |
| [Agent / worker unit](Modules/agent.md) | [Organization builder](Modules/structure.md) | new subunit | Optional recursion if subtask warrants it |
| [Organization builder](Modules/structure.md) | [Strategic and technical boards](Modules/boards.md) | new scope / board | Optional return to same organizational pattern |
| [Organization builder](Modules/structure.md) | [CEO / local coordinator](Modules/ceo.md) | contract | Narrow role and task; configurable unit count |
| [Ultimate authority](Modules/owner.md) | [Budget and tool authority](Modules/budget.md) | finite budget | Total cap and authority |
| [Budget and tool authority](Modules/budget.md) | [Strategic and technical boards](Modules/boards.md) | reservation | Budget downward, verified remainder upward |
| [Budget and tool authority](Modules/budget.md) | [Agent / worker unit](Modules/agent.md) | before action | Budget and permission gate; not a new quota |
| [Agent / worker unit](Modules/agent.md) | [Decision cycle / CoALA](Modules/runtime.md) | decision cycle | Action state, checkpoint, stop |
| [Execution devices and platforms](Modules/devices.md) | [Agent / worker unit](Modules/agent.md) | execution capability | Verified platform and session only |
| [Decision cycle / CoALA](Modules/runtime.md) | [Hybrid RAG / graph / search](Modules/retrieval.md) | targeted recall | Only when information gap warrants it |
| [Agent / worker unit](Modules/agent.md) | [Pseudo Atlas / code interpretation](Modules/pseudo.md) | source discovery | Assigned builder worker |
| [Pseudo Atlas / code interpretation](Modules/pseudo.md) | [File, folder and project builder](Modules/rollup.md) | pseudocode → summary | Bottom-up from child records |
| [File, folder and project builder](Modules/rollup.md) | [Documentation builder / crawler](Modules/acquire.md) | version / docs need | Manifests and relevant documentation |
| [Documentation builder / crawler](Modules/acquire.md) | [File, folder and project builder](Modules/rollup.md) | docs evidence | Versioned documentation edge; optional crawler |
| [File, folder and project builder](Modules/rollup.md) | [Raven Memory Engine](Modules/memory.md) | validated record | Tree, pseudocode, graph edges, source |
| [Raven Memory Engine](Modules/memory.md) | [Hybrid RAG / graph / search](Modules/retrieval.md) | index / recall | Exact, lexical, vector, graph, tree |
| [Hybrid RAG / graph / search](Modules/retrieval.md) | [Workshop / shared backbone](Modules/workshop.md) | evidence packet | Compact scoped knowledge only |
| [Workshop / shared backbone](Modules/workshop.md) | [Raven Memory Engine](Modules/memory.md) | state / result | Shared canonical backbone, bidirectional |
| [Decision cycle / CoALA](Modules/runtime.md) | [Evidence, QA and pilot](Modules/proof.md) | operation result | Verifiable feedback and stop reason |
| [Evidence, QA and pilot](Modules/proof.md) | [Raven Memory Engine](Modules/memory.md) | lesson / fact | Proven result; procedural only if approved |
| [Evidence, QA and pilot](Modules/proof.md) | [CEO / local coordinator](Modules/ceo.md) | acceptance / blocker | Summary and reference |
| [Hybrid RAG / graph / search](Modules/retrieval.md) | [Pseudo Atlas / code interpretation](Modules/pseudo.md) | source reference | Targeted source check if results insufficient |
| [Raven Memory Engine](Modules/memory.md) | [Organization builder](Modules/structure.md) | role / skill record | Agent/board builder reuses proven contracts |
| [Evidence, QA and pilot](Modules/proof.md) | [Budget and tool authority](Modules/budget.md) | reconciliation | Verified consumption, released remainder |
| [Organization builder](Modules/structure.md) | [Adapter builder / integration](Modules/adapter.md) | capability contract | Builder plans integration and checks adapter |
| [Adapter builder / integration](Modules/adapter.md) | [Raven Memory Engine](Modules/memory.md) | validated import | Authorized idempotent adapter |
| [Adapter builder / integration](Modules/adapter.md) | [Vector index / alternative database](Modules/vector.md) | index capability | Optional index replacement for measured gap |
| [Raven Memory Engine](Modules/memory.md) | [Vector index / alternative database](Modules/vector.md) | record + embedding | One canonical ID; rebuildable derived index |
| [Vector index / alternative database](Modules/vector.md) | [Hybrid RAG / graph / search](Modules/retrieval.md) | nearby record ID | Semantic search, scope and current version |
| [Adapter builder / integration](Modules/adapter.md) | [Documentation builder / crawler](Modules/acquire.md) | docs adapter | Optional Crawl4AI HTTP alternative |
| [Strategic and technical boards](Modules/boards.md) | [Ultimate authority](Modules/owner.md) | decision / mission status | Evidence, unresolved decisions and achieved goal return to the human owner |
| [CEO / local coordinator](Modules/ceo.md) | [Strategic and technical boards](Modules/boards.md) | verified summary | Scoped result and conflict/decision request return to the board |
| [Workshop / shared backbone](Modules/workshop.md) | [CEO / local coordinator](Modules/ceo.md) | task status / evidence | Return task outcomes, conflicts and checkpoint references to coordinator |
| [Agent / worker unit](Modules/agent.md) | [Workshop / shared backbone](Modules/workshop.md) | result / checkpoint | Submit scoped result, failure, actual usage and evidence without duplicating memory |
| [Agent / worker unit](Modules/agent.md) | [Execution devices and platforms](Modules/devices.md) | capability / lease request | Request only needed verified device, tool and exclusive resource; deny if unavailable |
| [Evidence, QA and pilot](Modules/proof.md) | [Decision cycle / CoALA](Modules/runtime.md) | verification feedback | Observed acceptance or failure determines finish, bounded correction or stop |
| [Budget and tool authority](Modules/budget.md) | [Ultimate authority](Modules/owner.md) | accounting / decision | Return verified root balance, unknown usage and any genuine budget decision |

<!-- END GENERATED MODULE INDEX -->

[Directed feedback audit](Connection-Audit.md) distinguishes actual feedback relationships from descriptive cross-cutting annotations. Directed arrows express design, not proof of running infrastructure.

## Builder bootstrap
[Builder operating contract](Builder-Operating-Contract.md) · [session decisions](../DESIGN-HANDOFF.md)

## Research alternatives
[Alternatives by layer](Research-Alternatives.md) — vector index, persistent agent memory, CoALA/NPC-memory principles, graph/RAG, source builder and runtime cycle. Not an installation list; replace components only for a measured gap.

## Historical offline source view (v2)
The HTML includes a static snapshot of all 48 MD/JSON sources and five PDFs from revision 07b9cbb34eeb794d183df00b84957813bdce053c. All 61 module source links enter internal document pages; original GitHub links remain optional. It can be opened locally without GitHub login. The MD/JSON files in the repository remain authoritative; regenerate the Docusaurus view on documentation changes, never edit captured text as separate truth. 939 internal anchors checked, script syntax checked; the original HTML mobile preview was not verified. The historical HTML is in Archive/Visual. No network service or publication.

## Local database engines (extensible reference list)
[AI memory and multimodel database engines](Database-Engine-Catalog.md) — PGlite, SurrealDB, HelixDB, LatticeDB, LadybugDB, ArcadeDB and other candidates; licenses, local execution, risks. Reference, not an installation or fork list.

[Temporal agent memory](../Knowledge-Builder/Temporal-Agent-Memory-Pattern.md) — source, version, evidence, conflict and layered retrieval.

## Module boundary review
[Module Boundary Review](Module-Boundary-Review.md) — 17 logical modules, three major responsibilities, one shared contract. Proposal; no repo created at that checkpoint.

## License and dependency gate
[AI contract](License-Tier-and-Gate.md) · [Machine-readable JSON policy](License-Policy.json) · [English visual tier-list PDF](License-Tier-List.pdf). Review before external integration, modification or release; design, not an automated legal service.
