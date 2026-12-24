# 01 · Tulajdonos
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A cél és a tényleges döntési jog forrása.

## Felelősség
Te megadod az elérendő eredményt és a keretet. Az Owner Agent a stratégiai boardban képvisel, de nem adhat magának új engedélyt.

## Bemenet és kimenet
- Bemenet: Cél, keret, jóváhagyási határok
- Kimenet: Tulajdonosi célrekord, prioritás
- Eszköz / jogosultság: Owner Agent: célok és döntések visszakeresése; nincs közvetlen fejlesztői tool

## Kapcsolatok
- Kimenő → [Stratégiai és szakmai board](boards.md): **cél, mandátum** — Kötelező cél és engedély; vissza: döntési pont
- Kimenő → [Keret és eszközjog](budget.md): **véges keret** — Teljes cap és hatáskör

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Cél, keret, jóváhagyási határok) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Tulajdonosi célrekord, prioritás) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
„A retargetelt forduló animáció legyen helyes, és legyen róla ellenőrizhető bizonyíték.” A tulajdonos engedélyezi a vizsgálatot, nem írja meg a C++-t.

## Failure handling
- Kockázat: Nem egyértelmű szándék vagy elvárt eredmény.
- Kivédés: Kérjen egy pontos elfogadási kritériumot; ne következtessen új jogosultságra.
- OPEN / missing evidence: A board pontos felsőbb tagsága és mandátuma még alakítható.

## Kapcsolódó források
- [Organization/Owner-Agent-and-Strategic-Board.md](../../Organization/Owner-Agent-and-Strategic-Board.md)
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)
