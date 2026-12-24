# 17 · Vektorindex / alternatív adatbázis
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Egy index elég, amíg a mérés mást nem mutat.

## Felelősség
A szöveg embedding vektorrá alakul; a kérdés ugyanolyan embeddingmodellből új vektort kap; közeli vektorok ID-jait kérjük vissza. Tulajdonosi cél: helyi PGlite, PostgreSQL-kompatibilis adatmodell és szabályozott írási sor. Elsődleges javasolt index a PGlite pgvector-bővítménye; a PMB LanceDB indexe opcionális tartalék. PostgreSQL+pgvector több gépes közös szerverhez; ChromaDB/Qdrant/Weaviate alternatívák, nem együtt futtatandó kötelező rétegek. Egy canonical ID és source revision, rebuildelhető index.

## Bemenet és kimenet
- Bemenet: Szöveg/pszeudokód, embeddingmodell-verzió, rekord ID
- Kimenet: Vector + rekord ID, ranking, késleltetés
- Eszköz / jogosultság: Embedding/index adapter; query a retrieval workertől, scope szűrés

## Kapcsolatok
- ← Bejövő [Adapter builder / bekötés](adapter.md): **index capability** — Opcionális indexváltás mért hiány esetén
- ← Bejövő [Kanonikus memória / PMB](memory.md): **rekord + embedding** — Egy canonical ID; rebuildelhető derivált index
- Kimenő → [Hibrid RAG / gráf / keresés](retrieval.md): **közeli rekord ID** — Jelentésalapú keresés, scope és aktuális verzió

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Szöveg/pszeudokód, embeddingmodell-verzió, rekord ID) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Vector + rekord ID, ranking, késleltetés) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Keresés: „gyorsulás miért változik páncéltól”. A szemantikus találat visszaadja a releváns rekord ID-ját. Az exact és gráf ellenőrzi az aktuális forrást; hasonlóság önmagában nem bizonyíték.

## Failure handling
- Kockázat: Eltérő embeddingdimenzió, a szerver késik, duplikált index, sérült metaadat.
- Kivédés: Egy modellverzió indexenként, scope és hash, pilot A/B, export és readback a váltás előtt.
- OPEN / missing evidence: Melyik gyorsabb a Raven-fixture-n? Nem mért. A PGlite a választott helyi cél; a pgvector-integráció, migráció, teljesítmény és kompatibilitás még nem igazolt.

## Kapcsolódó források
- [Knowledge-Builder/Memory-Fork-Comparison.md](../../Knowledge-Builder/Memory-Fork-Comparison.md)
- [Knowledge-Builder/Memory-Formats-and-Categories.md](../../Knowledge-Builder/Memory-Formats-and-Categories.md)
- [Knowledge-Builder/Acquisition-and-RAG.md](../../Knowledge-Builder/Acquisition-and-RAG.md)
