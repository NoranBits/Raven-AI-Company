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

Interpreter: existing CPython 3.11.18 binary at `C:\Users\nono\AppData\Roaming\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe`.

Command:

```text
python -m unittest tests.test_memory_live tests.test_operations_live -v
```

Result: 34 tests run, 4 passed, 0 failed, 30 skipped. The four passing tests are offline snapshot verifier cases; live database tests skipped because this Python 3.11 environment does not have the G2 SDK's native binary dependencies and no service was started. `git diff --check` passed.

This verifies the pure snapshot consistency checks and does not verify reads or restores against a live database. No service startup, network access, package change, provider call, or host activation occurred.

## Usage and context

Provider-reported usage was unavailable: input, cached input, output, and reasoning subset are UNKNOWN. Context peak is UNKNOWN. These are not estimated credits or billed usage.
