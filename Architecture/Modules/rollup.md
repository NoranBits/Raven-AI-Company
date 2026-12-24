# 11 · Fájl-, mappa- és projektbuilder
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Összegzés az összegzésre, alulról fölfelé.

## Felelősség
A pszeudokód-builder rekordjai → függvényösszegzés → fájlösszegzés → egy mappába tartozó fájlok összesítése → szülőmappa → root. Minden szint megőrzi a gyerek ID-ket, forrásrefet és a lefedettséget. Külön kereszthivatkozás: fájl A hív/olvas/ír B-t más mappában. A fizikai fa nem azonos a függőségi gráffal.

## Bemenet és kimenet
- Bemenet: Validált gyermek rekordok, parent tree, távoli kapcsolatok
- Kimenet: Mappa-/rendszerösszefoglaló és típusos élek
- Eszköz / jogosultság: Builder worker csak saját snapshot, pontos forrás és szimbólumlekérdezés

## Kapcsolatok
- ← Bejövő [Pszeudokód-builder](pseudo.md): **pszeudokód → summary** — Bottom-up gyermekrekordokból
- Kimenő → [Dokumentációs builder / crawler](acquire.md): **verzió / doc igény** — Manifesztek és releváns dokumentáció
- ← Bejövő [Dokumentációs builder / crawler](acquire.md): **docs evidence** — Verziózott dokumentációs él; opcionális crawler
- Kimenő → [Kanonikus memória / PMB](memory.md): **validált rekord** — Fa, pszeudokód, gráfélek és forrás

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Validált gyermek rekordok, parent tree, távoli kapcsolatok) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Mappa-/rendszerösszefoglaló és típusos élek) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Kitalált példa: a Movement mappa összegzi a CMC állapotot, Animation az animációs inputot, köztük bizonyított FEEDS kapcsolat a konkrét szimbólumokon. Nem állítunk valódi Raven-wiringet.

## Failure handling
- Kockázat: Összegzés elveszti a bizonyítékot; törölt fájl még szerepel.
- Kivédés: Hash-diff, child ID/coverage, érintett parent és graph neighbor újraépítés; stale jelölés.
- OPEN / missing evidence: A teljes import és automatikus incremental refresh még nincs lefuttatva.

## Kapcsolódó források
- [Knowledge-Builder/README.md](../../Knowledge-Builder/README.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)
