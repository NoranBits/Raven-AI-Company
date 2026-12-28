"""Pinned-parser tests for one bounded mutable signed-i32 while-loop contract."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_semantics_dispatch
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.reference_interpreter import ReferenceExecutionError, interpret_semantic_ir
from raven_knowledge.semantic_ir import (I32_LOOP_MAX_ITERATIONS, I32_LOOP_SCHEMA_VERSION,
                                         make_i32_counted_loop_packet, verify_semantic_ir)


PY_ATLAS = load_atlas()
CPP_ATLAS = load_tree_sitter()
if PY_ATLAS is None or CPP_ATLAS is None:
    raise RuntimeError("The pinned Pseudo Atlas Python/C++ parsers are required")
PY_CONVERT, _ = PY_ATLAS
CPP_CONVERT, _ = CPP_ATLAS


def python_source(start=0, bound=3, step=1, *, operator="<", update_operator="+=", extra=""):
    return (f"counter = {start}\nwhile counter {operator} {bound}:\n"
            "    print(counter, flush=True)\n"
            f"    counter {update_operator} {step}{extra}\n").encode()


def cpp_source(start=0, bound=3, step=1, *, operator="<", update_operator="+=", extra=""):
    return ("#include <iostream>\n#include <cstdint>\n"
            "int main() { std::int32_t counter = static_cast<std::int32_t>("
            f"{start}); while (counter {operator} static_cast<std::int32_t>({bound})) {{ "
            "std::cout << counter << std::endl; "
            f"counter {update_operator} static_cast<std::int32_t>({step});{extra} }} return 0; }}\n").encode()


def export_python(source: bytes):
    record = PY_CONVERT(source.decode(), "src/loop.py", "loop-fixture", "loop-r1", raw=source)
    return export_python_semantics(record, source)


def export_cpp(source: bytes):
    record = CPP_CONVERT(source.decode(), "src/loop.cpp", "loop-fixture", "loop-r1",
                         raw=source, language="cpp")
    return export_cpp_semantics_dispatch(record, source)


class I32LoopTests(unittest.TestCase):
    def test_zero_one_and_multiple_iterations_preserve_loop_template_and_scope(self):
        cases = ((3, 3, 1, b"", 0), (2, 3, 1, b"2\n", 1), (0, 5, 2, b"0\n2\n4\n", 3))
        for start, bound, step, expected, iteration_count in cases:
            for exported, scope in ((export_python(python_source(start, bound, step)), "module"),
                                    (export_cpp(cpp_source(start, bound, step)), "entry-block")):
                packet = exported["blind_input"]
                with self.subTest(start=start, bound=bound, step=step, scope=scope):
                    self.assertEqual(packet["status"], "READY")
                    self.assertEqual(packet["schema_version"], I32_LOOP_SCHEMA_VERSION)
                    self.assertEqual(packet["operations"][0]["operation"], "local.bind_i32_mutable_literal")
                    self.assertEqual(packet["operations"][0]["operand"]["scope"], scope)
                    self.assertEqual(len(packet["operations"]), 11)
                    self.assertEqual(packet["operations"][3]["operation"], "control.while_test")
                    self.assertEqual(packet["operations"][7]["operation"], "integer.add_i32")
                    self.assertEqual(packet["operations"][8]["operation"], "local.assign_i32")
                    self.assertEqual(packet["operations"][9]["operation"], "control.loop_back_edge")
                    result = interpret_semantic_ir(packet)
                    self.assertEqual(result.stdout, expected)
                    self.assertEqual(result.process_exit_status, 0)
                    self.assertEqual(sum(event.kind == "stdout_append_decimal" for event in result.events),
                                     iteration_count)
                    self.assertEqual(sum(event.kind == "loop_back_edge" for event in result.events),
                                     iteration_count)
                    self.assertEqual(result.events[-2].kind, "loop_exit")
                    self.assertEqual(result.events[-1].kind, "process_exit")

    def test_wrong_operator_step_and_unsupported_shapes_are_source_bound_unknowns(self):
        cases = ((export_python(python_source(operator="<=")), "I32_LOOP_OPERATOR_UNSUPPORTED"),
                 (export_cpp(cpp_source(operator="<=")), "I32_LOOP_OPERATOR_UNSUPPORTED"),
                 (export_python(python_source(update_operator="-=")), "I32_LOOP_STEP_UNSUPPORTED"),
                 (export_cpp(cpp_source(update_operator="-=")), "I32_LOOP_STEP_UNSUPPORTED"),
                 (export_python(python_source(extra="\n    counter += 1")),
                  "I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED"),
                 (export_cpp(cpp_source(extra=" counter += static_cast<std::int32_t>(1);")),
                  "I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED"))
        for exported, reason in cases:
            with self.subTest(language=exported["source_evidence"].get("language"), reason=reason):
                packet = exported["blind_input"]
                self.assertEqual(packet["status"], "PARTIAL")
                self.assertEqual(packet["unknowns"][0]["reason"], reason)
                self.assertEqual(packet["schema_version"], I32_LOOP_SCHEMA_VERSION)
                self.assertEqual(exported["source_evidence"]["unsupported"]["source_location"]["status"],
                                 "VERIFIED")

    def test_iteration_cap_and_checked_update_overflow_fail_closed(self):
        too_many = make_i32_counted_loop_packet(0, I32_LOOP_MAX_ITERATIONS + 1, 1,
                                                name="counter", scope="module")
        self.assertEqual(too_many["status"], "PARTIAL")
        self.assertEqual(too_many["unknowns"][0]["reason"], "I32_LOOP_ITERATION_LIMIT")
        overflow = make_i32_counted_loop_packet(2147483646, 2147483647, 2,
                                                name="counter", scope="module")
        self.assertEqual(overflow["status"], "PARTIAL")
        self.assertEqual(overflow["unknowns"][0]["reason"], "I32_LOOP_UPDATE_OVERFLOW")
        wrong_step = make_i32_counted_loop_packet(0, 3, 0, name="counter", scope="module")
        self.assertEqual(wrong_step["unknowns"][0]["reason"], "I32_LOOP_STEP_UNSUPPORTED")

    def test_malformed_loop_references_edges_effects_and_cap_are_rejected(self):
        canonical = make_i32_counted_loop_packet(0, 3, 1, name="counter", scope="module")
        self.assertEqual(verify_semantic_ir(canonical), canonical)
        mutations = []
        for operation, key, value in ((2, "read_result_of", False), (2, "read_result_of", 1.0),
                                      (5, "result_of", False), (5, "result_of", 4.0),
                                      (8, "result_of", 6), (9, "target_operation", 3),
                                      (3, "max_iterations", I32_LOOP_MAX_ITERATIONS + 1)):
            candidate = deepcopy(canonical)
            candidate["operations"][operation]["operand"][key] = value
            mutations.append(candidate)
        wrong_effect = deepcopy(canonical)
        wrong_effect["operations"][8]["effects"] = ["append_text"]
        mutations.append(wrong_effect)
        wrong_step = deepcopy(canonical)
        wrong_step["operations"][7]["operand"]["literal"] = 0
        mutations.append(wrong_step)
        for candidate in mutations:
            with self.subTest(operation=candidate["operations"][7]["operand"]):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)

    def test_frozen_v2_v5_packets_remain_valid(self):
        root = Path(__file__).resolve().parents[1]
        packet_paths = ("g4-i32-add-blind/packet.json",
                        "g4-i32-local-binding-blind/packet.json",
                        "g4-i32-binding-add-blind/packet.json",
                        "g4-i32-gt-if-else/packets/cpp-true.json")
        for relative in packet_paths:
            packet = json.loads((root / ".raven/evidence" / relative).read_bytes())
            with self.subTest(packet=relative):
                self.assertEqual(verify_semantic_ir(packet), packet)


if __name__ == "__main__":
    unittest.main()
