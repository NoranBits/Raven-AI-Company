# 13 · Kanonikus memória / PMB
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Egy közös tudástár, kategorizált és szűrt nézetekkel.

## Felelősség
Working: aktuális cél/állapot. Episodic: bizonyított tapasztalat. Semantic: kódjelentés, dokumentáció és tény. Procedural: jóváhagyott eljárás/skill. Operatív: task, budget, lease, döntés és esemény. PMB helyi SQLite + vektorindex jelölt; csak akkor külön kanonikus DB, ha a szükséges struktúra nem fér el.

## Bemenet és kimenet
- Bemenet: Validált tudás, rekordtípus, evidence, scope, revision
- Kimenet: Tartós rekord, index állapot, hivatkozás
- Eszköz / jogosultság: Minden unit szűrt memórianézet; írás csak jogosult rekordtípusra; modell nem tanulja át a súlyait

## Kapcsolatok
- ← Bejövő [Fájl-, mappa- és projektbuilder](rollup.md): **validált rekord** — Fa, pszeudokód, gráfélek és forrás
- Kimenő → [Hibrid RAG / gráf / keresés](retrieval.md): **index / recall** — Exact, lexical, vector, graph, tree
- ← Bejövő [Workshop / közös gerinc](workshop.md): **állapot / eredmény** — Közös kanonikus gerinc, kétirányú
- ← Bejövő [Bizonyíték, QA és pilot](proof.md): **tanulság / tény** — Bizonyított eredmény, procedural csak jóváhagyva
- Kimenő → [Szervezeti builder](structure.md): **role / skill rekord** — Az agent/board builder a meglévő bevált szerződésekre épít
- ← Bejövő [Adapter builder / bekötés](adapter.md): **validált import** — Engedélyezett, idempotens adapter
- Kimenő → [Vektorindex / alternatív adatbázis](vector.md): **rekord + embedding** — Egy canonical ID; rebuildelhető derivált index

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Validált tudás, rekordtípus, evidence, scope, revision) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Tartós rekord, index állapot, hivatkozás) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Egy hibás retarget próbából mentjük, mi nem működött, milyen revízión és milyen bizonyítékkal. A bevált eljárás csak ellenőrzés és jóváhagyás után válik skillé.

## Failure handling
- Kockázat: Duplikált, elavult vagy nem bizonyított emlék; ügyféladat kiszivárgása.
- Kivédés: Egy ID, verzió, dedup/invalidálás, jogosultság és provenance. Forrás külön a következtetéstől.
- OPEN / missing evidence: PMB MCP-kapcsolat és séma fit nincs igazolva; NPC-memory csak minta, nem telepítendő külön szolgáltatás.

## Kapcsolódó források
- [Knowledge-Builder/Memory-Formats-and-Categories.md](../../Knowledge-Builder/Memory-Formats-and-Categories.md)
- [Knowledge-Builder/Memory-Fork-Comparison.md](../../Knowledge-Builder/Memory-Fork-Comparison.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)


## PMB–SurrealDB integration
[Adapter contract](../../Knowledge-Builder/SurrealDB-PMB-Integration.md): PMB memory policy retained; SurrealDB candidate local backend; other backends selectable, never duplicate canonical truth. Design only.
