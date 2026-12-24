# Raven AI Company — intellectual property and release strategy

**PRIVATE RELEASE STRATEGY — LICENSE CHOICES RECORDED; NOT PUBLICATION APPROVAL.** Raven and Pseudo Atlas each use [BUSL-1.1](../LICENSE) for eligible own material, with separate grants and four-year Apache-2.0 conversion. The owner expressly prefers a copyright/licensing strategy rather than patent protection. Do not file a patent or trademark, incur fees, publish source, or change repository visibility on the basis of this document.

## Product identity and differentiating combination

Raven is intended as a portable, provider-independent AI company that builds and verifies itself inside an authorized project. Its differentiating design is the combination, not a claim to have invented agents, parsers, databases, RAG, or any of the upstream components:

- A pinned portable `.raven` package with a provider-neutral launch contract and evidence-gated generation and restart.
- Recursive logical roles, per-task budget conservation and least-privilege authorities, automatic usage telemetry and measured cost calibration.
- Pseudo Atlas' deterministic linguistic dictionaries, per-language onboarding, source traceability and independent blind reconstruction feedback.
- One canonical Memory Engine and scoped retrieval/context, interrupted generation handoff and explicit rollback/retest.
- Connection Atlas design evidence and a single canonical contract for each responsibility.

These are product differentiators, not verified claims of legal novelty or exclusivity. Preserve dated Git history, accepted decisions, human-authored contributions and test evidence. Copyright covers eligible original expression, not abstract methods, functions or independently implemented ideas; assess ownership and human creative contributions in AI-assisted materials before granting rights. The owner does not claim copyright in third-party source, licenses, assets or trademarks.

## Selected licensing model (public release still requires approval)

**BUSL-1.1 for each separately owned module.** The current Raven and Pseudo Atlas editions use distinct non-competing production-use grants and change to Apache-2.0 on 2030-12-24 or the applicable earlier fourth anniversary of first publicly available distribution. Each future version must specify its own immutable Change Date. Use the [version-specific release preparation and automatic transition workflow](../LICENSES/README.md). Non-production use and redistribution are governed by the unmodified BSL terms; competing production use requires a distinct commercial license. Earlier valid license grants remain effective. No release or patent filing is authorized.

[MariaDB BSL 1.1](https://mariadb.com/bsl11/) · [Raven LICENSE](../LICENSE) · [Pseudo Atlas LICENSE](https://github.com/NoranBits/Pseudo-Atlas/blob/9ce784495f46ccaf30e4ef7d078918a3bb7b6652/LICENSE).

## Component boundaries and disclosure

| Material | Treatment |
|---|---|
| Raven-authored Control Core, Memory Engine policy, task/budget/grant contracts, original docs and derived Atlas views | BUSL-1.1 only for rights the owner can grant; identify ownership, human contribution and copied material before release. |
| Pseudo Atlas | Separate private repository with its own BUSL-1.1 grant and Apache-2.0 Change Date. Pin exact version; public release and access remain separately approved. |
| PMB / Crawl4AI | Existing Apache-2.0 at pinned revisions; preserve copyright, license, modifications and applicable notices. No retroactive restrictions of upstream rights. |
| SurrealDB | Pinned BUSL-1.1 engine with exact Additional Use Grant; separately verify SDK and native embedded artifact/version. Preserve engine license, do not claim it as Raven or imply publication authorizes a database service. |
| Parser grammars, fonts, media, code examples and transitive dependencies | File/package-level license, provenance and release obligations; unknowns block redistribution. |
| Raven AI Company, Pseudo Atlas names/logos | Brand separate from software license. Check availability and similar software/service marks through [EUIPO/TMview](https://www.euipo.europa.eu/en/trade-marks/before-applying/availability); no claim of registration or clearance. Obtain owner's choice before any trademark application. |

Raven's own license must not terminate rights that downstream users already have under an independent third-party license. Maintain `LICENSE`, `THIRD_PARTY_NOTICES.txt`, `LICENSES/`, copyright/notice identifiers by material scope, exact pins, modification history and an artifact-specific SPDX/CycloneDX inventory. The current [provenance registry](../Knowledge-Builder/Memory-Component-Provenance.json) is a reference inventory, not a release SBOM. Review actual linkage and redistribution, including the native embedded engine ([SurrealDB SDK installation](https://surrealdb.com/docs/reference/python/installation), [BSL compatibility FAQ](https://mariadb.com/bsl-faq-adopting/)). No automatic compatibility claim.

## Safe release sequence

Raven and Pseudo Atlas remain private. Public Raven alone cannot recursively clone the private Pseudo Atlas pin; do not promise a complete public installation without an owner-approved access or distribution arrangement or compatible independently licensed alternative.

1. Keep the primary repository private. Select exactly which first-release files, source revision and separate repository pins may become visible; do not publish personal/private host material, secrets, logs, local state, internal notes, or private historical commits.
2. Confirm rights holder(s), human-authored and third-party material, actual bundled packages and notices. If collaborators contribute future code, obtain appropriate written rights before offering alternative commercial licenses; a contribution's original license is not an automatic right to relicense.
3. Review the real license terms and intended use with counsel. Owner has selected the own-code license scopes; verify rights, notices and exact release artifacts before approval. No patent filing; trademark availability inquiry only if desired.
4. Prepare a clean public-release snapshot **without initially changing visibility**, regenerate its visual Atlas from the sanitized sources (the private Atlas embeds complete source files), and verify the release manifest, dependency access, notices, reproducibility, and that no paid or live integration is implied.
5. The owner reviews the exact public contents and explicitly approves publication. Release is irreversible for copies already validly licensed; later changes cannot simply withdraw granted rights. Continue using the canonical license gate for every dependency or license change.

See [WIPO on copyright and software](https://www.wipo.int/en/web/copyright/activities/software), [OSI Open Source Definition](https://opensource.org/osd), and [license integration gate](License-Tier-and-Gate.md). This is a practical internal plan, not legal advice.
