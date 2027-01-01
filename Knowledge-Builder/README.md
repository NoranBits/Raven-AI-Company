# Hierarchical Hybrid Knowledge Builder (HHKB) – v0.1
**Design contract. Project-, engine-, programming-language- and storage-vendor-agnostic interfaces. Pseudo Atlas has isolated tested converters; complete Knowledge Builder and Memory Engine integration are not running.**

Goal: turn an existing project into a versioned, human-readable map of HOW it works. Keep the traversable folder/file/symbol/block hierarchy and precise source references. Every executable branch or loop receives descriptive pseudocode; every containing level has a short summary. Build bottom-up understanding after top-down discovery. Use one canonical knowledge record with multiple search representations.

## 1. Discover the scope (top down)
- Confirm project identity, exact snapshot/revision, access boundary, allowable file types and processing budget.
- Enumerate paths deterministically, honoring exclusions. Distinguish source, configuration/data, documentation, tests, generated output, dependencies, binary assets, and unsupported formats. Do not index secrets, private logs, external dependencies or binary/generated content by default.
- Record every discovered eligible path under its parent directory and file hash. Mark excluded, unsupported, or blocked explicitly; don't claim missing files are understood.
- Choose parser/extractor per language or format, not a single parser for everything. The builder owns orchestration; each adapter identifies structural sections (functions/types/classes/handlers/queries), references and source spans. For unsupported files, use a clearly labeled document-level summary or skip for manual review.

## 2. Split and interpret (bottom up)
Divide files by *meaningful* structural boundaries, not fixed character counts. Keep nested relationships and stable path/symbol IDs. Context includes signature and neighboring references when needed. For each function, method or executable block:
- Purpose, preconditions, inputs, outputs, side effects, state touched, calls, dependencies.
- Structured natural-language pseudocode, preserving sequence, condition and every alternative, loop initialization/iteration/termination, early exits, error handling, recursion, asynchronous/concurrent behavior, and exceptional states when present.
- Do not invent intent or replace source with a plausible description. Preserve literals/thresholds relevant to behavior, units, validation and the ordering of effects. Describe only what the source supports.
- Link every description to exact file, symbol, source range, content hash and revision. If dynamic resolution/runtime binding cannot be seen, mark UNKNOWN or HYPOTHESIS and state the needed diagnostic.
The model is not a compiler. Use deterministic parsing and reference extraction first; use AI for semantic explanation and ambiguous relationships. Bounded chunk size and small nonduplicative overlap where needed; never forward all code to a model for each block.

## 3. Lift summaries into the full hierarchy
At each level summarize *only verified child records*:
- Block → function/symbol: purpose, state, side effects, behavior and cross-references.
- Symbol → file: responsibility, public entry points, dependencies, data flow, relevant configuration/tests and link to each symbol.
- File → folder: contents grouped by responsibility, interfaces, incoming/outgoing relations, dependencies with other folders and exceptional files.
- Folder → parent folder: combine child responsibilities and link to child summaries rather than copy all content.
- Root: system map, major workflows, entry points, infrastructure/deployment assumptions (when documented), subsystem dependencies, weak/unknown areas. Preserve coverage counts and unresolved relationships.
The physical tree and logical relationship graph are complementary. A folder hierarchy is not automatically a runtime-call graph. Keep cyclic code dependencies as factual graph edges; do not make cyclical task queues.

## 4. Canonical records and hybrid retrieval
One authoritative record store holds stable IDs, hierarchy, source refs, records, revision, statuses and evidence. Derived/rebuildable indexes point to these IDs, not independent truth copies.
- Exact path/symbol: find known entity, signature, filename, config key, IDs. Deterministic.
- Lexical (e.g. BM25/FTS): literal text and technical terms. Especially useful for exact errors and rare identifiers.
- Dense vector: semantic matching of pseudocode, summaries and short validated lessons. Use local embeddings when practical; index only authorized content. This is retrieval, not model training.
- Graph: walk evidence-backed calls/reads/writes/depends-on and physical parent/child relations. Limit depth/hops and node count.
- Hierarchical navigation: start from root/folder summary where the query is broad; expand only relevant branches.
- Ranking: exact identifiers and current revision/access are hard filters/priority. Merge lexical and dense ranked lists (e.g. reciprocal rank fusion), deduplicate by canonical ID, expand a few graph neighbors and optionally rerank a small candidate set. Do not let a similar vector override a conflicting exact symbol or stale revision.
Return a compact context packet: matching summaries, selected pseudocode, evidence links, relevant graph edges, unknowns, and which authoritative source to inspect next.

## 5. Persist & update
Store canonical metadata locally (relational/document store or equivalent); an optional separate graph engine is unnecessary for the pilot if adjacency relations can be queried. Keep derived vector, lexical and symbol indexes rebuildable. Preserve authorized human-readable exports/versioned summaries. Each record has stable ID, kind, parent ID, language/format, path/symbol/span, source hash/revision, extractor/model version, status, purpose, pseudocode, relationships, provenance and timestamps. Do not store API keys or raw private data.
On a new snapshot compare hashes; rebuild changed/deleted/moved records, invalidate relevant parent summaries and affected graph neighbors, preserve unaffected records, track outdated status until reverified. A model-generated explanation is a derived representation, not replacement code. Record incremental checkpoints so interrupted scans resume at the next unfinished record, not from scratch.

## 6. Raven Memory Engine (selected local backend: SurrealDB)
[Current integration design](SurrealDB-PMB-Integration.md): one canonical project-local SurrealDB datastore with Raven's own record/version, graph and retrieval policy. [PMB upstream](https://github.com/oleksiijko/pmb) provides reference algorithms and reusable components, not an automatically installed parallel memory system. PGlite and PMB SQLite/LanceDB remain alternatives only. Verify engine/SDK license, exact identity, scope, persistence, hybrid retrieval and performance before claiming runtime readiness. See [memory reference comparison](Memory-Fork-Comparison.md).

## 7. Validation before scale
A tiny, owner-supplied sample (one folder, a few files, at least one branch, loop and inter-file dependency) is enough. Here no actual project/source is supplied. Therefore all example concepts are hypothetical; no run exists.
- Inventory: eligible files have record or explicit reason; every record links to exact source.
- Behavior: human/model comparison of pseudocode vs source; branch alternatives, loop exit, errors and side effects accounted for; no unsupported certainty.
- Hierarchy: every child reaches root; all summary links resolvable; cross-folder graph edges have evidence.
- Retrieval: same small fixture queries for exact symbol, natural-language behavior, dependency and broad folder purpose; compare exact-only, lexical-only, vector-only and hybrid top results. Measure top-k relevance/coverage, current-reference accuracy, latency and retrieved tokens. Do not assert hybrid improvement without comparison.
- Incremental: change/deletion invalidates only affected paths and ancestor/neighbor summaries, preserves untouched records; stale data marked; duplicate builds idempotent.
- Resource limits: per stage owner-defined scope, model-call and time budget, stop with partial coverage instead of silently consuming all credits. Incremental pilot first, then one subsystem, then project. No uncontrolled recursive agent spawning.

See [Builder-Prompt.md](Builder-Prompt.md) for a copy-ready design-stage prompt.

## 8. Version-aware documentation layer
Detect the actual language, toolchain, dependency/engine versions from manifests, config or observed runtime. Connect each relevant pseudocode and knowledge node to matching primary documentation via exact URL/anchor, version and a short paraphrase of semantics. Preserve the difference between source behavior, documented expected behavior and runtime evidence. See [Documentation-Binding.md](Documentation-Binding.md). No blanket import of full manuals.

## 9. Question trees
[Question-Trees.md](Question-Trees.md) defines a reusable understanding question tree at each hierarchy level, and a goal-driven investigation tree that expands only where evidence is missing. Store concise answers, provenance, scope, question status and version; bound expansion and stop at sufficient evidence or a blocker. Reuse answered questions if their source revision remains valid. No private reasoning traces or automatic execution.

## 10. Acquisition adapters and RAG
[Acquisition-and-RAG.md](Acquisition-and-RAG.md) compares local-first acquisition (including Crawl4AI), PMB memory, exact/lexical/vector/graph/hierarchy index methods and evidence-bound RAG. Candidate implementations are optional; avoid redundant stores and measure resource use on the pilot.

## 11. Builder experiment and visual rules
[Builder-Experiment.md](Builder-Experiment.md) records selected pinned Crawl4AI source observations and the future builder's structured record export/validation/import contract. The two illustrative PDF guides are [Hybrid memory and RAG](Hybrid-Memory-and-RAG.pdf) and [Crawler and builder integration](Crawler-and-Builder-Integration.pdf). No complete upstream pseudocode or real database import has been produced.

## 12. Canonical memory categories and interchange formats
[Memory-Formats-and-Categories.md](Memory-Formats-and-Categories.md) assigns Markdown, validated structured JSON/JSONL, transactional records and HTML views to distinct information types. SurrealDB is the selected storage design with PMB-inspired memory policy and hybrid retrieval; no redundant independent truth. The [Expert-memory ingestion protocol v1](Record-Contract.md#expert-memory-ingestion-protocol-v1) is the canonical policy for scoped expert candidates and review.

## 13. Deterministic JSON intermediate representation
[Linguistic converter](Deterministic-Linguistic-Converter.md) — language-specific parser and unified structured JSON IR; Raven owns hierarchical summaries, optional vector indexing and documentation coordination; local Python/C++/TypeScript/TSX converter and separate dictionary/controller implemented and tested in isolation; full memory integration remains open.


## PMB–SurrealDB integration
[Concrete storage and hybrid retrieval contract](SurrealDB-PMB-Integration.md) — PMB-inspired memory policy and unified local SurrealDB backend; alternatives retained, implementation and measurements pending.
