# Raven Visual Guide

Run `python Documentation/scripts/generate.py` from the repository root and open the [Visual Guide](guide/index.html). Choose English or Hungarian inside the guide. The generated static pages work offline. Source links open the exact Git revision and need network access.

## GitHub Pages

The `guide/` directory is a self-contained static subtree with relative language navigation. The repository workflow uploads only this directory as the Pages artifact. To preview locally, open `guide/index.html` and select a language from the flag and code menu. Repository generation and validation use `python Documentation/scripts/generate.py` and `python Documentation/scripts/generate.py --check`.

The picker reads `Documentation/scripts/guide/locales.json`. Adding a locale requires its translated guide overlay, architecture map and bundled flag icon to pass the same generator checks.

The repository Pages source is set to **GitHub Actions**. This workflow runs only on qualifying pushes to `experimental` or a manual dispatch from `experimental`. It does not run for pull requests or this draft branch. The workflow builds and validates the guide, checks its public static files for local paths and credential-like strings, and uploads only the generated guide directory. This change does not deploy the site. Merge approval is still required before the `experimental` trigger can publish it.

## Historical Connection Atlas

Generated visual snapshot of `64be1a4ed22ceae432532e555135635053c29581`. Not live runtime status or a second canonical source.

- [Interactive HTML](Raven-Connection-Atlas.html) — download raw file and open offline.
- [Complete directed module map](Raven-Company-Connections.svg)
- [Generation gates](Raven-Generation-Gates.svg)

21 visual nodes · 58 directed edges · 8 generation gates · 88 embedded sources · 60 illustrative regression examples.

![Module map](Raven-Company-Connections.svg)

![Generation gates](Raven-Generation-Gates.svg)

Canonical sources: [architecture graph](../../Architecture/Architecture-Graph.json), [visual projection](../src/data/architecture-map.json), [generation plan](../../.raven/generation-plan.json), [current checkpoint](../../CONTINUE.md). Refresh with `python Documentation/scripts/generate_connection_atlas.py` from the repository root.
