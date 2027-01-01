"""Scoped, evidence-linked retrieval over current canonical G2 memory heads.

The routes reuse Raven's existing KnowledgeIndex. Hashed TF-IDF is explicitly NON_SEMANTIC;
semantic embeddings are local, versioned and derived only from scoped current G2 heads.
"""
from __future__ import annotations

from collections.abc import Mapping
from hashlib import sha256
from time import perf_counter_ns
from typing import Any, Iterable

from raven_core.records import ReadScope, build_record, digest
from raven_knowledge.index import KnowledgeIndex, sufficient
from raven_memory.surreal_port import SurrealMemoryPort, citation

BASE_ROUTES = ("exact", "lexical", "graph", "hierarchy")
ROUTE_MAP = {
    "exact": "exact",
    "lexical": "lexical",
    "graph": "graph",
    "hierarchy": "hierarchy",
    "vector_nonsemantic": "vector",
    "vector_semantic": "vector",
}
ALL_ROUTES = (*BASE_ROUTES, "vector_nonsemantic")


class DurableRetriever:
    def __init__(
        self, port: SurrealMemoryPort, scope: ReadScope, *, record_limit: int = 1000, embedder=None,
        source_bytes: Mapping[str, bytes] | None = None,
    ):
        started = perf_counter_ns()
        self.port, self.scope = port, scope
        self.record_limit = record_limit
        self.packets = [packet for packet in port.current_records(scope, limit=record_limit)
                        if scope.permits(packet)]
        self.source_bytes = dict(source_bytes) if source_bytes is not None else None
        self.packet_by_version = {p["version_id"]: p for p in self.packets}
        self.index = KnowledgeIndex(self.packets, scope, embedder=embedder, build_vectors=False)
        self._index_children()
        self.index_build_ns = perf_counter_ns() - started

    def _index_children(self):
        self._children = self._children_for(self.packets)

    @staticmethod
    def _children_for(packets: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        children: dict[str, list[dict[str, Any]]] = {}
        for packet in packets:
            if packet.get("parent_id"):
                children.setdefault(packet["parent_id"], []).append(packet)
        return children

    def _citation(self, packet: dict[str, Any]) -> dict[str, Any]:
        direct = citation(packet)
        if direct.get("path"):
            verified = {**direct, "verification": self._verify_source(direct, packet)}
            return {**verified, "related_sources": [verified]}
        queue = list(self._children.get(packet["logical_id"], ()))
        sources, seen = [], set()
        while queue:
            child = queue.pop(0)
            if child["logical_id"] in seen:
                continue
            seen.add(child["logical_id"])
            child_citation = citation(child)
            if child_citation.get("path"):
                sources.append({**child_citation, "verification": self._verify_source(child_citation, child)})
            queue.extend(self._children.get(child["logical_id"], ()))
        return {**direct, "related_sources": sources}

    def _verify_source(self, ref: dict[str, Any], packet: dict[str, Any]) -> dict[str, Any]:
        """Check a citation against caller-supplied local bytes without fetching source files."""
        if self.source_bytes is None:
            return {"status": "UNVERIFIED", "hash_match": None, "span_valid": None}
        raw = self.source_bytes.get(ref.get("path"))
        if not isinstance(raw, bytes):
            return {"status": "SOURCE_UNAVAILABLE", "hash_match": None, "span_valid": None}
        hash_match = sha256(raw).hexdigest() == ref.get("content_sha256")
        start, end = ref.get("start_line"), ref.get("end_line")
        if start is None and end is None:
            return {"status": "SPAN_UNAVAILABLE", "hash_match": hash_match, "span_valid": None}
        lines = raw.splitlines()
        span_valid = (type(start) is int and type(end) is int and 1 <= start <= end <= len(lines))
        span_verifiable = False
        if span_valid and ref.get("symbol"):
            span_verifiable = True
            span_valid = ref["symbol"].encode("utf-8") in b"\n".join(lines[start - 1:end])
        elif span_valid:
            packet_text = packet.get("payload", {}).get("text")
            if isinstance(packet_text, str):
                span_verifiable = True
                span_valid = b"\n".join(lines[start - 1:end]) == b"\n".join(
                    line.encode("utf-8") for line in packet_text.splitlines())
        if not hash_match:
            status = "HASH_MISMATCH"
        elif not span_valid:
            status = "SPAN_INVALID"
        elif not span_verifiable:
            status = "SPAN_UNVERIFIABLE"
        else:
            status = "VERIFIED"
        return {"status": status, "hash_match": hash_match,
                "span_valid": span_valid if span_verifiable else None}

    @staticmethod
    def _citation_metrics(hits: list[dict[str, Any]],
                          rejected_citations: list[dict[str, Any]] | None = None) -> dict[str, float | None]:
        citations = [hit["citation"] for hit in hits] + list(rejected_citations or [])
        refs = [ref for citation_row in citations for ref in citation_row.get("related_sources", [])]
        presence = (sum(bool(citation_row.get("related_sources")) for citation_row in citations) / len(citations)
                    if citations else None)
        evaluated = [ref["verification"]["status"] for ref in refs
                     if ref["verification"]["status"] not in {"UNVERIFIED", "SOURCE_UNAVAILABLE"}]
        exact = [status for status in evaluated if status != "SPAN_UNAVAILABLE"]
        return {
            "citation_presence": presence,
            "citation_verification_coverage": len(evaluated) / len(refs) if refs else None,
            "citation_exact_accuracy": (sum(status == "VERIFIED" for status in exact) / len(exact)
                                        if exact else None),
        }

    @property
    def vector_route(self) -> str:
        return "vector_semantic" if getattr(self.index.embedder, "semantic", False) else "vector_nonsemantic"

    @property
    def route_names(self) -> tuple[str, ...]:
        return (*BASE_ROUTES, self.vector_route)

    @property
    def vector_status(self) -> dict[str, Any]:
        semantic = getattr(self.index.embedder, "semantic", False)
        return {
            "route": self.vector_route,
            "model_id": self.index.embedder.model_id,
            "semantic_status": "READY_LOCAL" if semantic else "BLOCKED_NO_APPROVED_EMBEDDING_PROVIDER",
            "dimensions": getattr(self.index.embedder, "dimensions", None),
            "source_revision": self.scope.revision,
        }

    def refresh(self) -> dict[str, Any]:
        """Reload scoped current heads and incrementally refresh the derived embedding index."""
        started = perf_counter_ns()
        prior_versions = set(self.packet_by_version)
        prior_vectors = set(self.index.vectors or {})

        # Stage a complete, scoped snapshot before publishing any retriever state.
        candidate_packets = [
            packet for packet in self.port.current_records(self.scope, limit=self.record_limit)
            if self.scope.permits(packet)
        ]
        versions = [packet["version_id"] for packet in candidate_packets]
        if len(versions) != len(set(versions)):
            raise ValueError("Current records contain a duplicate version")
        candidate_by_version = dict(zip(versions, candidate_packets))
        candidate_index = self.index.refresh(candidate_packets)
        if candidate_index.packets != candidate_by_version:
            raise ValueError("Refreshed index packets do not match the scoped snapshot")
        candidate_children = self._children_for(candidate_packets)
        candidate_index_build_ns = perf_counter_ns() - started

        self.packets = candidate_packets
        self.packet_by_version = candidate_by_version
        self.index = candidate_index
        self._children = candidate_children
        self.index_build_ns = candidate_index_build_ns
        current_versions = set(candidate_by_version)
        return {
            "scope": {"project": self.scope.project, "workspace": self.scope.workspace,
                      "revision": self.scope.revision},
            "added_versions": len(current_versions - prior_versions),
            "removed_versions": len(prior_versions - current_versions),
            "reused_embeddings": len(prior_vectors & current_versions),
            "vector_build_ns": self.index.vector_build_ns,
            "index_build_ns": self.index_build_ns,
        }

    def search(self, query: str, *, routes: Iterable[str] | None = None, limit: int = 8) -> dict[str, Any]:
        """Search requested routes, or progressively expand from exact/lexical by default."""
        if routes is None:
            return self.search_progressive(query, limit=limit)
        return self._search_routes(query, routes=routes, limit=limit)

    def _search_routes(self, query: str, *, routes: Iterable[str], limit: int) -> dict[str, Any]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be non-empty")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be an integer from 1 through 100")
        requested = list(routes)
        allowed = set(self.route_names)
        if not requested or any(route not in allowed for route in requested):
            raise ValueError(f"routes must be a non-empty subset of {', '.join(self.route_names)}")
        started = perf_counter_ns()
        embedder = self.index.embedder
        prior_embedding_counts = {
            name: getattr(embedder, name, 0)
            for name in ("documents_embedded", "embedding_chunks", "queries_embedded", "embedding_time_ns")
        }
        result = self.index.search(query, routes=[ROUTE_MAP[r] for r in requested])
        local_embedding = {
            name: getattr(embedder, name, 0) - prior_embedding_counts[name]
            for name in prior_embedding_counts
        }
        local_embedding["model_id"] = embedder.model_id
        local_embedding["kind"] = "SEMANTIC_LOCAL" if getattr(embedder, "semantic", False) else "NON_SEMANTIC_LOCAL"
        raw_hits = result["hits"][:limit]
        candidate_versions = [hit["version_id"] for hit in raw_hits]
        candidates = []
        rejected_citations = []
        freshness_unknown = False
        for hit in raw_hits:
            packet = self.packet_by_version[hit["version_id"]]
            if not self.scope.permits(packet):
                continue
            try:
                current_version = self.port.head_version(packet["logical_id"], packet["revision"],
                                                         packet["workspace"])
            except Exception:
                freshness_unknown = True
                continue
            if current_version != packet["version_id"]:
                continue
            source_citation = self._citation(packet)
            source_refs = source_citation.get("related_sources", [])
            if any(ref["verification"]["status"] in {"HASH_MISMATCH", "SPAN_INVALID", "SPAN_UNVERIFIABLE"}
                   for ref in source_refs):
                rejected_citations.append(source_citation)
                continue
            candidates.append({
                **hit,
                "citation": source_citation,
                "evidence": packet.get("evidence", []),
                "kind": packet["kind"],
            })
        if freshness_unknown:
            candidates = []
        semantic_threshold = (
            self.index.embedder.minimum_similarity if "vector_semantic" in requested else None
        )
        if semantic_threshold is not None and set(requested) == {"vector_semantic"}:
            candidates = [
                hit for hit in candidates
                if hit.get("semantic_similarity", 0.0) >= semantic_threshold
            ]
        adequate = not freshness_unknown and sufficient(candidates, minimum_semantic_similarity=semantic_threshold)
        if not adequate and not freshness_unknown and "graph" in requested and candidates:
            # A bounded graph hop is supported only when it starts from a resolved exact/lexical seed.
            adequate = bool(self.index.exact(query) or self.index.lexical_scores(query))
        hits = candidates if adequate else []
        return {
            "query": query,
            "scope": {"project": self.scope.project, "workspace": self.scope.workspace,
                      "revision": self.scope.revision},
            "routes": requested,
            "hits": hits,
            "rejected_citations": rejected_citations,
            "candidate_version_ids": [] if adequate else candidate_versions,
            "absent_terms": result["absent_terms"],
            "sufficient": adequate,
            "answer_status": "EVIDENCE_FOUND" if adequate else "UNKNOWN",
            "index_build_ns": self.index_build_ns,
            "vector_build_ns": self.index.vector_build_ns,
            "query_ns": perf_counter_ns() - started,
            "record_count": len(self.packets),
            "vector": self.vector_status,
            "local_embedding": local_embedding,
            "model_calls": 0,
            "token_usage": "NOT_APPLICABLE",
            "provider_cost": "NOT_APPLICABLE",
        }

    def search_progressive(self, query: str, *, limit: int = 8, route_hint: str = "auto") -> dict[str, Any]:
        """Try cheap scoped routes before relationship, hierarchy and vector expansion."""
        all_routes = list(self.route_names)
        plans = {
            "auto": [["exact"], ["exact", "lexical"],
                     ["exact", "lexical", "graph", "hierarchy"], all_routes],
            "graph": [["exact"], ["exact", "lexical"], ["exact", "lexical", "graph"],
                      ["exact", "lexical", "graph", "hierarchy"], all_routes],
            "hierarchy": [["exact"], ["exact", "lexical"],
                          ["exact", "lexical", "hierarchy"], all_routes],
            "concept": [["exact"], ["exact", "lexical"],
                        ["exact", "lexical", "graph", "hierarchy"], all_routes],
        }
        if route_hint not in plans:
            raise ValueError("route_hint must be auto, graph, hierarchy or concept")
        trace = []
        result = None
        for stage in plans[route_hint]:
            result = self._search_routes(query, routes=stage, limit=limit)
            trace.append({
                "routes": list(stage),
                "answer_status": result["answer_status"],
                "candidate_count": len(result["candidate_version_ids"]),
                "query_ns": result["query_ns"],
                "vector_build_ns": result["vector_build_ns"],
                "local_embedding": result["local_embedding"],
            })
            required_route = route_hint if route_hint in {"graph", "hierarchy"} else None
            if result["sufficient"] and (required_route is None or required_route in stage):
                result["progressive"] = {"route_hint": route_hint, "stages": trace, "stopped": "SUFFICIENT"}
                return result
        assert result is not None
        result["progressive"] = {"route_hint": route_hint, "stages": trace,
                                 "stopped": "INSUFFICIENT_EVIDENCE"}
        return result

    def compare(self, query: str, expected_version_ids: Iterable[str], *, k: int = 8) -> dict[str, Any]:
        """Compare each route over the exact same immutable packet set and scope."""
        expected = set(expected_version_ids)
        reports = {}
        for route in self.route_names:
            result = self.search(query, routes=[route], limit=k)
            found = {h["version_id"] for h in result["hits"]}
            correct = found & expected
            citation_metrics = DurableRetriever._citation_metrics(
                result["hits"], result.get("rejected_citations", []))
            reports[route] = {
                "hits": result["hits"],
                "correct_ids": sorted(correct),
                "expected_ids": sorted(expected),
                "precision_at_k": len(correct) / len(result["hits"]) if result["hits"] else 0.0,
                "recall_at_k": len(correct) / len(expected) if expected else None,
                # Compatibility alias: this remains citation presence, not source correctness.
                "citation_accuracy": citation_metrics["citation_presence"],
                **citation_metrics,
                "accepted": bool(expected) and expected <= found,
                "query_ns": result["query_ns"],
                "index_build_ns": result["index_build_ns"],
                "vector_build_ns": result["vector_build_ns"],
                "record_count": result["record_count"],
                "local_embedding": result["local_embedding"],
                "model_calls": 0,
                "provider_cost": "NOT_APPLICABLE",
            }
        hybrid = self._search_routes(query, routes=self.route_names, limit=k)
        hybrid_found = {hit["version_id"] for hit in hybrid["hits"]}
        hybrid_correct = hybrid_found & expected
        hybrid_citation_metrics = self._citation_metrics(
            hybrid["hits"], hybrid.get("rejected_citations", []))
        hybrid.update({
            "correct_ids": sorted(hybrid_correct),
            "expected_ids": sorted(expected),
            "accepted": bool(expected) and expected <= hybrid_found,
            "precision_at_k": len(hybrid_correct) / len(hybrid["hits"]) if hybrid["hits"] else 0.0,
            "recall_at_k": len(hybrid_correct) / len(expected) if expected else None,
            # Compatibility alias: this remains citation presence, not source correctness.
            "citation_accuracy": hybrid_citation_metrics["citation_presence"],
            **hybrid_citation_metrics,
        })
        reports["hybrid"] = hybrid
        return {
            "query": query,
            "scope": {"project": self.scope.project, "workspace": self.scope.workspace,
                      "revision": self.scope.revision},
            "expected_version_ids": sorted(expected),
            "routes": reports,
            "vector": self.vector_status,
            "fixture_corpus_sha256": self.index.fingerprint(),
        }


def persist_comparison(port: SurrealMemoryPort, scope: ReadScope, report: dict[str, Any],
                       *, run_id: str, task_id: str) -> dict[str, Any]:
    """Persist a compact evaluation EVENT in the same G2 canonical store."""
    expected = report.get("expected_version_ids", [])
    routes = report["routes"]
    hybrid = routes["hybrid"]
    outcome = "PASS" if expected and set(expected) <= {
        hit["version_id"] for hit in hybrid["hits"]
    } else "UNKNOWN"
    evidence = sorted(set(expected) | {
        h["version_id"] for route in routes.values() if isinstance(route, dict)
        for h in route.get("hits", [])
    })
    anchor = f"g3-evaluation:{run_id}:{task_id}:{digest(report['query'])[:16]}"
    packet = build_record(
        project=scope.project, workspace=scope.workspace, kind="EVENT", anchor=anchor,
        revision=scope.revision, adapter="g3-retrieval-evaluation", extractor_version="1",
        payload={
            "run_id": run_id, "task_id": task_id, "query": report["query"],
            "fixture_corpus_sha256": report["fixture_corpus_sha256"],
            "expected_version_ids": expected,
            "route_metrics": {
                name: {k: value for k, value in result.items() if k != "hits"}
                for name, result in routes.items() if isinstance(result, dict)
            },
            "vector": report["vector"],
            "quality_outcome": outcome,
        },
        status="OBSERVED", evidence=evidence,
    ).to_json()
    prior = port.search_exact(scope, anchor)
    receipt = port.commit(
        packet,
        expected_version=prior[0]["version_id"] if prior else None,
        request_id=f"g3-evaluation:{packet['version_id']}",
        scope=scope,
    )
    return {"receipt": receipt, "quality_outcome": outcome}
