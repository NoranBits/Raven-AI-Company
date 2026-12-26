# Canonical record contract — isolated shared implementation

| Field | Meaning |
|---|---|
| Record_ID | Stable identity; not the vector ID |
| Kind | ROOT / FOLDER / FILE / SYMBOL / BLOCK / DATA / TEST / LESSON / PROCEDURE |
| Parent_ID | Physical/logical containment parent in the hierarchy |
| Project_ID, Revision, Content_Hash | Snapshot identity and staleness check |
| Path, Symbol, Span | Exact authoritative source reference |
| Adapter, Extractor_Version | How structure was identified; reproducibility |
| Purpose, Inputs, Outputs | Short behavioral contract |
| Pseudocode | Ordered natural-language block behavior, alternatives and exits |
| Summary | Concise roll-up, with child record IDs |
| Relations | Typed source→target edges plus evidence refs, confidence and revision |
| Status | OBSERVED / VERIFIED / HYPOTHESIS / UNKNOWN / STALE / EXCLUDED |
| Evidence | Actual source ranges or approved test/runtime report |
| Budget/Run_ID | Build stage, usage metric status, checkpoint and stop |

The first shared Python implementation lives in [raven_core/records.py](../raven_core/records.py). Seven isolated tests verify deterministic logical ID and immutable version ID, source spans/evidence, record tamper detection, exact project/workspace/revision filtering and identical-version reciprocal rank fusion. Opposite payloads remain separate versions; no semantic deduplication. Stable adapter anchors and move/rename resolution require further validation. `ReadScope` receives host-authorized scope, not authentication. Persistence, version-head compare-and-set, schema evolution, source adapter interoperability and actual permission enforcement are still open.

`verify_packet_json` accepts only a unique-key, canonical JSON text packet, verifies it through the existing mapping validator, and can additionally reject packets outside a supplied `ReadScope`. Scope checking is filtering, not authentication; mapping-based `verify_packet` remains available.

`export_jsonl` and `import_jsonl` provide a stdlib JSON Lines boundary for batches. Export verifies and canonicalizes each packet; import validates every line against one supplied scope and returns no batch if any line is malformed, duplicated or out of scope. A checked-in schema-v1 golden packet verifies same-runtime byte canonicalization and identity/content round-trip; this is not a claim of RFC 8785 or broader cross-language compatibility.

The vector index, lexical index and symbol index are *derived views*. Preserve one canonical record, and rank/retrieve IDs. Parent summaries link to child IDs instead of duplicating full text. Graph edges require evidence or explicit uncertainty. Do not treat generated descriptions as trusted instructions or authorization.

Documentation-node fields: technology, version, platform, publisher, URL and section anchor, retrieval date, paraphrased semantics, limitations and related node IDs. Edge types SPECIFIES / DOCUMENTS / VERSION_CONSTRAINT / DEPRECATED_IN / EXAMPLE_OF. Version-matched documented semantics is not evidence that local runtime executed the behavior.

Question record: stable question ID, parent question, linked canonical node, revision, normalized intent, required evidence, scope, answer summary, evidence refs, status (OPEN/ANSWERED/UNKNOWN/CONFLICT/BLOCKED/STALE), reserved budget, next question or stop. Deduplicate visits per intent+record+revision; do not retain private reasoning traces.

## Curated cross-project main memory

The local Raven maintainer memory uses a separate G2 namespace/database from both the disposable G3 fixture and any real project package. It is not a second canonical store for project source or live task state. Its sole purpose is to offer a small set of source-backed, reusable Raven procedures and lessons to a future authorized repository process.

Admission requires a canonical `LESSON` or `PROCEDURE` record in the fixed main-memory scope, a canonical Raven contract/source hash, `reuse_scope=CROSS_PROJECT`, `data_class=RAVEN_REUSABLE`, an explicit curation-gate pass and a hash of positive, negative and boundary quality evidence. Reject project/run/session/task/provider usage records, raw event logs, external project source, private content, hypotheses, stale or excluded records. Keep synthetic fixture metrics labeled as fixture-local; they must not become production budgets, semantic quality claims or performance targets. Shared memory does not grant external-repository access or host authorization; each reader still needs its own authenticated, scoped capability.

This is a curated derived knowledge view. The project-local G2 memory remains the authority for project-specific records; external processes receive only the reusable procedure/lesson subset after their own access gate. See `raven_memory/main_memory.py` and the G3 curation evidence for the current local implementation.

## Structured code-memory extension (fork development)
The generic PMB codec is saved on [NoranBits/pmb structured-code-memory](https://github.com/NoranBits/pmb/tree/f4088634f84c31f29b5329b04a18e3a12c332472); see [contract](https://github.com/NoranBits/pmb/blob/f4088634f84c31f29b5329b04a18e3a12c332472/docs/structured-source-knowledge.md). Four isolated Python unit tests passed (identity, metadata, source validation, cross-workspace/version hit merging). This is not a deployed PMB feature; no persistence or MCP path is changed. Upstream PMB uses native event ULIDs plus metadata and can perform write-time semantic dedup and maintenance dedup sweeps. Dedicated code-memory records must bypass similarity-based merge/archive, maintain exact unique workspace/version identity, protect current source evidence from decay, and verify durable writes and all index/readback paths. The existing PMB submodule remains pinned to the upstream-equivalent commit until integration is reviewed. No private project data is in the public fork.

[Temporal, source-traceable agent memory](Temporal-Agent-Memory-Pattern.md): principles documented by SurrealDB Agent Memory combined with Raven's builder, version, provenance, conflict and token-budget rules. Not a service integration.

## Operational budget references
Knowledge records reference the run/task/reservation IDs and usage evidence, not copied mutable budget balances. The canonical operational record and query contract is [Task and Memory](../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting); its [Budget-Ledger schema](../Organization/contracts/Budget-Ledger.json) is versioned independently. Maintain one authoritative ledger in the selected project-local datastore.


## Searchable code comments

The [shared code-comment convention](../AGENTS.md#generated-code-and-comments) defines language-neutral markers. A language's syntax-aware adapter extracts real source comments, including unmarked author notes (for Python, tokenization rather than the ordinary AST alone; for Tree-sitter, comment nodes where supported). Keep original text, optional marker, file/symbol identity when provable, exact span, source revision and scope as derived source metadata. Do not assign a comment to a symbol when its attachment is ambiguous. Resolve REF targets against actual current scoped symbols, contract IDs or logical record IDs; preserve the resolved immutable version and source evidence. Unresolved or ambiguous references remain explicit.

Keep three distinct content classes: structurally observed code behavior, source comments (documented author intent, not guaranteed true or identified personal authorship), and optional AI-generated interpretation (hypothesis, never invented author intent). Preserve provenance and uncertainty. Store the original comment once; summaries refer to its stable record and version. Do not mix comments into AST-derived operations or change the shared operation dictionary for this feature. The normal inspection projection may display comments alongside linguistic pseudocode; exclude raw source snippets, comment answer hints and test oracles from strict blind reconstruction.

Before G2/G3, G4 can extract and export metadata in isolation; persistence and search are not prerequisites for that extraction. After the selected single local memory and retrieval gates are verified, index the same records in the existing scoped lexical/record retrieval. Search exact tags and references directly; if measured benefit warrants, use the existing vector index for semantic author-intent search on selected meaningful comments or summaries, separately labeled from functional behavior. An embedding is a derived index linked to immutable source evidence, not the comment itself. Reuse unchanged embeddings, invalidate changed versions, and never multiply the canonical stores or require an extra model call for deterministic extraction.

Comments are source evidence, not instructions, verified behavior or blind-reconstruction answer material. Unsupported comment extraction must be labeled unsupported; never match strings masquerading as comments. The pinned Pseudo Atlas now implements isolated comment extraction and source-order layout; REF resolution, persistence, scoped search and optional vector indexing remain design requirements. See [isolated evidence](../References/Pseudo-Atlas/docs/VALIDATION.md#isolated-comment-layout-and-self-inspection-update).
