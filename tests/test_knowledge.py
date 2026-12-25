"""Ingest behavior on a small project written to a temporary folder."""
from collections import Counter
import json
import os
from pathlib import Path
import tempfile
import unittest

from raven_core.records import verify_packet
from raven_knowledge import flow
from raven_knowledge.adapters import convert_file, load_atlas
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

    def test_coverage_adds_up_at_every_level(self):
        self.ingest()
        coverage = json.loads((self.runs / "t1" / "knowledge" / "coverage.json").read_text(encoding="utf-8"))
        self.assertEqual([o["path"] for o in coverage["."]["omitted"]],
                         [".env", "keys.txt", "logo.png", "node_modules"])
        self.assertEqual(coverage["web"]["partial"][0]["reasons"], ["NO_STRUCTURAL_CONVERTER_.ts"])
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
