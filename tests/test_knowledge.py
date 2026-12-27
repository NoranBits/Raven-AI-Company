"""Ingest behavior on a small project written to a temporary folder."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from raven_core.records import ReadScope, Source, build_record, export_jsonl, import_jsonl, verify_packet
from raven_knowledge import flow
from raven_knowledge.adapters import convert_file, load_atlas
from raven_knowledge.index import HashedTfidf, KnowledgeIndex
from raven_knowledge.inventory import ScopeError, load_manifest, take_inventory, validate_manifest
from raven_knowledge.preflight import QUESTIONS, preflight, prior_answers

ATLAS = load_atlas()
APP = '''"""Billing entry point."""
from . import rates
import os

LIMIT = 3


@staticmethod
def total_price(items):
    # WHY: discounts apply after tax
    def add(a, b):
        return a + b
    if items:
        return add(1, rates.lookup("x"))
    return 0


class Invoice:
    """Printable invoice."""
    def render(self):
        return "ok"  # type: ignore
'''


def manifest(**changes):
    return {"schema_version": 1, "project_id": "sample", "raven_module_path": ".raven", "source_roots": ["."],
            "ignore": ["node_modules"], "technology": "auto", "adapter_hints": [], "memory_backend": "surrealdb",
            "capabilities": ["read_source"], "budget": {"llm_tokens": None, "model_calls": None},
            "activation": "OWNER_REQUEST_ONLY", **changes}


class Project(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root, self.runs = self.base / "project", self.base / "runs"
        self.write("pkg/__init__.py", "")
        self.write("pkg/app.py", APP)
        self.write("pkg/rates.py", "def lookup(code):\n    return 7\n")
        self.write("docs/guide.md", "Intro\n\n# Setup\nInstall it.\n```\n# not a heading\n```\n## Proxy\nUse port 8080.\n")
        self.write("settings.json", '{"timeout": 30}')
        self.write("web/view.ts", "export const zebraColor = 1\n")
        self.write(".env", "PASSWORD=hunter2")
        self.write("keys.txt", "x\n-----BEGIN RSA " + "PRIVATE KEY-----\nabc\n")
        self.write("node_modules/dep/index.js", "x")
        self.write("logo.png", b"\x89PNG\0\0")

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode())

    def ingest(self, **changes):
        return flow.ingest(manifest(**changes), self.root, run_id="t1", runs=self.runs)


class InventoryTests(Project):
    def by_path(self, **changes):
        found = take_inventory(manifest(**changes), self.root, run_id="t")
        return {i["path"]: i for i in found["items"]}, found

    def test_every_item_is_accounted_for_with_a_reason(self):
        items, found = self.by_path()
        self.assertEqual({p: i["reason"] for p, i in items.items() if i["reason"]},
                         {".env": "SUSPECTED_SECRET_NAME", "keys.txt": "SUSPECTED_SECRET_CONTENT",
                          "node_modules": "MANIFEST_IGNORE", "logo.png": "BINARY"})
        self.assertEqual(items["node_modules"]["contained_files"], 1)
        self.assertIsNone(items["keys.txt"]["sha256"])
        self.assertNotIn("hunter2", json.dumps(found))
        on_disk = sum(len(files) for _, _, files in os.walk(self.root))
        listed = sum(i.get("contained_files", 1) for i in items.values())
        self.assertEqual(listed, on_disk)

    def test_scope_is_required_and_enforced(self):
        for bad in ({"source_roots": []}, {"capabilities": []}, {"source_roots": ["../x"]},
                    {"memory_backend": "sqlite"}):
            with self.assertRaises((ScopeError, ValueError)):
                validate_manifest(manifest(**bad))
        items, _ = self.by_path(source_roots=["pkg"])
        self.assertEqual({p for p, i in items.items() if i["status"] == "READY"},
                         {"pkg/__init__.py", "pkg/app.py", "pkg/rates.py"})
        self.assertEqual(items["settings.json"]["reason"], "OUTSIDE_SOURCE_ROOTS")

    def test_non_owner_activation_is_rejected(self):
        for activation in (None, False, "AUTOMATIC"):
            with self.assertRaises(ScopeError):
                validate_manifest(manifest(activation=activation))

    def test_links_and_nested_repositories_are_not_entered(self):
        self.write("vendor/lib/.git", "gitdir: elsewhere")
        self.write("vendor/lib/code.py", "x = 1")
        os.link(self.root / "settings.json", self.root / "copy.json")
        items, _ = self.by_path()
        self.assertEqual(items["vendor/lib"]["reason"], "NESTED_REPOSITORY")
        self.assertEqual(items["copy.json"]["reason"], "HARD_LINKED")

    def test_revision_follows_content(self):
        first = self.by_path()[1]["revision"]
        self.assertEqual(first, self.by_path()[1]["revision"])
        self.write("settings.json", '{"timeout": 31}')
        self.assertNotEqual(first, self.by_path()[1]["revision"])


@unittest.skipIf(ATLAS is None, "Pinned Pseudo Atlas is not checked out")
class PythonConversionTests(unittest.TestCase):
    def convert(self, text, raw=None):
        return convert_file("pkg/app.py", raw or text.encode(), project="p", revision="r", atlas=ATLAS)

    def test_nested_definitions_are_counted_once(self):
        result = self.convert(APP)
        units = {u["symbol"]: u for u in result["units"]}
        self.assertEqual(set(units), {"total_price", "total_price.add", "Invoice", "Invoice.render"})
        self.assertEqual(result["file_payload"]["instructions"] + sum(u["payload"]["instructions"] for u in units.values()),
                         result["file_payload"]["total_instructions"])
        self.assertEqual(units["total_price"]["start_line"], APP.split("\n").index("@staticmethod") + 1)
        self.assertEqual(units["total_price"]["payload"]["comments"][0][1], "WHY: discounts apply after tax")
        self.assertNotIn("Return a + b.", [x[1] for x in units["total_price"]["payload"]["pseudocode"]])
        self.assertIn("Return a + b.", [x[1] for x in units["total_price.add"]["payload"]["pseudocode"]])

    def test_type_ignore_workaround_keeps_source_text(self):
        result = self.convert('a = "# type: ignore"\nb = 1  # type: ignore\n')
        self.assertEqual(result["file_payload"]["neutralized_type_comments"], 1)
        self.assertEqual(result["file_payload"]["comments"], [[2, "type: ignore"]])
        self.assertIn('Assign "# type: ignore" to a.', [x[1] for x in result["file_payload"]["pseudocode"]])

    def test_broken_python_is_reported_not_guessed(self):
        result = self.convert("def broken(:\n    pass\n")
        self.assertEqual(result["status"], "PARTIAL")
        self.assertTrue(result["reasons"][0].startswith("PARSE_FAILED_"))
        self.assertNotIn("pseudocode", result["units"][0]["payload"])

    def test_line_numbers_survive_marks_and_form_feeds(self):
        result = self.convert("", raw="\ufeff# a\n\x0c\ndef f():\n    pass\n".encode())
        self.assertEqual([(u["symbol"], u["start_line"]) for u in result["units"]], [("f", 3)])

    def test_duplicate_names_get_distinct_anchors(self):
        result = self.convert("if A:\n    def f(): return 1\nelse:\n    def f(): return 2\n")
        self.assertEqual([u["anchor"] for u in result["units"]], ["pkg/app.py::f", "pkg/app.py::f#2"])


class FlowTests(Project):
    def test_build_packets_rejects_explicit_foreign_workspace(self):
        inventory = {"project_id": "workspace-fixture", "workspace": "remote-workspace", "revision": "r1",
                     "folders": ["."], "items": []}
        coverage = flow._coverage(inventory, {})

        with self.assertRaisesRegex(flow.FlowError, "local workspace"):
            flow.build_packets(inventory, {}, coverage)

    def test_build_packets_preserves_local_ids_citations_and_import_edges(self):
        project, revision = "workspace-fixture", "r1"
        app_path, helper_path = "pkg/app.py", "pkg/helper.py"
        app_text, helper_text = "import pkg.helper", "def check(): return True"
        app_hash, helper_hash = sha256(app_text.encode()).hexdigest(), sha256(helper_text.encode()).hexdigest()
        inventory = {
            "project_id": project, "workspace": flow.WORKSPACE, "revision": revision,
            "folders": [".", "pkg"],
            "items": [
                {"path": app_path, "type": "FILE", "status": flow.READY, "sha256": app_hash,
                 "size": len(app_text), "reason": None},
                {"path": helper_path, "type": "FILE", "status": flow.READY, "sha256": helper_hash,
                 "size": len(helper_text), "reason": None},
            ],
        }
        results = {
            app_path: {"status": flow.READY, "reasons": [], "adapter": "fixture", "file_payload": {"text": app_text},
                       "units": [], "imports": [{"module": "pkg.helper", "names": [], "level": 0}]},
            helper_path: {"status": flow.READY, "reasons": [], "adapter": "fixture", "file_payload": {"text": helper_text},
                          "units": [], "imports": []},
        }
        packets = flow.build_packets(inventory, results, flow._coverage(inventory, results))
        app = next(packet for packet in packets if packet.get("path") == app_path)
        helper_id = flow.logical_id_for(project=project, workspace=flow.WORKSPACE, kind="FILE",
                                        anchor=helper_path, path=helper_path)

        self.assertEqual(app["logical_id"], flow.logical_id_for(
            project=project, workspace=flow.WORKSPACE, kind="FILE", anchor=app_path, path=app_path))
        self.assertEqual(app["source"]["content_sha256"], app_hash)
        self.assertEqual(app["relations"], [{"type": "IMPORTS", "target_logical_id": helper_id,
                                             "status": "HYPOTHESIS", "evidence": [f"{app_path}@{app_hash}"]}])

    def test_g4_incremental_fixture_change_delete_and_move(self):
        class CountingIncrementalEmbedder:
            semantic=False
            dense=True
            incremental=True
            dimensions=3

            def __init__(self):
                self.documents_embedded=0

            def fit(self,texts):
                self.documents_embedded+=len(texts)
                return [{0:1.0,1:0.0,2:0.0} for _ in texts]

            def embed(self,text):
                return {0:1.0,1:0.0,2:0.0}

            @property
            def model_id(self):
                return "g4-incremental-fixture-test-double-NON_SEMANTIC"

        revision="g4-incremental-fixture-r1"
        def build_snapshot(files):
            folders={".",*(flow._parent(path) for path in files)}
            inventory={"project_id":"incremental-fixture","revision":revision,
                        "folders":sorted(folders),"items":[]}
            results={}
            for path,text in sorted(files.items()):
                raw=text.encode("utf-8")
                inventory["items"].append({
                    "path":path,"type":"FILE","status":flow.READY,"sha256":sha256(raw).hexdigest(),
                    "size":len(raw),"reason":None,
                })
                results[path]=flow.convert_file(
                    path,raw,project=inventory["project_id"],revision=revision,atlas=None,
                )
            return flow.build_packets(inventory,results,flow._coverage(inventory,results))

        before_files={
            "docs/guide.md":"# Guide\n\nquartzoldtoken explains the old rule.\n",
            "docs/keep.md":"# Keep\n\nstable citation content.\n",
            "misc/stable.md":"# Stable\n\nunmodified fixture content.\n",
            "src/delete.md":"# Delete\n\nretiredonlytoken is removed.\n",
        }
        after_files={
            "docs/guide.md":"# Guide\n\nquartznewtoken explains the revised rule.\n",
            "docs/renamed.md":before_files["docs/keep.md"],
            "misc/stable.md":before_files["misc/stable.md"],
        }
        before=build_snapshot(before_files)
        after=build_snapshot(after_files)
        scope=ReadScope("incremental-fixture","local",revision)
        embedder=CountingIncrementalEmbedder()
        original=KnowledgeIndex(before,scope,embedder=embedder)
        old_versions=set(original.order)
        documents_before=embedder.documents_embedded
        refreshed=original.refresh(after)
        new_versions=set(refreshed.order)
        changed_or_added=new_versions-old_versions
        self.assertEqual(embedder.documents_embedded-documents_before,len(changed_or_added))
        self.assertTrue(changed_or_added)
        stable_version=next(
            p["version_id"] for p in before
            if p["kind"]=="FILE" and p["path"]=="misc/stable.md"
        )
        self.assertIn(stable_version,new_versions)
        self.assertEqual(refreshed.vectors[stable_version],original.vectors[stable_version])
        self.assertGreaterEqual(len(old_versions-new_versions),1)
        self.assertFalse(any(p.get("path") in {"docs/keep.md","src/delete.md"}
                             for p in refreshed.packets.values()))
        self.assertFalse(any(h["version_id"] in old_versions
                             for h in refreshed.search("quartzoldtoken",routes={"lexical"})["hits"]))
        self.assertFalse(refreshed.search("retiredonlytoken",routes={"lexical"})["hits"])
        self.assertTrue(any(
            h["version_id"] in new_versions
            for h in refreshed.search("docs/renamed.md",routes={"exact"})["hits"]
        ))
        self.assertTrue(refreshed.search("quartznewtoken",routes={"lexical"})["hits"])

    def test_g4_dependency_refresh_retargets_moved_source_and_matches_clean_rebuild(self):
        class CountingIncrementalEmbedder:
            semantic=False
            dense=True
            incremental=True
            dimensions=3

            def __init__(self):
                self.documents_embedded=0

            def fit(self,texts):
                self.documents_embedded+=len(texts)
                return [{0:1.0,1:0.0,2:0.0} for _ in texts]

            def embed(self,text):
                return {0:1.0,1:0.0,2:0.0}

            @property
            def model_id(self):
                return "g4-dependency-refresh-test-double-NON_SEMANTIC"

        project="dependency-fixture"
        revision="dependency-fixture-r1"

        def result(text, imports=()):
            return {"status":"READY","reasons":[],"adapter":"fixture",
                    "file_payload":{"text":text},"units":[],"imports":list(imports)}

        def build_snapshot(files, conversions):
            folders={".",*(flow._parent(path) for path in files)}
            inventory={"project_id":project,"revision":revision,
                        "folders":sorted(folders),"items":[]}
            for path,text in sorted(files.items()):
                raw=text.encode("utf-8")
                inventory["items"].append({
                    "path":path,"type":"FILE","status":flow.READY,
                    "sha256":sha256(raw).hexdigest(),"size":len(raw),"reason":None,
                })
            coverage=flow._coverage(inventory,conversions)
            return flow.build_packets(inventory,conversions,coverage)

        before_files={
            "app/consumer.py":"consumer imports legacy dependency token",
            "shared/helper.py":"stable helper reference content",
            "shared/obsolete.py":"obsoleteonlytoken retired content",
            "docs/stable.md":"stablecitationtoken stays unchanged",
        }
        before_results={
            "app/consumer.py":result(before_files["app/consumer.py"],[
                {"module":"shared","names":["helper"],"level":0},
            ]),
            "shared/helper.py":result(before_files["shared/helper.py"]),
            "shared/obsolete.py":result(before_files["shared/obsolete.py"]),
            "docs/stable.md":result(before_files["docs/stable.md"]),
        }
        after_files={
            "app/consumer.py":"consumer imports updateddependencytoken",
            "utils/helper.py":before_files["shared/helper.py"],
            "docs/stable.md":before_files["docs/stable.md"],
        }
        after_results={
            "app/consumer.py":result(after_files["app/consumer.py"],[
                {"module":"utils","names":["helper"],"level":0},
            ]),
            "utils/helper.py":result(after_files["utils/helper.py"]),
            "docs/stable.md":result(after_files["docs/stable.md"]),
        }

        before=build_snapshot(before_files,before_results)
        after=build_snapshot(after_files,after_results)
        scope=ReadScope(project,"local",revision)
        embedder=CountingIncrementalEmbedder()
        original=KnowledgeIndex(before,scope,embedder=embedder)
        old_by_path={p["path"]:p for p in before if p["kind"]=="FILE"}
        old_helper=old_by_path["shared/helper.py"]
        documents_before=embedder.documents_embedded
        refreshed=original.refresh(after)
        new_by_path={p["path"]:p for p in refreshed.packets.values() if p["kind"]=="FILE"}

        self.assertNotIn("shared/helper.py",new_by_path)
        self.assertNotIn("shared/obsolete.py",new_by_path)
        new_helper=new_by_path["utils/helper.py"]
        self.assertNotEqual(new_helper["logical_id"],old_helper["logical_id"])
        utils_folder=next(p for p in after if p["kind"]=="FOLDER" and p["anchor"]=="utils")
        self.assertEqual(new_helper["parent_id"],utils_folder["logical_id"])

        consumer=new_by_path["app/consumer.py"]
        self.assertEqual([edge["target_logical_id"] for edge in consumer["relations"]],
                         [new_helper["logical_id"]])
        self.assertNotIn(old_helper["logical_id"],
                         {edge["target_logical_id"] for packet in refreshed.packets.values()
                          for edge in packet["relations"]})
        self.assertEqual(embedder.documents_embedded-documents_before,
                         len(set(refreshed.order)-set(original.order)))

        stable_old=old_by_path["docs/stable.md"]
        stable_new=new_by_path["docs/stable.md"]
        self.assertEqual(stable_new["version_id"],stable_old["version_id"])
        self.assertEqual(refreshed.vectors[stable_new["version_id"]],
                         original.vectors[stable_old["version_id"]])
        self.assertFalse(refreshed.search("obsoleteonlytoken",routes={"lexical"})["hits"])

        clean=KnowledgeIndex(after,scope,embedder=CountingIncrementalEmbedder())
        for question,routes in (("utils/helper.py",{"exact"}),
                                ("updateddependencytoken",{"lexical"}),
                                ("stablecitationtoken",{"lexical"})):
            refreshed_hits=refreshed.search(question,routes=routes)["hits"]
            clean_hits=clean.search(question,routes=routes)["hits"]
            citations=lambda index,hits:[
                (hit["version_id"],hit["logical_id"],index.packets[hit["version_id"]]["source"],
                 index.packets[hit["version_id"]]["evidence"],index.packets[hit["version_id"]]["relations"])
                for hit in hits
            ]
            self.assertEqual(citations(refreshed,refreshed_hits),citations(clean,clean_hits))

        wrong_project=KnowledgeIndex(after,ReadScope("other-project","local",revision),build_vectors=False)
        wrong_revision=KnowledgeIndex(after,ReadScope(project,"local","other-revision"),build_vectors=False)
        self.assertFalse(wrong_project.packets)
        self.assertFalse(wrong_revision.packets)

    def test_refresh_is_atomic_idempotent_and_scope_filtered(self):
        class CountingIncrementalEmbedder:
            semantic=False
            dense=False
            incremental=True

            def __init__(self):
                self.fit_calls=0
                self.documents_embedded=0
                self.fail=False
                self.short=False

            def fit(self,texts):
                texts=list(texts)
                self.fit_calls+=1
                self.documents_embedded+=len(texts)
                if self.fail:
                    raise RuntimeError("fixture embedding failure")
                vectors=[{text:1.0} for text in texts]
                return vectors[:-1] if self.short else vectors

            def embed(self,text):
                return {text:1.0}

            @property
            def model_id(self):
                return "g4-refresh-atomic-test-double-NON_SEMANTIC"

        def packet(path,text,*,project="refresh-fixture",revision="r1"):
            raw=text.encode("utf-8")
            return build_record(
                project=project,workspace="local",kind="FILE",anchor=path,
                revision=revision,adapter="fixture",extractor_version="test-v1",
                payload={"text":text},status="OBSERVED",
                source=Source(path,sha256(raw).hexdigest()),
            ).to_json()

        first=packet("src/first.md","stablebaselinetoken")
        second=packet("src/second.md","unchangedcontenttoken")
        scope=ReadScope("refresh-fixture","local","r1")
        embedder=CountingIncrementalEmbedder()
        original=KnowledgeIndex([first,second],scope,embedder=embedder)
        original_packets=list(original.packets.values())
        original_vectors=dict(original.vectors)
        fit_calls=embedder.fit_calls
        documents_embedded=embedder.documents_embedded

        same=original.refresh(original_packets)
        self.assertIs(same,original)
        self.assertEqual(embedder.fit_calls,fit_calls)
        self.assertEqual(embedder.documents_embedded,documents_embedded)

        added=packet("src/added.md","newcontenttoken")
        other_project=packet("other/outside.md","outsidescopetoken",project="other-project")
        other_revision=packet("src/future.md","futuretoken",revision="r2")
        candidate=[*original_packets,added,other_project,other_revision]
        embedder.fail=True
        with self.assertRaisesRegex(RuntimeError,"fixture embedding failure"):
            original.refresh(candidate)
        self.assertEqual(original.packets,{p["version_id"]:p for p in original_packets})
        self.assertEqual(original.vectors,original_vectors)
        self.assertTrue(original.search("stablebaselinetoken",routes={"lexical"})["hits"])

        embedder.fail=False
        embedder.short=True
        with self.assertRaisesRegex(ValueError,"embedding count"):
            original.refresh(candidate)
        self.assertEqual(original.packets,{p["version_id"]:p for p in original_packets})
        self.assertEqual(original.vectors,original_vectors)
        self.assertTrue(original.search("stablebaselinetoken",routes={"lexical"})["hits"])

        embedder.short=False
        refreshed=original.refresh(candidate)
        self.assertIn(added["version_id"],refreshed.packets)
        self.assertNotIn(other_project["version_id"],refreshed.packets)
        self.assertNotIn(other_revision["version_id"],refreshed.packets)
        self.assertEqual(refreshed.vectors[first["version_id"]],original_vectors[first["version_id"]])
        self.assertEqual(refreshed.vectors[second["version_id"]],original_vectors[second["version_id"]])
        self.assertTrue(refreshed.search("newcontenttoken",routes={"lexical"})["hits"])

    def test_nonincremental_hashed_refresh_uses_fresh_corpus_weights(self):
        first = build_record(project="refresh-fixture", workspace="local", kind="DOCUMENTATION", anchor="a.md",
                             revision="r1", adapter="fixture", extractor_version="1",
                             payload={"text": "rareAnchorToken commonContext"}, status="OBSERVED").to_json()
        scope = ReadScope("refresh-fixture", "local", "r1")
        original = KnowledgeIndex([first], scope)
        second = build_record(project="refresh-fixture", workspace="local", kind="DOCUMENTATION", anchor="b.md",
                              revision="r1", adapter="fixture", extractor_version="1",
                              payload={"text": "commonContext repeated"}, status="OBSERVED").to_json()
        refreshed = original.refresh([first, second])
        clean = KnowledgeIndex([first, second], scope)
        self.assertIsNot(refreshed.embedder, original.embedder)
        self.assertEqual(refreshed.embedder.query_state(), clean.embedder.query_state())
        self.assertEqual(refreshed.vectors, clean.vectors)

    def test_durable_retriever_refresh_preserves_snapshot_on_failure_and_retries_atomically(self):
        from raven_memory.retrieval import DurableRetriever

        class SnapshotPort:
            def __init__(self, packets):
                self.packets = packets

            def current_records(self, scope, *, limit):
                return list(self.packets)

            def head_version(self, logical_id, revision, workspace):
                matches = {packet["version_id"] for packet in self.packets
                           if (packet["logical_id"], packet["revision"], packet["workspace"])
                           == (logical_id, revision, workspace)}
                return next(iter(matches)) if len(matches) == 1 else None

        class FailingIncrementalEmbedder:
            semantic = False
            dense = False
            incremental = True

            def __init__(self):
                self.fail = False
                self.short = False

            @property
            def model_id(self):
                return "durable-refresh-atomicity-test-NON_SEMANTIC"

            def fit(self, texts):
                texts = list(texts)
                if self.fail:
                    raise RuntimeError("fixture embedding failure")
                vectors = [{text: 1.0} for text in texts]
                return vectors[:-1] if self.short else vectors

            def embed(self, text):
                return {text: 1.0}

        def packet(kind, anchor, text, *, source=None, parent_id=None, project="refresh-fixture"):
            return build_record(
                project=project, workspace="local", kind=kind, anchor=anchor,
                revision="r1", adapter="fixture", extractor_version="test-v1",
                payload={"text": text}, status="OBSERVED", source=source, parent_id=parent_id,
            ).to_json()

        scope = ReadScope("refresh-fixture", "local", "r1")
        parent = packet("FOLDER", "docs", "parentstabletoken")
        old_child = packet(
            "FILE", "docs/old.md", "oldchildtoken",
            source=Source("docs/old.md", sha256(b"oldchildtoken").hexdigest()),
            parent_id=parent["logical_id"],
        )
        port = SnapshotPort([parent, old_child])
        embedder = FailingIncrementalEmbedder()
        retriever = DurableRetriever(port, scope, embedder=embedder)
        retriever.search("parentstabletoken", routes=["vector_nonsemantic"])
        prior_packets = retriever.packets
        prior_map = retriever.packet_by_version
        prior_index = retriever.index
        prior_children = retriever._children
        prior_index_build_ns = retriever.index_build_ns
        old_hit = retriever.search("parentstabletoken", routes=["lexical"])["hits"][0]
        self.assertEqual([ref["path"] for ref in old_hit["citation"]["related_sources"]],
                         ["docs/old.md"])

        new_child = packet(
            "FILE", "docs/new.md", "newchildtoken",
            source=Source("docs/new.md", sha256(b"newchildtoken").hexdigest()),
            parent_id=parent["logical_id"],
        )
        foreign = packet(
            "FILE", "foreign.md", "foreignscopetoken",
            source=Source("foreign.md", sha256(b"foreignscopetoken").hexdigest()),
            project="foreign-project",
        )
        port.packets = [parent, new_child, foreign]

        def assert_snapshot_unchanged():
            self.assertIs(retriever.packets, prior_packets)
            self.assertIs(retriever.packet_by_version, prior_map)
            self.assertIs(retriever.index, prior_index)
            self.assertIs(retriever._children, prior_children)
            self.assertEqual(retriever.index_build_ns, prior_index_build_ns)
            self.assertEqual(set(retriever.packet_by_version), set(retriever.index.packets))
            old_hit_after_failure = retriever.search("parentstabletoken", routes=["lexical"])["hits"][0]
            self.assertEqual([ref["path"] for ref in old_hit_after_failure["citation"]["related_sources"]],
                             ["docs/old.md"])
            self.assertFalse(retriever.search("newchildtoken", routes=["lexical"])["hits"])

        embedder.fail = True
        with self.assertRaisesRegex(RuntimeError, "fixture embedding failure"):
            retriever.refresh()
        assert_snapshot_unchanged()

        embedder.fail = False
        embedder.short = True
        with self.assertRaisesRegex(ValueError, "embedding count"):
            retriever.refresh()
        assert_snapshot_unchanged()

        embedder.short = False
        refreshed = retriever.refresh()
        self.assertIsNot(retriever.index, prior_index)
        self.assertEqual(set(retriever.packet_by_version), set(retriever.index.packets))
        self.assertEqual(set(retriever._children), {parent["logical_id"]})
        self.assertIn(new_child["version_id"], retriever.packet_by_version)
        self.assertNotIn(old_child["version_id"], retriever.packet_by_version)
        self.assertNotIn(foreign["version_id"], retriever.packet_by_version)
        new_hit = retriever.search("parentstabletoken", routes=["lexical"])["hits"][0]
        self.assertEqual([ref["path"] for ref in new_hit["citation"]["related_sources"]],
                         ["docs/new.md"])
        self.assertTrue(retriever.search("newchildtoken", routes=["lexical"])["hits"])
        self.assertEqual(refreshed["added_versions"], 1)
        self.assertEqual(refreshed["removed_versions"], 1)

        prior_committed_index = retriever.index
        port.packets = [parent, new_child, new_child]
        with self.assertRaisesRegex(ValueError, "duplicate version"):
            retriever.refresh()
        self.assertIs(retriever.index, prior_committed_index)
        self.assertEqual(set(retriever.packet_by_version), set(retriever.index.packets))

    def test_jsonl_round_trip_preserves_local_retrieval_citations_and_scope(self):
        self.ingest()
        knowledge=flow.Knowledge("t1",runs=self.runs)
        summary=knowledge.summary
        scope=ReadScope(summary["project_id"],summary["workspace"],summary["revision"])
        original=list(knowledge.index.packets.values())
        jsonl=export_jsonl(original)
        restored=import_jsonl(jsonl,scope)
        restored_packets=[record.to_json() for record in restored]
        self.assertEqual({packet["version_id"] for packet in original},
                         {packet["version_id"] for packet in restored_packets})
        knowledge.index=KnowledgeIndex(restored_packets,scope,build_vectors=False)

        exact=knowledge.query("pkg/app.py",routes={"exact"})["hits"][0]
        self.assertEqual(exact["source"]["path"],"pkg/app.py")
        self.assertEqual(exact["source"]["content_sha256"],
                         next(p["source"]["content_sha256"] for p in original
                              if p["kind"]=="FILE" and p["path"]=="pkg/app.py"))
        lexical=knowledge.query("Which port does the proxy use?",routes={"lexical"})["hits"]
        proxy=next(hit for hit in lexical if hit["source"]["path"]=="docs/guide.md")
        self.assertEqual(proxy["source"]["symbol"],"Setup > Proxy")
        self.assertIsNotNone(proxy["source"]["start_line"])
        self.assertIsNotNone(proxy["source"]["end_line"])
        self.assertEqual(proxy["excerpt"],["## Proxy","Use port 8080."])

        foreign=build_record(
            project="foreign-project",workspace=scope.workspace,kind="DOCUMENTATION",
            anchor="outside",revision=scope.revision,adapter="g1-interoperability-test",
            extractor_version="1",payload={"text":"foreign scope"},status="OBSERVED",
            source=Source("docs/foreign.md","b"*64),
        ).to_json()
        scoped_index=KnowledgeIndex(restored_packets+[foreign],scope,build_vectors=False)
        self.assertNotIn(foreign["version_id"],scoped_index.packets)
        with self.assertRaisesRegex(ValueError,"outside"):
            import_jsonl(jsonl+export_jsonl([foreign]),scope)
        with self.assertRaises(ValueError):
            import_jsonl(jsonl+"{malformed",scope)

    def test_ingest_reload_and_query_round_trip(self):
        summary = self.ingest()
        self.assertEqual(summary["preflight"]["memory"], "BLOCKED")
        self.assertEqual(summary["storage"], flow.MEMORY_NOTE)
        known = flow.Knowledge("t1", runs=self.runs)
        for packet in known.index.packets.values():
            verify_packet(packet)
        result = known.query("Which port does the proxy use?")
        self.assertEqual(result["status"], "EVIDENCE_FOUND")
        top = result["hits"][0]
        self.assertEqual((top["source"]["path"], top["source"]["symbol"]), ("docs/guide.md", "Setup > Proxy"))
        self.assertEqual(top["excerpt"][1], "Use port 8080.")
        self.assertEqual(known.query("zebraColor")["hits"][0]["source"]["path"], "web/view.ts")

    def test_structural_byte_spans_are_exact_for_inline_unicode_and_multiline(self):
        from raven_knowledge.adapters import _byte_span

        raw = "λxxABCyy\nβnext\n".encode("utf-8")
        self.assertEqual(_byte_span(raw, (1, 4, 1, 7)), "ABC")
        self.assertEqual(_byte_span(raw, (1, 4, 2, 2)), "ABCyy\nβ")

    def test_structural_search_projection_is_bounded_and_keeps_reference_names(self):
        from raven_knowledge.adapters import _search_content

        structure = {"op": "ROOT", "children": [
            {"node": {"op": "REFERENCE", "text": "targetSymbol", "children": []}},
            {"node": {"op": "LITERAL", "text": "x" * 10_000, "children": []}},
        ]}
        search_text, search_names, truncated = _search_content(structure)
        self.assertIn("targetSymbol", search_text)
        self.assertEqual(search_names, ["targetSymbol"])
        self.assertLessEqual(len(search_text), 32_768)
        self.assertNotIn("x" * 1_000, search_text)
        self.assertTrue(truncated)

    @unittest.skipIf(ATLAS is None, "Pinned Pseudo Atlas is not checked out")
    def test_multilanguage_artifact_replay_integrity_and_vector_parity(self):
        self.write("src/cpp/core.cpp", '#include "rates.hpp"\n// exact replay marker\nint cost(){ return RATE; }\n')
        self.write("src/cpp/rates.hpp", "#define RATE 9\n")
        self.write("src/web/app.ts", 'import { rateScalar } from "./rates";\nexport const appRate = rateScalar;\n')
        self.write("src/web/rates.ts", "export const rateScalar = 9;\n")
        self.write("src/web/view.tsx", 'import { rateScalar } from "./rates";\nexport const View = () => <b>{rateScalar}</b>;\n')
        self.write("src/docs/frequent-a.md", "# Frequency A\n\n" + "commonContext " * 24 + " first-only phrase.\n")
        self.write("src/docs/frequent-b.md", "# Frequency B\n\n" + "commonContext " * 7 + " second-only phrase.\n")
        self.write("src/docs/rare.md", "# Rare vector evidence\n\nrareVectorNeedle commonContext unique citation.\n")
        self.ingest(source_roots=["src"])

        folder=self.runs/"t1"/"knowledge"
        summary_before,loaded_before=flow.load("t1",runs=self.runs)
        known_before=flow.Knowledge("t1",runs=self.runs)
        packets=[json.loads(line) for line in (folder/"records.jsonl").read_text(encoding="utf-8").splitlines()]
        rebuilt_before=KnowledgeIndex(packets,loaded_before.scope)
        original_artifact_hashes={name:flow._file_hash(folder/name) for name in flow.ARTIFACTS}
        original_manifest_hash=flow._file_hash(folder/"manifest.json")

        def citations(known,question,route):
            hits=known.index.search(question,routes={route})["hits"]
            return [(hit["version_id"],hit["logical_id"],known._evidence(hit)["source"],
                     known._evidence(hit).get("excerpt")) for hit in hits]

        def vector_scores(index):
            hits=index.search("commonContext rareVectorNeedle",routes={"vector"})["hits"]
            self.assertTrue(hits)
            self.assertTrue(all(hit["routes"]==["vector"] for hit in hits))
            return [(hit["logical_id"],index.packets[hit["version_id"]]["source"],hit["vector_score"])
                    for hit in hits]

        expected_vector_scores=vector_scores(rebuilt_before)
        saved_fingerprint=summary_before["index_fingerprint"]

        # A partial staging directory and a published artifact without its final
        # journal acknowledgement must never be readable as finished evidence.
        manifest_data=manifest(source_roots=["src"])
        original_write_json=flow._write_json
        def fail_before_publish(path,value):
            if Path(path).name=="manifest.json":
                raise RuntimeError("injected pre-publication failure")
            return original_write_json(path,value)
        with patch("raven_knowledge.flow._write_json",side_effect=fail_before_publish):
            with self.assertRaisesRegex(RuntimeError,"injected pre-publication"):
                flow.ingest(manifest_data,self.root,run_id="n5-prepublication",runs=self.runs,atlas=ATLAS)
        self.assertTrue((self.runs/"n5-prepublication"/"knowledge.partial").is_dir())
        self.assertFalse((self.runs/"n5-prepublication"/"knowledge").exists())
        with self.assertRaisesRegex(flow.FlowError,"No finished knowledge artifact"):
            flow.load("n5-prepublication",runs=self.runs)

        original_append=flow.Journal.append
        def fail_completed_journal(journal,action,status,**fields):
            if action=="knowledge_ingest_finish" and status=="COMPLETED":
                raise RuntimeError("injected missing completion journal entry")
            return original_append(journal,action,status,**fields)
        with patch.object(flow.Journal,"append",new=fail_completed_journal):
            with self.assertRaisesRegex(RuntimeError,"missing completion journal entry"):
                flow.ingest(manifest_data,self.root,run_id="n5-no-complete",runs=self.runs,atlas=ATLAS)
        self.assertTrue((self.runs/"n5-no-complete"/"knowledge"/"manifest.json").is_file())
        with self.assertRaisesRegex(flow.FlowError,"manifest does not match the journal"):
            flow.load("n5-no-complete",runs=self.runs)

        def forbidden_convert(*args,**kwargs):
            raise AssertionError("reload unexpectedly converted source")
        def forbidden_query_fit(*args,**kwargs):
            raise AssertionError("reload unexpectedly rebuilt corpus query weights")
        def forbid_missing_vectors(index):
            if index.vectors is None:
                raise AssertionError("reload attempted document-vector fitting")
        with patch("raven_knowledge.flow.convert_file",side_effect=forbidden_convert), \
             patch.object(KnowledgeIndex,"_fit_vectors",new=forbid_missing_vectors), \
             patch.object(HashedTfidf,"fit_query_weights",side_effect=forbidden_query_fit):
            summary_after,loaded_after=flow.load("t1",runs=self.runs)
            known_after=flow.Knowledge("t1",runs=self.runs)
            loaded_again_summary,loaded_again=flow.load("t1",runs=self.runs)
            self.assertEqual(citations(known_before,"src/cpp/core.cpp","exact"),
                             citations(known_after,"src/cpp/core.cpp","exact"))
            self.assertEqual(citations(known_before,"rareVectorNeedle","lexical"),
                             citations(known_after,"rareVectorNeedle","lexical"))
            for symbol, route in (("cost", "exact"), ("rateScalar", "lexical"), ("View", "vector")):
                self.assertEqual(citations(known_before, symbol, route),
                                 citations(known_after, symbol, route))
            self.assertEqual(vector_scores(loaded_after),expected_vector_scores)
            self.assertEqual(vector_scores(loaded_again),expected_vector_scores)
        self.assertEqual(summary_after["index_fingerprint"],saved_fingerprint)
        self.assertEqual(loaded_after.fingerprint(),saved_fingerprint)
        self.assertEqual(loaded_again.fingerprint(),saved_fingerprint)
        self.assertEqual(loaded_again_summary["index_fingerprint"],saved_fingerprint)
        self.assertEqual({name:flow._file_hash(folder/name) for name in flow.ARTIFACTS},original_artifact_hashes)
        self.assertEqual(flow._file_hash(folder/"manifest.json"),original_manifest_hash)

        with self.assertRaises(flow.FlowError):
            flow.load("n5-prepublication",runs=self.runs)
        with self.assertRaises(flow.FlowError):
            flow.load("n5-no-complete",runs=self.runs)
        _,good_again=flow.load("t1",runs=self.runs)
        self.assertEqual(good_again.fingerprint(),saved_fingerprint)

    def test_unrelated_question_is_unknown(self):
        self.ingest()
        result = flow.Knowledge("t1", runs=self.runs).query("How does the kubernetes autoscaler choose replicas?")
        self.assertEqual((result["status"], result["reason"]), ("UNKNOWN", "INSUFFICIENT_EVIDENCE"))

    def test_changed_source_is_dropped_from_results(self):
        self.ingest()
        known = flow.Knowledge("t1", runs=self.runs)
        self.write("docs/guide.md", "Rewritten.")
        result = known.query("Which port does the proxy use?")
        self.assertNotIn("docs/guide.md", [h["source"]["path"] for h in result["hits"] if h["source"]])
        self.assertEqual({s["reason"] for s in result["dropped_stale"]}, {"CHANGED_DURING_INGEST"})

    def test_altered_artifacts_are_refused(self):
        self.ingest()
        stored = self.runs / "t1" / "knowledge" / "records.jsonl"
        original = stored.read_bytes()
        stored.write_bytes(original.replace(b"8080", b"9090"))
        with self.assertRaises(flow.FlowError):
            flow.load("t1", runs=self.runs)
        stored.write_bytes(original)
        flow.load("t1", runs=self.runs)
        with self.assertRaises(flow.FlowError):
            self.ingest()

    def test_missing_query_state_is_not_accepted_as_legacy_without_matching_legacy_fingerprint(self):
        self.ingest()
        folder = self.runs / "t1" / "knowledge"
        manifest_path = folder / "manifest.json"
        summary = json.loads(manifest_path.read_text(encoding="utf-8"))
        summary["schema_version"] = 1
        summary.pop("vector_query_state")
        summary["index_fingerprint"] = "0" * 64
        flow._write_json(manifest_path, summary)
        journal_path = folder.parent / "bootstrap.jsonl"
        from raven_core.journal import Journal
        journal = Journal(journal_path, project=summary["project_id"], run_id="t1")
        journal.append("knowledge_ingest_finish", "COMPLETED", revision=summary["revision"],
                       records=summary["records"], manifest_sha256=flow._file_hash(manifest_path),
                       storage=flow.MEMORY_NOTE, memory_gate="BLOCKED", model_calls=0, duration_ns=0)
        with self.assertRaisesRegex(flow.FlowError, "fingerprint"):
            flow.load("t1", runs=self.runs)

    def test_supported_legacy_manifest_rebuilds_query_state_after_integrity_checks(self):
        self.ingest()
        folder = self.runs / "t1" / "knowledge"
        manifest_path = folder / "manifest.json"
        summary = json.loads(manifest_path.read_text(encoding="utf-8"))
        summary["schema_version"] = 1
        summary.pop("vector_query_state")
        index = KnowledgeIndex(
            [json.loads(line) for line in (folder / "records.jsonl").read_text(encoding="utf-8").splitlines()],
            ReadScope(summary["project_id"], summary["workspace"], summary["revision"]),
            build_vectors=False,
        )
        summary["index_fingerprint"] = index.legacy_fingerprint()
        flow._write_json(manifest_path, summary)
        from raven_core.journal import Journal
        journal = Journal(folder.parent / "bootstrap.jsonl", project=summary["project_id"], run_id="t1")
        journal.append("knowledge_ingest_finish", "COMPLETED", revision=summary["revision"],
                       records=summary["records"], manifest_sha256=flow._file_hash(manifest_path),
                       storage=flow.MEMORY_NOTE, memory_gate="BLOCKED", model_calls=0, duration_ns=0)
        _, loaded = flow.load("t1", runs=self.runs)
        self.assertEqual(loaded.legacy_fingerprint(), summary["index_fingerprint"])

    def test_v2_manifest_without_query_state_is_rejected(self):
        self.ingest()
        folder = self.runs / "t1" / "knowledge"
        manifest_path = folder / "manifest.json"
        summary = json.loads(manifest_path.read_text(encoding="utf-8"))
        summary.pop("vector_query_state")
        manifest_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                 encoding="utf-8")
        from raven_core.journal import Journal
        journal = Journal(folder.parent / "bootstrap.jsonl", project=summary["project_id"], run_id="t1")
        journal.append("knowledge_ingest_finish", "COMPLETED", revision=summary["revision"],
                       records=summary["records"], manifest_sha256=flow._file_hash(manifest_path),
                       storage=flow.MEMORY_NOTE, memory_gate="BLOCKED", model_calls=0, duration_ns=0)
        with self.assertRaisesRegex(flow.FlowError, "query weighting state is invalid"):
            flow.load("t1", runs=self.runs)

    def test_coverage_adds_up_at_every_level(self):
        self.ingest()
        coverage = json.loads((self.runs / "t1" / "knowledge" / "coverage.json").read_text(encoding="utf-8"))
        self.assertEqual([o["path"] for o in coverage["."]["omitted"]],
                         [".env", "keys.txt", "logo.png", "node_modules"])
        self.assertEqual(coverage["web"]["items"], {"FILE_CONVERTED": 1})
        below = sum((Counter(coverage[f]["items"]) for f in ("pkg", "docs", "web")), Counter())
        direct = Counter({"FILE_CONVERTED": 1, "FILE_EXCLUDED": 2, "FILE_METADATA_ONLY": 1, "FOLDER_EXCLUDED": 1})
        self.assertEqual(Counter(coverage["."]["items"]), below + direct)

    @unittest.skipIf(ATLAS is None, "Pinned Pseudo Atlas is not checked out")
    def test_import_links_state_their_certainty(self):
        self.write("pkg/other.py", "import rates\nimport json\n")
        self.ingest()
        _, index = flow.load("t1", runs=self.runs)
        files = {p["path"]: p for p in index.packets.values() if p["kind"] == "FILE"}
        target = files["pkg/rates.py"]["logical_id"]
        found = {p: {r["target_logical_id"]: r["status"] for r in files[p]["relations"]} for p in files}
        self.assertEqual(found["pkg/app.py"][target], "OBSERVED")
        self.assertEqual(found["pkg/other.py"], {target: "HYPOTHESIS"})
        self.assertEqual(files["pkg/other.py"]["payload"]["external_imports"], ["json"])

    @unittest.skipIf(ATLAS is None, "Pinned Pseudo Atlas is not checked out")
    def test_multilanguage_ingestion_is_scoped_cited_and_fail_closed(self):
        from raven_knowledge import adapters

        self.write("src/cpp/main.cpp", '  #include "rates.hpp"\n// calibration contract sentinel\nint calibrate() { return RATE; } // inline café marker\n')
        self.write("src/cpp/rates.hpp", "#define RATE 7\n")
        self.write("src/web/app.ts", 'import { voltageCalibration } from "./rates";\nexport { voltageCalibration };\n')
        self.write("src/web/rates.ts", "export const voltageCalibration = 7;\n")
        self.write("src/web/view.tsx", 'import { voltageCalibration } from "./rates";\nexport const Panel = () => <div>{voltageCalibration}</div>;\n// TSX citation marker\n')
        self.write("src/web/ambiguous.ts", 'import { widget } from "./widget";\nexport { widget };\n')
        self.write("src/web/widget.ts", "export const widget = 1;\n")
        self.write("src/web/widget.tsx", "export const widget = <b />;\n")
        self.write("src/web/dynamic.ts", 'const lazy = import("./rates");\nimport value from "external-lib";\n')
        self.write("src/cpp/broken.cpp", '#include "rates.hpp"\nint broken = ;\n')
        self.write("src/cpp/missing.cpp", "int parserMissing = 1;\n")
        self.write("src/cpp/ambiguous.h", "int doNotGuessThisHeader;\n")
        self.write("outside/secret.cpp", "int outOfScope = 1;\n")

        real_parser = adapters.load_tree_sitter()
        def selective_parser(source, path, project, revision, *, raw=None, language):
            if path == "src/cpp/missing.cpp":
                raise ModuleNotFoundError("test-only missing grammar", name="tree_sitter_cpp")
            return real_parser[0](source, path, project, revision, raw=raw, language=language)

        with patch("raven_knowledge.adapters.load_tree_sitter", return_value=(selective_parser, real_parser[1])):
            self.ingest(source_roots=["src"])
        known = flow.Knowledge("t1", runs=self.runs)
        files = {packet["anchor"]: packet for packet in known.index.packets.values() if packet["kind"] == "FILE"}
        self.assertEqual(files["src/cpp/main.cpp"]["adapter"], "pseudo-atlas-cpp")
        self.assertEqual(files["src/web/app.ts"]["adapter"], "pseudo-atlas-typescript")
        self.assertEqual(files["src/web/view.tsx"]["adapter"], "pseudo-atlas-tsx")
        self.assertEqual(adapters.VERSION, "raven-adapters-3")
        self.assertTrue(all(files[path]["extractor_version"] == adapters.VERSION
                            for path in ("src/cpp/main.cpp", "src/web/app.ts", "src/web/view.tsx")))
        self.assertIn("calibrate", files["src/cpp/main.cpp"]["payload"]["search_names"])
        self.assertIn("voltageCalibration", files["src/web/app.ts"]["payload"]["search_names"])
        self.assertIn("Panel", files["src/web/view.tsx"]["payload"]["search_names"])
        self.assertEqual(files["src/cpp/main.cpp"]["source"]["content_sha256"],
                         sha256((self.root / "src/cpp/main.cpp").read_bytes()).hexdigest())
        self.assertEqual(files["src/cpp/broken.cpp"]["payload"]["conversion"], "PARTIAL")
        self.assertIn("PARSE_FAILED_TREE_SITTER", files["src/cpp/broken.cpp"]["payload"]["reasons"])
        self.assertEqual(files["src/cpp/missing.cpp"]["payload"]["conversion"], "PARTIAL")
        self.assertTrue(any(reason.startswith("MISSING_DEPENDENCY_tree_sitter_cpp")
                            for reason in files["src/cpp/missing.cpp"]["payload"]["reasons"]))
        self.assertEqual(files["src/cpp/ambiguous.h"]["payload"]["conversion"], "PARTIAL")
        self.assertIn("NO_STRUCTURAL_CONVERTER_.h", files["src/cpp/ambiguous.h"]["payload"]["reasons"])
        self.assertNotIn("outside/secret.cpp", files)

        by_name = {packet["anchor"]: packet for packet in known.index.packets.values()}
        cpp_target = by_name["src/cpp/rates.hpp"]["logical_id"]
        ts_target = by_name["src/web/rates.ts"]["logical_id"]
        self.assertEqual({r["target_logical_id"]: r["status"] for r in files["src/cpp/main.cpp"]["relations"]},
                         {cpp_target: "OBSERVED"})
        self.assertEqual({r["target_logical_id"]: r["status"] for r in files["src/web/app.ts"]["relations"]},
                         {ts_target: "OBSERVED"})
        self.assertEqual({r["target_logical_id"]: r["status"] for r in files["src/web/view.tsx"]["relations"]},
                         {ts_target: "OBSERVED"})
        self.assertEqual(files["src/web/ambiguous.ts"]["relations"], [])
        self.assertIn("./widget", files["src/web/ambiguous.ts"]["payload"]["external_imports"])
        self.assertIn("./rates", files["src/web/dynamic.ts"]["payload"]["external_imports"])
        self.assertIn("external-lib", files["src/web/dynamic.ts"]["payload"]["external_imports"])

        for path, symbol in (("src/cpp/main.cpp", "calibrate"),
                             ("src/web/app.ts", "voltageCalibration"),
                             ("src/web/view.tsx", "Panel")):
            for route in ("exact", "lexical", "vector"):
                hits = known.index.search(symbol, routes=[route])["hits"]
                self.assertTrue(any(known.index.packets[hit["version_id"]]["source"]["path"] == path
                                    for hit in hits), (path, symbol, route))

        for route, query in (("exact", "src/web/app.ts"), ("lexical", "voltageCalibration")):
            hits = known.index.search(query, routes=[route])["hits"]
            self.assertTrue(any(known.index.packets[hit["version_id"]]["source"]["path"] == "src/web/app.ts"
                                for hit in hits), (route, [known.index.packets[hit["version_id"]]["source"]["path"]
                                                       for hit in hits]))
        comment_hit = next(packet for packet in known.index.packets.values()
                           if packet["kind"] == "BLOCK" and packet["payload"].get("text") == "// calibration contract sentinel")
        inline_comment = next(packet for packet in known.index.packets.values()
                              if packet["kind"] == "BLOCK" and packet["payload"].get("text") == "// inline café marker")
        self.assertEqual((comment_hit["source"]["path"], comment_hit["source"]["start_line"],
                          comment_hit["source"]["end_line"]), ("src/cpp/main.cpp", 2, 2))
        self.assertEqual((inline_comment["source"]["path"], inline_comment["source"]["start_line"],
                          inline_comment["source"]["end_line"]), ("src/cpp/main.cpp", 3, 3))
        result = known.query("calibration contract sentinel", limit=8)
        self.assertTrue(any(hit["source"] and hit["source"]["path"] == "src/cpp/main.cpp"
                            and hit.get("excerpt") == ["// calibration contract sentinel"] for hit in result["hits"]))

    @unittest.skipIf(ATLAS is None, "Pinned Pseudo Atlas is not checked out")
    def test_multilanguage_incremental_refresh_matches_clean_rebuild(self):
        class CountingIncrementalEmbedder:
            semantic=False
            dense=True
            incremental=True
            dimensions=3

            def __init__(self):
                self.documents_embedded=0

            def fit(self,texts):
                self.documents_embedded+=len(texts)
                return [{0:1.0,1:float(len(text)%17),2:0.0} for text in texts]

            def embed(self,text):
                return {0:1.0,1:float(len(text)%17),2:0.0}

            @property
            def model_id(self):
                return "n4-multilanguage-incremental-fixture-test-double-NON_SEMANTIC"

        self.write("src/cpp/main.cpp", '#include "rates.hpp"\n// retainedSpanMarker\nint useRate(){ return RATE; }\n')
        self.write("src/cpp/rates.hpp", "#define RATE 7\n")
        self.write("src/web/app.ts", 'import { rateScalar } from "./rates";\nexport const oldBuildSignal = rateScalar;\n')
        self.write("src/web/rates.ts", "export const rateScalar = 7;\n")
        self.write("src/web/view.tsx", 'import { rateScalar } from "./rates";\nexport const Panel = () => <div>{rateScalar}</div>;\n')
        self.write("src/web/stale.ts", "export const staleMultilangToken = 1;\n")
        self.write("src/web/steady.ts", "// steadySpanMarker\nexport const steady = 1;\n")

        # Exercise the supported end-to-end ingestion path first, then compare
        # deterministic synthetic snapshots at one explicit fixture revision.
        self.ingest(source_roots=["src"])
        summary, ingested = flow.load("t1", runs=self.runs)
        self.assertEqual(summary["revision"], ingested.scope.revision)
        self.assertTrue(any(p["adapter"] == "pseudo-atlas-cpp" for p in ingested.packets.values()))
        self.assertTrue(any(p["adapter"] == "pseudo-atlas-typescript" for p in ingested.packets.values()))
        self.assertTrue(any(p["adapter"] == "pseudo-atlas-tsx" for p in ingested.packets.values()))

        before_files={
            "src/cpp/main.cpp": '#include "rates.hpp"\n// retainedSpanMarker\nint useRate(){ return RATE; }\n',
            "src/cpp/rates.hpp": "#define RATE 7\n",
            "src/web/app.ts": 'import { rateScalar } from "./rates";\nexport const oldBuildSignal = rateScalar;\n',
            "src/web/rates.ts": "export const rateScalar = 7;\n",
            "src/web/view.tsx": 'import { rateScalar } from "./rates";\nexport const Panel = () => <div>{rateScalar}</div>;\n',
            "src/web/stale.ts": "export const staleMultilangToken = 1;\n",
            "src/web/steady.ts": "// steadySpanMarker\nexport const steady = 1;\n",
        }
        after_files={
            "src/cpp/main.cpp": '#include "include/rates.hpp"\n// retainedSpanMarker\nint useRate(){ return RATE + 1; }\n',
            "src/cpp/include/rates.hpp": before_files["src/cpp/rates.hpp"],
            "src/web/app.ts": 'import { rateScalar } from "./lib/rates";\nexport const newBuildSignal = rateScalar;\n',
            "src/web/lib/rates.ts": before_files["src/web/rates.ts"],
            "src/web/view.tsx": before_files["src/web/view.tsx"],
            "src/web/steady.ts": before_files["src/web/steady.ts"],
        }
        fixture_revision="n4-multilanguage-fixture-target-r1"

        def build_snapshot(files):
            folders={"."}
            for path in files:
                folder=flow._parent(path)
                while folder!=".":
                    folders.add(folder)
                    folder=flow._parent(folder)
            inventory={"project_id":"n4-multilanguage-fixture","revision":fixture_revision,
                       "folders":sorted(folders),"items":[]}
            results={}
            for path,text in sorted(files.items()):
                raw=text.encode("utf-8")
                inventory["items"].append({"path":path,"type":"FILE","status":flow.READY,
                    "sha256":sha256(raw).hexdigest(),"size":len(raw),"reason":None})
                results[path]=flow.convert_file(path,raw,project=inventory["project_id"],
                    revision=fixture_revision,atlas=ATLAS)
            coverage=flow._coverage(inventory,results)
            return flow.build_packets(inventory,results,coverage),len(results)

        before,before_conversions=build_snapshot(before_files)
        after,after_conversions=build_snapshot(after_files)
        scope=ReadScope("n4-multilanguage-fixture","local",fixture_revision)
        embedder=CountingIncrementalEmbedder()
        original=KnowledgeIndex(before,scope,embedder=embedder)
        old_by_path={p["path"]:p for p in before if p["kind"]=="FILE"}
        documents_before=embedder.documents_embedded
        refreshed=original.refresh(after)
        candidate_versions=set(refreshed.order)
        original_versions=set(original.order)
        new_versions=candidate_versions-original_versions
        reused_versions=candidate_versions&original_versions
        self.assertEqual(embedder.documents_embedded-documents_before,len(new_versions))
        for version in reused_versions:
            self.assertIs(refreshed.vectors[version],original.vectors[version])

        clean=KnowledgeIndex(after,scope,embedder=CountingIncrementalEmbedder())
        new_by_path={p["path"]:p for p in refreshed.packets.values() if p["kind"]=="FILE"}
        self.assertNotIn("src/cpp/rates.hpp",new_by_path)
        self.assertNotIn("src/web/stale.ts",new_by_path)
        moved=new_by_path["src/cpp/include/rates.hpp"]
        self.assertNotEqual(moved["logical_id"],old_by_path["src/cpp/rates.hpp"]["logical_id"])
        self.assertEqual(moved["source"]["content_sha256"],
                         sha256(after_files["src/cpp/include/rates.hpp"].encode()).hexdigest())
        self.assertEqual(new_by_path["src/cpp/main.cpp"]["logical_id"],
                         old_by_path["src/cpp/main.cpp"]["logical_id"])
        self.assertNotEqual(new_by_path["src/cpp/main.cpp"]["version_id"],
                            old_by_path["src/cpp/main.cpp"]["version_id"])
        self.assertEqual(new_by_path["src/cpp/main.cpp"]["relations"], [{
            "type":"IMPORTS","target_logical_id":moved["logical_id"],"status":"OBSERVED",
            "evidence":[f"src/cpp/main.cpp@{new_by_path['src/cpp/main.cpp']['source']['content_sha256']}"]}])
        self.assertFalse(any(edge["target_logical_id"]==old_by_path["src/cpp/rates.hpp"]["logical_id"]
                             for packet in refreshed.packets.values() for edge in packet["relations"]))
        self.assertEqual(new_by_path["src/web/app.ts"]["relations"][0]["target_logical_id"],
                         new_by_path["src/web/lib/rates.ts"]["logical_id"])
        self.assertEqual(new_by_path["src/web/view.tsx"]["relations"], [])
        self.assertIn("./rates", new_by_path["src/web/view.tsx"]["payload"]["external_imports"])
        self.assertEqual(new_by_path["src/web/view.tsx"]["source"]["content_sha256"],
                         old_by_path["src/web/view.tsx"]["source"]["content_sha256"])
        self.assertNotEqual(new_by_path["src/web/view.tsx"]["version_id"],
                            old_by_path["src/web/view.tsx"]["version_id"])
        self.assertFalse(refreshed.search("staleMultilangToken",routes={"lexical"})["hits"])
        self.assertFalse(refreshed.search("oldBuildSignal",routes={"lexical"})["hits"])
        steady_old=old_by_path["src/web/steady.ts"]
        steady_new=new_by_path["src/web/steady.ts"]
        self.assertEqual(steady_new["version_id"],steady_old["version_id"])
        self.assertIs(refreshed.vectors[steady_new["version_id"]],original.vectors[steady_old["version_id"]])

        def citations(index,hits):
            return [(hit["version_id"],hit["logical_id"],index.packets[hit["version_id"]]["source"],
                     index.packets[hit["version_id"]]["relations"]) for hit in hits]
        for question,routes in (("src/cpp/include/rates.hpp",{"exact"}),
                                ("newBuildSignal",{"lexical"}),
                                ("src/web/view.tsx",{"exact"}),
                                ("rateScalar",{"lexical"}),
                                ("steadySpanMarker",{"lexical"})):
            refreshed_hits=refreshed.search(question,routes=routes)["hits"]
            clean_hits=clean.search(question,routes=routes)["hits"]
            self.assertEqual(citations(refreshed,refreshed_hits),citations(clean,clean_hits))
        steady_hit=next(hit for hit in refreshed.search("steadySpanMarker",routes={"lexical"})["hits"]
                        if refreshed.packets[hit["version_id"]]["kind"]=="BLOCK"
                        and refreshed.packets[hit["version_id"]]["source"]["path"]=="src/web/steady.ts")
        steady_source=refreshed.packets[steady_hit["version_id"]]["source"]
        raw=(self.root/steady_source["path"]).read_bytes()
        self.assertEqual(steady_source["content_sha256"],sha256(raw).hexdigest())
        lines=raw.decode("utf-8").splitlines()
        self.assertEqual(lines[steady_source["start_line"]-1:steady_source["end_line"]],
                         ["// steadySpanMarker"])

        wrong_scope=KnowledgeIndex(after,ReadScope("other-project","local",fixture_revision),build_vectors=False)
        wrong_revision=KnowledgeIndex(after,ReadScope("n4-multilanguage-fixture","local","other-revision"),
                                      build_vectors=False)
        self.assertFalse(wrong_scope.packets)
        self.assertFalse(wrong_revision.packets)
        print(f"N4 fixture metrics: conversions_before={before_conversions} conversions_after={after_conversions} "
              f"records_before={len(original_versions)} records_after={len(candidate_versions)} "
              f"reused_versions={len(reused_versions)} new_version_embeddings={len(new_versions)}")


class PreflightTests(unittest.TestCase):
    ROW = {"question_id": "RAVEN-Q99", "revision": "old", "question": "Is the widget engine compatible?",
           "status": "ANSWERED", "answer": "Yes", "line": 1}

    def run_check(self, result):
        order = []

        def check(consulted):
            order.append([q["question_id"] for q in consulted])
            return result
        report = preflight("widget", revision="new", topics=["widget"], checks={"works": check}, questions=[self.ROW])
        self.assertEqual(order, [["RAVEN-Q99"]])
        return report

    def test_fresh_evidence_passes_and_old_answer_is_marked_stale(self):
        report = self.run_check({"outcome": "PASS", "revision": "new", "evidence": "probe returned 4"})
        self.assertEqual(report["status"], "READY")
        self.assertTrue(report["consulted_first"][0]["stale"])

    def test_old_or_borrowed_evidence_blocks(self):
        for result, detail in (({"revision": "old", "evidence": "probe returned 4"}, "STALE_EVIDENCE"),
                               ({"revision": "new", "evidence": "see RAVEN-Q99"}, "NO_INDEPENDENT_EVIDENCE"),
                               ({"revision": "new", "evidence": None}, "NO_INDEPENDENT_EVIDENCE")):
            report = self.run_check({"outcome": "PASS", **result})
            self.assertEqual((report["status"], report["checks"][0]["detail"]), ("BLOCKED", detail))

    def test_canonical_question_tables_are_readable(self):
        rows = {r["question_id"]: r for r in prior_answers(QUESTIONS.read_text(encoding="utf-8"))}
        self.assertEqual(rows["G2-Q4"]["status"], "UNKNOWN")
        self.assertIn("RAVEN-Q10", rows)


class HarnessBoundaryTests(Project):
    def test_onboarding_keeps_development_evidence_out_of_project_memory(self):
        allowed_marker = "SYNTHETIC_AUTHORIZED_PROJECT_FACT_731"
        development_marker = "SYNTHETIC_EXTERNAL_DEVELOPER_NOTE_942"
        self.write("pkg/approved.md", f"Acceptance evidence: {allowed_marker}.\n")
        self.write(".raven/evidence/developer-note.json",
                   json.dumps({"synthetic_note": development_marker}))

        harness_log = self.base / "external-harness" / "conversation.json"
        harness_log.parent.mkdir(parents=True)
        harness_log.write_text(json.dumps({"synthetic_note": development_marker}), encoding="utf-8")
        config_path = self.root / ".raven" / "project.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(manifest(project_id="disposable-host", source_roots=["pkg"])),
                               encoding="utf-8")
        prior_questions = QUESTIONS.read_bytes()

        approved_manifest = load_manifest(config_path)
        result = flow.ingest(approved_manifest, self.root, run_id="harness-boundary", runs=self.runs)
        self.assertEqual(approved_manifest["activation"], "OWNER_REQUEST_ONLY")
        self.assertEqual(result["preflight"]["memory"], "BLOCKED")
        self.assertFalse((self.root / ".raven" / "state" / "memory").exists())
        self.assertNotIn(self.root, self.runs.parents)

        inventory = json.loads((self.runs / "harness-boundary" / "knowledge" / "inventory.json")
                               .read_text(encoding="utf-8"))
        raven_folder = next(item for item in inventory["items"]
                            if item["path"] == ".raven" and item["type"] == "FOLDER")
        self.assertEqual(raven_folder["reason"], "OUTSIDE_SOURCE_ROOTS")
        records = (self.runs / "harness-boundary" / "knowledge" / "records.jsonl").read_text(encoding="utf-8")
        self.assertNotIn(development_marker, records)

        knowledge = flow.Knowledge("harness-boundary", runs=self.runs)
        self.assertEqual(knowledge.query(allowed_marker)["status"], "EVIDENCE_FOUND")
        self.assertEqual(knowledge.query(development_marker)["status"], "UNKNOWN")
        self.assertTrue(harness_log.is_file())
        self.assertEqual(QUESTIONS.read_bytes(), prior_questions)


if __name__ == "__main__":
    unittest.main()
