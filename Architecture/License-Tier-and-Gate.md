# Raven licenckapu — third-party integration governance

2026-12-24. Owner requested a tierlist and automatic license-checking layer before incorporating external material. **Design contract and machine-readable policy only, not deployed legal automation.** The list is deliberately extensible; not a claim that every SPDX license was exhaustively reviewed. For each actual candidate, read exact version's full license(s), not GitHub tag alone. The tier labels rate friction for Raven's own local use and future distribution; none is a judgment of fairness or quality.

[Human PDF tierlist](Raven-Licenc-Tierlista.pdf) · [machine policy](License-Policy.json) · [SPDX license list](https://spdx.org/licenses/) · [Architecture](README.md)

## Tiers
- **S — Megengedő alap**: MIT · BSD-2/3 · ISC · Apache-2.0 · PostgreSQL · Zlib. Általában szabad felhasználás, módosítás és terjesztés. Licenc, szerzői jelzés és az adott NOTICE/feltételek maradnak.
- **A — Feltételes copyleft**: MPL-2.0 · LGPL-2.1/3 · EPL-2.0. A licencelt rész változtatásai és terjesztése feltételeket hoznak. A kapcsolódási mód számít.
- **B — Erősebb copyleft**: GPL-2.0/3.0 · AGPL-3.0 · EUPL-1.2. A terjesztett, lefedett kombinált műre forráskód- és licencfeltételek vonatkozhatnak. AGPL: hálózati használat is.
- **C — Forráselérhető / egyedi**: BSL-1.1 · Elastic-2.0 · SSPL-1.0 · egyedi EULA. A használati cél, változat, szolgáltatás és terjesztési jog konkrét ellenőrzést kíván.
- **D — Nincs igazolt engedély**: NOASSERTION · nincs licenc · tiltott felhasználás. Nem jelent szabad felhasználást attól, hogy nyilvános GitHubon van. Blokkolás beépítés előtt.

## Reference matrix (software)
| Tier | License | Local | Modify | Distribute | Constraint / primary source |
|---|---|---|---|---|---|
| S | [MIT](https://spdx.org/licenses/MIT.html) | Igen | Igen | Igen | Szerzői jog + licenc a másolatokkal. |
| S | [BSD-2-Clause](https://spdx.org/licenses/BSD-2-Clause.html) | Igen | Igen | Igen | Jelzések + felelősségkizárás forrásban és bináris csomaghoz. |
| S | [BSD-3-Clause](https://spdx.org/licenses/BSD-3-Clause.html) | Igen | Igen | Igen | Mint BSD-2; névvel támogatás nem sugallható. |
| S | [ISC](https://spdx.org/licenses/ISC.html) | Igen | Igen | Igen | Copyright + licenc megőrzése. |
| S | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Igen | Igen | Igen | Licenc, NOTICE ha van, változások jelzése; patent grant/termination. |
| S | [PostgreSQL](https://www.postgresql.org/about/licence/) | Igen | Igen | Igen | Szerzői és licencjelzés megőrzése; nincs támogatási garancia. |
| S | [Zlib](https://spdx.org/licenses/Zlib.html) | Igen | Igen | Igen | Eredet nem hamisítható, módosítás jelölése, notice marad. |
| A | [MPL-2.0](https://mozilla.org/MPL/2.0/) | Igen | Igen | Felt. | A terjesztett módosított, lefedett fájlok forrása MPL alatt. |
| A | [LGPL-2.1 / 3](https://www.gnu.org/licenses/lgpl-3.0.html) | Igen | Igen | Felt. | Könyvtár forrása, licenc; újralinkelhetőség és egyéb feltételek. |
| A | [EPL-2.0](https://www.eclipse.org/legal/epl-2.0/) | Igen | Igen | Felt. | Lefedett hozzájárulások forrása és EPL-feltételek. |
| B | [GPL-2.0 / 3](https://www.gnu.org/licenses/gpl-3.0.html) | Igen | Igen | Felt. | Terjesztett lefedett mű megfelelő forrása, GPL feltételek; kombináció vizsgálata. |
| B | [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html) | Igen | Igen | Felt. | GPL-szerű; módosított program hálózati felhasználóinak forrásajánlat. |
| B | [EUPL-1.2](https://spdx.org/licenses/EUPL-1.2.html) | Igen | Igen | Felt. | Lefedett mű kommunikálási és terjesztési feltételei; kompatibilitás vizsgálata. |
| C | [BSL-1.1](https://mariadb.com/bsl11/) | Felt. | Igen* | Felt. | Production/Additional Use Grant, Change Date, Change License projektenként. |
| C | [Elastic-2.0](https://www.elastic.co/licensing/elastic-license/) | Felt. | Igen* | Felt. | Hosted/managed service korlát, notice és licenckulcs-védelem. |
| C | [SSPL-1.0](https://www.mongodb.com/legal/licensing/server-side-public-license) | Felt. | Igen* | Felt. | Szolgáltatásnál széles service source-követelmény; GPL-szerű terjesztés. |
| C | [Egyedi EULA](https://spdx.org/licenses/) | Felt. | Felt. | Felt. | Verzió, entitlements, platform, use case, assets, redistribution külön vizsgálat. |
| D | [Nincs licenc](https://choosealicense.com/no-permission/) | ? | ? | Nem** | Nem igazolt jog. Csak referencia vagy kifejezett engedély után beépítés. |

Local use of copyleft software is not generally prohibited; distribution of covered modifications/combined works, linking and network use are different triggers. GPL and LGPL versions/exceptions are distinct; AGPL network condition concerns modified covered program. BSD-3-Clause is not BSL/BUSL-1.1. Source availability is not necessarily OSI open source. License tags must preserve exact versions, only/or-later and exceptions. No approval solely from a green classification.

## Non-code material
- **S** [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/): Asset/adat: közkinccsé tételi eszköz; további jogokat ellenőrizd.
- **A** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): Kereskedelmi és módosítás lehetséges, szerző/forrás/licenc és változás jelzése.
- **A** [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/): Mint BY; megosztott átdolgozás azonos vagy kompatibilis licenccel.
- **C** [CC BY-NC / ND](https://creativecommons.org/share-your-work/cclicenses/): NC: nincs kereskedelmi használat. ND: átdolgozás megosztása tilos.
- **A** [OFL-1.1](https://spdx.org/licenses/OFL-1.1.html): Betűtípus beágyazható, külön eladás nem; módosított név és notice szabályai.
- **C** [Engine / Marketplace](https://www.unrealengine.com/en-US/eula/unreal): EULA, asset-engedély, platform és nyers fájlok újraterjesztése külön ellenőrzendő.
Review models/weights, training data, documentation, game assets, fonts, trademarks, patents, and third-party data separately. Public repositories with no license do not confer general copying/modification/distribution rights; link/read permitted sources only. A license does not give rights the licensor does not own.

## Runtime design (not installed)
Owner goal → capability need → existing component reuse check → exact source + immutable version → deterministic inventory (LICENSE/NOTICE/COPYING, manifest/lock/SPDX/SBOM, nested files, packages/transitive graph, generated/vendor assets) → actual text and license scope/hash → use classification → obligations and compatibility → approval decision. For unknown/custom/ambiguous/incompatible license, **BLOCK or REVIEW**, not silently install/publish. A reference link is not permission to copy/modify/install. Check source content only as authorized; do not send private material to public services.
 
Store record with package/repo ID, pin, provenance/license path/hash, expression + detected evidence confidence, planned use and integration form (dynamic link, static link, separate tool, embedded component, distribution, SaaS), ownership, applicable clause paraphrase, required notices/source availability, patent/trademark restrictions, reviewer, approval scope/status, timestamp, release/artifact IDs. Record SPDX OR selected alternative and reason, AND obligations jointly; WITH exceptions exact. If unknown or exception not understood, manual review. Preserve all licenses/notices and attribution in release manifest; do not assume top-level license covers every transitive dependency. License scanning is evidence, not legal determination.
 
**Before changes:** gate at adapter discovery and before fork/dependency integration; read-only reference acquisition may stay REFERENCE_ONLY. READY_FOR_REVIEW means identified likely permissive and recorded obligations, NOT authorization. Approval is exact version/mode/scope; no new install/dispatch, cost, publishing without permission. The deterministic control plane holds this gate; builder surfaces missing license or rights as blocker. Model can summarize exact clauses only when necessary, not invent permissions. Re-run when source hash/version/license or planned use/distribution changes. 
 

**Examples:** Tree-sitter core plus C#/C++/Python/TS/JS/Rust grammars: repository licenses MIT as checked 2026-12-24; pinned version's full text and third-party inventory still required. [FunC grammar](https://github.com/scaleton-labs/tree-sitter-func) GPL-3.0 versus [Erlang grammar](https://github.com/the-mikedavis/tree-sitter-erlang) Apache-2.0. [SurrealDB specific BUSL terms](https://github.com/surrealdb/surrealdb/blob/main/LICENSE): additional use grant excludes database service as defined in that license; copy/modify/redistribute rights with notice and actual version conditions. Embedded internal use is distinct from offering third parties schema/table control; legal review before distribution if ambiguity. [CsharpToJson](https://github.com/NoranBits/CsharpToJson) owner repo MIT, license attached to the original code. No new dependency selected by tier alone.

References: [OSI licenses](https://opensource.org/licenses/), [GNU licenses](https://www.gnu.org/licenses/), [Apache terms](https://www.apache.org/licenses/LICENSE-2.0), [MariaDB BSL](https://mariadb.com/bsl11/), [CC license guide](https://creativecommons.org/share-your-work/cclicenses/). This is a practical decision aid, not legal advice or authorization to violate a license.
