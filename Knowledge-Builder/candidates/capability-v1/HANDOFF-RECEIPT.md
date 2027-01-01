# P1 candidate receipt

- **Status:** PARTIAL. Isolated candidate contract and validator complete; Draft 2020-12 meta-schema validation is UNKNOWN because no offline validator was installed. Host enforcement is UNTESTED.
- **Scope:** `Knowledge-Builder/candidates/capability-v1/` only. No existing active file, Game project, registry, permission, task board, `.raven`, or memory state edited.
- **Canonical mapping:** `logical_id` uses unchanged `raven_core.records.logical_id_for`; host grants remain in `raven_core.capabilities`.
- **Evidence:** `schemas/capability-artifact.json`; `validator.py`; four schema-valid examples in `examples/`; acceptance tests in `test_validator.py`.
- **Test:** `& 'C:\Users\nono\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest -v test_validator.py` — 14 passed, 0 failed.
- **Notable observations:** Draft omits task brief from top-level `oneOf`; its refs omit exact digest/scope; catalog status cannot grant authority. Candidate adds task-brief schema, bound refs, separate rights/evidence/compatibility, and a ceiling check. Details and limits are in `README.md`.
- **Usage:** UNKNOWN. No external calls, installs, builds, host tests, commits, or pushes.
