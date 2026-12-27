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
    CommitFailed, CommitOutcomeUnknown, MemoryConflict, RequestReused, SurrealMemoryPort, StaleVersion,
    _head_key,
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


def import_bootstrap(port: SurrealMemoryPort, batch_id: str, packets: list[dict[str, Any]], *,
                     scope: ReadScope | None = None) -> dict[str, Any]:
    """Import provisional packets without overwriting an existing head. Re-running replays, never duplicates."""
    if scope is not None:
        if not isinstance(scope, ReadScope):
            raise ValueError("A canonical read scope is required")
        verified_packets = []
        versions, logical_ids = set(), set()
        for packet in packets:
            p = verify_packet(packet).to_json()
            if not scope.permits(p):
                raise ValueError("Bootstrap packet is outside the supplied read scope")
            if p["version_id"] in versions or p["logical_id"] in logical_ids:
                raise ValueError("Bootstrap batch has duplicate scoped identities")
            versions.add(p["version_id"])
            logical_ids.add(p["logical_id"])
            verified_packets.append(p)
    else:
        verified_packets = packets
    report: dict[str, Any] = {"imported": 0, "replayed": 0, "conflicts": []}
    for packet in verified_packets:
        p = verify_packet(packet).to_json()
        head = port.head_version(p["logical_id"], p["revision"], p["workspace"])
        if head is not None and head != p["version_id"]:
            report["conflicts"].append(p["version_id"])  # never overwrite a different current head
            continue
        rid = f"bootstrap:{batch_id}:{p['version_id']}"
        already = port.request_receipt(rid) is not None
        try:
            if scope is None:
                port.commit(p, expected_version=head, request_id=rid)
            else:
                port.commit(p, expected_version=head, request_id=rid, scope=scope)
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
        "write_queue": _sorted_rows(port._rows(
            "SELECT meta::id(id) AS rid, seq, state, attempts, expected, packet, reason FROM write_queue")),
    }
    return {"manifest": digest(["raven.snapshot.v1", body]), "body": body}


def verify_snapshot(snapshot: dict[str, Any]) -> None:
    """Validate snapshot integrity and internal references before restore can mutate a store.

    This verifies a consistent export image, not a transactionally frozen concurrent export.
    Callers must quiesce writers while exporting; maintenance of records outside this format
    (including schema migrations and derived indexes) remains a separate operation.
    """
    try:
        if not isinstance(snapshot, dict) or set(snapshot) != {"manifest", "body"}:
            raise SnapshotInvalid("invalid snapshot envelope")
        body = snapshot["body"]
        required_collections = {"versions", "heads", "requests", "edges", "outbox"}
        if (not isinstance(body, dict) or not required_collections <= set(body)
                or set(body) - (required_collections | {"write_queue"})):
            raise SnapshotInvalid("invalid snapshot body")
        if digest(["raven.snapshot.v1", body]) != snapshot["manifest"]:
            raise SnapshotInvalid("manifest does not match body")
        if any(not isinstance(body[k], list) for k in body):
            raise SnapshotInvalid("snapshot collections must be lists")
        queue = body.get("write_queue", [])

        def unique(rows, key, label):
            values = [row[key] for row in rows]
            if len(values) != len(set(values)):
                raise SnapshotInvalid(f"duplicate {label} identity")

        versions = {}
        for row in body["versions"]:
            packet = json.loads(row["canonical"])
            verified = verify_packet(packet)
            vid = row["version_id"]
            if verified.version_id != vid:
                raise SnapshotInvalid(f"version identity mismatch: {vid}")
            if vid in versions:
                raise SnapshotInvalid("duplicate version identity")
            versions[vid] = packet
        unique(body["requests"], "rid", "request")
        unique(body["outbox"], "request_id", "outbox request")
        unique(queue, "rid", "write queue request")
        unique(queue, "seq", "write queue sequence")

        heads = {}
        for head in body["heads"]:
            p = versions.get(head["version_id"])
            if p is None:
                raise SnapshotInvalid("head points at a missing version")
            fields = ("logical_id", "project", "workspace", "revision", "anchor")
            if any(head[field] != p[field] for field in fields):
                raise SnapshotInvalid("head fields disagree with its version")
            identity = (p["logical_id"], p["workspace"], p["revision"])
            if identity in heads:
                raise SnapshotInvalid("duplicate head identity")
            heads[identity] = head["version_id"]
        version_groups = {(p["logical_id"], p["workspace"], p["revision"]) for p in versions.values()}
        if set(heads) != version_groups:
            raise SnapshotInvalid("record identity is missing a current head")

        request_versions = {}
        version_requests = {}
        for row in body["requests"]:
            if row["version_id"] not in versions:
                raise SnapshotInvalid("request points at a missing version")
            request_versions[row["rid"]] = row["version_id"]
            version_requests.setdefault(row["version_id"], set()).add(row["rid"])
        outbox_requests = set()
        for row in body["outbox"]:
            if row["version_id"] not in versions or request_versions.get(row["request_id"]) != row["version_id"]:
                raise SnapshotInvalid("outbox has a dangling request or version reference")
            outbox_requests.add(row["request_id"])
        if outbox_requests != set(request_versions):
            raise SnapshotInvalid("request and outbox rows do not correspond exactly")
        outbox_versions = {row["version_id"] for row in body["outbox"]}
        if outbox_versions != set(versions):
            raise SnapshotInvalid("committed versions are missing request/outbox rows")
        if any(len(version_requests.get(vid, ())) != 1 for vid in versions):
            raise SnapshotInvalid("committed versions must have exactly one request/outbox pair")
        for row in queue:
            if (not isinstance(row.get("rid"), str) or not row["rid"]
                    or type(row.get("seq")) is not int or row["seq"] < 1
                    or row.get("state") not in {"PENDING", "DONE", "REJECTED", "FAILED"}
                    or type(row.get("attempts")) is not int or row["attempts"] < 0
                    or not isinstance(row.get("expected"), str)
                    or not isinstance(row.get("packet"), str)):
                raise SnapshotInvalid("invalid write queue row")
            packet = verify_packet(json.loads(row["packet"])).to_json()
            if row["expected"] and row["expected"] not in versions:
                raise SnapshotInvalid("queued write references a missing expected version")
            receipt_version = request_versions.get(row["rid"])
            if receipt_version is not None and receipt_version != packet["version_id"]:
                raise SnapshotInvalid("queued packet disagrees with its committed request")
            if row["state"] == "DONE" and receipt_version is None:
                raise SnapshotInvalid("completed queue row has no request receipt")
        edge_ids = set()
        canonical_edge_ids = set()
        for version_id, source in versions.items():
            for relation in source["relations"]:
                canonical_edge_ids.add((version_id, source["logical_id"], relation["type"],
                                        relation["target_logical_id"], relation["status"]))
        for edge in body["edges"]:
            if edge["version_id"] not in versions:
                raise SnapshotInvalid("edge points at a missing source version")
            source = versions[edge["version_id"]]
            if edge["logical_id"] != source["logical_id"]:
                raise SnapshotInvalid("edge source identity disagrees with its version")
            identity = (edge["version_id"], edge["type"], edge["target_logical_id"], edge["status"])
            if identity in edge_ids:
                raise SnapshotInvalid("duplicate edge identity")
            edge_ids.add(identity)
            canonical_identity = (edge["version_id"], edge["logical_id"], edge["type"],
                                  edge["target_logical_id"], edge["status"])
            if canonical_identity not in canonical_edge_ids:
                raise SnapshotInvalid("edge disagrees with canonical source relations")
            if not any(rel == {k: edge[k] for k in rel}
                       for rel in source["relations"] if set(rel) == set(edge) - {"logical_id", "version_id"}):
                raise SnapshotInvalid("edge disagrees with canonical source relations")
        if edge_ids != {(version_id, edge_type, target, status)
                        for version_id, _, edge_type, target, status in canonical_edge_ids}:
            raise SnapshotInvalid("snapshot edges do not match canonical source relations")
    except SnapshotInvalid:
        raise
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SnapshotInvalid("malformed snapshot structure") from exc


def restore_snapshot(port: SurrealMemoryPort, snapshot: dict[str, Any]) -> None:
    """Validate the restore plan and atomically guard the target before inserting snapshot rows.

    The empty checks run in the same transaction as the inserts. On the pinned SurrealKV backend,
    a writer committed before this transaction starts is visible to the guard. Snapshot isolation
    does not establish exclusion for a writer committing after this transaction's snapshot begins;
    callers that require that stronger guarantee must serialize restore with writers externally.
    No post-commit readback is used because a mismatch found there could only be reported after
    the transaction had committed.
    """
    verify_snapshot(snapshot)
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
    projected_body = {
        "versions": [{"version_id": row["content"]["version_id"],
                      "canonical": row["content"]["canonical"]} for row in versions],
        "heads": [row["content"] for row in heads],
        "requests": [{"rid": row["rid"], "version_id": row["version_id"]} for row in body["requests"]],
        "edges": body["edges"],
        "outbox": body["outbox"],
    }
    if "write_queue" in body:
        queue_fields = ("seq", "state", "attempts", "expected", "packet", "reason")
        projected_body["write_queue"] = [
            {"rid": row["rid"], **{field: row[field] for field in queue_fields if field in row}}
            for row in body["write_queue"]
        ]
    projected = {"manifest": digest(["raven.snapshot.v1", projected_body]), "body": projected_body}
    verify_snapshot(projected)
    if projected["manifest"] != snapshot["manifest"]:
        raise SnapshotInvalid("restore plan does not match the snapshot manifest")

    try:
        port.transaction("""
BEGIN TRANSACTION;
IF (array::len((SELECT VALUE id FROM record_version LIMIT 1)) > 0
    OR array::len((SELECT VALUE id FROM record_head LIMIT 1)) > 0
    OR array::len((SELECT VALUE id FROM request LIMIT 1)) > 0
    OR array::len((SELECT VALUE id FROM edge LIMIT 1)) > 0
    OR array::len((SELECT VALUE id FROM outbox LIMIT 1)) > 0
    OR array::len((SELECT VALUE id FROM write_queue LIMIT 1)) > 0) {
    THROW 'RESTORE_TARGET_NOT_EMPTY';
};
FOR $v IN $versions { CREATE type::record('record_version', $v.version_id) CONTENT $v.content; };
FOR $h IN $heads { UPSERT type::record('record_head', $h.hk) CONTENT $h.content; };
FOR $q IN $requests { CREATE type::record('request', $q.rid) CONTENT { version_id: $q.version_id }; };
FOR $e IN $edges { CREATE edge CONTENT $e; };
FOR $o IN $outbox { CREATE outbox CONTENT $o; };
FOR $q IN $write_queue { CREATE type::record('write_queue', $q.rid) CONTENT {
    seq: $q.seq, state: $q.state, attempts: $q.attempts, expected: $q.expected,
    packet: $q.packet, reason: $q.reason
}; };
COMMIT TRANSACTION;
""", {"versions": versions, "heads": heads, "requests": body["requests"],
      "edges": body["edges"], "outbox": body["outbox"],
      "write_queue": body.get("write_queue", [])})
    except ThrownError as exc:
        if "RESTORE_TARGET_NOT_EMPTY" in str(exc):
            raise RestoreRefused("target store is not empty (restore transaction)") from exc
        raise
    except AlreadyExistsError as exc:
        raise RestoreRefused("target store changed during restore transaction") from exc


def enqueue(port: SurrealMemoryPort, packet: dict[str, Any], expected_version: str | None,
            request_id: str, capacity: int) -> str:
    """Durably queue one write, bounded by capacity. Returns 'QUEUED' or 'DUPLICATE'."""
    p = verify_packet(packet)

    def replay_state():
        rows = port._rows("SELECT expected, packet FROM type::record('write_queue', $rid)",
                          {"rid": request_id})
        if not rows:
            return None
        row = rows[0]
        if row.get("packet") != p.canonical_json or (row.get("expected") or "") != (expected_version or ""):
            raise RequestReused("write queue request_id was reused with different content")
        return "DUPLICATE"

    existing = replay_state()
    if existing is not None:
        return existing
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
            existing = replay_state()
            if existing is not None:
                return existing
            raise QueueFull(f"queue at capacity {capacity}") from exc
        raise
    except AlreadyExistsError:
        existing = replay_state()
        if existing is not None:
            return existing
        raise
    return "QUEUED"


def _set_state(port: SurrealMemoryPort, request_id: str, state: str, attempts: int, reason: str) -> None:
    port.db.query("UPDATE type::record('write_queue', $rid) SET state = $s, attempts = $a, reason = $r",
                  {"rid": request_id, "s": state, "a": attempts, "r": reason}).execute()


def drain(port: SurrealMemoryPort, limit: int = 10) -> dict[str, int]:
    """Commit pending writes in order; ambiguous outcomes stay PENDING until same-ID reconciliation."""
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
        except CommitOutcomeUnknown:
            try:
                receipt = port.request_receipt(row["rid"])
            except Exception:
                receipt = None
            if receipt is None:
                # Do not consume the bounded known-failure attempts for an uncertain commit.
                report["retry"] += 1
                break
            if receipt.get("version_id") == packet["version_id"]:
                _set_state(port, row["rid"], "DONE", row["attempts"], "")
                report["done"] += 1
                continue
            _set_state(port, row["rid"], "REJECTED", row["attempts"], "request receipt version mismatch")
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
