"""A deterministic local acceptance flow across existing Raven boundaries.

This entrypoint does not open a database, start a host, or dispatch work. The
caller supplies a memory-port implementation; test runs use an in-memory port.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns
from typing import Any

from raven_core.records import ReadScope, build_record
from raven_knowledge import flow
from raven_knowledge.inventory import MAX_TEXT_BYTES, ProjectReader, load_manifest, read_grant
from raven_memory.operations import import_bootstrap
from raven_memory.retrieval import DurableRetriever
from raven_telemetry.budget_estimate import project_budget_estimates


def _read_sources(project_root: Path, manifest: dict[str, Any], run_id: str,
                  scope: ReadScope, packets: list[dict[str, Any]]) -> dict[str, bytes]:
    grant = read_grant(manifest, run_id=run_id, workspace=scope.workspace, revision=scope.revision)
    reader = ProjectReader(project_root, grant)
    source_bytes: dict[str, bytes] = {}
    for packet in packets:
        source = packet.get("source")
        if not isinstance(source, dict) or source["path"] in source_bytes:
            continue
        raw, _, _ = reader.read(source["path"], limit=MAX_TEXT_BYTES,
                                expected_sha256=source["content_sha256"])
        if raw is not None:
            source_bytes[source["path"]] = raw
    return source_bytes


def _synthetic_usage(scope: ReadScope, run_id: str, task_id: str) -> dict[str, Any]:
    """One fixed no-billing fixture, explicitly marked as synthetic and unmeasured."""
    return {
        "record_id": f"g6-synthetic-usage:{run_id}:{task_id}",
        "provider": "copilot",
        "model_id": "gpt-6-luna",
        "event_kind": "persisted_call_usage",
        "source": "g6_synthetic_fixture",
        "scope": {"project": scope.project, "revision": scope.revision, "run_id": run_id,
                  "task_id": task_id, "session_id": f"{run_id}:session",
                  "stream_id": f"{run_id}:stream", "provider_account_ref": "synthetic-account"},
        "tokens": {"input": 15, "output": 4, "cache_read": 5, "cache_write": 0,
                   "reasoning": 2, "input_basis": "inclusive_of_cache_read_and_write"},
        "cost": {"unit": None, "value": None, "basis": "not_reported"},
        "host_event": {"speed": "not_applicable"},
    }


def run_local_integrated_acceptance(
    project_root: str | Path,
    *,
    task_id: str,
    query: str,
    memory_port: Any,
    run_id: str,
    runs: str | Path,
) -> dict[str, Any]:
    """Discover one explicit project, retrieve verified evidence, and record a simulated outcome.

    `memory_port` is injected so this function cannot silently select or start a
    durable service. A real port would make this a different acceptance run.
    """
    root = Path(project_root).resolve(strict=True)
    manifest = load_manifest(root / ".raven" / "project.json")
    started = perf_counter_ns()
    ingest_started = perf_counter_ns()
    ingested = flow.ingest(manifest, root, run_id=run_id, runs=runs, atlas="PINNED")
    ingest_ns = perf_counter_ns() - ingest_started
    summary, _ = flow.load(run_id, runs=runs)
    scope = ReadScope(summary["project_id"], summary["workspace"], summary["revision"])
    records_path = Path(runs) / run_id / "knowledge" / "records.jsonl"
    packets = [json.loads(line) for line in records_path.read_text(encoding="utf-8").splitlines()]

    import_started = perf_counter_ns()
    imported = import_bootstrap(memory_port, f"g6:{run_id}", packets)
    import_ns = perf_counter_ns() - import_started
    if imported["conflicts"]:
        retrieval = {"answer_status": "UNKNOWN", "hits": [], "rejected_citations": [],
                     "reason": "MEMORY_IMPORT_CONFLICT"}
    else:
        source_bytes = _read_sources(root, manifest, run_id, scope, packets)
        retriever = DurableRetriever(memory_port, scope, source_bytes=source_bytes)
        retrieval = retriever.search(query, routes=["exact"])

    verified_hits = [hit for hit in retrieval.get("hits", [])
                     if any(ref.get("verification", {}).get("status") == "VERIFIED"
                            for ref in hit.get("citation", {}).get("related_sources", []))]
    usage = _synthetic_usage(scope, run_id, task_id)
    projection = project_budget_estimates([usage], accepted_record_ids={usage["record_id"]})
    cost_rows = projection.get("records", [])
    cost_row = cost_rows[0] if cost_rows else {}
    estimate = (cost_row.get("estimate") or {}).get("comparison_cost")
    actual = cost_row.get("measured_actual") or {}
    actual_cost = {"status": "UNKNOWN" if actual.get("value") is None else "SYNTHETIC_FIXTURE",
                   "unit": actual.get("unit"), "value": actual.get("value"),
                   "basis": actual.get("basis", "not_reported")}
    estimated_cost = ({"status": "ESTIMATED", **estimate} if estimate else
                      {"status": "UNKNOWN", "unit": None, "value": None})

    evidence_ok = bool(verified_hits) and projection.get("unknown_count") == 0
    work_outcome = ({"status": "SIMULATED_COMPLETED", "result": "verified source-backed task fixture"}
                    if evidence_ok else
                    {"status": "BLOCKED", "reason": ("NO_VERIFIED_SOURCE_CITATION" if not verified_hits
                                                          else "COST_ESTIMATE_UNKNOWN")})
    continuation_status = "VERIFIED" if evidence_ok else "UNKNOWN"
    evidence_ids = sorted({hit["version_id"] for hit in verified_hits})
    checkpoint = build_record(
        project=scope.project, workspace=scope.workspace, kind="EVENT",
        anchor=f"g6-checkpoint:{run_id}:{task_id}", revision=scope.revision,
        adapter="g6-local-integrated", extractor_version="1", status=continuation_status,
        evidence=evidence_ids,
        payload={"run_id": run_id, "task_id": task_id, "query": query,
                 "work_outcome": work_outcome, "retrieval_status": retrieval["answer_status"],
                 "import_report": imported, "projection_id": projection.get("projection_id"),
                 "actual_cost": actual_cost, "estimated_cost": estimated_cost,
                 "components": {"project_discovery": "LOCAL_FILESYSTEM",
                                "pseudo_atlas": ingested["preflight"]["pseudo_atlas"],
                                "g2_memory": "INJECTED_PORT",
                                "g3_retrieval": "DURABLE_RETRIEVER_OVER_INJECTED_PORT",
                                "g5_projection": "SYNTHETIC_USAGE_INPUT",
                                "host_dispatch": "NOT_RUN"}},
    ).to_json()
    checkpoint_receipt = memory_port.commit(
        checkpoint,
        expected_version=memory_port.head_version(checkpoint["logical_id"], scope.revision, scope.workspace),
        request_id=f"g6-checkpoint:{checkpoint['version_id']}", scope=scope)
    artifact_dir = Path(runs) / run_id / "knowledge"
    artifacts = {name: summary["artifacts"][name] for name in sorted(summary["artifacts"])}
    manifest_path = artifact_dir / "manifest.json"
    artifacts["manifest.json"] = sha256(manifest_path.read_bytes()).hexdigest()
    return {
        "run_id": run_id, "task_id": task_id,
        "scope": {"project": scope.project, "workspace": scope.workspace, "revision": scope.revision},
        "discovery": {"status": "COMPLETE", "source_roots": summary["source_roots"],
                      "record_counts": summary["records"]},
        "ingest": {"preflight": ingested["preflight"], "import": imported},
        "retrieval": {"status": retrieval["answer_status"], "verified_hit_count": len(verified_hits),
                      "citations": [hit["citation"] for hit in verified_hits]},
        "cost": {"actual": actual_cost, "estimate": estimated_cost,
                 "provider_billing": "NOT_OBSERVED", "host_budget_enforcement": "NOT_TESTED"},
        "work_outcome": work_outcome,
        "continuation": {"status": continuation_status, "version_id": checkpoint["version_id"],
                         "receipt": checkpoint_receipt},
        "artifacts": artifacts,
        "measurements": {"ingest_ns": ingest_ns, "memory_import_ns": import_ns,
                         "end_to_end_ns": perf_counter_ns() - started,
                         "model_calls": 0, "provider_cost": "NOT_APPLICABLE"},
    }
