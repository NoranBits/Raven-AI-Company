"""Deterministic, fail-closed checks for the isolated P2 artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
COMPANY_ROOT = ROOT.parents[2]
if str(COMPANY_ROOT) not in sys.path:
    sys.path.insert(0, str(COMPANY_ROOT))
from raven_core.records import logical_id_for

SCHEMA = "urn:raven:capability-artifact-extension:1"
ALLOWED_SCOPE = "company-candidate"
HEX = re.compile(r"^[a-f0-9]{64}$")


def canonical_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value):
    unsigned = dict(value)
    unsigned.pop("digest", None)
    return hashlib.sha256(canonical_bytes(unsigned)).hexdigest()


def resolve_scoped_file(base, relative):
    """Resolve an existing regular file below base without reading its bytes."""
    if not isinstance(relative, str) or not relative.strip():
        return None
    try:
        base_path = Path(base).resolve(strict=True)
        raw = Path(relative)
        if raw.is_absolute() or raw.drive or any(part == ".." for part in raw.parts):
            return None
        candidate = (base_path / raw).resolve(strict=True)
        if base_path not in candidate.parents or not candidate.is_file():
            return None
        return candidate
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _is_mapping(value):
    return isinstance(value, dict)


def validate(item, root=ROOT):
    errors = []
    if not _is_mapping(item):
        return ["MALFORMED_ARTIFACT"]
    try:
        validation_root = Path(root).resolve(strict=True)
    except (OSError, RuntimeError, TypeError, ValueError):
        return ["INVALID_ROOT"]

    required = {"schema", "id", "logical_id", "kind", "version", "digest", "scope", "status", "rights", "evidence_status", "provenance", "payload"}
    if set(item) != required:
        errors.append("FIELD_SET")
    if item.get("schema") != SCHEMA:
        errors.append("SCHEMA")
    kind = item.get("kind")
    if not isinstance(kind, str) or kind not in {"knowledge", "skill"}:
        errors.append("KIND")
    prefix = "skill" if kind == "skill" else "knowledge"
    artifact_id = item.get("id")
    if not isinstance(artifact_id, str) or not re.fullmatch(rf"[a-z0-9-]+:{prefix}:[a-z0-9]+(?:-[a-z0-9]+)*", artifact_id):
        errors.append("ID")
    logical_id = item.get("logical_id")
    if not isinstance(logical_id, str) or not HEX.fullmatch(logical_id):
        errors.append("LOGICAL_ID")
    elif kind in {"knowledge", "skill"} and isinstance(artifact_id, str) and isinstance(item.get("scope"), str):
        expected_logical = logical_id_for(project="raven", workspace=item.get("scope"),
                                           kind="DATA", anchor=f"capability:{artifact_id}", path=None)
        if logical_id != expected_logical:
            errors.append("NONCANONICAL_LOGICAL_ID")
    if not isinstance(item.get("version"), str) or not re.fullmatch(r"\d+\.\d+\.\d+", item["version"]):
        errors.append("VERSION")
    if item.get("status") != "candidate":
        errors.append("CANDIDATE_STATUS")
    if not isinstance(item.get("scope"), str) or item.get("scope") != ALLOWED_SCOPE:
        errors.append("WRONG_SCOPE")
    if item.get("rights") != "cleared":
        errors.append("RIGHTS_NOT_CLEARED")
    if item.get("evidence_status") != "verified":
        errors.append("PROOF_NOT_VERIFIED")

    prov = item.get("provenance")
    if not _is_mapping(prov) or set(prov) != {"source", "revision", "sha256", "rights_basis"} or not all(isinstance(prov.get(k), str) and prov[k] for k in ("source", "revision", "rights_basis")):
        errors.append("PROVENANCE")
    elif not isinstance(prov.get("sha256"), str) or not HEX.fullmatch(prov["sha256"]):
        errors.append("SOURCE_HASH_FORMAT")
    else:
        source = resolve_scoped_file(COMPANY_ROOT, prov["source"])
        if source is None:
            errors.append("MISSING_OR_OUT_OF_SCOPE_SOURCE")
        elif file_hash(source) != prov["sha256"]:
            errors.append("STALE_SOURCE")
    try:
        if item.get("digest") != digest(item):
            errors.append("STALE_DIGEST")
    except (TypeError, ValueError, OverflowError):
        errors.append("MALFORMED_ARTIFACT")

    payload = item.get("payload")
    if not _is_mapping(payload):
        return sorted(set(errors + ["MALFORMED_PAYLOAD"]))
    if kind == "knowledge":
        expected = {"claim", "conditions", "counterexample", "evidence_ref", "evidence_sha256", "producer"}
        if (set(payload) != expected
                or not all(isinstance(payload.get(k), str) and payload[k]
                           for k in ("claim", "counterexample", "evidence_ref", "producer"))
                or not isinstance(payload.get("conditions"), list)
                or not all(isinstance(value, str) and value for value in payload.get("conditions", []))):
            errors.append("KNOWLEDGE_PROOF")
        evidence = resolve_scoped_file(validation_root, payload.get("evidence_ref"))
        if evidence is None:
            errors.append("MISSING_OR_OUT_OF_SCOPE_EVIDENCE")
        elif not isinstance(payload.get("evidence_sha256"), str) or not HEX.fullmatch(payload["evidence_sha256"]):
            errors.append("EVIDENCE_HASH_FORMAT")
        elif payload["evidence_sha256"] != file_hash(evidence):
            errors.append("STALE_EVIDENCE")
    elif kind == "skill":
        expected = {"package_root", "members", "trigger", "non_goals", "proof_required", "evaluation_ref"}
        if (set(payload) != expected or payload.get("package_root") != "evidence-hash-check"
                or not isinstance(payload.get("trigger"), str) or not payload.get("trigger")
                or not isinstance(payload.get("non_goals"), list)
                or not all(isinstance(value, str) and value for value in payload.get("non_goals", []))
                or not isinstance(payload.get("proof_required"), list) or not payload["proof_required"]
                or not all(isinstance(value, str) and value for value in payload.get("proof_required", []))
                or not isinstance(payload.get("evaluation_ref"), str) or not payload.get("evaluation_ref")):
            errors.append("SKILL_ENVELOPE")
        skill_root = validation_root / "evidence-hash-check"
        if resolve_scoped_file(validation_root, payload.get("evaluation_ref")) is None:
            errors.append("MISSING_OR_OUT_OF_SCOPE_EVALUATION")
        try:
            resolved_skill_root = skill_root.resolve(strict=True)
            if validation_root not in resolved_skill_root.parents or not resolved_skill_root.is_dir():
                errors.append("PACKAGE_ROOT_OUT_OF_SCOPE")
                resolved_skill_root = None
        except (OSError, RuntimeError, ValueError):
            errors.append("PACKAGE_ROOT_MISSING")
            resolved_skill_root = None
        members = payload.get("members")
        if not isinstance(members, list):
            errors.append("MEMBERS_NOT_ARRAY")
            members = []
        required_paths = {"SKILL.md", "scripts/verify_manifest.py", "references/p0-integrity.md", "assets/fixtures/manifest.json"}
        seen_refs = set()
        seen_paths = set()
        listed = set()
        for member in members:
            if not _is_mapping(member):
                errors.append("MALFORMED_MEMBER")
                continue
            if set(member) != {"path", "sha256", "rights"}:
                errors.append("MALFORMED_MEMBER")
            rel = member.get("path")
            if not isinstance(rel, str):
                errors.append("MEMBER_PATH")
                continue
            if rel in seen_refs:
                errors.append("DUPLICATE_MEMBER_REF:" + rel)
                continue
            seen_refs.add(rel)
            listed.add(rel)
            candidate = resolve_scoped_file(resolved_skill_root, rel) if resolved_skill_root else None
            if candidate is None:
                errors.append("MISSING_OR_OUT_OF_SCOPE_MEMBER:" + rel)
                continue
            if candidate in seen_paths:
                errors.append("DUPLICATE_MEMBER_REF:" + rel)
                continue
            seen_paths.add(candidate)
            member_hash = member.get("sha256")
            if not isinstance(member_hash, str) or not HEX.fullmatch(member_hash):
                errors.append("MEMBER_HASH_FORMAT:" + rel)
            elif member_hash != file_hash(candidate):
                errors.append("STALE_MEMBER:" + rel)
            if member.get("rights") != "cleared":
                errors.append("MEMBER_RIGHTS:" + rel)
        if not required_paths.issubset(listed):
            errors.append("PACKAGE_MEMBERS")
        for directory in ("scripts", "references", "assets"):
            candidate = skill_root / directory
            try:
                resolved = candidate.resolve(strict=True)
                if not resolved_skill_root or resolved_skill_root not in resolved.parents or not resolved.is_dir():
                    errors.append("PACKAGE_LAYOUT")
            except (OSError, RuntimeError, ValueError):
                errors.append("PACKAGE_LAYOUT")
    return sorted(set(errors))


def validate_file(path, root=ROOT):
    try:
        item = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return ["MALFORMED_INPUT"]
    return validate(item, root)


def validate_write_request(path, allowed_root):
    target = Path(path).resolve()
    scope = Path(allowed_root).resolve()
    return target == scope or scope in target.parents


def main():
    results = []
    for name in ("artifact.json", "skill-envelope.json"):
        problems = validate_file(ROOT / name)
        results.append({"file": name, "valid": not problems, "errors": problems})
    print(json.dumps({"valid": all(row["valid"] for row in results), "artifacts": results}, sort_keys=True))
    return 0 if all(row["valid"] for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
