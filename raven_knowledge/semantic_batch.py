"""Deterministic runner for frozen semantic-IR building-block fixtures."""
from __future__ import annotations

from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
from typing import Any

from raven_knowledge.reference_interpreter import interpret_semantic_ir


MANIFEST_SCHEMA = "raven.semantic-batch"
MANIFEST_VERSION = 3
CASE_STATUSES = {"PASS", "FAIL", "BLOCKED", "UNKNOWN"}
IDENTITY_MODULES = ("raven_knowledge/semantic_batch.py",
                    "raven_knowledge/reference_interpreter.py",
                    "raven_knowledge/semantic_ir.py")
COMPOSITION_IDENTITY_MODULES = IDENTITY_MODULES + (
    "raven_knowledge/python_semantics.py", "raven_knowledge/cpp_semantics.py",
    "raven_knowledge/adapters.py")
PINNED_ATLAS_REVISION = "7f4dd29730a9a06b094765748c401f114e9e806a"


def _failure(case_id: str, status: str, reason: str, **details: Any) -> dict[str, Any]:
    result = {"case_id": case_id, "status": status, "reason": reason}
    if details:
        result["diff"] = details
    return result


def _git_revision(root: Path) -> str | None:
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, timeout=3, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    revision = result.stdout.strip()
    return revision if len(revision) == 40 and all(char in "0123456789abcdef" for char in revision) else None


def _typed_event_bytes(events: Any) -> bytes:
    if not isinstance(events, list):
        raise ValueError("events must be an ordered list")
    for event in events:
        if (not isinstance(event, dict) or set(event) != {"kind", "value"}
                or type(event["kind"]) is not str
                or type(event["value"]) not in {str, int, bool}):
            raise ValueError("each event requires a string kind and exact JSON scalar value")
    return json.dumps(events, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def run_manifest(manifest_path: str | Path, *, newline_mode: str = "CRLF") -> dict[str, Any]:
    """Check pinned packet bytes, then compare oracle output/events to frozen expectations.

    A PASS contains no diff. Any mismatch contains only the mismatching fields.
    Missing or malformed evidence is BLOCKED; an explicitly unavailable expected
    contract is UNKNOWN and never upgraded by the runner.
    """
    path = Path(manifest_path)
    try:
        manifest_bytes = path.read_bytes()
        manifest = json.loads(manifest_bytes)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"schema": MANIFEST_SCHEMA, "version": MANIFEST_VERSION, "status": "BLOCKED",
                "manifest": str(path), "manifest_error": type(exc).__name__, "cases": []}
    if (not isinstance(manifest, dict)
            or manifest.get("schema") != MANIFEST_SCHEMA
            or type(manifest.get("version")) is not int
            or manifest["version"] not in {1, 2, 3}
            or not isinstance(manifest.get("cases"), list) or not manifest["cases"]):
        return {"schema": MANIFEST_SCHEMA, "version": MANIFEST_VERSION, "status": "BLOCKED",
                "manifest": str(path), "manifest_error": "MANIFEST_SHAPE_INVALID", "cases": []}

    version = manifest["version"]
    if version == 1:
        expected_top_level = {"schema", "version", "tested_source_revision", "cases"}
        baseline_key = "tested_source_revision"
    elif version == 2:
        expected_top_level = {"schema", "version", "adapter_baseline_revision", "evaluated_modules", "cases"}
        baseline_key = "adapter_baseline_revision"
    else:
        expected_top_level = {"schema", "version", "adapter_baseline_revision", "evaluated_modules",
                              "pinned_atlas_revision", "cases"}
        baseline_key = "adapter_baseline_revision"
    baseline = manifest.get(baseline_key)
    if (set(manifest) != expected_top_level or not isinstance(baseline, str)
            or len(baseline) != 40 or any(character not in "0123456789abcdef" for character in baseline)):
        return {"schema": MANIFEST_SCHEMA, "version": version, "status": "BLOCKED",
                "manifest": str(path), "manifest_error": "REVISION_OR_MANIFEST_IDENTITY_INVALID", "cases": []}

    repo_root = Path(__file__).resolve().parents[1]
    evaluated_revision = _git_revision(repo_root) if version in {2, 3} else None
    evaluated_modules: dict[str, str] = {}
    atlas_revision = None
    if version in {2, 3}:
        identity_modules = IDENTITY_MODULES if version == 2 else COMPOSITION_IDENTITY_MODULES
        expected_modules = manifest["evaluated_modules"]
        if (not isinstance(expected_modules, dict) or set(expected_modules) != set(identity_modules)
                or any(type(digest) is not str or len(digest) != 64
                       or any(character not in "0123456789abcdef" for character in digest)
                       for digest in expected_modules.values())):
            return {"schema": MANIFEST_SCHEMA, "version": version, "status": "BLOCKED",
                    "manifest": str(path), "manifest_error": "MODULE_IDENTITY_INVALID", "cases": []}
        for module_path in identity_modules:
            module_file = (repo_root / module_path).resolve()
            try:
                module_file.relative_to(repo_root.resolve())
                evaluated_modules[module_path] = sha256(module_file.read_bytes()).hexdigest()
            except (OSError, ValueError):
                return {"schema": MANIFEST_SCHEMA, "version": version, "status": "BLOCKED",
                        "manifest": str(path), "manifest_error": "EVALUATED_MODULE_UNAVAILABLE",
                        "module": module_path, "cases": []}
        mismatches = {module: {"expected": expected_modules[module], "actual": evaluated_modules[module]}
                      for module in identity_modules if expected_modules[module] != evaluated_modules[module]}
        if version == 3:
            try:
                result = subprocess.run(["git", "status", "--porcelain=v1", "--untracked-files=no", "--",
                                         *identity_modules], cwd=repo_root, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True, timeout=3, check=True)
                tracked_identity_changes = result.stdout
            except (OSError, subprocess.SubprocessError):
                tracked_identity_changes = "STATUS_UNAVAILABLE"
            if tracked_identity_changes:
                mismatches["tracked_identity_worktree"] = {
                    "expected": "clean", "actual": tracked_identity_changes.strip()}
            try:
                result = subprocess.run(["git", "-C", str(repo_root / "References" / "Pseudo-Atlas"),
                                         "rev-parse", "HEAD"], cwd=repo_root, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True, timeout=3, check=True)
                atlas_revision = result.stdout.strip()
            except (OSError, subprocess.SubprocessError):
                atlas_revision = None
            if atlas_revision != manifest.get("pinned_atlas_revision") or atlas_revision != PINNED_ATLAS_REVISION:
                mismatches["References/Pseudo-Atlas"] = {
                    "expected": manifest.get("pinned_atlas_revision"), "actual": atlas_revision}
        if evaluated_revision is None or mismatches:
            return {"schema": MANIFEST_SCHEMA, "version": version, "status": "BLOCKED",
                    "manifest_sha256": sha256(manifest_bytes).hexdigest(),
                    "adapter_baseline_revision": baseline, "evaluated_git_revision": evaluated_revision,
                    "evaluated_module_sha256": evaluated_modules, "identity_status": "BLOCKED",
                    "identity_diff": mismatches, "cases": []}

    results: list[dict[str, Any]] = []
    root = path.parent
    case_ids = [item.get("id") for item in manifest["cases"] if isinstance(item, dict)]
    if (len(case_ids) != len(manifest["cases"])
            or any(type(case_id) is not str for case_id in case_ids)
            or len(set(case_ids)) != len(case_ids)):
        return {"schema": MANIFEST_SCHEMA, "version": MANIFEST_VERSION, "status": "BLOCKED",
                "manifest": str(path), "manifest_error": "CASE_IDS_INVALID_OR_DUPLICATED", "cases": []}
    required = {"id", "packet", "packet_sha256", "expected"}
    expected_fields = {"status", "stdout_hex", "stderr_hex", "exit_status", "event_kinds"}
    if version in {2, 3}:
        expected_fields.add("events")
    for item in manifest["cases"]:
        case_id = item.get("id", "<invalid>") if isinstance(item, dict) else "<invalid>"
        if (not isinstance(item, dict) or set(item) != required
                or not isinstance(item.get("id"), str)
                or not isinstance(item.get("packet"), str)
                or not isinstance(item.get("expected"), dict)
                or set(item["expected"]) != expected_fields):
            results.append(_failure(case_id, "BLOCKED", "CASE_MANIFEST_SHAPE_INVALID"))
            continue
        expected = item["expected"]
        if expected["status"] == "UNKNOWN":
            results.append(_failure(case_id, "UNKNOWN", "EXPECTED_CONTRACT_UNAVAILABLE"))
            continue
        if (expected["status"] != "READY" or type(expected["exit_status"]) is not int
                or not isinstance(expected["stdout_hex"], str)
                or not isinstance(expected["stderr_hex"], str)
                or not isinstance(expected["event_kinds"], list)
                or any(type(kind) is not str for kind in expected["event_kinds"])):
            results.append(_failure(case_id, "BLOCKED", "EXPECTED_CONTRACT_INVALID"))
            continue
        packet_path = (root / item["packet"]).resolve()
        try:
            packet_path.relative_to(root.resolve())
            packet_bytes = packet_path.read_bytes()
            packet_hash = sha256(packet_bytes).hexdigest()
            if packet_hash != item["packet_sha256"]:
                results.append(_failure(case_id, "BLOCKED", "PACKET_HASH_MISMATCH",
                                        expected_sha256=item["packet_sha256"],
                                        actual_sha256=packet_hash))
                continue
            packet = json.loads(packet_bytes)
            if not isinstance(packet, dict) or packet.get("status") != "READY":
                results.append(_failure(case_id, "UNKNOWN", "PACKET_NOT_READY",
                                        packet_status=packet.get("status") if isinstance(packet, dict) else None))
                continue
            interpreted = interpret_semantic_ir(packet, newline_mode=newline_mode)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            results.append(_failure(case_id, "BLOCKED", "PACKET_UNREADABLE_OR_INVALID",
                                    error=type(exc).__name__))
            continue
        actual = {"stdout_hex": interpreted.stdout.hex(), "stderr_hex": interpreted.stderr.hex(),
                  "exit_status": interpreted.process_exit_status,
                  "event_kinds": [event.kind for event in interpreted.events]}
        if version in {2, 3}:
            actual["events"] = [{"kind": event.kind, "value": event.value} for event in interpreted.events]
            try:
                expected_event_bytes = _typed_event_bytes(expected["events"])
                actual_event_bytes = _typed_event_bytes(actual["events"])
            except ValueError as exc:
                results.append(_failure(case_id, "BLOCKED", "EXPECTED_EVENT_SHAPE_INVALID",
                                        error=str(exc)))
                continue
            differences = {key: {"expected": expected[key], "actual": actual[key]}
                           for key in sorted(expected_fields - {"status", "events"})
                           if expected[key] != actual[key]}
            if expected_event_bytes != actual_event_bytes:
                differences["events"] = {"expected": expected["events"], "actual": actual["events"]}
        else:
            differences = {key: {"expected": expected[key], "actual": actual[key]}
                           for key in sorted(expected_fields - {"status"}) if expected[key] != actual[key]}
        if differences:
            results.append(_failure(case_id, "FAIL", "FROZEN_EXPECTATION_MISMATCH", **differences))
        else:
            results.append({"case_id": case_id, "status": "PASS", "packet_sha256": packet_hash})

    counts = {status: sum(result["status"] == status for result in results) for status in sorted(CASE_STATUSES)}
    overall = ("FAIL" if counts["FAIL"] else "BLOCKED" if counts["BLOCKED"]
               else "UNKNOWN" if counts["UNKNOWN"] else "PASS")
    result = {"schema": MANIFEST_SCHEMA, "version": version, "status": overall,
            "manifest_sha256": sha256(manifest_bytes).hexdigest(), "newline_mode": newline_mode,
            "counts": counts, "cases": results}
    if version == 1:
        result.update({"tested_source_revision": baseline, "identity_status": "NOT_VERIFIED_V1",
                       "claim_level": "EVENT_KINDS_ONLY_LEGACY"})
    elif version == 2:
        result.update({"adapter_baseline_revision": baseline, "evaluated_git_revision": evaluated_revision,
                       "evaluated_module_sha256": evaluated_modules, "identity_status": "VERIFIED"})
    else:
        result.update({"adapter_baseline_revision": baseline, "evaluated_git_revision": evaluated_revision,
                       "evaluated_module_sha256": evaluated_modules, "pinned_atlas_revision": atlas_revision,
                       "identity_status": "VERIFIED"})
    return result


__all__ = ["MANIFEST_SCHEMA", "MANIFEST_VERSION", "run_manifest"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--newline", choices=("LF", "CRLF"), default="CRLF")
    arguments = parser.parse_args(argv)
    result = run_manifest(arguments.manifest, newline_mode=arguments.newline)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
