"""Read-only, hash-verified allowlist from the authorized Raven repository checkpoint."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from raven_core.records import Source, build_record

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "tests" / "fixtures" / "g3-real-raven" / "manifest.json"
MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
SNAPSHOT_BODY = {"base_commit": MANIFEST["base_commit"], "files": MANIFEST["files"]}
SNAPSHOT_SHA256 = hashlib.sha256(
    json.dumps(SNAPSHOT_BODY, sort_keys=True, separators=(",", ":")).encode("utf-8")
).hexdigest()
if MANIFEST.get("snapshot_sha256") != SNAPSHOT_SHA256 \
        or MANIFEST.get("source_revision") != "sha256:" + SNAPSHOT_SHA256:
    raise ValueError("Real-repository manifest revision hash is invalid")
PROJECT = MANIFEST["project_id"]
WORKSPACE = MANIFEST["workspace"]
REVISION = MANIFEST["source_revision"]


def read_file(path: str) -> tuple[bytes, str]:
    if path not in MANIFEST["files"]:
        raise ValueError(f"Path is not in the approved manifest: {path}")
    source = ROOT / Path(*path.split("/"))
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"Approved source is unavailable: {path}")
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != MANIFEST["files"][path]["sha256"]:
        raise ValueError(f"Approved source hash changed: {path}")
    return raw, digest


def build_packets() -> tuple[list[dict], dict[str, str]]:
    records: list[dict] = []
    file_ids: dict[str, str] = {}
    ids: dict[str, str] = {}
    folders: dict[str, str] = {}

    for path in sorted(MANIFEST["files"]):
        folder = path.rsplit("/", 1)[0] if "/" in path else "."
        if folder not in folders:
            packet = build_record(
                project=PROJECT, workspace=WORKSPACE, kind="FOLDER", anchor=folder,
                revision=REVISION, adapter="g3-real-repo-allowlist", extractor_version="1",
                payload={"text": f"Repository folder {folder}"}, status="OBSERVED",
            ).to_json()
            records.append(packet)
            folders[folder] = packet["logical_id"]
        raw, digest = read_file(path)
        text = raw.decode("utf-8")
        lines = text.splitlines() or [""]
        source = Source(path, digest, start_line=1, end_line=len(lines))
        kind = "DATA" if MANIFEST["files"][path]["kind"] == "JSON" else "FILE"
        packet = build_record(
            project=PROJECT, workspace=WORKSPACE, kind=kind, anchor=path, revision=REVISION,
            adapter="g3-real-repo-allowlist", extractor_version="1",
            payload={"text": text, "summary": f"Hash-verified repository file: {path}",
                     "top_level_keys": list(json.loads(text).keys()) if kind == "DATA" else []},
            status="OBSERVED", source=source, parent_id=folders[folder],
        ).to_json()
        records.append(packet)
        file_ids[path] = packet["logical_id"]
        ids[f"file:{path}"] = packet["version_id"]
        if MANIFEST["files"][path]["kind"] == "MARKDOWN":
            doc = build_record(
                project=PROJECT, workspace=WORKSPACE, kind="DOCUMENTATION", anchor=f"doc:{path}",
                revision=REVISION, adapter="g3-real-repo-allowlist", extractor_version="1",
                payload={"text": text, "summary": f"Repository documentation: {path}"},
                status="OBSERVED", source=source, parent_id=packet["logical_id"],
            ).to_json()
            records.append(doc)
            ids[f"doc:{path}"] = doc["version_id"]
        if MANIFEST["files"][path]["kind"] == "PYTHON":
            tree = ast.parse(text, filename=path)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in {
                    "rate_guard", "_apply", "apply_baseline_model_snapshots", "apply_usage_records",
                }:
                    qual = node.name
                    record = build_record(
                        project=PROJECT, workspace=WORKSPACE, kind="SYMBOL",
                        anchor=f"{path}::{qual}", revision=REVISION,
                        adapter="g3-real-repo-allowlist", extractor_version="1",
                        payload={"text": "\n".join(lines[node.lineno - 1:node.end_lineno]),
                                 "summary": f"Source function {qual}"},
                        status="OBSERVED",
                        source=Source(path, digest, qual, node.lineno, node.end_lineno),
                        parent_id=packet["logical_id"],
                    ).to_json()
                    records.append(record)
                    ids[qual] = record["version_id"]
                    ids[f"logical:{qual}"] = record["logical_id"]

    # These edges are syntactically observed direct calls in the allowlisted source.
    # Rebuild the two call-site records with evidenced outgoing relation packets.
    for caller, callee in (("apply_usage_records", "_apply"),
                           ("apply_baseline_model_snapshots", "_apply")):
        target = ids.get(f"logical:{callee}")
        if target is None:
            continue
        old = next(p for p in records if p.get("kind") == "SYMBOL"
                   and p.get("source", {}).get("path") == "raven_telemetry/budget_bridge.py"
                   and p.get("source", {}).get("symbol") == caller)
        replacement = build_record(
            project=PROJECT, workspace=WORKSPACE, kind="SYMBOL", anchor=old["anchor"],
            revision=REVISION, adapter="g3-real-repo-allowlist", extractor_version="1",
            payload=old["payload"], status="OBSERVED",
            source=Source(old["source"]["path"], old["source"]["content_sha256"],
                          old["source"]["symbol"], old["source"]["start_line"], old["source"]["end_line"]),
            parent_id=old["parent_id"],
            relations=[{"type": "CALLS", "target_logical_id": target, "status": "OBSERVED"}],
        ).to_json()
        records[records.index(old)] = replacement
        ids[caller] = replacement["version_id"]
    return records, ids
