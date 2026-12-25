"""Scoped, evidence-linked retrieval over current canonical G2 memory heads.

The five algorithms reuse Raven's existing KnowledgeIndex. The index is rebuilt only from records
read through the durable G2 port; hashed TF-IDF remains explicitly NON_SEMANTIC.
"""
from __future__ import annotations

from time import perf_counter_ns
from typing import Any, Iterable

from raven_core.records import ReadScope, build_record, digest
from raven_knowledge.index import KnowledgeIndex, sufficient
from raven_memory.surreal_port import SurrealMemoryPort, citation

ROUTE_MAP = {
    "exact": "exact",
    "lexical": "lexical",
    "graph": "graph",
    "hierarchy": "hierarchy",
    "vector_nonsemantic": "vector",
}
ALL_ROUTES = tuple(ROUTE_MAP)


class DurableRetriever:
    def __init__(self, port: SurrealMemoryPort, scope: ReadScope, *, record_limit: int = 1000):
        started = perf_counter_ns()
        self.port, self.scope = port, scope
        self.packets = port.current_records(scope, limit=record_limit)
        self.packet_by_version = {p["version_id"]: p for p in self.packets}
        self.index = KnowledgeIndex(self.packets, scope, build_vectors=False)
        self._children: dict[str, list[dict[str, Any]]] = {}
        for packet in self.packets:
            if packet.get("parent_id"):
                self._children.setdefault(packet["parent_id"], []).append(packet)
        self.index_build_ns = perf_counter_ns() - started

    def _citation(self, packet: dict[str, Any]) -> dict[str, Any]:
        direct = citation(packet)
        if direct.get("path"):
            return {**direct, "related_sources": [direct]}
        queue = list(self._children.get(packet["logical_id"], ()))
        sources, seen = [], set()
        while queue:
            child = queue.pop(0)
            if child["logical_id"] in seen:
                continue
            seen.add(child["logical_id"])
            child_citation = citation(child)
            if child_citation.get("path"):
                sources.append(child_citation)
            queue.extend(self._children.get(child["logical_id"], ()))
        return {**direct, "related_sources": sources}

    @property
    def vector_status(self) -> dict[str, str]:
        return {
            "route": "vector_nonsemantic",
            "model_id": self.index.embedder.model_id,
            "semantic_status": "BLOCKED_NO_APPROVED_EMBEDDING_PROVIDER",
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
        if not requested or any(route not in ROUTE_MAP for route in requested):
            raise ValueError("routes must be a non-empty subset of exact, lexical, graph, hierarchy, vector_nonsemantic")
        started = perf_counter_ns()
        result = self.index.search(query, routes=[ROUTE_MAP[r] for r in requested])
        candidates = []
        for hit in result["hits"][:limit]:
            packet = self.packet_by_version[hit["version_id"]]
            candidates.append({
                **hit,
                "citation": self._citation(packet),
                "evidence": packet.get("evidence", []),
                "kind": packet["kind"],
            })
        adequate = sufficient(candidates)
        if not adequate and "graph" in requested and candidates:
            # A bounded graph hop is supported only when it starts from a resolved exact/lexical seed.
            adequate = bool(self.index.exact(query) or self.index.lexical_scores(query))
        hits = candidates if adequate else []
        return {
            "query": query,
            "scope": {"project": self.scope.project, "workspace": self.scope.workspace,
                      "revision": self.scope.revision},
            "routes": requested,
            "hits": hits,
            "candidate_version_ids": [] if adequate else [h["version_id"] for h in candidates],
            "absent_terms": result["absent_terms"],
            "sufficient": adequate,
            "answer_status": "EVIDENCE_FOUND" if adequate else "UNKNOWN",
            "index_build_ns": self.index_build_ns,
            "vector_build_ns": self.index.vector_build_ns,
            "query_ns": perf_counter_ns() - started,
            "record_count": len(self.packets),
            "vector": self.vector_status,
            "model_calls": 0,
            "token_usage": "NOT_APPLICABLE",
            "provider_cost": "NOT_APPLICABLE",
        }

    def search_progressive(self, query: str, *, limit: int = 8, route_hint: str = "auto") -> dict[str, Any]:
        """Try exact/lexical before graph, hierarchy and the NON_SEMANTIC hash-vector fallback."""
        plans = {
            "auto": [["exact"], ["exact", "lexical"],
                     ["exact", "lexical", "graph", "hierarchy"], list(ALL_ROUTES)],
            "graph": [["exact"], ["exact", "lexical"], ["exact", "lexical", "graph"],
                      ["exact", "lexical", "graph", "hierarchy"], list(ALL_ROUTES)],
            "hierarchy": [["exact"], ["exact", "lexical"],
                          ["exact", "lexical", "hierarchy"], list(ALL_ROUTES)],
            "concept": [["exact"], ["exact", "lexical"],
                        ["exact", "lexical", "graph", "hierarchy"], list(ALL_ROUTES)],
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
        for route in ALL_ROUTES:
            result = self.search(query, routes=[route], limit=k)
            found = {h["version_id"] for h in result["hits"]}
            correct = found & expected
            reports[route] = {
                "hits": result["hits"],
                "correct_ids": sorted(correct),
                "expected_ids": sorted(expected),
                "precision_at_k": len(correct) / len(result["hits"]) if result["hits"] else 0.0,
                "recall_at_k": len(correct) / len(expected) if expected else None,
                "citation_accuracy": (
                    sum(bool(h["citation"]["related_sources"])
                        for h in result["hits"]) / len(result["hits"]) if result["hits"] else None
                ),
                "accepted": bool(expected) and expected <= found,
                "query_ns": result["query_ns"],
                "index_build_ns": result["index_build_ns"],
                "vector_build_ns": result["vector_build_ns"],
                "record_count": result["record_count"],
                "model_calls": 0,
                "provider_cost": "NOT_APPLICABLE",
            }
        hybrid = self._search_routes(query, routes=ALL_ROUTES, limit=k)
        hybrid_found = {hit["version_id"] for hit in hybrid["hits"]}
        hybrid_correct = hybrid_found & expected
        hybrid.update({
            "correct_ids": sorted(hybrid_correct),
            "expected_ids": sorted(expected),
            "accepted": bool(expected) and expected <= hybrid_found,
            "precision_at_k": len(hybrid_correct) / len(hybrid["hits"]) if hybrid["hits"] else 0.0,
            "recall_at_k": len(hybrid_correct) / len(expected) if expected else None,
            "citation_accuracy": (
                sum(bool(hit["citation"]["related_sources"]) for hit in hybrid["hits"]) / len(hybrid["hits"])
                if hybrid["hits"] else None
            ),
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
