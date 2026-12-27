# Deterministic Atlas UNKNOWN registry

`raven_knowledge.unknowns` collects unsupported or unverifiable Python and C++ source cases into a local JSON Lines registry. It reads only the explicitly selected project-relative files, uses the pinned Pseudo Atlas parser and the language exporter, and never executes analyzed source or calls an AI service.

Run it from the Raven repository with an explicit project scope and immutable revision:

```powershell
python -m raven_knowledge.unknowns --root <project-root> --project <project-id> --workspace <workspace-id> --revision <immutable-revision> src/file.py src/file.cpp
```

The default output is `<project-root>/.raven/atlas/unknowns.jsonl`. Pass `--output <path>` to select another registry file. Selected files must be within manifest `source_roots`, must not match manifest ignore or protected-file rules, and must use a supported Python or C++ extension. The manifest project ID must match `--project`.

Each group is keyed by language, stable reason code, parser version and exporter ruleset version. Occurrences retain project, workspace, path, revision and source SHA-256. A source location is included only when the collector reparses the exact bytes and verifies the exporter evidence against that parser record and byte range. Parse, scope or exporter-binding failures have no verified location. Source text and comments are never copied to the registry; C++ PARTIAL action lists are not treated as complete output.

Repeated collection is idempotent. Exact occurrences are deduplicated, distinct locations and revisions remain, and a collection with the current project/workspace/revision marks older matching occurrences `STALE`; occurrences from other project/workspace scopes are `OUT_OF_SCOPE`. Rows, groups and occurrence IDs use deterministic ordering and the merged registry is replaced atomically. The JSON Lines file is local evidence, not a signed store: edits are structurally validated on read, but the registry itself does not provide cryptographic authenticity.
