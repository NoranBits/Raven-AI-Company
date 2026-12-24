# 04 · Workshop / közös gerinc
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Egy közös munkatér, sok jogosultsági nézet.

## Felelősség
Feladatállapot, eredmény, bizonyíték, döntés és keret egy kanonikus rekordrendszerben. A helyi workshopok szűrt nézeteket adnak, nem párhuzamos igazságforrásokat. A board összegzést és hivatkozást lát.

## Bemenet és kimenet
- Bemenet: Task ID, revízió, állapot, bizonyíték
- Kimenet: Közös rekord + jogosultsági nézet
- Eszköz / jogosultság: Minden szereplő csak a saját scope szerinti rekordot éri el

## Kapcsolatok
- ← Bejövő [CEO / helyi koordinátor](ceo.md): **task contract** — Kiosztás, állapot, evidence; vissza: státusz
- Kimenő → [Agent / worker unit](agent.md): **feladat / eredmény** — Szűrt rekord és bizonyíték; kétirányú
- ← Bejövő [Hibrid RAG / gráf / keresés](retrieval.md): **evidence packet** — Csak a scope szerinti kompakt tudás
- Kimenő → [Kanonikus memória / PMB](memory.md): **állapot / eredmény** — Közös kanonikus gerinc, kétirányú

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Task ID, revízió, állapot, bizonyíték) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Közös rekord + jogosultsági nézet) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
A worker menti a tényleges teszt eredményét, revízióval. A CEO látja a státuszt és a linket; a board csak a siker/hiba tényt és következő döntést.

## Failure handling
- Kockázat: Külön adatmappák szétcsúsznak; párhuzamos írás.
- Kivédés: Tranzakciók, kanonikus ID, egy író, revízió-ellenőrzés; régi rekord elavultként jelölve.
- OPEN / missing evidence: PMB és operatív tároló tényleges integrációja még tesztelendő.

## Kapcsolódó források
- [Organization/contracts/Task-and-Memory.md](../../Organization/contracts/Task-and-Memory.md)
- [Knowledge-Builder/Memory-Formats-and-Categories.md](../../Knowledge-Builder/Memory-Formats-and-Categories.md)
