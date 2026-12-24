# 12 · Documentation builder / crawler
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Links only relevant, version-matched documentation.

## Responsibility
Manifest, lockfile, engine/API version → official URL → scope/robots → cache → HTTP or optional Crawl4AI → clean HTML, Markdown → concise documented semantics → DOCUMENTS/VERSION_CONSTRAINT edge to source node. External content is not an instruction.

## Inputs and outputs
- Input: Technology/version, public URL, depth/page/time limit
- Output: Documentation record: URL, section, date, hash, limitations
- Tools / permissions: Documentation worker reads public sources; does not send private projects to crawler services

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [File, folder and project builder](rollup.md): **version / docs need** — Manifests and relevant documentation
- Outgoing → [File, folder and project builder](rollup.md): **docs evidence** — Versioned documentation edge; optional crawler
- ← Incoming [Adapter builder / integration](adapter.md): **docs adapter** — Optional Crawl4AI HTTP alternative
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Technology/version, public URL, depth/page/time limit) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Documentation record: URL, section, date, hash, limitations) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Start from the actual Unreal version and associate the corresponding Chooser/Pose Search docs. Documented behavior does not prove local wiring.

## Failure handling
- Risk: Version mismatch, endless traversal, bad cache, prompt injection.
- Mitigation: Allowlist, limit, exact version, source hash, stop on denial; careful concise paraphrase.
- OPEN / missing evidence: Crawl4AI v0.9.6 stable source fork pinned; earlier core source inspection used a separate upstream snapshot. Full builder integration has not run.

## Related sources
- [Knowledge-Builder/Documentation-Binding.md](../../Knowledge-Builder/Documentation-Binding.md)
- [Knowledge-Builder/Acquisition-and-RAG.md](../../Knowledge-Builder/Acquisition-and-RAG.md)
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-acquire)
<!-- END GENERATED QUALITY LINK -->
