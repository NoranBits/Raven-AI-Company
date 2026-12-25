"""G0 usage lifecycle over one explicitly authorized Copilot session event log.

start -> collect* -> finish, all recorded in runs/<run_id>/bootstrap.jsonl.
Reads usage metadata only: other event types are never parsed, copied or logged.
No model call, service or network access.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from datetime import datetime, timezone

from raven_core.journal import Journal, JournalError
from .summary import METRICS, summarize
from .usage import Scope, clean_id, normalize

USAGE_TYPES = ("session.usage_record", "session.compaction_complete", "session.usage_checkpoint")
# BOUNDARY: a session log larger than this is refused instead of read partially.
MAX_LOG_BYTES = 1024 ** 3
START, COLLECT, FINISH = "g0_usage_start", "g0_usage_collect", "g0_usage_finish"
FIELDS = {"input": "inputTokens", "output": "outputTokens", "cache_read": "cacheReadTokens",
          "cache_write": "cacheWriteTokens", "reasoning": "reasoningTokens"}


class LifecycleError(RuntimeError):
    """The requested lifecycle step is not valid for this log or run."""


def _type_of(line):
    # The host writes `type` first; matching the envelope start avoids parsing message content.
    for name in USAGE_TYPES + ("session.start",):
        if line.startswith(b'{"type":"' + name.encode() + b'"'):
            return name
    return None


def scan(log, scope, *, resume=None):
    """Re-read the log's complete lines and split usage at the `resume` cursor.

    INVARIANT: the prefix before the cursor must still have its recorded hash, so a
    truncated or rewritten log is refused rather than silently re-baselined.
    """
    path = Path(log)
    if path.is_symlink() or not path.is_file():
        raise LifecycleError("Event log must be an existing regular file")
    if path.stat().st_size > MAX_LOG_BYTES:
        raise LifecycleError("Event log exceeds the read limit")
    hasher, offset, session = sha256(), 0, None
    seen, before, after, checks = {}, [], [], []
    counts = {"duplicates": 0, "other_session": 0, "malformed": 0}
    spent = {"persisted_call_usage": 0, "compaction_usage": 0}
    resume_offset = resume["offset"] if resume else None
    verified = resume is None or resume_offset == 0
    with path.open("rb") as stream:
        for line in stream:
            if not line.endswith(b"\n"):
                break  # The host is still writing this line; the next collect reads it.
            hasher.update(line)
            offset += len(line)
            kind = _type_of(line)
            if kind is not None:
                try:
                    payload = json.loads(line)
                    if kind == "session.start":
                        session = session or clean_id((payload.get("data") or {}).get("sessionId"))
                        records = []
                    else:
                        records = normalize("copilot", payload, scope, f"offset-{offset - len(line)}")
                except (ValueError, TypeError, AttributeError):
                    counts["malformed"] += 1
                    records = []
                for record in records:
                    origin = (record.get("host_event") or {}).get("source_session_id")
                    if origin not in (None, scope.session_id):
                        counts["other_session"] += 1
                        continue
                    stable = {k: v for k, v in record.items() if k != "observed_at_utc"}
                    if record["record_id"] in seen:
                        if seen[record["record_id"]] != stable:
                            raise LifecycleError("Conflicting duplicate usage event")
                        counts["duplicates"] += 1
                        continue
                    seen[record["record_id"]] = stable
                    is_new = resume_offset is not None and offset > resume_offset
                    (after if is_new else before).append(record)
                    if record["event_kind"] in spent:
                        value = record["cost"]["value"]
                        total = spent[record["event_kind"]]
                        spent[record["event_kind"]] = None if value is None or total is None else total + value
                    elif record["event_kind"] == "session_checkpoint_nano_aiu" and (is_new or resume is None):
                        checks.append(_reconcile(record, spent))
            if offset == resume_offset:
                if hasher.hexdigest() != resume["prefix_sha256"]:
                    raise LifecycleError("Event log changed before the recorded cursor")
                verified = True
    if not verified:
        raise LifecycleError("Event log is shorter than the recorded cursor")
    if session != scope.session_id:
        raise LifecycleError("Event log does not belong to the authorized session")
    return {"before": before, "after": after, "checkpoints": checks, "counts": counts,
            "cursor": {"offset": offset, "prefix_sha256": hasher.hexdigest()}}


def _reconcile(checkpoint, spent):
    calls, compaction = spent["persisted_call_usage"], spent["compaction_usage"]
    total = checkpoint["cost"]["value"]
    if None in (total, calls, compaction):
        status = "UNKNOWN"
    elif compaction == 0:
        status = "MATCH_NO_COMPACTION_YET" if total == calls else "MISMATCH"
    else:
        status = {calls: "MATCH_CALLS_ONLY", calls + compaction: "MATCH_INCLUDING_COMPACTION"}.get(total, "MISMATCH")
    return {"checkpoint_id": checkpoint["record_id"], "checkpoint_nano_aiu": total,
            "calls_nano_aiu": calls, "compaction_nano_aiu": compaction, "status": status}


def _cumulative(records, scope, *, baseline, event_id):
    """Session totals per model; one unknown input makes that total unknown."""
    models = {}
    for record in records:
        if record["event_kind"] == "persisted_call_usage":
            models.setdefault(record["model_id"], []).append(record)

    def total(values):
        values = list(values)
        return None if None in values else sum(values)

    metrics = {model or "unknown": {
        "usage": {FIELDS[f]: total(r["tokens"][f] for r in rows) for f in METRICS},
        "totalNanoAiu": total(r["cost"]["value"] for r in rows)} for model, rows in models.items()}
    return normalize("copilot", {"type": "usage_metrics_snapshot", "baseline": baseline, "derived": True, "data": {
        "totalNanoAiu": total(m["totalNanoAiu"] for m in metrics.values()), "modelMetrics": metrics}}, scope, event_id)


def _span(scope, operation, started, clock, event_id):
    return normalize("raven", {"type": "g0_span", "id": event_id, "operation": operation, "status": "OK",
        "started_at_utc": started, "ended_at_utc": datetime.now(timezone.utc).isoformat(),
        "duration_ns": perf_counter_ns() - clock}, scope, event_id)


def _now():
    return datetime.now(timezone.utc).isoformat(), perf_counter_ns()


def start(journal, log, scope, *, authorization_ref):
    if clean_id(authorization_ref) is None:
        raise LifecycleError("An owner authorization reference is required")
    started, clock = _now()
    with journal.session() as writer:
        if any(e["action"] == START for e in writer.entries):
            raise LifecycleError("Run already has a usage baseline")
        found = scan(log, scope)
        records = _cumulative(found["before"], scope, baseline=True, event_id="g0-baseline")
        return writer.append(START, "OK", gate="G0", authorization_ref=authorization_ref,
            scope={k: getattr(scope, k) for k in Scope.__dataclass_fields__},
            log_ref="sha256:" + sha256(str(Path(log).resolve()).encode()).hexdigest(),
            cursor=found["cursor"], counts=found["counts"], checkpoint_reconciliation=found["checkpoints"],
            baseline_events=sum(r["event_kind"] == "persisted_call_usage" for r in found["before"]),
            baseline_compactions=sum(r["event_kind"] == "compaction_usage" for r in found["before"]),
            records=records + _span(scope, "usage_start", started, clock, "span-start"))


def _open_run(writer, log):
    first = next((e for e in writer.entries if e["action"] == START), None)
    if first is None:
        raise LifecycleError("No usage baseline; run start first")
    if any(e["action"] == FINISH for e in writer.entries):
        raise LifecycleError("Run is already finished")
    if first["log_ref"] != "sha256:" + sha256(str(Path(log).resolve()).encode()).hexdigest():
        raise LifecycleError("Different event log than the authorized one")
    return Scope(**first["scope"]), [e for e in writer.entries if "cursor" in e][-1]["cursor"]


def _collect(writer, log, action):
    started, clock = _now()
    scope, cursor = _open_run(writer, log)
    found = scan(log, scope, resume=cursor)
    step = len(writer.entries) + 1
    records = list(found["after"])
    if action == FINISH:
        records += _cumulative(found["before"] + found["after"], scope, baseline=False, event_id="g0-final")
    return writer.append(action, "OK", gate="G0", cursor=found["cursor"], counts=found["counts"],
        checkpoint_reconciliation=found["checkpoints"] or "UNKNOWN_NO_NEW_CHECKPOINT",
        new_events=sum(r["event_kind"] == "persisted_call_usage" for r in found["after"]),
        records=records + _span(scope, action[3:], started, clock, f"span-{step}"))


def collect(journal, log):
    with journal.session() as writer:
        return _collect(writer, log, COLLECT)


def finish(journal, log):
    with journal.session() as writer:
        _collect(writer, log, FINISH)
        return report(writer.entries)


def report(entries, external=()):
    records = [r for e in entries for r in e.get("records", ())]
    summary = summarize(records + list(external))
    calls = [g for g in summary["incremental_groups"] if g["group"][5] == "persisted_call_usage"]
    whole = next((d for d in summary["baseline_deltas"] if d["kind"] == "session_cost"
                  and d["series"] == "raven_derived_from_persisted_events"), None)
    costs = [g["cost"].get("nano_aiu") for g in calls]
    summed = None if any(c is None or c["unknown_count"] for c in costs) else sum(c["known_sum"] for c in costs)
    delta = (whole or {}).get("cost") or {}
    summary["run_consistency"] = {"summed_call_nano_aiu": summed, "baseline_delta_nano_aiu": delta.get("value"),
        "status": "UNKNOWN" if None in (summed, delta.get("value")) else "MATCH" if summed == delta["value"] else "MISMATCH"}
    checks = [e["checkpoint_reconciliation"] for e in entries if "checkpoint_reconciliation" in e]
    summary["checkpoint_reconciliation"] = [c for group in checks if isinstance(group, list) for c in group] or "UNKNOWN"
    finishes = [e for e in entries if e.get("action") == FINISH]
    summary["finish_checkpoint_reconciliation"] = (
        finishes[-1]["checkpoint_reconciliation"] if finishes else "UNKNOWN")
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description="Record real host usage for one authorized session; no model calls.")
    p.add_argument("command", choices=["start", "collect", "finish", "report"])
    p.add_argument("--runs", type=Path, default=Path("runs"))
    p.add_argument("--event-log", type=Path, help="Explicitly authorized session events.jsonl")
    p.add_argument("--authorization-ref", help="Short reference to the owner's approval")
    p.add_argument("--ccusage", type=Path, help="report only: an existing `ccusage session --json` export")
    for key in ("project", "run-id"):
        p.add_argument("--" + key, required=True)
    for key in ("revision", "task-id", "session-id", "stream-id", "agent-id", "role"):
        p.add_argument("--" + key)
    a = p.parse_args(argv)
    if any(clean_id(v) is None for v in (a.project, a.run_id)) or not set(a.run_id) <= set(
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"):
        p.error("Project and run ID must be short plain identifiers")
    if a.command != "report" and a.event_log is None:
        p.error("--event-log is required")
    journal = Journal(a.runs / a.run_id / "bootstrap.jsonl", project=a.project, run_id=a.run_id)
    try:
        if a.command == "start":
            values = {"revision": a.revision, "task_id": a.task_id, "session_id": a.session_id,
                      "stream_id": a.stream_id or "session-events"}
            if any(clean_id(v) is None for v in values.values()):
                p.error("start needs --revision, --task-id and --session-id")
            entry = start(journal, a.event_log, Scope(project=a.project, run_id=a.run_id, agent_id=a.agent_id,
                                                      role=a.role, **values), authorization_ref=a.authorization_ref)
        elif a.command == "collect":
            entry = collect(journal, a.event_log)
        elif a.command == "finish":
            entry = finish(journal, a.event_log)
        else:
            entries, external = journal.entries(), []
            if a.ccusage:
                first = next((e for e in entries if e["action"] == START), None)
                if first is None:
                    raise LifecycleError("No usage baseline; run start first")
                external = normalize("ccusage", json.loads(a.ccusage.read_text(encoding="utf-8")),
                                     Scope(**first["scope"]), "ccusage")
                if not external:
                    raise LifecycleError("No recognized ccusage report section")
            entry = report(entries, external)
    except (LifecycleError, JournalError, OSError, ValueError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    if "records" in entry:
        entry = {**entry, "records": len(entry["records"])}
    print(json.dumps(entry, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
