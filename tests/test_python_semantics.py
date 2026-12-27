"""Focused, pinned-AST checks for the first Python-to-shared-IR subset."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import unittest
from unittest.mock import patch

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_semantics
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.semantic_ir import cpp_packet_to_semantic_ir, verify_semantic_ir


ATLAS = load_atlas()
if ATLAS is None:
    raise RuntimeError("The pinned Pseudo Atlas Python parser is required")
CONVERT_PYTHON, _ = ATLAS


def python_record(source: bytes):
    return CONVERT_PYTHON(source.decode("utf-8"), "fixture.py", "semantic-ir-fixture", "fixture-r1", raw=source)


class PythonSemanticExportTests(unittest.TestCase):
    def test_pinned_ast_exports_complete_shared_output_contract(self):
        source = (b"# Private source-side note\n"
                  b"print(\"second\" + \" then first\", flush=True)\n")
        result = export_python_semantics(python_record(source), source)
        packet = result["blind_input"]
        self.assertEqual(packet["status"], "READY")
        self.assertEqual(packet["operations"], [
            {"operation": "stdout.append_text",
             "operand": {"type": "ascii-text", "segments": ["second", " then first"]},
             "effects": ["append_text"]},
            {"operation": "stdout.newline_flush",
             "operand": {"type": "line-terminator", "value": "\n"},
             "effects": ["append_line_terminator", "flush_stdout"]},
        ])
        self.assertEqual(result["source_evidence"]["comments"][0]["raw"], "# Private source-side note")
        self.assertNotIn("Private source-side note", str(packet))
        self.assertNotIn("fixture.py", str(packet))
        self.assertEqual(packet, verify_semantic_ir(packet))

    def test_existing_cpp_export_normalizes_to_identical_shared_ir(self):
        source = ('#include <iostream>\n// source-only note\n'
                  'int main() { std::cout << "second" << " then first" << std::endl; return 0; }\n')
        parser = load_tree_sitter()
        self.assertIsNotNone(parser)
        convert, _ = parser
        record = convert(source, "fixture.cpp", "semantic-ir-fixture", "fixture-r1", language="cpp")
        cpp_packet = export_cpp_semantics(record, source)["blind_input"]
        cpp_ir = cpp_packet_to_semantic_ir(cpp_packet)
        py_source = b'print("second" + " then first", flush=True)\n'
        python_ir = export_python_semantics(python_record(py_source), py_source)["blind_input"]
        self.assertEqual(cpp_ir, python_ir)

    def test_unsupported_output_and_uncovered_module_fail_closed(self):
        for source, expected_reason in (
                (b"print(7, flush=True)\n", "OUTPUT_REQUIRES_ASCII_STRING_LITERAL_CONCATENATION"),
                (b'print("ok", flush=True)\npass\n', "MODULE_MUST_CONTAIN_ONE_OUTPUT_EXPRESSION"),
                (b'print("ok")\n', "OUTPUT_MUST_BE_ONE_BUILTIN_PRINT_WITH_FLUSH_TRUE")):
            with self.subTest(source=source):
                packet = export_python_semantics(python_record(source), source)["blind_input"]
                self.assertEqual(packet["status"], "PARTIAL")
                self.assertEqual(packet["operations"], [])
                self.assertEqual(packet["unknowns"][0]["reason"], expected_reason)
                self.assertEqual(verify_semantic_ir(packet), packet)

    def test_malformed_source_record_and_changed_bytes_are_unknown(self):
        valid = b'print("ok", flush=True)\n'
        record = python_record(valid)
        changed = valid.replace(b"ok", b"no")
        mismatch = export_python_semantics(record, changed)["blind_input"]
        self.assertEqual(mismatch["unknowns"][0]["reason"], "SOURCE_HASH_MISMATCH")

        malformed = b'print("unfinished, flush=True)\n'
        malformed_record = deepcopy(record)
        malformed_record["source_sha256"] = sha256(malformed).hexdigest()
        parse_failure = export_python_semantics(malformed_record, malformed)["blind_input"]
        self.assertEqual(parse_failure["unknowns"][0]["reason"], "SOURCE_PARSE_FAILED")

        tampered = deepcopy(record)
        tampered["source_map"] = {}
        structure_mismatch = export_python_semantics(tampered, valid)["blind_input"]
        self.assertEqual(structure_mismatch["unknowns"][0]["reason"], "SOURCE_STRUCTURE_MISMATCH")

    def test_missing_parser_is_explicit_unknown(self):
        source = b'print("ok", flush=True)\n'
        with patch("raven_knowledge.python_semantics.load_atlas", return_value=None):
            packet = export_python_semantics(python_record(source), source)["blind_input"]
        self.assertEqual(packet["status"], "PARTIAL")
        self.assertEqual(packet["unknowns"][0]["reason"], "PINNED_ATLAS_PARSER_UNAVAILABLE")

    def test_semantic_ir_rejects_bad_types_order_effects_and_unknown_fields(self):
        source = b'print("ordered", flush=True)\n'
        packet = export_python_semantics(python_record(source), source)["blind_input"]
        cases = []
        bad_type = deepcopy(packet)
        bad_type["operations"][0]["operand"]["type"] = "integer"
        cases.append(bad_type)
        bad_order = deepcopy(packet)
        bad_order["operations"].reverse()
        cases.append(bad_order)
        bad_effect = deepcopy(packet)
        bad_effect["operations"][1]["effects"].remove("flush_stdout")
        cases.append(bad_effect)
        unknown_field = deepcopy(packet)
        unknown_field["source_path"] = "leak.py"
        cases.append(unknown_field)
        for candidate in cases:
            with self.subTest(candidate=candidate):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)


if __name__ == "__main__":
    unittest.main()
