"""G2 operations over the canonical memory port: bootstrap import and cutover, snapshot export and
restore, and a bounded durable write queue.

Everything is written through SurrealMemoryPort.commit or as one SurrealQL transaction on the same
tables. There is no second store. Replays rely on the stored request receipts.
"""
from __future__ import annotations

import json
from typing import Any

from surrealdb.errors import AlreadyExistsError, ThrownError

from raven_core.records import ReadScope, digest, verify_packet
from raven_memory.surreal_port import (
    CommitFailed, MemoryConflict, SurrealMemoryPort, StaleVersion, _head_key,
)

MAX_ATTEMPTS = 3


class CutoverRefused(Exception):
    """Some imported versions are not the current head; the cutover marker is not written."""


class SnapshotInvalid(Exception):
    """Manifest or content does not match the snapshot; nothing is restored."""


class RestoreRefused(Exception):
    """Target store is not empty; restore is refused."""


class QueueFull(Exception):
    """Pending write queue is at capacity; the caller must back off."""


def _sorted_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda r: json.dumps(r, sort_keys=True))


def import_bootstrap(port: SurrealMemoryPort, batch_id: str, packets: list[dict[str, Any]]) -> dict[str, Any]:
    """Import provisional packets without overwriting an existing head. Re-running replays, never duplicates."""
    report: dict[str, Any] = {"imported": 0, "replayed": 0, "conflicts": []}
    for packet in packets:
        p = verify_packet(packet).to_json()
        head = port.head_version(p["logical_id"], p["revision"], p["workspace"])
        if head is not None and head != p["version_id"]:
            report["conflicts"].append(p["version_id"])  # never overwrite a different current head
            continue
        rid = f"bootstrap:{batch_id}:{p['version_id']}"
        already = port.request_receipt(rid) is not None
        try:
            port.commit(p, expected_version=head, request_id=rid)
        except StaleVersion:
            report["conflicts"].append(p["version_id"])
            continue
        report["replayed" if already else "imported"] += 1
    return report


def cutover(port: SurrealMemoryPort, batch_id: str, packets: list[dict[str, Any]]) -> str:
    """Write the cutover marker only after every imported version is the current head."""
    missing = []
    ids = []
    for packet in packets:
        p = verify_packet(packet).to_json()
        ids.append(p["version_id"])
        if port.head_version(p["logical_id"], p["revision"], p["workspace"]) != p["version_id"]:
            missing.append(p["version_id"])
    if missing:
        raise CutoverRefused(missing)
    manifest = digest(["raven.cutover.v1", batch_id, sorted(ids)])
    port.db.query("UPSERT meta:cutover CONTENT $c", {"c": {"batch_id": batch_id, "manifest": manifest,
                                                          "count": len(ids)}}).execute()
    return manifest


def export_snapshot(port: SurrealMemoryPort) -> dict[str, Any]:
    body = {
        "versions": _sorted_rows(port._rows("SELECT version_id, canonical FROM record_version")),
        "heads": _sorted_rows(port._rows(
            "SELECT version_id, logical_id, project, workspace, revision, anchor FROM record_head")),
        "requests": _sorted_rows(port._rows("SELECT meta::id(id) AS rid, version_id FROM request")),
        "edges": _sorted_rows(port._rows("SELECT * OMIT id FROM edge")),
        "outbox": _sorted_rows(port._rows("SELECT * OMIT id FROM outbox")),
    }
    return {"manifest": digest(["raven.snapshot.v1", body]), "body": body}


def verify_snapshot(snapshot: dict[str, Any]) -> None:
    body = snapshot["body"]
    if digest(["raven.snapshot.v1", body]) != snapshot["manifest"]:
        raise SnapshotInvalid("manifest does not match body")
    versions = {v["version_id"]: json.loads(v["canonical"]) for v in body["versions"]}
    for vid, packet in versions.items():
        if verify_packet(packet).version_id != vid:
            raise SnapshotInvalid(f"version identity mismatch: {vid}")
    for head in body["heads"]:
        if head["version_id"] not in versions:
            raise SnapshotInvalid("head points at a version missing from the snapshot")


def restore_snapshot(port: SurrealMemoryPort, snapshot: dict[str, Any]) -> None:
    """Verify first, restore all rows in one transaction, then re-export and compare the manifest."""
    verify_snapshot(snapshot)
    if port._rows("SELECT VALUE version_id FROM record_version LIMIT 1"):
        raise RestoreRefused("target store is not empty")
    body = snapshot["body"]
    versions = []
    for v in body["versions"]:
        p = json.loads(v["canonical"])
        versions.append({"version_id": p["version_id"], "content": {
            "version_id": p["version_id"], "logical_id": p["logical_id"], "project": p["project"],
            "workspace": p["workspace"], "revision": p["revision"], "anchor": p["anchor"],
            "status": p["status"], "canonical": v["canonical"]}})
    heads = [{"hk": _head_key(h["logical_id"], h["revision"], h["workspace"]),
              "content": {k: h[k] for k in ("version_id", "logical_id", "project", "workspace", "revision", "anchor")}}
             for h in body["heads"]]
    port.transaction("""
BEGIN TRANSACTION;
FOR $v IN $versions { CREATE type::record('record_version', $v.version_id) CONTENT $v.content; };
FOR $h IN $heads { UPSERT type::record('record_head', $h.hk) CONTENT $h.content; };
FOR $q IN $requests { CREATE type::record('request', $q.rid) CONTENT { version_id: $q.version_id }; };
FOR $e IN $edges { CREATE edge CONTENT $e; };
FOR $o IN $outbox { CREATE outbox CONTENT $o; };
COMMIT TRANSACTION;
""", {"versions": versions, "heads": heads, "requests": body["requests"],
      "edges": body["edges"], "outbox": body["outbox"]})
    if export_snapshot(port)["manifest"] != snapshot["manifest"]:
        raise SnapshotInvalid("restored store does not match the snapshot manifest")


def enqueue(port: SurrealMemoryPort, packet: dict[str, Any], expected_version: str | None,
            request_id: str, capacity: int) -> str:
    """Durably queue one write, bounded by capacity. Returns 'QUEUED' or 'DUPLICATE'."""
    p = verify_packet(packet)
    try:
        port.transaction("""
BEGIN TRANSACTION;
LET $pending = (SELECT count() AS n FROM write_queue WHERE state = 'PENDING' GROUP ALL)[0].n ?? 0;
IF $pending >= $cap { THROW 'QUEUE_FULL'; };
LET $last = (SELECT VALUE seq FROM write_queue ORDER BY seq DESC LIMIT 1)[0];
CREATE type::record('write_queue', $rid) CONTENT { seq: ($last ?? 0) + 1, state: 'PENDING', attempts: 0, expected: $expected, packet: $canon };
COMMIT TRANSACTION;
""", {"cap": capacity, "rid": request_id, "expected": expected_version or "", "canon": p.canonical_json})
    except ThrownError as exc:
        if "QUEUE_FULL" in str(exc):
            raise QueueFull(f"queue at capacity {capacity}") from exc
        raise
    except AlreadyExistsError:
        return "DUPLICATE"
    return "QUEUED"


def _set_state(port: SurrealMemoryPort, request_id: str, state: str, attempts: int, reason: str) -> None:
    port.db.query("UPDATE type::record('write_queue', $rid) SET state = $s, attempts = $a, reason = $r",
                  {"rid": request_id, "s": state, "a": attempts, "r": reason}).execute()


def drain(port: SurrealMemoryPort, limit: int = 10) -> dict[str, int]:
    """Commit pending writes in order. Stops at the first transient failure to preserve order."""
    report = {"done": 0, "rejected": 0, "retry": 0, "failed": 0}
    rows = port._rows("SELECT meta::id(id) AS rid, expected, packet, attempts FROM write_queue "
                      "WHERE state = 'PENDING' ORDER BY seq LIMIT $n", {"n": limit})
    for row in rows:
        packet = json.loads(row["packet"])
        try:
            port.commit(packet, expected_version=row["expected"] or None, request_id=row["rid"])
        except StaleVersion:
            _set_state(port, row["rid"], "REJECTED", row["attempts"], "stale expected version")
            report["rejected"] += 1
            continue
        except (MemoryConflict, CommitFailed) as exc:
            attempts = row["attempts"] + 1
            state = "FAILED" if attempts >= MAX_ATTEMPTS else "PENDING"
            _set_state(port, row["rid"], state, attempts, type(exc).__name__)
            report["failed" if state == "FAILED" else "retry"] += 1
            break
        _set_state(port, row["rid"], "DONE", row["attempts"], "")
        report["done"] += 1
    return report
