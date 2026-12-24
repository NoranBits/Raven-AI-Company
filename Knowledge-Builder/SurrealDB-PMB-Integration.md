# PMB × SurrealDB — Raven helyi memória-adapter

**Állapot: elfogadott integrációs irány, tervezési szerződés.** A tulajdonos kéri a PMB agentmemória-logikájának és a SurrealDB többmodelles adatbázismotorjának összeillesztését. A tulajdonos a SurrealDB-t választotta az önálló Raven Memory Engine elsődleges helyi hibrid adatbázisának. PGlite és PMB eredeti SQLite + LanceDB kutatási alternatívák, nem kötelező implementációk. A választás nem igazolt futási teljesítmény. Nem bizonyított sebességelőny, nem végrehajtott migráció, nem működő adapter.

## 0. Új tulajdonosi pontosítás: egy saját Raven Memory Engine

A cél nem a teljes PMB portolása két párhuzamos rendszerként. Saját Python csomag (`raven_memory`, munkanév), amelynek nyilvános belső interfészeit a Raven szabja meg. A PMB-ből kizárólag érdemi, auditált, kompatibilis újrafelhasználható algoritmusok, komponensek vagy csomagok kerülnek be; a SurrealDB motor és Python SDK kész függőség, nem saját újraírás. A lentebb leírt PMB factory-refaktor út **alternatív referencia**, nem kötelező. Az új Raven csomagban a PMB viselkedéséhez igazított saját policy, port, context builder és adapter a fő út. Egy kanonikus adatbázis per projekt. A forkok külön referenciák; nem importáljuk az egész PMB runtime-ot vagy dashboardot, ha nincs szükség rá. Közvetlenül átvett kódot még nem azonosítottunk és nem másoltunk; package-ek pontos verziója csak audit után rögzül.

### Komponens- és licencátláthatóság (kötelező)

| Forrás / szerep | Licencállapot | Használati mód |
|---|---|---|
| Saját Raven Memory Engine policy, adapter, IR, queue, context builder, schema | Tulajdonosi licenc még nincs kiválasztva | Saját fejlesztés, saját jog, szerződést nem örökíti automatikusan a dependency licence. |
| PMB forrás `0254fa12b6c0` | [Apache-2.0](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/LICENSE) | Reuse csak tételes forrás- és licencellenőrzéssel; eredeti copyright/notices, licencszöveg, módosítás jelzése és releváns NOTICE marad; tranzitív dependency és modell licenc külön. |
| SurrealDB motor `1b73f91bc12f` | [BSL-1.1 + konkrét Additional Use Grant](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE) | Elkülönült kész dependency, megmarad a teljes eredeti licenc; külső adatbázis-szolgáltatás korlátozása. Az SDK/embedded engine ténylegesen választott artifactjának licence és verziója külön ellenőrzendő. |
| Python SDK, embeddingmodellek, parser/runtime könyvtárak | Nincs kiválasztott vagy telepített verzió | Pontos artifact + LICENSE + tranzitív értékelés szükséges. |

Az átvétel módja külön osztály: `REFERENCE_ONLY` (ötlet/forrás megismerése), `DEPENDENCY` (külön package, lockfile), `VENDORED_COPY` (forrás átvétele), `MODIFIED_DERIVATIVE`, `OWN_IMPLEMENTATION`. Egy konkrét átvett fájlt ne jelöljünk saját eredeti kódként. Minden átvételnél: upstream repo + commit/package version + path/symbol + hatályos licence + copyright/NOTICE + módosítások + destination + terjesztési helyzet. Fájlban SPDX-License-Identifier és SPDX-FileCopyrightText ha alkalmazható, gyökérben `THIRD_PARTY_NOTICES.md`, `LICENSES/`, komponens-származási jegyzék, release előtt teljes tranzitív SBOM (SPDX vagy CycloneDX), és automatikus licenckapu kézi ellenőrzéssel. BSL engine-re nem kerülhet a Raven saját licence; a BSL pontos grant és verzió megmarad. Egy modulba foglalás nem írja felül a licencfeltételeket. Nem jogi engedélyező automata; ismeretlen vagy összeférhetetlen licenc esetén STOP.

A jelenlegi [komponens-nyilvántartás](Memory-Component-Provenance.json) **referenciajegyzék**, nem teljes telepített SBOM. Források: [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0.html), [SurrealDB licenc FAQ](https://surrealdb.com/license), [SPDX fájllicencek](https://spdx.dev/learn/handling-license-info/), [Raven licenckapu](../Architecture/License-Tier-and-Gate.md).

## 1. Felelősség: három réteg, egyetlen igazság

```mermaid
flowchart TD
  A[Raven CEO / Workshop / Worker] -->|scoped remember / prepare / recall| M[Memory Engine - PMB policy]
  P[Pseudo Atlas / Crawl4AI] -->|typed source records + evidence| M
  M --> W[Local controller - bounded queue / version checks]
  W --> S[StorageAdapter]
  S --> D[(SurrealDB / persistent SurrealKV)]
  S -. selectable alternative .-> F[(PGlite OR PMB SQLite + LanceDB)]
  D -->|exact / text / vector / graph| S
  M --> C[Context Builder - token budget / evidence packet]
  C --> A
```

- **Raven Control Core:** engedélyezett scope, feladat, agent-azonosító, tokenkeret, sorba állítás, lease, konfliktus és elfogadás. Helyi program, nem LLM.
- **PMB-alapú Memory Engine:** record/remember, prepare, recall, memória kategóriák, érvényességi idő, tanulságok, állapot, RRF és context builder. A PMB szabályai csak akkor maradnak változatlanok, ha megfelelnek Raven szerződésének. A forrásból levezetett kódrekord nem olvasztható össze szemantikus hasonlóság alapján.
- **SurrealDB-adapter:** egy kanonikus adattár, benne rekord, verzió, gráfkapcsolat, outbox, státusz és újraépíthető FTS/vektorindex. A rekordok, indexek és gráfélek ugyanarra a verzióazonosítóra mutatnak.
- **Pseudo Atlas:** determinisztikus kódszerkezet JSON-IR, forrásmap, függőségek; a crawler külön dokumentációs rekordokat ad. Nem térképezünk újra mindent minden kérdésnél.
- **Egy háttér aktív projektenként.** Nem kötelező egymás mellett SQLite, LanceDB, SurrealDB és PGlite. Ne legyen dual-write, kettős igazság vagy párhuzamos BSL motor.

## 2. A meglévő PMB valós bekötési pontjai — átvételi / alternatív port referencia

PMB pin: [0254fa12b6c0](https://github.com/NoranBits/pmb/tree/0254fa12b6c0918649743cebd7d1e629bcdf86f9). Forrás ellenőrizve, a jelenlegi implementáció nem általános tárolóport:

| Forrás / osztály | Jelenlegi szerep | Helyettesítési feladat |
|---|---|---|
| [engine/base.py:97–127](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/base.py#L97-L127) | EventStore, HybridSearch, GraphStore konkrét példányok | Backend factory és explicit storage port. |
| [events.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/events.py) | Eseményrekordok és SQLite | Verziózott rekordok, kulcsok, tranzakciók, teljes read/write paritás. |
| [engine/write.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/write.py) | remember, record_fact, keyed_fact, history, negation, semantic dedup | Kódrekordokra exact identity/version; history/supersession külön, általános dedup nem érintheti őket. |
| [search.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/search.py) | LanceDB index, text/vector, embeddingmodell, rank | Adapter candidate lists: exact, lexical, vector; az embedding provider külön marad. |
| [engine/graph.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/graph.py) | Entitás és gráf | Natív typed edges, scope és evidence. |
| [engine/embed.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/embed.py) | Tartós aszinkron embedding queue és rebuild | Atomi outbox + idempotens worker; hibagát, model ID/dim, restart. |
| [engine/recall.py](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/src/pmb/core/engine/recall.py) | Hibrid recall és rangsor | Megőrzi query semantic/policy; új tárolóból összeállítja a találatokat. |

Nem elegendő a LanceDB lecserélése: teljes háttércsere esetén minden közvetlen SQLite SQL-t, graph, queue, backup, stats, dashboard és maintenance hívást auditálni kell. Ha a teljes PMB-t portolnánk, az új portot egyetlen adapterhatáron kellene átvezetni. A saját modul fő útján csak a választott algoritmust/viselkedést kell ellenőrizni, nem az összes PMB tárolóhívást átírni. A PMB fork `structured-code-memory` ága helper + négy lokális teszt; még nem integrált.

## 3. Backendfüggetlen adatszerződés

```text
StorageAdapter:
  capabilities() -> engine_version, sdk_version, graph, fts, vector, transactions, persistence
  commit_record(scope, logical_id, version_id, expected_version, record, edges, request_id) -> receipt
  get_record(scope, version_id) -> record | MISSING | DENIED
  search_exact(scope, query, revision, limit) -> ranked_ids
  search_lexical(scope, query, revision, limit) -> ranked_ids
  search_vector(scope, embedding, model_id, revision, limit) -> ranked_ids
  traverse(scope, ids, edge_types, depth, limit) -> evidence_edges
  claim_outbox(worker, lease, limit) -> work
  complete_index(request_id, version_id, model_id, index_status)
  export_snapshot(scope) -> canonical_manifest
  verify_snapshot(manifest) -> verification
```

Ez interfészváz, nem Pythonban kész futó API. Minden kérés explicit project/workspace, agent/capability, authorized scope, revision és budget/run_id értéket kap; a port nem fogad delegált generikus, korlátlan SurrealQL szöveget. A controller ellenőrzi a jogosultságot.

Javasolt SurrealDB táblák/collectionök (logikai modell): `record_version` (immutable), `record_head` (current pointer), `evidence` (forrás), `relation` (typed graph edge), `embedding` (model/dim/hash/version), `outbox`, `write_request`, `task_state`, `lease`, `budget_ledger`. Egyedi verziókulcs: project + logical ID + source revision + content hash. Egyedi request_id. RecordHead conditional update; nem feltétel nélküli overwrite. Natív DB-key nem helyettesíti a kanonikus identitást.

## 4. Mentés és várakozás (tokenmentes helyi művelet)

1. Pseudo Atlas elkészíti a szabályalapú JSON-t és forrásmapet. Worker leadja a mentését a controllernek, kap request_id-t.
2. Sor per ütköző resource/version; független feladatok közben folytatódhatnak. Egy helyi adatbázis-tulajdonos folyamat kezelje a write queue-t, nem minden agent nyitja ugyanazt a könyvtárat.
3. Ellenőrzés: owner/delegált scope, lease, expected_version, canonical identity, evidence. Stale -> konfliktus és friss rekord ref, a felelős CEO kap jelzést. Új AI-kör csak tényleges döntési szükség esetén.
4. Egy tranzakció: immutable verzió, head pointer, typed edges + tartós outbox. Success után mentési nyugta. Az embedding számítása nem történik hosszú tranzakció alatt.
5. Helyi embedding worker újrahasználható content hash + model fingerprint alapján számol, indexeli és `READY`-re állítja a verziót. Hiba esetén `PENDING/FAILED`, exact/lexical továbbra is használható; stale/hibás vektor kizárva. A queue eseményjelzést ad, nem LLM-poll.
6. Source revision változásakor csak érintett blokk/fájl és függőségi roll-up frissül. Az előző verzió nem tűnik el némán.

## 5. Keresés, példa és tokenkeret

Példa: „Mi módosítja a karakter gyorsulását, ha nehéz páncél van rajta?” A controller átadja az engedélyezett projektet, feladat scope-ot, revíziót és célkeretet. Exact/path/symbol találatok, lexical FTS, helyi query embedding + vector, majd typed dependency graph a bizonyított kapcsolatokig. Szűrés a találati ágon belül és újra materializálás előtt. RRF a rangsorolt listák összefésülésére; biztos forrás és kötelező függőségi rekord nem esik ki csak a vektor rank miatt. Dedup kizárólag azonos rekordverzió szerint. A Context Builder előbb csak cél, feltétel, művelet, forrás ID-t és kapcsolódó bizonyítékot ad, további mezőket kérésre. Hiány/konfliktus/stale explicit, nem találgatás. Embedding számítás, DB query és helyi rangsor nem LLM-token, az összeállított prompt és modellválasz igen. Token- és időkorlát külön.

## 6. Helyi futás és pontos verzió

SurrealDB motor rögzített fork: [NoranBits/surrealdb @ 1b73f91bc12f](https://github.com/NoranBits/surrealdb/tree/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619), licencszöveg: [LICENSE](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE). Forrásreferencia, nem telepítés. A jelenlegi dokumentáció Python SDK 3.0.0 beágyazott engine 4.0-t ír; a forrásfork LICENSE SurrealDB 3.0-t jelöl. Nem szabad az SDK 4.0 képességeit automatikusan a rögzített forráscommitnak tulajdonítani. Kiválasztott engine+SDK verzió és pontos licenc külön capability check.

A [Python embedded SDK](https://surrealdb.com/docs/reference/python/concepts/embedded-databases) dokumentált helyi lemezüzemmódja SurrealKV; egy alkalmazási folyamat tulajdonában, ellenőrzött lokális IPC vagy belső Python hívás. Embedded session teljes hozzáférésű, a Raven adapter enforce-olja agent scope-ot. Az SDK embedded módban nem ad külön live-query, client-side transaction, native SDK export/import API-t; tranzakcióhoz egy batch vagy egy lekérdezésbe kötött SurrealQL utasítások, eseményhez saját outbox, exporthoz saját ellenőrzött rekordexport kell. Ne függjön a canonikus verziózás kizárólag SurrealKV opcionális history funkciójától. Dokumentált [hibrid FTS/vector RRF](https://surrealdb.com/docs/learn/data-models/vector-search/hybrid-search), natív gráf; engine pinre újra ellenőrizendő. Nem Surreal Cloud, nem SurrealDS, nem külső Agent Memory szolgáltatás. BSL használati kapu terjesztés előtt; semmilyen privát Raven adatot nem küldünk a public forkba.

## 7. Implementációs kapu, sorrend és elfogadás

- Audit: a kiválasztott PMB-funkciók, fájl-/csomagszintű licenc és tesztek; a teljes port csak alternatíva; az adatbázis-driver/engine pontos verziója és licenc.
- Saját Memory Engine interfész és kiválasztott memória policy: exact code_memory identity, verzió, scope és context builder. Opcionális eredeti PMB háttérhez kompatibilitási adapter, csak ha szükséges.
- SurrealDB adapter ugyanahhoz a porthoz, schema + migration + exact/FTS/vector/graph + outbox. Elkülönített, generált fixture; nem élő projektadat.
- Egyazon fixture mérés mindkét háttéren: rekord/él visszaolvasás, exact/path, negáció/ellentétes kódrekord külön marad, scope leakage 0, budget limit, idempotens retry/duplicate 0, régi verzió elfogadás nélkül nem írható felül, párhuzamos request queue, embedding crash/restart és index rebuild, tartós restart, export+restore, mért latency/RAM/disk/indexfogyasztás. Retrieval recall/evidence completeness és token input mennyiség.
- Csak teljes parity/teszt és tulajdonosi jóváhagyás után aktív háttércsere; egyedi export, visszaolvasás manifest, rollback az eredeti sértetlen példányra. Nincs automatikus adatmigráció és nincs tesztelt sebességígéret.

Kapcsolódó: [Record Contract](Record-Contract.md), [PMB Backend Adapter](PMB-Backend-Adapter.md), [database catalog](../Architecture/Database-Engine-Catalog.md), [Temporal Memory](Temporal-Agent-Memory-Pattern.md), [Reference pins](../References/README.md).


[Copilot megvalósítási és mérési szerződés](../Architecture/Implementation-Runbook.md).
