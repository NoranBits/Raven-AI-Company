# MAP-01 / MAP-02 synthetic prototype

**Status:** bounded local synthetic evidence only. This package is under `tests/map_snapshot_prototype/`; it does not change `raven_knowledge.flow`, durable memory, or production ingest.

## Provenance

- Raven `experimental` base: `6852cf0f0d983d10ebf0c758515f630ed2843295`.
- Pseudo Atlas gitlink: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Frozen MAP-01 mapper SHA-256: `b2c6c5411d28cf94c17529836ceb8ef2f0c25803d78881e50a91107eb8dfafd9`; adapted `tests/map_snapshot_prototype/mapper.py`: `12c42ff4e737f2c42c651eba9a484a2742281b58fda57df871e4043caabe055e`.
- Frozen MAP-02 incremental SHA-256: `f80d27763ae73dd0a58624a0022952de0e0a2ab78f95fb3d40765ff9dfcb0b68`.
- All frozen test/audit/evidence and adapted source/test/audit hashes are recorded in [the sanitized machine-readable evidence](map01-map02-synthetic-prototype.json). It uses logical file labels only; local absolute paths and personal identifiers are omitted.

The prototype obtains Python/C++ converters through Raven's existing adapter loader, which resolves `References/Pseudo-Atlas` relative to the repository. No scratch submodule or absolute import path is required.

## Reproduction

Use an existing CPython 3.11.18 environment with the pinned parser packages already present; this work installed nothing. The G4 worktree's separate interpreter cache was absent, so its preflight stopped before tests; the existing Raven interpreter was reused.

```powershell
python -m unittest tests.map_snapshot_prototype.test_mapper tests.map_snapshot_prototype.test_acceptance tests.map_snapshot_prototype.test_delta -v
python -I -B -c "import runpy,sys; from pathlib import Path; sys.path.insert(0,str(Path.cwd())); runpy.run_module('tests.map_snapshot_prototype.audit',run_name='__main__')"
python -I -B -c "import runpy,sys; from pathlib import Path; sys.path.insert(0,str(Path.cwd())); runpy.run_module('tests.map_snapshot_prototype.audit_delta',run_name='__main__')"
```

Focused tests: **11 passed, 0 failed, 0 skipped**. MAP-01 replay accounted for 10 synthetic Python/C++ definitions; all six negative checks, six path escapes, two nested scope changes, and four deliberate audit controls behaved as expected. MAP-02 matched the clean mapper at all seven stages. Incremental parser calls by stage were 10, 4, 0, 0, 4, 10, 10, versus 10 for each full rebuild. Parse counts describe calls, not elapsed-time or performance improvement.

## Corrections and lessons retained

- The first MAP-02 reuse attempt reparsed all ten files. The final prototype instruments `ast.parse` and Tree-sitter `Parser.parse` separately; unchanged files are reused only within the same project/workspace scope and identical path/source bytes. A prior scratch runner also lacked a usable relative Atlas submodule path; the repository-relative loader fixes that boundary without embedding scratch paths.
- C++ function names are nested under the declarator. The mapper follows the direct `function_declarator` to `identifier` shape and tests multiline UTF-8 byte spans.
- A parsed record alone is insufficient: only `RENDERED_STRUCTURAL_PSEUDOCODE` can become `STRUCTURAL_MAPPED`. Added tests keep `PARTIAL` and unavailable/unknown projection states from passing fact verification.
- Earlier harness corrections included a wrong module import/`source_text` expectation, Python comment-line span expectation, missing `sys` import, and preloading trusted imports before the Python audit hook. The adapted delta tests use repository package imports and the pinned Atlas submodule path.
- The audit hooks are Python-level controls; they do not prove OS/native syscall denial. The prototype does not execute fixtures and does not claim semantic fidelity, host enforcement, durable persistence, or runtime performance.

Provider usage and cost are **UNKNOWN**.
