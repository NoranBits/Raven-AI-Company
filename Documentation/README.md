# Raven AI Company · Docusaurus

Local visual documentation. Generates a disposable searchable projection from the existing authoritative Markdown/JSON without changing them. The original visual style, colors, icons and arrows remain. The 21 visual nodes and 58 connections represent the extended design map: 17 logical modules and 40 core edges plus four cross-cutting annotations and 18 extra edges, not a running Raven implementation.

## Launch (Windows / Linux)

Node.js 20+ and Python 3 required. In the `Documentation` directory:

```sh
npm ci
npm run build
npm run serve
```

Open http://127.0.0.1:3000. First-time dependency installation requires internet; the built documentation runs locally without internet. No cloud publication, LLM calls or external search service.

The `build` folder is a standalone static edition. Serve without Node/npm from `build`: `python -m http.server 3000 --bind 127.0.0.1`.

## Sources and language

- Original Markdown/JSON, SVGs and English visual PDFs are taken from the local checkout. Source library and search work locally.
- `src/data/architecture-map.json` is the English visual projection, not a new canonical memory store. Stable node IDs refer to source contracts. The 17 core node rows and 40 core edges must match `Architecture/Architecture-Graph.json` exactly. Extend only the visual-only nodes/edges here; regenerate or synchronize the core rows from the canonical core graph after source-contract changes. Validate this invariant before building; the Hungarian projection is optional display text.
- English is the canonical documentation and default interface. The optional [Hungarian visual map](http://127.0.0.1:3000/hu/) uses a separately stored language data set; module reference pages and canonical Markdown remain English. There is no duplicate Hungarian AI instruction set.
- Generated output is ignored in Git and rebuilt from sources; historical Hungarian HTML/PDFs are preserved in Archive.

[Docusaurus documentation](https://docusaurus.io/docs)

## Offline Connection Atlas
[Download the generated connection audit snapshot and diagrams](Visual/README.md). Select nodes to explore references and backlinks; the snapshot is distinct from live runtime status.

### Refresh the generated Atlas

Run `python Documentation/scripts/generate_connection_atlas.py` from the repository root (Python 3 and Graphviz `dot`). It reads the exact committed Git revision, verifies the core/visual relationships and generates only `Documentation/Visual/` output. No LLM, memory engine, agent, or Raven runtime is invoked. The dedicated workflow refreshes it after approved public default-branch source changes; private repository CI is deliberately skipped to avoid automatic Actions-minute spending. For private work, regenerate locally after source changes and commit the derived visual output if desired. Neither path publishes the repository or changes canonical contracts.
