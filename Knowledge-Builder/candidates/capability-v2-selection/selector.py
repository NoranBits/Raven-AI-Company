"""Deterministic, task-scoped capability selection over explicit nominations.

No discovery scan, ranking model, dispatch, or authority issuance occurs here.
Only the Part A sibling fixture root is readable by this candidate.
"""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys

ROOT = Path(__file__).resolve().parent
LINK_ROOT = ROOT.parent / "capability-v2-link"
LINK_MODULE = LINK_ROOT / "link_validator.py"
spec = importlib.util.spec_from_file_location("raven_p2_5_link_for_selection", LINK_MODULE)
if spec is None or spec.loader is None:
    raise ImportError("Part A link validator is unavailable")
LINK = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = LINK
spec.loader.exec_module(LINK)

REQUEST_SCHEMA = "urn:raven:capability-selection-request:2"
TOOL_MAP_SCHEMA = "urn:raven:tool-map-observation:2"
RECEIPT_SCHEMA = "urn:raven:capability-selection-receipt:2"
HEX = re.compile(r"^[a-f0-9]{64}$")
REF_FIELDS = {"id", "version", "digest", "scope", "kind"}


def canonical_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (ValueError, OverflowError):
        return None


def _valid_ref(ref, kind=None):
    return (isinstance(ref, dict) and set(ref) == REF_FIELDS
            and all(isinstance(ref.get(key), str) and ref[key] for key in REF_FIELDS)
            and HEX.fullmatch(ref["digest"]) is not None
            and (kind is None or ref["kind"] == kind))


def _is_digest(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def _safe_metadata_path(value):
    if not isinstance(value, str) or not value:
        return False
    posix, windows = PurePosixPath(value), PureWindowsPath(value)
    return (not posix.is_absolute() and not windows.is_absolute() and not windows.drive
            and all(part not in {"", ".", ".."} for part in posix.parts))


def _safe_link_bundle(relative):
    """Resolve only an explicit Part A bundle under the sibling candidate root."""
    if not isinstance(relative, str) or not relative:
        return None
    posix, windows = PurePosixPath(relative), PureWindowsPath(relative)
    if posix.is_absolute() or windows.is_absolute() or windows.drive or ".." in windows.parts:
        # A leading .. is needed from this sibling folder; containment is checked below.
        if not (posix.parts and posix.parts[0] == ".." and not windows.is_absolute() and not windows.drive
                and all(part != ".." for part in posix.parts[1:])):
            return None
    try:
        path = (ROOT / Path(*posix.parts)).resolve(strict=True)
        allowed = LINK_ROOT.resolve(strict=True)
        if allowed not in path.parents or path != allowed / "fixtures" / "bundle.json" or not path.is_file():
            return None
        return path
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


def _ref_key(ref):
    return (ref["id"], ref["version"], ref["digest"], ref["scope"], ref["kind"])


def _empty(task_id="unknown", decision="INVALID", **extra):
    result = {"schema": RECEIPT_SCHEMA, "task_id": task_id, "decision": decision,
              "selected": [], "adaptation": None, "gap": None, "tools": [],
              "bundle_digest": None, "authorizes": False, "dispatches": 0}
    result.update(extra)
    return result


def _load_cli_input(path):
    """Read one explicit JSON input only from this candidate's fixture directory."""
    try:
        root = (ROOT / "fixtures").resolve(strict=True)
        candidate = Path(path).resolve(strict=True)
        if root not in candidate.parents or not candidate.is_file():
            return None
        return LINK._json_loads(candidate.read_text(encoding="utf-8"))
    except (OSError, RuntimeError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        return None


def _nomination_error(row):
    fields = {"ref", "purpose", "fit", "rationale", "context_bytes", "status", "rights",
              "evidence", "self_approved", "discovery"}
    if not isinstance(row, dict) or set(row) != fields or not _valid_ref(row.get("ref")):
        return "NOMINATION_SHAPE"
    if not isinstance(row["purpose"], str) or row["purpose"] not in {"primary-skill", "secondary-skill", "knowledge", "fragment", "brief-template"}:
        return "NOMINATION_PURPOSE"
    expected_kind = {"primary-skill": "skill", "secondary-skill": "skill", "knowledge": "knowledge",
                     "fragment": "fragment", "brief-template": "brief-template"}[row["purpose"]]
    if row["ref"]["kind"] != expected_kind:
        return "NOMINATION_PURPOSE_KIND_MISMATCH"
    if not isinstance(row["fit"], str) or row["fit"] not in {"exact", "partial", "none"}:
        return "NOMINATION_FIT"
    if not isinstance(row["rationale"], str) or not row["rationale"].strip():
        return "NOMINATION_RATIONALE"
    if type(row["context_bytes"]) is not int or row["context_bytes"] < 0:
        return "CONTEXT_BYTES_INVALID"
    if not isinstance(row["status"], str) or row["status"] not in {"synthetic-admitted-fixture", "candidate", "retired", "revoked"}:
        return "NOMINATION_STATUS"
    if not isinstance(row["rights"], str) or row["rights"] not in {"cleared-fixture", "unknown", "denied"}:
        return "NOMINATION_RIGHTS"
    if (not isinstance(row["evidence"], str) or row["evidence"] not in {"verified-fixture", "missing", "stale"}
            or type(row["self_approved"]) is not bool):
        return "NOMINATION_EVIDENCE_OR_APPROVAL"
    discovery = row["discovery"]
    if (not isinstance(discovery, dict)
            or set(discovery) != {"root_id", "project_id", "revision", "path", "metadata_digest", "trust"}
            or any(not isinstance(discovery.get(key), str) or not discovery[key]
                   for key in ("root_id", "project_id", "revision"))
            or not _safe_metadata_path(discovery.get("path"))
            or not _is_digest(discovery.get("metadata_digest"))
            or discovery.get("trust") != "explicit-metadata-only"):
        return "DISCOVERY_METADATA_SHAPE"
    return None


def _tool_decisions(task, tool_map, role_ceiling, scope):
    requested = task.get("requested_tools")
    if (not isinstance(requested, list) or any(not isinstance(tool, str) or not tool for tool in requested)
            or len(requested) != len(set(requested))):
        return "INVALID", []
    if not isinstance(tool_map, dict) or set(tool_map) != {"schema", "scope", "project_id", "revision", "observations"}:
        return "INVALID", []
    observations = tool_map.get("observations") if isinstance(tool_map, dict) else None
    if not isinstance(observations, list):
        return "INVALID", []
    by_id = {}
    for row in observations:
        if (not isinstance(row, dict) or set(row) != {"tool_id", "declared", "mapped", "observed", "authorized",
                                                      "observed_at", "expires_at", "evidence_ref", "grant_ref"}
                or not isinstance(row.get("tool_id"), str)):
            return "INVALID", []
        by_id.setdefault(row["tool_id"], []).append(row)
    results = []
    now = _time(task.get("now"))
    if now is None:
        return "INVALID", []
    for tool in sorted(requested):
        if tool not in role_ceiling:
            return "BLOCKED_AUTHORITY", results + [{"tool_id": tool, "state": "outside-role-ceiling"}]
        matches = by_id.get(tool, [])
        if len(matches) > 1:
            return "AMBIGUOUS", results + [{"tool_id": tool, "state": "duplicate-observation"}]
        if not matches:
            return "BLOCKED_HOST", results + [{"tool_id": tool, "state": "unobserved"}]
        row = matches[0]
        observed_at, expires_at = _time(row.get("observed_at")), _time(row.get("expires_at"))
        if not all(type(row.get(field)) is bool for field in ("declared", "mapped", "observed", "authorized")):
            return "INVALID", results
        if not row["declared"] or not row["mapped"] or not row["observed"] or observed_at is None or expires_at is None or now < observed_at or now >= expires_at:
            return "BLOCKED_HOST", results + [{"tool_id": tool, "state": "unavailable-or-stale-observation"}]
        if (not row["authorized"] or not _valid_ref(row.get("grant_ref"))
                or row["grant_ref"]["scope"] != scope):
            return "BLOCKED_AUTHORITY", results + [{"tool_id": tool, "state": "observed-but-not-authorized"}]
        if not _valid_ref(row.get("evidence_ref")) or row["evidence_ref"]["scope"] != scope:
            return "BLOCKED_HOST", results + [{"tool_id": tool, "state": "missing-observation-evidence"}]
        results.append({"tool_id": tool, "state": "mapped-observed-authorized-fixture",
                        "evidence_ref": row["evidence_ref"], "grant_ref": row["grant_ref"],
                        "expires_at": row["expires_at"]})
    return None, results


def select(task, tool_map):
    """Return a stable receipt for one explicitly supplied task and candidate set."""
    task_id = task.get("task_id", "unknown") if isinstance(task, dict) else "unknown"
    if not isinstance(task_id, str):
        task_id = "unknown"
    if not isinstance(task, dict) or task.get("schema") != REQUEST_SCHEMA:
        return _empty(task_id, errors=["REQUEST_SCHEMA"])
    required = {"schema", "task_id", "requester_actor", "goal", "scope", "project", "context_budget_bytes", "now",
                "validation", "role_ref", "nominations", "requested_tools"}
    if set(task) != required or not isinstance(task_id, str) or not task_id:
        return _empty(task_id, errors=["REQUEST_FIELDS"])
    if (not isinstance(task.get("requester_actor"), str) or not task["requester_actor"].strip()
            or not isinstance(task.get("goal"), str) or not task["goal"].strip()):
        return _empty(task_id, errors=["TASK_CONTEXT_INVALID"])
    project = task.get("project")
    if (not isinstance(project, dict) or set(project) != {"id", "revision", "allowed_roots"}
            or not isinstance(project.get("id"), str) or not isinstance(project.get("revision"), str)
            or project.get("allowed_roots") != ["raven-company-fixture-index"]):
        return _empty(task_id, errors=["PROJECT_SCOPE_INVALID"])
    scope = task.get("scope")
    if not isinstance(scope, str) or not scope or not _valid_ref(task.get("role_ref"), "role"):
        return _empty(task_id, errors=["ROLE_REF_INVALID"])
    if task["role_ref"]["scope"] != scope:
        return _empty(task_id, "BLOCKED_SCOPE", errors=["ROLE_SCOPE_MISMATCH"])
    if type(task.get("context_budget_bytes")) is not int or task["context_budget_bytes"] <= 0:
        return _empty(task_id, errors=["CONTEXT_BUDGET_INVALID"])
    if _time(task.get("now")) is None:
        return _empty(task_id, errors=["TIME_INVALID"])
    validation = task.get("validation")
    if (not isinstance(validation, dict) or set(validation) != {"bundle_path", "lock_path", "lock_sha256"}
            or not isinstance(validation.get("lock_path"), str)
            or not _is_digest(validation.get("lock_sha256"))):
        return _empty(task_id, errors=["VALIDATION_BINDING_INVALID"])
    bundle_path = _safe_link_bundle(validation.get("bundle_path"))
    if bundle_path is None:
        return _empty(task_id, "BLOCKED_SCOPE", errors=["BUNDLE_PATH_OUT_OF_SCOPE"])
    if scope != "company-candidate":
        # This synthetic Part A bundle is intentionally limited to its own scope.
        return _empty(task_id, "BLOCKED_SCOPE", errors=["TASK_SCOPE_NOT_IN_LINK_FIXTURE"])

    checked = LINK.validate_bundle(bundle_path, mode="selection", authorized_scope=scope,
                                   estimated_context_bytes=1024, lock_path=validation["lock_path"],
                                   expected_lock_sha256=validation["lock_sha256"], now=task["now"])
    if not checked.get("valid"):
        errs = checked.get("errors", [])
        decision = ("STALE" if any("STALE" in err or "DIGEST" in err or "EXPIRED" in err for err in errs)
                    else "BLOCKED_AUTHORITY" if any("LOCK" in err or "GRANT" in err for err in errs)
                    else "INVALID")
        return _empty(task_id, decision, errors=errs,
                      bundle_digest=checked.get("bundle_digest"))
    validated = {_ref_key(ref) for ref in checked.get("artifacts", [])}
    if _ref_key(task["role_ref"]) not in validated:
        return _empty(task_id, errors=["ROLE_NOT_IN_VALIDATED_BUNDLE"], bundle_digest=checked.get("bundle_digest"))

    # Read the one validated bundle and exact role artifact only; no directory traversal.
    try:
        bundle = LINK._json_loads(bundle_path.read_text(encoding="utf-8"))
        role_row = next(row for row in bundle["artifacts"] if row["ref"] == task["role_ref"])
        role_path = LINK.resolve_file(bundle_path.parent, role_row["path"])
        if role_path is None:
            raise ValueError("role path")
        role = LINK._json_loads(role_path.read_text(encoding="utf-8"))
        role_ceiling = role.get("ceiling", [])
    except (OSError, UnicodeError, ValueError, StopIteration, KeyError, TypeError):
        return _empty(task_id, "STALE", errors=["VALIDATED_ROLE_UNAVAILABLE"],
                      bundle_digest=checked.get("bundle_digest"))
    if not isinstance(role_ceiling, list) or any(not isinstance(value, str) for value in role_ceiling):
        return _empty(task_id, errors=["ROLE_CEILING_INVALID"], bundle_digest=checked.get("bundle_digest"))

    nominations = task.get("nominations")
    if not isinstance(nominations, list) or len(nominations) > 32:
        return _empty(task_id, errors=["NOMINATIONS_INVALID"], bundle_digest=checked.get("bundle_digest"))
    shape_errors = sorted({error for row in nominations if (error := _nomination_error(row))})
    if shape_errors:
        return _empty(task_id, errors=shape_errors, bundle_digest=checked.get("bundle_digest"))
    errors = []
    seen = {}
    primary = []
    eligible = []
    partial = []
    gaps = []
    total_bytes = 0
    for row in nominations:
        if not isinstance(row, dict) or not _valid_ref(row.get("ref")):
            errors.append("NOMINATION_REF_INVALID")
            continue
        ref = row["ref"]
        key = _ref_key(ref)
        seen.setdefault(ref["id"], []).append(key)
        if ref["scope"] != scope:
            return _empty(task_id, "BLOCKED_SCOPE", errors=["NOMINATION_SCOPE_MISMATCH"],
                          bundle_digest=checked.get("bundle_digest"))
        discovery = row.get("discovery")
        if (not isinstance(discovery, dict) or discovery.get("trust") != "explicit-metadata-only"
                or discovery.get("root_id") not in project["allowed_roots"]
                or discovery.get("project_id") != project["id"]
                or not _safe_metadata_path(discovery.get("path"))):
            return _empty(task_id, "BLOCKED_SCOPE", errors=["DISCOVERY_ROOT_OR_PROJECT_MISMATCH"],
                          bundle_digest=checked.get("bundle_digest"))
        if discovery.get("revision") != project["revision"]:
            return _empty(task_id, "STALE", errors=["DISCOVERY_REVISION_STALE"],
                          bundle_digest=checked.get("bundle_digest"))
        if key not in validated:
            errors.append("NOMINATION_NOT_IN_VALIDATED_BUNDLE:" + ref["id"])
            continue
        if row.get("self_approved") is True:
            return _empty(task_id, "BLOCKED_AUTHORITY", errors=["SELF_APPROVED_CANDIDATE"],
                          bundle_digest=checked.get("bundle_digest"))
        if row.get("status") in {"retired", "revoked"}:
            return _empty(task_id, "STALE", errors=["RETIRED_OR_REVOKED:" + ref["id"]],
                          bundle_digest=checked.get("bundle_digest"))
        if row.get("rights") != "cleared-fixture":
            decision = "BLOCKED_AUTHORITY" if row.get("rights") == "denied" else "RIGHTS_UNKNOWN"
            return _empty(task_id, decision, errors=["RIGHTS_NOT_CLEARED:" + ref["id"]],
                          bundle_digest=checked.get("bundle_digest"))
        if row.get("evidence") != "verified-fixture":
            return _empty(task_id, "STALE", errors=["EVIDENCE_MISSING_OR_STALE:" + ref["id"]],
                          bundle_digest=checked.get("bundle_digest"))
        if row.get("status") == "candidate":
            gaps.append({"ref": ref, "need": "review-and-external-admission", "dispatch": False})
            continue
        if row.get("status") != "synthetic-admitted-fixture":
            errors.append("NOMINATION_STATUS_INVALID:" + ref["id"])
            continue
        fit = row.get("fit")
        if fit == "none":
            gaps.append({"ref": ref, "need": "specialist-builder-assessment", "dispatch": False})
            continue
        context_bytes = row.get("context_bytes")
        if type(context_bytes) is not int or context_bytes < 0:
            errors.append("CONTEXT_BYTES_INVALID:" + ref["id"])
            continue
        total_bytes += context_bytes
        if row.get("purpose") == "primary-skill":
            primary.append(row)
        if fit == "partial":
            partial.append(row)
        else:
            eligible.append(row)
    if errors:
        return _empty(task_id, errors=sorted(errors), bundle_digest=checked.get("bundle_digest"))
    if any(len(values) > 1 for values in seen.values()):
        return _empty(task_id, "AMBIGUOUS", errors=["DUPLICATE_OR_AMBIGUOUS_LOGICAL_ID"],
                      bundle_digest=checked.get("bundle_digest"))
    if len(primary) > 1:
        return _empty(task_id, "AMBIGUOUS", errors=["MULTIPLE_PRIMARY_SKILLS"],
                      bundle_digest=checked.get("bundle_digest"))
    if primary and primary[0]["ref"]["kind"] != "skill":
        return _empty(task_id, errors=["PRIMARY_SKILL_WRONG_KIND"], bundle_digest=checked.get("bundle_digest"))
    if total_bytes > task["context_budget_bytes"]:
        return _empty(task_id, errors=["CONTEXT_BUDGET_EXCEEDED"], bundle_digest=checked.get("bundle_digest"))

    # A missing or discovery-only primary skill yields a bounded gap, never dispatch.
    if gaps or not primary:
        selected = sorted(({"ref": row["ref"], "purpose": row["purpose"], "rationale": row["rationale"]}
                           for row in eligible if row.get("purpose") != "primary-skill"),
                          key=lambda item: canonical_bytes(item["ref"]))
        gap = {"need": "primary-skill" if not primary else "admission-or-specialist-capability",
               "requests": sorted(gaps, key=lambda item: canonical_bytes(item["ref"])),
               "bounded": True, "dispatch": False}
        return _empty(task_id, "NO_MATCH/GAP", selected=selected, gap=gap,
                      bundle_digest=checked.get("bundle_digest"))

    selected_rows = eligible + ([primary[0]] if primary[0] not in eligible else [])
    if partial:
        base = sorted([task["role_ref"]] + [row["ref"] for row in eligible], key=canonical_bytes)
        proposed = sorted((row["ref"] for row in partial), key=canonical_bytes)
        return _empty(task_id, "ADAPT/PARTIAL", selected=base,
                      adaptation={"base_refs": base, "partial_refs": proposed,
                                  "request": "bounded adaptation candidate; preserve source and test before admission",
                                  "dispatch": False}, bundle_digest=checked.get("bundle_digest"))

    if not isinstance(tool_map, dict) or tool_map.get("schema") != TOOL_MAP_SCHEMA:
        return _empty(task_id, "BLOCKED_HOST", errors=["TOOL_MAP_UNAVAILABLE"], bundle_digest=checked.get("bundle_digest"))
    if (tool_map.get("scope") != scope or tool_map.get("project_id") != project["id"]
            or tool_map.get("revision") != project["revision"]):
        return _empty(task_id, "BLOCKED_SCOPE", errors=["TOOL_MAP_SCOPE_OR_REVISION_MISMATCH"],
                      bundle_digest=checked.get("bundle_digest"))
    tool_decision, tool_rows = _tool_decisions(task, tool_map, set(role_ceiling), scope)
    if tool_decision:
        return _empty(task_id, tool_decision, tools=tool_rows, bundle_digest=checked.get("bundle_digest"))

    chosen = [{"ref": task["role_ref"], "purpose": "role"}]
    chosen.extend({"ref": row["ref"], "purpose": row["purpose"]} for row in selected_rows)
    chosen = sorted(chosen, key=lambda item: (item["purpose"], canonical_bytes(item["ref"])))
    decision = "REUSE" if all(row["fit"] == "exact" for row in selected_rows) else "SELECTED"
    return _empty(task_id, decision, selected=chosen, tools=tool_rows,
                  bundle_digest=checked.get("bundle_digest"))


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("tool_map", type=Path)
    args = parser.parse_args(argv)
    task = _load_cli_input(args.request)
    tool_map = _load_cli_input(args.tool_map)
    if task is None or tool_map is None:
        result = _empty(errors=["INPUT_MALFORMED"])
    else:
        result = select(task, tool_map)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result.get("decision") in {"SELECTED", "REUSE", "ADAPT/PARTIAL", "NO_MATCH/GAP"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
