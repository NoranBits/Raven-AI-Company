# Capability v2 selection — isolated Part B candidate

Part B adds a deterministic task-scoped projection over explicitly supplied nominations. It reuses Part A's P1/P2 linker and its synthetic external-lock check. It does not create a registry, retrieval engine, grant, active matrix, host adapter, agent, or dispatch path.

## Inputs and result

- `request.schema.json` describes one peer/requester and goal, explicit project/revision and metadata-root allowlist, one exact role ref, a bounded nomination list, a context budget, and a digest-anchored Part A bundle/lock pair.
- `tool-map.schema.json` keeps declared, mapped, observed, and authorized tool state separate. Each observation expires and names evidence and grant refs. The validator reads none of those refs or invokes tools; it checks the supplied synthetic structure only.
- `receipt.schema.json` describes a stable selection/adaptation/gap/block decision. Every result has `authorizes: false` and `dispatches: 0`.
- `fixtures/request.json` and `fixtures/tool-map.json` use the Part A generic P0 hash-integrity fixture. The explicit discovery index entry is metadata only; its `path` is never opened. The “synthetic-admitted-fixture” label is an untrusted test projection backed by Part A's fixture lock, not real approval.

The caller supplies nominations already filtered to the task. This code does no directory scan, vector ranking, semantic similarity, or automatic discovery. The CLI reads inputs only from this candidate's fixture directory. It validates one explicitly allowlisted Part A sibling bundle, then resolves exact typed refs. A partial fit yields a bounded adaptation request; no fit or candidate-only metadata yields a bounded gap; neither is dispatched. A duplicated/equal nomination is ambiguous. Project scope and revision, Part A artifact digests, fixture rights/evidence, role ceiling, tool observation freshness and grant ref are checked before a positive result.

Tool state remains distinct: outside role ceiling or observed-but-ungranted is `BLOCKED_AUTHORITY`; missing, expired, or unsupported host observation is `BLOCKED_HOST`. Even the positive synthetic tool-map fixture is not a real grant. `REUSE` only means the supplied, synthetic fixture inputs passed these structural checks.

## Run offline

From this directory with the existing Python 3.11 runtime:

```powershell
& 'C:\Users\nono\AppData\Roaming\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe' -B -m unittest -v test_selection.py
& 'C:\Users\nono\AppData\Roaming\uv\python\cpython-3.11.18-windows-x86_64-none\python.exe' -B selector.py fixtures/request.json fixtures/tool-map.json
```

The selector only opens its explicit Part A bundle/lock and declared artifact paths under that sibling fixture root. It never follows the metadata-only discovery path. Held-out capability quality, project index authenticity, human admission, live host/tool enforcement, and actual task use are untested or unknown. See `HANDOFF-RECEIPT.md` and `SHA256SUMS.txt`.
