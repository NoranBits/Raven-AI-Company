# Database engines and AI memory — research catalog

2026-12-24. **Research references, not an installation list.** No new dependency, installation, paid service or execution authorization. The owner selected SurrealDB as the primary design backend for the independent Raven Memory Engine, inspired by PMB. PGlite remains a PostgreSQL-compatible alternative. [Integration contract](../Knowledge-Builder/SurrealDB-PMB-Integration.md). No actual backend migration has occurred. Raven's own permission, source, record identity, agent and budget policies remain authoritative.

[← Architecture](README.md) · [Vector index](Modules/vector.md) · [Hybrid RAG](Modules/retrieval.md) · [PMB adapter](../Knowledge-Builder/PMB-Backend-Adapter.md) · [Concurrency](../Knowledge-Builder/Local-Concurrency-Options.md)

## Multimodel / graph + vector + text engines

| Engine (GitHub) | Core capability / local execution | License | Relevance to Raven |
|---|---|---|---|
| [SurrealDB](https://github.com/surrealdb/surrealdb) | Rust; structured and document records, native graph, HNSW and FTS, transactions, embedded Python, optional versioned SurrealKV | BSL 1.1; source-available, not OSI-open source | Can replace integration layers; one datastore per owner process; embedded Python owner session has full access, no live queries, separate client transaction API or export/import API; adapter must enforce scope. Separate Agent Memory product not in scope. |
| [HelixDB](https://github.com/HelixDB/helix-db) | Rust, transactional property graph; native vector and BM25; graph-prefiltered vector search; embedded or local server; Python SDK | Apache-2.0 | Interesting for AI memory. Verify pinned release embedded API, persistence, transactions, unique keys, per-file lease, scope, index freshness and crash recovery. |
| [LatticeDB](https://github.com/jeffhajewski/latticedb) | Embedded single-file property graph, vector, BM25, Python/TS/Go, ACID, durable stream and changefeed | MIT | Interesting for recursive Workshop events and knowledge graph. Early stage: verify release/ABI, backup/restore, integrity, exact record identity, writer locking, indexes and streaming load. |
| [LadybugDB](https://github.com/LadybugDB/ladybug) | Embedded columnar graph; Cypher, vector, FTS; multicore analytical queries; Python and other clients | MIT | Useful for source dependency graphs. Kuzu successor; caution concerning multithreaded writes: [#678](https://github.com/LadybugDB/ladybug/issues/678), [multi-writer discussion](https://github.com/LadybugDB/ladybug/discussions/308) — version-dependent, unverified in our environment. |
| [ArcadeDB](https://github.com/ArcadeData/arcadedb) | Java/JVM, graph, document, key-value, vector, full-text, time series; transactions; SQL/Cypher; embedded Java or server | Apache-2.0 | Versatile and permissively licensed. Python-centric PMB would need JVM/local IPC; evaluate memory usage and controller. |
| [CozoDB](https://github.com/cozodb/cozo) | Datalog, transactional relational-graph-vector, HNSW/FTS, embedded Python | MPL-2.0 | Useful recursive relation patterns. GitHub last pushed 2024-12-04 at review; maintenance, Python wheels, and version compatibility are risks. |
| [Kuzu](https://github.com/kuzudb/kuzu) | Embedded Cypher, vector/FTS, ACID, analytical graph | MIT | Upstream archived 2025-10-10; research reference, avoid selection without evaluating active successor. |

## Other previously examined engines and indexes

| Reference | Role / note |
|---|---|
| [PGlite](https://github.com/electric-sql/pglite) + [pgvector](https://github.com/pgvector/pgvector) | Local embedded PostgreSQL; historical preferred target, now alternative, one underlying connection and write queue. Graph via adjacency/recursive queries. Needs Python adapter. |
| [PostgreSQL](https://github.com/postgres/postgres) + pgvector | Multiple connections/processes and transactional row control; can run as local server process without public network. |
| [SQLite](https://sqlite.org/wal.html) + [LanceDB](https://github.com/lancedb/lancedb) | Original PMB durable store + rebuildable vector index; SQLite WAL serializes writers; LanceDB table-level transactions, not a shared multitable state ledger. |
| [Turso](https://github.com/tursodatabase/turso), [libSQL](https://github.com/tursodatabase/libsql), [rqlite](https://github.com/rqlite/rqlite) | SQLite-compatible/distributed variants; Turso native vector and change tracking, experimental MVCC needs validation; libSQL/rqlite network-oriented. |
| [sqlite-vec](https://github.com/asg017/sqlite-vec), [SQLite Vector](https://github.com/sqliteai/sqlite-vector) | Embedded vector extensions; require separate graph schema and permissions. |
| [SpacetimeDB](https://github.com/clockworklabs/SpacetimeDB) | Reactive state and notification pattern, separate server; observed write lock is not evidence of native concurrent writers in one table. |
| [Firebird](https://github.com/FirebirdSQL/firebird), [DuckDB](https://github.com/duckdb/duckdb), [RocksDB](https://github.com/facebook/rocksdb) | Firebird local transactional DB, DuckDB analytics, RocksDB key-value. None is a complete hybrid AI knowledge store alone. |
| [Chroma](https://github.com/chroma-core/chroma), [Qdrant](https://github.com/qdrant/qdrant), [Weaviate](https://github.com/weaviate/weaviate), [FAISS](https://github.com/facebookresearch/faiss) | Search/index specialists; use only when justified, not replacements for the entire live state. |

## Source evidence / limitations

- [SurrealDB source tree](https://github.com/surrealdb/surrealdb/tree/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619): examined main nightly 4.1.0; storage (kvs-surrealkv), index (idx), parser/planner, IAM, local/embedded engine, server/MCP modules. [Python embedded documentation](https://surrealdb.com/docs/reference/python/concepts/embedded-databases), [deployment](https://surrealdb.com/docs/operate/self-hosted/deployment-models), [license](https://github.com/surrealdb/surrealdb/blob/main/LICENSE). License restricts database service; local applications and modification/distribution are generally allowed under conditions, but exact artifact version and functionality must be reviewed before release. [Agent Memory](https://surrealdb.com/docs/agent-memory) is a separate product, not the embedded engine.
- [HelixDB database](https://www.helix-db.com/database) and [README](https://github.com/HelixDB/helix-db/blob/main/README.md).
- [LatticeDB durable streams](https://github.com/jeffhajewski/latticedb/blob/main/docs/14_durable_streams.md), [Python API](https://github.com/jeffhajewski/latticedb/tree/main/bindings/python).
- [Ladybug README](https://github.com/LadybugDB/ladybug/blob/main/README.md), [ArcadeDB embedded](https://arcadedb.com/embedded.html), [CozoDB](https://www.cozodb.org/).
- Repository metadata as of 2026-12-24: HelixDB, LadybugDB, LatticeDB, ArcadeDB not archived, pushes within the previous two days, Apache/MIT labels on GitHub. Not evidence of stability or performance. CozoDB not archived but older activity.

## Next evaluation and decision test

Earlier research shortlist was HelixDB and LatticeDB for graph + vector + text, code versions and events; SurrealDB and ArcadeDB were multimodel comparisons, PGlite the prior reference. The owner now selects SurrealDB as primary design. Evaluate the same representative end-state workload: project/folder/symbol records, exact version and opposite pseudocode, separate writes from multiple logical agents, conflicts on same record, durable queue and recovery, scoped hybrid retrieval, CPU/RAM/disk, query latency, retrieved context and actual model token costs. One canonical memory, optional rebuildable indexes, no competing truth. Prioritize local/offline, traceable, modifiable and distributable. Avoid unnecessary LLM calls or forks.

## PGlite extensions and SurrealDB pattern
The [official PGlite extension list](https://pglite.dev/extensions/) includes pgvector, Apache AGE (Cypher graph), pg_textsearch (BM25), and a built-in live query plugin. This strengthens PGlite as an alternative; joint runtime and integration remain unverified. Turso 0.8 [developer benchmark](https://turso.tech/blog/turso-0.8.0) demonstrates its MVCC model, not Raven measurements. [rqlite](https://rqlite.io/docs/features/) offers Raft replication and HTTP access, not optimized local write scaling. The [SurrealDB Agent Memory design pattern](../Knowledge-Builder/Temporal-Agent-Memory-Pattern.md) is an accepted conceptual reference, not a benchmark.
