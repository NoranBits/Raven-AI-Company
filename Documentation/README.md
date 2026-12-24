# Raven AI Company · Docusaurus

Local visual documentation. Generates a disposable searchable projection from the existing authoritative Markdown/JSON without changing them. The original visual style, colors, icons and arrows remain. The 21 modules and 45 connections represent the extended design map, not a running Raven implementation.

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
- `src/data/architecture-map.json` is the English visual projection, not a new canonical memory store. Stable node IDs refer to source contracts.
- English is the canonical documentation and default interface. The optional [Hungarian visual map](http://127.0.0.1:3000/hu/) uses a separately stored language data set; module reference pages and canonical Markdown remain English. There is no duplicate Hungarian AI instruction set.
- Generated output is ignored in Git and rebuilt from sources; historical Hungarian HTML/PDFs are preserved in Archive.

[Docusaurus documentation](https://docusaurus.io/docs)
