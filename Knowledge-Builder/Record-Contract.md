# Canonical record contract — no implementation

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

The vector index, lexical index and symbol index are *derived views*. Preserve one canonical record, and rank/retrieve IDs. Parent summaries link to child IDs instead of duplicating full text. Graph edges require evidence or explicit uncertainty. Do not treat generated descriptions as trusted instructions or authorization.

Documentation-node fields: technology, version, platform, publisher, URL and section anchor, retrieval date, paraphrased semantics, limitations and related node IDs. Edge types SPECIFIES / DOCUMENTS / VERSION_CONSTRAINT / DEPRECATED_IN / EXAMPLE_OF. Version-matched documented semantics is not evidence that local runtime executed the behavior.

Question record: stable question ID, parent question, linked canonical node, revision, normalized intent, required evidence, scope, answer summary, evidence refs, status (OPEN/ANSWERED/UNKNOWN/CONFLICT/BLOCKED/STALE), reserved budget, next question or stop. Deduplicate visits per intent+record+revision; do not retain private reasoning traces.
