# 17 · Vector index / alternative database
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** One index is enough until measurement shows otherwise.

## Responsibility
Convert source text and queries to vectors using the same model, retrieve similar version IDs. Selected primary design backend: local SurrealDB with a controlled write queue, native FTS/vector/graph. PGlite/pgvector, full PostgreSQL for multi-machine use, original PMB LanceDB, ChromaDB/Qdrant/Weaviate are optional research alternatives, not simultaneous systems. One canonical ID and source revision; rebuildable index.

## Inputs and outputs
- Input: Text/pseudocode, embedding model version, record ID
- Output: Vector and record ID, ranking, latency
- Tools / permissions: Embedding/index adapter; query from retrieval worker, scope filtering

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Adapter builder / integration](adapter.md): **index capability** — Optional index replacement for measured gap
- ← Incoming [Raven Memory Engine](memory.md): **record + embedding** — One canonical ID; rebuildable derived index
- Outgoing → [Hybrid RAG / graph / search](retrieval.md): **nearby record ID** — Semantic search, scope and current version
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Text/pseudocode, embedding model version, record ID) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Vector and record ID, ranking, latency) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Search: “why does armor affect acceleration?” Semantic result returns relevant record ID. Exact and graph verify current source; similarity alone is not evidence.

## Failure handling
- Risk: Embedding dimension mismatch, server latency, duplicate index, corrupt metadata.
- Mitigation: One model version per index, scope and hash, comparative fixture, export and readback before switching.
- OPEN / missing evidence: Comparative fixture performance has not been measured. SurrealDB is the selected design backend; actual integration, migration, performance and compatibility remain unverified.

## Related sources
- [Knowledge-Builder/Memory-Fork-Comparison.md](../../Knowledge-Builder/Memory-Fork-Comparison.md)
- [Knowledge-Builder/Memory-Formats-and-Categories.md](../../Knowledge-Builder/Memory-Formats-and-Categories.md)
- [Knowledge-Builder/Acquisition-and-RAG.md](../../Knowledge-Builder/Acquisition-and-RAG.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-vector)
<!-- END GENERATED QUALITY LINK -->
