# Pinned upstream reference modules

Design references only. A submodule is a version-pinned Git link, not automatic installation, execution, scanning or authorization. The primary project's upstream libraries remain independent. Do not copy their full working tree into the Raven repository or publish private material.

| Module | Owner fork | Upstream | Pinned revision | Status |
|---|---|---|---|---|
| PMB AI | [NoranBits/pmb](https://github.com/NoranBits/pmb) | [oleksiijko/pmb](https://github.com/oleksiijko/pmb) | [0254fa12b6c0](https://github.com/NoranBits/pmb/commit/0254fa12b6c0918649743cebd7d1e629bcdf86f9) | Reference only; uninstalled, no runtime connection |
| Crawl4AI | [NoranBits/crawl4ai](https://github.com/NoranBits/crawl4ai) | [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) | [e3281935bc1b](https://github.com/NoranBits/crawl4ai/commit/e3281935bc1b5a19847dd9ebc4169330b8ce8514) | Reference only; no run, installation or modification |
| SurrealDB | [NoranBits/surrealdb](https://github.com/NoranBits/surrealdb) | [surrealdb/surrealdb](https://github.com/surrealdb/surrealdb) | [1b73f91bc12f](https://github.com/NoranBits/surrealdb/commit/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619) | Multi-model hybrid-memory candidate; source reference only, no installation or runtime connection |

The pinned fork commit is not necessarily the newer upstream revision studied in the builder experiment. Revalidate source and documentation against this exact commit if evaluating its code. Updates: review changes in the independent fork and upstream, approve desired commit, then update Raven's gitlink; don't track a floating latest branch. Preserve upstream licenses and notices. A separate proposed Huey fork is not created or integrated unless authorized.

[Builder experiment](../Knowledge-Builder/Builder-Experiment.md) · [Adapter contract](../Architecture/Builder-Operating-Contract.md) · [Root](../README.md)

PMB's source pin is a reference. Its SQLite/LanceDB architecture, adapter options and current lack of verified runtime connection remain in [PMB Backend Adapter](../Knowledge-Builder/PMB-Backend-Adapter.md).

## Pseudo Atlas – own Raven module
[Separate private repository](https://github.com/NoranBits/Pseudo-Atlas), native submodule at `References/Pseudo-Atlas`, pinned commit `9571b2a451f411fa018567b4e4e6357ea398e59b` (English README, AI-neutral START and development flow; converter code unchanged from prior pin, six local tests rerun and CLI JSON verified). Initial deterministic Python AST→JSON converter, separate source map, registry, CLI, six local unit tests plus CLI passed. No LLM calls by converter, no live database or Raven runtime integration tested. Unlike other reference forks, this is our own independently developed module; pinned here on owner's request. Other-language converters, semantic summaries, dependency resolution, incremental rollup and memory adapter remain to build. No new external dependency or installation.


## SurrealDB – hybrid memory candidate
Pinned at `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` by owner request. The public fork preserves upstream [BSL 1.1 terms](https://github.com/NoranBits/surrealdb/blob/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE); the specific license grant restricts offering third-party database services with schema/table control. No private Raven code or records have been added to the fork. This is a candidate for canonical records, graph edges, lexical/vector retrieval; it is not an implemented PMB replacement. Recheck exact license and embedded capabilities before integration or distribution. See [database engine catalog](../Architecture/Database-Engine-Catalog.md).
