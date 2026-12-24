# 11 · File, folder and project builder
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Bottom-up summaries of summaries.

## Responsibility
Pseudocode records → function summary → file summary → files in folder → parent folder → root. Preserve child IDs, source reference and coverage at every level. Separate cross-references: file A calls/reads/writes B in another folder. Physical tree differs from dependency graph.

## Inputs and outputs
- Input: Validated child records, parent tree, cross-folder relations
- Output: Folder/system summary and typed edges
- Tools / permissions: Builder worker: own snapshot, exact source and symbol query only

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Pseudo Atlas / code interpretation](pseudo.md): **pseudocode → summary** — Bottom-up from child records
- Outgoing → [Documentation builder / crawler](acquire.md): **version / docs need** — Manifests and relevant documentation
- ← Incoming [Documentation builder / crawler](acquire.md): **docs evidence** — Versioned documentation edge; optional crawler
- Outgoing → [Raven Memory Engine](memory.md): **validated record** — Tree, pseudocode, graph edges, source
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Validated child records, parent tree, cross-folder relations) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Folder/system summary and typed edges) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
Hypothetical: Movement summarizes CMC state, Animation summarizes animation input, with a verified FEEDS relation between relevant symbols. No assertion about actual Raven wiring.

## Failure handling
- Risk: Summary loses evidence; deleted file remains.
- Mitigation: Hash diff, child ID/coverage, rebuild affected parent and graph neighbor; mark stale.
- OPEN / missing evidence: Full import and automatic incremental refresh have not run.

## Related sources
- [Knowledge-Builder/README.md](../../Knowledge-Builder/README.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-rollup)
<!-- END GENERATED QUALITY LINK -->
