"""Offline schema and catalog checks; never an authority or host enforcement layer."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

COMPANY_ROOT = Path(__file__).resolve().parents[3]
if str(COMPANY_ROOT) not in sys.path:
    sys.path.insert(0, str(COMPANY_ROOT))
from raven_core.records import logical_id_for

SCHEMA_PATH = Path(__file__).parent / "schemas" / "capability-artifact.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def canonical_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def content_digest(value):
    body = dict(value)
    body.pop("digest", None)
    return hashlib.sha256(canonical_bytes(body)).hexdigest()


def canonical_logical_id(value):
    """Use the existing records algorithm with a stable anchor and no locator."""
    return logical_id_for(project="raven", workspace=value["scope"], kind="DATA",
                          anchor=f"capability:{value['id']}", path=None)


def _type_ok(value, expected):
    checks = {"object": lambda x: isinstance(x, dict), "array": lambda x: isinstance(x, list),
              "string": lambda x: isinstance(x, str), "integer": lambda x: type(x) is int,
              "number": lambda x: type(x) in (int, float), "boolean": lambda x: type(x) is bool,
              "null": lambda x: x is None}
    return expected in checks and checks[expected](value)


def _walk(value, rule, root, path="$", depth=0):
    if depth > 80:
        return [f"{path}: schema reference depth exceeded"]
    errors = []
    if "$ref" in rule:
        target = root
        for part in rule["$ref"].removeprefix("#/").split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        return _walk(value, target, root, path, depth + 1)
    if "allOf" in rule:
        for sub in rule["allOf"]:
            errors.extend(_walk(value, sub, root, path, depth + 1))
    if "oneOf" in rule:
        results = [_walk(value, sub, root, path, depth + 1) for sub in rule["oneOf"]]
        matches = sum(not result for result in results)
        if matches == 0:
            errors.extend(min(results, key=len))
        elif matches > 1:
            errors.append(f"{path}: expected exactly one matching schema")
    expected = rule.get("type")
    if expected:
        options = expected if isinstance(expected, list) else [expected]
        if not any(_type_ok(value, t) for t in options):
            return errors + [f"{path}: expected type {expected}"]
    if "const" in rule and value != rule["const"]:
        errors.append(f"{path}: expected {rule['const']!r}")
    if "enum" in rule and value not in rule["enum"]:
        errors.append(f"{path}: value is not in enum")
    if isinstance(value, str):
        if len(value) < rule.get("minLength", 0): errors.append(f"{path}: string too short")
        if len(value) > rule.get("maxLength", float("inf")): errors.append(f"{path}: string too long")
        if "pattern" in rule and re.search(rule["pattern"], value) is None:
            errors.append(f"{path}: string does not match pattern")
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0): errors.append(f"{path}: array too short")
        if rule.get("uniqueItems") and len({canonical_bytes(x) for x in value}) != len(value):
            errors.append(f"{path}: array items are not unique")
        if "items" in rule:
            for i, item in enumerate(value): errors.extend(_walk(item, rule["items"], root, f"{path}[{i}]", depth + 1))
    if isinstance(value, dict):
        missing = set(rule.get("required", [])) - set(value)
        errors.extend(f"{path}.{key}: required property missing" for key in sorted(missing))
        properties = rule.get("properties", {})
        for key, item in value.items():
            if key in properties:
                errors.extend(_walk(item, properties[key], root, f"{path}.{key}", depth + 1))
            elif rule.get("additionalProperties") is False:
                errors.append(f"{path}.{key}: additional property forbidden")
            elif isinstance(rule.get("additionalProperties"), dict):
                errors.extend(_walk(item, rule["additionalProperties"], root, f"{path}.{key}", depth + 1))
        if rule.get("unevaluatedProperties") is False:
            allowed = set(properties)
            for sub in rule.get("allOf", []):
                allowed.update(sub.get("properties", {}))
                ref = sub.get("$ref", "")
                if ref.startswith("#/$defs/"):
                    allowed.update(root["$defs"][ref.rsplit("/", 1)[-1]].get("properties", {}))
            errors.extend(f"{path}.{key}: unevaluated property forbidden" for key in sorted(set(value) - allowed))
    return errors


def errors_for_schema(value):
    return sorted(_walk(value, SCHEMA, SCHEMA))


def validate_catalog(artifacts, task=None, *, host=None, ceiling=None):
    """Return stable error codes; discovery/status do not authorize execution."""
    errors = []
    by_ref = {}
    by_identity = {}
    for item in artifacts:
        errors.extend(errors_for_schema(item))
        key = (item.get("id"), item.get("version"))
        if key in by_ref:
            errors.append(f"CONFLICTING_ID_VERSION:{key[0]}@{key[1]}")
        else:
            by_ref[key] = item
            by_identity.setdefault(item.get("id"), set()).add(item.get("version"))
        if item.get("digest") != content_digest(item):
            errors.append(f"DIGEST_MISMATCH:{key[0]}@{key[1]}")
        if item.get("logical_id") != canonical_logical_id(item):
            errors.append(f"LOGICAL_ID_MISMATCH:{key[0]}")

    def resolve(ref, *, approved=True):
        key = (ref.get("id"), ref.get("version"))
        found = by_ref.get(key)
        if found is None:
            errors.append(f"MISSING_OR_STALE_REF:{key[0]}@{key[1]}")
            return None
        if ref.get("digest") != found.get("digest") or ref.get("scope") != found.get("scope"):
            errors.append(f"STALE_REF:{key[0]}@{key[1]}")
        if approved and found.get("status") != "approved":
            errors.append(f"UNAPPROVED_DEPENDENCY:{key[0]}@{key[1]}")
        if found.get("status") in {"retired", "rejected", "superseded"}:
            errors.append(f"RETIRED_DEPENDENCY:{key[0]}@{key[1]}")
        if found.get("rights") != "cleared":
            errors.append(f"RIGHTS_NOT_CLEARED:{key[0]}@{key[1]}")
        return found

    for item in artifacts:
        for ref in item.get("depends_on", []):
            resolve(ref)
        if item.get("compatibility", {}).get("status") == "unknown":
            # Unknown compatibility is recorded; safe fallback is no host projection.
            pass

    graph = {(x.get("id"), x.get("version")): [(d.get("id"), d.get("version"))
                                                 for d in x.get("depends_on", [])]
             for x in artifacts}
    visiting, visited = set(), set()
    def visit(node):
        if node in visiting:
            errors.append(f"DEPENDENCY_CYCLE:{node[0]}@{node[1]}")
            return
        if node in visited:
            return
        visiting.add(node)
        for child in graph.get(node, []):
            if child in graph:
                visit(child)
        visiting.remove(node)
        visited.add(node)
    for node in sorted(graph):
        visit(node)

    if task is not None:
        errors.extend(errors_for_schema(task))
        role = resolve(task.get("role", {}))
        primary = resolve(task.get("primary_skill", {}))
        secondary = task.get("secondary_skill")
        if secondary:
            other = resolve(secondary)
            if secondary.get("id") == task.get("primary_skill", {}).get("id"):
                errors.append("DUPLICATE_PRIMARY_SKILL")
            if other and not secondary.get("distinct_check", "").strip():
                errors.append("SECONDARY_WITHOUT_DISTINCT_CHECK")
        if role:
            requested = set(task.get("capabilities", []))
            role_ceiling = set(role.get("ceiling", []))
            if not requested <= role_ceiling:
                errors.append("OVER_ROLE_CEILING")
            if ceiling is not None and not requested <= set(ceiling):
                errors.append("OVER_EXTERNAL_CEILING")
        if primary and host is not None:
            compat = primary.get("compatibility", {})
            if host not in compat.get("hosts", []) or compat.get("status") != "verified":
                errors.append("HOST_COMPATIBILITY_UNKNOWN_OR_INCOMPATIBLE")

    return sorted(set(errors))


def deterministic_bytes(value):
    """Canonical JSON bytes, matching raven_core.records.encode's Python contract."""
    return canonical_bytes(value)
