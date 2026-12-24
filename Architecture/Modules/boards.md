# 02 · Stratégiai és szakmai board
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Összefogja a tulajdonosi és szakmai nézőpontokat.

## Felelősség
Stratégiai board: cél, prioritás, erőforrás. Szakmai board: függőségek, szakmai döntés, minőség. További owner- vagy board-egység ágyazható be ugyanazzal a szerkezettel; egyszerű feladatnál nem kell minden réteg.

## Bemenet és kimenet
- Bemenet: Cél, ellenőrzött összegzések, fennmaradó keret
- Kimenet: Kiosztott cél, határok, döntési rekord
- Eszköz / jogosultság: Közös memória szűrt nézete és koordináció; nem olvas újra minden fájlt

## Kapcsolatok
- ← Bejövő [Tulajdonos](owner.md): **cél, mandátum** — Kötelező cél és engedély; vissza: döntési pont
- Kimenő → [CEO / helyi koordinátor](ceo.md): **prioritás, fókusz** — Szakmai határ → helyi feladat; vissza: összegzés
- ← Bejövő [Szervezeti builder](structure.md): **új scope / board** — Opcionális visszatérés azonos szervezeti mintára
- ← Bejövő [Keret és eszközjog](budget.md): **foglalás** — Keret lefelé, igazolt maradék felfelé

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Cél, ellenőrzött összegzések, fennmaradó keret) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Kiosztott cél, határok, döntési rekord) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
A stratégiai board a működő mozgást priorizálja. A szakmai board az animációs, mozgási és multiplayer ellenőrzés közötti hatást egyezteti.

## Failure handling
- Kockázat: Minden apró döntés több modellt indít; ellentmondó eredmények.
- Kivédés: Csak valódi szakmai konfliktusnál board; bizonyíték, scope és keret nélkül STOP.
- OPEN / missing evidence: A pontos board-mélység és tagok szerepe a későbbi pilotban igazolandó.

## Kapcsolódó források
- [Organization/Board-and-Workshop.md](../../Organization/Board-and-Workshop.md)
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)
