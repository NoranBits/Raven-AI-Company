# Raven G6 Timing Correction and Reproducible-Environment Proposal

## Record identity

- Tested source revision: `fb5f2712d71097e6a49a3cf9ff86c6a833636445`
- Previous evidence checkpoint: `e3bf6cd738909c53ed10c61704c64cca020df949`
- Experimental branch: `noranbits-exp/builder`
- Scope: evidence and read-only setup analysis only; no source edit, install, binary, public change or access expansion.

## G6 timing correction

The focused 7-test command was reported with two separate durations:

- unittest runner wall time: `0.099s`
- Copilot tool-card duration: `24.5s`

These are different measurements:

- `0.099s` is the unittest runner's reported test-run wall time.
- `24.5s` is tool-card duration and is not a process-wall-time endpoint or test CPU time.
- UTC start/end, monotonic process duration and the portion attributable to model/tool overhead remain **UNKNOWN**.
- Tool-card duration must not be converted into test CPU time or cache savings.

Module consistency command timing remains **UNKNOWN**; output was `changed=0` only.

## Existing setup evidence

No repository-defined environment manifest was found:

- `.python-version`: absent
- `.tool-versions`: absent
- `pyproject.toml`: absent
- `requirements.txt` / `requirements-dev.txt`: absent
- `Pipfile`, `poetry.lock`, `uv.lock`: absent
- `environment.yml`: absent
- `Dockerfile`, `docker-compose.yml`: absent
- `.devcontainer/devcontainer.json`: absent

Existing CI evidence:

- `.github/workflows/connection-atlas.yml`
  - Public GitHub runners only.
  - `ubuntu-24.04`.
  - Uses `python3` and `unittest`/documentation scripts.
  - `actions/checkout` is pinned to an exact commit SHA:
    `11bd71901bbe5b1630ceea73cf27597364c9af683`.
  - Submodules are disabled.
- `.github/workflows/license-transition.yml`
  - Public scheduled runner condition.
  - Uses default `python3` with repository scripts.
  - Submodules are not initialized.

No existing manifest pins the Python interpreter or third-party Python packages.

## Submodule pins

The repository defines exact Gitlinks:

| Reference | `.gitmodules` URL | Gitlink revision |
|---|---|---|
| `References/Crawl4AI` | `https://github.com/NoranBits/crawl4ai.git` | `7fc14a5a715636cebb0cb1620be55b292f3db910` |
| `References/PMB` | `https://github.com/NoranBits/pmb.git` | `0254fa12b6c0918649743cebd7d1e629bcdf86f9` |
| `References/Pseudo-Atlas` | `https://github.com/NoranBits/Pseudo-Atlas.git` | `7f4dd29730a9a06b094765748c401f114e9e806a` |
| `References/SurrealDB` | `https://github.com/NoranBits/surrealdb.git` | `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619` |

`git submodule status` showed each path as uninitialized (`-` prefix). Exact Gitlink revisions are present in the index. This is a setup gap, not a branch corruption.

## Smallest proposed reproducible environment

This is a proposal only; no file or runtime is created now.

1. Add `.python-version` with the audited local/runtime version `3.12.7`.
2. Add a minimal `pyproject.toml` for project metadata and test configuration. Initially use only the standard library; do not declare third-party dependencies unless their exact packages, versions and licenses are audited.
3. Keep submodules pinned as Gitlinks, not floating branches:
   - `git submodule update --init --checkout -- ReferencePath`
   - Do not recursively initialize every reference merely because a submodule exists.
4. In CI, use an exact audited setup-python action commit SHA and run `3.12.7`; record the action SHA in the repository instead of a floating major tag.
5. Add a setup/readme command that is deterministic and read-only for validation:
   - `git submodule update --init --checkout -- References/Pseudo-Atlas`
   - `python -m unittest discover -s tests -v`
   - `python Documentation/scripts/generate_module_views.py --check --links`
6. Before activating SurrealDB or Pseudo Atlas runtime integration, add separate exact pinned SDK/engine/package versions and lock them; no package is adopted merely from an existing source reference.
7. Update pinned versions only through a reviewed change:
   - exact old/new commit or package version;
   - license and notice review;
   - affected positive/negative fixtures;
   - link/index/status regeneration;
   - approval and evidence.

Acceptance criteria:

- A clean checkout establishes the same Python interpreter version.
- Submodule initialization selects only the explicit approved pin.
- Existing no-dependency deterministic tests pass.
- CI uses exact action and interpreter versions.
- Changing a pinned version changes a reviewed diff and requires dependent fixture reruns.
- No live database, network, external service or private source is required for baseline setup.

## Rejected simpler approaches

- Installing packages globally: not reproducible or isolated.
- Using a floating `python3`: resolves differently across runner/host versions.
- Initializing every submodule: unnecessary external code and uncertain runtime prerequisites.
- Using Docker before the engine/SDK/license is verified: adds an unmeasured runtime and image maintenance layer.
- Installing SurrealDB now: prohibited in this walkthrough and not license/SDK verified.

## Gap assessment

- **Medium:** no interpreter manifest exists; add `.python-version` and CI setup pin.
- **Medium:** no Python dependency lockfile exists; baseline currently appears dependency-free, so an empty/standard-library-only manifest is preferable until an actual dependency is justified.
- **Medium:** submodules are documented but uninitialized in this worktree; setup should initialize only selected references.
- **Low:** workflow action SHAs are already part of one pattern, but setup-python is not presently used or pinned.

## Usage session reading

Post-G6: 5.91 session credits, +0.79 from 5.12.
Rounded session totals: 5.7M input, 5.2M cached, 29.8K output, 7.6K reasoning.
Plan under 1%.

These remain aggregate session values, not setup, test, or per-fixture measurements.
