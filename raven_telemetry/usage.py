"""Normalize authorized usage metadata; never invoke a model or inspect private logs."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass, asdict, replace


@dataclass(frozen=True)
class Scope:
    project: str
    revision: str
    run_id: str
    task_id: str
    session_id: str
    stream_id: str
    agent_id: str | None = None
    parent_task_id: str | None = None
    role: str | None = None
    depth: int | None = None
    model: str | None = None
    provider_account_ref: str | None = None


def number(value, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value < 0 or not math.isfinite(value) or (integer and int(value) != value):
        return None
    return int(value) if integer else value


def tokens(mapping, key):
    return number(mapping.get(key), integer=True)


def clean_id(value):
    # Identifiers only. Never persist arbitrary messages, paths, credentials or prompts.
    if not isinstance(value, str) or not value or len(value) > 200:
        return None
    if not all(c.isalnum() or c in "-_:.@/" for c in value):
        return None
    return value


def event_record(provider, scope, event_id, source, kind, model=None, layer="call",
                 input_tokens=None, output_tokens=None, cache_read=None, cache_write=None,
                 reasoning=None, input_basis="provider_defined", measure=None, outcome=None,
                 span=None, host_event=None, report=None):
    model = clean_id(model)
    ident = [provider, scope.provider_account_ref, scope.session_id, scope.stream_id, event_id, kind, model]
    uid = hashlib.sha256(json.dumps(ident, separators=(",", ":")).encode()).hexdigest()
    record={"schema_version": 1, "record_id": uid, "provider": provider,
            "source": source, "event_kind": kind, "accounting_scope": layer,
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "scope": {k: clean_id(v) if isinstance(v, str) else v for k,v in asdict(scope).items()},
            "model_id": model, "tokens": {"input": input_tokens, "output": output_tokens,
                "cache_read": cache_read, "cache_write": cache_write, "reasoning": reasoning,
                "input_basis": input_basis},
            "cost": measure or {"unit": None, "value": None, "basis": "not_reported"},
            "outcome": outcome, "task_attribution": "session_only" if layer == "session_snapshot" else "host_scope",
            "model_call_by_logger": False}
    if span is not None:
        record["span"] = span
    if host_event is not None:
        record["host_event"] = host_event
    if report is not None:
        record["report"] = report
    return record


def opaque_id(value, fallback):
    # Host usage IDs can exceed the identifier policy; a hash keeps them stable and opaque.
    if isinstance(value, str) and value:
        return "sha256:" + hashlib.sha256(value.encode("utf-8", "surrogatepass")).hexdigest()
    return clean_id(fallback)


def nano_aiu(usage):
    metered = usage.get("copilotUsage")
    return {"unit": "nano_aiu", "value": number(metered.get("totalNanoAiu"), True) if isinstance(metered, dict) else None,
            "basis": "provider_reported"}


def copilot_input_basis(usage):
    """Claim cache inclusion only when this record's own token details prove it."""
    metered = usage.get("copilotUsage")
    details = metered.get("tokenDetails") if isinstance(metered, dict) else None
    if not isinstance(details, list) or not details:
        return "provider_defined"
    counts = {}
    for item in details:
        count = tokens(item, "tokenCount") if isinstance(item, dict) else None
        if count is None:
            return "provider_defined"
        counts[item.get("tokenType")] = counts.get(item.get("tokenType"), 0) + count
    parts = sum(counts.get(k, 0) for k in ("input", "cache_read", "cache_write"))
    return "inclusive_of_cache_read_and_write" if parts == tokens(usage, "inputTokens") else "provider_defined"


def persisted_copilot_call(payload, scope, event_id, usage, kind, ident):
    """Whitelisted numeric fields only; message, summary and error text are never copied."""
    accounting = usage.get("accounting") if isinstance(usage.get("accounting"), dict) else {}
    agent = clean_id(payload.get("agentId"))
    return event_record("copilot", replace(scope, agent_id=agent) if agent else scope,
        ident or clean_id(payload.get("id")) or event_id,
        "copilot_persisted_session_event_undocumented", kind, usage.get("model"), "call",
        tokens(usage, "inputTokens"), tokens(usage, "outputTokens"), tokens(usage, "cacheReadTokens"),
        tokens(usage, "cacheWriteTokens"), tokens(usage, "reasoningTokens"),
        input_basis=copilot_input_basis(usage), measure=nano_aiu(usage),
        host_event={"event_at_utc": clean_id(payload.get("timestamp")),
                    "duration_ms": number(usage.get("duration")),
                    "accounting_sequence": tokens(accounting, "sequence"),
                    "source_session_id": clean_id(accounting.get("sourceSessionId")),
                    "credits_status": clean_id(usage.get("aiCreditsStatus"))})


CCUSAGE_REPORTS = ("daily", "weekly", "monthly", "session")


def ccusage_records(document, scope):
    """Import `ccusage ... --json` as an external aggregate, never as call usage.

    ccusage reads the same local host logs, so its rows overlap Raven's records.
    An unpriced model is reported with zero cost; that is unknown, not free.
    """
    snapshot = hashlib.sha256(json.dumps(document, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    result = []

    def add(section, period, agent, model, row, cost_key, unpriced):
        label = clean_id(period) or opaque_id(period, None)
        ident = hashlib.sha256(json.dumps([snapshot, section, label, agent, model]).encode()).hexdigest()
        cost = None if unpriced else number(row.get(cost_key))
        result.append(event_record("ccusage", scope, ident, "ccusage_json", "ccusage_" + section, model,
            "external_aggregate", tokens(row, "inputTokens"), tokens(row, "outputTokens"),
            tokens(row, "cacheReadTokens"), tokens(row, "cacheCreationTokens"),
            input_basis="uncached_input_only",
            measure={"unit": "USD", "value": cost, "basis": "ccusage_reported_not_invoice"},
            report={"snapshot": snapshot, "section": section, "period": label, "agent": clean_id(agent),
                    "total_tokens": tokens(row, "totalTokens"), "missing_pricing": unpriced,
                    "estimated_pricing": bool(row.get("estimatedPricing"))}))

    for section in CCUSAGE_REPORTS:
        for row in document.get(section) or []:
            models = row.get("modelBreakdowns") or []
            unpriced = any(m.get("missingPricing") for m in models)
            add(section, row.get("period"), row.get("agent"), None, row, "totalCost", unpriced)
            for model in models:
                add(section, row.get("period"), row.get("agent"), model.get("modelName"), model, "cost",
                    bool(model.get("missingPricing")))
    return result


def normalize(provider: str, payload: dict, scope: Scope, event_id: str) -> list[dict]:
    """One event produces minimal normalized records. No cumulative snapshots are deltas."""
    if provider == "raven" and payload.get("type") == "g0_span":
        duration = payload.get("duration_ns")
        if duration is not None:
            duration = number(duration, integer=True)
        span = {
            "operation": clean_id(payload.get("operation")) or "g0",
            "status": payload.get("status") if payload.get("status") in {"OK","FAIL","BLOCKED","UNKNOWN"} else "UNKNOWN",
            "started_at_utc": clean_id(payload.get("started_at_utc")),
            "ended_at_utc": clean_id(payload.get("ended_at_utc")),
            "duration_ns": duration,
        }
        eid = clean_id(payload.get("id")) or event_id
        return [event_record(provider, scope, eid, "supplied_raven_span", "g0_span",
            layer="bootstrap_span", outcome=span["status"], span=span)]
    if provider == "codex" and payload.get("type") in {"turn.completed", "turn.failed"}:
        u = payload.get("usage") or {}
        return [event_record(provider, scope, event_id, "codex_exec_json", "turn_usage",
            scope.model, "turn", tokens(u, "input_tokens"), tokens(u, "output_tokens"),
            tokens(u, "cached_input_tokens"), reasoning=tokens(u, "reasoning_output_tokens"),
            input_basis="inclusive_of_cached_input",
            outcome="completed" if payload["type"] == "turn.completed" else "failed")]
    if provider == "copilot" and payload.get("type") == "assistant.usage":
        d = payload.get("data") or {}
        eid = clean_id(d.get("apiCallId")) or clean_id(payload.get("id")) or event_id
        return [event_record(provider, scope, eid, "copilot_sdk_event", "call_usage",
            d.get("model"), "call", tokens(d,"inputTokens"), tokens(d,"outputTokens"),
            tokens(d,"cacheReadTokens"), tokens(d,"cacheWriteTokens"), tokens(d,"reasoningTokens"),
            measure={"unit":"premium_request_multiplier", "value":number(d.get("cost")),
                     "basis":"provider_reported_not_credits"})]
    if provider == "copilot" and payload.get("type") == "session.usage_record":
        u = (payload.get("data") or {}).get("usage") or {}
        accounting = u.get("accounting") if isinstance(u.get("accounting"), dict) else {}
        return [persisted_copilot_call(payload, scope, event_id, u, "persisted_call_usage",
                                       opaque_id(accounting.get("usageId"), payload.get("id")))]
    if provider == "copilot" and payload.get("type") == "session.compaction_complete":
        # Not repeated in session.usage_record, so it needs its own incremental series.
        u = (payload.get("data") or {}).get("compactionTokensUsed")
        if not isinstance(u, dict):
            return []
        return [persisted_copilot_call(payload, scope, event_id, u, "compaction_usage", None)]
    if provider == "copilot" and payload.get("type") == "session.usage_checkpoint":
        d = payload.get("data") or {}
        eid = clean_id(payload.get("id")) or event_id
        host = {"event_at_utc": clean_id(payload.get("timestamp"))}
        return [event_record(provider, scope, eid, "copilot_persisted_checkpoint", "session_checkpoint_" + unit,
                    layer="session_snapshot", host_event=host,
                    measure={"unit": unit, "value": number(d.get(key)), "basis": "provider_reported"})
                for unit, key in (("nano_aiu", "totalNanoAiu"), ("premium_requests", "totalPremiumRequests"))]
    if provider == "ccusage" and any(isinstance(payload.get(k), list) for k in CCUSAGE_REPORTS):
        return ccusage_records(payload, scope)
    if provider == "copilot" and payload.get("type") == "usage_metrics_snapshot":
        d = payload.get("data") or {}
        baseline = payload.get("baseline") is True
        # `derived` marks totals Raven summed from persisted events, not a host-reported metric.
        derived = payload.get("derived") is True
        source = ("raven_derived_from_persisted_events" if derived else
                  "copilot_sdk_g0_baseline" if baseline else "copilot_sdk_usage_metrics")
        basis = "raven_sum_of_persisted_events" if derived else "provider_reported"
        kind = "g0_baseline_snapshot" if baseline else "session_cost"
        model_kind = "g0_baseline_model_snapshot" if baseline else "model_snapshot"
        result = [event_record(provider,scope,event_id,source,kind,
            layer="session_snapshot",measure={"unit":"nano_aiu","value":number(d.get("totalNanoAiu")),
                                             "basis":basis})]
        for model, metric in (d.get("modelMetrics") or {}).items():
            u = metric.get("usage") or {}
            result.append(event_record(provider,scope,event_id,source,model_kind,
                model,"session_snapshot",tokens(u,"inputTokens"),tokens(u,"outputTokens"),
                tokens(u,"cacheReadTokens"),tokens(u,"cacheWriteTokens"),tokens(u,"reasoningTokens"),
                input_basis="inclusive_of_cache_read_and_write" if derived else "provider_defined",
                measure={"unit":"nano_aiu","value":number(metric.get("totalNanoAiu")),
                         "basis":basis}))
        return result
    if provider == "claude" and payload.get("type") == "result":
        # Main-loop usage excludes subagents; cumulative per-model totals include them.
        # Do not add result snapshots or mix session totals with turn/call records.
        result = [event_record(provider,scope,event_id,"claude_agent_sdk_result","session_cost",
            layer="session_snapshot",measure={"unit":"USD","value":number(payload.get("total_cost_usd")),
                                              "basis":"sdk_estimate_not_invoice"})]
        for model, metric in (payload.get("modelUsage") or payload.get("model_usage") or {}).items():
            result.append(event_record(provider,scope,event_id,"claude_agent_sdk_result","model_snapshot",
                model,"session_snapshot",tokens(metric,"inputTokens"),tokens(metric,"outputTokens"),
                tokens(metric,"cacheReadInputTokens"),tokens(metric,"cacheCreationInputTokens"),
                input_basis="uncached_input_only",
                measure={"unit":"USD","value":number(metric.get("costUSD")),"basis":"sdk_estimate_not_invoice"}))
        return result
    return []


def main():
    p = argparse.ArgumentParser(description="Normalize explicitly provided provider JSONL; no model calls.")
    p.add_argument("--provider", choices=["codex", "copilot", "claude", "raven", "ccusage"], required=True)
    p.add_argument("--input", type=Path, help="An explicitly authorized usage export. Otherwise stdin.")
    for k in ("project","revision","run_id","task_id","session_id","stream_id"):
        p.add_argument("--"+k.replace("_","-"), required=True)
    for k in ("agent_id","parent_task_id","role","model","provider_account_ref"):
        p.add_argument("--"+k.replace("_","-"))
    p.add_argument("--depth",type=int)
    a=p.parse_args()
    s=Scope(**{k:getattr(a,k) for k in Scope.__dataclass_fields__})
    if any(clean_id(getattr(s,k)) is None for k in ("project","revision","run_id","task_id","session_id","stream_id")):
        p.error("Scope identifiers must be short opaque identifiers; not arbitrary text")
    if a.input and a.input.is_symlink():
        p.error("Symlink input not allowed")
    stream=a.input.open(encoding="utf-8") if a.input else sys.stdin
    # ccusage writes one pretty-printed JSON document; every other source is JSONL.
    lines=[stream.read()] if a.provider=="ccusage" else stream
    try:
        for i,line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                payload=json.loads(line)
                if not isinstance(payload,dict):
                    raise ValueError
                records=normalize(a.provider,payload,s,str(i))
                if a.provider=="ccusage" and not records:
                    raise ValueError
                for record in records:
                    print(json.dumps(record,allow_nan=False,separators=(",",":")),flush=True)
            except (ValueError,TypeError,AttributeError):
                print(f"Malformed usage event at line {i}; no raw payload logged.",file=sys.stderr)
                return 2
    finally:
        if a.input: stream.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
