# Licensing

**Raven AI Company is source-available under PolyForm Shield 1.0.0 for eligible Raven-owned materials. Pseudo Atlas is a separately licensed proprietary module.** This guide explains scope; the actual license texts and applicable third-party rights govern. It imposes no extra terms on those licenses.

## License files

| File / repository | What it covers |
|---|---|
| [LICENSE](LICENSE) | Complete, unmodified [PolyForm Shield 1.0.0](https://polyformproject.org/licenses/shield/1.0.0) terms for eligible Raven-owned materials. |
| [NOTICE](NOTICE) | Required Raven copyright attribution and component exclusions. |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Exact component pins, independent licenses and integration/distribution boundaries; not a final release SBOM. |
| [Pseudo Atlas LICENSE](https://github.com/NoranBits/Pseudo-Atlas/blob/main/LICENSE) | Own proprietary module; no general public grant. |
| [Pseudo Atlas third-party notices](https://github.com/NoranBits/Pseudo-Atlas/blob/main/THIRD_PARTY_NOTICES.md) | Independently licensed MIT parsers and preserved license texts. |

## Which terms apply?

| Path in Raven | License boundary |
|---|---|
| `raven_core/`, `raven_telemetry/`, `tests/`, `.raven/`, original `Architecture/`, `Organization/`, `Knowledge-Builder/` and `Documentation/` materials | Shield for original material whose rights the owner can grant; third-party material, independently licensed content and prior rights remain excluded. |
| `References/Pseudo-Atlas/` | Native gitlink to a separate private proprietary repository. Raven's license does not convey access, usage, modification, sublicensing or redistribution rights in Pseudo Atlas. |
| `References/PMB/`, `References/Crawl4AI/` | Original Apache-2.0 terms at their pinned revisions. |
| `References/SurrealDB/` | Original BUSL-1.1 terms and specific Additional Use Grant at the pinned revision. Review exact engine/SDK artifact separately. |
| Any separately licensed file, font, asset, parser or dependency | Its applicable original license and notices, not Raven's own terms. See the [component register](THIRD_PARTY_NOTICES.md). |
| Generated Atlas and other visual snapshots | Derived representation of versioned sources; underlying rights remain unchanged. Review source scope and contents before distributing. |

## Practical examples (informational, not additional license terms)

- Using eligible Raven code in an unrelated project, such as a tool to assist game development, is generally consistent with Shield's non-competing purpose, subject to all applicable terms and independent dependency permissions.
- Using eligible Raven code to offer a product competing with covered Raven products, even a free competing offering, is excluded from the Shield grant unless separately authorized.
- Pseudo Atlas access, use and distribution must be independently authorized. Installing Raven alone grants neither that permission nor repository credentials.
- Selling a closed-source unrelated product does not automatically make it a competing Raven offering; the actual license scope, product and integration must be reviewed.
- PMB, Crawl4AI and the MIT parsers remain independently usable under their upstream terms. SurrealDB's restrictions continue to apply.

## Publication status

Both Raven and Pseudo Atlas remain private. Any public release requires separate owner approval and a clean, reviewed distribution inventory. In particular a public Raven recursive clone cannot access a private Pseudo Atlas submodule unless access is separately granted or an authorized alternative distribution is supplied. No license here changes repository visibility, third-party terms or private state access.

See [release strategy](Architecture/IP-and-Release-Strategy.md), [license gate](Architecture/License-Tier-and-Gate.md) and [pinned components](References/README.md).
