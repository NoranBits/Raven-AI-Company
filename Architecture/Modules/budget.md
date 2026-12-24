# 07 · Keret és eszközjog
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A keret öröklődik; nem sokszorozódik.

## Felelősség
A szülő saját költségét és tartalékát levonva foglal a gyermekeknek. Token, provider-kredit, idő, RAM/GPU külön mértékegység. Nincs automatikus top-up. Magasabb szint az eredményt látja, nem kap automatikusan operátori eszközt.

## Bemenet és kimenet
- Bemenet: Tulajdonosi maximum, mért/ismert használat
- Kimenet: Foglalás, elszámolás, maradék, stop
- Eszköz / jogosultság: Keretkezelő determinisztikus ledger; jogosultság külön gate

## Kapcsolatok
- ← Bejövő [Tulajdonos](owner.md): **véges keret** — Teljes cap és hatáskör
- Kimenő → [Stratégiai és szakmai board](boards.md): **foglalás** — Keret lefelé, igazolt maradék felfelé
- Kimenő → [Agent / worker unit](agent.md): **művelet előtt** — Keret- és jogosultság gate; nem új kvóta
- ← Bejövő [Bizonyíték, QA és pilot](proof.md): **elszámolás** — Igazolt fogyasztás, felszabadított maradék

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Tulajdonosi maximum, mért/ismert használat) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Foglalás, elszámolás, maradék, stop) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
1000 egységből 100 stratégiára, 80 szakmai koordinációra, 100 CEO-ra, 120 tartalékra, 3×200 workerre. Gyerek nem kaphat új 1000-et. Csak szemléltető számok.

## Failure handling
- Kockázat: Ismeretlen provider-usage, kettős foglalás, leállásban futó művelet.
- Kivédés: Konzervatív limit, UNKNOWN jelölés, egyedi reservation ID, csak igazolt stop után felszabadítás.
- OPEN / missing evidence: A tényleges platformonkénti usage telemetry és minimális hasznos művelet költsége nincs igazolva.

## Kapcsolódó források
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)
- [Organization/contracts/Control-Plane.md](../../Organization/contracts/Control-Plane.md)
