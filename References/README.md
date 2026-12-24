# Pinned upstream reference modules

Design references only. A submodule is a version-pinned Git link, not automatic installation, execution, scanning or authorization. The primary project's upstream libraries remain independent. Do not copy their full working tree into the Raven repository or publish private material.

| Module | Owner fork | Upstream | Pinned revision | Status |
|---|---|---|---|---|
| Crawl4AI | [NoranBits/crawl4ai](https://github.com/NoranBits/crawl4ai) | [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) | [e3281935bc1b](https://github.com/NoranBits/crawl4ai/commit/e3281935bc1b5a19847dd9ebc4169330b8ce8514) | Reference only; no run, installation or modification |

The pinned fork commit is not necessarily the newer upstream revision studied in the builder experiment. Revalidate source and documentation against this exact commit if evaluating its code. Updates: review changes in the independent fork and upstream, approve desired commit, then update Raven's gitlink; don't track a floating latest branch. Preserve upstream licenses and notices. A separate proposed Huey fork is not created or integrated unless authorized.

[Builder experiment](../Knowledge-Builder/Builder-Experiment.md) · [Adapter contract](../Architecture/Builder-Operating-Contract.md) · [Root](../README.md)
