# Module boundary review — Raven AI Company

**Current development-alpha boundary review.** Three code boundaries, 17 logical modules, shared contracts and one planned canonical memory. Isolated helpers exist; full runtime is not proven. The earlier review history remains private.

## Decision: modular, not a distributed monolith

17 components do not mean 17 repositories or processes. Start with clean package boundaries, stable schemas, independent tests and optional adapters. Run in one local process or checked IPC. Build the full architecture without making every call a network or AI request.

```mermaid
flowchart TD
  O[Human owner] --> C[Raven AI Company / Control Core]
  C --> K[Linguistic Pseudocode & Knowledge Builder]
  C --> M[Memory & Retrieval Core]
  K -->|versioned records + typed relations| M
  M -->|scoped evidence packet| C
  M -.->|targeted source gap| K
  K --> A[Parser / docs adapters incl. Crawl4AI]
  C --> T[Agent/tool/device adapters]
  M --> D[Storage adapter: selected SurrealDB; alternatives only]
  S[Shared contracts - versioned] --- C
  S --- K
  S --- M
```

## Proposed ownership and modules

| Boundary | Responsibility | Existing modules | Git decision |
|---|---|---|---|
| Raven AI Company / control core | Recursive owner, board, CEO, workshop, worker; goal/task DAG; CoALA loop; deterministic budget/lease/queue; policy, capability/device/agent adapters, QA/evidence gates | 01–09, 15–16 | Main repository. Roles are instances of one configurable runtime template, not separate engines or repos. |
| Linguistic Pseudocode Builder / Knowledge pipeline | Snapshot → inventory → syntax tree → block pseudocode → symbol/file/folder/project rollup → dependency graph → documentation binding. Language adapters, versions, coverage, checkpoint, export. | 10–12, source side of 16 | Pseudo Atlas is an independently versioned source converter (module 10). Raven owns hierarchy and documentation coordination (11–12), using its output through shared contracts. Crawl4AI is an optional reference/adapter, not a separate researcher service. |
| Memory & Retrieval | Canonical record API, exact/lexical/vector/graph/hierarchy, versioned facts, scope, provenance, context budget, verified import and readback; storage adapters | 13–14, 17, storage side of 16 | Independent package first, separate repo only if the API is independently usable and tested. No separate RAG/vector repo or physical database per agent. |
| Shared contracts | Project + scope + immutable version, logical ID, parent/relationship IDs, task/result/evidence, permission, budget/usage; schema version, compatibility suite | Record-Contract, Task-and-Memory, Control-Plane, Builder-Operating-Contract | One versioned shared contract/schema package, one owner, not three hand-copied schemas. Initially retained in Raven, versioned export/fixture for builder. |

## Why not the five earlier proposed repositories?

- Pseudocode and rollup are two stages of the same file hierarchy and coverage tracking. Separate services increase synchronization, stale-summary and duplicate-record risks.
- Documentation Researcher is an acquisition adapter for the builder. Starts from versions/manifests; crawler has no automatic decision authority, external content is data. Internal package, optional external tool.
- RAG is a retrieval algorithm, not another database. Vector and lexical/graph indexes are search routes within canonical memory, not separate truth.
- Budget allocation, locks and task state must apply atomically in the same authority/transition journal. Agents and boards are configurations; models cannot override control.
- Standalone builder testing may use its own local workspace DB for temporary jobs/cache or its own project's canonical source knowledge. When integrated into Raven, use the same record/API/ID and verified import; active Raven memory has one canonical truth. Do not store same fact in multiple writable stores. Rebuildable indexes/read caches are not new authorities.

## Clean integration boundary

Builder input: project_id, approved source root/ref, immutable snapshot+hashes, scope, exclusion, language adapters, token/CPU/time cap, checkpoint. Output: schema version, inventory coverage, immutable typed records, parent/graph edges, source evidence/unknown, docs refs, change/invalidation set, usage/report. No specific DB required: writer/export adapter. Standalone local DB optional.
Memory input: validated packet, expected version, auth scope, idempotency ID; output: durable event/record receipt, actual index readiness, query result with source ID and status. SurrealDB is the selected design backend; PGlite + optional pgvector/AGE/BM25/live plugin and other engines remain candidates, not simultaneous systems. Identity is not vector similarity.
Control core input: approved goal, task DAG, targeted context packet, registered capability; output: bounded task and evidence, queue/lease, usage and result, explicit blocker. Wait on conflict, do not continuously poll with AI.

## Implementation and documentation consequences

Build the full intended module structure, contracts and adapter entrypoints together; activate capabilities incrementally, but diagrams alone confer no authority. First separately developed component is the builder (source records and summaries). Integration tests: cross-repo schema compatibility, immutable IDs, revision consistency, same-record conflict, stale detection, idempotent replay, cache/index readback, coverage, measured retrieval, queue/budget constraints. Main repo owns end-to-end contract and architecture. Generated views are non-authoritative and derived from current contracts.

Current selected storage design is local SurrealDB behind the Raven Memory Engine. PMB supplies audited component patterns; earlier storage alternatives are not active backends.

**Sources:** [Builder operating contract](Builder-Operating-Contract.md), [architecture modules](README.md), [control plane](../Organization/contracts/Control-Plane.md), [task/memory contract](../Organization/contracts/Task-and-Memory.md), [record contract](../Knowledge-Builder/Record-Contract.md), [hierarchical builder](../Knowledge-Builder/README.md), [engine catalog](Database-Engine-Catalog.md).
