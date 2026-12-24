# 08 · Futtató gépek és platformok
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A számítógép futtató csomópont, nem szervezeti rang.

## Felelősség
Laptop és asztali PC ugyanabban a task- és memóriarendszerben, ellenőrzött capability registry alapján. A közös gép nem jelent automatikus hozzáférést. Copilot és Codex tervezett kód-szerepek, Ludus Editor-szakértő; tényleges hozzáférést ellenőrizni kell.

## Bemenet és kimenet
- Bemenet: Actor, eszköz, revision, tool- és kredit-állapot
- Kimenet: Lease, ellenőrzött futtatási út, eszköznapló
- Eszköz / jogosultság: Csak az adott taskhoz engedélyezett helyi eszköz; nincs megosztott élő SQLite másolás

## Kapcsolatok
- Kimenő → [Agent / worker unit](agent.md): **futtatási képesség** — Csak ellenőrzött platform és session

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Actor, eszköz, revision, tool- és kredit-állapot) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Lease, ellenőrzött futtatási út, eszköznapló) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Az asztali PC-n lehetne UE-s runtime vizsgálat, laptopon dokumentáció és forrástérkép. Offline gép ága szünetel, nem fut ugyanaz kétszer.

## Failure handling
- Kockázat: Gép offline, eltérő checkout, párhuzamos Editor vagy build.
- Kivédés: Verify revision és capability; egy vezérlő; checkpoint és csak igazolt helyettesítés.
- OPEN / missing evidence: A tényleges gépek közötti IPC, eszközök, terhelés és jogosultság nincs tesztelve.

## Kapcsolódó források
- [Organization/Board-and-Workshop.md](../../Organization/Board-and-Workshop.md)
- [Organization/contracts/Control-Plane.md](../../Organization/contracts/Control-Plane.md)
