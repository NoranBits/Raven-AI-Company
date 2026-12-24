# 10 · Pszeudokód-builder
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A legalsó tudásépítő, a szintaxisból jelentést készít.

## Felelősség
Először rögzített snapshot, fájl és szimbólum szerinti szintaktikai bontás (pl. Tree-sitter vagy nyelvi parser). A logikai blokk pszeudokódja megtartja a sorrendet, feltételeket, minden ágat, ciklust, korai kilépést, hibaállapotot, mellékhatást és forráshelyet. Nem generál futtatható játék-kódot.

## Bemenet és kimenet
- Bemenet: Forrás snapshot, blokkok, nyelv, parser, pontos span
- Kimenet: Strukturált pseudocode record + evidence + status
- Eszköz / jogosultság: Forrásolvasható worker, parser; LLM csak a szemantikai magyarázathoz

## Kapcsolatok
- ← Bejövő [Agent / worker unit](agent.md): **forrásfeltárás** — Kijelölt builder worker
- Kimenő → [Fájl-, mappa- és projektbuilder](rollup.md): **pszeudokód → summary** — Bottom-up gyermekrekordokból
- ← Bejövő [Hibrid RAG / gráf / keresés](retrieval.md): **forráshivatkozás** — Ha találat nem elég, célzott source check

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Forrás snapshot, blokkok, nyelv, parser, pontos span) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Strukturált pseudocode record + evidence + status) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Példa: beolvassa a súlyt; ha hiányzik az adat, jelzi vagy fallbacket használ; a tényleges kód szerint követi a feltételeket. Nem talál ki Raven-formulát.

## Failure handling
- Kockázat: Elveszik egy ciklus vagy mellékhatás; dinamikus hívás nem feloldható.
- Kivédés: Ágankénti forrásellenőrzés, parser/semantic külön, UNKNOWN a nem igazolt kapcsolat.
- OPEN / missing evidence: A parser-adapterek, teljes forráslefedettség és minőségi küszöb mérendő.

## Kapcsolódó források
- [Knowledge-Builder/Builder-Prompt.md](../../Knowledge-Builder/Builder-Prompt.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)
