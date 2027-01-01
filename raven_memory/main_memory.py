"""Curated cross-project Raven memory, separated from project and run-local records.

Only reusable procedures and lessons may enter this scope. This is a local G2-backed store;
it does not activate access from any external repository or replace its host authorization.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Any

from raven_core.records import ReadScope, Source, build_record, digest, verify_packet

if TYPE_CHECKING:
    from raven_memory.surreal_port import SurrealMemoryPort

PROJECT = "raven-main-memory"
WORKSPACE = "shared-procedures"
REVISION = "main-memory-v1"
ALLOWED_KINDS = frozenset({"LESSON", "PROCEDURE"})
ALLOWED_SOURCE_ROOTS = (
    "Knowledge-Builder/",
    "Organization/contracts/",
    "Architecture/",
    "raven_core/",
    "raven_memory/",
    "raven_telemetry/",
    ".raven/evidence/",
)
DENIED_KEYS = frozenset({
    "run_id", "task_id", "session_id", "agent_id", "provider_account_ref",
    "model_id", "host_event", "usage", "tokens", "cost", "call_id",
    "prompt", "raw_source", "project_path", "external_project",
})


class MainMemoryStale(RuntimeError):
    """The canonical source for a reusable main-memory record changed or is unavailable."""


def scope() -> ReadScope:
    return ReadScope(PROJECT, WORKSPACE, REVISION)


def quality_metrics_from_report(report: dict[str, Any], *, boundary_cases: dict[str, str],
                                failure_lessons: list[dict[str, Any]]) -> dict[str, Any]:
    """Create a sanitized cross-project lesson feed from completed G3 evidence."""
    comparisons = report["comparisons"]
    exact_ok = comparisons["exact-symbol"]["routes"]["exact"]["accepted"] is True
    lexical_ok = comparisons["lexical-guide"]["routes"]["lexical"]["accepted"] is True
    hybrid_ok = all(comparisons[name]["routes"]["hybrid"]["accepted"] is True for name in comparisons)
    graph_procedure_ok = (
        comparisons.get("graph-procedure", {}).get("routes", {}).get("graph", {}).get("accepted") is True
    )

    def cited(hits):
        return bool(hits) and all(
            hit["citation"].get("path") or hit["citation"].get("related_sources")
            for hit in hits
        )

    graph_ok = cited(report["graph"]["hits"])
    hierarchy_ok = cited(report["hierarchy"]["hits"])
    negatives = {
        "unanswerable": report["unknown"]["answer_status"] == "UNKNOWN"
                        and not report["unknown"].get("hits")
                        and report["unknown"].get("hit_count", 0) == 0,
        "unauthorized": report["unauthorized"]["answer_status"] == "UNKNOWN"
                        and not report["unauthorized"].get("hits")
                        and report["unauthorized"].get("hit_count", 0) == 0,
        "stale_revision": report["stale_revision"]["answer_status"] == "UNKNOWN"
                          and not report["stale_revision"].get("hits")
                          and report["stale_revision"].get("hit_count", 0) == 0,
    }
    boundaries_ok = bool(boundary_cases) and all(result == "PASS" for result in boundary_cases.values())
    vector = report["vector"]
    route_names = sorted({
        route for comparison in comparisons.values()
        for route in comparison["routes"]
    })
    route_metrics = {}
    for route in route_names:
        rows = [comparison["routes"][route] for comparison in comparisons.values()]
        route_metrics[route] = {
            "samples": len(rows),
            "accepted_count": sum(row.get("accepted") is True for row in rows),
            "precision_at_k": [row.get("precision_at_k") for row in rows],
            "recall_at_k": [row.get("recall_at_k") for row in rows],
            "citation_accuracy": [row.get("citation_accuracy") for row in rows],
            "query_ns": [row.get("query_ns") for row in rows],
        }
    return {
        "positive_cases": [
            {"case": "exact-symbol-known-answer", "result": "PASS" if exact_ok else "FAIL"},
            {"case": "lexical-guide-known-answer", "result": "PASS" if lexical_ok else "FAIL"},
            {"case": "graph-citation", "result": "PASS" if graph_ok else "FAIL"},
            {"case": "graph-related-procedure", "result": "PASS" if graph_procedure_ok else "FAIL"},
            {"case": "hierarchy-citation", "result": "PASS" if hierarchy_ok else "FAIL"},
            {"case": "hybrid-known-answers", "result": "PASS" if hybrid_ok else "FAIL"},
        ],
        "negative_cases": [
            {"case": case, "result": "UNKNOWN" if passed else "FAIL"}
            for case, passed in negatives.items()
        ] + [{"case": "semantic-vector", "result": vector["semantic_status"]}],
        "boundary_cases": [{"case": case, "result": result}
                           for case, result in sorted(boundary_cases.items())],
        "failure_lessons": failure_lessons,
        "metrics": {
            "validation_status": "PASS" if all(
                (exact_ok, lexical_ok, graph_ok, graph_procedure_ok, hierarchy_ok, hybrid_ok,
                 all(negatives.values()), boundaries_ok, bool(failure_lessons))
            ) else "PARTIAL",
            "fixture_scope": "SYNTHETIC_ONLY",
            "fixture_revision": report["fixture"]["revision"],
            "fixture_record_count": report["fixture"]["current_record_count"],
            "index_build_ns": report["index_build_ns"],
            "routes": route_metrics,
            "semantic_status": vector["semantic_status"],
            "model_calls": 0,
            "provider_cost": "NOT_APPLICABLE",
            "performance_transferability": "FIXTURE_LOCAL_ONLY",
        },
    }


def _check_payload(value: Any) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key.lower() in DENIED_KEYS:
                raise ValueError(f"Project/run-specific data is not eligible for main memory: {key}")
            _check_payload(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check_payload(item)
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise ValueError("Main-memory payload must be simple JSON data")


def validate_reusable(packet: dict[str, Any]) -> dict[str, Any]:
    if (packet.get("project"), packet.get("workspace"), packet.get("revision")) != (
            PROJECT, WORKSPACE, REVISION):
        raise ValueError("Main-memory record is outside the curated shared scope")
    if packet.get("kind") not in ALLOWED_KINDS:
        raise ValueError("Only LESSON and PROCEDURE records can enter shared main memory")
    _check_payload(packet.get("payload", {}))
    _check_payload(packet.get("evidence", []))
    record = verify_packet(packet).to_json()
    if (record["project"], record["workspace"], record["revision"]) != (
            PROJECT, WORKSPACE, REVISION):
        raise ValueError("Main-memory record is outside the curated shared scope")
    if record["kind"] not in ALLOWED_KINDS:
        raise ValueError("Only LESSON and PROCEDURE records can enter shared main memory")
    if record["status"] in {"STALE", "EXCLUDED", "HYPOTHESIS", "UNKNOWN"}:
        raise ValueError("Unverified or excluded records are not reusable procedures")
    payload = record["payload"]
    if payload.get("reuse_scope") != "CROSS_PROJECT" or payload.get("data_class") != "RAVEN_REUSABLE":
        raise ValueError("Record must be explicitly classified as reusable across projects")
    if payload.get("curation_gate") != "G3_MAIN_FEED_PASS":
        raise ValueError("Main-memory records require a passing G3 curation gate")
    evidence_hash = payload.get("quality_evidence_sha256")
    if not isinstance(evidence_hash, str) or len(evidence_hash) != 64 \
            or any(c not in "0123456789abcdef" for c in evidence_hash):
        raise ValueError("A content-addressed quality evidence reference is required")
    for field in ("title", "trigger", "reusable_reason", "steps", "invariants", "known_limits"):
        if not payload.get(field):
            raise ValueError(f"Reusable record requires {field}")
    source_path = (record.get("source") or {}).get("path")
    if not source_path or not source_path.startswith(ALLOWED_SOURCE_ROOTS):
        raise ValueError("Main-memory source must be a canonical Raven contract or implementation file")
    return record


def revalidate_reusable(packet: dict[str, Any], repo_root: str | Path) -> dict[str, Any]:
    """Re-hash the cited canonical Raven source before a consumer reuses the lesson."""
    record = validate_reusable(packet)
    source_path = record["source"]["path"]
    root = Path(repo_root)
    source = root / Path(*source_path.split("/"))
    if source.is_symlink() or not source.is_file():
        raise MainMemoryStale(f"Canonical source is unavailable: {source_path}")
    if sha256(source.read_bytes()).hexdigest() != record["source"]["content_sha256"]:
        raise MainMemoryStale(f"Canonical source changed since the lesson was curated: {source_path}")
    return record


def publish_curated(port: SurrealMemoryPort, packets: list[dict[str, Any]]) -> dict[str, int]:
    """CAS-publish only validated reusable records into the dedicated main-memory scope."""
    published = replayed = 0
    for packet in packets:
        record = validate_reusable(packet)
        prior = port.head_version(record["logical_id"], REVISION, WORKSPACE)
        request_id = f"main-memory:{record['logical_id']}:{record['version_id']}"
        if port.request_receipt(request_id) is not None:
            replayed += 1
            continue
        port.commit(record, expected_version=prior, request_id=request_id, scope=scope())
        published += 1
    return {"published": published, "replayed": replayed}


def find_reusable(port: SurrealMemoryPort, query: str, *, limit: int = 20,
                  repo_root: str | Path | None = None) -> list[dict[str, Any]]:
    """Small deterministic lexical lookup over curated shared records; no model/vector dependency."""
    if not query or not query.strip():
        raise ValueError("query must be non-empty")
    records = port.current_records(scope(), limit=1000)
    wanted = {token.lower() for token in query.split() if len(token) > 1}
    ranked = []
    for record in records:
        checked = (revalidate_reusable(record, repo_root) if repo_root is not None
                   else validate_reusable(record))
        payload = checked["payload"]
        text = " ".join([checked["anchor"], payload.get("title", ""),
                         payload.get("trigger", ""), *payload.get("steps", []),
                         *payload.get("invariants", []), *payload.get("known_limits", [])]).lower()
        score = sum(1 for token in wanted if token in text)
        if score:
            ranked.append((score, checked["version_id"], checked))
    return [record for _, _, record in sorted(ranked, key=lambda row: (-row[0], row[1]))[:limit]]


def curated_seed(repo_root: str | Path, *, quality_metrics: dict[str, Any]) -> list[dict[str, Any]]:
    """Build shared memory only after positive, negative and boundary G3 cases are measured."""
    for key in ("positive_cases", "negative_cases", "boundary_cases", "failure_lessons", "metrics"):
        if key not in quality_metrics:
            raise ValueError(f"Missing G3 evidence section: {key}")
    if not quality_metrics["positive_cases"] or not quality_metrics["negative_cases"] \
            or not quality_metrics["boundary_cases"] or not quality_metrics["failure_lessons"]:
        raise ValueError("Main memory requires positive, negative, boundary and failure-prevention evidence")
    metrics = quality_metrics["metrics"]
    if metrics.get("validation_status") != "PASS":
        raise ValueError("G3 quality gate is not passing; main-memory feed is withheld")
    if (metrics.get("validation_status") != "PASS"
            or metrics.get("fixture_scope") != "SYNTHETIC_ONLY"
            or metrics.get("model_calls") != 0):
        raise ValueError("Only deterministic synthetic-fixture measurements may seed this main-memory lesson")
    if not isinstance(metrics.get("routes"), dict) or not metrics["routes"]:
        raise ValueError("Route-level measurements are required before main-memory seeding")
    root = Path(repo_root)
    definitions = [
        {
            "kind": "PROCEDURE", "anchor": "scoped-retrieval",
            "title": "Retrieve current scoped evidence before answering",
            "trigger": "A task needs project knowledge or a source-backed answer.",
            "reusable_reason": "Applicable to any repository that uses scoped versioned source records.",
            "steps": [
                "Resolve exact identifiers and paths first.",
                "Use lexical retrieval for technical terms; follow evidenced graph and hierarchy links when useful.",
                "Filter by project, workspace, revision and current head before materializing results.",
                "Return immutable record IDs, source spans and content hashes with supported results.",
                "If semantic embeddings are unavailable, label that route BLOCKED; never present hashed vectors as semantic.",
                "Return UNKNOWN or DENIED when evidence is absent or scope is unauthorized.",
            ],
            "invariants": ["Derived indexes never replace the canonical record store.",
                           "A citation must point to the exact immutable record version."],
            "known_limits": ["Semantic search requires an approved embedding provider.",
                             "A retrieved record is evidence, not proof of runtime behavior."],
            "source": "Knowledge-Builder/Acquisition-and-RAG.md",
        },
        {
            "kind": "LESSON", "anchor": "unknown-budget-denies-dispatch",
            "title": "Unknown budget or authority must not permit dispatch",
            "trigger": "Before reserving or dispatching any metered AI or tool operation.",
            "reusable_reason": "Protects every repository process from unbounded or unattributed spend.",
            "steps": [
                "Require a current explicit grant, resource unit, task, revision and approval reference.",
                "Persist a reservation/hold before dispatch and meter the measured result once.",
                "Keep unknown usage held; never treat missing cost as zero or settle without stop evidence.",
            ],
            "invariants": ["A time cap is not a token or currency budget.",
                           "Unknown or stale ledger state fails closed."],
            "known_limits": ["The host must validate the grant and enforce the dispatch boundary."],
            "source": "Organization/contracts/Task-and-Memory.md",
        },
        {
            "kind": "PROCEDURE", "anchor": "durable-memory-write",
            "title": "Write canonical memory with provenance and compare-and-set",
            "trigger": "An authorized process stores reusable project knowledge.",
            "reusable_reason": "Prevents duplicate, stale or cross-scope knowledge across repositories.",
            "steps": [
                "Build the version from the canonical record contract and exact source evidence.",
                "Use project/workspace/revision-scoped identity and expected-head compare-and-set.",
                "Commit version, head, relations and outbox atomically through the G2 port.",
                "Use stable request IDs for replay and verify readback after restart.",
            ],
            "invariants": ["Keep one canonical store per project.",
                           "Do not promote hypotheses, session usage or unverified fixture data into shared main memory."],
            "known_limits": ["Host authorization remains outside the record scope helper."],
            "source": "Knowledge-Builder/Record-Contract.md",
        },
        {
            "kind": "LESSON", "anchor": "g3-route-evaluation-method",
            "title": "Compare retrieval routes on one fixed, cited corpus",
            "trigger": "A project is evaluating exact, lexical, graph, hierarchy or vector retrieval.",
            "reusable_reason": "Makes retrieval comparisons reproducible and guards against unsupported answers.",
            "steps": [
                "Freeze the acquisition manifest and revision; evaluate every route on identical records and scope.",
                "Include known-answer, unanswerable, unauthorized, stale-revision and update/reopen cases.",
                "Measure citation coverage, correctness, warm query latency and cold indexing separately.",
                "Label hashed TF-IDF as NON_SEMANTIC and semantic-vector status BLOCKED without an approved embedding provider.",
                "Do not transfer synthetic-fixture timings or route scores into production budgets.",
            ],
            "invariants": ["A route hit is not an answer correctness verdict.",
                           "Unknown or unauthorized queries return no supported answer."],
            "known_limits": ["Numeric results below are from a tiny synthetic fixture and are not performance targets."],
            "quality_metrics": quality_metrics,
            "measurement_limit": "Synthetic fixture measurements are process-local evidence, not transferable performance targets.",
            "source": "Knowledge-Builder/Acquisition-and-RAG.md",
        },
        {
            "kind": "LESSON", "anchor": "g3-failure-hardening",
            "title": "Preserve negative findings as retrieval and budget hardening rules",
            "trigger": "A route or durable write produces a failure, false-positive candidate or conflict.",
            "reusable_reason": "Carries tested failure-prevention rules forward instead of repeating known mistakes.",
            "steps": [
                "Record the observed failure class and the deterministic regression that prevents recurrence.",
                "Keep unknown and unauthorized queries unsupported even when a non-semantic route returns candidates.",
                "Attach descendant citations to context-only graph nodes or prevent uncited nodes from supporting answers.",
                "Retry only structured transaction conflicts; event-ID reuse or unknown errors must fail closed.",
                "Do not interpret durable notification outbox records as delivered coordinator messages.",
            ],
            "invariants": ["Positive, negative and boundary cases are all retained.",
                           "Synthetic metrics stay labeled as fixture-local and do not set live budgets."],
            "known_limits": ["Tool-host delivery and production dispatch remain unintegrated."],
            "failure_lessons": quality_metrics["failure_lessons"],
            "quality_metrics": quality_metrics,
            "source": "Architecture/Implementation-Runbook.md",
        },
    ]
    packets = []
    for definition in definitions:
        item = dict(definition)
        path = item.pop("source")
        raw = (root / Path(*path.split("/"))).read_bytes()
        source_hash = sha256(raw).hexdigest()
        source = Source(path, source_hash)
        payload = {
            **item,
            "reuse_scope": "CROSS_PROJECT",
            "data_class": "RAVEN_REUSABLE",
            "curation_gate": "G3_MAIN_FEED_PASS",
            "quality_evidence_sha256": digest(quality_metrics),
            "evidence_ref": f"sha256:{source_hash}:{path}",
        }
        packets.append(build_record(
            project=PROJECT, workspace=WORKSPACE, kind=item["kind"], anchor=item["anchor"],
            revision=REVISION, adapter="curated-raven-main-memory", extractor_version="1",
            payload=payload, status="OBSERVED", source=source,
            evidence=[payload["evidence_ref"]],
        ).to_json())
    return packets
