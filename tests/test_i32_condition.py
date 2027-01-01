"""One source-bound signed-i32 greater-than if/else operation in Python and C++."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_semantics_dispatch
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.reference_interpreter import ReferenceExecutionError, interpret_semantic_ir
from raven_knowledge.semantic_ir import (I32_CONDITION_SCHEMA_VERSION, make_i32_binding_add_packet,
                                         verify_semantic_ir)


PY_ATLAS = load_atlas()
CPP_ATLAS = load_tree_sitter()
if PY_ATLAS is None or CPP_ATLAS is None:
    raise RuntimeError("The pinned Pseudo Atlas Python/C++ parsers are required")
PY_CONVERT, _ = PY_ATLAS
CPP_CONVERT, _ = CPP_ATLAS


def export_python(source: bytes):
    record = PY_CONVERT(source.decode("utf-8"), "src/condition.py", "condition-test", "fixture-r1", raw=source)
    return export_python_semantics(record, source)


def export_cpp(source: bytes):
    record = CPP_CONVERT(source.decode("utf-8"), "src/condition.cpp", "condition-test", "fixture-r1",
                         raw=source, language="cpp")
    return export_cpp_semantics_dispatch(record, source)


def python_source(value: str = "7", operator: str = ">", threshold: str = "3",
                  then_value: str = "41", else_value: str = "17", *, then_tail: str = "") -> bytes:
    return (f"meter = {value}\nif meter {operator} {threshold}:\n"
            f"    print({then_value}, flush=True){then_tail}\n"
            f"else:\n    print({else_value}, flush=True)\n").encode("utf-8")


def cpp_source(value: str = "7", operator: str = ">", threshold: str = "3",
               then_value: str = "41", else_value: str = "17", *,
               threshold_cast: bool = True, branch_extra: str = "") -> bytes:
    threshold_expression = (f"static_cast<std::int32_t>({threshold})" if threshold_cast else threshold)
    then_output = f"std::cout << static_cast<std::int32_t>({then_value}) << std::endl;{branch_extra}"
    return ("#include <iostream>\n#include <cstdint>\n"
            f"int main() {{ const std::int32_t meter = {value}; "
            f"if (meter {operator} {threshold_expression}) {{ {then_output} }} "
            f"else {{ std::cout << static_cast<std::int32_t>({else_value}) << std::endl; }} "
            "return 0; }\n").encode("utf-8")


class I32ConditionTests(unittest.TestCase):
    def test_python_and_cpp_take_both_branches_with_distinct_scopes(self):
        cases = (("7", "then", b"41\n"), ("2", "else", b"17\n"))
        for value, selected, expected in cases:
            py = export_python(python_source(value))
            cpp = export_cpp(cpp_source(value))
            for result, scope in ((py, "module"), (cpp, "entry-block")):
                packet = result["blind_input"]
                self.assertEqual(packet["status"], "READY")
                self.assertEqual(packet["schema_version"], I32_CONDITION_SCHEMA_VERSION)
                self.assertEqual(packet["operations"][0]["operand"]["scope"], scope)
                self.assertEqual([operation["operation"] for operation in packet["operations"]], [
                    "local.bind_i32_literal", "local.read_i32", "integer.compare_gt_i32",
                    "control.if_else_stdout_i32"])
                self.assertEqual(packet["operations"][2]["operand"], {
                    "type": "signed-i32-comparison", "operator": ">", "read_result_of": 1,
                    "literal": 3})
                self.assertEqual(packet["operations"][3]["operand"]["condition_result_of"], 2)
                interpreted = interpret_semantic_ir(packet)
                self.assertEqual(interpreted.stdout, expected)
                self.assertEqual([event.kind for event in interpreted.events], [
                    "local_bind", "local_read", "integer_compare_gt", "branch_select",
                    "stdout_append_decimal", "stdout_newline", "stdout_flush", "process_exit"])
                self.assertEqual(interpreted.events[3].value, selected)

    def test_unsupported_source_shapes_are_bound_unknowns(self):
        cases = (
            (export_python(python_source(operator="<")), "I32_CONDITION_OPERATOR_UNSUPPORTED"),
            (export_python(python_source(threshold="True")), "I32_CONDITION_TYPE_UNSUPPORTED"),
            (export_python(python_source(then_tail="\n    print(99, flush=True)")),
             "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED"),
            (export_cpp(cpp_source(operator="<")), "I32_CONDITION_OPERATOR_UNSUPPORTED"),
            (export_cpp(cpp_source(threshold_cast=False)), "I32_CONDITION_TYPE_UNSUPPORTED"),
            (export_cpp(cpp_source(branch_extra=" std::cout << 99 << std::endl;")),
             "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED"),
        )
        for result, reason in cases:
            with self.subTest(reason=reason, language=result["source_evidence"].get("language")):
                packet = result["blind_input"]
                self.assertEqual(packet["status"], "PARTIAL")
                self.assertEqual(packet["unknowns"][0]["reason"], reason)
                self.assertEqual(packet["schema_version"], I32_CONDITION_SCHEMA_VERSION)
                self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"],
                                 "VERIFIED")

    def test_tampered_dependencies_effects_types_and_branch_shape_are_rejected(self):
        canonical = export_python(python_source())["blind_input"]
        self.assertEqual(verify_semantic_ir(canonical), canonical)
        mutations = []
        for key, value in (("read_result_of", False), ("read_result_of", 1.0),
                           ("condition_result_of", False), ("condition_result_of", 2.0)):
            candidate = deepcopy(canonical)
            target_index = 2 if key == "read_result_of" else 3
            candidate["operations"][target_index]["operand"][key] = value
            mutations.append(candidate)
        wrong_operator = deepcopy(canonical)
        wrong_operator["operations"][2]["operand"]["operator"] = "<"
        mutations.append(wrong_operator)
        missing_arm = deepcopy(canonical)
        del missing_arm["operations"][3]["operand"]["else"]
        mutations.append(missing_arm)
        wrong_effects = deepcopy(canonical)
        wrong_effects["operations"][3]["effects"].remove("flush_stdout")
        mutations.append(wrong_effects)
        for candidate in mutations:
            with self.subTest(candidate=candidate["operations"][2]["operand"]):
                with self.assertRaises(ValueError):
                    verify_semantic_ir(candidate)
                with self.assertRaises(ReferenceExecutionError):
                    interpret_semantic_ir(candidate)

    def test_v4_frozen_packet_and_constructor_output_remain_identical(self):
        root = Path(__file__).resolve().parents[1]
        frozen = (root / ".raven/evidence/g4-i32-binding-add-blind/packet.json").read_bytes()
        packet = make_i32_binding_add_packet(-29, 12, name="meter", scope="entry-block")
        actual = (json.dumps(packet, ensure_ascii=True, sort_keys=True, separators=(",", ":"))).encode("utf-8")
        self.assertEqual(actual, frozen)
        self.assertEqual(packet["schema_version"], 4)

    def test_v3_frozen_cpp_packet_and_selection_remain_identical(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / ".raven/evidence/g4-i32-local-binding-original/original.cpp").read_bytes()
        frozen = (root / ".raven/evidence/g4-i32-local-binding-blind/packet.json").read_bytes()
        selected = export_cpp(source)
        actual = (json.dumps(selected["blind_input"], ensure_ascii=True, sort_keys=True,
                             separators=(",", ":"))).encode("utf-8")
        self.assertEqual(selected["source_evidence"]["semantic_selection"], "V3_SINGLE_BINDING")
        self.assertEqual(actual, frozen)


if __name__ == "__main__":
    unittest.main()
