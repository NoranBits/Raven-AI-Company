"""One disposable, real-Atlas cross-revision vector-reuse acceptance fixture."""
from collections import Counter
from copy import deepcopy
from hashlib import blake2b, sha256
from pathlib import Path
import shutil
import tempfile
import unittest

from raven_core.records import ReadScope, Source, build_record, verify_packet
from raven_knowledge import flow
from raven_knowledge.adapters import convert_file, load_atlas
from raven_knowledge.index import KnowledgeIndex, record_text, tokens
from raven_knowledge.inventory import READY, take_inventory


ATLAS = load_atlas()
if ATLAS is None:
    raise RuntimeError("The exact local Pseudo Atlas checkout is required")


def manifest(project):
    return {"schema_version": 1, "project_id": project, "raven_module_path": ".raven",
            "source_roots": ["src"], "ignore": [], "technology": "auto", "adapter_hints": [],
            "memory_backend": "surrealdb", "capabilities": ["read_source"],
            "budget": {"llm_tokens": None, "model_calls": None},
            "activation": "OWNER_REQUEST_ONLY"}


class CountingContentEmbedder:
    incremental = True
    corpus_invariant_incremental = True
    semantic = False
    dense = False
    dimensions = 128

    def __init__(self, model_id, stats, *, config="default", algorithm="blake2b-token-slots-v1",
                 corpus_invariant=True, fingerprint=True):
        self._model_id = model_id
        self.stats = stats
        self.config = config
        self.algorithm = algorithm
        self.corpus_invariant_incremental = corpus_invariant
        self.derivation_fingerprint = (f"{model_id}|{config}|{algorithm}|dimensions={self.dimensions}"
                                       if fingerprint else None)

    @property
    def model_id(self):
        return self._model_id

    @staticmethod
    def _vector(text, config, algorithm):
        counts = Counter(tokens(text))
        vector = {}
        for token, count in counts.items():
            material = f"{algorithm}\0{config}\0{token}".encode("utf-8")
            slot = int.from_bytes(blake2b(material, digest_size=4).digest(), "big") % 128
            vector[slot] = vector.get(slot, 0.0) + float(count * (2 if config == "scale-two" else 1))
        return vector

    def fit(self, texts):
        values = list(texts)
        self.stats["fit_texts"].extend(values)
        return [self._vector(text, self.config, self.algorithm) for text in values]

    def embed(self, text):
        self.stats["query_texts"].append(text)
        return self._vector(text, self.config, self.algorithm)


class CrossRevisionVectorReuseTests(unittest.TestCase):
    def test_inventory_revision_reuse_matches_clean_target_and_preserves_old_index(self):
        project = "n6-cross-revision-fixture"
        before_files = {
            "src/cpp/main.cpp": '#include "rates.hpp"\n// retainedSpanMarker\nint useRate(){ return RATE; }\n',
            "src/cpp/rates.hpp": "#define RATE 7\n",
            "src/web/app.ts": 'import { rateScalar } from "./rates";\nexport const oldBuildSignal = rateScalar;\n',
            "src/web/rates.ts": "export const rateScalar = 7;\n",
            "src/web/view.tsx": 'import { rateScalar } from "./rates";\nexport const Panel = () => <div>{rateScalar}</div>;\n',
            "src/web/stale.ts": "export const staleMultilangToken = 1;\n",
            "src/web/steady.ts": "// steadySpanMarker\nexport const steady = 1;\n",
        }
        after_files = {
            "src/cpp/main.cpp": '#include "include/rates.hpp"\n// retainedSpanMarker\nint useRate(){ return RATE + 1; }\n',
            "src/cpp/include/rates.hpp": before_files["src/cpp/rates.hpp"],
            "src/web/app.ts": 'import { rateScalar } from "./lib/rates";\nexport const newBuildSignal = rateScalar;\n',
            "src/web/lib/rates.ts": before_files["src/web/rates.ts"],
            "src/web/view.tsx": before_files["src/web/view.tsx"],
            "src/web/steady.ts": before_files["src/web/steady.ts"],
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()

            def write_snapshot(files):
                for path, text in files.items():
                    target = root / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(text, encoding="utf-8", newline="")

            def ingest(run_id):
                inventory = take_inventory(manifest(project), root, run_id=run_id)
                results = {}
                for item in inventory["items"]:
                    if item["type"] != "FILE" or item["status"] != READY:
                        continue
                    raw = (root / item["path"]).read_bytes()
                    self.assertEqual(sha256(raw).hexdigest(), item["sha256"])
                    results[item["path"]] = convert_file(
                        item["path"], raw, project=project,
                        revision=inventory["revision"], atlas=ATLAS,
                    )
                return inventory, flow.build_packets(
                    inventory, results, flow._coverage(inventory, results)), len(results)

            write_snapshot(before_files)
            before_inventory, before, conversions_before = ingest("n6-before")
            shutil.rmtree(root / "src")
            write_snapshot(after_files)
            after_inventory, after, conversions_after = ingest("n6-after")

            revision_before, revision_after = before_inventory["revision"], after_inventory["revision"]
            self.assertNotEqual(revision_before, revision_after)
            before_scope = ReadScope(project, "local", revision_before)
            target_scope = ReadScope(project, "local", revision_after)

            old_stats = {"fit_texts": [], "query_texts": []}
            old_embedder = CountingContentEmbedder("n6-content-v1", old_stats)
            original = KnowledgeIndex(before, before_scope, embedder=old_embedder)
            old_packet_by_path = {packet["path"]: packet for packet in original.packets.values()
                                  if packet["kind"] == "FILE"}
            old_queries = (("oldBuildSignal", "lexical"),
                           ("staleMultilangToken", "lexical"),
                           ("steadySpanMarker", "vector"))
            old_results = {(question, route): original.search(question, routes={route})
                           for question, route in old_queries}

            target_stats = {"fit_texts": [], "query_texts": []}
            target_embedder = CountingContentEmbedder("n6-content-v1", target_stats)
            refreshed = original.refresh(after, target_scope=target_scope, embedder=target_embedder)
            self.assertIsNot(refreshed, original)
            self.assertIsNot(refreshed.embedder, original.embedder)
            self.assertEqual(refreshed.scope, target_scope)
            self.assertTrue(all(packet["revision"] == revision_after
                                for packet in refreshed.packets.values()))
            self.assertEqual(set(refreshed.vectors), set(refreshed.order))

            target_packet_by_path = {packet["path"]: packet for packet in refreshed.packets.values()
                                     if packet["kind"] == "FILE"}
            self.assertNotIn("src/cpp/rates.hpp", target_packet_by_path)
            self.assertNotIn("src/web/rates.ts", target_packet_by_path)
            self.assertNotIn("src/web/stale.ts", target_packet_by_path)
            self.assertNotEqual(old_packet_by_path["src/cpp/rates.hpp"]["logical_id"],
                                target_packet_by_path["src/cpp/include/rates.hpp"]["logical_id"])
            self.assertNotEqual(old_packet_by_path["src/web/rates.ts"]["logical_id"],
                                target_packet_by_path["src/web/lib/rates.ts"]["logical_id"])
            self.assertNotEqual(record_text(old_packet_by_path["src/cpp/main.cpp"]),
                                record_text(target_packet_by_path["src/cpp/main.cpp"]))
            self.assertEqual(target_packet_by_path["src/web/app.ts"]["relations"][0]["target_logical_id"],
                             target_packet_by_path["src/web/lib/rates.ts"]["logical_id"])
            self.assertEqual(target_packet_by_path["src/cpp/main.cpp"]["relations"][0]["target_logical_id"],
                             target_packet_by_path["src/cpp/include/rates.hpp"]["logical_id"])
            self.assertEqual(target_packet_by_path["src/web/view.tsx"]["relations"], [])
            self.assertIn("./rates", target_packet_by_path["src/web/view.tsx"]["payload"]["external_imports"])

            def eligible(previous, current):
                if previous["logical_id"] != current["logical_id"]:
                    return False
                if record_text(previous) != record_text(current):
                    return False
                previous_source, current_source = previous.get("source"), current.get("source")
                if (previous_source is None) != (current_source is None):
                    return False
                if previous_source is not None:
                    return (isinstance(previous_source, dict) and isinstance(current_source, dict)
                            and bool(previous_source.get("content_sha256"))
                            and previous_source.get("content_sha256") == current_source.get("content_sha256"))
                return True

            old_by_logical = {packet["logical_id"]: packet for packet in original.packets.values()}
            expected_pairs = [(old_by_logical[packet["logical_id"]], packet)
                              for packet in after
                              if packet["logical_id"] in old_by_logical
                              and eligible(old_by_logical[packet["logical_id"]], packet)]
            self.assertGreater(len(expected_pairs), 0)
            self.assertEqual(len(target_stats["fit_texts"]), len(after) - len(expected_pairs))
            self.assertTrue(set(original.order).isdisjoint(refreshed.order))
            for old_packet, new_packet in expected_pairs:
                old_version, new_version = old_packet["version_id"], new_packet["version_id"]
                self.assertNotEqual(old_version, new_version)
                self.assertEqual(refreshed.vectors[new_version], original.vectors[old_version])
                self.assertIsNot(refreshed.vectors[new_version], original.vectors[old_version])
                self.assertIsNot(refreshed.packets[new_version], original.packets[old_version])

            clean_stats = {"fit_texts": [], "query_texts": []}
            clean = KnowledgeIndex(after, target_scope,
                                   embedder=CountingContentEmbedder("n6-content-v1", clean_stats))
            self.assertEqual(clean.vectors, refreshed.vectors)

            def visible_result(index, question, route):
                response = index.search(question, routes={route})
                hits = []
                for hit in response["hits"]:
                    packet = index.packets[hit["version_id"]]
                    hits.append((hit["version_id"], hit["logical_id"], hit["score"],
                                 tuple(hit["routes"]), hit.get("vector_score"), packet["source"],
                                 packet["evidence"], packet["relations"]))
                return response["absent_terms"], hits

            parity_queries = (("src/web/lib/rates.ts", "exact"),
                              ("newBuildSignal", "lexical"),
                              ("steadySpanMarker", "vector"),
                              ("src/web/app.ts", "graph"))
            for question, route in parity_queries:
                self.assertEqual(visible_result(refreshed, question, route),
                                 visible_result(clean, question, route))

            self.assertTrue(original.search("oldBuildSignal", routes={"lexical"})["hits"])
            self.assertTrue(original.search("staleMultilangToken", routes={"lexical"})["hits"])
            self.assertFalse(refreshed.search("oldBuildSignal", routes={"lexical"})["hits"])
            self.assertFalse(refreshed.search("staleMultilangToken", routes={"lexical"})["hits"])
            for key, old_response in old_results.items():
                self.assertEqual(original.search(key[0], routes={key[1]}), old_response)

            with self.assertRaisesRegex(ValueError, "explicit target ReadScope"):
                original.refresh(after)
            for invalid_scope in (ReadScope("other-project", "local", revision_after),
                                  ReadScope(project, "other-workspace", revision_after)):
                with self.assertRaisesRegex(ValueError, "same project and workspace"):
                    original.refresh(after, target_scope=invalid_scope,
                                     embedder=CountingContentEmbedder("n6-content-v1", {
                                         "fit_texts": [], "query_texts": []}))

            same_scope_stats = {"fit_texts": [], "query_texts": []}
            same_scope_model = CountingContentEmbedder(
                "n6-content-v1", same_scope_stats, config="scale-two", algorithm="sha256-token-slots-v2")
            same_scope = original.refresh(before, target_scope=before_scope, embedder=same_scope_model)
            clean_same_scope = KnowledgeIndex(
                before, before_scope,
                embedder=CountingContentEmbedder(
                    "n6-content-v1", {"fit_texts": [], "query_texts": []},
                    config="scale-two", algorithm="sha256-token-slots-v2"),
            )
            self.assertEqual(len(same_scope_stats["fit_texts"]), len(before))
            self.assertEqual(same_scope.vectors, clean_same_scope.vectors)
            same_scope_query = "steadySpanMarker"
            self.assertEqual(same_scope.search(same_scope_query, routes={"vector"}),
                             clean_same_scope.search(same_scope_query, routes={"vector"}))
            for key, old_response in old_results.items():
                self.assertEqual(original.search(key[0], routes={key[1]}), old_response)

            changed_stats = {"fit_texts": [], "query_texts": []}
            changed_model = CountingContentEmbedder("n6-content-v2", changed_stats)
            changed = original.refresh(after, target_scope=target_scope, embedder=changed_model)
            self.assertEqual(len(changed_stats["fit_texts"]), len(after))
            self.assertEqual(changed.vectors, clean.vectors)

            no_reuse_cases = (
                ("same model id, changed config/algorithm",
                 CountingContentEmbedder("n6-content-v1", {"fit_texts": [], "query_texts": []},
                                         config="scale-two", algorithm="sha256-token-slots-v2")),
                ("missing full derivation fingerprint",
                 CountingContentEmbedder("n6-content-v1", {"fit_texts": [], "query_texts": []},
                                         fingerprint=False)),
                ("non-corpus-invariant embedder",
                 CountingContentEmbedder("n6-content-v1", {"fit_texts": [], "query_texts": []},
                                         corpus_invariant=False)),
            )
            for reason, no_reuse_model in no_reuse_cases:
                target_stats_for_case = no_reuse_model.stats
                rebuilt = original.refresh(after, target_scope=target_scope, embedder=no_reuse_model)
                self.assertEqual(len(target_stats_for_case["fit_texts"]), len(after), reason)
                clean_model = CountingContentEmbedder(
                    no_reuse_model.model_id, {"fit_texts": [], "query_texts": []},
                    config=no_reuse_model.config, algorithm=no_reuse_model.algorithm,
                    corpus_invariant=no_reuse_model.corpus_invariant_incremental,
                    fingerprint=no_reuse_model.derivation_fingerprint is not None,
                )
                clean_rebuild = KnowledgeIndex(after, target_scope, embedder=clean_model)
                self.assertEqual(rebuilt.vectors, clean_rebuild.vectors, reason)

            def rebuild_packet(packet, *, status=None, changed_payload=False):
                source = Source(**packet["source"]) if packet.get("source") else None
                payload = dict(packet["payload"])
                if changed_payload:
                    payload["n6_conflict_marker"] = "different record bytes"
                return build_record(
                    project=packet["project"], workspace=packet["workspace"],
                    kind=packet["kind"], anchor=packet["anchor"], revision=packet["revision"],
                    adapter=packet["adapter"], extractor_version=packet["extractor_version"],
                    payload=payload, status=status or packet["status"], source=source,
                    parent_id=packet["parent_id"],
                    evidence=packet["evidence"], relations=packet["relations"],
                ).to_json()

            for make_invalid in (
                lambda rows: [*rows, rows[0]],
                lambda rows: [*rows, rebuild_packet(rows[0], changed_payload=True)],
                lambda rows: [*rows[:-1], {**rows[-1], "version_id": "0" * 64}],
                lambda rows: [*rows[:-1], None],
            ):
                invalid_stats = {"fit_texts": [], "query_texts": []}
                invalid_model = CountingContentEmbedder("n6-content-v1", invalid_stats)
                with self.assertRaises(ValueError):
                    original.refresh(make_invalid(after), target_scope=target_scope,
                                     embedder=invalid_model)
                self.assertEqual(invalid_stats["fit_texts"], [])

            stale = rebuild_packet(after[0], status="STALE")
            filtered_stats = {"fit_texts": [], "query_texts": []}
            filtered = original.refresh([*after, before[0], stale], target_scope=target_scope,
                                        embedder=CountingContentEmbedder("n6-content-v1", filtered_stats))
            self.assertEqual(filtered.vectors, refreshed.vectors)
            self.assertEqual(len(filtered_stats["fit_texts"]), len(target_stats["fit_texts"]))

            old_tfidf = KnowledgeIndex(before, before_scope)
            old_query_state = old_tfidf.embedder.query_state()
            target_tfidf = old_tfidf.refresh(after, target_scope=target_scope)
            clean_tfidf = KnowledgeIndex(after, target_scope)
            self.assertIsNot(target_tfidf.embedder, old_tfidf.embedder)
            self.assertEqual(target_tfidf.embedder.query_state(), clean_tfidf.embedder.query_state())
            self.assertEqual(target_tfidf.vectors, clean_tfidf.vectors)
            self.assertEqual(old_tfidf.embedder.query_state(), old_query_state)

            print(f"N6-RV1 revisions: before={revision_before} after={revision_after}; "
                  f"conversions_before={conversions_before} conversions_after={conversions_after}; "
                  f"packets_before={len(before)} packets_after={len(after)}; "
                  f"reused_vectors={len(expected_pairs)} embedded_vectors={len(target_stats['fit_texts'])}; "
                  "model_change_embedded_vectors=" + str(len(changed_stats["fit_texts"])))


if __name__ == "__main__":
    unittest.main()
