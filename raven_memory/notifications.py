"""Durable coordinator-facing lifecycle notifications, stored in the G2 memory outbox."""
from __future__ import annotations

from typing import Any, Callable

from raven_core.records import ReadScope, build_record
from raven_memory.budget import BudgetGateError
from raven_memory.surreal_port import RequestReused, SurrealMemoryPort

STATUSES = frozenset({"COMPLETED", "FAILED", "NEEDS_INTERVENTION"})


class NotificationDeliveryError(RuntimeError):
    """The lifecycle outcome could not be persisted for the coordinator."""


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

