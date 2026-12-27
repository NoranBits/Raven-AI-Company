"""One typed immutable i32 local binding across the pinned Python/C++ parsers."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import unittest

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_i32_local_binding_semantics
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.reference_interpreter import ReferenceExecutionError, interpret_semantic_ir
from raven_knowledge.semantic_ir import (I32_BINDING_ADD_SCHEMA_VERSION,
                                         I32_LOCAL_BINDING_SCHEMA_VERSION,
                                         make_i32_binding_add_packet, verify_semantic_ir)


ATLAS = load_atlas()
TREE_SITTER = load_tree_sitter()
if ATLAS is None or TREE_SITTER is None:
    raise RuntimeError("The pinned Pseudo Atlas Python/C++ parsers are required")
PY_CONVERT, _ = ATLAS
CPP_CONVERT, _ = TREE_SITTER


def export_python(source: bytes):
    record = PY_CONVERT(source.decode("utf-8"), "src/binding.py", "i32-binding-test", "fixture-r1", raw=source)
    return export_python_semantics(record, source)


def export_cpp(source: bytes):
    record = CPP_CONVERT(source.decode("utf-8"), "src/binding.cpp", "i32-binding-test", "fixture-r1",
                         raw=source, language="cpp")
    return export_cpp_i32_local_binding_semantics(record, source)


def cpp_source(value: str = "-11", *, name: str = "value", type_name: str = "std::int32_t",
               prefix: str = "", suffix: str = "") -> bytes:
    return ("#include <iostream>\n#include <cstdint>\nint main() { " + prefix
            + f"const {type_name} {name} = {value}; std::cout << {name} << std::endl; "
            + suffix + "return 0; }\n").encode("utf-8")


class I32LocalBindingTests(unittest.TestCase):
    def test_python_and_cpp_compose_binding_read_add_and_output(self):
        py_source = b"meter = -13\nprint(meter + 5, flush=True)\n"
        py_record = PY_CONVERT(py_source.decode(), "src/binding.py", "i32-binding-test", "fixture-r1",
                               raw=py_source)
        python = export_python_semantics(py_record, py_source)
        cpp_source_bytes = (b"#include <iostream>\n#include <cstdint>\n"
                            b"int main() { const std::int32_t meter = -13; "
                            b"std::cout << (meter + static_cast<std::int32_t>(5)) << std::endl; return 0; }\n")
        cpp = export_cpp(cpp_source_bytes)
        for result, scope in ((python, "module"), (cpp, "entry-block")):
            packet = result["blind_input"]
            self.assertEqual(packet["status"], "READY")
            self.assertEqual(packet["schema_version"], I32_BINDING_ADD_SCHEMA_VERSION)
            self.assertEqual([op["operation"] for op in packet["operations"]], [
                "local.bind_i32_literal", "local.read_i32", "integer.add_i32",
                "stdout.append_decimal", "stdout.newline_flush"])
            self.assertEqual(packet["operations"][0]["operand"]["scope"], scope)
            self.assertEqual(packet["operations"][2]["operand"], {
                "type": "signed-i32-read-plus-literal", "read_result_of": 1, "literal": 5})
            self.assertEqual(packet["operations"][3]["operand"]["result_of"], 2)
            interpreted = interpret_semantic_ir(packet)
            self.assertEqual(interpreted.stdout, b"-8\n")
            self.assertEqual([event.kind for event in interpreted.events], [
                "local_bind", "local_read", "integer_add", "stdout_append_decimal",
                "stdout_newline", "stdout_flush", "process_exit"])

    def test_composed_binding_add_rejects_bad_dependencies_and_overflow(self):
        packet = make_i32_binding_add_packet(-13, 5, name="meter", scope="module")
        for path, replacement in (((2, "operand", "read_result_of"), False),
                                  ((2, "operand", "read_result_of"), 1.0),
                                  ((3, "operand", "result_of"), 1),
                                  ((3, "operand", "result_of"), 2.0),
                                  ((3, "operand", "result_of"), False),
                                  ((1, "operand", "binding_id"), 2)):
            candidate = deepcopy(packet)
            target = candidate["operations"][path[0]][path[1]]
            target[path[2]] = replacement
            with self.subTest(path=path, replacement=replacement):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)
        overflow_source = b"meter = 2147483647\nprint(meter + 1, flush=True)\n"
        overflow = export_python(overflow_source)
        self.assertEqual(overflow["blind_input"]["schema_version"], I32_BINDING_ADD_SCHEMA_VERSION)
        self.assertEqual(overflow["blind_input"]["status"], "PARTIAL")
        self.assertEqual(overflow["blind_input"]["unknowns"][0]["reason"],
                         "I32_BINDING_ADD_RESULT_OVERFLOW")
        self.assertEqual(overflow["source_evidence"]["unsupported"]["source_location"]["status"],
                         "VERIFIED")

    def test_python_and_cpp_keep_one_typed_binding_and_exact_read_dependency(self):
        python = export_python(b"value = -11\nprint(value, flush=True)\n")
        cpp = export_cpp(cpp_source())
        # v3's frozen C++ packet predates the explicit entry-block v4/v5 scope.
        for result, scope in ((python, "module"), (cpp, "module")):
            packet = result["blind_input"]
            self.assertEqual(packet["status"], "READY")
            self.assertEqual(packet["schema_version"], I32_LOCAL_BINDING_SCHEMA_VERSION)
            self.assertEqual(packet["operations"][0]["operation"], "local.bind_i32_literal")
            self.assertEqual(packet["operations"][0]["operand"], {
                "binding_id": 0, "name": "value", "scope": scope, "type": "signed-i32", "value": -11})
            self.assertEqual(packet["operations"][1], {
                "operation": "local.read_i32",
                "operand": {"binding_id": 0, "name": "value", "scope": scope, "type": "signed-i32"},
                "effects": ["read_bound_i32"]})
            self.assertEqual(packet["operations"][2]["operand"]["result_of"], 1)
            self.assertEqual(interpret_semantic_ir(packet).stdout, b"-11\n")
            self.assertEqual(interpret_semantic_ir(packet, newline_mode="CRLF").stdout, b"-11\r\n")
            if result is python:
                self.assertEqual(result["source_evidence"]["source_binding_status"], "VERIFIED")
            else:
                self.assertEqual(result["source_evidence"]["source_sha256"], sha256(cpp_source()).hexdigest())
                self.assertTrue(result["source_evidence"]["source_map"])

    def test_composed_checked_add_boundaries_and_unsupported_expression_stay_unknown(self):
        for value, literal, expected in ((-2147483648, 0, b"-2147483648\n"),
                                         (-13, 5, b"-8\n"),
                                         (2147483647, 0, b"2147483647\n")):
            source = f"meter = {value}\nprint(meter + {literal}, flush=True)\n".encode()
            result = export_python(source)
            self.assertEqual(result["blind_input"]["schema_version"], I32_BINDING_ADD_SCHEMA_VERSION)
            self.assertEqual(interpret_semantic_ir(result["blind_input"]).stdout, expected)
        for source in (b"meter = 2147483647\nprint(meter + 1, flush=True)\n",
                       b"meter = 1\nprint(2 + meter, flush=True)\n",
                       b"meter = 1\nprint(meter + True, flush=True)\n"):
            result = export_python(source)
            self.assertEqual(result["blind_input"]["schema_version"], I32_BINDING_ADD_SCHEMA_VERSION)
            self.assertEqual(result["blind_input"]["status"], "PARTIAL")
            self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"],
                             "VERIFIED")

    def test_cpp_composed_add_is_typed_and_overflow_is_located(self):
        source = (b"#include <iostream>\n#include <cstdint>\n"
                  b"int main() { const std::int32_t meter = -13; "
                  b"std::cout << (meter + static_cast<std::int32_t>(5)) << std::endl; return 0; }\n")
        result = export_cpp(source)
        packet = result["blind_input"]
        self.assertEqual(packet["status"], "READY")
        self.assertEqual(packet["schema_version"], I32_BINDING_ADD_SCHEMA_VERSION)
        self.assertEqual(packet["operations"][0]["operand"]["scope"], "entry-block")
        self.assertEqual(packet["operations"][2]["operand"], {
            "type": "signed-i32-read-plus-literal", "read_result_of": 1, "literal": 5})
        self.assertEqual(interpret_semantic_ir(packet).stdout, b"-8\n")
        overflow = (b"#include <iostream>\n#include <cstdint>\n"
                    b"int main() { const std::int32_t meter = 2147483647; "
                    b"std::cout << (meter + static_cast<std::int32_t>(1)) << std::endl; return 0; }\n")
        partial = export_cpp(overflow)
        self.assertEqual(partial["blind_input"]["schema_version"], I32_BINDING_ADD_SCHEMA_VERSION)
        self.assertEqual(partial["blind_input"]["status"], "PARTIAL")
        self.assertEqual(partial["blind_input"]["unknowns"][0]["reason"],
                         "I32_BINDING_ADD_RESULT_OVERFLOW")
        self.assertEqual(partial["source_evidence"]["unsupported"]["source_location"]["status"],
                         "VERIFIED")

    def test_python_binding_boundaries_and_fail_closed_sources(self):
        for value in ("0", "-2147483648", "2147483647"):
            result = export_python(f"value = {value}\nprint(value, flush=True)\n".encode())
            self.assertEqual(result["blind_input"]["status"], "READY")
        cases = (
            (b"value = 2147483648\nprint(value, flush=True)\n", "I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE"),
            (b"value = True\nprint(value, flush=True)\n", "I32_LOCAL_BINDING_LITERAL_INVALID"),
            (b"value: int = 3\nprint(value, flush=True)\n", "I32_LOCAL_BINDING_TYPE_UNSUPPORTED"),
            (b"value = 3\nprint(other, flush=True)\n", "I32_LOCAL_BINDING_READ_UNRESOLVED"),
            (b"print(value, flush=True)\nvalue = 3\n", "I32_LOCAL_BINDING_USE_BEFORE_DEFINITION"),
            (b"value = 3\nvalue = 4\nprint(value, flush=True)\n", "I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED"),
            (b"value = 3\nvalue += 1\nprint(value, flush=True)\n", "I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED"),
            (b"value = 3\nother = 4\nprint(value, flush=True)\n", "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                result = export_python(source)
                self.assertEqual(result["blind_input"]["status"], "PARTIAL")
                self.assertEqual(result["blind_input"]["unknowns"][0]["reason"], expected)
                self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"],
                                 "VERIFIED")

    def test_cpp_binding_requires_const_explicit_i32_and_one_ordered_read(self):
        for value in ("0", "-2147483648", "2147483647"):
            self.assertEqual(export_cpp(cpp_source(value))["blind_input"]["status"], "READY")
        cases = (
            (cpp_source("2147483648"), "I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE"),
            (cpp_source("3", type_name="int"), "I32_LOCAL_BINDING_TYPE_UNSUPPORTED"),
            (cpp_source("3", prefix="std::cout << value << std::endl; "),
             "I32_LOCAL_BINDING_USE_BEFORE_DEFINITION"),
            (cpp_source("3", name="value", suffix="const std::int32_t other = 4; "),
             "I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED"),
            (cpp_source("3", suffix="std::cout << 9 << std::endl; "),
             "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED"),
            (cpp_source("3", name="value", suffix="",).replace(b"<< value <<", b"<< other <<"),
             "I32_LOCAL_BINDING_READ_UNRESOLVED"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                result = export_cpp(source)
                self.assertEqual(result["blind_input"]["status"], "PARTIAL")
                self.assertEqual(result["blind_input"]["unknowns"][0]["reason"], expected)
                self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"],
                                 "VERIFIED")

    def test_malformed_binding_references_are_rejected_by_both_validators(self):
        packet = export_python(b"value = -11\nprint(value, flush=True)\n")["blind_input"]
        for bad in (False, 0.0, "value"):
            candidate = deepcopy(packet)
            candidate["operations"][1]["operand"]["binding_id"] = bad
            with self.subTest(binding_id=bad):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)
        for field, bad in (("name", False), ("scope", 0.0), ("type", False)):
            candidate = deepcopy(packet)
            candidate["operations"][1]["operand"][field] = bad
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)

    def test_existing_frozen_v3_packet_bytes_are_unchanged(self):
        packet = export_python(b"meter = -23\nprint(meter, flush=True)\n")["blind_input"]
        encoded = json.dumps(packet, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                             allow_nan=False).encode("ascii")
        self.assertEqual(len(encoded), 792)
        self.assertEqual(sha256(encoded).hexdigest(),
                         "a031a7725c87d3d04ec67ccd48f8c635e6fca1ae51c310378a639537267e55cc")

    def test_cpp_comma_declarator_cannot_hide_a_second_initializer_or_side_effect(self):
        source = (b'#include <iostream>\n#include <cstdint>\n'
                  b'int main() { const std::int32_t meter = -23, extra = '
                  b'(std::cout << "extra", 0); std::cout << meter << std::endl; return 0; }\n')
        result = export_cpp(source)
        self.assertEqual(result["blind_input"]["status"], "PARTIAL")
        self.assertEqual(result["blind_input"]["unknowns"][0]["reason"],
                         "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED")
        self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"], "VERIFIED")


if __name__ == "__main__":
    unittest.main()
