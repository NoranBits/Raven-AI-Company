# Temporal, source-traceable agent memory — SurrealDB Agent Memory design pattern

2026-12-24 — agreed design pattern, not integrated product or copied code. Motor choice is a separate decision. Own local Raven controller and builder own data, AI calls, rules and budget; no SurrealDB Cloud or Agent Memory service, paid install or model call.

[Architecture](../Architecture/README.md) · [Record contract](Record-Contract.md) · [Database candidates](../Architecture/Database-Engine-Catalog.md)

## Patterns to adopt and Raven-specific differences

- **Two knowledge streams, one canonical store:** source code, official documents, test evidence and approved rules are distinct categories; agent observation, conversation, result and lesson have separate provenance. Shared graph links them, but agent assertions cannot overwrite current source.
- **Record types:** entity / attribute / relation / action pattern; Raven extends it with structural file/folder/symbol/block, decision, rule, question, event, evidence, task and budget kinds. Queryable records, stable logical ID and immutable version ID; vector similarity is never equality.
- **Three time axes:** database transaction timestamp (when saved), observed_at (when learned), valid_from/valid_until (when valid). Code also requires project revision/commit/hash and branch; branches cannot be ordered by a single date. As-of within selected revision lineage, current query requires approved revision, no implicit latest.
- **Sources and trust:** source_kind, source_ref, span, hash, version, observed status, derived_from IDs, verification status, confidence (not evidence). Summaries reference children. Contradictions from new sources become conflict records, not automatic deletion. An explicitly approved new version in the same entity/scope/attribute receives SUPERSEDES edge; old record retained as history; distinct branches/scopes can hold separate claims.
- **Rules and facts separate:** verified user goals/permissions are control records; source code or website text is data. Only verified rule source, scope and approval count as instruction.
- **Layered recall:** deterministic project/scope/revision eligibility; exact match and required graph/hierarchy closure first; lexical/vector when helpful; preserve matching retrieval routes per version ID, dedup exactly; rank via version/evidence/quality and relevance, not just recency. Bounded result packet includes missing evidence and unresolved conflict.
- **Verifiable trace:** store query intent, relevant record/version IDs, ranks/search paths, sources, policy decision, status, budget/use and observed result. No private chain-of-thought. Do not store a full transcript repeatedly. Learning from successful/failed actions may propose improvements, never self-promote experience to rule without review.
- **Tokenkontroll:** deterministic structured ingestion (triples or typed records) avoids LLM inference whenever possible. Source parsing, hashes, exact scopes, queue, indexing and graph expansion use local code. Pseudocode explanation/ambiguous relation may need model, budgeted at builder stage; reuse unchanged hash and summary. No uncontrolled background reflection/consolidation or automatic cloud model calls.

## Builder flow (design)

1. Immutable source snapshot + manifest; inventory with explicit exclusions and unsupported formats.
2. Parse source into structural syntax blocks, enumerate symbols and dependencies, retain exact ranges/hashes.
3. Generate structured language pseudocode for each meaningful block; preserve sequence, branches, loops, side effects and errors.
4. Validate coverage and provenance; use the dedicated code-memory envelope from the PMB fork, no semantic dedup. Persist exact-version records through the controller and verify durable index state.
5. Roll up block → symbol → file → folder → system using links not duplication. Separate containment and typed cross-dependencies. Index own/parent scope and authorized graph traversal.
6. On changed digest, generate new version and invalidate impacted summaries/edges; keep old evidence and explicit status. If conflicting, queue for evidence/CEO decision. Do not edit source automatically.

**Example (hypothetical):** At revision A, a Jump function permits jumping only on ground. At revision B, its actual source adds a wall-run input case. Keep both code records, linked SUPERSEDES only on the same lineage, preserve source evidence. A worker reading revision B receives B and relevant dependencies; a historical question about A retrieves A. An agent's unsupported chat statement that B permits flying remains a conflicting, unverified observation and cannot overwrite B. No model call for checking IDs, selecting lineage, resolving existing accepted supersession or queue claim.

## Sources (behavioral patterns, not copied implementation)
- [Agent memory concepts and two knowledge streams](https://surrealdb.com/docs/agent-memory/welcome/what-is-surrealdb-agent-memory)
- [Technikai deep dive](https://surrealdb.com/agent-memory/deep-dive)
- [Provenance](https://surrealdb.com/docs/agent-memory/learn/mental-model/provenance-and-traceability)
- [Temporal validity](https://surrealdb.com/docs/agent-memory/memory-and-knowledge/reasoning/temporal-validity)
- [Glossary](https://surrealdb.com/docs/agent-memory/reference/glossary)
- [Accuracy promise](https://surrealdb.com/docs/agent-memory/welcome/accuracy-promise)
- [PGlite extension catalog](https://pglite.dev/extensions/) — native DB alternatives: pgvector, Apache AGE graph, pg_textsearch BM25, live query plugin. Extension combination/versions and resource use still to be validated.

No proprietary service source code acquired or copied. Upstream database source is separate from the commercial memory application. A future complete pseudocode pass is performed by our builder over approved sources, not a hand-made purported database recreation.
