# Raven AI Company – tervezési csomag v0.2
2026-12-23 | **Javaslat, nem telepített rendszer.**

## Kezdés
1. Nyisd meg a **Raven-AI-Company-Visual-Guide.pdf** fájlt. A vizuális útmutató egyetlen összefüggő történetben mutatja be az emberi célt, a CEO-t, az ismétlődő agent-egységeket, a feladathálót, a tudásgráfot, a helyi memóriát, a gépeket és a leállításokat.
2. Ha a Copilot elérhető, nyiss egy Raven munkamenetet, ellenőrizd a tényleges checkoutot, majd másold be a **prompts/01-CEO-Bootstrap.md** teljes szövegét. Ez első körben csak olvasó felmérés és egy jóváhagyásra váró terv. Ha Copilot nem elérhető, a tulajdonos ugyanebben a szerepben kijelölhet egy másik elérhető agentet.
3. Ne indítsd egyszerre az összes AI-t. A CEO az első feladatot és a konkrét, géphez/eszközhöz illő promptot készíti elő.
4. A következő hat fázis csak a tulajdonos által jóváhagyott szakaszokban fusson. A csomag nem tartalmaz futtatható deployert, és semmit nem telepít.

## Csomagtérkép
- prompts/01-CEO-Bootstrap.md – a közös rendszer tervezőjének indító utasítása (EN)
- prompts/02-Node-Execution.md – minden szinten használható agent-prompt (EN)
- prompts/03-Knowledge-Mapper.md – forrásból működési gráf építése (EN)
- prompts/04-Owner-Input.md – egy természetes nyelvű kérésből feldolgozható feladat (EN)
- contracts/Task-and-Memory.md – feladat-, esemény-, tudás- és erőforrás-szerződés
- contracts/Control-Plane.md – helyi vezérlő, dashboard, több gép, integrációs határok
- examples/Movement-Dry-Run.json – csak javasolt, szemléltető Raven-feladatháló, nem futási eredmény
- Sources.md – létező Raven hivatkozások, PMB dokumentáció és bizonytalanságok

## Megállapodott kiindulás
A tulajdonos megadja a célt; a default CEO a Copilot, de elérhetetlenség esetén tulajdonosi kijelöléssel Codex átveheti. Ludus az engedélyezett Editor-munka szakértője. A gép nem egyenlő az agenttel: egy agent csak olyan műveletet végezhet, amelyre hozzáférése és engedélye is van. Minden node ugyanazt a kis folyamatot futtatja, és csak szükség esetén ágazik. Az első változat egyetlen helyi vagy kézi koordinációs felületen is működhet, háttérben folyamatos AI-futtatás nélkül. A PMB integráció, a gépek közötti automatizálás és a pontos költséglekérdezés nem igazolt.
