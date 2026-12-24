# 13 · Canonical memory / own Raven Memory Engine
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**ISOLATED RECORD CONTRACT TESTED / MEMORY ENGINE NOT RUNNING.** One shared knowledge store with categorized, scoped views.

## Responsibility
Working: current goal/state. Episodic: verified experience. Semantic: code semantics, documentation and facts. Procedural: approved procedure/skill. Operational: task, budget, lease, decision and event. Original PMB SQLite + vector store was a candidate; SurrealDB is now the selected primary design backend for the own Raven Memory Engine.

## Inputs and outputs
- Input: Validated knowledge, record type, evidence, scope, revision
- Output: Persistent record, index status, reference
- Tools / permissions: Scoped memory for each unit; write only authorized types; model weights do not change

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [File, folder and project builder](rollup.md): **validated record** — Tree, pseudocode, graph edges, source
- Outgoing → [Hybrid RAG / graph / search](retrieval.md): **index / recall** — Exact, lexical, vector, graph, tree
- ← Incoming [Workshop / shared backbone](workshop.md): **state / result** — Shared canonical backbone, bidirectional
- ← Incoming [Evidence, QA and pilot](proof.md): **lesson / fact** — Proven result; procedural only if approved
- Outgoing → [Organization builder](structure.md): **role / skill record** — Agent/board builder reuses proven contracts
- ← Incoming [Adapter builder / integration](adapter.md): **validated import** — Authorized idempotent adapter
- Outgoing → [Vector index / alternative database](vector.md): **record + embedding** — One canonical ID; rebuildable derived index
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Validated knowledge, record type, evidence, scope, revision) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Persistent record, index status, reference) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Save what failed in a retarget trial, at what revision and with what evidence. A proven procedure becomes a skill only after verification and approval.

## Failure handling
- Risk: Duplicate, stale or unproven memory; customer data leakage.
- Mitigation: One ID, version, dedup/invalidation, permissions and provenance. Distinguish source from inference.
- OPEN / missing evidence: SurrealDB SDK/engine, schema, persistence and retrieval unverified; PMB component reuse remains reference-only; NPC-memory is a reference, not a separately installed service.

## Related sources
- [Knowledge-Builder/Memory-Formats-and-Categories.md](../../Knowledge-Builder/Memory-Formats-and-Categories.md)
- [Knowledge-Builder/Memory-Fork-Comparison.md](../../Knowledge-Builder/Memory-Fork-Comparison.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)


## PMB–SurrealDB integration
[Adapter contract](../../Knowledge-Builder/SurrealDB-PMB-Integration.md): PMB-inspired memory policy with selective component reuse; SurrealDB selected local backend; other backends selectable, never duplicate canonical truth. Design only.

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-memory)
<!-- END GENERATED QUALITY LINK -->
