# 16 · Adapter builder / integration
[↑ Architecture index](../README.md) · [Root README](../../README.md) · [Docusaurus visual view](../../Documentation/README.md)

**DESIGN ONLY / NOT RUNNING.** Verified process for incorporating tools.

## Responsibility
Inspect target, obtain official API/MCP docs, define input/output contract. Select candidate, seek authorization, test connection and record import/readback using isolated data, register only verified adapter. Python is one possible builder language due to PMB/Crawl4AI and parser libraries; contracts remain language-independent.

## Inputs and outputs
- Input: Scope, capability inventory, API version, rule, test fixture
- Output: Adapter contract, capability status, import/readback proof
- Tools / permissions: Designated integration worker only after approved installation/write

## Connections

<!-- BEGIN GENERATED CONNECTIONS -->
- ← Incoming [Organization builder](structure.md): **capability contract** — Builder plans integration and checks adapter
- Outgoing → [Raven Memory Engine](memory.md): **validated import** — Authorized idempotent adapter
- Outgoing → [Vector index / alternative database](vector.md): **index capability** — Optional index replacement for measured gap
- Outgoing → [Documentation builder / crawler](acquire.md): **docs adapter** — Optional Crawl4AI HTTP alternative
<!-- END GENERATED CONNECTIONS -->

## Runtime question graph (contract, not implementation)
1. Is current, scoped input complete? (Scope, capability inventory, API version, rule, test fixture) If no, exact targeted question; retrieve current canonical record before new model call.
2. Is an approved deterministic procedure sufficient? If not, choose smallest authorized additional retrieval/reasoning/action with named evidence gap and reserved budget.
3. Is the expected output verified? (Adapter contract, capability status, import/readback proof) Save actual evidence, scope, revision, ID, status and resource accounting; no-progress, conflict, authority or budget stop/checkpoint.
4. Escalate only unresolved necessary decisions to parent/actual owner. Do not copy entire histories or spawn a new unit to bypass a limit.

## Example (hypothetical, not executed)
PMB adapter enumerates capabilities, verifies version, writes and reads a sample in an approved test. If typed records are unsupported, design a canonical store instead of guessing.

## Failure handling
- Risk: Automatic installation, wrong schema, expensive model call.
- Mitigation: Read-only discovery, version pin, dry run, explicit approval, minimal test, rollback.
- OPEN / missing evidence: Python and concrete adapter design remain proposals; PMB interface and multi-device operation unverified.

## Agent Host boundary
Use the [Agent Host Contract](../../Organization/contracts/Control-Plane.md#agent-host-contract-provider-neutral) for real and mock host implementations. Register a live host only after its own independent positive and negative capability tests; mock success is not live proof.

## Related sources
- [Knowledge-Builder/Builder-Experiment.md](../../Knowledge-Builder/Builder-Experiment.md)
- [Knowledge-Builder/Record-Contract.md](../../Knowledge-Builder/Record-Contract.md)
- [Organization/prompts/03-Knowledge-Mapper.md](../../Organization/prompts/03-Knowledge-Mapper.md)

<!-- BEGIN GENERATED QUALITY LINK -->
[Module quality checks](../Quality-Guide.md#module-adapter)
<!-- END GENERATED QUALITY LINK -->
