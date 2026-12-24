# Modulhatárok felülvizsgálata — Raven AI Company

2026-12-24. Tulajdonosi kérés: nézzük újra a teljes architektúrát, mielőtt külön repókra bontjuk. Összevetett forrásállapot: f95ed6095263b5ee1c38fa48d259af322b612e69. A revízió 51 MD/JSON szöveges állományát megnyitottuk, a 17 architekturális modul felelősségeit, input/output kapcsolatait és fő szerződéseit egyeztettük. Az 5 PDF és HTML vizuális, korábbi projekció, nem külön kanonikus terv; nem futó implementáció. Nincs új repo/fork, telepítés, dispatch vagy futtatás. **Javaslat, tulajdonosi döntés előtt nincs szétköltöztetés.**

## Döntés: moduláris, nem elosztott monolit

A 17 komponens nem 17 repo vagy 17 folyamat. Előbb tiszta csomaghatárok, stabil sémák, önálló teszt, opcionális adapterek. Futtatás lehet ugyanabban a helyi folyamatban vagy ellenőrzött IPC-vel. Ezzel a teljes rendszer szerkezete eleve megépíthető, anélkül hogy minden hívás hálózati vagy AI-hívás lenne.

```mermaid
flowchart TD
  O[Human owner] --> C[Raven AI Company / Control Core]
  C --> K[Linguistic Pseudocode & Knowledge Builder]
  C --> M[Memory & Retrieval Core]
  K -->|versioned records + typed relations| M
  M -->|scoped evidence packet| C
  M -.->|targeted source gap| K
  K --> A[Parser / docs adapters incl. Crawl4AI]
  C --> T[Agent/tool/device adapters]
  M --> D[Storage adapter: PGlite target; other candidates]
  S[Shared contracts - versioned] --- C
  S --- K
  S --- M
```

## Javasolt tulajdonjogok és modulok

| Határ | Feladat | Melyik meglévő architektúramodul? | Git-döntés |
|---|---|---|---|
| Raven AI Company / control core | Rekurzív owner, board, CEO, workshop, worker; goal/task DAG; CoALA ciklus; determinisztikus keret/lease/queue; policy, capability/device/agent adapters, QA/evidence gates | 01–09, 15–16 | Marad a fő repóban. A szerepek egyetlen konfigurálható runtime sablon példányai, nem külön motorok vagy repók. |
| Linguistic Pseudocode Builder / Knowledge pipeline | Snapshot → inventory → syntax tree → block pseudocode → symbol/file/folder/project rollup → dependency graph → documentation binding. Nyelvi adapterek, verziókövetés, lefedettség, checkpoint, export. | 10–12, a 16 adapter forrás-oldali része | Egy új saját, privát repo lehet a megfelelő első önálló komponens. A pszeudo és folder builder külön package/stage, de azonos coverage/ID/invalidation contract; ne szakítsuk külön repókra. Crawl4AI referencia/adapter, nem önálló kötelező researcher repo. |
| Memory & Retrieval | Canonical record API, exact/lexical/vector/graph/hierarchy, versioned facts, scope, provenance, context budget, verified import and readback; storage adapters | 13–14, 17, a 16 storage-oldala | Egy külön package elsőként. Csak akkor külön repo, ha az API függetlenül használható és tesztelt. Nem kell RAG és vektorindex külön repó; nem kell agentenként önálló fizikai adatbázis. |
| Shared contracts | Project + scope + immutable version, logical ID, parent/relationship IDs, task/result/evidence, permission, budget/usage; schema version, compatibility suite | Record-Contract, Task-and-Memory, Control-Plane, Builder-Operating-Contract | Egy közös, verziózott contract package / JSON schemas. Egy tulajdonos, nem három kézzel másolt schema. Egyelőre marad Raven gyökérben, verziózott export/fixture a builderhez. |

## Miért nem választanám szét a korábban javasolt öt repóra?

- Pszeudokód és rollup azonos fájlhierarchia és coverage-nyilvántartás két fázisa. Külön szolgáltatásoknál nőne a szinkron, az elavult összefoglalók és a duplikált rekordok kockázata.
- Documentation Researcher egy acquisition adapter a builderhez. Verzió és manifest alapján indul; a crawler nem kap automatikus döntési jogot, a külső tartalom adat. Belső csomag, külön választható eszköz.
- RAG visszakeresési algoritmus, nem külön adatbázis. A vektor és lexikai/gráf index a kanonikus memory részéhez tartozó keresési út, nem saját truth.
- A keretkiosztás, lock és feladatállapot ugyanabban az authority/transition journalban kell hogy atomikusan érvényesüljön. Az agentek, boardok csak konfigurációk. A modellek nem írhatják felül a kontrollt.
- A builder önálló kipróbálásánál saját lokális workspace DB megengedett: ideiglenes job/cache vagy a saját standalone projektjének canonical source knowledge. Ravenbe bekötve ugyanaz a rekord/API/ID, ellenőrzött import; az aktív Raven-memória egyetlen kanonikus igazság. Ne tárolja ugyanazt a tényt több írható store-ban. Később újraépíthető index vagy olvasási cache nem új igazságforrás.

## Tiszta integrációs határ

Builder bemenet: project_id, approved source root/ref, immutable snapshot+hashes, scope, exclusion, language adapters, token/CPU/time cap, checkpoint. Kimenet: schema version, inventory coverage, immutable typed records, parent/graph edges, source evidence/unknown, docs refs, change/invalidation set, usage/report. Nem igényel konkrét DB-t: writer/export adapter. Standalone local database optional.
Memory bemenet: validated packet, expected version, auth scope, idempotency ID; kimenet: durable event/record receipt, actual index readiness, query result with source ID and status. Current PGlite + optional pgvector/AGE/BM25/live plugin kandidátus; SurrealDB/HelixDB/LatticeDB más motorjelöltek, nem mind egyszerre. Az azonosító nem a vector-hasonlóság. 
Control core bemenet: jóváhagyott cél, task DAG, célzott context packet, registrált képesség; kimenet: bounded task and evidence, queue/lease, usage and result, explicit blocker. Konfliktusnál várakozás, nem folyamatos AI-poll.

## Megvalósítási és dokumentációs következmény

Építsük meg a teljes modulszerkezetet, szerződéseket és adapter entrypointokat egyben; a képességek fokozatosan aktiválhatók, de semmi nem engedélyezett pusztán egy architekturális diagram miatt. Első különálló fejleszthető komponens a builder (forrásrekord és összegzés). Integrációs tesztek ellenőrizzék cross-repo schema compatibility, immutable IDs, branch/revision consistency, same-record conflict, stale detection, idempotent replay, cache/index readback, coverage, measured retrieval, queue and budget constraints. A fő repo a teljes end-to-end contract és architektúra gazdája. A jelenlegi offline HTML régi snapshot; csak új, tudatos release-kor generáljuk újra.

A régebbi dokumentumokban PMB SQLite/LanceDB a kiindulás; legfrissebb owner target PGlite, további engine kutatás nyitott. Ezeket történeti döntéseknek kell olvasni, nem két párhuzamos kötelező tárolóként. A felülvizsgálat nem választ másik motort, nem vált submodule pint és nem költöztet fájlt.

**Források:** [Builder operating contract](Builder-Operating-Contract.md), [architecture modules](README.md), [control plane](../Organization/contracts/Control-Plane.md), [task/memory contract](../Organization/contracts/Task-and-Memory.md), [record contract](../Knowledge-Builder/Record-Contract.md), [hierarchical builder](../Knowledge-Builder/README.md), [engine catalog](Database-Engine-Catalog.md).
