"""Offline exact-link validation for a bounded P1/P2 candidate bundle.

This module validates candidate authoring and a synthetic external admission
lock. It does not create host grants, activate artifacts, or authenticate a
real owner or delegated reviewer.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import sys

ROOT = Path(__file__).resolve().parent
COMPANY_ROOT = ROOT.parents[2]
if str(COMPANY_ROOT) not in sys.path:
    sys.path.insert(0, str(COMPANY_ROOT))

P1_PATH = COMPANY_ROOT / "Knowledge-Builder/candidates/capability-v1/validator.py"
P2_PATH = COMPANY_ROOT / "Knowledge-Builder/candidates/capability-v1-p2/validator.py"


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P1 = _load_module("raven_p1_validator_link_v2", P1_PATH)
P2 = _load_module("raven_p2_validator_link_v2", P2_PATH)

SCHEMA = "urn:raven:capability-link:2"
REQUIRED_KINDS = {"knowledge", "skill", "role", "fragment", "brief-template"}
REF_FIELDS = {"id", "version", "digest", "scope"}
HEX = re.compile(r"^[a-f0-9]{64}$")
SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def canonical_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def content_digest(value):
    unsigned = dict(value)
    unsigned.pop("digest", None)
    return hashlib.sha256(canonical_bytes(unsigned)).hexdigest()


def bundle_digest(value):
    """Hash the set-like artifact and relation collections in stable order."""
    unsigned = dict(value)
    unsigned.pop("digest", None)
    if isinstance(unsigned.get("artifacts"), list):
        unsigned["artifacts"] = sorted(
            unsigned["artifacts"],
            key=lambda row: canonical_bytes(row.get("ref", {})) if _mapping(row) else b"{}")
    if isinstance(unsigned.get("relations"), list):
        unsigned["relations"] = sorted(unsigned["relations"], key=canonical_bytes)
    return hashlib.sha256(canonical_bytes(unsigned)).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mapping(value):
    return isinstance(value, dict)


def _json_loads(text):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError(f"invalid JSON numeric constant: {value}")
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)


def _safe_parts(relative):
    if not isinstance(relative, str) or not relative.strip():
        return None
    posix = PurePosixPath(relative)
    windows = PureWindowsPath(relative)
    if (posix.is_absolute() or windows.is_absolute() or windows.drive
            or any(part in {"..", ""} for part in posix.parts)
            or any(part == ".." for part in windows.parts)):
        return None
    return Path(*posix.parts)


def resolve_file(base, relative):
    """Resolve one explicit regular file under base before opening it."""
    parts = _safe_parts(relative)
    if parts is None:
        return None
    try:
        base_path = Path(base).resolve(strict=True)
        candidate = (base_path / parts).resolve(strict=True)
        if base_path not in candidate.parents or not candidate.is_file():
            return None
        return candidate
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


def _is_link_or_reparse(path):
    try:
        if Path(path).is_symlink():
            return True
        attributes = getattr(Path(path).lstat(), "st_file_attributes", 0)
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        return bool(attributes & reparse_flag)
    except OSError:
        return True


def resolve_directory(base, relative):
    """Resolve an explicit directory while rejecting symlink/reparse components."""
    parts = _safe_parts(relative)
    if parts is None:
        return None
    try:
        base_path = Path(base).resolve(strict=True)
        candidate = base_path
        for part in parts.parts:
            candidate = candidate / part
            if _is_link_or_reparse(candidate):
                return None
        resolved = candidate.resolve(strict=True)
        if base_path not in resolved.parents or not resolved.is_dir():
            return None
        return resolved
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


def load_json_scoped(base, relative):
    path = resolve_file(base, relative)
    if path is None:
        return None, "PATH_OUT_OF_SCOPE"
    try:
        return _json_loads(path.read_text(encoding="utf-8")), None
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return None, "MALFORMED_JSON"


def _ref_tuple(ref):
    if not _mapping(ref) or set(ref) != REF_FIELDS:
        return None
    if not all(isinstance(ref.get(key), str) and ref[key] for key in REF_FIELDS):
        return None
    if not HEX.fullmatch(ref["digest"]):
        return None
    return (ref["id"], ref["version"], ref["digest"], ref["scope"])


def _link_ref(ref, kind):
    """A link reference adds an independent expected kind to the P1 ref."""
    if not _mapping(ref) or set(ref) != REF_FIELDS | {"kind"}:
        return None
    if not isinstance(kind, str) or ref.get("kind") != kind or kind not in REQUIRED_KINDS:
        return None
    return _ref_tuple({key: ref[key] for key in REF_FIELDS})


def _artifact_ref(item, kind):
    return {"id": item["id"], "version": item["version"],
            "digest": item["digest"], "scope": item["scope"], "kind": kind}


def _status_errors(item, path, mode):
    errors = []
    status = item.get("status")
    if isinstance(status, str) and status in {"retired", "rejected", "superseded", "deprecated"}:
        errors.append(f"RETIRED_OR_REJECTED:{path}")
    if status == "approved":
        errors.append(f"SELF_DECLARED_APPROVAL:{path}")
    elif status != "candidate":
        errors.append(f"NOT_CANDIDATE:{path}")
    return errors


def _validate_artifact(item, kind, path, item_root, mode):
    errors = []
    if not _mapping(item):
        return [f"MALFORMED_ARTIFACT:{path}"]
    actual_kind = item.get("kind")
    if actual_kind != kind:
        errors.append(f"WRONG_KIND:{path}:{kind}:{actual_kind}")
    validation_kind = actual_kind if isinstance(actual_kind, str) and actual_kind in REQUIRED_KINDS else kind
    if not isinstance(item.get("id"), str) or not isinstance(item.get("scope"), str):
        errors.append(f"MALFORMED_IDENTITY:{path}")
        return errors
    errors.extend(_status_errors(item, path, mode))
    if validation_kind in {"role", "fragment", "brief-template"}:
        errors.extend(f"P1_SCHEMA:{path}:{error}" for error in P1.errors_for_schema(item))
        if item.get("digest") != P1.content_digest(item):
            errors.append(f"STALE_DIGEST:{path}")
        try:
            if item.get("logical_id") != P1.canonical_logical_id(item):
                errors.append(f"LOGICAL_ID:{path}")
        except (KeyError, TypeError, ValueError):
            errors.append(f"LOGICAL_ID:{path}")
        provenance = item.get("provenance")
        if _mapping(provenance):
            source = resolve_file(item_root, provenance.get("source"))
            if source is None:
                errors.append(f"PROVENANCE_SOURCE_OUT_OF_SCOPE:{path}")
            else:
                try:
                    if file_hash(source) != provenance.get("sha256"):
                        errors.append(f"PROVENANCE_SOURCE_STALE:{path}")
                except OSError:
                    errors.append(f"PROVENANCE_SOURCE_READ_FAILED:{path}")
    elif validation_kind in {"knowledge", "skill"}:
        errors.extend(f"P2_VALIDATION:{path}:{error}"
                      for error in P2.validate(item, root=item_root))
        if item.get("digest") != P2.digest(item):
            errors.append(f"STALE_DIGEST:{path}")
    else:
        errors.append(f"UNSUPPORTED_KIND:{path}:{kind}")
    if item.get("rights") != "cleared":
        errors.append(f"RIGHTS_NOT_CLEARED:{path}")
    if item.get("evidence_status") != "verified":
        errors.append(f"EVIDENCE_NOT_VERIFIED:{path}")
    return errors


def _walk_package(package_root):
    """Enumerate only the explicitly declared skill root; never follow links."""
    found = set()
    errors = []

    def visit(directory, prefix=""):
        try:
            entries = sorted(os.scandir(directory), key=lambda entry: entry.name)
        except OSError:
            errors.append("PACKAGE_READ_FAILED")
            return
        for entry in entries:
            rel = f"{prefix}/{entry.name}" if prefix else entry.name
            try:
                if _is_link_or_reparse(entry.path):
                    errors.append(f"PACKAGE_SYMLINK:{rel}")
                elif entry.is_dir(follow_symlinks=False):
                    visit(entry.path, rel)
                elif entry.is_file(follow_symlinks=False):
                    found.add(rel.replace("\\", "/"))
                else:
                    errors.append(f"PACKAGE_SPECIAL_FILE:{rel}")
            except OSError:
                errors.append(f"PACKAGE_ENTRY_ERROR:{rel}")

    visit(package_root)
    return found, errors


def _validate_skill_package(item, item_root, path):
    errors = []
    payload = item.get("payload", {})
    if not _mapping(payload):
        return [f"SKILL_PAYLOAD:{path}"]
    package_value = payload.get("package_root")
    package_root = resolve_directory(item_root, package_value)
    if package_root is None:
        errors.append(f"SKILL_PACKAGE_PATH:{path}")
        return errors
    if package_root.name != Path(package_value).name:
        errors.append(f"SKILL_DIRECTORY_NAME:{path}")
    package = resolve_file(package_root, "SKILL.md")
    if package is None:
        return errors + [f"SKILL_FILE_MISSING:{path}"]
    try:
        body = package.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return errors + [f"SKILL_FILE_READ:{path}"]
    first = body.splitlines()[:12]
    match = next((re.fullmatch(r"name:\s*([a-z0-9-]+)\s*", line) for line in first
                  if line.startswith("name:")), None)
    skill_name = match.group(1) if match else None
    if not skill_name or len(skill_name) > 64 or not SKILL_NAME.fullmatch(skill_name):
        errors.append(f"SKILL_NAME_FORMAT:{path}")
    elif skill_name != package_root.name:
        errors.append(f"SKILL_NAME_DIRECTORY_MISMATCH:{path}")

    members = payload.get("members")
    if not isinstance(members, list):
        errors.append(f"SKILL_MEMBERS_ARRAY:{path}")
        members = []
    listed = set()
    resolved = set()
    for member in members:
        if not _mapping(member) or set(member) != {"path", "sha256", "rights"}:
            errors.append(f"SKILL_MEMBER_SHAPE:{path}")
            continue
        rel = member.get("path")
        target = resolve_file(package_root, rel)
        if target is None:
            errors.append(f"SKILL_MEMBER_PATH:{path}:{rel}")
            continue
        canonical = target.relative_to(package_root).as_posix()
        if canonical in listed or target in resolved:
            errors.append(f"DUPLICATE_MEMBER:{path}:{rel}")
            continue
        listed.add(canonical)
        resolved.add(target)
        if not isinstance(member.get("sha256"), str) or not HEX.fullmatch(member["sha256"]):
            errors.append(f"MEMBER_HASH_FORMAT:{path}:{rel}")
        else:
            try:
                if file_hash(target) != member["sha256"]:
                    errors.append(f"STALE_MEMBER:{path}:{rel}")
            except OSError:
                errors.append(f"MEMBER_READ_FAILED:{path}:{rel}")
        if member.get("rights") != "cleared":
            errors.append(f"MEMBER_RIGHTS:{path}:{rel}")
    walked, walk_errors = _walk_package(package_root)
    errors.extend(f"{code}:{path}" for code in walk_errors)
    if walked != listed:
        errors.append(f"UNLISTED_OR_MISSING_PACKAGE_MEMBER:{path}")
    for required in ("scripts", "references", "assets"):
        directory = package_root / required
        if not directory.is_dir() or _is_link_or_reparse(directory):
            errors.append(f"PACKAGE_LAYOUT:{path}:{required}")
    return errors


def _validate_ref(ref, expected_kind, by_key, scope, label):
    errors = []
    key = _link_ref(ref, expected_kind)
    if key is None:
        return None, [f"REF_SHAPE_OR_KIND:{label}"]
    if ref["scope"] != scope:
        return None, [f"CROSS_SCOPE_REF:{label}"]
    parts = ref["id"].split(":")
    if len(parts) != 3 or parts[1] != expected_kind:
        return None, [f"WRONG_KIND_REFERENCE:{label}:{expected_kind}"]
    found = by_key.get(key)
    if found is None:
        return None, [f"MISSING_OR_STALE_REF:{label}:{ref['id']}@{ref['version']}"]
    if found["kind"] != expected_kind:
        return None, [f"WRONG_KIND_REFERENCE:{label}:{expected_kind}"]
    return found, errors


def _exact_p1_ref(ref, expected_kind, by_key, scope, label):
    if not _mapping(ref) or set(ref) != REF_FIELDS:
        return None, [f"P1_REF_SHAPE:{label}"]
    decorated = dict(ref, kind=expected_kind)
    return _validate_ref(decorated, expected_kind, by_key, scope, label)


def _check_dependency_edges(artifacts, by_key, scope):
    errors = []
    graph = {}
    for key, entry in by_key.items():
        item = entry["item"]
        out = set()
        deps = item.get("depends_on", []) if isinstance(item, dict) else []
        if not isinstance(deps, list):
            errors.append(f"DEPENDENCIES_NOT_ARRAY:{entry['path']}")
            deps = []
        seen = set()
        for index, ref in enumerate(deps):
            if not _mapping(ref):
                errors.append(f"DEPENDENCY_REF_SHAPE:{entry['path']}:{index}")
                continue
            target_id = ref.get("id")
            expected_kind = target_id.split(":")[1] if isinstance(target_id, str) and target_id.count(":") >= 2 else ""
            if expected_kind not in REQUIRED_KINDS:
                errors.append(f"DEPENDENCY_KIND_UNKNOWN:{entry['path']}:{index}")
                continue
            target, ref_errors = _exact_p1_ref(ref, expected_kind, by_key, scope,
                                               f"{entry['path']}.depends_on[{index}]")
            errors.extend(ref_errors)
            if target:
                target_key = target["key"]
                if target_key in seen:
                    errors.append(f"DUPLICATE_DEPENDENCY:{entry['path']}:{target_id}")
                seen.add(target_key)
                out.add(target_key)
        graph[key] = out

        if _mapping(item) and item.get("kind") == "role":
            for field, expected_kind in (("skills", "skill"), ("fragments", "fragment")):
                values = item.get(field)
                if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                    errors.append(f"ROLE_{field.upper()}_SHAPE:{entry['path']}")
                    continue
                matching = {target["item"].get("id") for target in by_key.values()
                            if target["key"] in out and target["kind"] == expected_kind}
                if len(values) != len(set(values)) or set(values) != matching:
                    errors.append(f"ROLE_{field.upper()}_DEPENDENCY_MISMATCH:{entry['path']}")
        elif _mapping(item) and item.get("kind") == "brief-template":
            role, role_errors = _exact_p1_ref(item.get("role"), "role", by_key, scope,
                                              f"{entry['path']}.role")
            errors.extend(role_errors)
            fragments = item.get("fragments", [])
            if not isinstance(fragments, list):
                errors.append(f"TEMPLATE_FRAGMENTS_SHAPE:{entry['path']}")
                fragments = []
            expected = {role["key"]} if role else set()
            for index, ref in enumerate(fragments):
                fragment, ref_errors = _exact_p1_ref(ref, "fragment", by_key, scope,
                                                     f"{entry['path']}.fragments[{index}]")
                errors.extend(ref_errors)
                if fragment:
                    if fragment["key"] in expected:
                        errors.append(f"DUPLICATE_TEMPLATE_REF:{entry['path']}")
                    expected.add(fragment["key"])
            if out != expected:
                errors.append(f"TEMPLATE_DEPENDENCY_MISMATCH:{entry['path']}")

    visiting, visited = set(), set()

    def visit(node):
        if node in visiting:
            errors.append(f"DEPENDENCY_CYCLE:{node[0]}")
            return
        if node in visited:
            return
        visiting.add(node)
        for child in graph.get(node, set()):
            if child in graph:
                visit(child)
        visiting.remove(node)
        visited.add(node)

    for node in sorted(graph):
        visit(node)
    return errors, graph


def _validate_task(task, by_key, scope, estimated_context_bytes):
    errors = []
    errors.extend(f"TASK_SCHEMA:{error}" for error in P1.errors_for_schema(task))
    if not _mapping(task) or task.get("schema") != "urn:raven:task-brief:1":
        return errors + ["TASK_BRIEF_SHAPE"]
    role, role_errors = _exact_p1_ref(task.get("role"), "role", by_key, scope, "task.role")
    errors.extend(role_errors)
    skill, skill_errors = _exact_p1_ref(task.get("primary_skill"), "skill", by_key, scope,
                                        "task.primary_skill")
    errors.extend(skill_errors)
    if task.get("secondary_skill") is not None:
        secondary = task["secondary_skill"]
        if not _mapping(secondary):
            errors.append("SECONDARY_SKILL_SHAPE")
        else:
            decorated = dict(secondary)
            decorated["kind"] = "skill"
            other, other_errors = _validate_ref(decorated, "skill", by_key, scope,
                                                "task.secondary_skill")
            errors.extend(other_errors)
            if other and skill and other["key"] == skill["key"]:
                errors.append("DUPLICATE_PRIMARY_SKILL")
            if not isinstance(secondary.get("distinct_check"), str) or not secondary["distinct_check"].strip():
                errors.append("SECONDARY_WITHOUT_DISTINCT_CHECK")
    budget = task.get("max_context_bytes")
    if type(budget) is not int or budget <= 0:
        errors.append("INVALID_CONTEXT_BUDGET")
    if type(estimated_context_bytes) is not int or estimated_context_bytes <= 0:
        errors.append("INVALID_ESTIMATED_CONTEXT")
    elif type(budget) is int and estimated_context_bytes > budget:
        errors.append("CONTEXT_BUDGET_EXCEEDED")
    if role and skill and role["kind"] == "role":
        ids = role["item"].get("skills", [])
        if skill["item"].get("id") not in ids:
            errors.append("TASK_SKILL_NOT_IN_ROLE")
    return errors


def _validate_receipt(root, row, field, expected_status, expected_ref, scope, kind):
    errors = []
    binding = row.get(field)
    if not _mapping(binding) or set(binding) != {"path", "sha256"}:
        return None, [f"{field.upper()}_BINDING_SHAPE:{row.get('path', '?')}"]
    receipt_path = resolve_file(root, binding.get("path"))
    if receipt_path is None:
        return None, [f"{field.upper()}_PATH:{row.get('path', '?')}"]
    try:
        observed = file_hash(receipt_path)
        receipt = _json_loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return None, [f"{field.upper()}_MALFORMED:{row.get('path', '?')}"]
    if not isinstance(binding.get("sha256"), str) or observed != binding["sha256"]:
        errors.append(f"{field.upper()}_STALE:{row.get('path', '?')}")
    if not _mapping(receipt) or receipt.get("schema") != "urn:raven:capability-assurance:2":
        return receipt, errors + [f"{field.upper()}_SCHEMA:{row.get('path', '?')}"]
    expected_fields = ({"schema", "artifact_ref", "scope", "kind", "status", "basis", "fixture_only"}
                       if field == "rights" else
                       {"schema", "artifact_ref", "scope", "kind", "status", "fixture_only", "attachments", "method"})
    if set(receipt) != expected_fields:
        errors.append(f"{field.upper()}_FIELD_SET:{row.get('path', '?')}")
    if receipt.get("artifact_ref") != row.get("ref"):
        errors.append(f"{field.upper()}_REF_MISMATCH:{row.get('path', '?')}")
    if receipt.get("scope") != scope:
        errors.append(f"{field.upper()}_SCOPE:{row.get('path', '?')}")
    if receipt.get("status") != expected_status:
        errors.append(f"{field.upper()}_NOT_CLEARED_OR_VERIFIED:{row.get('path', '?')}")
    if receipt.get("kind") != kind:
        errors.append(f"{field.upper()}_KIND:{row.get('path', '?')}")
    if receipt.get("fixture_only") is not True:
        errors.append(f"{field.upper()}_FIXTURE_MARKER:{row.get('path', '?')}")
    return receipt, errors


def _validate_assurance(root, row, item, kind, scope):
    errors = []
    rights, right_errors = _validate_receipt(root, row, "rights", "cleared", row.get("ref"), scope, kind)
    evidence, evidence_errors = _validate_receipt(root, row, "evidence", "verified", row.get("ref"), scope, kind)
    errors.extend(right_errors + evidence_errors)
    if _mapping(rights):
        basis = rights.get("basis")
        if not isinstance(basis, str) or not basis.strip():
            errors.append(f"RIGHTS_BASIS_MISSING:{row.get('path', '?')}")
    attachments = evidence.get("attachments") if _mapping(evidence) else None
    if not isinstance(attachments, list) or not attachments:
        errors.append(f"EVIDENCE_ATTACHMENTS_MISSING:{row.get('path', '?')}")
        attachments = []
    attached = {}
    for index, entry in enumerate(attachments):
        if not _mapping(entry) or set(entry) != {"path", "sha256"}:
            errors.append(f"EVIDENCE_ATTACHMENT_SHAPE:{row.get('path', '?')}:{index}")
            continue
        target = resolve_file(root, entry.get("path"))
        if target is None:
            errors.append(f"EVIDENCE_ATTACHMENT_PATH:{row.get('path', '?')}:{index}")
            continue
        try:
            actual = file_hash(target)
        except OSError:
            errors.append(f"EVIDENCE_ATTACHMENT_READ_FAILED:{row.get('path', '?')}:{index}")
            continue
        if actual != entry.get("sha256"):
            errors.append(f"EVIDENCE_ATTACHMENT_STALE:{row.get('path', '?')}:{index}")
        attached[entry["path"]] = entry.get("sha256")
    if kind == "knowledge" and _mapping(item.get("payload")):
        ref = item["payload"].get("evidence_ref")
        if attached.get(ref) != item["payload"].get("evidence_sha256"):
            errors.append(f"KNOWLEDGE_EVIDENCE_NOT_BOUND:{row.get('path', '?')}")
    if kind == "skill" and _mapping(item.get("payload")):
        ref = item["payload"].get("evaluation_ref")
        path = resolve_file(root, ref)
        if path is None or attached.get(ref) != file_hash(path):
            errors.append(f"EVALUATION_NOT_DIGEST_BOUND:{row.get('path', '?')}")
    return errors


def _parse_utc(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def _validate_lock(root, bundle, bundle_digest_value, by_key, lock_path,
                   expected_lock_sha256, authorized_scope, now):
    errors = []
    lock_file = resolve_file(root, lock_path)
    if lock_file is None:
        return ["ADMISSION_LOCK_PATH"]
    if not isinstance(expected_lock_sha256, str) or not HEX.fullmatch(expected_lock_sha256):
        return ["ADMISSION_LOCK_ANCHOR_MISSING"]
    try:
        if file_hash(lock_file) != expected_lock_sha256:
            return ["ADMISSION_LOCK_ANCHOR_STALE"]
        lock = _json_loads(lock_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return ["ADMISSION_LOCK_MALFORMED"]
    if not _mapping(lock) or lock.get("schema") != "urn:raven:admission-lock-fixture:2":
        return ["ADMISSION_LOCK_SCHEMA"]
    if set(lock) != {"schema", "mode", "scope", "bundle_digest", "maker_actor",
                     "approver_actor", "grant", "grant_digest", "artifact_refs"}:
        errors.append("ADMISSION_LOCK_FIELD_SET")
    if lock.get("mode") != "synthetic-fixture-only":
        errors.append("REAL_AUTHORITY_NOT_ESTABLISHED")
    if lock.get("scope") != authorized_scope or bundle.get("task_scope") != authorized_scope:
        errors.append("ADMISSION_SCOPE_MISMATCH")
    if lock.get("bundle_digest") != bundle_digest_value:
        errors.append("ADMISSION_BUNDLE_DIGEST_MISMATCH")
    maker = bundle.get("maker_actor")
    approver = lock.get("approver_actor")
    if not isinstance(maker, str) or not isinstance(approver, str) or maker == approver:
        errors.append("SELF_APPROVAL")
    grant = lock.get("grant")
    if not _mapping(grant):
        return errors + ["DELEGATION_GRANT_MISSING"]
    if set(grant) != {"id", "issuer_actor", "grantee_actor", "scope", "actions",
                      "not_before", "expires_at", "digest"}:
        errors.append("DELEGATION_GRANT_FIELD_SET")
    grant_digest = grant.get("digest")
    if grant_digest != content_digest(grant):
        errors.append("DELEGATION_GRANT_STALE")
    if grant.get("issuer_actor") != "owner-delegate-fixture":
        errors.append("DELEGATION_ISSUER_UNVERIFIED")
    if grant.get("grantee_actor") != approver:
        errors.append("DELEGATION_ACTOR_MISMATCH")
    if grant.get("scope") != authorized_scope:
        errors.append("DELEGATION_SCOPE_MISMATCH")
    actions = grant.get("actions")
    if actions != ["admit-candidate"]:
        errors.append("DELEGATION_ACTION_TOO_BROAD")
    starts = _parse_utc(grant.get("not_before"))
    expires = _parse_utc(grant.get("expires_at"))
    now_utc = (_parse_utc(now) if isinstance(now, str) else
               now.astimezone(timezone.utc) if isinstance(now, datetime) and now.tzinfo else None)
    if (starts is None or expires is None or now_utc is None or starts >= expires
            or now_utc < starts or now_utc >= expires):
        errors.append("DELEGATION_EXPIRED_OR_INVALID")
    if lock.get("grant_digest") != grant_digest:
        errors.append("LOCK_GRANT_DIGEST_MISMATCH")
    expected_refs = sorted((entry["ref"] for entry in by_key.values()),
                           key=lambda ref: (ref["id"], ref["version"], ref["digest"], ref["scope"], ref["kind"]))
    if lock.get("artifact_refs") != expected_refs:
        errors.append("LOCK_ARTIFACT_BINDING_MISMATCH")
    return errors


def validate_bundle(bundle_path, *, mode, authorized_scope, estimated_context_bytes,
                    lock_path=None, expected_lock_sha256=None,
                    now="2027-01-01T00:00:00Z"):
    """Validate one explicit bundle; scope is checked before artifact reads."""
    errors = []
    if not isinstance(mode, str) or mode not in {"authoring", "selection"}:
        return {"valid": False, "mode": mode, "errors": ["MODE_INVALID"], "artifacts": []}
    bundle_file = Path(bundle_path)
    try:
        root = bundle_file.parent.resolve(strict=True)
        actual_bundle = bundle_file.resolve(strict=True)
        if root not in actual_bundle.parents or not actual_bundle.is_file():
            return {"valid": False, "mode": mode, "errors": ["BUNDLE_PATH"], "artifacts": []}
        bundle = _json_loads(actual_bundle.read_text(encoding="utf-8"))
    except (OSError, RuntimeError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return {"valid": False, "mode": mode, "errors": ["BUNDLE_MALFORMED"], "artifacts": []}
    if not _mapping(bundle) or bundle.get("schema") != SCHEMA:
        return {"valid": False, "mode": mode, "errors": ["BUNDLE_SCHEMA"], "artifacts": []}
    # BOUNDARY: No artifact or receipt bytes are read unless caller scope agrees.
    if not isinstance(authorized_scope, str) or not authorized_scope or bundle.get("task_scope") != authorized_scope:
        return {"valid": False, "mode": mode, "errors": ["TASK_SCOPE_MISMATCH"], "artifacts": []}
    if type(estimated_context_bytes) is not int or estimated_context_bytes <= 0:
        return {"valid": False, "mode": mode, "errors": ["INVALID_ESTIMATED_CONTEXT"], "artifacts": []}
    required_bundle_fields = {"schema", "task_scope", "maker_actor", "estimated_context_bytes",
                              "task_brief", "template_ref", "artifacts", "relations", "digest"}
    if set(bundle) != required_bundle_fields:
        return {"valid": False, "mode": mode, "errors": ["BUNDLE_FIELD_SET"], "artifacts": []}
    if not isinstance(bundle.get("digest"), str) or bundle["digest"] != bundle_digest(bundle):
        return {"valid": False, "mode": mode, "errors": ["BUNDLE_DIGEST_MISMATCH"], "artifacts": []}
    if type(bundle.get("estimated_context_bytes")) is not int or bundle["estimated_context_bytes"] <= 0:
        return {"valid": False, "mode": mode, "errors": ["INVALID_ESTIMATED_CONTEXT"], "artifacts": []}
    if bundle.get("estimated_context_bytes") != estimated_context_bytes:
        return {"valid": False, "mode": mode, "errors": ["ESTIMATED_CONTEXT_MISMATCH"], "artifacts": []}
    if not isinstance(bundle.get("maker_actor"), str) or not bundle["maker_actor"].strip():
        return {"valid": False, "mode": mode, "errors": ["MAKER_ACTOR_REQUIRED"], "artifacts": []}
    rows = bundle.get("artifacts")
    if not isinstance(rows, list) or not rows:
        return {"valid": False, "mode": mode, "errors": ["ARTIFACTS_ARRAY"], "artifacts": []}
    # Preflight every declared scope and ref before any row path is opened.
    preflight = []
    for index, row in enumerate(rows):
        if not _mapping(row):
            errors.append(f"ARTIFACT_ROW_SHAPE:{index}")
            continue
        if set(row) != {"ref", "expected_kind", "path", "rights", "evidence"}:
            errors.append(f"ARTIFACT_ROW_FIELD_SET:{index}")
            continue
        kind = row.get("expected_kind")
        ref = row.get("ref")
        key = _link_ref(ref, kind)
        if key is None:
            errors.append(f"ARTIFACT_REF_SHAPE_OR_KIND:{index}")
        elif ref["scope"] != authorized_scope:
            errors.append(f"CROSS_PROJECT_SCOPE:{index}")
        else:
            if resolve_file(root, row.get("path")) is None:
                errors.append(f"ARTIFACT_PATH:{row.get('path', '?')}")
            for binding_name in ("rights", "evidence"):
                binding = row.get(binding_name)
                if (not _mapping(binding) or set(binding) != {"path", "sha256"}
                        or resolve_file(root, binding.get("path")) is None):
                    errors.append(f"{binding_name.upper()}_PATH_PREFLIGHT:{index}")
            preflight.append((row, key, kind))
    template_ref = bundle.get("template_ref")
    if _link_ref(template_ref, "brief-template") is None:
        errors.append("TEMPLATE_REF_PREFLIGHT")
    elif template_ref["scope"] != authorized_scope:
        errors.append("CROSS_SCOPE_REF:bundle.template_ref")
    task_binding = bundle.get("task_brief")
    if (not _mapping(task_binding) or set(task_binding) != {"path", "sha256"}
            or resolve_file(root, task_binding.get("path")) is None
            or not isinstance(task_binding.get("sha256"), str)
            or not HEX.fullmatch(task_binding["sha256"])):
        errors.append("TASK_BRIEF_BINDING_PREFLIGHT")
    relations_preflight = bundle.get("relations")
    if not isinstance(relations_preflight, list):
        errors.append("RELATIONS_ARRAY")
    else:
        for index, relation in enumerate(relations_preflight):
            if not _mapping(relation) or set(relation) != {"from", "type", "to"}:
                errors.append(f"RELATION_SHAPE:{index}")
                continue
            for field in ("from", "to"):
                ref = relation.get(field)
                kind = ref.get("kind") if _mapping(ref) else None
                if _link_ref(ref, kind) is None:
                    errors.append(f"RELATION_REF_PREFLIGHT:{index}:{field}")
                elif ref["scope"] != authorized_scope:
                    errors.append(f"CROSS_SCOPE_REF:relation[{index}].{field}")
    if errors:
        return {"valid": False, "mode": mode, "errors": sorted(set(errors)), "artifacts": []}

    by_key = {}
    ids = {}
    file_paths = set()
    loaded = []
    for row, key, kind in preflight:
        if key in by_key:
            errors.append(f"DUPLICATE_REF:{row.get('ref', {}).get('id', '?')}")
            continue
        if key[0] in ids:
            errors.append(f"AMBIGUOUS_ID:{key[0]}")
            continue
        target = resolve_file(root, row.get("path"))
        if target is None:
            errors.append(f"ARTIFACT_PATH:{row.get('path', '?')}")
            continue
        if target in file_paths:
            errors.append(f"DUPLICATE_ARTIFACT_PATH:{row.get('path', '?')}")
            continue
        file_paths.add(target)
        try:
            raw = target.read_bytes()
            item = _json_loads(raw.decode("utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            errors.append(f"ARTIFACT_MALFORMED:{row.get('path', '?')}")
            continue
        actual = _artifact_ref(item, kind) if _mapping(item) and all(
            isinstance(item.get(field), str) for field in ("id", "version", "digest", "scope")) else None
        if actual != row.get("ref"):
            errors.append(f"ARTIFACT_REF_MISMATCH:{row.get('path', '?')}")
        if _mapping(item) and item.get("scope") != authorized_scope:
            errors.append(f"ARTIFACT_SCOPE_MISMATCH:{row.get('path', '?')}")
        entry = {"key": key, "ref": row["ref"], "kind": kind, "path": row.get("path"),
                 "item": item, "item_root": target.parent, "row": row}
        by_key[key] = entry
        ids[key[0]] = key
        loaded.append(entry)
        errors.extend(_validate_artifact(item, kind, row.get("path", "?"), target.parent, mode))
        if kind == "skill" and _mapping(item) and item.get("kind") == "skill":
            errors.extend(_validate_skill_package(item, target.parent, row.get("path", "?")))
        if _mapping(item):
            errors.extend(_validate_assurance(root, row, item, kind, authorized_scope))

    if not errors:
        for entry in loaded:
            item, kind, row = entry["item"], entry["kind"], entry["row"]
            for ref_field, expected_kind in (("supersedes", kind),):
                refs = item.get(ref_field, []) if isinstance(item, dict) else []
                if refs:
                    if not isinstance(refs, list):
                        errors.append(f"{ref_field.upper()}_SHAPE:{entry['path']}")
                        continue
                    for index, ref in enumerate(refs):
                        _, ref_errors = _exact_p1_ref(ref, expected_kind, by_key, authorized_scope,
                                                      f"{entry['path']}.{ref_field}[{index}]")
                        errors.extend(ref_errors)
        edge_errors, graph = _check_dependency_edges(loaded, by_key, authorized_scope)
        errors.extend(edge_errors)
        task_binding = bundle.get("task_brief")
        if not _mapping(task_binding) or set(task_binding) != {"path", "sha256"}:
            task, task_error = None, "TASK_BRIEF_BINDING_SHAPE"
        else:
            task_path = resolve_file(root, task_binding.get("path"))
            if task_path is None:
                task, task_error = None, "TASK_BRIEF_PATH_OUT_OF_SCOPE"
            elif file_hash(task_path) != task_binding.get("sha256"):
                task, task_error = None, "TASK_BRIEF_STALE"
            else:
                task, task_error = load_json_scoped(root, task_binding.get("path"))
        if task_error:
            errors.append(task_error)
        else:
            errors.extend(_validate_task(task, by_key, authorized_scope, estimated_context_bytes))
        template, template_errors = _validate_ref(bundle.get("template_ref"), "brief-template", by_key,
                                                  authorized_scope, "bundle.template_ref")
        errors.extend(template_errors)
        if task and template:
            task_role = task.get("role", {})
            if task_role != template["item"].get("role"):
                errors.append("TASK_TEMPLATE_ROLE_MISMATCH")
        relations = bundle.get("relations", [])
        if not isinstance(relations, list):
            errors.append("RELATIONS_ARRAY")
            relations = []
        relation_graph = {key: set(targets) for key, targets in graph.items()}
        seen_relations = set()
        for rel_index, relation in enumerate(relations):
            if not _mapping(relation):
                errors.append(f"RELATION_SHAPE:{rel_index}")
                continue
            relation_type = relation.get("type")
            if relation_type not in {"supports", "supersedes"}:
                errors.append(f"RELATION_TYPE:{rel_index}")
                continue
            left_ref, right_ref = relation.get("from"), relation.get("to")
            left_kind = left_ref.get("kind") if _mapping(left_ref) else ""
            right_kind = right_ref.get("kind") if _mapping(right_ref) else ""
            left, left_errors = _validate_ref(left_ref, left_kind, by_key, authorized_scope,
                                              f"relation[{rel_index}].from")
            right, right_errors = _validate_ref(right_ref, right_kind, by_key, authorized_scope,
                                                f"relation[{rel_index}].to")
            errors.extend(left_errors + right_errors)
            if left and right:
                exact_relation = (relation_type, left["key"], right["key"])
                if exact_relation in seen_relations:
                    errors.append(f"DUPLICATE_RELATION:{rel_index}")
                seen_relations.add(exact_relation)
                if relation_type == "supersedes" and left_kind != right_kind:
                    errors.append(f"SUPERSEDES_KIND:{rel_index}")
                if left["key"] == right["key"]:
                    errors.append(f"SELF_RELATION:{rel_index}")
                relation_graph.setdefault(left["key"], set()).add(right["key"])
        visiting, visited = set(), set()

        def visit_relation(node):
            if node in visiting:
                errors.append(f"LINK_CYCLE:{node[0]}")
                return
            if node in visited:
                return
            visiting.add(node)
            for child in relation_graph.get(node, set()):
                if child in relation_graph:
                    visit_relation(child)
            visiting.remove(node)
            visited.add(node)

        for node in sorted(relation_graph):
            visit_relation(node)
        if mode == "selection":
            if not lock_path:
                errors.append("ADMISSION_LOCK_REQUIRED")
            else:
                errors.extend(_validate_lock(root, bundle, bundle_digest(bundle), by_key,
                                             lock_path, expected_lock_sha256,
                                             authorized_scope, now))
    result_artifacts = sorted((entry["ref"] for entry in loaded),
                              key=lambda ref: (ref["id"], ref["version"], ref["digest"], ref["scope"], ref["kind"]))
    return {"valid": not errors, "mode": mode, "errors": sorted(set(errors)),
            "artifacts": result_artifacts,
            "bundle_digest": bundle_digest(bundle)}


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle")
    parser.add_argument("--mode", choices=("authoring", "selection"), required=True)
    parser.add_argument("--scope", required=True)
    parser.add_argument("--estimated-context-bytes", type=int, required=True)
    parser.add_argument("--lock")
    parser.add_argument("--lock-sha256")
    parser.add_argument("--now", default="2027-01-01T00:00:00Z")
    args = parser.parse_args(argv)
    result = validate_bundle(args.bundle, mode=args.mode, authorized_scope=args.scope,
                             estimated_context_bytes=args.estimated_context_bytes,
                             lock_path=args.lock, expected_lock_sha256=args.lock_sha256,
                             now=args.now)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
