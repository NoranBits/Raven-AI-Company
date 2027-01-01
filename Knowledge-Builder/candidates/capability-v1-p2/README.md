# Capability artifact P2 candidate

Status: isolated candidate, not approved, registered, or host-integrated. This is additive to capability-artifact v1. P1 remains unchanged. It covers one project-neutral knowledge record and one Agent Skill package; both logical IDs use the existing `raven_core.records.logical_id_for` algorithm with `kind=DATA`, `path=None`, and a stable artifact anchor. It does not change that algorithm, grant permissions, create a registry, or claim runtime enforcement.

## Decision and reuse

The Company `Record-Contract.md` already owns canonical knowledge identity and evidence policy; `Skill-Builder.md` already owns candidate packaging and review; `Architecture/Builder-Operating-Contract.md` owns staged validation. This pilot adds a versioned envelope for associating those records with a portable skill package, exact member hashes, rights/evidence state, and scope. It does not duplicate the canonical record schema. The lesson is the generic P0 rule: verify source and copy hashes before relying on evidence, and never promote unverified evidence.

The existing upstream Agent Skills format is used as a packaging reference. Pinned reference revision: `83021e2be457a9b6679148719c1f6074f0ad975e`; package/license boundaries observed in `References/agentskills` are Apache-2.0 for code and CC BY 4.0 for docs. No upstream text or code is copied into the candidate. Raven's stricter required `scripts/`, `references/`, and `assets/` directories are retained; the latter two have `.gitkeep` markers.

## Run

Use the already available Python runtime, from this directory:

```powershell
python -B -m unittest -v test_p2.py
python -B validator.py
```

The validator checks envelope shape, stable logical ID rules, content digest, exact source/member SHA-256 values, required proof, rights state, scope, package layout, and deterministic serialized output. Evidence, evaluation, and member paths must be relative and resolve to existing files within their declared roots before hashing. It rejects parent traversal and resolved symlink/junction escapes. It does not authenticate callers, enforce filesystem permissions, approve rights, or install/register a skill.

## Evaluation boundary

Deterministic checks include a valid candidate, near-miss scope, stale hash, missing proof, wrong scope, denied write intent, and repeatability. These are fixture-level contract tests. Held-out task quality and with/without-skill outcome comparison are **UNTESTED**; the rubric is in `references/evaluation-rubric.md`. Host enforcement, selection, and usage are **UNKNOWN/UNTESTED**.

