# G2 P1 review fixes

Date: 2026-12-26

## Scope and implementation

Branch: `noranbits-exp/telemetry-bootstrap`
Baseline: `d6456eb7af7f7964a3dc37e4056f4d43d50b8eb7`
Scope: the two confirmed G2 P1 findings in `surreal_port.py` and `operations.py`.

`SurrealMemoryPort.get_version` now requires exact project, workspace, and revision equality by default. `include_history=True` permits a different revision only for the same project and workspace. Existing history lookup methods remain separate.

`verify_snapshot` validates the envelope, collection shapes, canonical version identity, unique version/request/outbox/head/edge identities, exact head-to-version fields, one head per logical identity and revision, and all request/outbox/edge references. Verification runs before `restore_snapshot` performs its empty-store check or transaction. Immutable prior versions may share the identity's current head.

The exporter is not a transactionally frozen concurrent snapshot. Writers must be quiesced during export. Schema migrations and derived index maintenance remain separate procedures.

## Verification

Interpreter: existing ignored `.raven/cache/g3-semantic-venv/Scripts/python.exe` (CPython 3.11.18).

Command:

```text
python -m unittest tests.test_memory_live tests.test_operations_live -v
```

Focused G2 command: `python -m unittest tests.test_memory_live tests.test_operations_live -v` — 36 tests run, 6 passed, 0 failed, 30 skipped. Five passing cases validate snapshot structure and references; one offline scope test exercises `get_version`. Live database tests skipped because this Python 3.11 environment does not have the G2 SDK's native binary dependencies. No service was started.

Bounded discovery: `python -m unittest discover -s tests -p 'test_*live.py' -v` — 59 tests, 5 passed, 53 skipped, 1 failed. The failure is `test_real_repo_retrieval_live.RealRepoRetrievalLiveTests.test_fixed_questions_find_expected_source_with_allowlisted_keyword_search`: `tests/g3_real_repo_fixture.py` rejects a changed hash for `raven_knowledge/index.py`. This is an unrelated frozen G3 source-snapshot mismatch; no G3 fixture or source was changed.

This verifies the pure snapshot consistency checks and does not verify reads or restores against a live database. No service startup, network access, package change, provider call, or host activation occurred.

## Usage and context

Provider-reported usage was unavailable: input, cached input, output, and reasoning subset are UNKNOWN. Context peak is UNKNOWN. These are not estimated credits or billed usage.
