# Időérzékeny, forráskövethető agent-memória – SurrealDB Agent Memory mintájára

2026-12-24 — elfogadott tervezési irány, nem integrált termék, nem kódmásolat. A motorválasztás külön döntés. A saját, helyi Raven vezérlő és builder birtokolja az adatokat, az AI-hívásokat, szabályokat és költségkeretet; nincs SurrealDB Cloud, Agent Memory szolgáltatás, fork, fizetős telepítés vagy modellhívás.

[Architektúra](../Architecture/README.md) · [Rekordszerződés](Record-Contract.md) · [Adatbázisjelöltek](../Architecture/Database-Engine-Catalog.md)

## Átveendő minták és saját eltérések

- **Két tudásfolyam, egy kanonikus tároló:** forráskód, hivatalos dokumentáció, tesztbizonyíték és jóváhagyott szabály külön kategóriában; agent megfigyelés, beszélgetés, eredmény és tanulság külön eredet. A kapcsolatok közös gráfon mennek, de egy agent állítása nem írhatja felül az aktuális forrást.
- **Rekordtípusok:** entity / attribute / relation / action elv; Raven kiegészíti strukturális fájl/mappa/szimbólum/blokk, döntés, szabály, kérdés, esemény, bizonyíték, feladat és keret típusokkal. Egy lekérdezhető rekord, stabil logical ID és immutable version ID; a vektor hasonlósága soha nem egyenlőség.
- **Három időfogalom:** database transaction timestamp (mikor történt mentés), observed_at (mikor ismertük meg az állítást), valid_from/valid_until (mikor érvényes). Kódnál külön project revision/commit/hash és branch, mert a branchek nem rendezhetők egyetlen dátum szerint. As-of query only within explicitly selected revision lineage, current query requires current approved revision, no implicit latest.
- **Forrás és bizalom:** source_kind, source_ref, span, hash, version, observed status, derived_from IDs, verification status, confidence (nem bizonyíték). Egy összefoglaló visszamutat a gyermekekre. Új forrásból tanult ellentmondás konfliktusrekord, nem automatikus törlés. Az explicit jóváhagyott, ugyanazon entitás/scope/attribútum új verziója SUPERSEDES élt kap, a régi megmarad történetként; eltérő branch/scope külön igazságállítás lehet.
- **Szabály és tény külön:** a felhasználó igazolt célja/jogosultsága vezérlőrekord; kódból és weboldalból származó szöveg csak adat. Utasításnak csak ellenőrzött szabályforrás, scope és jóváhagyás számít.
- **Rétegezett recall:** deterministic project/scope/revision eligibility; exact match and required graph/hierarchy closure first; lexical/vector when helpful; preserve matching retrieval routes per version ID, dedup exactly; rank via version/evidence/quality and relevance, not just recency. Bounded result packet includes missing evidence and unresolved conflict.
- **Ellenőrizhető nyom:** store query intent, relevant record/version IDs, ranks/search paths, sources, policy decision, status, budget/use and observed result. No private chain-of-thought. Do not store a full transcript repeatedly. Learning from successful/failed actions may propose improvements, never self-promote experience to rule without review.
- **Tokenkontroll:** deterministic structured ingestion (triples or typed records) avoids LLM inference whenever possible. Source parsing, hashes, exact scopes, queue, indexing and graph expansion use local code. Pseudocode explanation/ambiguous relation may need model, budgeted at builder stage; reuse unchanged hash and summary. No uncontrolled background reflection/consolidation or automatic cloud model calls.

## Builder-flow (terv)

1. Immutable source snapshot + manifest; inventory with explicit exclusions and unsupported formats.
2. Parse source into structural syntax blocks, enumerate symbols and dependencies, retain exact ranges/hashes.
3. Generate structured language pseudocode for each meaningful block; preserve sequence, branches, loops, side effects and errors.
4. Validate coverage and provenance; use the dedicated code-memory envelope from the PMB fork, no semantic dedup. Persist exact-version records through the controller and verify durable index state.
5. Roll up block → symbol → file → folder → system using links not duplication. Separate containment and typed cross-dependencies. Index own/parent scope and authorized graph traversal.
6. On changed digest, generate new version and invalidate impacted summaries/edges; keep old evidence and explicit status. If conflicting, queue for evidence/CEO decision. Do not edit source automatically.

**Example (hypothetical):** At revision A, a Jump function permits jumping only on ground. At revision B, its actual source adds a wall-run input case. Keep both code records, linked SUPERSEDES only on the same lineage, preserve source evidence. A worker reading revision B receives B and relevant dependencies; a historical question about A retrieves A. An agent's unsupported chat statement that B permits flying remains a conflicting, unverified observation and cannot overwrite B. No model call for checking IDs, selecting lineage, resolving existing accepted supersession or queue claim.

## Források (működési elvek, nem átvett implementáció)
- [Ügynökmemória fogalmak és két tudásfolyam](https://surrealdb.com/docs/agent-memory/welcome/what-is-surrealdb-agent-memory)
- [Technikai deep dive](https://surrealdb.com/agent-memory/deep-dive)
- [Provenance](https://surrealdb.com/docs/agent-memory/learn/mental-model/provenance-and-traceability)
- [Időbeli érvényesség](https://surrealdb.com/docs/agent-memory/memory-and-knowledge/reasoning/temporal-validity)
- [Glossary](https://surrealdb.com/docs/agent-memory/reference/glossary)
- [Accuracy promise](https://surrealdb.com/docs/agent-memory/welcome/accuracy-promise)
- [PGlite extension catalog](https://pglite.dev/extensions/) — native DB alternatives: pgvector, Apache AGE graph, pg_textsearch BM25, live query plugin. Extension combination/versions and resource use still to be validated.

No proprietary service source code acquired or copied. Upstream database source is separate from the commercial memory application. A future complete pseudocode pass is performed by our builder over approved sources, not a hand-made purported database recreation.
