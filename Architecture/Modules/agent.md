# 05 · Agent / worker unit
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** A legkisebb megismételhető AI-egység.

## Felelősség
Input, model, instrukció, skill, tool/MCP, memória, kontrollált ciklus, kimenet és bizonyíték. A felsőbb agent koordinál, az alsó worker eszközzel dolgozik. Az agent builder ugyanilyen szerződésből hozhat létre új logikai egységet, csak szükség esetén.

## Bemenet és kimenet
- Bemenet: Cél, scope, konkrét acceptance, keret
- Kimenet: Eredmény, bizonyíték, állapot, ismeretlen pontok
- Eszköz / jogosultság: Csak kijelölt jogosultságú fájl/kereső/Editor API; semmi automatikus hozzáférés

## Kapcsolatok
- ← Bejövő [Workshop / közös gerinc](workshop.md): **feladat / eredmény** — Szűrt rekord és bizonyíték; kétirányú
- Kimenő → [Szervezeti builder](structure.md): **új al-egység** — Opcionális rekurzió, ha a részfeladat indokolja
- ← Bejövő [Keret és eszközjog](budget.md): **művelet előtt** — Keret- és jogosultság gate; nem új kvóta
- Kimenő → [Döntési ciklus / CoALA](runtime.md): **döntési ciklus** — Action state, checkpoint, megállás
- ← Bejövő [Futtató gépek és platformok](devices.md): **futtatási képesség** — Csak ellenőrzött platform és session
- Kimenő → [Pszeudokód-builder](pseudo.md): **forrásfeltárás** — Kijelölt builder worker

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Cél, scope, konkrét acceptance, keret) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Eredmény, bizonyíték, állapot, ismeretlen pontok) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
A forrás-worker megkeresi a releváns animációs adatútvonalat; az Editor-worker csak külön jóváhagyott hozzáféréssel vizsgálja a futást.

## Failure handling
- Kockázat: Jogosulatlan művelet, forrás és runtime összekeverése.
- Kivédés: Előzetes gate, forrástípust és revíziót jelölni, az érintett ág megáll.
- OPEN / missing evidence: A külön AI-platformok tényleges interfészei, hozzáférések és költségmérés nyitott.

## Kapcsolódó források
- [Organization/prompts/02-Node-Execution.md](../../Organization/prompts/02-Node-Execution.md)
- [Organization/CoALA-Integration.md](../../Organization/CoALA-Integration.md)
- [Organization/Runtime-Reference-Principles.md](../../Organization/Runtime-Reference-Principles.md)
