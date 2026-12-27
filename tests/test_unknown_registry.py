"""Focused deterministic UNKNOWN registry tests over the pinned parsers."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from raven_knowledge import unknowns


MANIFEST = {
    "schema_version": 1, "project_id": "unknown-fixture", "raven_module_path": ".raven",
    "source_roots": ["src"], "ignore": [], "technology": "auto", "adapter_hints": [],
    "memory_backend": "surrealdb", "capabilities": ["read_source"],
    "budget": {"llm_tokens": None, "model_calls": None}, "activation": "OWNER_REQUEST_ONLY",
}
CPP_PARTIAL = (b"#include <iostream>\nint main() { std::cout << 7 << std::endl; return 0; }\n")
CPP_READY = (b"#include <iostream>\nint main() { std::cout << \"ready\" << std::endl; return 0; }\n")
PY_PARTIAL = b"print(\"unsupported\", flush=False)\n"
PY_READY = b"print(\"ready\", flush=True)\n"


class UnknownRegistryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / ".raven").mkdir()
        (self.root / "src").mkdir()
        (self.root / ".raven" / "project.json").write_text(
            json.dumps(MANIFEST), encoding="utf-8")
        self.output = self.root / ".raven" / "atlas" / "unknowns.jsonl"

    def write(self, name: str, raw: bytes):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        return name

    def collect(self, *paths: str, revision="r1", output=None):
        return unknowns.collect_unknowns(self.root, project="unknown-fixture", workspace="local",
                                         revision=revision, paths=list(paths),
                                         output_path=output or self.output)

    def rows(self):
        if not self.output.exists():
            return []
        return [json.loads(line) for line in self.output.read_text(encoding="utf-8").splitlines()]

    def test_ready_python_and_cpp_sources_are_excluded(self):
        py = self.write("src/ready.py", PY_READY)
        cpp = self.write("src/ready.cpp", CPP_READY)
        result = self.collect(py, cpp)
        self.assertEqual(result["ready_source_count"], 2)
        self.assertEqual(result["occurrence_count"], 0)
        self.assertEqual(self.rows(), [])

    def test_python_local_binding_unknown_keeps_versioned_bound_location_and_lead(self):
        path = self.write("src/unresolved.py", b"value = -11\nprint(other, flush=True)\n")
        result = self.collect(path)
        self.assertEqual(result["occurrence_count"], 1)
        row, = self.rows()
        self.assertEqual(row["reason_code"], "I32_LOCAL_BINDING_READ_UNRESOLVED")
        self.assertEqual(row["ruleset_version"], "python-console-single-i32-binding-v1")
        self.assertEqual(row["origin_tag"], {"kind": "LANGUAGE_CORE", "language": "python"})
        self.assertEqual(row["cause_tag"], {"kind": "UNSUPPORTED_OPERATION"})
        self.assertEqual(row["lead"]["status"], "POINTER_ONLY")
        self.assertTrue(row["occurrences"][0]["location"]["status"] == "VERIFIED")

    def test_cpp_local_binding_unknown_is_captured_without_duplicating_ready_binding(self):
        ready = self.write("src/ready_binding.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { const std::int32_t meter = -23; std::cout << meter << std::endl; return 0; }\n"))
        suspicious = self.write("src/extra_binding.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b'int main() { const std::int32_t meter = -23, extra = '
            b'(std::cout << "extra", 0); std::cout << meter << std::endl; return 0; }\n'))
        result = self.collect(ready, suspicious)
        self.assertEqual(result["ready_source_count"], 1)
        self.assertEqual(result["occurrence_count"], 1)
        row, = self.rows()
        self.assertEqual(row["language"], "cpp")
        self.assertEqual(row["reason_code"], "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED")
        self.assertEqual(row["ruleset_version"], "cpp-cstdint-single-local-binding-v1")
        self.assertEqual(row["origin_tag"], {"kind": "LANGUAGE_CORE", "language": "cpp"})
        self.assertEqual(row["cause_tag"], {"kind": "UNSUPPORTED_OPERATION"})
        self.assertEqual(row["lead"]["status"], "POINTER_ONLY")
        self.assertEqual(row["occurrences"][0]["path"], suspicious)
        self.assertEqual(row["occurrences"][0]["record_binding_status"], "VERIFIED")
        self.assertEqual(row["occurrences"][0]["location"]["status"], "VERIFIED")

    def test_cpp_i32_add_ready_and_unknown_use_shared_dispatch_once(self):
        ready = self.write("src/add.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { std::cout << (static_cast<std::int32_t>(-11) + "
            b"static_cast<std::int32_t>(8)) << std::endl; return 0; }\n"))
        overflow = self.write("src/overflow.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { std::cout << (static_cast<std::int32_t>(2147483647) + "
            b"static_cast<std::int32_t>(1)) << std::endl; return 0; }\n"))
        result = self.collect(ready, overflow)
        self.assertEqual(result["ready_source_count"], 1)
        self.assertEqual(result["occurrence_count"], 1)
        row, = self.rows()
        self.assertEqual(row["reason_code"], "INTEGER_ADD_RESULT_OVERFLOW")
        self.assertEqual(row["ruleset_version"], "cpp-cstdint-i32-add-v1")
        self.assertEqual(row["origin_tag"], {"kind": "LANGUAGE_CORE", "language": "cpp"})
        self.assertEqual(row["cause_tag"], {"kind": "UNSUPPORTED_OPERATION"})
        self.assertEqual(row["lead"]["status"], "POINTER_ONLY")
        self.assertEqual(row["occurrences"][0]["path"], overflow)
        self.assertEqual(row["occurrences"][0]["location"]["status"], "VERIFIED")
        self.assertEqual(row["ruleset_version"], "cpp-cstdint-i32-add-v1")
        self.assertNotIn("2147483647", self.output.read_text(encoding="utf-8"))

    def test_cpp_i32_pointer_reference_and_qualified_casts_are_unknown_once(self):
        paths = []
        for label, cast_type in (("pointer", "std::int32_t*"),
                                 ("reference", "std::int32_t&"),
                                 ("const", "const std::int32_t")):
            source = ("#include <iostream>\n#include <cstdint>\n"
                      f"int main() {{ std::cout << (static_cast<{cast_type}>(1) + "
                      f"static_cast<{cast_type}>(2)) << std::endl; return 0; }}\n").encode()
            paths.append(self.write(f"src/{label}.cpp", source))
        result = self.collect(*paths)
        self.assertEqual(result["ready_source_count"], 0)
        self.assertEqual(result["occurrence_count"], 3)
        [row] = self.rows()
        self.assertEqual(row["reason_code"], "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS")
        self.assertEqual(row["ruleset_version"], "cpp-cstdint-i32-add-v1")
        self.assertEqual(len(row["occurrences"]), 3)
        self.assertEqual({item["path"] for item in row["occurrences"]}, set(paths))
        self.assertTrue(all(item["record_binding_status"] == "VERIFIED"
                            and item["location"]["status"] == "VERIFIED"
                            for item in row["occurrences"]))

    def test_composed_binding_add_ready_and_overflow_are_collected_once(self):
        py_ready = self.write("src/composed.py", b"meter = -13\nprint(meter + 5, flush=True)\n")
        cpp_ready = self.write("src/composed.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { const std::int32_t meter = -13; "
            b"std::cout << (meter + static_cast<std::int32_t>(5)) << std::endl; return 0; }\n"))
        ready = self.collect(py_ready, cpp_ready)
        self.assertEqual(ready["ready_source_count"], 2)
        self.assertEqual(ready["occurrence_count"], 0)
        py_overflow = self.write("src/composed_overflow.py",
                                 b"meter = 2147483647\nprint(meter + 1, flush=True)\n")
        cpp_overflow = self.write("src/composed_overflow.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { const std::int32_t meter = 2147483647; "
            b"std::cout << (meter + static_cast<std::int32_t>(1)) << std::endl; return 0; }\n"))
        overflow = self.collect(py_overflow, cpp_overflow)
        self.assertEqual(overflow["occurrence_count"], 2)
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        by_language = {row["language"]: row for row in rows}
        self.assertEqual(set(by_language), {"python", "cpp"})
        expected_rulesets = {"python": "python-console-i32-binding-plus-literal-v1",
                             "cpp": "cpp-cstdint-binding-plus-literal-v1"}
        for language, row in by_language.items():
            self.assertEqual(row["reason_code"], "I32_BINDING_ADD_RESULT_OVERFLOW")
            self.assertEqual(row["ruleset_version"], expected_rulesets[language])
            self.assertEqual(len(row["occurrences"]), 1)
            self.assertEqual(row["occurrences"][0]["location"]["status"], "VERIFIED")

    def test_condition_unknowns_keep_bound_locations_and_versioned_rulesets(self):
        python = self.write("src/condition.py", (
            b"meter = 7\nif meter < 3:\n    print(41, flush=True)\n"
            b"else:\n    print(17, flush=True)\n"))
        cpp = self.write("src/condition.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { const std::int32_t meter = 7; "
            b"if (meter < static_cast<std::int32_t>(3)) { "
            b"std::cout << static_cast<std::int32_t>(41) << std::endl; } "
            b"else { std::cout << static_cast<std::int32_t>(17) << std::endl; } return 0; }\n"))
        result = self.collect(python, cpp)
        self.assertEqual(result["occurrence_count"], 2)
        rows = {row["language"]: row for row in self.rows()}
        self.assertEqual(set(rows), {"python", "cpp"})
        for language, ruleset in (("python", "python-console-i32-gt-if-else-v1"),
                                  ("cpp", "cpp-cstdint-gt-if-else-v1")):
            self.assertEqual(rows[language]["reason_code"], "I32_CONDITION_OPERATOR_UNSUPPORTED")
            self.assertEqual(rows[language]["ruleset_version"], ruleset)
            self.assertEqual(rows[language]["occurrences"][0]["location"]["status"], "VERIFIED")

    def test_counted_loop_ready_and_wrong_step_are_captured_once(self):
        ready_py = self.write("src/loop.py", b"counter = 0\nwhile counter < 3:\n    print(counter, flush=True)\n    counter += 1\n")
        ready_cpp = self.write("src/loop.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { std::int32_t counter = static_cast<std::int32_t>(0); "
            b"while (counter < static_cast<std::int32_t>(3)) { std::cout << counter << std::endl; "
            b"counter += static_cast<std::int32_t>(1); } return 0; }\n"))
        bad_py = self.write("src/bad-loop.py", b"counter = 0\nwhile counter < 3:\n    print(counter, flush=True)\n    counter -= 1\n")
        bad_cpp = self.write("src/bad-loop.cpp", (
            b"#include <iostream>\n#include <cstdint>\n"
            b"int main() { std::int32_t counter = static_cast<std::int32_t>(0); "
            b"while (counter < static_cast<std::int32_t>(3)) { std::cout << counter << std::endl; "
            b"counter -= static_cast<std::int32_t>(1); } return 0; }\n"))
        result = self.collect(ready_py, ready_cpp, bad_py, bad_cpp)
        self.assertEqual(result["ready_source_count"], 2)
        self.assertEqual(result["occurrence_count"], 2)
        rows = self.rows()
        self.assertEqual({row["reason_code"] for row in rows}, {"I32_LOOP_STEP_UNSUPPORTED"})
        self.assertEqual({row["ruleset_version"] for row in rows}, {
            "python-console-i32-counted-while-v1", "cpp-cstdint-counted-while-v1"})
        self.assertTrue(all(row["occurrences"][0]["location"]["status"] == "VERIFIED" for row in rows))

    def test_real_python_and_cpp_unknowns_keep_distinct_bound_spans(self):
        py1 = self.write("src/py_one.py", b"# line marker\n" + PY_PARTIAL)
        py2 = self.write("src/py_two.py", b"\n\n" + PY_PARTIAL)
        cpp = self.write("src/number.cpp", CPP_PARTIAL)
        result = self.collect(py1, py2, cpp)
        self.assertEqual(result["occurrence_count"], 3)
        rows = self.rows()
        self.assertEqual({row["language"] for row in rows}, {"python", "cpp"})
        occurrences = [occurrence for row in rows for occurrence in row["occurrences"]]
        self.assertTrue(all(item["provenance_status"] == "BOUND" for item in occurrences))
        self.assertTrue(all(item["record_binding_status"] == "VERIFIED" for item in occurrences))
        self.assertTrue(all(item["location"]["status"] == "VERIFIED" for item in occurrences))
        for row in rows:
            self.assertEqual(row["origin_tag"], {"kind": "LANGUAGE_CORE", "language": row["language"]})
            self.assertEqual(row["cause_tag"], {"kind": "UNSUPPORTED_OPERATION"})
            self.assertEqual(row["lead"]["status"], "POINTER_ONLY")
            self.assertIs(row["lead"]["authoritative"], False)
        py_locations = [item["location"]["span_utf8_bytes"] for item in occurrences
                        if item["path"].endswith(".py")]
        self.assertEqual(len(set(tuple(span) for span in py_locations)), 2)
        serialized = self.output.read_text(encoding="utf-8")
        self.assertNotIn("unsupported", serialized)
        self.assertNotIn("line marker", serialized)

    def test_cpp_partial_actions_are_never_counted_as_ready_and_forged_evidence_is_ignored(self):
        path = self.write("src/number.cpp", CPP_PARTIAL)
        exporter = unknowns.export_cpp_semantics_dispatch

        def forged(record, raw):
            result = exporter(record, raw)
            result["source_evidence"]["source_map"] = {"forged-node": [1, 0, 1, 1]}
            result["source_evidence"]["version_id"] = "forged-version"
            return result

        with patch.object(unknowns, "export_cpp_semantics_dispatch", forged):
            result = self.collect(path)
        self.assertEqual(result["ready_source_count"], 0)
        row, = self.rows()
        self.assertEqual(row["reason_code"], "EXPORT_BINDING_UNVERIFIED")
        occurrence, = row["occurrences"]
        self.assertEqual(occurrence["provenance_status"], "BYTES_ONLY")
        self.assertEqual(occurrence["record_binding_status"], "UNVERIFIED")
        self.assertIsNone(occurrence["location"])
        self.assertNotIn("forged-node", self.output.read_text(encoding="utf-8"))
        self.assertNotIn("forged-version", self.output.read_text(encoding="utf-8"))

    def test_legacy_cpp_parser_claim_and_partial_actions_are_not_trusted(self):
        path = self.write("src/number.cpp", CPP_PARTIAL)
        exporter = unknowns.export_cpp_semantics_dispatch

        def legacy(record, raw):
            result = exporter(record, raw)
            result["source_evidence"] = {"source_sha256": unknowns.sha256(raw).hexdigest(),
                                         "parser": "forged-parser", "version_id": "forged-version"}
            return result

        with patch.object(unknowns, "export_cpp_semantics_dispatch", legacy):
            result = self.collect(path)
        self.assertEqual(result["ready_source_count"], 0)
        row, = self.rows()
        self.assertEqual(row["reason_code"], "EXPORT_BINDING_UNVERIFIED")
        self.assertEqual(row["origin_tag"], {"kind": "SOURCE_BINDING", "language": "cpp"})
        self.assertEqual(row["cause_tag"], {"kind": "BINDING_UNVERIFIED"})
        self.assertEqual(row["lead"]["status"], "NONE")
        self.assertIsNone(row["parser_version"])
        self.assertNotIn("forged-parser", self.output.read_text(encoding="utf-8"))
        self.assertNotIn("forged-version", self.output.read_text(encoding="utf-8"))

    def test_repeated_collection_is_idempotent_and_output_order_is_stable(self):
        first = self.write("src/z.py", PY_PARTIAL)
        second = self.write("src/a.cpp", CPP_PARTIAL)
        result = self.collect(first, second)
        original = self.output.read_bytes()
        replay = self.collect(second, first)
        self.assertEqual(replay["new_occurrence_count"], 0)
        self.assertEqual(replay["registry_sha256"], result["registry_sha256"])
        self.assertEqual(self.output.read_bytes(), original)

    def test_revision_history_retains_old_occurrence_and_marks_stale(self):
        path = self.write("src/partial.py", PY_PARTIAL)
        self.collect(path, revision="r1")
        self.collect(path, revision="r2")
        row, = self.rows()
        self.assertEqual(row["revision_history"], ["r1", "r2"])
        statuses = {item["revision"]: item["stale_status"] for item in row["occurrences"]}
        self.assertEqual(statuses, {"r1": "STALE", "r2": "CURRENT"})

    def test_out_of_scope_and_malformed_registry_fail_closed(self):
        source = self.write("src/partial.py", PY_PARTIAL)
        with self.assertRaises(unknowns.ScopeError):
            unknowns.collect_unknowns(self.root, project="other", workspace="local", revision="r1",
                                      paths=[source], output_path=self.output)
        with self.assertRaises(unknowns.ScopeError):
            self.collect("../outside.py")
        with self.assertRaises(unknowns.RegistryError):
            self.collect(source, output=self.root.parent / "outside.jsonl")
        with self.assertRaises(unknowns.RegistryError):
            self.collect(source, output=self.root / "src" / "unrelated.jsonl")
        with self.assertRaises(unknowns.RegistryError):
            self.collect(source, output=self.root / ".raven" / "other.jsonl")
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.output.write_text('{"schema_version":1,"schema_version":1}\n', encoding="utf-8")
        before = self.output.read_bytes()
        with self.assertRaises(unknowns.RegistryError):
            self.collect(source)
        self.assertEqual(self.output.read_bytes(), before)

    def test_v1_migration_preserves_group_and_occurrence_ids(self):
        source = self.write("src/partial.py", PY_PARTIAL)
        self.collect(source, revision="r1")
        current, = self.rows()
        occurrence_id = current["occurrences"][0]["occurrence_id"]
        legacy = {key: value for key, value in current.items()
                  if key not in {"classification_version", "origin_tag", "cause_tag", "lead"}}
        legacy["schema_version"] = 1
        legacy["collector_version"] = "raven-atlas-unknowns-v1"
        legacy_bytes = (json.dumps(legacy, sort_keys=True, separators=(",", ":")) + "\n").encode()
        self.output.write_bytes(legacy_bytes)

        replay = self.collect(source, revision="r1")
        migrated, = self.rows()
        self.assertEqual(replay["new_occurrence_count"], 0)
        self.assertEqual(migrated["schema_version"], 2)
        self.assertEqual(migrated["group_id"], current["group_id"])
        self.assertEqual(migrated["occurrences"][0]["occurrence_id"], occurrence_id)
        self.assertEqual(migrated["lead"]["status"], "POINTER_ONLY")

    def test_unavailable_parser_has_closed_tags_and_no_lead(self):
        source = self.write("src/partial.py", PY_PARTIAL)
        with patch.object(unknowns, "load_atlas", return_value=None):
            self.collect(source)
        row, = self.rows()
        self.assertEqual(row["reason_code"], "PARSER_UNAVAILABLE")
        self.assertEqual(row["origin_tag"], {"kind": "PARSER", "language": "python"})
        self.assertEqual(row["cause_tag"], {"kind": "PARSER_UNAVAILABLE"})
        self.assertEqual(row["lead"], {"status": "NONE", "reason": "NO_VERIFIED_RULE_OR_DOCUMENT_POINTER"})

    def test_tampered_origin_cause_or_lead_is_rejected(self):
        source = self.write("src/partial.py", PY_PARTIAL)
        self.collect(source)
        canonical = self.output.read_bytes()
        for field, hostile in (("origin_tag", {"kind": "FRAMEWORK", "language": "python"}),
                               ("cause_tag", {"kind": "SOLUTION_READY"}),
                               ("lead", {"status": "POINTER_ONLY", "kind": "DOC", "ref": "../../secret"})):
            row, = self.rows()
            row[field] = hostile
            self.output.write_text(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n",
                                   encoding="utf-8")
            with self.subTest(field=field), self.assertRaises(unknowns.RegistryError):
                self.collect(source)
            self.output.write_bytes(canonical)


if __name__ == "__main__":
    unittest.main()
