# Raven AI Company · Docusaurus

Local visual documentation. Generates a disposable searchable projection from the existing authoritative Markdown/JSON without changing them. The original visual style, colors, icons and arrows remain. The extended design map is generated from the core graph and cross-cutting annotations, not a running Raven implementation.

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
- [Module onboarding](../Architecture/Module-Onboarding.md): the canonical graph and visual-only extras define topology once; the optional translation overlay contains display text only. `architecture-map.json` and `architecture-map.hu.json` are generated, never edited by hand. Docusaurus and the Connection Atlas use the same generator. Counts are calculated from the data.
- English is the canonical documentation and default interface. Alternative display layers are non-authoritative.
- Disposable build output is ignored in Git. Committed generated views are replaced in place; Git history preserves prior revisions without new archive copies. Existing historical HTML/PDFs remain in Archive.

[Docusaurus documentation](https://docusaurus.io/docs)

## Offline Connection Atlas
[Download the generated connection audit snapshot and diagrams](Visual/README.md). Select nodes to explore references and backlinks; the snapshot is distinct from live runtime status.

### Refresh the generated Atlas

Run `python Documentation/scripts/generate_module_views.py` to refresh generated Markdown and visual maps; use `--check` to verify consistency. Then commit canonical and generated updates together. Run `python Documentation/scripts/generate_connection_atlas.py` from the repository root (Python 3 and Graphviz `dot`). It reads the exact committed Git revision, verifies the core/visual relationships and generates only `Documentation/Visual/` output. No LLM, memory engine, agent, or Raven runtime is invoked. The dedicated workflow refreshes it after approved public default-branch source changes; private repository CI is deliberately skipped to avoid automatic Actions-minute spending. For private work, regenerate locally after source changes and commit the derived visual output if desired. Neither path publishes the repository or changes canonical contracts.
