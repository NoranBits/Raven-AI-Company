# 14 · Hybrid RAG / graph / search
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**G2-BACKED SYNTHETIC G3 RETRIEVAL PARTIALLY TESTED / EXTERNAL PROJECT AND SEMANTIC VECTOR ROUTES NOT VERIFIED.** Selects the smallest sufficient context for a question.

## Responsibility
Exact symbol/path for precise names; BM25 for errors; vector for concepts; graph for dependencies; hierarchy for broad subjects. Filter by scope and revision, rank/dedup by canonical ID. Optional GraphRAG traversal; RAG is not a database.

## Inputs and outputs
- Input: Question, project, revision, scope, context cap
- Output: Small evidence packet, reference, unknowns
- Tools / permissions: Authorized retrieval worker or memory adapter; board receives only scoped summary

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Decision cycle / CoALA](runtime.md): **targeted recall** — Only when information gap warrants it
- ← Incoming [Raven Memory Engine](memory.md): **index / recall** — Exact, lexical, vector, graph, tree
- Outgoing → [Workshop / shared backbone](workshop.md): **evidence packet** — Compact scoped knowledge only
- Outgoing → [Pseudo Atlas / code interpretation](pseudo.md): **source reference** — Targeted source check if results insufficient
- ← Incoming [Vector index / alternative database](vector.md): **nearby record ID** — Semantic search, scope and current version
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Question, project, revision, scope, context cap) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Small evidence packet, reference, unknowns) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
“What affects the turn animation?” Start with relevant folder summaries and semantic search, then exact symbols and verified graph edges. Return relevant records, not the entire project.

## Failure handling
- Risk: Similar vector gives false evidence; all search modes run at high cost.
- Mitigation: Exact priority, version gate, progressive expansion, top-k limit, no-progress stop.
- G3 live evidence: Exact, lexical, graph, hierarchy, NON_SEMANTIC hashed-vector and hybrid routes were compared over one fixed 10-record G2 fixture and revision. Cited known/negative/scope/stale cases pass; hash vectors remain spelling features, not semantic embeddings.
- OPEN / missing evidence: The synthetic fixture is not an external project. No approved semantic embedding provider, real-project retrieval evaluation, per-route CPU/RAM/GPU sample, model-answer cost-per-accepted-result, or live host dispatch integration is verified. See `.raven/evidence/g3-live-retrieval-main-memory.json`.

## Related sources
- [Knowledge-Builder/Acquisition-and-RAG.md](../../Knowledge-Builder/Acquisition-and-RAG.md)
- [Knowledge-Builder/Question-Trees.md](../../Knowledge-Builder/Question-Trees.md)
- [Knowledge-Builder/Hybrid-Memory-and-RAG.pdf](../../Knowledge-Builder/Hybrid-Memory-and-RAG.pdf)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-retrieval)
<!-- END GENERATED QUALITY LINK -->
