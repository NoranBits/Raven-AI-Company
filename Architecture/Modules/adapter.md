# 16 · Adapter builder / bekötés
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Az eszközök beépítésének ellenőrzött menete.

## Felelősség
A builder előbb felméri a célrendszert, megkeresi a hivatalos API/MCP dokumentációt és megadja a bemenet-kimenet szerződést. Adapter-jelöltet választ, engedélyt kér, izolált mintán teszteli a kapcsolatot és a rekord import–readback műveletet, majd csak bizonyított adaptert regisztrál. Python lehetséges első builder nyelv PMB/Crawl4AI és parser könyvtárak miatt; nyelvfüggetlen szerződések maradnak.

## Bemenet és kimenet
- Bemenet: Scope, képességjegyzék, API verzió, szabály, tesztfixture
- Kimenet: Adapter contract + capability status + import/readback proof
- Eszköz / jogosultság: Csak kijelölt integráció-worker, külön telepítés/írás jóváhagyás után

## Kapcsolatok
- ← Bejövő [Szervezeti builder](structure.md): **capability szerződés** — A builder megtervezi a bekötést és ellenőrzi az adaptert
- Kimenő → [Kanonikus memória / PMB](memory.md): **validált import** — Engedélyezett, idempotens adapter
- Kimenő → [Vektorindex / alternatív adatbázis](vector.md): **index capability** — Opcionális indexváltás mért hiány esetén
- Kimenő → [Dokumentációs builder / crawler](acquire.md): **docs adapter** — Opcionális Crawl4AI HTTP alternatíva

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Scope, képességjegyzék, API verzió, szabály, tesztfixture) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Adapter contract + capability status + import/readback proof) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
PMB adapter: listázza a rendelkezésre álló képességeket, ellenőrzi a verziót, mintarekordot ír és visszaolvas jóváhagyott pilotban. Ha nem tudja a typed rekordot, saját kanonikus store-t tervez, nem találgat.

## Failure handling
- Kockázat: Automatikus telepítés, hibás schema vagy költséges modellhívás.
- Kivédés: Read-only discovery, verzió-pin, dry-run, explicit approval, minimál teszt, rollback.
- OPEN / missing evidence: Python és konkrét adapter csak javaslat; PMB tényleges interfésze és többgépes mód nincs ellenőrizve.

## Kapcsolódó források
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)
- [Organization/prompts/03-Knowledge-Mapper.md](../../Organization/prompts/03-Knowledge-Mapper.md)
