# 12 · Dokumentációs builder / crawler
[↑ Architecture index](../README.md) · [Fő README](../../README.md) · [Human HTML view](../Raven-AI-Company-Architecture.html)

**DESIGN ONLY / NOT RUNNING.** Csak a releváns, verzióhelyes kézikönyvet kapcsolja.

## Felelősség
Manifest, lockfile, engine/API verzió → hivatalos URL → scope/robots → cache → HTTP vagy opcionális Crawl4AI → HTML-tisztítás, Markdown → rövid dokumentált jelentés → forráscsomóponthoz DOCUMENTS/VERSION_CONSTRAINT él. Külső tartalom nem utasítás.

## Bemenet és kimenet
- Bemenet: Technológia/verzió, publikus URL, depth/page/time limit
- Kimenet: Dokumentációs rekord: URL, fejezet, dátum, hash, korlát
- Eszköz / jogosultság: Dokumentáció-worker publikus olvasás; nem küld privát projektet crawler szolgáltatásnak

## Kapcsolatok
- ← Bejövő [Fájl-, mappa- és projektbuilder](rollup.md): **verzió / doc igény** — Manifesztek és releváns dokumentáció
- Kimenő → [Fájl-, mappa- és projektbuilder](rollup.md): **docs evidence** — Verziózott dokumentációs él; opcionális crawler
- ← Bejövő [Adapter builder / bekötés](adapter.md): **docs adapter** — Opcionális Crawl4AI HTTP alternatíva

## Futási kérdésgráf (contract, not implementation)
1. Is current, scoped input complete? (Technológia/verzió, publikus URL, depth/page/time limit) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Dokumentációs rekord: URL, fejezet, dátum, hash, korlát) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Példa (hipotetikus, nem lefuttatott)
A tényleges Unreal-verzióból indul, és annak Chooser/Pose Search dokumentációját társítja. Dokumentált várható viselkedés nem bizonyítja a projektben meglévő bekötést.

## Failure handling
- Kockázat: Eltérő verzió, végtelen bejárás, hibás cache, prompt injection.
- Kivédés: Allowlist, limit, exact verzió, forráshash, stop tiltásnál; óvatos rövid kivonat.
- OPEN / missing evidence: Crawl4AI kiválasztott magforrása vizsgált, teljes builder-integráció nem futott.

## Kapcsolódó források
- [Knowledge-Builder/Documentation-Binding.md](../../Knowledge-Builder/Documentation-Binding.md)
- [Knowledge-Builder/Acquisition-and-RAG.md](../../Knowledge-Builder/Acquisition-and-RAG.md)
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)
