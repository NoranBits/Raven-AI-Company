"""Durable coordinator-facing lifecycle notifications, stored in the G2 memory outbox."""
from __future__ import annotations

from typing import Any, Callable

from raven_core.records import ReadScope, build_record
from raven_memory.budget import BudgetGateError
from raven_memory.surreal_port import RequestReused, SurrealMemoryPort

STATUSES = frozenset({"COMPLETED", "FAILED", "NEEDS_INTERVENTION"})


class NotificationDeliveryError(RuntimeError):
    """The lifecycle outcome could not be persisted for the coordinator."""


class NotificationConflict(RuntimeError):
    """A notification acknowledgement ID was reused or the outbox row changed unexpectedly."""


def persist_notification(
    port: SurrealMemoryPort,
    scope: ReadScope,
    *,
    notification_id: str,
    coordinator_ref: str,
    run_id: str,
    task_id: str,
    status: str,
    evidence: list[str],
    error_class: str | None = None,
) -> dict[str, Any]:
    """Persist an idempotent coordinator notification; the G2 outbox carries delivery work."""
    if not notification_id or not coordinator_ref or not run_id or not task_id:
        raise ValueError("notification, coordinator, run and task IDs are required")
    if status not in STATUSES:
        raise ValueError("Unknown lifecycle notification status")
    anchor = f"notification:{notification_id}"
    payload = {"notification_id": notification_id, "coordinator_ref": coordinator_ref,
               "run_id": run_id, "task_id": task_id, "status": status, "error_class": error_class}
    existing = port.search_exact(scope, anchor)
    if existing:
        packet = existing[0]
        if packet["payload"] != payload or packet.get("evidence", []) != evidence:
            raise RequestReused("notification ID was reused with different content")
        return {"notification_id": notification_id, "version_id": packet["version_id"], "duplicate": True}
    packet = build_record(
        project=scope.project,
        workspace=scope.workspace,
        kind="EVENT",
        anchor=anchor,
        revision=scope.revision,
        adapter="lifecycle-notification",
        extractor_version="1",
        payload=payload,
        status="VERIFIED" if evidence else "OBSERVED",
        evidence=evidence,
    ).to_json()
    receipt = port.commit(
        packet,
        request_id=f"notification:{scope.project}:{scope.workspace}:{notification_id}",
        scope=scope,
    )
    return {"notification_id": notification_id, "version_id": receipt["version_id"], "duplicate": False}


def pending_notifications(
    port: SurrealMemoryPort, scope: ReadScope, *, coordinator_ref: str, limit: int = 100,
) -> list[dict[str, Any]]:
    """Replay durable G2 outbox notifications for one exact scope and coordinator."""
    if not coordinator_ref or type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("coordinator_ref and a limit from 1 through 1000 are required")
    pending = []
    for record in port.current_records(scope, limit=1000):
        payload = record["payload"]
        if record["adapter"] != "lifecycle-notification" \
                or payload.get("coordinator_ref") != coordinator_ref:
            continue
        request_id = f"notification:{scope.project}:{scope.workspace}:{payload['notification_id']}"
        rows = port._rows("SELECT * FROM outbox WHERE request_id = $r AND version_id = $v",
                          {"r": request_id, "v": record["version_id"]})
        if len(rows) != 1:
            raise NotificationConflict("Notification must have exactly one durable outbox row")
        if rows[0].get("state") == "PENDING":
            pending.append({"packet": record, "outbox": rows[0]})
    return sorted(pending, key=lambda row: row["packet"]["payload"]["notification_id"])[:limit]


def acknowledge_notification(
    port: SurrealMemoryPort, scope: ReadScope, *, notification_id: str,
    coordinator_ref: str, acknowledgement_id: str, delivery_ref: str, acknowledged_at: str,
) -> dict[str, Any]:
    """Mark the existing G2 outbox row delivered; repeated identical acknowledgements replay safely."""
    if not all((notification_id, coordinator_ref, acknowledgement_id, delivery_ref, acknowledged_at)):
        raise ValueError("notification, coordinator, acknowledgement, delivery and time are required")
    packets = port.search_exact(scope, f"notification:{notification_id}")
    if not packets:
        raise NotificationConflict("Notification is missing or outside the authorized scope")
    packet = packets[0]
    payload = packet["payload"]
    if payload.get("coordinator_ref") != coordinator_ref:
        raise NotificationConflict("Notification belongs to a different coordinator")
    request_id = f"notification:{scope.project}:{scope.workspace}:{notification_id}"
    rows = port._rows("SELECT * FROM outbox WHERE request_id = $r AND version_id = $v",
                      {"r": request_id, "v": packet["version_id"]})
    if len(rows) != 1:
        raise NotificationConflict("Notification must have exactly one durable outbox row")
    row = rows[0]
    if row.get("state") == "DELIVERED":
        if row.get("acknowledgement_id") == acknowledgement_id and row.get("delivery_ref") == delivery_ref:
            return {"notification_id": notification_id, "state": "DELIVERED", "duplicate": True}
        raise NotificationConflict("Notification already has a different delivery acknowledgement")
    if row.get("state") != "PENDING":
        raise NotificationConflict(f"Unexpected outbox state: {row.get('state')}")
    port.db.query(
        "UPDATE outbox SET state = 'DELIVERED', acknowledgement_id = $a, delivery_ref = $d, "
        "acknowledged_at = $t WHERE request_id = $r AND version_id = $v AND state = 'PENDING'",
        {"a": acknowledgement_id, "d": delivery_ref, "t": acknowledged_at,
         "r": request_id, "v": packet["version_id"]},
    ).execute()
    updated = port._rows("SELECT * FROM outbox WHERE request_id = $r AND version_id = $v",
                         {"r": request_id, "v": packet["version_id"]})
    if len(updated) != 1 or updated[0].get("state") != "DELIVERED" \
            or updated[0].get("acknowledgement_id") != acknowledgement_id:
        raise NotificationConflict("Outbox acknowledgement was not durably recorded")
    return {"notification_id": notification_id, "state": "DELIVERED", "duplicate": False}


def run_notified(
    operation: Callable[[], Any],
    port: SurrealMemoryPort,
    scope: ReadScope,
    *,
    notification_id: str,
    coordinator_ref: str,
    run_id: str,
    task_id: str,
    evidence: list[str] | None = None,
) -> Any:
    """Run a deterministic phase and durably notify completion/failure/intervention.

    This wrapper is the integration point for an authorized coordinator. It does not contact an
    external service. A failed notification is surfaced instead of being silently swallowed.
    """
    try:
        result = operation()
    except Exception as exc:
        status = "NEEDS_INTERVENTION" if isinstance(exc, BudgetGateError) else "FAILED"
        try:
            persist_notification(
                port, scope, notification_id=notification_id, coordinator_ref=coordinator_ref,
                run_id=run_id, task_id=task_id, status=status, evidence=evidence or [],
                error_class=type(exc).__name__,
            )
        except Exception as notify_exc:
            raise NotificationDeliveryError(
                f"Phase failed ({type(exc).__name__}) and notification persistence failed "
                f"({type(notify_exc).__name__})"
            ) from exc
        raise
    persist_notification(
        port, scope, notification_id=notification_id, coordinator_ref=coordinator_ref,
        run_id=run_id, task_id=task_id, status="COMPLETED", evidence=evidence or [],
    )
    return result
