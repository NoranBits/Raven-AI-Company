---
name: evidence-hash-check
description: Verify that an evidence manifest's source and preserved copy match their recorded SHA-256 digests before using or promoting the evidence. Use for bounded integrity checks; stop on missing, stale, or out-of-scope proof.
---

# Evidence hash check

1. Read the manifest and confirm the task's authorized scope and the exact source and copy paths.
2. Run `scripts/verify_manifest.py` against the supplied manifest. It only reads files and reports deterministic results.
3. Treat missing files, digest mismatches, invalid paths, or absent proof as a failed check. Do not repair, overwrite, or promote evidence as part of verification.
4. Report each checked path, expected and observed digest, result, and any unknown rights or scope. A matching digest proves byte equality only; it does not prove authenticity, rights, meaning, or authorization.

Read `references/p0-integrity.md` for the evidence boundary. Use `assets/fixtures/manifest.json` only as a harmless fixture. This skill does not grant filesystem access or permission to write.
