"""Static local HTML view of one knowledge run and, optionally, one usage run.

It only displays stored results: no scripts, no network access, no new numbers.
"""
from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path

from raven_core.journal import Journal
from raven_telemetry.lifecycle import report as usage_report

from .flow import RUNS, _run_folder, load

STYLE = ("body{font:15px/1.5 system-ui,sans-serif;max-width:70rem;margin:2rem auto;padding:0 1rem;color:#1f2328;"
         "background:#fff}table{border-collapse:collapse;margin:.5rem 0 1.5rem}th,td{border:1px solid #d1d9e0;"
         "padding:.3rem .6rem;text-align:left;vertical-align:top}th{background:#f6f8fa}td.n{text-align:right}"
         "code{overflow-wrap:anywhere}")


def _cell(value):
    if value is None:
        return "<td>UNKNOWN</td>"
    if type(value) in (int, float):
        return f'<td class="n">{value}</td>'
    return f"<td>{escape(str(value))}</td>"


def _table(name, heads, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in heads)
    body = "".join("<tr>" + "".join(map(_cell, row)) + "</tr>" for row in rows)
    return f'<h2>{escape(name)}</h2><table id="{escape(name.lower().replace(" ", "-"))}"><tr>{head}</tr>{body}</table>'


def usage_rows(usage):
    """Per model totals of recorded calls; an incomplete sum is shown as unknown."""
    rows = []
    for group in usage["incremental_groups"]:
        if group["group"][5] == "g0_span":
            continue
        def total(part):
            return None if not part or part["unknown_count"] else part["known_sum"]
        rows.append([group["group"][5], group["group"][4], group["events"],
                     *(total(group["tokens"][k]) for k in ("input", "output", "cache_read", "cache_write")),
                     total(group["cost"].get("nano_aiu"))])
    return rows


def render(summary, coverage, evaluation=None, usage=None, budget=None, usage_run_id=None):
    title = f"Raven report: {summary['project_id']}"
    parts = [f"<h1>{escape(title)}</h1><p>Revision <code>{escape(summary['revision'])}</code></p>",
             f"<p>Storage: {escape(summary['storage'])}. Vectors: {escape(summary['vector_model'])}.</p>",
             _table("Coverage", ["Status", "Items"], coverage["."]["items"].items()),
             _table("Reasons", ["Reason", "Items"], coverage["."]["reasons"].items()),
             _table("Records", ["Kind", "Records"], summary["records"].items())]
    if evaluation:
        parts.append(_table("Retrieval", ["Question", "Expected", "Status", "Rank in top 8"], (
            [c["question"], ", ".join(c["expected_paths"]) or "no answer in the project", c["status"],
             ("not found" if c["rank"] is None else c["rank"]) if c["expected_paths"] else "not applicable"]
            for c in evaluation["cases"])))
    if usage:
        parts.append(_table(f"G0 incremental usage: {usage_run_id or 'run'}",
                            ["Kind", "Model", "Calls", "Input", "Output", "Cache read", "Cache write",
                             "Cost nano AIU"], usage_rows(usage)))
        consistency = usage["run_consistency"]
        checkpoint = usage["finish_checkpoint_reconciliation"]
        checkpoint_status = ("UNKNOWN" if checkpoint == "UNKNOWN" else
                             checkpoint if isinstance(checkpoint, str) else
                             ", ".join(sorted({str(row.get("status", "UNKNOWN")) for row in checkpoint})))
        parts.append(_table("Usage checks", ["Check", "Result"], [
            ["Deduplicated journal events", usage["deduplicated_events"]],
            ["Call cost sum (nano AIU)", consistency["summed_call_nano_aiu"]],
            ["Session cost baseline delta (nano AIU)", consistency["baseline_delta_nano_aiu"]],
            ["Call sum vs. baseline delta", consistency["status"]],
            ["Checkpoint reconciliation", checkpoint_status],
            ["ccusage comparison", "NOT RUN (no authorized export)" if not usage["external_comparison"]
             else str(usage["external_comparison"])] ]))
    if budget:
        remaining = max(0, budget["owner_cap_aiu"] * 1_000_000_000 - budget["known_usage_nano_aiu"])
        parts.append(_table("Session budget", ["Check", "AIU"], [
            ["Owner cap", budget["owner_cap_aiu"]],
            ["Measured usage (rounded up)", budget["known_usage_aiu_rounded_up"]],
            ["Remaining by measured host total (rounded down)", remaining // 1_000_000_000],
            ["Protected reserve", budget["protected_reserve_aiu"]],
            ["Additional work allowance now", budget["work_available_aiu_rounded_down"]],
            ["Metered events", budget["usage_records"]],
            ["Unknown usage events", budget["unknown_usage_records"]],
            ["Guard decision", budget["decision"]],
        ]))
        def metric(row, name):
            entry = row["tokens"][name]
            return None if entry["unknown_count"] else entry["known_sum"]
        parts.append(_table("Measured session usage by model",
                            ["Model", "Events", "Cost nano AIU", "Input", "Output", "Cache read",
                             "Cache write", "Reasoning", "Input basis"], (
            [model, row["events"], None if row["unknown_costs"] else row["nano_aiu"],
             *(metric(row, name) for name in ("input", "output", "cache_read", "cache_write", "reasoning")),
             ", ".join(row["input_basis"])]
            for model, row in budget["usage_by_model"].items())))
        parts.append("<p>Guard scope: local rebuildable projection; host pre-dispatch enforcement is not connected.</p>")
    parts.append(_table("Folders", ["Folder", "Items by status", "Files inside excluded folders"], (
        [name, ", ".join(f"{k} {v}" for k, v in row["items"].items()), row["hidden_files"]]
        for name, row in coverage.items())))
    parts.append(_table("Omitted and partial items by folder", ["Folder", "Path", "Status", "Reasons"], (
        [folder, r["path"], r["status"], ", ".join(r["reasons"])]
        for folder, report in coverage.items()
        for r in report["omitted"] + report["partial"])))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width"><title>{escape(title)}</title><style>{STYLE}</style></head>'
            f"<body>{''.join(parts)}</body></html>")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evaluation", type=Path, help="Saved output of `flow evaluate`")
    parser.add_argument("--usage-run", help="Usage run ID recorded by raven_telemetry.lifecycle")
    parser.add_argument("--budget-run", help="Session run ID with a local G5 budget projection")
    parser.add_argument("--usage-project", default="raven")
    args = parser.parse_args(argv)
    summary, _ = load(args.run_id)
    folder = _run_folder(args.run_id, RUNS)
    coverage = json.loads((folder / "knowledge" / "coverage.json").read_text(encoding="utf-8"))
    evaluation = args.evaluation and json.loads(args.evaluation.read_text(encoding="utf-8-sig"))
    usage = args.usage_run and usage_report(Journal(
        _run_folder(args.usage_run, RUNS) / "bootstrap.jsonl", project=args.usage_project,
        run_id=args.usage_run).entries())
    budget_run = args.budget_run or args.usage_run
    budget_path = _run_folder(budget_run, RUNS) / "session-budget.json" if budget_run else None
    budget = json.loads(budget_path.read_text(encoding="utf-8")) if budget_path and budget_path.is_file() else None
    target = folder / "report.html"
    target.write_text(render(summary, coverage, evaluation, usage, budget, args.usage_run),
                       encoding="utf-8", newline="\n")
    print(target)


if __name__ == "__main__":
    main()
