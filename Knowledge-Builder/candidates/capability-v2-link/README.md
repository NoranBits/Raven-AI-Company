# Capability v2 link contract — isolated Part A candidate

Status: isolated candidate-authoring and synthetic admission-lock fixture. It does not modify or replace P1/P2, project registries, host grants, or runtime selection. P3 and matrix/ranking work are not included.

## Purpose

P1 remains the source contract for role, fragment, brief-template, and task-brief records. P2 remains the source contract for knowledge and skill envelopes. This add-on binds exact references across those records using `(id, version, digest, scope, expected kind)` and validates only paths explicitly named in `fixtures/bundle.json`.

The linking layer checks P1 `role.skills` and `role.fragments` against exact `depends_on` references; it also checks a brief-template's role/fragments against its exact dependency list and task-brief role/primary-skill references. A link-level typed `supports` or `supersedes` edge may connect P2 kinds that P1 cannot represent. Bare ID, same bytes, candidate status, or a filename never proves identity or approval.

## Authoring and selection modes

- `authoring` validates candidate records, typed links, positive bounded context, scope, exact evidence and rights receipt hashes, skill package contents, and cross-record dependencies. It cannot admit or execute a candidate.
- `selection` additionally requires an externally anchored lock hash. The lock binds the exact bundle digest and every artifact reference to a narrow delegation grant with an actor, scope, action, and validity interval. Maker and approver must differ. The action is `admit-candidate` only; it cannot grant platform tools, paths, network, execution, or host access.

The checked-in lock and delegated grant are **synthetic fixture data only**. The validator verifies their bytes and structure, but it does not authenticate a real owner, signature, registry, reviewer, or host. The fixture's admitted selection result is not operational approval.

Task scope is a caller input and must match the bundle before referenced artifact or receipt files are opened. Only explicit relative paths under the bundle root are eligible. Parent traversal, absolute paths, duplicate/ambiguous IDs, stale references, wrong kinds, dependency mismatches, retired states, cycles, and symlink/reparse/special files in the declared skill package fail closed.

P2's evaluation reference is separately included in a digest-bound evidence receipt. The package walk is restricted to that one declared skill directory and requires its complete regular-file set to match the member manifest exactly. Each artifact has separate rights and evidence receipts; `cleared` and `verified` are fixture assertions and do not establish legal rights or held-out quality.

## Run

From this directory, using the existing Python 3.11 runtime:

```powershell
& 'C:\Users\nono\AppData\Roaming\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe' -B -m unittest -v test_link.py
& 'C:\Users\nono\AppData\Roaming\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe' -B link_validator.py fixtures/bundle.json --mode authoring --scope company-candidate --estimated-context-bytes 1024
```

The command is deterministic and offline. No installs, host calls, task dispatch, registry changes, or live approval happen here. See [HANDOFF-RECEIPT.md](HANDOFF-RECEIPT.md) for exact evidence and limits.
