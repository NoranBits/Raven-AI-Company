# 06 · Döntési ciklus / CoALA
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A feladat ne legyen kontrollálatlan loop.

## Felelősség
Megfigyelés → célzott recall → javaslat → értékelés → kiválasztás → jogosult művelet → ellenőrzött eredmény → tanulság. A legegyszerűbb elégséges lépést válassza. Agentloop inspiráció: pause, step, resume, stop; nem az upstream kód átvétele.

## Bemenet és kimenet
- Bemenet: Aktuális állapot, kérdésfa, jogosult műveletek
- Kimenet: Egy ellenőrzött lépés vagy megállás
- Eszköz / jogosultság: Determinista vezérlő; LLM csak értelmezésnél/valódi döntésnél

## Kapcsolatok
- ← Bejövő [Agent / worker unit](agent.md): **döntési ciklus** — Action state, checkpoint, megállás
- Kimenő → [Hibrid RAG / gráf / keresés](retrieval.md): **célzott recall** — Csak ha információhiány indokolja
- Kimenő → [Bizonyíték, QA és pilot](proof.md): **műveleti eredmény** — Ellenőrizhető feedback és stop reason

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Aktuális állapot, kérdésfa, jogosult műveletek) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Egy ellenőrzött lépés vagy megállás) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Ha a retarget checklist és friss bizonyíték már megvan, nem indít új keresést. Ha hiányzik a runtime igazolás, megjelöli és csak jóváhagyott tesztet kér.

## Failure handling
- Kockázat: Loop ismétlődik, elavult visszajelzés, pause nem áll meg.
- Kivédés: Határ minden művelet előtt, checkpoint, no-progress stop, STOPPING amíg tényleg le nem áll.
- OPEN / missing evidence: A költséghatékonyság nincs mérve; az agentloop eredeti léptetését nem vesszük át.

## Kapcsolódó források
- [Organization/CoALA-Integration.md](../../Organization/CoALA-Integration.md)
- [Organization/Runtime-Reference-Principles.md](../../Organization/Runtime-Reference-Principles.md)
- [Knowledge-Builder/Question-Trees.md](../../Knowledge-Builder/Question-Trees.md)
