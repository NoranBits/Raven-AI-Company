# Adatbázismotorok és AI-memória — kutatási katalógus

2026-12-24. **Referencia és kutatás**, nem telepítési lista. Nincs új fork, függőség, telepítés, fizetős szolgáltatás vagy futtatási engedély. A tulajdonos PMB–SurrealDB integrációs irányt kér; SurrealDB az elsőként vizsgálandó többmodelles háttér, PGlite megmarad PostgreSQL-kompatibilis alternatívának. [Integrációs szerződés](../Knowledge-Builder/SurrealDB-PMB-Integration.md). Tényleges háttércsere még nincs. A Raven saját jogosultsági, forrás-, rekordazonossági, agent- és költségszabályai maradnak az irányítás forrásai.

[← Architektúra](README.md) · [Vektorindex](Modules/vector.md) · [Hibrid RAG](Modules/retrieval.md) · [PMB adapter](../Knowledge-Builder/PMB-Backend-Adapter.md) · [Párhuzamosság](../Knowledge-Builder/Local-Concurrency-Options.md)

## Többmodelles / gráf + vektor + szöveges motorok

| Motor (GitHub) | Fő képesség / helyi futás | Licenc | Raven szempont |
|---|---|---|---|
| [SurrealDB](https://github.com/surrealdb/surrealdb) | Rust; strukturált és dokumentumrekordok, natív gráf, HNSW és FTS, tranzakció, Python embedded, opcionális verziózott SurrealKV | BSL 1.1; forráskövethető, nem OSI-open source | Sok összekötő réteget kiválthat; egy datastore egy folyamat; embedded Python owner-session teljes hozzáférés, nincs live-query, külön kliens tranzakció API vagy export/import API; adapternek kell szűrnie. Kész Agent Memory külön fizetős/szerveres termék, nem cél. |
| [HelixDB](https://github.com/HelixDB/helix-db) | Rust, tranzakciós property graph; natív vektor és BM25; gráffal előszűrt vektorkeresés; beágyazott vagy lokális szerver; Python SDK | Apache-2.0 | Különösen érdekes AI-memóriához. Ellenőrizendő: pinned release embedded API, helyi perzisztencia, tranzakciók, egyedi kulcs, per-file lease, scope, indexfrissülés és crash-recovery. |
| [LatticeDB](https://github.com/jeffhajewski/latticedb) | Beágyazott, egyfájlos property graph, vector, BM25, Python/TS/Go, ACID, tartós stream és changefeed | MIT | Érdekes rekurzív Workshop-eseményekhez és tudásgráfhoz. Korai projekt: release/ABI, backup/restore, integritás, explicit rekordazonosság, writer locking, indexek és streaming terhelés ellenőrizendő. |
| [LadybugDB](https://github.com/LadybugDB/ladybug) | Beágyazott oszlopos gráf; Cypher, vector, FTS; többmagos analitikus lekérdezés; Python és más kliens | MIT | Jó forrásfüggőség-gráfhoz. Kuzu-utód; óvatosan a többszálú írással: [#678](https://github.com/LadybugDB/ladybug/issues/678), [multi-writer discussion](https://github.com/LadybugDB/ladybug/discussions/308) — verziófüggő, nem igazolt a mi környezetünkben. |
| [ArcadeDB](https://github.com/ArcadeData/arcadedb) | Java/JVM, gráf, dokumentum, kulcs-érték, vektor, teljes szöveg, time-series; tranzakció; SQL/Cypher; Java embedded vagy szerver | Apache-2.0 | Sokoldalú és lazább licenc. Python-centrikus PMB mellé JVM vagy helyi IPC szükséges; meg kell nézni memóriaigényt és a vezérlőt. |
| [CozoDB](https://github.com/cozodb/cozo) | Datalog, tranzakciós relációs-gráf-vektor, HNSW/FTS, Python embedded | MPL-2.0 | Rekurzív relációkhoz hasznos elv. GitHub utolsó push 2024-12-04, összevetéskor régebbi release; fenntartás, Python wheel és változatkompatibilitás kockázata. |
| [Kuzu](https://github.com/kuzudb/kuzu) | Beágyazott Cypher, vektor/FTS, ACID, analitikus gráf | MIT | Upstream archiválva 2025-10-10; kutatási referencia, ne válasszuk aktív utód felmérése nélkül. |

## További korábban vizsgált motorok és indexek

| Referencia | Szerep / megjegyzés |
|---|---|
| [PGlite](https://github.com/electric-sql/pglite) + [pgvector](https://github.com/pgvector/pgvector) | Helyi beágyazott PostgreSQL; jelenlegi cél, egy alapkapcsolat és írósor. Gráfhoz adjacencia/rekurzív lekérdezés. PMB Python adapter szükséges. |
| [PostgreSQL](https://github.com/postgres/postgres) + pgvector | Több kapcsolat/multi-processz és sorok tranzakciós kezelése; helyi szerverfolyamat is lehet, nem kell publikus hálózat. |
| [SQLite](https://sqlite.org/wal.html) + [LanceDB](https://github.com/lancedb/lancedb) | PMB meglévő tároló + újraépíthető vektorindex; SQLite WAL soros író; LanceDB táblánkénti tranzakció, nem közös többtáblás state ledger. |
| [Turso](https://github.com/tursodatabase/turso), [libSQL](https://github.com/tursodatabase/libsql), [rqlite](https://github.com/rqlite/rqlite) | SQLite-kompatibilis/elosztott variációk; Turso natív vektor és változáskövetés, kísérleti MVCC ellenőrzendő; libSQL/rqlite hálózati fókusz. |
| [sqlite-vec](https://github.com/asg017/sqlite-vec), [SQLite Vector](https://github.com/sqliteai/sqlite-vector) | Beágyazott vektoros bővítmények; külön gráfséma és jogosultsági réteg kell. |
| [SpacetimeDB](https://github.com/clockworklabs/SpacetimeDB) | Reaktív állapot és értesítési minta, külön szerver; vizsgált write-lock, nem natív többíró-s közös tábla bizonyíték. |
| [Firebird](https://github.com/FirebirdSQL/firebird), [DuckDB](https://github.com/duckdb/duckdb), [RocksDB](https://github.com/facebook/rocksdb) | Firebird helyi tranzakciós adatbázis, DuckDB analitika, RocksDB kulcs-érték. Nem teljes hibrid AI-kutatótár önmagukban. |
| [Chroma](https://github.com/chroma-core/chroma), [Qdrant](https://github.com/qdrant/qdrant), [Weaviate](https://github.com/weaviate/weaviate), [FAISS](https://github.com/facebookresearch/faiss) | Kereső/index-specialisták; csak indokolt esetben, nem a teljes élő állapot helyettesítői. |

## Forrásbizonyíték / korlátok

- [SurrealDB forrásfa](https://github.com/surrealdb/surrealdb/tree/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619): main nightly 4.1.0; storage (kvs-surrealkv), index (idx), parser/planner, IAM, local/embedded engine, server/MCP modulok. [Python embedded dokumentáció](https://surrealdb.com/docs/reference/python/concepts/embedded-databases), [deployment](https://surrealdb.com/docs/operate/self-hosted/deployment-models), [license](https://github.com/surrealdb/surrealdb/blob/main/LICENSE). A licenc aktuális szövegében adatbázis-szolgáltatás korlátozás: saját helyi alkalmazás és módosítás/terjesztés alapvetően megengedett a feltételekkel, de kiadáskor a pontos verzió és felhasználói funkció szerinti jogi ellenőrzés szükséges. [Agent Memory](https://surrealdb.com/docs/agent-memory) külön termék, nem a szabadon beágyazható motor.
- [HelixDB adatbázis](https://www.helix-db.com/database) és [README](https://github.com/HelixDB/helix-db/blob/main/README.md).
- [LatticeDB durable streams](https://github.com/jeffhajewski/latticedb/blob/main/docs/14_durable_streams.md), [Python API](https://github.com/jeffhajewski/latticedb/tree/main/bindings/python).
- [Ladybug README](https://github.com/LadybugDB/ladybug/blob/main/README.md), [ArcadeDB embedded](https://arcadedb.com/embedded.html), [CozoDB](https://www.cozodb.org/).
- Repo metadata 2026-12-24: HelixDB, LadybugDB, LatticeDB, ArcadeDB nem archiváltak, az elmúlt két napban push történt, GitHub által jelzett Apache/MIT licencek. Ez nem stabilitási vagy teljesítménybizonyíték. CozoDB nem archivált, de régebbi aktivitás.

## Következő kutatás és döntési teszt

Elsőként HelixDB és LatticeDB — kifejezetten a gráf + vektor + szöveges keresés, kódverziók, események miatt. SurrealDB és ArcadeDB többmodelles ellenpont; PGlite a kiválasztott referencia. Mindenhol mérendő ugyanazon reprezentatív, *teljes architektúrába illő* munka: projekt/mappa/szimbólum rekordok, exact verzió és két ellentétes jelentésű pszeudokód, több logikai agent elkülönülő mentése, ugyanarra a rekordra verseny, tartós queue és helyreállás, scoped hibrid retrieval, CPU/RAM/disk, lekérdezési késleltetés, visszakeresett kontextus és tényleges modellezési tokenköltség. Egy kanonikus memória, opcionális újraépíthető indexek, nincs kettős igazság. Prioritás a helyi/offline, forráskövethető, módosítható, hosszú távon kiadható megoldás. Nincs szükség felesleges AI-hívásokra vagy új forkokra.

## PGlite bővítmények és SurrealDB-minta
A [PGlite hivatalos bővítménylistája](https://pglite.dev/extensions/) külön csomagban pgvector, Apache AGE (Cypher gráf), pg_textsearch (BM25), valamint beépített live query plugint is felsorol. Ez lényegesen erősíti a kiválasztott PGlite irányt; nincs igazolt együttes futtatás vagy integráció. A Turso 0.8 [fejlesztői benchmarkja](https://turso.tech/blog/turso-0.8.0) a saját MVCC modelljét mutatja, nem Raven-mérés. [rqlite](https://rqlite.io/docs/features/) Raft-replikációt és HTTP-hozzáférést ad, nem lokális írás-skálázásra optimalizált. A [SurrealDB Agent Memory tervezési mintája](../Knowledge-Builder/Temporal-Agent-Memory-Pattern.md) elfogadott elvi referencia; motorválasztást nem dönt el.
