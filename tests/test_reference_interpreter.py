"""Focused tests for the independent, pure semantic IR reference interpreter."""
from __future__ import annotations

from hashlib import sha256
import unittest

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_semantics
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.reference_interpreter import ReferenceExecutionError, interpret_semantic_ir
from raven_knowledge.semantic_ir import cpp_packet_to_semantic_ir


def packet(segments):
    return {"schema": "raven.semantic-ir", "schema_version": 1, "status": "READY",
            "target": {"language": "C++", "standard": "C++20", "program_kind": "standalone-console"},
            "entry": {"process_exit_status": 0},
            "operations": [
                {"operation": "stdout.append_text", "operand": {"type": "ascii-text", "segments": segments},
                 "effects": ["append_text"]},
                {"operation": "stdout.newline_flush", "operand": {"type": "line-terminator", "value": "\n"},
                 "effects": ["append_line_terminator", "flush_stdout"]}],
            "unknowns": []}


class ReferenceInterpreterTests(unittest.TestCase):
    def test_multiple_segments_and_empty_string_have_exact_lf_bytes_and_event_order(self):
        result = interpret_semantic_ir(packet(["Raven ", "probe ", "54!"]), newline_mode="LF")
        self.assertEqual(result.stdout, b"Raven probe 54!\n")
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.process_exit_status, 0)
        self.assertEqual(result.output_encoding, "ascii")
        self.assertEqual(result.newline_mode, "LF")
        self.assertEqual([event.kind for event in result.events], [
            "stdout_append", "stdout_append", "stdout_append", "stdout_newline", "stdout_flush", "process_exit"])
        self.assertEqual(interpret_semantic_ir(packet(["Raven ", "probe ", "54!"])), result)
        empty = interpret_semantic_ir(packet([""]))
        self.assertEqual(empty.stdout, b"\n")
        self.assertEqual(empty.events[0].value, "")

    def test_crlf_environment_matches_saved_frozen_msvc_output(self):
        result = interpret_semantic_ir(packet(["second", " then first"]), newline_mode="CRLF")
        self.assertEqual(result.stdout, b"second then first\r\n")
        self.assertEqual(len(result.stdout), 19)
        self.assertEqual(sha256(result.stdout).hexdigest(),
                         "c3f0cc1cd49ead37bf3749e0006091445e1bd54fed90e4a975f81d779d165259")
        self.assertEqual(sha256(result.stderr).hexdigest(),
                         "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
        self.assertEqual(result.process_exit_status, 0)
        self.assertEqual(result.events[-2].kind, "stdout_flush")
        self.assertIs(result.events[-2].value, True)

    def test_real_python_and_cpp_exporters_normalize_to_same_varied_output(self):
        atlas = load_atlas()
        self.assertIsNotNone(atlas)
        py_convert, _ = atlas
        py_raw = b'print("Raven semantic probe " + "54!", flush=True)\n'
        py_record = py_convert(py_raw.decode(), "src/probe.py", "reference-test", "r1", raw=py_raw)
        py_packet = export_python_semantics(py_record, py_raw)["blind_input"]

        parser = load_tree_sitter()
        self.assertIsNotNone(parser)
        cpp_convert, _ = parser
        cpp_raw = (b'#include <iostream>\nint main() { std::cout << "Raven semantic probe " '
                   b'<< "54!" << std::endl; return 0; }\n')
        cpp_record = cpp_convert(cpp_raw.decode(), "src/probe.cpp", "reference-test", "r1",
                                 raw=cpp_raw, language="cpp")
        cpp_packet = cpp_packet_to_semantic_ir(export_cpp_semantics(cpp_record, cpp_raw)["blind_input"])

        self.assertEqual(interpret_semantic_ir(py_packet).stdout, b"Raven semantic probe 54!\n")
        self.assertEqual(interpret_semantic_ir(cpp_packet).stdout, b"Raven semantic probe 54!\n")

    def test_partial_malformed_and_tampered_packets_fail_before_result(self):
        partial = {"schema": "raven.semantic-ir", "schema_version": 1, "status": "PARTIAL",
                   "target": {"language": "C++", "standard": "C++20", "program_kind": "standalone-console"},
                   "entry": None, "operations": [], "unknowns": [{"reason": "SOURCE_PARSE_FAILED"}]}
        candidates = [partial]
        wrong_order = packet(["x"])
        wrong_order["operations"].reverse()
        candidates.append(wrong_order)
        wrong_effects = packet(["x"])
        wrong_effects["operations"][0]["effects"] = ["flush_stdout"]
        candidates.append(wrong_effects)
        wrong_operand = packet(["x"])
        wrong_operand["operations"][0]["operand"]["type"] = "binary"
        candidates.append(wrong_operand)
        wrong_exit = packet(["x"])
        wrong_exit["entry"]["process_exit_status"] = True
        candidates.append(wrong_exit)
        extra_field = packet(["x"])
        extra_field["guess"] = "run this"
        candidates.append(extra_field)
        for candidate in candidates:
            with self.subTest(candidate=candidate.get("status")):
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)

    def test_environment_rejects_unsupported_encoding_and_newline_modes(self):
        with self.assertRaises(ReferenceExecutionError):
            interpret_semantic_ir(packet(["x"]), output_encoding="utf-8")
        with self.assertRaises(ReferenceExecutionError):
            interpret_semantic_ir(packet(["x"]), newline_mode="NATIVE")

    def test_snapshot_rejects_tuple_keys_cycles_and_unexpected_python_values(self):
        tuple_operations = packet(["x"])
        tuple_operations["operations"] = tuple(tuple_operations["operations"])
        non_string_key = packet(["x"])
        non_string_key[1] = "would be stringified by json.dumps"
        cyclic = packet(["x"])
        cyclic["extra"] = cyclic
        unexpected = packet(["x"])
        unexpected["extra"] = object()
        for candidate in (tuple_operations, non_string_key, cyclic, unexpected):
            with self.subTest(candidate=type(candidate.get("extra"))):
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)


if __name__ == "__main__":
    unittest.main()
