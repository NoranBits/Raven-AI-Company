# Raven AI Company — Architekturális térkép

[↑ Fő README](../README.md) · [Docusaurus vizuális nézet](../Documentation/README.md)

Design-only snapshot. **Markdown is the AI-readable design contract; Docusaurus is the primary visual projection.** No deployment or authorization.

## 01 · Szervezeti hierarchia

- [01 Tulajdonos](Modules/owner.md) – A cél és a tényleges döntési jog forrása.
- [02 Stratégiai és szakmai board](Modules/boards.md) – Összefogja a tulajdonosi és szakmai nézőpontokat.
- [03 CEO / helyi koordinátor](Modules/ceo.md) – Önálló munkacsomaggá alakítja az elvárt eredményt.
- [04 Workshop / közös gerinc](Modules/workshop.md) – Egy közös munkatér, sok jogosultsági nézet.
- [05 Agent / worker unit](Modules/agent.md) – A legkisebb megismételhető AI-egység.

## 02 · Végrehajtás és kontroll

- [06 Döntési ciklus / CoALA](Modules/runtime.md) – A feladat ne legyen kontrollálatlan loop.
- [07 Keret és eszközjog](Modules/budget.md) – A keret öröklődik; nem sokszorozódik.
- [08 Futtató gépek és platformok](Modules/devices.md) – A számítógép futtató csomópont, nem szervezeti rang.
- [15 Bizonyíték, QA és pilot](Modules/proof.md) – Az eredményt visszaellenőrizzük, mielőtt tudássá válik.

## 03 · Builder-létra

- [09 Szervezeti builder](Modules/structure.md) – A teljes egységet sablonból építi fel.
- [10 Pszeudokód-builder](Modules/pseudo.md) – A legalsó tudásépítő, a szintaxisból jelentést készít.
- [11 Fájl-, mappa- és projektbuilder](Modules/rollup.md) – Összegzés az összegzésre, alulról fölfelé.
- [12 Dokumentációs builder / crawler](Modules/acquire.md) – Csak a releváns, verzióhelyes kézikönyvet kapcsolja.
- [16 Adapter builder / bekötés](Modules/adapter.md) – Az eszközök beépítésének ellenőrzött menete.

## 04 · Memória és visszakeresés

- [13 Kanonikus memória / PMB](Modules/memory.md) – Egy közös tudástár, kategorizált és szűrt nézetekkel.
- [14 Hibrid RAG / gráf / keresés](Modules/retrieval.md) – A kérdéshez kiválasztja a legkisebb megfelelő kontextust.
- [17 Vektorindex / alternatív adatbázis](Modules/vector.md) – Egy index elég, amíg a mérés mást nem mutat.

## Kapcsolati térkép

The full graph is represented by typed links in each module and the following edge list; all cross-links are navigable both ways.

| From | To | Relation | Meaning |
|---|---|---|---|
| [Tulajdonos](Modules/owner.md) | [Stratégiai és szakmai board](Modules/boards.md) | cél, mandátum | Kötelező cél és engedély; vissza: döntési pont |
| [Stratégiai és szakmai board](Modules/boards.md) | [CEO / helyi koordinátor](Modules/ceo.md) | prioritás, fókusz | Szakmai határ → helyi feladat; vissza: összegzés |
| [CEO / helyi koordinátor](Modules/ceo.md) | [Workshop / közös gerinc](Modules/workshop.md) | task contract | Kiosztás, állapot, evidence; vissza: státusz |
| [Workshop / közös gerinc](Modules/workshop.md) | [Agent / worker unit](Modules/agent.md) | feladat / eredmény | Szűrt rekord és bizonyíték; kétirányú |
| [Agent / worker unit](Modules/agent.md) | [Szervezeti builder](Modules/structure.md) | új al-egység | Opcionális rekurzió, ha a részfeladat indokolja |
| [Szervezeti builder](Modules/structure.md) | [Stratégiai és szakmai board](Modules/boards.md) | új scope / board | Opcionális visszatérés azonos szervezeti mintára |
| [Szervezeti builder](Modules/structure.md) | [CEO / helyi koordinátor](Modules/ceo.md) | szerződés | Szűk szerep és feladat; az egységek száma konfigurálható |
| [Tulajdonos](Modules/owner.md) | [Keret és eszközjog](Modules/budget.md) | véges keret | Teljes cap és hatáskör |
| [Keret és eszközjog](Modules/budget.md) | [Stratégiai és szakmai board](Modules/boards.md) | foglalás | Keret lefelé, igazolt maradék felfelé |
| [Keret és eszközjog](Modules/budget.md) | [Agent / worker unit](Modules/agent.md) | művelet előtt | Keret- és jogosultság gate; nem új kvóta |
| [Agent / worker unit](Modules/agent.md) | [Döntési ciklus / CoALA](Modules/runtime.md) | döntési ciklus | Action state, checkpoint, megállás |
| [Futtató gépek és platformok](Modules/devices.md) | [Agent / worker unit](Modules/agent.md) | futtatási képesség | Csak ellenőrzött platform és session |
| [Döntési ciklus / CoALA](Modules/runtime.md) | [Hibrid RAG / gráf / keresés](Modules/retrieval.md) | célzott recall | Csak ha információhiány indokolja |
| [Agent / worker unit](Modules/agent.md) | [Pszeudokód-builder](Modules/pseudo.md) | forrásfeltárás | Kijelölt builder worker |
| [Pszeudokód-builder](Modules/pseudo.md) | [Fájl-, mappa- és projektbuilder](Modules/rollup.md) | pszeudokód → summary | Bottom-up gyermekrekordokból |
| [Fájl-, mappa- és projektbuilder](Modules/rollup.md) | [Dokumentációs builder / crawler](Modules/acquire.md) | verzió / doc igény | Manifesztek és releváns dokumentáció |
| [Dokumentációs builder / crawler](Modules/acquire.md) | [Fájl-, mappa- és projektbuilder](Modules/rollup.md) | docs evidence | Verziózott dokumentációs él; opcionális crawler |
| [Fájl-, mappa- és projektbuilder](Modules/rollup.md) | [Kanonikus memória / PMB](Modules/memory.md) | validált rekord | Fa, pszeudokód, gráfélek és forrás |
| [Kanonikus memória / PMB](Modules/memory.md) | [Hibrid RAG / gráf / keresés](Modules/retrieval.md) | index / recall | Exact, lexical, vector, graph, tree |
| [Hibrid RAG / gráf / keresés](Modules/retrieval.md) | [Workshop / közös gerinc](Modules/workshop.md) | evidence packet | Csak a scope szerinti kompakt tudás |
| [Workshop / közös gerinc](Modules/workshop.md) | [Kanonikus memória / PMB](Modules/memory.md) | állapot / eredmény | Közös kanonikus gerinc, kétirányú |
| [Döntési ciklus / CoALA](Modules/runtime.md) | [Bizonyíték, QA és pilot](Modules/proof.md) | műveleti eredmény | Ellenőrizhető feedback és stop reason |
| [Bizonyíték, QA és pilot](Modules/proof.md) | [Kanonikus memória / PMB](Modules/memory.md) | tanulság / tény | Bizonyított eredmény, procedural csak jóváhagyva |
| [Bizonyíték, QA és pilot](Modules/proof.md) | [CEO / helyi koordinátor](Modules/ceo.md) | elfogadás / blocker | Összegzés és hivatkozás |
| [Hibrid RAG / gráf / keresés](Modules/retrieval.md) | [Pszeudokód-builder](Modules/pseudo.md) | forráshivatkozás | Ha találat nem elég, célzott source check |
| [Kanonikus memória / PMB](Modules/memory.md) | [Szervezeti builder](Modules/structure.md) | role / skill rekord | Az agent/board builder a meglévő bevált szerződésekre épít |
| [Bizonyíték, QA és pilot](Modules/proof.md) | [Keret és eszközjog](Modules/budget.md) | elszámolás | Igazolt fogyasztás, felszabadított maradék |
| [Szervezeti builder](Modules/structure.md) | [Adapter builder / bekötés](Modules/adapter.md) | capability szerződés | A builder megtervezi a bekötést és ellenőrzi az adaptert |
| [Adapter builder / bekötés](Modules/adapter.md) | [Kanonikus memória / PMB](Modules/memory.md) | validált import | Engedélyezett, idempotens adapter |
| [Adapter builder / bekötés](Modules/adapter.md) | [Vektorindex / alternatív adatbázis](Modules/vector.md) | index capability | Opcionális indexváltás mért hiány esetén |
| [Kanonikus memória / PMB](Modules/memory.md) | [Vektorindex / alternatív adatbázis](Modules/vector.md) | rekord + embedding | Egy canonical ID; rebuildelhető derivált index |
| [Vektorindex / alternatív adatbázis](Modules/vector.md) | [Hibrid RAG / gráf / keresés](Modules/retrieval.md) | közeli rekord ID | Jelentésalapú keresés, scope és aktuális verzió |
| [Adapter builder / bekötés](Modules/adapter.md) | [Dokumentációs builder / crawler](Modules/acquire.md) | docs adapter | Opcionális Crawl4AI HTTP alternatíva |

## Builder bootstrap
[Builder operating contract](Builder-Operating-Contract.md) · [session decisions](../DESIGN-HANDOFF.md)

## Kutatási alternatívák
[Alternatívák rétegenként](Research-Alternatives.md) — vektorindex, tartós agent-memory, CoALA/NPC-memory elvek, graph/RAG, forrásbuilder és futási ciklus. Nem telepítési lista; csak mért hiány esetén választunk másik komponenst.

## Historical offline source view (v2)
The HTML includes a static snapshot of all 48 MD/JSON sources and five PDFs from revision 07b9cbb34eeb794d183df00b84957813bdce053c. All 61 module source links enter internal document pages; original GitHub links remain optional. It can be opened locally without GitHub login. The MD/JSON files in the repository remain authoritative; regenerate the Docusaurus view on documentation changes, never edit captured text as separate truth. 939 internal anchors checked, script syntax checked; the original HTML mobile preview was not verified. The historical HTML is in Archive/Visual. No network service or publication.

## Helyi adatbázismotorok (bővíthető referencialista)
[AI-memória és többmodelles adatbázismotorok](Database-Engine-Catalog.md) — PGlite, SurrealDB, HelixDB, LatticeDB, LadybugDB, ArcadeDB és további jelöltek; licencek, helyi működés, kockázatok. Referencia, nem telepítési vagy fork lista.

[Időérzékeny agent-memória](../Knowledge-Builder/Temporal-Agent-Memory-Pattern.md) — forrás, verzió, bizonyíték, konfliktus, rétegezett visszakeresés.

## Modulhatárok felülvizsgálata
[Module Boundary Review](Module-Boundary-Review.md) — 17 logikai modul, három fő felelősségi terület, egyetlen közös szerződés. Javaslat, nincs új repó létrehozva.

## Licenc- és függőségellenőrző kapu
[AI-szerződés](License-Tier-and-Gate.md) · [Gépi policy JSON](License-Policy.json) · [Vizuális tierlista PDF](Raven-Licenc-Tierlista.pdf). Ellenőrzés külső komponens beépítése, módosítása és kiadása előtt; tervezési réteg, nem futó jogi automatizmus.
