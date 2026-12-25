"""Usage and evaluation records persisted through the G2 memory port.

Records come from the existing G0 lifecycle journal (raven_telemetry.lifecycle). Each record becomes one
EVENT packet keyed by its record_id, so a restarted run replays instead of duplicating. Aggregation is
deterministic and never treats UNKNOWN values as zero; cumulative snapshots are excluded from incremental totals.
"""
from __future__ import annotations

from typing import Any

from raven_core.records import build_record, digest

SNAPSHOT_KINDS = frozenset({"g0_baseline_snapshot", "g0_baseline_model_snapshot", "session_cost", "model_snapshot"})
INCREMENTAL_KINDS = frozenset({"persisted_call_usage", "compaction_usage"})


def usage_packets(records: list[dict[str, Any]], *, project: str, run_id: str, revision: str) -> list[dict[str, Any]]:
    """One EVENT packet per distinct record; the record_id is the stable identity."""
    seen, out = set(), []
    for rec in records:
        rid = rec["record_id"]
        if rid in seen:
            continue
        seen.add(rid)
        stable = dict(rec)
        # Collector observation time changes on replay; preserve the host event time when supplied,
        # otherwise omit the volatile field so the same source event has the same canonical version.
        event_time = (rec.get("host_event") or {}).get("event_at_utc")
        if isinstance(event_time, str) and event_time:
            stable["observed_at_utc"] = event_time
        else:
            stable.pop("observed_at_utc", None)
        out.append(build_record(
            project=project, workspace=run_id, kind="EVENT", anchor=rid, revision=revision,
            adapter="g0-lifecycle", extractor_version="1", payload=stable, status="OBSERVED").to_json())
    return out


def evaluation_packet(*, project: str, run_id: str, revision: str, name: str, outcome: str,
                      evidence: list[str], measures: dict[str, Any]) -> dict[str, Any]:
    """A milestone evaluation: an explicit acceptance outcome linked to evidence references."""
    return build_record(
        project=project, workspace=run_id, kind="EVENT", anchor=f"evaluation:{name}", revision=revision,
        adapter="evaluation", extractor_version="1",
        payload={"outcome": outcome, "measures": measures}, status="VERIFIED" if evidence else "UNKNOWN",
        evidence=evidence).to_json()


def _sum_known(values: list[Any]) -> dict[str, Any]:
    known = [v for v in values if v is not None]
    return {"known_sum": sum(known) if known else None, "unknown_count": len(values) - len(known)}


def _window_id(record: dict[str, Any]) -> str:
    scope = record.get("scope")
    fields = ("project", "run_id", "session_id", "stream_id", "provider_account_ref")
    if isinstance(scope, dict) and all(isinstance(scope.get(key), str) and scope[key] for key in fields):
        return digest({key: scope[key] for key in fields})[:16]
    return "UNKNOWN:" + record["record_id"]


def _usage_metrics(items: list[dict[str, Any]]) -> dict[str, Any]:
    tokens = {k: _sum_known([(r.get("tokens") or {}).get(k) for r in items])
              for k in ("input", "output", "cache_read", "cache_write", "reasoning")}
    costs = [(r.get("cost") or {}).get("value") for r in items]
    return {"events": len(items), "tokens": tokens, "cost_nano_aiu": _sum_known(costs)}


def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Incremental usage by provider/model, with separate event series and accounting windows.

    The original provider/model totals remain available for compatibility. Cumulative snapshots
    never count as increments; unscoped events stay in individual UNKNOWN windows.
    """
    seen, groups = set(), {}
    for rec in records:
        if rec["record_id"] in seen or rec.get("event_kind") in SNAPSHOT_KINDS:
            continue
        seen.add(rec["record_id"])
        if rec.get("event_kind") not in INCREMENTAL_KINDS:
            continue
        window = _window_id(rec)
        group = groups.setdefault((rec.get("provider"), rec.get("model_id") or "UNKNOWN"), [])
        group.append((rec["event_kind"], window, rec))
    out = {}
    for (provider, model), entries in sorted(groups.items(), key=lambda kv: str(kv[0])):
        by_kind, by_window = {}, {}
        all_records = [record for _, _, record in entries]
        for kind, window, record in entries:
            by_kind.setdefault(kind, []).append(record)
            by_window.setdefault(window, {}).setdefault(kind, []).append(record)
        out[f"{provider}/{model}"] = {
            **_usage_metrics(all_records),
            "event_series": {kind: _usage_metrics(items) for kind, items in sorted(by_kind.items())},
            "accounting_windows": {
                window: {kind: _usage_metrics(items) for kind, items in sorted(series.items())}
                for window, series in sorted(by_window.items())
            },
        }
    return out


def cost_per_accepted(records: list[dict[str, Any]], accepted: int) -> dict[str, Any]:
    """Known cost divided by accepted results; UNKNOWN when any cost is missing or no result was accepted."""
    total = aggregate(records)
    costs = [g["cost_nano_aiu"] for g in total.values()]
    if not costs or any(c["unknown_count"] for c in costs) or accepted <= 0:
        return {"nano_aiu_per_accepted": "UNKNOWN", "accepted": accepted}
    return {"nano_aiu_per_accepted": sum(c["known_sum"] for c in costs) / accepted, "accepted": accepted}
