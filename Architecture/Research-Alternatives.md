# Research alternatives — comparison map, not a dependency list
2026-12-24. The owner asked for alternatives to LanceDB/PMB, Agentmemory, NPC-memory/CoALA, RAG/graphs and other system components. Representative directly relevant options from public upstream repositories and original research; **not an exhaustive catalog, not installations or proven benchmarks**. Evaluate capability gaps, local memory and token costs first. ElizaOS and RSS remain deferred.

[↑ Architecture index](README.md) · [Memory module](Modules/memory.md) · [Vector module](Modules/vector.md) · [Retrieval](Modules/retrieval.md) · [Decision cycle](Modules/runtime.md)

## 1. Vector search and storage (LanceDB alternatives)
| Candidate / primary source | Model of use | Raven decision |
|---|---|---|
| [LanceDB](https://github.com/lancedb/lancedb) | Embedded vector/retrieval library; PMB uses a derived vector index | Historical PMB index candidate; SurrealDB native is selected first |
| [sqlite-vec](https://github.com/asg017/sqlite-vec) | SQLite extension, vectors resident alongside structured data | Worth comparing for tiny local footprint; validate actual workload and maturity; not PMB drop-in |
| [pgvector](https://github.com/pgvector/pgvector) | PostgreSQL extension, exact and approximate (HNSW/IVFFlat) vector search plus relational data | Candidate if multi-machine shared transactional DB needed; server/admin cost |
| [Chroma](https://github.com/chroma-core/chroma) | Local or server search store, document/metadata oriented | Already familiar through agentmemory; alternate evaluation only |
| [Qdrant](https://github.com/qdrant/qdrant) | Dedicated vector search database with filtered retrieval and server deployment | Useful when retrieval service/filters/scale justify another component |
| [Weaviate](https://github.com/weaviate/weaviate) | Objects, vectors, structured filters and hybrid retrieval; NPC-memory example | Heavier service candidate, not required to adopt four memory categories |
| [FAISS](https://github.com/facebookresearch/faiss) | Dense vector similarity and clustering library, not transactional DB | Useful index algorithm benchmark/embedded primitive; needs separate metadata/persistence |
SurrealDB is selected as the design backend, not yet benchmarked. Compare only if needed with the same fixed records, embedding version/dimension, query set, scope filters, top-k, exact ground truth and index refresh. Report p50/p95 latency, recall, CPU/RAM, disk, indexing time, deletion/updates and query/token cost. Distinguish an in-process extension/library from a network database and an authoritative record store. Do not activate PMB's separate SQLite/LanceDB runtime; preserve canonical IDs when testing a justified alternative.

## 2. PMB / Agentmemory alternatives (persistent agent memory)
| Candidate | Idea to evaluate | Guardrail |
|---|---|---|
| [PMB](https://github.com/oleksiijko/pmb) | Local SQLite canonical memory, hybrid retrieval, MCP, rebuildable vector index | Selected component reference, not the canonical datastore or full runtime |
| [agentmemory fork](https://github.com/NoranBits/agentmemory) | Category-based CRUD, metadata, dedup and JSON export, Chroma/PostgreSQL adapters | Reference patterns, no duplicate DB |
| [Mem0](https://github.com/mem0ai/mem0) | Multi-level/user/session/agent memory layer | Evaluate scoping and consolidation; model/API dependencies and operating cost need verification |
| [Letta](https://github.com/letta-ai/letta) / [MemGPT paper](https://arxiv.org/abs/2310.08560) | Stateful agents, memory tiers/context management | Use memory tier idea rather than full agent server; context limit does not expand |
| [Graphiti](https://github.com/getzep/graphiti) | Time-aware knowledge graph with provenance | Useful for fact validity and revision history; graph/LLM resolution may add resources; do not treat as drop-in local PMB |
| [MCP reference memory server](https://github.com/modelcontextprotocol/servers/tree/main/src/memory) | Simple entity/relation/observation graph over MCP, reference implementation | Demonstrates minimal tool contract; file-based persistence not assumed appropriate for multi-writer large store |
| [A-MEM](https://arxiv.org/abs/2502.12110) · [repository](https://github.com/agiresearch/A-mem) | Linked memory notes, contextual metadata and updating relationships as new evidence arrives | Use selective linking/checkpoint and version rules; never rewrite proven records or permissions automatically |
Reuse audited PMB components where they fit Raven's own Memory Engine before adding services. The memory tool, database engine, retrieval strategy, agent runtime and cognitive memory class are distinct.

## 3. NPC-memory / CoALA alternatives (cognitive concepts)
| Primary reference | Principle | Incorporation |
|---|---|---|
| [CoALA](https://arxiv.org/abs/2309.02427v3) | Modular memory, action space, decision cycles; cost-sensitive reasoning direction | Chosen conceptual base for agent unit |
| [npc-memory fork](https://github.com/NoranBits/npc-memory) | Working, episodic, semantic, procedural memory illustrated in notebooks | Four categories, plus canonical operational records; no automatic instruction rewriting |
| [MemGPT](https://arxiv.org/abs/2310.08560) | Manage limited active context via memory tiers | Load selectively, compact handoff; avoid entire transcript |
| [Reflexion](https://arxiv.org/abs/2303.11366) | Capture feedback-derived trial lessons for later attempts | Verified concise episodic lessons, not costly reflection every cycle |
| [Generative Agents](https://arxiv.org/abs/2304.03442) | Experience, reflection and retrieval for planning | NPC behavior inspiration; for software agents only keep verified useful observations and scope |
| [Voyager](https://arxiv.org/abs/2305.16291) | Reusable learned code-skill library | Skill candidates and tested promotion; no autonomous controlling-rule changes |
| [LLMCompiler](https://arxiv.org/abs/2312.04511) | Planner, ready-task dispatcher, executor / dependency-aware orchestration | Reuse task graph readiness and non-overlapping work, bounded concurrency |
Soar/production-system analogy in CoALA: deterministic rule checks first, escalate only real impasse. All are principles, not copied entire systems. No published benchmark establishes Raven cost improvement.

## 4. Graph / RAG alternatives
| Candidate | Useful principle | Guardrail |
|---|---|---|
| [SQLite FTS5](https://sqlite.org/fts5.html) | Exact terms and BM25 ranking | Prefer current native index; no unneeded duplicate FTS |
| [GraphRAG](https://github.com/microsoft/graphrag) | Relationship-grounded retrieval, aggregated graph summaries | Avoid costly global model indexing for source corpus; deterministic typed edges first |
| [LightRAG](https://github.com/HKUDS/LightRAG) | Graph-enhanced retrieval pipeline | Compare selective graph expansion; verify indexing/model costs |
| [HippoRAG](https://arxiv.org/abs/2405.14831) | Associative multi-hop retrieval | Evidence-backed graph navigation, bounded depth; don't infer facts from graph proximity |
| [Graphiti](https://github.com/getzep/graphiti) | Temporal graph provenance | Separate actual source revision/time, explicit invalidation |
| [LlamaIndex](https://github.com/run-llama/llama_index) / [Haystack](https://github.com/deepset-ai/haystack) | Modular extraction/retrieval/routing and pipeline interfaces | Reference component contracts only; not both installed |
| [RAG original research](https://arxiv.org/abs/2005.11401) | Retrieve external evidence before generation | Same workflow across exact, lexical, vector, hierarchy and graph. Not a database |
Raven preferred: structured source/official docs, exact and lexical first, semantic and graph added only when useful, filter current authorized version before ranking.

## 5. Builder and execution alternatives
| Component | Candidate / reference | Design use |
|---|---|---|
| Syntax/source | [Tree-sitter](https://github.com/tree-sitter/tree-sitter), [Universal Ctags](https://github.com/universal-ctags/ctags), language/compiler AST/LSP adapters | Syntax boundary, symbols/refs; language semantic resolution not implied by syntax parser |
| Web acquisition | [Crawl4AI](https://github.com/unclecode/crawl4ai), [Trafilatura](https://github.com/adbar/trafilatura), [Scrapy](https://github.com/scrapy/scrapy) | HTTP/Markdown first, optional HTML text extraction or deep crawl on allowed official docs; no anti-bot evasion |
| Loop and state | [agentloop fork](https://github.com/NoranBits/agentloop), [LangGraph](https://github.com/langchain-ai/langgraph), [Temporal](https://github.com/temporalio/temporal) | Task state/checkpoint/step/resume; deterministic minimal loop first; no additional framework unless measured need |
| Formats | Markdown, JSON/JSONL, HTML with static content, transactional local DB | See [format decision](../Knowledge-Builder/Memory-Formats-and-Categories.md) |
ElizaOS and RSS are deferred. The private architecture does not install or activate any above product. No requirement to integrate alternatives in parallel.

## Priority recommendation
1. Raven Memory Engine with SurrealDB as the sole selected canonical design store; reuse audited PMB components, CoALA decision cycle, NPC-memory categories, and exact/source/graph hierarchy from the builder.
2. Test minimal single worker, source spans and knowledge import/readback before additional board/agent levels.
3. Potential fallback to sqlite-vec if an embedded one-store solution makes sense, or PostgreSQL/pgvector if shared multi-device structured concurrency is actually required.
4. Only evaluate a dedicated vector service or additional graph engine when retrieval quality, scope/filter, API, latency/throughput or scale evidence proves the simpler route insufficient. Keep the same IDs and record contract.
5. The builder itself should eventually classify capabilities and choose adapters from these evaluated patterns. No model call for a deterministic check. No candidate adoption solely because GitHub README advertises a feature, nor because another project's benchmark is favorable.

## Local database engines (extensible reference list)
[AI memory and multimodel database engines](Database-Engine-Catalog.md) — PGlite, SurrealDB, HelixDB, LatticeDB, LadybugDB, ArcadeDB and other candidates; licenses, local execution and risks. Reference, not an installation or fork list.
