"""Deterministic runner for frozen semantic-IR building-block fixtures."""
from __future__ import annotations

from hashlib import sha256
import argparse
import json
from pathlib import Path
from typing import Any

from raven_knowledge.reference_interpreter import interpret_semantic_ir


MANIFEST_SCHEMA = "raven.semantic-batch"
MANIFEST_VERSION = 1
CASE_STATUSES = {"PASS", "FAIL", "BLOCKED", "UNKNOWN"}


def _failure(case_id: str, status: str, reason: str, **details: Any) -> dict[str, Any]:
    result = {"case_id": case_id, "status": status, "reason": reason}
    if details:
        result["diff"] = details
    return result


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
            or set(manifest) != {"schema", "version", "tested_source_revision", "cases"}
            or manifest.get("schema") != MANIFEST_SCHEMA
            or type(manifest.get("version")) is not int
            or manifest["version"] != MANIFEST_VERSION
            or not isinstance(manifest.get("tested_source_revision"), str)
            or len(manifest["tested_source_revision"]) != 40
            or any(character not in "0123456789abcdef" for character in manifest["tested_source_revision"])
            or not isinstance(manifest.get("cases"), list) or not manifest["cases"]):
        return {"schema": MANIFEST_SCHEMA, "version": MANIFEST_VERSION, "status": "BLOCKED",
                "manifest": str(path), "manifest_error": "MANIFEST_SHAPE_INVALID", "cases": []}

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
        differences = {key: {"expected": expected[key], "actual": actual[key]}
                       for key in sorted(expected_fields - {"status"}) if expected[key] != actual[key]}
        if differences:
            results.append(_failure(case_id, "FAIL", "FROZEN_EXPECTATION_MISMATCH", **differences))
        else:
            results.append({"case_id": case_id, "status": "PASS", "packet_sha256": packet_hash})

    counts = {status: sum(result["status"] == status for result in results) for status in sorted(CASE_STATUSES)}
    overall = ("FAIL" if counts["FAIL"] else "BLOCKED" if counts["BLOCKED"]
               else "UNKNOWN" if counts["UNKNOWN"] else "PASS")
    return {"schema": MANIFEST_SCHEMA, "version": MANIFEST_VERSION, "status": overall,
            "tested_source_revision": manifest["tested_source_revision"],
            "manifest_sha256": sha256(manifest_bytes).hexdigest(), "newline_mode": newline_mode,
            "counts": counts, "cases": results}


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
