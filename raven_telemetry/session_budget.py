"""Rebuild a local session guard from one authorized provider event log.

The guard projects measured per-call usage into the canonical G5 reducer. It is
local/rebuildable, not G2 persistence or host-level pre-dispatch enforcement.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

from raven_core.budget import Ledger, LedgerError
from raven_telemetry.lifecycle import LifecycleError, scan
from raven_telemetry.usage import Scope

NANO_PER_AIU = 1_000_000_000
RUNS = Path(__file__).resolve().parents[1] / "runs"
METERED_SCOPES = frozenset({"call", "turn"})


def build_session_budget(records, *, project, run_id, revision, session_id,
                         owner_cap_aiu, protected_reserve_aiu, work_class="STABILIZATION",
                         scope_counts=None):
    """Rebuild the one-session G5 projection from normalized provider records."""
    for name, value in (("owner_cap_aiu", owner_cap_aiu), ("protected_reserve_aiu", protected_reserve_aiu)):
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if owner_cap_aiu == 0 or protected_reserve_aiu == 0:
        raise ValueError("owner cap and protected reserve must be positive")
    cap, reserve = owner_cap_aiu * NANO_PER_AIU, protected_reserve_aiu * NANO_PER_AIU
    identity = {"project_id": project, "run_id": run_id, "resource_key": "copilot-session-aiu",
                "unit": "nano_aiu", "max_depth": 1, "account_scope": "session"}
    ledger = Ledger(**identity)
    if not isinstance(work_class, str) or not work_class.strip():
        raise ValueError("work_class must be a nonempty goal-derived label")

    usage_records = [r for r in records if r.get("accounting_scope") in METERED_SCOPES]
    unknown = sum(1 for r in usage_records if (r.get("cost") or {}).get("unit") != "nano_aiu"
                  or type((r.get("cost") or {}).get("value")) is not int)
    known_total = sum(r["cost"]["value"] for r in usage_records
                      if (r.get("cost") or {}).get("unit") == "nano_aiu"
                      and type((r.get("cost") or {}).get("value")) is int)
    scope_counts = scope_counts or {}
    source_scopes = {}
    for record in usage_records:
        source_scopes.setdefault(record.get("provider"), set()).add(record.get("accounting_scope"))
    overlapping = any({"call", "turn"} <= scopes for scopes in source_scopes.values())
    grant_utc = "2026-01-01T00:00:00Z"
    blocked_meter = bool(unknown or overlapping or (scope_counts or {}).get("malformed", 0))
    protected = min(reserve, max(0, cap - known_total)) if not blocked_meter else max(0, cap - known_total)
    work_available = max(0, cap - known_total - protected)
    ledger.apply({
        "event_id": f"grant:{run_id}", "utc": grant_utc, "type": "GRANT",
        "approval_ref": "owner-session-cap", "reservation_id": "session-root",
        "task_id": "session", "agent_id": "copilot-session", "attempt_id": "1",
        "revision": revision, "cap": cap, "protected": protected,
    })
    usage_result = apply_root_usage(ledger, usage_records, project=project, run_id=run_id,
                                    session_id=session_id)
    parent = ledger.snapshot("session-root")
    decision = "BLOCK_OVERLAPPING_SOURCES" if overlapping else (
        "BLOCK_USAGE_UNKNOWN" if unknown else
        "BLOCK_INCOMPLETE_SCAN" if scope_counts.get("malformed", 0) else
        "BLOCK_NO_USAGE_EVENTS" if not usage_records else
        "BLOCK_CAP_EXCEEDED" if parent["state"] == "BLOCKED" or known_total > cap else "ALLOW")
    child_id = None
    if decision == "ALLOW" and work_available == 0:
        decision = "BLOCK_PROTECTED_RESERVE"
    if decision == "ALLOW":
        reserve = ledger.apply({
            "event_id": f"reserve:{run_id}:work", "utc": grant_utc, "type": "RESERVE",
            "parent_reservation_id": "session-root", "reservation_id": "session-work",
            "task_id": "raven-stabilization", "agent_id": "copilot-session",
            "attempt_id": "1", "revision": revision, "cap": work_available,
        })
        if reserve["decision"] == "ALLOW":
            child_id = "session-work"
        else:
            decision = "BLOCK_WORK_RESERVE_UNAVAILABLE"

    snapshots = {"session-root": ledger.snapshot("session-root")}
    if child_id:
        snapshots[child_id] = ledger.snapshot(child_id)
    return {
        "schema_version": 1,
        "storage": "LOCAL_REBUILDABLE_BUDGET_PROJECTION_NOT_DURABLE_MEMORY",
        "project": project, "run_id": run_id, "revision": revision, "session_id": session_id,
        "owner_cap_aiu": owner_cap_aiu, "unit": "nano_aiu",
        "work_class": work_class, "protected_reserve_aiu": protected_reserve_aiu,
        "work_available_nano_aiu": work_available,
        "work_available_aiu_rounded_down": work_available // NANO_PER_AIU,
        "usage_records": len(usage_records), "unknown_usage_records": unknown,
        "known_usage_nano_aiu": known_total,
        "known_usage_aiu_rounded_up": (known_total + NANO_PER_AIU - 1) // NANO_PER_AIU,
        "usage_by_model": usage_result["by_model"],
        "overlapping_sources": overlapping,
        "source_counts": dict(scope_counts),
        "decision": decision,
        "snapshots": snapshots,
        "ledger_events": list(ledger.log),
        "basis": "provider-reported nano-AIU call and compaction events; snapshots excluded",
    }


def apply_root_usage(ledger, records, *, project, run_id, session_id):
    """Apply already scope-filtered usage records to the session root."""
    by_model = {}
    for record in records:
        scope = record.get("scope") or {}
        if (scope.get("project"), scope.get("run_id"), scope.get("session_id")) != (
                project, run_id, session_id):
            raise ValueError("Usage scope does not match the session ledger")
        cost = record.get("cost") or {}
        if cost.get("unit") != "nano_aiu":
            continue
        amount = cost.get("value")
        if amount is not None and (type(amount) is not int or amount < 0):
            raise ValueError("Usage amount is invalid")
        host = record.get("host_event") or {}
        ledger.apply({
            "event_id": "usage:" + record["record_id"],
            "utc": host.get("event_at_utc") or record.get("observed_at_utc"),
            "type": "USAGE", "reservation_id": "session-root",
            "call_id": record["record_id"], "actual": amount,
            "model_id": record.get("model_id") or "UNKNOWN",
            "source_record_id": record["record_id"], "event_kind": record.get("event_kind"),
        }, expected_sequence=ledger.sequence)
        model = record.get("model_id") or "UNKNOWN"
        row = by_model.setdefault(model, {"events": 0, "nano_aiu": 0, "unknown_costs": 0,
                                          "tokens": {}, "input_basis": []})
        row["events"] += 1
        if amount is None:
            row["unknown_costs"] += 1
        else:
            row["nano_aiu"] += amount
        for token in ("input", "output", "cache_read", "cache_write", "reasoning"):
            value = (record.get("tokens") or {}).get(token)
            info = row["tokens"].setdefault(token, {"known_sum": 0, "unknown_count": 0})
            if type(value) is int:
                info["known_sum"] += value
            else:
                info["unknown_count"] += 1
        basis = (record.get("tokens") or {}).get("input_basis")
        if basis and basis not in row["input_basis"]:
            row["input_basis"].append(basis)
    return {"by_model": dict(sorted(by_model.items()))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event-log", type=Path, required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--owner-cap-aiu", type=int, required=True)
    parser.add_argument("--protected-reserve-aiu", type=int, required=True)
    parser.add_argument("--work-class", default="STABILIZATION")
    args = parser.parse_args(argv)
    if any(not value for value in (args.project, args.run_id, args.revision, args.session_id)):
        parser.error("project, run ID, revision and session ID must be nonempty")
    scope = Scope(project=args.project, revision=args.revision, run_id=args.run_id,
                  task_id="session", session_id=args.session_id, stream_id="session-events")
    try:
        found = scan(args.event_log, scope)
        records = [*found["before"], *found["after"]]
        result = build_session_budget(records, project=args.project, run_id=args.run_id,
                                      revision=args.revision, session_id=args.session_id,
                                      owner_cap_aiu=args.owner_cap_aiu,
                                      protected_reserve_aiu=args.protected_reserve_aiu,
                                      work_class=args.work_class, scope_counts=found["counts"])
    except (LifecycleError, LedgerError, OSError, ValueError) as exc:
        print(json.dumps({"decision": "BLOCK", "error": type(exc).__name__, "detail": str(exc)}), file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.run_id):
        parser.error("run ID may contain only letters, digits, '-' and '_'")
    target = RUNS / args.run_id
    if target.is_symlink():
        parser.error("run directory must not be a symlink")
    target.mkdir(parents=True, exist_ok=True)
    state_path = target / "session-budget.json"
    events_path = target / "session-budget-events.jsonl"
    payload = json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True)
    event_lines = "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n"
                          for e in result["ledger_events"])
    state_tmp, events_tmp = state_path.with_suffix(".json.tmp"), events_path.with_suffix(".jsonl.tmp")
    state_tmp.write_text(payload + "\n", encoding="utf-8")
    events_tmp.write_text(event_lines, encoding="utf-8")
    state_tmp.replace(state_path)
    events_tmp.replace(events_path)
    result["ledger_events"] = len(result["ledger_events"])
    print(json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True))
    return 0 if result["decision"] == "ALLOW" else 2


if __name__ == "__main__":
    raise SystemExit(main())
