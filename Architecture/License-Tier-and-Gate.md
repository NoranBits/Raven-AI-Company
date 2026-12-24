# Raven license gate — third-party integration governance

2026-12-24. Owner requested a tierlist and automatic license-checking layer before incorporating external material. **Design contract and machine-readable policy only, not deployed legal automation.** The list is deliberately extensible; not a claim that every SPDX license was exhaustively reviewed. For each actual candidate, read exact version's full license(s), not GitHub tag alone. The tier labels rate friction for Raven's own local use and future distribution; none is a judgment of fairness or quality.

[Human PDF tierlist](License-Tier-List.pdf) · [machine policy](License-Policy.json) · [SPDX license list](https://spdx.org/licenses/) · [Architecture](README.md)

Raven's own eligible material uses [BUSL-1.1](../LICENSE); Pseudo Atlas has a separate [BUSL-1.1 license](https://github.com/NoranBits/Pseudo-Atlas/blob/89f446ff1a345a2b5380ae9855874186a86597c3/LICENSE). Each has its own Additional Use Grant and Change Date; the current editions convert to Apache-2.0. See the actual [third-party notices](../THIRD_PARTY_NOTICES) and [release policy](IP-and-Release-Strategy.md). Neither choice changes third-party terms or authorizes publication.

## Tiers
- **S — Permissive foundation**: MIT · BSD-2/3 · ISC · Apache-2.0 · PostgreSQL · Zlib. Generally permits use, modification and distribution. Preserve license, copyright and applicable NOTICE/conditions.
- **A — Conditional copyleft**: MPL-2.0 · LGPL-2.1/3 · EPL-2.0. Modification and distribution of covered components impose conditions; linking model matters.
- **B — Stronger copyleft**: GPL-2.0/3.0 · AGPL-3.0 · EUPL-1.2. Source and license conditions may apply to distributed covered combined works. AGPL includes network-use requirements.
- **C — Source-available / custom**: BSL-1.1 · Elastic-2.0 · SSPL-1.0 · PolyForm Shield · custom EULA. Review intended use, version, service and redistribution rights.
- **D — No verified permission**: NOASSERTION · no license · prohibited use. Public GitHub visibility does not grant permission. Block before integration.

## Reference matrix (software)
| Tier | License | Local | Modify | Distribute | Constraint / primary source |
|---|---|---|---|---|---|
| S | [MIT](https://spdx.org/licenses/MIT.html) | Yes | Yes | Yes | Copyright and license accompany copies. |
| S | [BSD-2-Clause](https://spdx.org/licenses/BSD-2-Clause.html) | Yes | Yes | Yes | Notices and disclaimer in source and binary distribution. |
| S | [BSD-3-Clause](https://spdx.org/licenses/BSD-3-Clause.html) | Yes | Yes | Yes | As BSD-2; no unauthorized endorsement. |
| S | [ISC](https://spdx.org/licenses/ISC.html) | Yes | Yes | Yes | Preserve copyright and license. |
| S | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Yes | Yes | Yes | License, NOTICE if present, changes marked; patent grant/termination. |
| S | [PostgreSQL](https://www.postgresql.org/about/licence/) | Yes | Yes | Yes | Preserve copyright/license; no support warranty. |
| S | [Zlib](https://spdx.org/licenses/Zlib.html) | Yes | Yes | Yes | No misrepresentation of origin; mark changes; preserve notice. |
| A | [MPL-2.0](https://mozilla.org/MPL/2.0/) | Yes | Yes | Conditional | Source of distributed modified covered files under MPL. |
| A | [LGPL-2.1 / 3](https://www.gnu.org/licenses/lgpl-3.0.html) | Yes | Yes | Conditional | Library source and license; relinking and other conditions. |
| A | [EPL-2.0](https://www.eclipse.org/legal/epl-2.0/) | Yes | Yes | Conditional | Covered contribution source and EPL conditions. |
| B | [GPL-2.0 / 3](https://www.gnu.org/licenses/gpl-3.0.html) | Yes | Yes | Conditional | Corresponding source of distributed covered work, GPL terms; evaluate combination. |
| B | [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html) | Yes | Yes | Conditional | GPL-like; source availability for network users of modified program. |
| B | [EUPL-1.2](https://spdx.org/licenses/EUPL-1.2.html) | Yes | Yes | Conditional | Covered work communication/distribution terms; assess compatibility. |
| C | [BSL-1.1](https://mariadb.com/bsl11/) | Conditional | Yes* | Conditional | Production/Additional Use Grant, Change Date, Change License per project. |
| C | [Elastic-2.0](https://www.elastic.co/licensing/elastic-license/) | Conditional | Yes* | Conditional | Hosted/managed service restriction, notices and license-key protection. |
| C | [SSPL-1.0](https://www.mongodb.com/legal/licensing/server-side-public-license) | Conditional | Yes* | Conditional | Broad service-source requirement; GPL-like distribution. |
| C | [Custom EULA](https://spdx.org/licenses/) | Conditional | Conditional | Conditional | Review version, entitlements, platform, use case, assets, redistribution. |
| D | [No license](https://choosealicense.com/no-permission/) | ? | ? | No** | No verified permission. Reference only or integrate after express permission. |

Local use of copyleft software is not generally prohibited; distribution of covered modifications/combined works, linking and network use are different triggers. GPL and LGPL versions/exceptions are distinct; AGPL network condition concerns modified covered program. BSD-3-Clause is not BSL/BUSL-1.1. Source availability is not necessarily OSI open source. License tags must preserve exact versions, only/or-later and exceptions. No approval solely from a green classification.

## Non-code material
- **S** [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/): public-domain dedication tool for assets/data; verify other rights.
- **A** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): commercial use/modification possible; credit creator/source/license and changes.
- **A** [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/): as BY; shared adaptations under same or compatible license.
- **C** [CC BY-NC / ND](https://creativecommons.org/share-your-work/cclicenses/): NC no commercial use; ND no distribution of adaptations.
- **A** [OFL-1.1](https://spdx.org/licenses/OFL-1.1.html): font embedding permitted; no standalone sale; modified names and notices rules.
- **C** [Engine / Marketplace](https://www.unrealengine.com/en-US/eula/unreal): separately review EULA, asset permission, platform and raw-file redistribution.
Review models/weights, training data, documentation, game assets, fonts, trademarks, patents, and third-party data separately. Public repositories with no license do not confer general copying/modification/distribution rights; link/read permitted sources only. A license does not give rights the licensor does not own.

## Runtime design (not installed)
Owner goal → capability need → existing component reuse check → exact source + immutable version → deterministic inventory (LICENSE/NOTICE/COPYING, manifest/lock/SPDX/SBOM, nested files, packages/transitive graph, generated/vendor assets) → actual text and license scope/hash → use classification → obligations and compatibility → approval decision. For unknown/custom/ambiguous/incompatible license, **BLOCK or REVIEW**, not silently install/publish. A reference link is not permission to copy/modify/install. Check source content only as authorized; do not send private material to public services.
 
Store record with package/repo ID, pin, provenance/license path/hash, expression + detected evidence confidence, planned use and integration form (dynamic link, static link, separate tool, embedded component, distribution, SaaS), ownership, applicable clause paraphrase, required notices/source availability, patent/trademark restrictions, reviewer, approval scope/status, timestamp, release/artifact IDs. Record SPDX OR selected alternative and reason, AND obligations jointly; WITH exceptions exact. If unknown or exception not understood, manual review. Preserve all licenses/notices and attribution in release manifest; do not assume top-level license covers every transitive dependency. License scanning is evidence, not legal determination.
 
**Before changes:** gate at adapter discovery and before fork/dependency integration; read-only reference acquisition may stay REFERENCE_ONLY. READY_FOR_REVIEW means identified likely permissive and recorded obligations, NOT authorization. Approval is exact version/mode/scope; no new install/dispatch, cost, publishing without permission. The deterministic control plane holds this gate; builder surfaces missing license or rights as blocker. Model can summarize exact clauses only when necessary, not invent permissions. Re-run when source hash/version/license or planned use/distribution changes. 
 

**Examples:** Tree-sitter core plus C#/C++/Python/TS/JS/Rust grammars: repository licenses MIT as checked 2026-12-24; pinned version's full text and third-party inventory still required. [FunC grammar](https://github.com/scaleton-labs/tree-sitter-func) GPL-3.0 versus [Erlang grammar](https://github.com/the-mikedavis/tree-sitter-erlang) Apache-2.0. [SurrealDB specific BUSL terms](https://github.com/surrealdb/surrealdb/blob/main/LICENSE): additional use grant excludes database service as defined in that license; copy/modify/redistribute rights with notice and actual version conditions. Embedded internal use is distinct from offering third parties schema/table control; legal review before distribution if ambiguity. [CsharpToJson](https://github.com/NoranBits/CsharpToJson) owner repo MIT, license attached to the original code. No new dependency selected by tier alone.

References: [OSI licenses](https://opensource.org/licenses/), [GNU licenses](https://www.gnu.org/licenses/), [Apache terms](https://www.apache.org/licenses/LICENSE-2.0), [MariaDB BSL](https://mariadb.com/bsl11/), [CC license guide](https://creativecommons.org/share-your-work/cclicenses/). This is a practical decision aid, not legal advice or authorization to violate a license.
