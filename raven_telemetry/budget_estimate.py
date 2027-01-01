"""Read-only per-task estimate projection over canonical usage records."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
import json

from raven_memory.usage import INCREMENTAL_KINDS, SNAPSHOT_KINDS, aggregate
from raven_telemetry.context import summarize_context_observations
from raven_telemetry.rates import RATE_SNAPSHOTS, estimate_usage, reconcile_estimate

ESTIMATABLE_KINDS = frozenset({"persisted_call_usage", "turn_usage", "turn_usage_delta"})
SCOPE_FIELDS = ("project", "revision", "run_id", "task_id", "session_id", "stream_id",
                "provider_account_ref")


def _stable(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _full_scope(record):
    scope = record.get("scope")
    if not isinstance(scope, dict):
        return None
    if any(not isinstance(scope.get(key), str) or not scope[key] for key in SCOPE_FIELDS):
        return None
    return {key: scope[key] for key in SCOPE_FIELDS}


def _deduplicate(records):
    unique, fingerprints, replay_count = [], {}, 0
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Invalid usage record")
        record_id = record.get("record_id")
        if not isinstance(record_id, str) or not record_id:
            raise ValueError("Missing stable usage record ID")
        stable = {key: value for key, value in record.items() if key != "observed_at_utc"}
        fingerprint = _stable(stable)
        prior = fingerprints.get(record_id)
        if prior is not None:
            if prior != fingerprint:
                raise ValueError("Conflicting duplicate usage event")
            replay_count += 1
            continue
        fingerprints[record_id] = fingerprint
        unique.append(record)
    return unique, replay_count


def _unknown_row(record, reason):
    return {"source_record_id": record.get("record_id"), "status": "UNKNOWN", "reason": reason,
            "measured_actual": deepcopy(record.get("cost"))}


def _scope_key(scope):
    return _stable(scope)


def _aggregate_overlap_view(records):
    """Keep U2's exact cost-equality check while avoiding numeric-unit assumptions.

    `aggregate` sums G0 cost values as numbers. U5 only needs its overlap decisions,
    so map each distinct raw (unit, value) pair to a stable integer in a private copy.
    This preserves equality/inequality for overlap without converting provider units.
    """
    pairs = sorted({_stable(((record.get("cost") or {}).get("unit"),
                            (record.get("cost") or {}).get("value"))) for record in records})
    pair_ids = {pair: index for index, pair in enumerate(pairs)}
    view = deepcopy(records)
    for record in view:
        cost = record.get("cost") or {}
        pair = _stable((cost.get("unit"), cost.get("value")))
        record["cost"] = {**cost, "value": pair_ids[pair]}
    return aggregate(view)


def project_budget_estimates(records: list[dict], *, accepted_record_ids: set[str] | frozenset[str],
                             rate_snapshots=RATE_SNAPSHOTS) -> dict:
    """Project per-record estimates without changing usage records or the budget ledger.

    The caller must pass the exact accepted_record_ids selection. U2 canonical
    aggregation decides replay and same-turn overlap; only selected, retained,
    explicitly scoped incremental call/turn rows reach the U3 estimator.
    """
    if not isinstance(records, list):
        raise ValueError("Usage records must be a list")
    if (not isinstance(accepted_record_ids, (set, frozenset))
            or any(not isinstance(record_id, str) or not record_id for record_id in accepted_record_ids)):
        return {"status": "UNKNOWN", "reason": "explicit_accepted_record_ids_required",
                "records": [], "eligible_count": 0, "unknown_count": len(records),
                "ineligible_count": 0, "duplicate_replay_count": 0,
                "overlap_deduplicated_count": 0, "groups": [], "context": []}
    try:
        unique, replay_count = _deduplicate(records)
        found_ids = {record.get("record_id") for record in unique}
        if not accepted_record_ids.issubset(found_ids):
            raise ValueError("Accepted usage record ID is absent from input")
        # Acceptance is an explicit caller decision; unaccepted rows cannot affect its U2 view.
        selected = [record for record in unique if record["record_id"] in accepted_record_ids]
        canonical = _aggregate_overlap_view(selected)
    except (KeyError, TypeError, ValueError) as exc:
        return {"status": "UNKNOWN", "reason": str(exc), "records": [],
                "eligible_count": 0, "unknown_count": len(records), "ineligible_count": 0,
                "duplicate_replay_count": 0, "overlap_deduplicated_count": 0,
                "groups": [], "context": []}

    overlap = canonical.get("_overlap") or {}
    dropped_ids = {record_id for item in overlap.get("deduplicated_turns", [])
                   for record_id in item.get("dropped_record_ids", [])}
    conflict_reasons = {record_id: item.get("reason", "usage_overlap_unresolved")
                        for item in overlap.get("conflicts", [])
                        for record_id in item.get("record_ids", [])}

    projected, ineligible_count = [], 0
    context_by_scope = defaultdict(list)
    for record in unique:
        kind = record.get("event_kind")
        if record["record_id"] not in accepted_record_ids:
            ineligible_count += 1
            continue
        scope = _full_scope(record)
        has_context = isinstance((record.get("host_event") or {}).get("context_observation"), dict)
        if kind == "context_boundary":
            if scope is not None and has_context:
                context_by_scope[_scope_key(scope)].append(record)
            ineligible_count += 1
            continue
        if kind in SNAPSHOT_KINDS or kind not in INCREMENTAL_KINDS:
            ineligible_count += 1
            continue
        if kind not in ESTIMATABLE_KINDS:
            ineligible_count += 1
            continue
        record_id = record["record_id"]
        if record_id in conflict_reasons:
            projected.append(_unknown_row(record, conflict_reasons[record_id]))
            continue
        if record_id in dropped_ids:
            projected.append({"source_record_id": record_id, "status": "DEDUPLICATED",
                              "kept_by_usage_aggregation": True,
                              "measured_actual": deepcopy(record.get("cost"))})
            continue

        if scope is not None and has_context:
            context_by_scope[_scope_key(scope)].append(record)

        estimate = estimate_usage(record, overlap_status="ACCEPTED", rate_snapshots=rate_snapshots)
        if estimate.get("status") != "ESTIMATED":
            projected.append({**estimate, "measured_actual": deepcopy(record.get("cost"))})
            continue
        reconciliation = reconcile_estimate(estimate, record)
        projected.append({"status": "ESTIMATED", "source_record_id": record_id,
                          "scope": estimate["scope"], "provider": estimate["provider"],
                          "model_id": estimate["model_id"], "accounting_scope": estimate.get("accounting_scope"),
                          "rate_snapshot_id": estimate["rate_snapshot"]["snapshot_id"],
                          "estimate": estimate, "measured_actual": deepcopy(record.get("cost")),
                          "reconciliation": reconciliation})

    groups_map = {}
    for row in projected:
        if row.get("status") != "ESTIMATED":
            continue
        estimate = row["estimate"]
        key_value = {"scope": row["scope"], "provider": row["provider"],
                     "model_id": row["model_id"],
                     "estimate_unit": estimate["comparison_cost"]["unit"]}
        key = _stable(key_value)
        group = groups_map.setdefault(key, {**key_value, "record_ids": [], "estimated_total": Decimal(0),
                                            "measured_totals": defaultdict(Decimal),
                                            "measured_unknown_count": 0, "reconciliations": []})
        group["record_ids"].append(row["source_record_id"])
        group["estimated_total"] += Decimal(estimate["comparison_cost"]["value"])
        actual = row.get("measured_actual") or {}
        try:
            actual_value = Decimal(str(actual.get("value")))
            if actual_value.is_finite() and actual_value >= 0 and isinstance(actual.get("unit"), str):
                group["measured_totals"][actual["unit"]] += actual_value
            else:
                group["measured_unknown_count"] += 1
        except Exception:
            group["measured_unknown_count"] += 1
        group["reconciliations"].append(row["reconciliation"])

    groups = []
    for key in sorted(groups_map):
        group = groups_map[key]
        groups.append({"scope": group["scope"], "provider": group["provider"],
                       "model_id": group["model_id"], "estimate_unit": group["estimate_unit"],
                       "record_ids": sorted(group["record_ids"]),
                       "estimated_total": {"unit": group["estimate_unit"],
                                           "value": format(group["estimated_total"].normalize(), "f")},
                       "measured_totals": [{"unit": unit,
                                            "value": format(value.normalize(), "f")}
                                           for unit, value in sorted(group["measured_totals"].items())],
                       "measured_unknown_count": group["measured_unknown_count"],
                       "reconciliations": group["reconciliations"]})

    context = []
    for scope_key in sorted(context_by_scope):
        context.append(summarize_context_observations(context_by_scope[scope_key]))
    eligible_count = sum(row.get("status") == "ESTIMATED" for row in projected)
    unknown_count = sum(row.get("status") == "UNKNOWN" for row in projected)
    context_unknown_count = sum(item.get("status") == "UNKNOWN" for item in context)
    result = {"status": "PROJECTED" if unknown_count == 0 else "PARTIAL",
              "eligible_count": eligible_count, "unknown_count": unknown_count,
              "context_unknown_count": context_unknown_count,
              "ineligible_count": ineligible_count,
              "duplicate_replay_count": replay_count,
              "overlap_deduplicated_count": len(dropped_ids),
              "records": projected, "groups": groups, "context": context,
              "calibration_status": "INSUFFICIENT_REAL_SCOPED_SAMPLES"}
    result["projection_id"] = "sha256:" + sha256(_stable({
        "accepted_record_ids": sorted(accepted_record_ids),
        "records": [{"id": row.get("source_record_id"), "status": row.get("status"),
                     "estimate_id": (row.get("estimate") or {}).get("estimate_id"),
                     "reason": row.get("reason")} for row in projected],
        "ineligible_count": ineligible_count,
        "duplicate_replay_count": replay_count,
        "groups": groups,
    }).encode("utf-8")).hexdigest()
    return result
