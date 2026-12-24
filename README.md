# Raven AI Company

**Interaktív, rekurzív AI-rendszerterv — a céltól a bizonyított eredményig.**  
Privát, projektfüggetlen design repó. Raven az első lehetséges felhasználás. Nincs telepített vagy futó architektúra.

[![Raven AI Company – top-down térkép](Architecture/Raven-Map.svg)](Architecture/README.md)

### 🧭 Vizuális és AI-nézet
- **[Docusaurus · elsődleges helyi vizuális dokumentáció](Documentation/README.md)** · 21 modul, 45 kapcsolat, kereshető helyi forráskönyvtár; az eredeti Markdown/JSON marad.
- **[AI-nak szóló architektúra index (MD)](Architecture/README.md)** · 17 modul, 33 kapcsolat, bejövő/kimenő hivatkozások, példa, kérdésgráf, kockázat és hiány.
- **[Builder működési szerződés](Architecture/Builder-Operating-Contract.md)** · a szervezeti és tudásépítő létrák, adapter, RAG, import és validáció.
- **[Kanonikus tervezési összefoglaló](DESIGN-HANDOFF.md)** · teljes előzmény, elfogadott elvek, nyitott kérdések.

### Raven indítócsomag
- [.raven/START.md](.raven/START.md) — egyetlen projektagnosztikus AI-indító prompt.
- [.raven/](.raven/) — hordozható bootstrap szerződés, helyi memória és rekurzív szervezés.

### Megvalósítás AI-agensekkel
- [Mérésvezérelt implementációs szerződés](Architecture/Implementation-Runbook.md) — modulonkénti megvalósítás, időbélyeg, mérés, teszt és checkpoint.
- [Projektfüggetlen belépési sablon](Architecture/Project-Entrypoint-Template.md) — későbbi befogadó projekthez, konkrét jóváhagyással.

### Lépj be egy részegységbe
| Szervezet | Kontroll | Builder | Tudás |
|---|---|---|---|
| [Tulajdonos](Architecture/Modules/owner.md) | [CoALA / ciklus](Architecture/Modules/runtime.md) | [Szervezeti builder](Architecture/Modules/structure.md) | [PMB / memória](Architecture/Modules/memory.md) |
| [Boardok](Architecture/Modules/boards.md) | [Keret és tool-jog](Architecture/Modules/budget.md) | [Pszeudokód](Architecture/Modules/pseudo.md) | [Hibrid RAG](Architecture/Modules/retrieval.md) |
| [CEO](Architecture/Modules/ceo.md) | [Futtató gépek](Architecture/Modules/devices.md) | [Mappaösszegzés](Architecture/Modules/rollup.md) | [Vektorindex](Architecture/Modules/vector.md) |
| [Workshop](Architecture/Modules/workshop.md) | [Bizonyíték és QA](Architecture/Modules/proof.md) | [Dokumentáció, crawler](Architecture/Modules/acquire.md) | [Kategóriák, formátumok](Knowledge-Builder/Memory-Formats-and-Categories.md) |
| [Agent / worker](Architecture/Modules/agent.md) | [Kérdésfák](Knowledge-Builder/Question-Trees.md) | [Adapter builder](Architecture/Modules/adapter.md) | [Memória-forkok](Knowledge-Builder/Memory-Fork-Comparison.md) |

> Owner-approved design, not operational authorization. The HTML/MD describe the system, and do not dispatch agents, run models, change other repositories or install anything. All example flows are hypothetical, not tested Raven behavior. ElizaOS and RSS are deferred extras, not dependencies.

## Korábbi részletes tervek és PDF-ek
Private design repository for a project-agnostic, recursive AI organization and hierarchical semantic knowledge builder. Raven is the first proposed application, not a dependency.

## Start here
- [Organization visual guide](Organization/Raven-AI-Company-Visual-Guide.pdf) — nine pages, human goal to bounded multi-machine agent network.
- [Recursive board / CEO / workshop and multi-device refinement](Organization/Board-and-Workshop.md) · [visual guide](Organization/Board-Workshop-Recursive-Governance.pdf)
- [Organization README](Organization/README.md) — company blueprint, prompts, contracts, dry run and sources.
- [CEO bootstrap](Organization/prompts/01-CEO-Bootstrap.md) — use only in the intended environment when the owner is ready.
- [Knowledge Builder visual guide](Knowledge-Builder/Knowledge-Builder-Visual-Guide.pdf) — six pages: folder/file/block hierarchy, pseudocode, docs, hybrid search and incremental updates.
- [Knowledge Builder specification](Knowledge-Builder/README.md)
- [Builder prompt](Knowledge-Builder/Builder-Prompt.md)
- [Version-matched documentation binding](Knowledge-Builder/Documentation-Binding.md)
- [Record contract](Knowledge-Builder/Record-Contract.md)
- [Question trees](Knowledge-Builder/Question-Trees.md)

## Status
Design only. No code, background agents, software, infrastructure or integrations were installed or dispatched. Do not treat this repository as permission to operate on other repos or devices. No Raven source code or secrets are included. The organization and builder can be adopted independently.

### Next milestone
Owner-approved read-only inventory → small source sample → pseudocode and hierarchy validation → compare hybrid retrieval → optional PMB verification. Scale incrementally only when useful.

## Current design handoff (read first for continuation)
- [Consolidated design handoff](DESIGN-HANDOFF.md) — owner decisions, recursive topology, multi-device collaboration, builder, candidate skills, safeguards, pilot and open questions.
- [Owner Agent as strategic board member](Organization/Owner-Agent-and-Strategic-Board.md) — owner agent in strategic board; recursive composition and inherited budget are further clarified in [Recursive Company and Budget](Organization/Recursive-Company-and-Budget.md).
- [Hybrid acquisition and RAG](Knowledge-Builder/Acquisition-and-RAG.md) · [Builder experiment](Knowledge-Builder/Builder-Experiment.md) · [hybrid visual](Knowledge-Builder/01-Hibrid-memoria-es-RAG.pdf) · [crawler-builder visual](Knowledge-Builder/02-Crawler-es-Builder-integracio.pdf).

- [CoALA integration](Organization/CoALA-Integration.md) · [Runtime reference principles (Eliza deferred)](Organization/Runtime-Reference-Principles.md) · [Memory fork comparison](Knowledge-Builder/Memory-Fork-Comparison.md) · [Memory format matrix](Knowledge-Builder/Memory-Formats-and-Categories.md).

## Pinned source references
- [Crawl4AI and PMB as Git submodules](References/README.md): pinned source references only. No installation or execution.

- [Pseudo Atlas](References/Pseudo-Atlas) — saját, privát, determinisztikus nyelvi konverter almodul (első Python adapter, JSON és source map; teljes Raven-integráció még nincs).

## Licenckapu
[Licenc-tierlista (PDF)](Architecture/Raven-Licenc-Tierlista.pdf) · [AI-ellenőrzési szerződés](Architecture/License-Tier-and-Gate.md) · [Gépi policy](Architecture/License-Policy.json).
