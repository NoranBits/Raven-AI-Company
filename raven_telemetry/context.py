"""Deterministic summaries of explicitly scoped per-request context observations."""
from __future__ import annotations

from hashlib import sha256
import json
from decimal import Decimal

from raven_telemetry.rates import COPILOT_LUNA_STANDARD_MAX_INPUT_TOKENS

SCOPE_FIELDS = ("project", "revision", "run_id", "task_id", "session_id", "stream_id",
                "provider_account_ref")
REQUEST_KINDS = {"call_usage", "persisted_call_usage", "turn_usage", "turn_usage_delta"}
BOUNDARY_KIND = "context_boundary"
BOUNDARY_EVENTS = {"compaction", "reset"}


def _unknown(reason: str) -> dict:
    return {"status": "UNKNOWN", "reason": reason}


def _exact_scope(record: dict):
    scope = record.get("scope")
    if not isinstance(scope, dict):
        return None
    if any(not isinstance(scope.get(key), str) or not scope[key] for key in SCOPE_FIELDS):
        return None
    return {key: scope[key] for key in SCOPE_FIELDS}


def _nonnegative_int(value):
    return type(value) is int and value >= 0


def _attributes(record):
    host = record.get("host_event")
    if not isinstance(host, dict):
        return None
    provider, model = record.get("provider"), record.get("model_id")
    speed, effort = host.get("speed"), host.get("reasoning_effort")
    if (not isinstance(provider, str) or not provider or not isinstance(model, str) or not model
            or any(not isinstance(value, str) or not value or value.casefold() == "unknown"
                   for value in (speed, effort))):
        return None
    return {"provider": provider, "model_id": model,
            "speed": speed, "reasoning_effort": effort}


def _rate_input_tokens(record):
    """Return this call's rate-card input only when the token basis is explicit."""
    tokens = record.get("tokens")
    if not isinstance(tokens, dict):
        return None
    input_tokens, cache_read, cache_write = (tokens.get("input"), tokens.get("cache_read"),
                                              tokens.get("cache_write"))
    basis = tokens.get("input_basis")
    if any(not _nonnegative_int(value) for value in (input_tokens, cache_read)):
        return None
    if record.get("provider") == "copilot":
        if not _nonnegative_int(cache_write):
            return None
        if basis == "inclusive_of_cache_read_and_write":
            if cache_read + cache_write > input_tokens:
                return None
            return input_tokens
        if basis == "uncached_input_only":
            return input_tokens + cache_read + cache_write
    elif record.get("provider") == "codex":
        if cache_write not in (None, 0):
            return None
        if basis == "inclusive_of_cached_input":
            if cache_read > input_tokens:
                return None
            return input_tokens
        if basis == "uncached_input_only":
            return input_tokens + cache_read
    return None


def _stable_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def summarize_context_observations(records: list[dict]) -> dict:
    """Summarize same-scope per-request observations and explicit boundary events.

    Required per-request shape is `host_event.context_observation` with `input` and
    `limit` objects containing integer `value`, `unit`, and semantic `metric` fields.
    A cumulative usage snapshot is never a per-request observation.
    """
    if not isinstance(records, list) or not records:
        return _unknown("no_per_request_observations")

    unique = {}
    replay_count = 0
    for record in records:
        if not isinstance(record, dict):
            return _unknown("invalid_observation_record")
        record_id = record.get("record_id")
        if not isinstance(record_id, str) or not record_id:
            return _unknown("missing_stable_record_id")
        projection = {"record_id": record_id, "provider": record.get("provider"),
                      "model_id": record.get("model_id"), "event_kind": record.get("event_kind"),
                      "scope": record.get("scope"), "host_event": record.get("host_event"),
                      "tokens": record.get("tokens")}
        fingerprint = _stable_json(projection)
        prior = unique.get(record_id)
        if prior is not None:
            if prior["fingerprint"] != fingerprint:
                return _unknown("conflicting_replay_for_record_id")
            replay_count += 1
            continue
        unique[record_id] = {"record": record, "fingerprint": fingerprint}

    entries = [item["record"] for item in unique.values()]
    scope = _exact_scope(entries[0])
    if scope is None:
        return _unknown("missing_exact_scope")
    if any(_exact_scope(record) != scope for record in entries[1:]):
        return _unknown("incompatible_observation_scope")

    observations = []
    boundaries = []
    metrics = set()
    units = set()
    for record in entries:
        kind = record.get("event_kind")
        attrs = _attributes(record)
        if attrs is None:
            return _unknown("missing_provider_model_speed_or_effort")
        host = record["host_event"]
        context = host.get("context_observation")
        if not isinstance(context, dict):
            return _unknown("missing_context_observation")
        if kind == BOUNDARY_KIND:
            boundary = context.get("boundary_event")
            if boundary not in BOUNDARY_EVENTS:
                return _unknown("invalid_explicit_boundary_event")
            boundaries.append({"record_id": record["record_id"], "event": boundary,
                               **attrs})
            continue
        if kind not in REQUEST_KINDS:
            return _unknown("not_a_request_or_explicit_boundary_event")

        observed_input, limit = context.get("input"), context.get("limit")
        if not isinstance(observed_input, dict) or not isinstance(limit, dict):
            return _unknown("missing_context_input_or_limit")
        input_value, limit_value = observed_input.get("value"), limit.get("value")
        input_unit, limit_unit = observed_input.get("unit"), limit.get("unit")
        input_metric, limit_metric = observed_input.get("metric"), limit.get("metric")
        if (not _nonnegative_int(input_value) or not _nonnegative_int(limit_value)
                or limit_value == 0):
            return _unknown("invalid_context_input_or_limit")
        if (not isinstance(input_unit, str) or not input_unit
                or not isinstance(limit_unit, str) or not limit_unit
                or input_unit != limit_unit
                or not isinstance(input_metric, str) or not input_metric
                or input_metric != limit_metric):
            return _unknown("incompatible_context_input_limit_metric")
        metrics.add(input_metric)
        units.add(input_unit)

        rate_input = _rate_input_tokens(record)
        if (attrs["provider"] == "copilot" and attrs["model_id"].casefold() == "gpt-6-luna"
                and rate_input is None):
            return _unknown("missing_copilot_rate_input_basis")
        pricing_tier = None
        if attrs["provider"] == "copilot" and attrs["model_id"].casefold() == "gpt-6-luna":
            pricing_tier = ("standard" if rate_input <= COPILOT_LUNA_STANDARD_MAX_INPUT_TOKENS
                            else "long")
        observations.append({"record_id": record["record_id"], **attrs,
                             "input": {"value": input_value, "unit": input_unit,
                                       "metric": input_metric},
                             "limit": {"value": limit_value, "unit": limit_unit,
                                       "metric": limit_metric},
                             "pricing_tier": pricing_tier})

    if not observations:
        return _unknown("no_request_context_observations")
    if len(metrics) != 1 or len(units) != 1:
        return _unknown("incompatible_observation_metric_series")

    peak = max(observations, key=lambda row: row["input"]["value"])
    peak_fraction = max((Decimal(row["input"]["value"]) / Decimal(row["limit"]["value"])
                         for row in observations))
    tiers = sorted({row["pricing_tier"] for row in observations if row["pricing_tier"]})
    tier_crossings = [row["record_id"] for row in observations
                      if row["pricing_tier"] == "long"]
    boundary_events = sorted(boundaries, key=lambda row: (row["record_id"], row["event"]))
    observations = sorted(observations, key=lambda row: row["record_id"])
    result = {"status": "SUMMARIZED", "scope": scope,
              "request_count": len(observations), "replay_count": replay_count,
              "input_metric": next(iter(metrics)), "input_unit": next(iter(units)),
              "peak_input": peak["input"], "peak_record_id": peak["record_id"],
              "peak_utilization_fraction": format(peak_fraction, ".12g"),
              "model_modes": sorted({(row["provider"], row["model_id"], row["speed"],
                                      row["reasoning_effort"]) for row in observations}),
              "pricing_tiers_observed": tiers, "long_tier_crossing_record_ids": tier_crossings,
              "tier_threshold_tokens": COPILOT_LUNA_STANDARD_MAX_INPUT_TOKENS
              if any(row["provider"] == "copilot" and row["model_id"].casefold() == "gpt-6-luna"
                     for row in observations) else None,
              "boundary_events": boundary_events,
              "observations": observations}
    result["summary_id"] = "sha256:" + sha256(_stable_json(result).encode("utf-8")).hexdigest()
    return result
