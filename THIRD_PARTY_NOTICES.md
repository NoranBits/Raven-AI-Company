# License scope and third-party notices

**Private repository. License selection does not authorize public release or make the private submodules public.**

| Component | Exact pinned revision / status | Applicable license |
|---|---|---|
| Raven original eligible materials | This repository | [PolyForm Shield 1.0.0](LICENSE); [required notice](NOTICE); license-reference ID `LicenseRef-PolyForm-Shield-1.0.0` |
| Pseudo Atlas | [26786f9b8709](https://github.com/NoranBits/Pseudo-Atlas/commit/26786f9b8709cccca29efa6384098d55c6ad1698), separate private first-party repo | [Proprietary, all rights reserved](https://github.com/NoranBits/Pseudo-Atlas/blob/26786f9b8709cccca29efa6384098d55c6ad1698/LICENSE); `LicenseRef-Pseudo-Atlas-Proprietary`. No public grant or sublicense from Raven. Optional MIT parser licenses remain separate. |
| PMB | [0254fa12b6c0](https://github.com/NoranBits/pmb/commit/0254fa12b6c0918649743cebd7d1e629bcdf86f9), reference only | [Apache-2.0](https://github.com/NoranBits/pmb/blob/0254fa12b6c0918649743cebd7d1e629bcdf86f9/LICENSE) |
| Crawl4AI | [7fc14a5a7156](https://github.com/NoranBits/crawl4ai/commit/7fc14a5a715636cebb0cb1620be55b292f3db910), reference only | [Apache-2.0](https://github.com/NoranBits/crawl4ai/blob/7fc14a5a715636cebb0cb1620be55b292f3db910/LICENSE) |
| SurrealDB engine | [1b73f91bc12f](https://github.com/NoranBits/surrealdb/commit/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619), reference only; selected runtime backend not integrated | [BUSL-1.1 + Additional Use Grant](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE); exact restriction on third-party DB service; do not relicense |

The listed upstream repositories are references, not bundled Raven-owned implementations. Keep copyright and applicable notice/license files and exact versions, identify any actually reused files and changes, and honor all external terms. No top-level Raven license imposes extra restrictions on separately available third-party source under its original license. The final installed SBOM, artifact/license validation and distribution review remain release gates. Review actual SDK **and** embedded engine license separately, not only the SDK license.

## Integration and distribution

PolyForm Shield does not impose a copyleft obligation to relicense independently owned components. The same owner can use Raven and the separately proprietary Pseudo Atlas together in the private project; authorized agents use the local pinned module under the owner's access. Optional parser and database integrations retain original terms. A recipient of Raven does not thereby receive the rights or credentials for proprietary Pseudo Atlas. A public recursive clone of Raven alone would be incomplete because the Pseudo Atlas submodule is private; for a public release choose an explicitly authorized Pseudo Atlas distribution/access arrangement, or a separately implemented compatible alternative, and document the limitation. No engine substitution, publication or commercial sublicense is authorized. Review the actual combined distribution and terms with qualified counsel before shipping.

See [IP and release strategy](Architecture/IP-and-Release-Strategy.md), [reference inventory](References/README.md), [license gate](Architecture/License-Tier-and-Gate.md) and [memory provenance](Knowledge-Builder/Memory-Component-Provenance.json).
