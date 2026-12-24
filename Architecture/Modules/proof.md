# 15 · Bizonyíték, QA és pilot
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Az eredményt visszaellenőrizzük, mielőtt tudássá válik.

## Felelősség
Külön forrás-, build-, runtime- és eszközbizonyíték. Pilot: kis mappa, feltétel, ciklus, interfile dependency és megfelelő hivatalos doksi. Import readback, keresési mérés, változtatás/törlés, ismételt import, pause/stop. Később növelhető csak mért érték alapján.

## Bemenet és kimenet
- Bemenet: Artifact, task acceptance, revízió, teszt körülményei
- Kimenet: Verified / failed / partial / unknown; tanulság és új kérdés
- Eszköz / jogosultság: Külön QA worker csak engedélyezett teszt; board csak bizonyítéklink

## Kapcsolatok
- ← Bejövő [Döntési ciklus / CoALA](runtime.md): **műveleti eredmény** — Ellenőrizhető feedback és stop reason
- Kimenő → [Kanonikus memória / PMB](memory.md): **tanulság / tény** — Bizonyított eredmény, procedural csak jóváhagyva
- Kimenő → [CEO / helyi koordinátor](ceo.md): **elfogadás / blocker** — Összegzés és hivatkozás
- Kimenő → [Keret és eszközjog](budget.md): **elszámolás** — Igazolt fogyasztás, felszabadított maradék

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Artifact, task acceptance, revízió, teszt körülményei) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Verified / failed / partial / unknown; tanulság és új kérdés) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
Sikeres forduló-clip megfigyelése csak az adott build/revízióhoz igazol. A multiplayer külön teszteset, nem következtethető egy képernyőképből.

## Failure handling
- Kockázat: Teszt sikeres, de más build/asset vagy kliens; téves done.
- Kivédés: Egyező revízió, replay/napló, accepted criteria, hiány jelölése, nem hamis siker.
- OPEN / missing evidence: Még nincs működő builder prototípus, PMB teszt vagy live runtime.

## Kapcsolódó források
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)
- [Organization/examples/Movement-Dry-Run.json](../../Organization/examples/Movement-Dry-Run.json)
- [DESIGN-HANDOFF.md](../../DESIGN-HANDOFF.md)
