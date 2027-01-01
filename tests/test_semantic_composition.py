"""Held-out state, GT-branch and bounded-loop composition over pinned source parsers."""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_semantics_dispatch
from raven_knowledge.python_semantics import export_python_semantics
from raven_knowledge.reference_interpreter import ReferenceExecutionError, interpret_semantic_ir
from raven_knowledge.semantic_ir import I32_BRANCH_LOOP_SCHEMA_VERSION


ROOT = Path(__file__).resolve().parents[1]
HOLDOUT = ROOT / ".raven/evidence/g4-semantic-building-blocks/composition-holdout-v3.json"
PY_ATLAS = load_atlas()
CPP_ATLAS = load_tree_sitter()
if PY_ATLAS is None or CPP_ATLAS is None:
    raise RuntimeError("The pinned Python and C++ source parsers are required")
CONVERT_PYTHON, _ = PY_ATLAS
CONVERT_CPP, _ = CPP_ATLAS


def source_pair(count: int, *, start: int = 0, step: int = 1, threshold: int = 0,
                then_value: int = 7, else_value: int = -3) -> tuple[bytes, bytes]:
    python = (f"counter = {start}\nwhile counter < {count}:\n"
              f"    if counter > {threshold}:\n        print({then_value}, flush=True)\n"
              f"    else:\n        print({else_value}, flush=True)\n"
              f"    counter += {step}\n").encode("ascii")
    cpp = ("#include <iostream>\n#include <cstdint>\n"
           "int main() {\n"
           f"    std::int32_t counter = static_cast<std::int32_t>({start});\n"
           f"    while (counter < static_cast<std::int32_t>({count})) {{\n"
           f"        if (counter > static_cast<std::int32_t>({threshold})) {{\n"
           f"            std::cout << static_cast<std::int32_t>({then_value}) << std::endl;\n"
           "        } else {\n"
           f"            std::cout << static_cast<std::int32_t>({else_value}) << std::endl;\n"
           "        }\n"
           f"        counter += static_cast<std::int32_t>({step});\n"
           "    }\n    return 0;\n}\n").encode("ascii")
    return python, cpp


def export_pair(language: str, source: bytes) -> dict:
    if language == "python":
        record = CONVERT_PYTHON(source.decode("utf-8"), "composition.py", "g4-composition",
                                "heldout-r1", raw=source)
        return export_python_semantics(record, source)
    record = CONVERT_CPP(source.decode("utf-8"), "composition.cpp", "g4-composition",
                         "heldout-r1", raw=source, language="cpp")
    return export_cpp_semantics_dispatch(record, source)


def canonical_json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


class SemanticCompositionTests(unittest.TestCase):
    def test_frozen_holdout_zero_one_two_and_32_iterations_both_languages(self):
        holdout = json.loads(HOLDOUT.read_bytes())
        self.assertEqual(holdout["schema"], "raven.semantic-composition-holdout")
        self.assertEqual(holdout["version"], 1)
        self.assertEqual([case["iterations"] for case in holdout["cases"]], [0, 1, 2, 32])
        for case in holdout["cases"]:
            py_source, cpp_source = source_pair(case["iterations"], start=case["start"],
                                                step=case["step"], threshold=case["threshold"],
                                                then_value=case["then_value"],
                                                else_value=case["else_value"])
            for language, source, expected_scope in (("python", py_source, "module"),
                                                     ("cpp", cpp_source, "entry-block")):
                with self.subTest(iterations=case["iterations"], language=language):
                    result = export_pair(language, source)
                    packet = result["blind_input"]
                    self.assertEqual(packet["status"], "READY")
                    self.assertEqual(packet["schema_version"], I32_BRANCH_LOOP_SCHEMA_VERSION)
                    self.assertEqual(packet["operations"][0]["operand"]["scope"], expected_scope)
                    if language == "python":
                        self.assertEqual(result["source_evidence"]["source_binding_status"], "VERIFIED")
                    else:
                        self.assertEqual(result["source_evidence"]["source_sha256"], sha256(source).hexdigest())
                        self.assertEqual(result["source_evidence"]["semantic_selection"],
                                         "V7_I32_GT_BRANCH_COUNTED_WHILE")
                    interpreted = interpret_semantic_ir(packet, newline_mode=holdout["newline_mode"])
                    actual_events = [{"kind": item.kind, "value": item.value}
                                     for item in interpreted.events]
                    self.assertEqual(interpreted.stdout.hex(), case["expected"]["stdout_hex"])
                    self.assertEqual(interpreted.stderr.hex(), case["expected"]["stderr_hex"])
                    self.assertEqual(interpreted.process_exit_status, case["expected"]["exit_status"])
                    self.assertEqual(canonical_json(actual_events),
                                     canonical_json(case["expected"]["events"]))
                    if case["iterations"] >= 2:
                        self.assertIn("then", [event["value"] for event in actual_events
                                                if event["kind"] == "branch_select"])
                        self.assertIn("else", [event["value"] for event in actual_events
                                                if event["kind"] == "branch_select"])
                    elif case["iterations"] == 1:
                        self.assertEqual([event["value"] for event in actual_events
                                          if event["kind"] == "branch_select"], ["else"])

    def test_33_iterations_and_final_update_overflow_are_partial_for_both_languages(self):
        fixtures = (({"count": 33, "start": 0, "step": 1}, "I32_BRANCH_LOOP_ITERATION_LIMIT"),
                    ({"count": 2147483647, "start": 2147483646, "step": 2},
                     "I32_BRANCH_LOOP_UPDATE_OVERFLOW"))
        for values, expected_reason in fixtures:
            py_source, cpp_source = source_pair(values["count"], start=values["start"], step=values["step"])
            for language, source in (("python", py_source), ("cpp", cpp_source)):
                with self.subTest(failure=expected_reason, language=language):
                    result = export_pair(language, source)
                    packet = result["blind_input"]
                    self.assertEqual(packet["status"], "PARTIAL")
                    self.assertEqual(packet["unknowns"][0]["reason"], expected_reason)
                    self.assertEqual(packet["operations"], [])
                    self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"],
                                     "VERIFIED")

    def test_unsupported_loop_operator_is_source_bound_unknown(self):
        py_source = (b"counter = 0\nwhile counter <= 1:\n    if counter > 0:\n"
                     b"        print(7, flush=True)\n    else:\n        print(-3, flush=True)\n"
                     b"    counter += 1\n")
        cpp_source = (b"#include <iostream>\n#include <cstdint>\nint main() { std::int32_t counter = "
                      b"static_cast<std::int32_t>(0); while (counter <= static_cast<std::int32_t>(1)) { "
                      b"if (counter > static_cast<std::int32_t>(0)) { std::cout << "
                      b"static_cast<std::int32_t>(7) << std::endl; } else { std::cout << "
                      b"static_cast<std::int32_t>(-3) << std::endl; } counter += "
                      b"static_cast<std::int32_t>(1); } return 0; }\n")
        for language, source in (("python", py_source), ("cpp", cpp_source)):
            with self.subTest(language=language):
                result = export_pair(language, source)
                self.assertEqual(result["blind_input"]["status"], "PARTIAL")
                self.assertEqual(result["blind_input"]["unknowns"][0]["reason"],
                                 "I32_BRANCH_LOOP_OPERATOR_UNSUPPORTED")
                self.assertEqual(result["source_evidence"]["unsupported"]["source_location"]["status"],
                                 "VERIFIED")

    def test_independent_execution_validator_rejects_tampered_composition_reference(self):
        source, _ = source_pair(2)
        packet = export_pair("python", source)["blind_input"]
        packet["operations"][6]["operand"]["condition_result_of"] = 5.0
        with patch("raven_knowledge.reference_interpreter.verify_semantic_ir", return_value=packet):
            with self.assertRaises(ReferenceExecutionError):
                interpret_semantic_ir(packet)


if __name__ == "__main__":
    unittest.main()
