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

from raven_core.records import ReadScope, build_record, verify_packet
from raven_knowledge import flow
from raven_knowledge.inventory import MAX_TEXT_BYTES, ProjectReader, ReadRefused, load_manifest, read_grant
from raven_memory.operations import import_bootstrap
from raven_memory.retrieval import DurableRetriever
from raven_telemetry.budget_estimate import project_budget_estimates


def _read_sources(project_root: Path, manifest: dict[str, Any], run_id: str,
                  scope: ReadScope, packets: list[dict[str, Any]]) -> tuple[dict[str, bytes], list[dict[str, str]]]:
    grant = read_grant(manifest, run_id=run_id, workspace=scope.workspace, revision=scope.revision)
    reader = ProjectReader(project_root, grant)
    source_bytes: dict[str, bytes] = {}
    refusals = []
    for packet in packets:
        source = packet.get("source")
        if not isinstance(source, dict) or source["path"] in source_bytes:
            continue
        try:
            raw, _, _ = reader.read(source["path"], limit=MAX_TEXT_BYTES,
                                    expected_sha256=source["content_sha256"])
        except ReadRefused as exc:
            refusals.append({"path": source["path"], "reason": exc.reason})
            continue
        if raw is not None:
            source_bytes[source["path"]] = raw
        else:
            refusals.append({"path": source["path"], "reason": "SOURCE_BYTES_UNAVAILABLE"})
    return source_bytes, refusals


def _verified_record_snapshot(records_path: Path, expected_sha256: str,
                              scope: ReadScope) -> list[dict[str, Any]]:
    """Use exactly the canonical packet bytes bound by the accepted artifact digest."""
    raw = records_path.read_bytes()
    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Records artifact changed after flow.load verification")
    packets = []
    for line in raw.decode("utf-8").splitlines():
        if not line:
            raise ValueError("Records artifact contains an empty row")
        packet = verify_packet(json.loads(line)).to_json()
        if not scope.permits(packet):
            raise ValueError("Records artifact contains an out-of-scope packet")
        packets.append(packet)
    return packets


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
    import_started = perf_counter_ns()
    try:
        packets = _verified_record_snapshot(records_path, summary["artifacts"]["records.jsonl"], scope)
        imported = import_bootstrap(memory_port, f"g6:{run_id}", packets, scope=scope)
        imported["status"] = "COMPLETED"
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        packets = []
        imported = {"status": "BLOCKED", "imported": 0, "replayed": 0, "conflicts": [],
                    "reason": "RECORD_ARTIFACT_OR_SCOPE_INVALID",
                    "detail": type(exc).__name__}
    import_ns = perf_counter_ns() - import_started
    source_refusals: list[dict[str, str]] = []
    if imported["status"] != "COMPLETED" or imported["conflicts"]:
        retrieval = {"answer_status": "UNKNOWN", "hits": [], "rejected_citations": [],
                     "reason": ("RECORD_ARTIFACT_OR_SCOPE_INVALID" if imported["status"] != "COMPLETED"
                                else "MEMORY_IMPORT_CONFLICT")}
    else:
        source_bytes, source_refusals = _read_sources(root, manifest, run_id, scope, packets)
        retriever = DurableRetriever(memory_port, scope, source_bytes=source_bytes)
        retrieval = retriever.search(query, routes=["exact"])
        if source_refusals:
            retrieval["answer_status"] = "UNKNOWN"
            retrieval["reason"] = "SOURCE_READ_REFUSED"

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

    estimate_ok = (
        projection.get("status") == "PROJECTED"
        and type(projection.get("eligible_count")) is int
        and projection.get("eligible_count") == 1
        and projection.get("unknown_count") == 0
        and len(cost_rows) == 1
        and cost_row.get("status") == "ESTIMATED"
        and cost_row.get("source_record_id") == usage["record_id"]
        and isinstance(estimate, dict)
        and isinstance(estimate.get("unit"), str)
        and estimate.get("value") is not None
    )
    atlas_ready = ingested.get("preflight", {}).get("pseudo_atlas") == "READY"
    source_backed = bool(verified_hits) and all(
        any(ref.get("verification", {}).get("status") == "VERIFIED"
            and isinstance(ref.get("path"), str)
            for ref in hit.get("citation", {}).get("related_sources", []))
        for hit in verified_hits
    )
    evidence_ok = (atlas_ready and source_backed and not source_refusals
                   and imported["status"] == "COMPLETED" and not imported["conflicts"]
                   and estimate_ok)
    if not atlas_ready:
        blocked_reason = "ATLAS_NOT_READY"
    elif source_refusals:
        blocked_reason = "SOURCE_READ_REFUSED"
    elif imported["status"] != "COMPLETED" or imported["conflicts"]:
        blocked_reason = "MEMORY_IMPORT_NOT_VERIFIED"
    elif not source_backed:
        blocked_reason = "NO_VERIFIED_SOURCE_CITATION"
    else:
        blocked_reason = "COST_ESTIMATE_UNKNOWN"
    work_outcome = ({"status": "SIMULATED_COMPLETED", "result": "verified source-backed task fixture"}
                    if evidence_ok else
                    {"status": "BLOCKED", "reason": blocked_reason})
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
                 "projection_status": projection.get("status"),
                 "source_read_refusals": source_refusals,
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
                      "citations": [hit["citation"] for hit in verified_hits],
                      "reason": retrieval.get("reason")},
        "source_reads": {"status": "BLOCKED" if source_refusals else "COMPLETE",
                         "refusals": source_refusals},
        "cost": {"actual": actual_cost, "estimate": estimated_cost,
                 "projection_status": projection.get("status"),
                 "eligible_count": projection.get("eligible_count"),
                 "provider_billing": "NOT_OBSERVED", "host_budget_enforcement": "NOT_TESTED"},
        "work_outcome": work_outcome,
        "continuation": {"status": continuation_status, "version_id": checkpoint["version_id"],
                         "receipt": checkpoint_receipt},
        "artifacts": artifacts,
        "measurements": {"ingest_ns": ingest_ns, "memory_import_ns": import_ns,
                         "end_to_end_ns": perf_counter_ns() - started,
                         "model_calls": 0, "provider_cost": "NOT_APPLICABLE"},
    }
