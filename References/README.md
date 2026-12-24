# Pinned upstream reference modules

Design references only. A submodule is a version-pinned Git link, not automatic installation, execution, scanning or authorization. The primary project's upstream libraries remain independent. Do not copy their full working tree into the Raven repository or publish private material.

| Module | Owner fork | Upstream | Pinned revision | Status |
|---|---|---|---|---|
| PMB AI | [NoranBits/pmb](https://github.com/NoranBits/pmb) | [oleksiijko/pmb](https://github.com/oleksiijko/pmb) | [0254fa12b6c0](https://github.com/NoranBits/pmb/commit/0254fa12b6c0918649743cebd7d1e629bcdf86f9) | Reference only; uninstalled, no runtime connection |
| Crawl4AI | [NoranBits/crawl4ai](https://github.com/NoranBits/crawl4ai) | [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) | [7fc14a5a7156](https://github.com/NoranBits/crawl4ai/commit/7fc14a5a715636cebb0cb1620be55b292f3db910) | v0.9.6 stable; reference only, no installation or run |
| SurrealDB | [NoranBits/surrealdb](https://github.com/NoranBits/surrealdb) | [surrealdb/surrealdb](https://github.com/surrealdb/surrealdb) | [1b73f91bc12f](https://github.com/NoranBits/surrealdb/commit/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619) | Multi-model hybrid-memory candidate; source reference only, no installation or runtime connection |

Crawl4AI moved from v0.7.2 to the stable v0.9.6 release (fast-forward, 929 commits, no divergent fork commits). The earlier source experiment examined a different immutable v0.9.6 upstream snapshot; its measurements and line links remain historical evidence. Revalidate source and documentation against this exact commit if evaluating its code. Updates: review changes in the independent fork and upstream, approve desired commit, then update Raven's gitlink; don't track a floating latest branch. Preserve upstream licenses and notices. A separate proposed Huey fork is not created or integrated unless authorized.

[Builder experiment](../Knowledge-Builder/Builder-Experiment.md) · [Adapter contract](../Architecture/Builder-Operating-Contract.md) · [Root](../README.md)

PMB's source pin is a reference. Its SQLite/LanceDB architecture, adapter options and current lack of verified runtime connection remain in [PMB Backend Adapter](../Knowledge-Builder/PMB-Backend-Adapter.md).

## Pseudo Atlas – own Raven module
[Separate private repository](https://github.com/NoranBits/Pseudo-Atlas), native submodule at `References/Pseudo-Atlas`, pinned commit `26786f9b8709cccca29efa6384098d55c6ad1698`. Deterministic Python AST and Tree-sitter C++/TypeScript/TSX adapters; searchable, versioned dictionary with 55 categorized English linguistic templates and language-specific bindings; structured JSON, natural-language pseudocode and source maps. 28 isolated local tests passed at the preceding code-equivalent revision; shared and per-language dictionaries separate; bounded onboarding controller with host callbacks. [AI-neutral language onboarding and blind reconstruction workflow](Pseudo-Atlas/docs/LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md) documented; blind benchmark not run. Unknown syntax and missing bindings are explicit. No LLM calls, no live database or Raven runtime integration tested. Own independently developed proprietary module, not a fork. The license-only pin update preserves previously tested converter code; the private module is not licensed by Raven's Shield terms. Outside recipients need separate authorized access or a licensed distribution. Full semantic inference, cross-file dependency resolution, incremental rollup and memory adapter remain to build.


## SurrealDB – selected hybrid-memory design backend
Pinned at `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` by owner request. The public fork preserves upstream [BSL 1.1 terms](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE); the specific license grant restricts offering third-party database services with schema/table control. No private Raven code or records have been added to the fork. This is the selected design backend for canonical records, graph edges, lexical/vector retrieval; it is not an implemented PMB replacement. Recheck exact license and embedded capabilities before integration or distribution. See [database engine catalog](../Architecture/Database-Engine-Catalog.md).
