# Deterministic Atlas UNKNOWN registry

`raven_knowledge.unknowns` collects unsupported or unverifiable Python and C++ source cases into a local JSON Lines registry. It reads only the explicitly selected project-relative files, uses the pinned Pseudo Atlas parser and the language exporter, and never executes analyzed source or calls an AI service.

Run it from the Raven repository with an explicit project scope and immutable revision:

```powershell
python -m raven_knowledge.unknowns --root <project-root> --project <project-id> --workspace <workspace-id> --revision <immutable-revision> src/file.py src/file.cpp
```

The only accepted output is `<project-root>/.raven/atlas/unknowns.jsonl`; `--output` may name that exact file but cannot redirect writes elsewhere. Selected files must be within manifest `source_roots`, must not match manifest ignore or protected-file rules, and must use a supported Python or C++ extension. The manifest project ID must match `--project`.

Each group is keyed by language, stable reason code, parser version and exporter ruleset version. Occurrences retain project, workspace, path, revision and source SHA-256. A source location is included only when the collector reparses the exact bytes and verifies the exporter evidence against that parser record and byte range. Parse, scope or exporter-binding failures have no verified location. Source text and comments are never copied to the registry; C++ PARTIAL action lists are not treated as complete output.

Registry v2 adds closed `origin_tag` and `cause_tag` values plus a separate `lead`. A lead is either a non-authoritative pointer to the exact versioned local ruleset, or `NONE`; it is never a solution or a status upgrade. Import, framework and library origins are not emitted without independently proven evidence. Every tag and lead is re-derived from the registered language/reason/ruleset mapping when a row is read, so edits or unknown values fail closed.

Example group row shape (digest IDs abbreviated here):

```json
{"schema_version":2,"collector_version":"raven-atlas-unknowns-v2","classification_version":"atlas-unknown-classification-v1","group_id":"<stable-sha256>","language":"python","reason_code":"OUTPUT_MUST_BE_ONE_BUILTIN_PRINT_WITH_FLUSH_TRUE","parser_version":"<pinned-parser-version>","ruleset_version":"python-print-output-v1","origin_tag":{"kind":"LANGUAGE_CORE","language":"python"},"cause_tag":{"kind":"UNSUPPORTED_OPERATION"},"lead":{"status":"POINTER_ONLY","kind":"VERSIONED_RULESET","ref":"raven_knowledge/python_semantics.py#RULESET_VERSION","version":"python-print-output-v1","authoritative":false},"revision_history":["fixture-r1"],"occurrences":[{"occurrence_id":"<stable-sha256>","project":"fixture","workspace":"local","path":"src/example.py","revision":"fixture-r1","source_sha256":"<source-sha256>","provenance_status":"BOUND","record_binding_status":"VERIFIED","location":{"status":"VERIFIED","node_id":"<parser-node-id>","syntax":"Call","span_utf8_bytes":[1,0,1,29]},"stale_status":"CURRENT"}]}
```

The reader accepts v1 JSONL and deterministically enriches it on the next write. Group and occurrence IDs keep the v1 identity formula; migration preserves occurrences and revision history. Exact occurrences are deduplicated, distinct locations and revisions remain, and a collection with the current project/workspace/revision marks older matching occurrences `STALE`; occurrences from other project/workspace scopes are `OUT_OF_SCOPE`. Rows, groups and occurrence IDs use deterministic ordering and the merged registry is replaced atomically. The JSON Lines file is local evidence, not a signed store: edits are structurally validated on read, but the registry itself does not provide cryptographic authenticity.
