"""Deterministic report of normalized events; no overlapping totals or fabricated zero."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

METRICS=("input","output","cache_read","cache_write","reasoning")
BASELINE_OF={"g0_baseline_snapshot":"session_cost","g0_baseline_model_snapshot":"model_snapshot"}
# Only the SDK names its baseline and later snapshots differently within one series.
SERIES={"copilot_sdk_g0_baseline":"copilot_sdk_usage_metrics"}

def _difference(before,after):
    if before is None or after is None: return None,"UNKNOWN"
    if after<before: return None,"COUNTER_RESET"
    return after-before,"OK"

def baseline_deltas(snapshots):
    """Subtract each baseline from the newest snapshot of the same cumulative series."""
    def key(r,kind):
        s=r["scope"]
        return (r["provider"],s.get("provider_account_ref"),s["session_id"],s["stream_id"],
                r["model_id"],kind,SERIES.get(r["source"],r["source"]),r["cost"]["unit"])
    first,last={},{}
    for r in snapshots:
        if r["event_kind"] in BASELINE_OF: first.setdefault(key(r,BASELINE_OF[r["event_kind"]]),r)
        elif r["event_kind"] in BASELINE_OF.values(): last[key(r,r["event_kind"])]=r
    rows=[]
    for k in sorted(set(first)|set(last),key=repr):
        a,b=first.get(k),last.get(k)
        row={"provider":k[0],"model_id":k[4],"kind":k[5],"series":k[6]}
        if a is None or b is None:
            # A model absent from the baseline is not proof that it started at zero.
            row.update(status="NO_BASELINE" if a is None else "NO_LATER_SNAPSHOT",tokens=None,cost=None)
        else:
            parts={f:_difference(a["tokens"][f],b["tokens"][f]) for f in METRICS}
            cost,state=_difference(a["cost"]["value"],b["cost"]["value"])
            states={state,*(p[1] for p in parts.values())}
            row.update(status="COUNTER_RESET" if "COUNTER_RESET" in states else "OK" if state=="OK" else "UNKNOWN",
                       tokens={f:p[0] for f,p in parts.items()},cost={"unit":k[7],"value":cost})
        rows.append(row)
    return rows

def compare_external(external,snapshots):
    """Compare the newest ccusage session rows with Raven's own cumulative session totals."""
    ours={}
    for r in snapshots:
        if r["event_kind"]=="model_snapshot" and r["source"]=="raven_derived_from_persisted_events":
            ours[(r["scope"]["session_id"],r["model_id"])]=r["tokens"]
    newest={}
    for r in external:
        info=r["report"]
        if info["section"]=="session" and r["model_id"] is not None:
            newest[(info["period"],r["model_id"])]=r
    rows=[]
    for (session,model),r in sorted(newest.items(),key=repr):
        mine=ours.get((session,model)); theirs=r["tokens"]; row={"session_id":session,"model_id":model}
        if mine is None or None in (mine["input"],mine["cache_read"],mine["cache_write"]):
            rows.append({**row,"status":"UNKNOWN","reason":"no comparable complete Raven session total"}); continue
        # Raven keeps the host's cache-inclusive input; ccusage reports uncached input.
        expected={"input":mine["input"]-mine["cache_read"]-mine["cache_write"],"output":mine["output"],
                  "cache_read":mine["cache_read"],"cache_write":mine["cache_write"]}
        gaps={f:None if theirs[f] is None or v is None else theirs[f]-v for f,v in expected.items()}
        rows.append({**row,"status":"UNKNOWN" if None in gaps.values() else "MISMATCH" if any(gaps.values()) else "MATCH",
                     "ccusage_minus_raven":gaps})
    return rows

def summarize(records):
    # One immutable observation per stable ID. Conflicting duplicates are errors.
    unique={}
    for record in records:
        key=record["record_id"]
        if key in unique:
            a={k:v for k,v in unique[key].items() if k!="observed_at_utc"}
            b={k:v for k,v in record.items() if k!="observed_at_utc"}
            if a!=b: raise ValueError("Conflicting duplicate record")
        else: unique[key]=record
    groups=defaultdict(list)
    snapshots=defaultdict(list)
    external=[]
    for record in unique.values():
        if record["accounting_scope"]=="external_aggregate":
            external.append(record); continue
        scope=record["scope"]
        # Preserve provider/model/account/session/stream boundaries. No cross-model price conversion.
        identity=(record["provider"],scope.get("provider_account_ref"),scope["session_id"],
                  scope["stream_id"],record["model_id"],record["event_kind"])
        if record["accounting_scope"]=="session_snapshot":
            snapshots[identity].append(record)
        else:
            groups[identity+(scope["run_id"],scope["task_id"],record["tokens"]["input_basis"])].append(record)
    reports=[]
    for ident,items in groups.items():
        sums={}
        for field in METRICS:
            vals=[r["tokens"][field] for r in items]
            known=[v for v in vals if v is not None]
            sums[field]={"known_sum":sum(known) if known else None,"unknown_count":len(vals)-len(known)}
        costs={}
        for r in items:
            unit=r["cost"]["unit"]
            if unit is None: continue
            entry=costs.setdefault(unit,{"known_sum":None,"unknown_count":0})
            if r["cost"]["value"] is None: entry["unknown_count"]+=1
            else: entry["known_sum"]=(entry["known_sum"] or 0)+r["cost"]["value"]
        reports.append({"group":list(ident),"events":len(items),"tokens":sums,"cost":costs})
    # A snapshot stream is ordered by arrival in input; do not sum snapshots.
    latest=[items[-1] for items in snapshots.values()]
    baseline_records=[r for r in unique.values() if r["event_kind"] in {"g0_baseline_snapshot","g0_baseline_model_snapshot"}]
    baseline=[r for r in latest if r["event_kind"] in {"g0_baseline_snapshot","g0_baseline_model_snapshot"}] or baseline_records
    return {"deduplicated_events":len(unique),"incremental_groups":reports,
            "latest_session_snapshots":latest,
            "g0_baseline":baseline,
            "baseline_deltas":baseline_deltas([r for items in snapshots.values() for r in items]),
            "external_aggregates":external,
            "external_comparison":compare_external(external,latest),
            "warning":"Do not add cumulative snapshots to incremental call/turn groups. Unknown and overlapping coverage are not zero."}

def main():
    p=argparse.ArgumentParser(description="Summarize an ordered normalized Raven usage stream")
    p.add_argument("input",nargs="?",type=Path)
    a=p.parse_args()
    if a.input and a.input.is_symlink(): p.error("Symlink input not allowed")
    stream=a.input.open(encoding="utf-8") if a.input else sys.stdin
    try: print(json.dumps(summarize(json.loads(line) for line in stream if line.strip()),indent=2,allow_nan=False))
    finally:
        if a.input: stream.close()

if __name__=="__main__":main()
