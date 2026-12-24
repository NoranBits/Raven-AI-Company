# PMB × SurrealDB — Raven local memory adapter

**Status: selected integration direction, design contract.** The owner wants PMB-inspired agent memory and the multimodel SurrealDB engine integrated into an independent Raven Memory Engine. SurrealDB is the selected primary local hybrid backend; PGlite and original PMB SQLite + LanceDB are research alternatives, not mandatory implementations. This selection is not evidence of running performance, speed advantage, migration or a working adapter.

## 0. Latest owner clarification: an independent Raven Memory Engine

The goal is not to port all of PMB as two parallel systems. Create an independent Python package (`raven_memory`, working name), with internal public interfaces defined by Raven. Reuse only useful, audited, compatible PMB algorithms/components/packages; the SurrealDB engine and Python SDK are existing dependencies, not rewritten. The PMB factory-refactor below is an **alternative reference**, not mandatory. The primary approach is Raven's own PMB-inspired policy, port, context builder and adapter. One canonical database per project. Forks are separate references; do not import the full PMB runtime/dashboard without need. No copied source selected or copied yet; exact package versions follow audit.

### Mandatory component and license transparency

| Source / role | License status | Usage |
|---|---|---|
| Own Raven Memory Engine policy, adapter, IR, queue, context builder, schema | [BUSL-1.1](../LICENSE), private; see [scope](../THIRD_PARTY_NOTICES) | Own development and rights; dependency license is not automatically inherited by independent code. |
| PMB source `0254fa12b6c0` | [Apache-2.0](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/LICENSE) | Reuse only with itemized source/license review; retain original copyright/notices, license, change markings and applicable NOTICE; separately assess transitive dependencies and model licenses. |
| SurrealDB engine `1b73f91bc12f` | [BSL-1.1 + specific Additional Use Grant](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE) | Separate existing dependency, preserve complete original license; external database-service restriction. Verify exact selected SDK/embedded engine artifact and license separately. |
| Python SDK, embedding models, parser/runtime libraries | No version selected or installed | Verify exact artifact, LICENSE and transitive dependencies. |

Classify reuse separately: `REFERENCE_ONLY` (learn ideas/source), `DEPENDENCY` (separate package, lockfile), `VENDORED_COPY` (copied source), `MODIFIED_DERIVATIVE`, `OWN_IMPLEMENTATION`. Never label a copied file as original own code. For each reuse record upstream repo, commit/package version, path/symbol, applicable license, copyright/NOTICE, changes, destination and distribution context. File-level SPDX-License-Identifier and SPDX-FileCopyrightText where applicable; root `THIRD_PARTY_NOTICES`, `LICENSES/`, provenance registry, complete transitive SBOM (SPDX or CycloneDX) before release and automated license gate with human review. Keep BSL engine under exact original grant/version; Raven's license cannot replace it. Combining components in one module does not override license terms. This is not an automatic legal authorization system; unknown/incompatible license means STOP.

Current [component inventory](Memory-Component-Provenance.json) is a **reference inventory**, not a complete installed SBOM. Sources: [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0.html), [SurrealDB licensing FAQ](https://surrealdb.com/license), [SPDX file licensing](https://spdx.dev/learn/handling-license-info/), [Raven license gate](../Architecture/License-Tier-and-Gate.md).

## 1. Responsibility: three layers, one source of truth

```mermaid
flowchart TD
  A[Raven CEO / Workshop / Worker] -->|scoped remember / prepare / recall| M[Memory Engine - PMB policy]
  P[Pseudo Atlas / Crawl4AI] -->|typed source records + evidence| M
  M --> W[Local controller - bounded queue / version checks]
  W --> S[StorageAdapter]
  S --> D[(SurrealDB / persistent SurrealKV)]
  S -. selectable alternative .-> F[(PGlite OR PMB SQLite + LanceDB)]
  D -->|exact / text / vector / graph| S
  M --> C[Context Builder - token budget / evidence packet]
  C --> A
```

- **Raven Control Core:** authorized scope, task, agent ID, token budget, queue, lease, conflict and acceptance. Local deterministic program, not LLM.
- **PMB-inspired Memory Engine:** record/remember, prepare, recall, categories, validity periods, lessons, state, RRF and context builder. Keep PMB rules only if they meet Raven contracts. Never merge source-derived code records by semantic similarity.
- **SurrealDB adapter:** one canonical datastore with records, versions, graph relations, outbox, status and rebuildable FTS/vector indexes. Records, indexes and edges use the same version identity.
- **Pseudo Atlas:** deterministic structural JSON IR, source map and local pseudocode; Raven builds cross-file dependencies, rollups and separate documentation records through authorized adapters. Do not remap everything for every question.
- **One active backend per project.** No simultaneous mandatory SQLite, LanceDB, SurrealDB and PGlite. No dual writes, competing truth or duplicate BSL engine.

## 2. Existing PMB integration points — reuse / alternative port reference

PMB pin: [0254fa12b6c0](https://github.com/NoranBits/pmb/tree/0254fa12b6c0918649743cebd7d1e629bcdf86f9). Source inspected; current implementation is not a generic storage port:

| Source / class | Current role | Replacement work |
|---|---|---|
| [engine/base.py:97–127](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/base.py#L97-L127) | Concrete EventStore, HybridSearch, GraphStore instances | Backend factory and explicit storage port. |
| [events.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/events.py) | Event records and SQLite | Versioned records, keys, transactions, full read/write parity. |
| [engine/write.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/write.py) | remember, record_fact, keyed_fact, history, negation, semantic dedup | Exact identity/version for code; separate history/supersession, excluded from generic dedup. |
| [search.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/search.py) | LanceDB index, text/vector, embedding model, rank | Adapter candidate lists: exact, lexical, vector; embedding provider remains separate. |
| [engine/graph.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/graph.py) | Entity and graph | Native typed edges, scope and evidence. |
| [engine/embed.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/embed.py) | Durable async embedding queue and rebuild | Atomic outbox and idempotent worker; failure handling, model ID/dim, restart. |
| [engine/recall.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/recall.py) | Hybrid recall and ranking | Preserve query semantics/policy; assemble results from new storage. |

Replacing LanceDB alone is insufficient for a full port: audit all direct SQLite SQL, graph, queue, backup, stats, dashboard and maintenance calls. A full PMB port would need a single adapter boundary. The independent module only needs to audit chosen algorithms/behavior, not refactor every PMB storage call. PMB fork `structured-code-memory` branch is a helper with four local tests; not integrated.

## 3. Backend-independent data contract

```text
StorageAdapter:
  capabilities() -> engine_version, sdk_version, graph, fts, vector, transactions, persistence
  commit_record(scope, logical_id, version_id, expected_version, record, edges, request_id) -> receipt
  get_record(scope, version_id) -> record | MISSING | DENIED
  search_exact(scope, query, revision, limit) -> ranked_ids
  search_lexical(scope, query, revision, limit) -> ranked_ids
  search_vector(scope, embedding, model_id, revision, limit) -> ranked_ids
  traverse(scope, ids, edge_types, depth, limit) -> evidence_edges
  claim_outbox(worker, lease, limit) -> work
  complete_index(request_id, version_id, model_id, index_status)
  export_snapshot(scope) -> canonical_manifest
  verify_snapshot(manifest) -> verification
```

This is an interface sketch, not a running Python API. Every request carries explicit project/workspace, agent/capability, authorized scope, revision and budget/run_id; the port accepts no arbitrary delegated SurrealQL. Controller checks authority.

Proposed SurrealDB tables/collections (logical model): `record_version` (immutable), `record_head` (current pointer), `evidence` (source), `relation` (typed graph edge), `embedding` (model/dim/hash/version), `outbox`, `write_request`, `task_state`, `lease`, `budget_ledger`. Unique version key: project + logical ID + source revision + content hash. Unique request_id. Conditional RecordHead update, never unconditional overwrite. Native DB key does not replace canonical identity.

## 4. Writes and waiting (local, no LLM tokens)

1. Pseudo Atlas produces rules-based JSON and source map. Worker submits write to controller, receives request_id.
2. Queue per conflicting resource/version; independent tasks can continue. One local database-owner process handles the write queue; not every agent opens the same directory.
3. Validate owner/delegated scope, lease, expected_version, canonical identity, evidence. Stale → conflict and fresh record ref; notify designated CEO. New AI round only for genuine decision need.
4. Single transaction: immutable version, head pointer, typed edges and durable outbox. Write receipt after success. No long transaction while computing embedding.
5. Local embedding worker caches by content hash + model fingerprint, calculates, indexes and marks version `READY`. Failures remain `PENDING/FAILED`; exact/lexical remain usable, stale/bad vectors excluded. Queue emits event, no LLM polling.
6. When source revision changes, refresh affected blocks/files and dependency rollups only. Previous version never silently disappears.

## 5. Retrieval, example and token budget

Example: “What modifies the character's acceleration while wearing heavy armor?” Controller supplies authorized project, task scope, revision and target budget. Exact/path/symbol, lexical FTS, local query embedding + vector, then typed dependency graph through proven edges. Filter within each candidate route and again before materialization. RRF merges ranked lists; verified sources and required dependencies cannot be excluded purely by vector rank. Dedup only identical record versions. Context Builder initially returns purpose, conditions, operation, source ID and evidence; further fields only on request. Explicit gaps/conflict/stale; no guesswork. Embedding calculation, database query and local ranking are not LLM usage; assembled prompt and model response are. Separate token and time caps.

## 6. Local runtime and exact version

Pinned engine fork: [NoranBits/surrealdb @ 1b73f91bc12f](https://github.com/NoranBits/surrealdb/tree/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619), license: [LICENSE](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE). Source reference, not installation. Current docs describe Python SDK 3.0.0 embedding engine 4.0; pinned source LICENSE identifies SurrealDB 3.0. Do not assume SDK/engine 4.0 capabilities for pinned source. Verify selected engine+SDK and exact license in capability check.

The [Python embedded SDK](https://surrealdb.com/docs/reference/python/concepts/embedded-databases) documents persistent SurrealKV disk mode: owned by one application process, via checked local IPC or internal Python call. Embedded session has full access; Raven adapter enforces agent scope. Embedded SDK lacks live queries, client-side transaction objects and native SDK import/export; use a batch or SurrealQL transaction in one query, own outbox for events and verified canonical record export. Do not rely solely on optional SurrealKV history for canonical versions. Documented [hybrid FTS/vector RRF](https://surrealdb.com/docs/learn/data-models/vector-search/hybrid-search) and graph must be checked against engine pin. No cloud, SurrealDS or external Agent Memory service. BSL use gate before distribution; no private Raven data in public fork.

## 7. Implementation order and acceptance gate

- Audit selected PMB functions, per-file/package licenses and tests; full port remains alternative. Verify exact DB driver/engine and license.
- Own Memory Engine interface and selected memory policy: exact code_memory identity, version, scope and context builder. Optional compatibility adapter for original PMB backend only if necessary.
- SurrealDB adapter for same port, schema + migration + exact/FTS/vector/graph + outbox. Isolated generated fixture, not live project data.
- Same fixture comparison where applicable: record/edge readback, exact/path, negated/opposed code records stay distinct, zero scope leakage, budget cap, idempotent retry/zero duplicates, no stale overwrite without acceptance, concurrent request queue, embedding crash/restart and rebuild, persistence across restart, export/restore, measured latency/RAM/disk/index consumption. Retrieval recall/evidence completeness and context input tokens.
- Activate a changed backend only after parity/tests and owner approval; unique export, readback manifest, rollback to intact original. No automatic migration or unmeasured performance claim.

Related: [Record Contract](Record-Contract.md), [PMB Backend Adapter](PMB-Backend-Adapter.md), [database catalog](../Architecture/Database-Engine-Catalog.md), [Temporal Memory](Temporal-Agent-Memory-Pattern.md), [Reference pins](../References/README.md).


[AI-platform-independent implementation and measurement contract](../Architecture/Implementation-Runbook.md).
