# 10 · Pseudo Atlas / pseudocode builder
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

![Pseudo Atlas – source code, made readable](pseudo-atlas-banner.png)

**ISOLATED CONVERTER TESTED / RAVEN RUNTIME NOT RUNNING.** The lowest-level knowledge builder derives structured linguistic pseudocode from syntax. Python AST and Tree-sitter C++/TypeScript/TSX use a shared English dictionary with categorized operation templates and separate language dictionaries; see [current isolated evidence](../../CONTINUE.md). The bounded onboarding controller is implemented with host callbacks; the source-order comment projection and stable self-inventory questions are isolated-tested. Live blind reconstruction is not run. Unknowns remain explicit; deeper semantics require evidence.

## Responsibility
Capture a fixed snapshot, then parse each file and symbol (e.g. Tree-sitter or language parser). Block pseudocode preserves order, conditions, branches, loops, early exits, error states, side effects and source spans. It does not generate executable game code.

## Inputs and outputs
- Input: Source snapshot, blocks, language, parser, exact span
- Output: Structured pseudocode record, evidence, status
- Tools / permissions: Source-readable worker, parser; LLM only for semantic explanation

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Agent / worker unit](agent.md): **source discovery** — Assigned builder worker
- Outgoing → [File, folder and project builder](rollup.md): **pseudocode → summary** — Bottom-up from child records
- ← Incoming [Hybrid RAG / graph / search](retrieval.md): **source reference** — Targeted source check if results insufficient
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Source snapshot, blocks, language, parser, exact span) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Structured pseudocode record, evidence, status) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Example: read weight; if missing, flag it or use a fallback; follow actual code conditions. Do not invent a Raven formula.

## Failure handling
- Risk: Lost loop or side effect; unresolved dynamic call.
- Mitigation: Branch-level source checks, separate parser and semantics, UNKNOWN for unproven links.
- OPEN / missing evidence: Complete source coverage, additional adapters, semantic fidelity, rollup and memory integration remain to be measured.

## Related sources
- [Knowledge-Builder/Builder-Prompt.md](../../Knowledge-Builder/Builder-Prompt.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-pseudo)
<!-- END GENERATED QUALITY LINK -->
