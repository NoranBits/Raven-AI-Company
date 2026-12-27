"""Focused verified Python/C++ i32-add exporter and reference-interpreter tests."""
from __future__ import annotations

import hashlib
import unittest

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_i32_add_semantics, export_cpp_semantics
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.reference_interpreter import ReferenceExecutionError, interpret_semantic_ir
from raven_knowledge.semantic_ir import (I32_ADD_SCHEMA_VERSION, cpp_packet_to_semantic_ir,
                                         make_i32_add_packet, verify_semantic_ir)


ATLAS = load_atlas()
TREE_SITTER = load_tree_sitter()
if ATLAS is None or TREE_SITTER is None:
    raise RuntimeError("The pinned Pseudo Atlas Python/C++ parsers are required")
PY_CONVERT, _ = ATLAS
CPP_CONVERT, _ = TREE_SITTER


def export_python(source: bytes):
    record = PY_CONVERT(source.decode(), "src/add.py", "i32-add-test", "fixture-r1", raw=source)
    return export_python_semantics(record, source)


def cpp_source(left: str, right: str, *, left_type="std::int32_t", right_type="std::int32_t") -> bytes:
    return ("#include <iostream>\n#include <cstdint>\nint main() { std::cout << ("
            f"static_cast<{left_type}>({left}) + static_cast<{right_type}>({right})"
            ") << std::endl; return 0; }\n").encode()


def export_cpp(source: bytes):
    record = CPP_CONVERT(source.decode(), "src/add.cpp", "i32-add-test", "fixture-r1",
                         raw=source, language="cpp")
    return export_cpp_i32_add_semantics(record, source)


class I32AddSemanticTests(unittest.TestCase):
    def test_varied_signed_i32_add_is_typed_and_interpreted(self):
        cases = ((-7, 4, -3), (0, 0, 0), (-1, 1, 0),
                 (-(2 ** 31), 1, -(2 ** 31) + 1), (2 ** 31 - 1, 0, 2 ** 31 - 1))
        for left, right, expected in cases:
            with self.subTest(left=left, right=right):
                result = make_i32_add_packet(left, right)
                self.assertEqual(result["schema_version"], I32_ADD_SCHEMA_VERSION)
                self.assertEqual(result["operations"][0]["operand"], {
                    "type": "signed-i32-literals", "left": left, "right": right})
                interpreted = interpret_semantic_ir(result)
                self.assertEqual(interpreted.stdout, f"{expected}\n".encode("ascii"))
                self.assertEqual(interpret_semantic_ir(result, newline_mode="CRLF").stdout,
                                 f"{expected}\r\n".encode("ascii"))
                self.assertEqual(interpreted.process_exit_status, 0)
                self.assertEqual(interpreted.stderr, b"")
                self.assertEqual([event.kind for event in interpreted.events], [
                    "integer_add", "stdout_append_decimal", "stdout_newline", "stdout_flush", "process_exit"])

    def test_python_and_cpp_real_exporters_emit_same_v2_operation(self):
        py_source = b"print(-7 + 4, flush=True)\n"
        cpp_bytes = cpp_source("-7", "4")
        py = export_python(py_source)
        cpp = export_cpp(cpp_bytes)
        for result in (py, cpp):
            packet = result["blind_input"]
            self.assertEqual(packet["status"], "READY")
            self.assertEqual(packet["schema_version"], 2)
            self.assertEqual(packet["operations"][0]["operation"], "integer.add_i32")
            self.assertEqual(interpret_semantic_ir(packet).stdout, b"-3\n")
            self.assertEqual(result["source_evidence"]["source_sha256"],
                             hashlib.sha256(py_source if result is py else cpp_bytes).hexdigest())
        self.assertEqual(py["blind_input"]["operations"][0]["operand"],
                         cpp["blind_input"]["operations"][0]["operand"])

    def test_overflow_out_of_range_suffix_and_type_ambiguity_stay_unknown(self):
        py_overflow = export_python(b"print(2147483647 + 1, flush=True)\n")["blind_input"]
        self.assertEqual(py_overflow["status"], "PARTIAL")
        self.assertEqual(py_overflow["unknowns"][0]["reason"], "INTEGER_ADD_RESULT_OVERFLOW")
        py_bool = export_python(b"print(True + 1, flush=True)\n")["blind_input"]
        self.assertEqual(py_bool["unknowns"][0]["reason"], "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS")
        for source, reason in (
                (cpp_source("2147483647", "1"), "INTEGER_ADD_RESULT_OVERFLOW"),
                (cpp_source("2147483648", "0"), "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE"),
                (cpp_source("2L", "1"), "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"),
                (cpp_source("9" * 5000, "1"), "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE"),
                (cpp_source("2", "1", right_type="std::uint32_t"),
                 "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS")):
            with self.subTest(source=source):
                partial = export_cpp(source)["blind_input"]
                self.assertEqual(partial["status"], "PARTIAL")
                self.assertEqual(partial["unknowns"][0]["reason"], reason)
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(partial)

    def test_tampered_typed_operations_and_source_binding_fail_closed(self):
        base = make_i32_add_packet(2, 3)
        mutations = []
        wrong_type = {**base, "operations": [dict(op) for op in base["operations"]]}
        wrong_type["operations"][0] = {**wrong_type["operations"][0],
                                        "operand": {"type": "signed-i32-literals", "left": True, "right": 3}}
        mutations.append(wrong_type)
        wrong_effects = {**base, "operations": [dict(op) for op in base["operations"]]}
        wrong_effects["operations"][0] = {**wrong_effects["operations"][0], "effects": ["append_text"]}
        mutations.append(wrong_effects)
        wrong_reference = {**base, "operations": [dict(op) for op in base["operations"]]}
        wrong_reference["operations"][1] = {**wrong_reference["operations"][1],
                                             "operand": {"type": "decimal-i32-result", "result_of": 1}}
        mutations.append(wrong_reference)
        for invalid_reference in (False, 0.0):
            wrong_reference_type = {**base, "operations": [dict(op) for op in base["operations"]]}
            wrong_reference_type["operations"][1] = {
                **wrong_reference_type["operations"][1],
                "operand": {"type": "decimal-i32-result", "result_of": invalid_reference}}
            mutations.append(wrong_reference_type)
        for candidate in mutations:
            with self.assertRaises(ValueError):
                verify_semantic_ir(candidate)
            with self.assertRaises(ReferenceExecutionError):
                interpret_semantic_ir(candidate)

        source = cpp_source("-7", "4")
        record = CPP_CONVERT(source.decode(), "src/add.cpp", "i32-add-test", "fixture-r1",
                             raw=source, language="cpp")
        mismatch = source.replace(b"-7", b"-8", 1)
        rejected = export_cpp_i32_add_semantics(record, mismatch)
        self.assertEqual(rejected["blind_input"]["status"], "PARTIAL")
        self.assertEqual(rejected["blind_input"]["unknowns"][0]["reason"], "SOURCE_HASH_MISMATCH")

    def test_v1_string_ir_and_legacy_cpp_contract_remain_unchanged(self):
        py_source = b'print("previous v1", flush=True)\n'
        py_packet = export_python(py_source)["blind_input"]
        self.assertEqual(py_packet["schema_version"], 1)
        self.assertEqual(interpret_semantic_ir(py_packet).stdout, b"previous v1\n")

        legacy_source = (b'#include <iostream>\nint main() { std::cout << "legacy" '
                         b'<< std::endl; return 0; }\n')
        legacy_record = CPP_CONVERT(legacy_source.decode(), "src/legacy.cpp", "i32-add-test", "fixture-r1",
                                    raw=legacy_source, language="cpp")
        legacy = export_cpp_semantics(legacy_record, legacy_source)["blind_input"]
        self.assertEqual(legacy["status"], "READY")
        self.assertEqual(cpp_packet_to_semantic_ir(legacy)["schema_version"], 1)
        self.assertEqual(interpret_semantic_ir(cpp_packet_to_semantic_ir(legacy)).stdout, b"legacy\n")


if __name__ == "__main__":
    unittest.main()
