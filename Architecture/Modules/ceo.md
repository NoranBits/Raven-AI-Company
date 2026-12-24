# 03 · CEO / helyi koordinátor
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Önálló munkacsomaggá alakítja az elvárt eredményt.

## Felelősség
Minden helyi CEO célt kap, összeállítja a függőségi sorrendet és a részfeladat-promptokat. A worker is lehet egy új beágyazott egység vezetője. A szülő ellenőrzi és csak a számára szükséges összegzést kapja.

## Bemenet és kimenet
- Bemenet: Cél, task contract, keret, bizonyíték
- Kimenet: Részfeladatok, függőségek, elfogadási tesztek
- Eszköz / jogosultság: Feladatosztás, memórianézet, státusz; végrehajtó eszközök csak külön mandátummal

## Kapcsolatok
- ← Bejövő [Stratégiai és szakmai board](boards.md): **prioritás, fókusz** — Szakmai határ → helyi feladat; vissza: összegzés
- Kimenő → [Workshop / közös gerinc](workshop.md): **task contract** — Kiosztás, állapot, evidence; vissza: státusz
- ← Bejövő [Szervezeti builder](structure.md): **szerződés** — Szűk szerep és feladat; az egységek száma konfigurálható
- ← Bejövő [Bizonyíték, QA és pilot](proof.md): **elfogadás / blocker** — Összegzés és hivatkozás

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Cél, task contract, keret, bizonyíték) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Részfeladatok, függőségek, elfogadási tesztek) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
A CEO külön read-only kódvizsgálatot, Editor-asset ellenőrzést és bizonyíték-összesítést tervez; csak engedélyezett ágat indít.

## Failure handling
- Kockázat: Ugyanazt a feladatot több worker kapja; várakozás.
- Kivédés: Egyedi task ID, egy író, függőségi sor, lease, ellenőrzött visszaadás.
- OPEN / missing evidence: A tényleges Copilot/Codex/Ludus rendelkezésre állás nincs igazolva.

## Kapcsolódó források
- [Organization/prompts/01-CEO-Bootstrap.md](../../Organization/prompts/01-CEO-Bootstrap.md)
- [Organization/contracts/Control-Plane.md](../../Organization/contracts/Control-Plane.md)
