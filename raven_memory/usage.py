"""Usage and evaluation records persisted through the G2 memory port.

Records come from the existing G0 lifecycle journal (raven_telemetry.lifecycle). Each record becomes one
EVENT packet keyed by its record_id, so a restarted run replays instead of duplicating. Aggregation is
deterministic and never treats UNKNOWN values as zero; cumulative snapshots are excluded from incremental totals.
"""
from __future__ import annotations

import math
from typing import Any

from raven_core.records import build_record, digest

SNAPSHOT_KINDS = frozenset({"g0_baseline_snapshot", "g0_baseline_model_snapshot", "session_cost", "model_snapshot"})
INCREMENTAL_KINDS = frozenset({"persisted_call_usage", "compaction_usage", "turn_usage", "turn_usage_delta"})


def usage_packets(records: list[dict[str, Any]], *, project: str, run_id: str, revision: str) -> list[dict[str, Any]]:
    """One EVENT packet per distinct record; the record_id is the stable identity."""
    seen, out = {}, []
    seen, out = {}, []
    for rec in records:
        rid = rec["record_id"]
        stable = dict(rec)
        # Collector observation time changes on replay; preserve the host event time when supplied,
        # otherwise omit the volatile field so the same source event has the same canonical version.
        event_time = (rec.get("host_event") or {}).get("event_at_utc")
        if isinstance(event_time, str) and event_time:
            stable["observed_at_utc"] = event_time
        else:
            stable.pop("observed_at_utc", None)
        canonical = build_record(
        canonical = build_record(
            project=project, workspace=run_id, kind="EVENT", anchor=rid, revision=revision,
            adapter="g0-lifecycle", extractor_version="1", payload=stable, status="OBSERVED").to_json()
        scope = stable.get("scope")
        if (not isinstance(scope, dict) or scope.get("project") != project
                or scope.get("run_id") != run_id or scope.get("revision") != revision):
            raise ValueError("Usage record does not match supplied project/run/revision scope")
        prior = seen.get(rid)
        if prior is not None:
            if prior != canonical["version_id"]:
                raise ValueError("Conflicting duplicate usage record")
            continue
        seen[rid] = canonical["version_id"]
        out.append(canonical)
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


def _known_cost(value: Any) -> bool:
    if type(value) is int:
        return value >= 0
    return type(value) is float and math.isfinite(value) and value >= 0


def _sum_costs(values: list[Any]) -> dict[str, Any]:
    known = [value for value in values if _known_cost(value)]
    try:
        total = sum(known) if known else None
        if type(total) is float and not math.isfinite(total):
            return {"known_sum": None, "unknown_count": len(values)}
    except OverflowError:
        return {"known_sum": None, "unknown_count": len(values)}
    return {"known_sum": total, "unknown_count": len(values) - len(known)}


def _known_dimension(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value != "UNKNOWN"


def _window_id(record: dict[str, Any]) -> str:
    scope = record.get("scope")
    fields = ("project", "run_id", "session_id", "stream_id", "provider_account_ref")
    if isinstance(scope, dict) and all(isinstance(scope.get(key), str) and scope[key] for key in fields):
        return digest({key: scope[key] for key in fields})[:16]
    return "UNKNOWN:" + record["record_id"]


def _usage_metrics(items: list[dict[str, Any]]) -> dict[str, Any]:
    tokens = {k: _sum_known([(r.get("tokens") or {}).get(k) for r in items])
              for k in ("input", "output", "cache_read", "cache_write", "reasoning")}
    costs: dict[tuple[str, str], list[Any]] = {}
    for record in items:
        cost = record.get("cost")
        if not isinstance(cost, dict):
            cost = {}
        unit = cost.get("unit")
        if not _known_dimension(unit):
            unit = "UNKNOWN"
        scope = record.get("scope")
        if not isinstance(scope, dict):
            scope = {}
        account = scope.get("provider_account_ref")
        if not _known_dimension(account):
            account = "UNKNOWN"
        key = (account, unit)
        costs.setdefault(key, []).append(cost.get("value"))
    cost_totals = {
        account: {unit: _sum_costs(costs[(account, unit)])
                  for unit in sorted(unit for acc, unit in costs if acc == account)}
        for account in sorted({account for account, _ in costs})
    }
    providers_known = bool(items) and all(_known_dimension(record.get("provider")) for record in items)
    one_native_dimension = (providers_known and len(costs) == 1
                            and next(iter(costs))[0] != "UNKNOWN"
                            and next(iter(costs))[1] == "nano_aiu")
    legacy_nano = (_sum_costs(costs[next(iter(costs))]) if one_native_dimension
                   else {"known_sum": None, "unknown_count": len(items)})
    return {"events": len(items), "tokens": tokens, "cost_nano_aiu": legacy_nano,
            "cost_by_account_unit": cost_totals}


def _codex_turn_source(record: dict[str, Any]) -> str | None:
    if record.get("provider") != "codex":
        return None
    if record.get("event_kind") == "turn_usage" and record.get("source") == "codex_exec_json":
        return "codex_exec_json"
    if (record.get("event_kind") == "turn_usage_delta"
            and record.get("source") == "codex_desktop_token_count_delta"):
        return "codex_desktop_token_count_delta"
    return None


def _turn_id(record: dict[str, Any]) -> str | None:
    host = record.get("host_event") or {}
    value = host.get("turn_id")
    return value if isinstance(value, str) and value else None


def _same_turn_usage(left: dict[str, Any], right: dict[str, Any]) -> bool:
    left_scope, right_scope = left.get("scope") or {}, right.get("scope") or {}
    if any(left_scope.get(key) != right_scope.get(key)
           for key in ("project", "revision", "run_id", "task_id", "session_id", "stream_id",
                       "provider_account_ref")):
        return False
    if left.get("model_id") != right.get("model_id"):
        return False
    left_tokens, right_tokens = left.get("tokens") or {}, right.get("tokens") or {}
    if any(left_tokens.get(key) != right_tokens.get(key)
           for key in ("input", "output", "cache_read", "cache_write", "reasoning", "input_basis")):
        return False
    left_cost, right_cost = left.get("cost") or {}, right.get("cost") or {}
    return (left_cost.get("unit"), left_cost.get("value")) == (right_cost.get("unit"), right_cost.get("value"))


def _codex_overlap_exclusions(records: list[dict[str, Any]]) -> tuple[set[str], dict[str, Any] | None]:
    """Deduplicate exact same-turn sources and exclude ambiguous or conflicting windows."""
    streams: dict[tuple[Any, ...], dict[str, list[dict[str, Any]]]] = {}
    excluded, duplicates, conflicts = set(), [], []
    for record in records:
        source = _codex_turn_source(record)
        if source is None:
            continue
        scope = record.get("scope") or {}
        identity = tuple(scope.get(key) for key in ("provider_account_ref", "session_id", "stream_id"))
        if not all(isinstance(part, str) and part for part in identity[1:]):
            excluded.add(record["record_id"])
            conflicts.append({"status": "UNKNOWN", "reason": "missing_session_or_stream_identity",
                              "record_ids": [record["record_id"]]})
            continue
        streams.setdefault(identity, {}).setdefault(source, []).append(record)

    for sources in streams.values():
        desktop = sources.get("codex_desktop_token_count_delta", [])
        codex_exec = sources.get("codex_exec_json", [])
        all_rows = desktop + codex_exec
        if desktop and codex_exec and any(_turn_id(row) is None for row in all_rows):
            ids = sorted(row["record_id"] for row in all_rows)
            excluded.update(ids)
            conflicts.append({"status": "UNKNOWN", "reason": "missing_turn_id_across_mixed_sources",
                              "record_ids": ids})
            continue

        by_source_turn: dict[str, dict[str, list[dict[str, Any]]]] = {}
        for source, rows in sources.items():
            for row in rows:
                turn_id = _turn_id(row)
                if turn_id is None:
                    continue
                by_source_turn.setdefault(turn_id, {}).setdefault(source, []).append(row)

        for turn_id, groups in by_source_turn.items():
            turn_rows = [row for rows in groups.values() for row in rows]
            if any(len(rows) > 1 for rows in groups.values()):
                # Multiple records for one source/turn require reconciliation, even when IDs differ.
                if all(_same_turn_usage(turn_rows[0], row) for row in turn_rows[1:]):
                    keep = min(turn_rows, key=lambda row: (
                        row.get("event_kind") != "turn_usage_delta", row["record_id"]))
                    drop = [row for row in turn_rows if row["record_id"] != keep["record_id"]]
                    excluded.update(row["record_id"] for row in drop)
                    duplicates.append({"turn_id": turn_id, "kept_record_id": keep["record_id"],
                                       "dropped_record_ids": sorted(row["record_id"] for row in drop)})
                    continue
                ids = sorted(row["record_id"] for row in turn_rows)
                excluded.update(ids)
                conflicts.append({"status": "UNKNOWN", "reason": "multiple_records_for_turn_differ",
                                  "turn_id": turn_id, "record_ids": ids})
                continue

            if len(groups) != 2:
                continue
            left, right = turn_rows
            if _same_turn_usage(left, right):
                keep = left if left.get("event_kind") == "turn_usage_delta" else right
                drop = right if keep is left else left
                excluded.add(drop["record_id"])
                duplicates.append({"turn_id": turn_id, "kept_record_id": keep["record_id"],
                                   "dropped_record_ids": [drop["record_id"]]})
            else:
                ids = sorted(row["record_id"] for row in turn_rows)
                excluded.update(ids)
                conflicts.append({"status": "UNKNOWN", "reason": "same_turn_records_differ",
                                  "turn_id": turn_id, "record_ids": ids})

    if not duplicates and not conflicts:
        return excluded, None
    return excluded, {"status": "UNKNOWN" if conflicts else "DEDUPLICATED",
                      "deduplicated_turns": duplicates, "conflicts": conflicts}


def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Incremental usage by provider/model, with separate event series and accounting windows.

    The original provider/model totals remain available for compatibility. Cumulative snapshots
    never count as increments; unscoped events stay in individual UNKNOWN windows.
    """
    seen, unique, groups = {}, [], {}
    for rec in records:
        if rec.get("event_kind") in SNAPSHOT_KINDS:
            continue
        rid = rec["record_id"]
        stable = {key: value for key, value in rec.items() if key != "observed_at_utc"}
        if rid in seen:
            if seen[rid] != stable:
                raise ValueError("Conflicting duplicate usage event")
            continue
        seen[rid] = stable
        if rec.get("event_kind") not in INCREMENTAL_KINDS:
            continue
        unique.append(rec)

    overlap_excluded, overlap = _codex_overlap_exclusions(unique)
    for rec in unique:
        if rec["record_id"] in overlap_excluded:
            continue
        window = _window_id(rec)
        provider = rec.get("provider")
        if not _known_dimension(provider):
            provider = "UNKNOWN"
        group = groups.setdefault((provider, rec.get("model_id") or "UNKNOWN"), [])
        group.append((rec["event_kind"], window, rec))
    out = {}
    for (provider, model), entries in sorted(groups.items(), key=lambda kv: str(kv[0])):
        by_kind, by_window = {}, {}
        all_records = [record for _, _, record in entries]
        for kind, window, record in entries:
            by_kind.setdefault(kind, []).append(record)
            by_window.setdefault(window, {}).setdefault(kind, []).append(record)
        out[f"{provider}/{model}"] = {
            "provider": provider,
            **_usage_metrics(all_records),
            "event_series": {kind: _usage_metrics(items) for kind, items in sorted(by_kind.items())},
            "accounting_windows": {
                window: {kind: _usage_metrics(items) for kind, items in sorted(series.items())}
                for window, series in sorted(by_window.items())
            },
        }
    if overlap is not None:
        out["_overlap"] = overlap
    return out


def cost_per_accepted(records: list[dict[str, Any]], accepted: int) -> dict[str, Any]:
    """Pool measured nano-AIU only within one known provider/account/native unit."""
    total = aggregate(records)
    overlap = total.get("_overlap")
    if overlap and overlap.get("status") == "UNKNOWN":
        return {"nano_aiu_per_accepted": "UNKNOWN", "accepted": accepted}
    groups = [(key, group) for key, group in total.items()
              if isinstance(group, dict) and "cost_by_account_unit" in group]
    account_units = {
        (group.get("provider"), account, unit)
        for key, group in groups
        for account, units in group["cost_by_account_unit"].items()
        for unit in units
    }
    costs = [group["cost_nano_aiu"] for _, group in groups]
    provenance = next(iter(account_units)) if len(account_units) == 1 else None
    if (len(account_units) != 1 or provenance is None or not _known_dimension(provenance[0])
            or provenance[1] == "UNKNOWN" or provenance[2] != "nano_aiu" or not costs
            or any(c["unknown_count"] for c in costs) or accepted <= 0):
        return {"nano_aiu_per_accepted": "UNKNOWN", "accepted": accepted}
    return {"nano_aiu_per_accepted": sum(c["known_sum"] for c in costs) / accepted, "accepted": accepted}
