"""Reconcile normalized provider usage into Raven's canonical G5 ledger."""
from __future__ import annotations

from collections import Counter

from raven_core.budget import Ledger
from raven_core.records import required


class UsageBudgetError(ValueError):
    """Usage cannot be safely attributed to this ledger."""


METERED_SCOPES = frozenset({"call", "turn"})


def _validate_scope(record, *, project_id, run_id, session_id):
    scope = record.get("scope") or {}
    if (scope.get("project"), scope.get("run_id"), scope.get("session_id")) != (
            project_id, run_id, session_id):
        raise UsageBudgetError("Usage scope does not match the authorized budget ledger")


def _apply(ledger, record, *, reservation_id, call_id):
    cost = record.get("cost") or {}
    if cost.get("unit") != ledger.identity["unit"]:
        raise UsageBudgetError("Usage unit does not match the budget resource")
    value = cost.get("value")
    if value is not None and (type(value) is not int or value < 0):
        raise UsageBudgetError("Usage amount must be a nonnegative integer or UNKNOWN")
    host = record.get("host_event") or {}
    event = {
        "event_id": "usage:" + required(record.get("record_id"), "record_id"),
        "utc": host.get("event_at_utc") or record.get("observed_at_utc"),
        "type": "USAGE",
        "reservation_id": reservation_id,
        "call_id": call_id,
        "actual": value,
        "model_id": record.get("model_id") or "UNKNOWN",
        "source_record_id": record["record_id"],
        "event_kind": record.get("event_kind"),
    }
    return ledger.apply(event, expected_sequence=ledger.sequence)


def apply_baseline_model_snapshots(ledger, records, *, reservation_id, project_id, run_id, session_id):
    """Charge one cumulative baseline per model, never the whole+per-model pair."""
    counts = Counter()
    models = Counter()
    for record in records:
        if (record.get("accounting_scope") != "session_snapshot"
                or record.get("event_kind") != "g0_baseline_model_snapshot"):
            continue
        _validate_scope(record, project_id=project_id, run_id=run_id, session_id=session_id)
        model = record.get("model_id") or "UNKNOWN"
        result = _apply(ledger, record, reservation_id=reservation_id,
                        call_id=f"baseline:{session_id}:{model}")
        counts["duplicate" if result["duplicate"] else "applied"] += 1
        if result.get("status") == "BOOKED" and not result["duplicate"]:
            models[model] += result["booked"]
        elif result.get("status") == "UNKNOWN" and not result["duplicate"]:
            counts["unknown"] += 1
        elif result.get("status") == "CONFLICT" and not result["duplicate"]:
            counts["conflict"] += 1
    return {"records_applied": counts["applied"], "duplicates": counts["duplicate"],
            "unknown": counts["unknown"], "conflicts": counts["conflict"],
            "nano_aiu_by_model": dict(sorted(models.items()))}


def apply_usage_records(ledger, records, *, reservation_id, project_id, run_id, session_id):
    """Apply incremental call/turn/compaction records idempotently; ignore snapshots."""
    counts = Counter()
    models = Counter()
    for record in records:
        if record.get("accounting_scope") not in METERED_SCOPES:
            counts["ignored_non_metered"] += 1
            continue
        _validate_scope(record, project_id=project_id, run_id=run_id, session_id=session_id)
        result = _apply(ledger, record, reservation_id=reservation_id, call_id=record["record_id"])
        counts["duplicate" if result["duplicate"] else "applied"] += 1
        if result.get("status") == "BOOKED" and not result["duplicate"]:
            models[record.get("model_id") or "UNKNOWN"] += result["booked"]
        elif result.get("status") == "UNKNOWN" and not result["duplicate"]:
            counts["unknown"] += 1
        elif result.get("status") == "CONFLICT" and not result["duplicate"]:
            counts["conflict"] += 1
    return {"records_applied": counts["applied"], "duplicates": counts["duplicate"],
            "ignored_non_metered": counts["ignored_non_metered"], "unknown": counts["unknown"],
            "conflicts": counts["conflict"], "nano_aiu_by_model": dict(sorted(models.items()))}
