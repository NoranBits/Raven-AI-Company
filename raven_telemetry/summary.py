"""Deterministic report of normalized events; no overlapping totals or fabricated zero."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

METRICS=("input","output","cache_read","cache_write","reasoning")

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
    for record in unique.values():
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
        reports.append({"group":list(ident),"events":len(items),"tokens":sums})
    # A snapshot stream is ordered by arrival in input; do not sum snapshots.
    latest=[items[-1] for items in snapshots.values()]
    baseline_records=[r for r in unique.values() if r["event_kind"] in {"g0_baseline_snapshot","g0_baseline_model_snapshot"}]
    baseline=[r for r in latest if r["event_kind"] in {"g0_baseline_snapshot","g0_baseline_model_snapshot"}] or baseline_records
    return {"deduplicated_events":len(unique),"incremental_groups":reports,
            "latest_session_snapshots":latest,
            "g0_baseline":baseline,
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
