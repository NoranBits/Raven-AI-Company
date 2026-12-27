# G4 C++ bounded semantic reconstruction check

## Scope and toolchain

- Baseline: `experimental` at `31eb5ac3fc76ad6e1921d41cfc3e60d55ab1a0fa`.
- Implementation under evaluation: `fb101b147e639f025e0744bd1cdcb61ecdf7bbf2` on draft PR #6.
- Pseudo Atlas: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Parser: Python 3.11.18, `tree-sitter==0.25.2`, `tree-sitter-cpp==0.23.4`.
- Compiler for both original fixtures and frozen reconstructions: MSVC 19.52.37032, `/std:c++20 /EHsc /W4`.
- Comparison: exact stdout bytes and integer process exit status; no newline normalization.

## Isolated reconstruction

The independent Luna context received the two semantic packets only. Dot's context readback recorded no source checkout access, file reads, or external retrieval in that reconstruction turn.

- Thread: `01a2b527-b7b2-7031-bf97-f4dc0c6efd9f`.
- Turn: `01a2b527-b83e-7f71-bde6-a02112b9ff66`.

| Case | Packet SHA256 | Original source SHA256 | Reconstruction SHA256 | Original / reconstructed stdout SHA256 | Exit codes | Result |
| --- | --- | --- | --- | --- | --- | --- |
| Hello | `de8681fd6836ca29c60fd65c3a8cdb5e8b8f12dc9bcbb81c64c9db53433509be` | `deafaaf157491900a8a32d02e9bf86c8d5e61485270dadc533cd7e4911aae9c0` | `5980117eb32b50d3bdcf54e9ddf48ce75eb71dd32a1fb0bc2c829199731c73f9` | `66b01763ad80316783341083c02317e7fdda4391e58cbf02f26f2a92257c5b92` / same | `0 / 0` | Exact raw bytes and exit match |
| Variant | `a513df5c8d84845a7cfe0d482bf686419d30c8ce9e35f2bab53dec7a152ecd66` | `5f0bf3cc313c737a73dd61ef0856457367bb4f7c2f8b3a78d58dae4cf3e4b6ed` | `249b566299191e732bc660b060552eb419e411dc6b3fd96664be707a17ab8ff4` | `92e8c614fdf6c0767e375e130a49ee7a5bfe96d4249b0d9c157d1a2df1b79fb2` / same | `0 / 0` | Exact raw bytes and exit match |

These two finite checks establish externally observable agreement only for the stated fixtures and the exporter's supported subset. They do not establish C++ language fidelity generally. No performance claim is made.

Full local run record: `C:/Users/nono/AppData/Local/Temp/RavenG4-Cpp-SemanticExport-20261226-6c8d9474a9bb4dcbbd6d78ac11b4a1ef/reconstruction-eval/results/blind-evaluation.json`.

## Source binding correction

A same-length mismatch probe paired an Atlas record parsed from literal `Alpha` (record hash `1ce4386f8eade4f67681223655415469d6483349686abf0b29b688d4229df863`) with source bytes containing `Omega` (supplied hash `bfd69339435b31d722fec85a3d78a1aba178d9f059313247586ab17a3d28e052`). Before correction, the exporter returned `READY` and emitted `Omega` while the syntax structure came from the other source revision.

The exporter now requires the record source hash to match the supplied bytes and every structural node to have a verifiable in-range source span. Missing/mismatched hashes or unavailable/invalid maps produce `PARTIAL` with an explicit `UNKNOWN` reason and no semantic output.

## Status and deferred hardening

G4 remains **PARTIAL** overall. The two exact fixture comparisons above passed for the bounded supported subset. The current source-binding guard proves byte identity and that spans are in range; it does not prove that an in-range span belongs to the intended parsed node. A swapped or otherwise wrong in-range source map, or malformed Atlas structure paired with matching source bytes, remains a deferred hardening case. No cryptographic AST integrity claim is made, and no further reconstruction was run for this checkpoint.

Focused command: `C:/Users/nono/Epic Games/Raven-AI-Company/.raven/cache/g3-semantic-venv/Scripts/python.exe -m unittest tests.test_g4_cpp_semantics -v` from the isolated G4 worktree, with `PYTHONPATH` set to its pinned Atlas submodule — **5 passed**. The suite covers two distinct literal values, ordered output and `endl` effects, comment/source-map separation, unsupported operands and escapes, and missing/mismatched source identity.
