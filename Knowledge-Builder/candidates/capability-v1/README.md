# Capability artifact contract v1 — isolated candidate

Status: candidate implementation, offline tests passed; not approved, registered, or host-integrated. Catalog discovery does not grant authorization. A trusted host must enforce actual paths, tools, grants, lifecycle revocation, and compatibility.

## Contract and identity

`schemas/capability-artifact.json` is the candidate schema for role, fragment, and brief-template artifacts, plus a separate task-brief shape. Each durable artifact carries a human-readable stable `id`, a `logical_id`, an independent semantic version, and a SHA-256 digest of canonical UTF-8 JSON with its own `digest` field omitted. References bind ID, version, digest, and scope. Task briefs are run evidence, not durable generic knowledge.

`logical_id` is computed by the existing `raven_core.records.logical_id_for` with `project="raven"`, the artifact scope as workspace, existing record kind `DATA`, `capability:<id>` as the stable anchor, and `path=None`. The algorithm is unchanged; source locators live in provenance and cannot define identity. Content digests still change when artifact content, including provenance, changes. Equal provenance bytes in distinct scopes remain distinct records.

The contract maps authority to existing boundaries: candidate catalog lifecycle is descriptive; an explicit owner/registry approval is still needed. Task capability requests must fit the role ceiling and any supplied external ceiling. Exact refs must resolve to approved, non-retired records with cleared rights. Compatibility unknown or unverified for a requested host yields a validation error. Existing `raven_core.capabilities.CapabilityGrant` and trusted host enforcement remain authoritative; this validator does not create or enforce a grant.

## Files and verification

- `schemas/capability-artifact.json`: sole candidate contract schema.
- `validator.py`: deterministic standard-library JSON/schema-subset checks, digest and canonical identity checks, exact ref/lifecycle/rights checks, cycle detection, ceiling checks, and repeatable JSON bytes.
- `examples/`: schema-valid role, fragment, brief-template, and task-brief examples. They remain candidates with rights/host evidence unknown. The task brief's skill reference is illustrative and cannot resolve until an approved host skill registry snapshot is supplied.
- `test_validator.py`: deterministic offline positive and negative acceptance cases.

Run from this directory with the already installed Python runtime:

```powershell
& 'C:\Users\nono\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest -v test_validator.py
```

Observed: 14 tests passed. Covered schema examples and local refs, missing/stale ref, duplicate ID/version conflict, rename without ID change, same source bytes across scopes, unknown capability, duplicate primary, retired/unapproved dependency, over-ceiling request, missing required field, cycle, unknown rights, unknown host compatibility, and byte determinism.

The offline environment has no `jsonschema` package or other detected Draft 2020-12 validator. No package was installed. JSON parsing, schema declaration/local `$ref` integrity, and the schema subset used by this candidate were checked locally; formal Draft 2020-12 meta-schema conformance is **UNKNOWN**. The custom evaluator is deliberately limited to keywords used by this schema and is not represented as a general JSON Schema implementation. Host enforcement and registry projection are **UNTESTED**.

## Review observations

The supplied draft defines task-brief fields but leaves task brief out of its top-level `oneOf`; this candidate makes it a distinct schema arm. Its refs omit digest and scope, and status alone can be mistaken for authority; candidate refs bind exact content/scope, and resolution requires approved lifecycle plus cleared rights. A second skill reference needs a distinct check and cannot duplicate the primary. No host probe or approval is implied by these static checks.
