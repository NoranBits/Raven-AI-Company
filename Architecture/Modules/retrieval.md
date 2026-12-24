# 14 · Hibrid RAG / gráf / keresés
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A kérdéshez kiválasztja a legkisebb megfelelő kontextust.

## Felelősség
Pontos névhez exact symbol/path; hibaszöveghez BM25; fogalomhoz vector; függőséghez graph; nagy téma esetén hierarchia. Szűrés scope+revision előtt, rangsor/dedup közös ID alapján. GraphRAG-szerű bejárás opcionális; RAG nem önálló adatbázis.

## Bemenet és kimenet
- Bemenet: Kérdés, projekt, revision, scope, context cap
- Kimenet: Kis evidence packet + hivatkozás + unknown
- Eszköz / jogosultság: Kijelölt retrieval worker vagy memóriaadapter; board csak a szűrt kivonatot kapja

## Kapcsolatok
- ← Bejövő [Döntési ciklus / CoALA](runtime.md): **célzott recall** — Csak ha információhiány indokolja
- ← Bejövő [Kanonikus memória / PMB](memory.md): **index / recall** — Exact, lexical, vector, graph, tree
- Kimenő → [Workshop / közös gerinc](workshop.md): **evidence packet** — Csak a scope szerinti kompakt tudás
- Kimenő → [Pszeudokód-builder](pseudo.md): **forráshivatkozás** — Ha találat nem elég, célzott source check
- ← Bejövő [Vektorindex / alternatív adatbázis](vector.md): **közeli rekord ID** — Jelentésalapú keresés, scope és aktuális verzió

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Kérdés, projekt, revision, scope, context cap) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Kis evidence packet + hivatkozás + unknown) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
„Mi hat a forduló animációra?” Előbb releváns mappaösszegzés és szemantikus keresés, majd pontos szimbólum és igazolt gráfélek. Csak a találati rekordokat adja át, nem a teljes projektet.

## Failure handling
- Kockázat: Hasonló vektor hamis bizonyítékot ad; minden kereső fut és drága.
- Kivédés: Exact prioritás, version gate, fokozatos bővítés, top-k limit, no-progress stop.
- OPEN / missing evidence: Az azonos fixture top-k pontosság, latencia, token és RAM összevetése még szükséges.

## Kapcsolódó források
- [Knowledge-Builder/Acquisition-and-RAG.md](../../Knowledge-Builder/Acquisition-and-RAG.md)
- [Knowledge-Builder/Question-Trees.md](../../Knowledge-Builder/Question-Trees.md)
- [Knowledge-Builder/01-Hibrid-memoria-es-RAG.pdf](../../Knowledge-Builder/01-Hibrid-memoria-es-RAG.pdf)
