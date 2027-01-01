"""Deterministic, versioned per-call token rate estimates and reconciliation."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json

MILLION = Decimal("1000000")
SNAPSHOT_VERSION = "2026-12-26-r1"
COPILOT_LUNA_STANDARD_MAX_INPUT_TOKENS = 272_000


@dataclass(frozen=True)
class RateSnapshot:
    version: str
    provider: str
    model_id: str
    billing_plan: str
    tier: str
    speed: str
    min_input_tokens: int | None
    max_input_tokens: int | None
    rate_unit: str
    rates_per_million: tuple[tuple[str, str], ...]
    comparison_unit: str
    source_url: str
    retrieved_on: str
    effective_from: str | None = None
    usd_per_credit: str | None = None
    nano_aiu_per_credit: str | None = None
    unit_bridge_basis: str | None = None

    @property
    def snapshot_id(self) -> str:
        canonical = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return "sha256:" + sha256(canonical.encode("utf-8")).hexdigest()

    def to_record(self) -> dict:
        return {**asdict(self), "snapshot_id": self.snapshot_id}


COPILOT_SOURCE = "https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing"
OPENAI_SOURCE = "https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business"
_COPILOT_UNIT_BRIDGE = (
    "Provider-specific nano_aiu-per-GitHub-credit scale observed in "
    ".raven/evidence/g5-credit-estimator-observation.md; single-window evidence, not an invoice rule"
)

RATE_SNAPSHOTS = (
    RateSnapshot(SNAPSHOT_VERSION, "copilot", "gpt-6-luna", "github_copilot_ai_credits",
        "standard", "not_applicable", 0, COPILOT_LUNA_STANDARD_MAX_INPUT_TOKENS, "usd_per_1m_tokens",
        (("uncached_input", "0.10"), ("cache_read", "0.01"),
         ("cache_write", "0.125"), ("output", "0.50")),
        "nano_aiu", COPILOT_SOURCE, "2026-12-26", usd_per_credit="0.01",
        nano_aiu_per_credit="1000000000", unit_bridge_basis=_COPILOT_UNIT_BRIDGE),
    RateSnapshot(SNAPSHOT_VERSION, "copilot", "gpt-6-luna", "github_copilot_ai_credits",
        "long", "not_applicable", COPILOT_LUNA_STANDARD_MAX_INPUT_TOKENS + 1, None, "usd_per_1m_tokens",
        (("uncached_input", "0.20"), ("cache_read", "0.02"),
         ("cache_write", "0.25"), ("output", "0.75")),
        "nano_aiu", COPILOT_SOURCE, "2026-12-26", usd_per_credit="0.01",
        nano_aiu_per_credit="1000000000", unit_bridge_basis=_COPILOT_UNIT_BRIDGE),
    RateSnapshot(SNAPSHOT_VERSION, "codex", "gpt-6-luna", "chatgpt_plus_pro_business",
        "standard", "standard", None, None, "openai_chatgpt_credits_per_1m_tokens",
        (("uncached_input", "2.5"), ("cache_read", "0.25"),
         ("cache_write", "0"), ("output", "12.5")),
        "openai_chatgpt_credits", OPENAI_SOURCE, "2026-12-26"),
    RateSnapshot("2026-12-28-r1", "codex", "gpt-6.3-astra", "chatgpt_plus_pro_business",
        "standard", "standard", None, None, "openai_chatgpt_credits_per_1m_tokens",
        (("uncached_input", "200"), ("cache_read", "10"),
         ("cache_write", "0"), ("output", "1000")),
        "openai_chatgpt_credits", OPENAI_SOURCE, "2026-12-28"),
)

SCOPE_FIELDS = ("project", "revision", "run_id", "task_id", "session_id", "stream_id",
                "provider_account_ref")
_EVENT_KINDS = {"copilot": {"call_usage", "persisted_call_usage"},
                "codex": {"turn_usage", "turn_usage_delta"}}


def _decimal(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return result if result.is_finite() and result >= 0 else None


def _fmt(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def _unknown(record, reason: str) -> dict:
    return {"status": "UNKNOWN", "reason": reason,
            "source_record_id": record.get("record_id") if isinstance(record, dict) else None}


def _validated_scope(record):
    scope = record.get("scope")
    if not isinstance(scope, dict):
        return None
    if any(not isinstance(scope.get(key), str) or not scope[key]
           for key in SCOPE_FIELDS):
        return None
    return {key: scope.get(key) for key in SCOPE_FIELDS}


def _token_parts(record):
    tokens = record.get("tokens")
    if not isinstance(tokens, dict):
        return None, "missing_token_record"
    provider = record.get("provider")
    input_total, output = tokens.get("input"), tokens.get("output")
    cache_read, cache_write = tokens.get("cache_read"), tokens.get("cache_write")
    basis = tokens.get("input_basis")
    required = (input_total, output, cache_read)
    if any(type(value) is not int or value < 0 for value in required):
        return None, "missing_or_invalid_required_token_count"

    if provider == "copilot":
        if type(cache_write) is not int or cache_write < 0:
            return None, "missing_or_invalid_cache_write_count"
        if basis == "inclusive_of_cache_read_and_write":
            uncached = input_total - cache_read - cache_write
            tier_input = input_total
        elif basis == "uncached_input_only":
            uncached = input_total
            tier_input = input_total + cache_read + cache_write
        else:
            return None, "ambiguous_copilot_input_basis"
    elif provider == "codex":
        if cache_write not in (None, 0):
            return None, "unsupported_codex_cache_write_count"
        if basis == "inclusive_of_cached_input":
            uncached = input_total - cache_read
            tier_input = input_total
        elif basis == "uncached_input_only":
            uncached = input_total
            tier_input = input_total + cache_read
        else:
            return None, "ambiguous_codex_input_basis"
        cache_write = 0
    else:
        return None, "unsupported_provider"

    if uncached < 0:
        return None, "inconsistent_input_cache_partition"
    reasoning = tokens.get("reasoning")
    if reasoning is not None and (type(reasoning) is not int or reasoning < 0 or reasoning > output):
        return None, "inconsistent_reasoning_subset"
    return {"input_uncached": uncached, "input_total": tier_input,
            "cache_read": cache_read, "cache_write": cache_write, "output": output,
            "reasoning_subset": reasoning}, None


def estimate_usage(record: dict, *, speed: str | None = None, tier: str | None = None,
                   overlap_status: str | None = None,
                   rate_snapshots: tuple[RateSnapshot, ...] = RATE_SNAPSHOTS) -> dict:
    """Estimate one normalized call/turn. Aggregate snapshots are deliberately refused."""
    if not isinstance(record, dict):
        return _unknown({}, "invalid_usage_record")
    provider, model = record.get("provider"), record.get("model_id")
    if provider not in _EVENT_KINDS or record.get("event_kind") not in _EVENT_KINDS[provider]:
        return _unknown(record, "not_a_per_call_or_turn_record")
    if record.get("outcome") in {"counter_missing", "counter_reset", "counter_inconsistent"}:
        return _unknown(record, "counter_window_not_measured")
    if overlap_status == "UNKNOWN":
        return _unknown(record, "usage_overlap_unresolved")
    if overlap_status not in (None, "ACCEPTED"):
        return _unknown(record, "invalid_or_unverified_overlap_status")
    scope = _validated_scope(record)
    if scope is None:
        return _unknown(record, "missing_exact_accounting_scope")
    if not isinstance(model, str) or not any(
            snapshot.provider == provider and snapshot.model_id == model.casefold()
            for snapshot in rate_snapshots):
        return _unknown(record, "unsupported_or_missing_exact_model")
    parts, error = _token_parts(record)
    if error:
        return _unknown(record, error)

    if provider == "copilot":
        tiers = {snapshot.tier for snapshot in rate_snapshots
                 if snapshot.provider == provider and snapshot.model_id == model.casefold()
                 and snapshot.speed == "not_applicable"
                 and (snapshot.min_input_tokens is None
                      or parts["input_total"] >= snapshot.min_input_tokens)
                 and (snapshot.max_input_tokens is None
                      or parts["input_total"] <= snapshot.max_input_tokens)}
        if len(tiers) != 1:
            return _unknown(record, "missing_or_ambiguous_rate_snapshot")
        selected_tier = next(iter(tiers))
        if tier is not None and tier != selected_tier:
            return _unknown(record, "per_call_tier_mismatch")
        if speed not in (None, "not_applicable"):
            return _unknown(record, "rate_speed_mismatch")
        selected_speed = "not_applicable"
    else:
        selected_tier = "standard"
        selected_speed = speed or (record.get("host_event") or {}).get("speed")
        if selected_speed != "standard":
            return _unknown(record, "missing_or_incompatible_explicit_speed")
        if tier is not None and tier != selected_tier:
            return _unknown(record, "rate_tier_mismatch")

    matches = [snapshot for snapshot in rate_snapshots
               if snapshot.provider == provider and snapshot.model_id == model.casefold()
               and snapshot.tier == selected_tier and snapshot.speed == selected_speed]
    if len(matches) != 1:
        return _unknown(record, "missing_or_ambiguous_rate_snapshot")
    snapshot = matches[0]
    rates = {name: Decimal(value) for name, value in snapshot.rates_per_million}
    category_costs = {
        "uncached_input": rates["uncached_input"] * parts["input_uncached"] / MILLION,
        "cache_read": rates["cache_read"] * parts["cache_read"] / MILLION,
        "cache_write": rates["cache_write"] * parts["cache_write"] / MILLION,
        "output": rates["output"] * parts["output"] / MILLION,
    }
    base_cost = sum(category_costs.values(), Decimal(0))

    if provider == "copilot":
        usd_per_credit = Decimal(snapshot.usd_per_credit)
        credit_value = base_cost / usd_per_credit
        comparison_value = credit_value * Decimal(snapshot.nano_aiu_per_credit)
        comparison = {"unit": snapshot.comparison_unit, "value": _fmt(comparison_value),
                      "basis": "provider_specific_credit_unit_bridge"}
        pricing = {"unit": "usd", "value": _fmt(base_cost)}
        credit_estimate = {"unit": "github_ai_credit_equivalent", "value": _fmt(credit_value)}
    else:
        comparison = {"unit": snapshot.comparison_unit, "value": _fmt(base_cost),
                      "basis": "rate_card_estimate"}
        pricing = None
        credit_estimate = {"unit": snapshot.comparison_unit, "value": _fmt(base_cost)}

    identity = {"source_record_id": record["record_id"], "rate_snapshot_id": snapshot.snapshot_id,
                "scope": scope, "tokens": parts, "speed": selected_speed}
    estimate_id = "sha256:" + sha256(json.dumps(identity, sort_keys=True, separators=(",", ":"))
                                     .encode("utf-8")).hexdigest()
    return {"status": "ESTIMATED", "estimate_id": estimate_id,
            "source_record_id": record["record_id"], "scope": scope, "provider": provider,
            "model_id": model, "accounting_scope": record.get("accounting_scope"),
            "tier": selected_tier, "tier_input_tokens": parts["input_total"],
            "speed": selected_speed,
            "reasoning_effort": (record.get("host_event") or {}).get("reasoning_effort"),
            "tokens": parts, "category_costs": {key: _fmt(value) for key, value in category_costs.items()},
            "pricing_cost": pricing, "credit_estimate": credit_estimate,
            "comparison_cost": comparison, "rate_snapshot": snapshot.to_record()}


def reconcile_estimate(estimate: dict, actual_record: dict) -> dict:
    """Compare only the same source record, exact scope/model and compatible units."""
    if not isinstance(estimate, dict) or estimate.get("status") != "ESTIMATED":
        return {"status": "UNKNOWN", "reason": "estimate_unavailable"}
    if not isinstance(actual_record, dict) or actual_record.get("record_id") != estimate.get("source_record_id"):
        return {"status": "UNKNOWN", "reason": "source_record_mismatch"}
    actual_scope = _validated_scope(actual_record)
    if (actual_scope != estimate.get("scope") or actual_record.get("provider") != estimate.get("provider")
            or actual_record.get("model_id") != estimate.get("model_id")):
        return {"status": "UNKNOWN", "reason": "scope_or_model_mismatch"}
    measured = actual_record.get("cost") or {}
    actual_value = _decimal(measured.get("value"))
    estimate_cost = estimate.get("comparison_cost") or {}
    if measured.get("unit") != estimate_cost.get("unit"):
        return {"status": "UNKNOWN", "reason": "incompatible_actual_unit",
                "actual_unit": measured.get("unit"), "estimate_unit": estimate_cost.get("unit")}
    if actual_value is None:
        return {"status": "UNKNOWN", "reason": "actual_usage_unreported",
                "unit": estimate_cost.get("unit")}
    estimated_value = _decimal(estimate_cost.get("value"))
    if estimated_value is None:
        return {"status": "UNKNOWN", "reason": "invalid_estimate_value"}
    absolute = abs(estimated_value - actual_value)
    if actual_value == 0:
        return {"status": "ZERO_ACTUAL", "unit": estimate_cost["unit"],
                "actual": _fmt(actual_value), "estimate": _fmt(estimated_value),
                "absolute_error": _fmt(absolute), "relative_error": None}
    relative = absolute / actual_value
    return {"status": "MATCH" if absolute == 0 else "MISMATCH",
            "unit": estimate_cost["unit"], "actual": _fmt(actual_value),
            "estimate": _fmt(estimated_value), "absolute_error": _fmt(absolute),
            "relative_error": _fmt(relative),
            "actual_basis": measured.get("basis")}
