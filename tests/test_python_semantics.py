"""Focused, pinned-AST checks for the first Python-to-shared-IR subset."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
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
        self.assertEqual(result["source_evidence"]["source_binding_status"], "VERIFIED")
        self.assertEqual(result["source_evidence"]["path"], "fixture.py")
        self.assertEqual(result["source_evidence"]["ruleset_version"], "python-console-print-ascii-v1")
        self.assertNotIn("Private source-side note", str(packet))
        self.assertNotIn("fixture.py", str(packet))
        self.assertEqual(packet, verify_semantic_ir(packet))
        canonical_bytes = (json.dumps(packet, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("utf-8")
        self.assertEqual(sha256(canonical_bytes).hexdigest(),
                         "dd5fca7a4271c0b639438e9f8afe371eefb041d6dc56fb251b910f4b76cbccaa")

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

    def test_cpp_normalizer_rejects_untrusted_envelope_and_exit_types(self):
        source = ('#include <iostream>\nint main() { '
                  'std::cout << "ok" << std::endl; return 0; }\n')
        parser = load_tree_sitter()
        convert, _ = parser
        packet = export_cpp_semantics(
            convert(source, "fixture.cpp", "semantic-ir-fixture", "fixture-r1", language="cpp"),
            source)["blind_input"]
        cases = []
        extra_field = deepcopy(packet)
        extra_field["untrusted_source_path"] = "leak.cpp"
        cases.append(extra_field)
        for invalid_version in (True, 1.0):
            changed = deepcopy(packet)
            changed["schema_version"] = invalid_version
            cases.append(changed)
        for invalid_exit in (False, 0.0):
            changed = deepcopy(packet)
            changed["entry_point"]["process_exit_status"] = invalid_exit
            cases.append(changed)
        extra_operation_field = deepcopy(packet)
        extra_operation_field["stdout_sequence"][0]["unexpected"] = "marker"
        cases.append(extra_operation_field)
        for candidate in cases:
            with self.subTest(candidate=candidate):
                with self.assertRaises(ValueError):
                    cpp_packet_to_semantic_ir(candidate)

    def test_unsupported_output_and_uncovered_module_fail_closed(self):
        for source, expected_reason in (
                (b"print(7, flush=True)\n",
                 "OUTPUT_REQUIRES_PRINTABLE_ASCII_STRING_LITERAL_CONCATENATION"),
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

        nul_source = b'print("ok", flush=True)\n\x00'
        nul_record = deepcopy(record)
        nul_record["source_sha256"] = sha256(nul_source).hexdigest()
        nul_failure = export_python_semantics(nul_record, nul_source)["blind_input"]
        self.assertEqual(nul_failure["unknowns"][0]["reason"], "SOURCE_PARSE_FAILED")

        tampered = deepcopy(record)
        tampered["source_map"] = {"UNTRUSTED_SOURCE_MAP_MARKER": [1, 0, 1, 999]}
        tampered["version_id"] = "UNTRUSTED_VERSION_MARKER"
        rejected = export_python_semantics(tampered, valid)
        self.assertEqual(rejected["blind_input"]["unknowns"][0]["reason"], "SOURCE_STRUCTURE_MISMATCH")
        self.assertEqual(rejected["source_evidence"]["source_binding_status"], "UNVERIFIED")
        self.assertNotIn("source_map", rejected["source_evidence"])
        self.assertNotIn("UNTRUSTED_SOURCE_MAP_MARKER", str(rejected["source_evidence"]))
        self.assertNotIn("UNTRUSTED_VERSION_MARKER", str(rejected["source_evidence"]))

    def test_missing_parser_is_explicit_unknown(self):
        source = b'print("ok", flush=True)\n'
        with patch("raven_knowledge.python_semantics.load_atlas", return_value=None):
            packet = export_python_semantics(python_record(source), source)["blind_input"]
        self.assertEqual(packet["status"], "PARTIAL")
        self.assertEqual(packet["unknowns"][0]["reason"], "PINNED_ATLAS_PARSER_UNAVAILABLE")

    def test_python_encoding_cookie_is_checked_with_bom_support_and_non_utf8_refusal(self):
        bom_source = b'\xef\xbb\xbfprint("ok", flush=True)\n'
        bom_record = CONVERT_PYTHON(bom_source.decode("utf-8-sig"), "fixture.py",
                                    "semantic-ir-fixture", "fixture-r1", raw=bom_source)
        bom_result = export_python_semantics(bom_record, bom_source)
        packet = bom_result["blind_input"]
        self.assertEqual(packet["status"], "READY")
        self.assertEqual(bom_result["source_evidence"]["source_encoding"], "utf-8-sig")
        self.assertEqual(bom_result["source_evidence"]["source_map_coordinate_basis"],
                         "UTF-8 byte columns in original bytes")

        latin_cookie = b"# coding: latin-1\nprint(\"ok\", flush=True)\n"
        latin_record = python_record(latin_cookie)
        rejected = export_python_semantics(latin_record, latin_cookie)
        self.assertEqual(rejected["blind_input"]["unknowns"][0]["reason"], "SOURCE_ENCODING_UNSUPPORTED")
        self.assertNotIn("path", rejected["source_evidence"])

        malformed_encoding = b"# coding: not-a-real-codec\nprint(\"ok\", flush=True)\n"
        invalid_record = python_record(malformed_encoding)
        invalid = export_python_semantics(invalid_record, malformed_encoding)
        self.assertEqual(invalid["blind_input"]["unknowns"][0]["reason"], "SOURCE_ENCODING_INVALID")

    def test_control_and_nul_values_are_unknown_with_verified_node_spans(self):
        for literal in (b'"\\x00"', b'"\\x1b"', b'"\\t"'):
            with self.subTest(literal=literal):
                source = b"print(" + literal + b", flush=True)\n"
                result = export_python_semantics(python_record(source), source)
                self.assertEqual(result["blind_input"]["status"], "PARTIAL")
                self.assertEqual(result["blind_input"]["unknowns"][0]["reason"],
                                 "OUTPUT_REQUIRES_PRINTABLE_ASCII_STRING_LITERAL_CONCATENATION")
                location = result["source_evidence"]["unsupported"]["source_location"]
                self.assertEqual(location["status"], "VERIFIED")
                self.assertEqual(location["syntax"], "Constant")
                self.assertTrue(location["span_utf8_bytes"])
                self.assertEqual(result["source_evidence"]["project"], "semantic-ir-fixture")
                self.assertEqual(result["source_evidence"]["path"], "fixture.py")
                self.assertEqual(result["source_evidence"]["revision"], "fixture-r1")
                self.assertEqual(result["source_evidence"]["source_map"][location["node_id"]],
                                 location["span_utf8_bytes"])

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
        control = deepcopy(packet)
        control["operations"][0]["operand"]["segments"] = ["bad\x00text"]
        cases.append(control)
        unknown_field = deepcopy(packet)
        unknown_field["source_path"] = "leak.py"
        cases.append(unknown_field)
        for invalid_exit in (True, 0.0):
            wrong_exit = deepcopy(packet)
            wrong_exit["entry"]["process_exit_status"] = invalid_exit
            cases.append(wrong_exit)
        for candidate in cases:
            with self.subTest(candidate=candidate):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)

        partial = deepcopy(export_python_semantics(python_record(source), source)["blind_input"])
        partial["status"] = "PARTIAL"
        partial["entry"] = None
        partial["operations"] = []
        partial["unknowns"] = [{"reason": "UNTRUSTED_REASON_MARKER"}]
        with self.assertRaises(ValueError):
            verify_semantic_ir(partial)


if __name__ == "__main__":
    unittest.main()
