# 09 · Szervezeti builder
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A teljes egységet sablonból építi fel.

## Felelősség
Agent builder: role, skill, prompt, I/O, tool és stop contract. CEO builder: függőség, részfeladat, kiosztás. Board builder: több helyi egység közös döntési határa, scope és keret. Owner Agent builder: elfogadott célokkal képviselet. Egyetlen sablon újrahasználható, konfigurálható, semmi automatikus agent-spawn.

## Bemenet és kimenet
- Bemenet: Tulajdonosi cél, bizonyított role/skill contract, rendelkezésre álló keret
- Kimenet: Javasolt egység/topológia és task contracts
- Eszköz / jogosultság: Kanonikus role/skill memória, szülői koordináció; nincs örökölt tooljog

## Kapcsolatok
- ← Bejövő [Agent / worker unit](agent.md): **új al-egység** — Opcionális rekurzió, ha a részfeladat indokolja
- Kimenő → [Stratégiai és szakmai board](boards.md): **új scope / board** — Opcionális visszatérés azonos szervezeti mintára
- Kimenő → [CEO / helyi koordinátor](ceo.md): **szerződés** — Szűk szerep és feladat; az egységek száma konfigurálható
- ← Bejövő [Kanonikus memória / PMB](memory.md): **role / skill rekord** — Az agent/board builder a meglévő bevált szerződésekre épít
- Kimenő → [Adapter builder / bekötés](adapter.md): **capability szerződés** — A builder megtervezi a bekötést és ellenőrzi az adaptert

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Tulajdonosi cél, bizonyított role/skill contract, rendelkezésre álló keret) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Javasolt egység/topológia és task contracts) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Egy új animációs feladathoz a szervezeti builder a már ismert worker-szerződést használja. Ha nincs valódi többterületes igény, nem készít új boardot.

## Failure handling
- Kockázat: Öngerjesztő rekurzió és duplikálódó szerep.
- Kivédés: Minimális hasznos leaf, determinisztikus dedup, keret/hatáskör, explicit lezárás.
- OPEN / missing evidence: Builder szerződések még tervezésben; konkrét topology és schema nincs implementálva.

## Kapcsolódó források
- [Organization/Recursive-Company-and-Budget.md](../../Organization/Recursive-Company-and-Budget.md)
- [Organization/prompts/01-CEO-Bootstrap.md](../../Organization/prompts/01-CEO-Bootstrap.md)
- [DESIGN-HANDOFF.md](../../DESIGN-HANDOFF.md)
