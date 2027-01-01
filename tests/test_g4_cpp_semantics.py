"""Focused C++ semantic-export fixtures over the pinned Atlas structure."""
import unittest
from unittest.mock import patch

from raven_knowledge.adapters import load_tree_sitter
from raven_knowledge.cpp_semantics import export_cpp_semantics


PARSER = load_tree_sitter()
if PARSER is None:
    raise RuntimeError("The pinned Pseudo Atlas parser is required for this focused test")
CONVERT, SUFFIXES = PARSER


def parse(source):
    return CONVERT(source, "fixture.cpp", "g4-cpp-semantics", "fixture-r1", language="cpp")


def convert(source):
    record = parse(source)
    return export_cpp_semantics(record, source)


def nodes(node):
    yield node
    for edge in node.get("children", ()):
        child = edge.get("node")
        if isinstance(child, dict):
            yield from nodes(child)


class CppSemanticExportTests(unittest.TestCase):
    def test_distinct_string_values_are_exported_in_stream_order(self):
        fixtures = (
            ('#include <iostream>\nint main() { std::cout << "Alpha" << std::endl; return 0; }\n', "Alpha", 6),
            ('#include <iostream>\nint main() { std::cout << "Beta 27" << std::endl; return 0; }\n', "Beta 27", 8),
        )
        for source, expected, array_size in fixtures:
            with self.subTest(expected=expected):
                result = convert(source)
                packet = result["blind_input"]
                self.assertEqual(packet["status"], "READY")
                self.assertEqual(packet["entry_point"], {
                    "name": "main", "return_type": "int", "parameters": [],
                    "process_exit_status": 0,
                })
                self.assertEqual(packet["required_standard_library"], [{
                    "header": "<iostream>", "interfaces": [
                        {"name": "std::cout", "role": "narrow standard-output stream"},
                        {"name": "std::endl", "role": "output-stream manipulator",
                         "effects": ["write_newline", "flush_stream"]},
                    ],
                }])
                self.assertEqual(packet["stdout_sequence"], [
                    {"operation": "ostream_insert", "operand": {
                        "kind": "string_literal", "type": f"const char[{array_size}]",
                        "value": expected,
                    }, "effect": "write_literal_value_to_stdout"},
                    {"operation": "ostream_endl",
                     "effects": ["write_newline", "flush_stream"]},
                ])
                self.assertEqual(packet["unknowns"], [])

    def test_comment_and_source_map_stay_outside_blind_input(self):
        source = ('#include <iostream>\n// WHY: test-only note\n'
                  'int main() { std::cout << "Map" << std::endl; return 0; }\n')
        result = convert(source)
        self.assertNotIn("WHY", str(result["blind_input"]))
        self.assertNotIn("source_map", result["blind_input"])
        self.assertIn("source_map", result["source_evidence"])
        self.assertEqual(result["source_evidence"]["comments"][0]["raw"], "// WHY: test-only note")
        self.assertEqual(result["source_evidence"]["comments"][0]["span"], [2, 0, 2, 22])

    def test_escaped_literal_is_explicit_unknown(self):
        result = convert('#include <iostream>\nint main() { std::cout << "line\\nnext" << std::endl; return 0; }\n')
        packet = result["blind_input"]
        self.assertEqual(packet["status"], "PARTIAL")
        self.assertIn("STRING_LITERAL_ESCAPE_OR_NON_ASCII_UNSUPPORTED",
                      [issue["reason"] for issue in packet["unknowns"]])
        self.assertFalse(any(action.get("operation") == "ostream_insert"
                             for action in packet["stdout_sequence"]))

    def test_non_stream_expression_is_explicit_unknown(self):
        result = convert('#include <iostream>\nint main() { std::cout << 1 << std::endl; return 0; }\n')
        packet = result["blind_input"]
        self.assertEqual(packet["status"], "PARTIAL")
        self.assertIn("OUTPUT_OPERAND_NOT_STRING_LITERAL",
                      [issue["reason"] for issue in packet["unknowns"]])

    def test_source_record_binding_fails_closed_when_missing_or_mismatched(self):
        source = '#include <iostream>\nint main() { std::cout << "Alpha" << std::endl; return 0; }\n'
        record = parse(source)
        replacement = source.replace("Alpha", "Omega")
        mismatch = export_cpp_semantics(record, replacement)["blind_input"]
        self.assertEqual(mismatch["status"], "PARTIAL")
        self.assertEqual(mismatch["stdout_sequence"], [])
        self.assertEqual(mismatch["unknowns"][0]["reason"], "SOURCE_HASH_MISMATCH")

        missing_hash = dict(record)
        missing_hash.pop("source_sha256")
        missing = export_cpp_semantics(missing_hash, source)["blind_input"]
        self.assertEqual(missing["unknowns"][0]["reason"], "SOURCE_HASH_MISSING")
        self.assertEqual(missing["stdout_sequence"], [])

        missing_map = dict(record)
        missing_map.pop("source_map")
        unverified_map = export_cpp_semantics(missing_map, source)["blind_input"]
        self.assertEqual(unverified_map["unknowns"][0]["reason"], "SOURCE_MAP_UNAVAILABLE")
        self.assertEqual(unverified_map["stdout_sequence"], [])


    def test_two_distinct_literals_retain_order_for_lf_crlf_and_bare_cr(self):
        fixtures = (
            '#include <iostream>\nint main() { std::cout << "Alpha" << "Omega" '
            '<< std::endl; return 0; }\n',
            '#include <iostream>\r\nint main() { std::cout << "Alpha" << "Omega" '
            '<< std::endl; return 0; }\r\n',
            '#include <iostream>\nint main() {\rstd::cout << "Alpha" << "Omega" '
            '<< std::endl; return 0; }\n',
        )
        for source in fixtures:
            with self.subTest(line_endings=repr(source)):
                packet = convert(source)["blind_input"]
                self.assertEqual(packet["status"], "READY")
                self.assertEqual([action.get("operand", {}).get("value")
                                  for action in packet["stdout_sequence"]
                                  if action["operation"] == "ostream_insert"], ["Alpha", "Omega"])

    def test_in_range_swapped_literal_and_content_spans_fail_closed(self):
        source = ('#include <iostream>\nint main() { std::cout << "Alpha" << "Omega" '
                  '<< std::endl; return 0; }\n')
        for syntax in ("string_literal", "string_content"):
            record = parse(source)
            targets = [node for node in nodes(record["structure"])
                       if node.get("syntax") == syntax]
            self.assertEqual(len(targets), 2)
            first, second = targets
            first_span = record["source_map"][first["node_id"]]
            second_span = record["source_map"][second["node_id"]]
            record["source_map"][first["node_id"]] = second_span
            record["source_map"][second["node_id"]] = first_span
            result = export_cpp_semantics(record, source)["blind_input"]
            self.assertEqual(result["status"], "PARTIAL")
            self.assertEqual(result["stdout_sequence"], [])
            self.assertEqual(result["unknowns"][0]["reason"], "SOURCE_STRUCTURE_MISMATCH")

    def test_malformed_child_changed_order_and_bool_type_fail_closed(self):
        source = ('#include <iostream>\nint main() { std::cout << "Alpha" << "Omega" '
                  '<< std::endl; return 0; }\n')
        malformed = parse(source)
        malformed["structure"]["children"][0]["node"] = {"syntax": "changed"}

        reordered = parse(source)
        reordered["structure"]["children"][0], reordered["structure"]["children"][1] = (
            reordered["structure"]["children"][1], reordered["structure"]["children"][0])

        wrong_type = parse(source)
        named_node = next(node for node in nodes(wrong_type["structure"])
                          if "named" in node)
        named_node["named"] = int(named_node["named"])

        for record in (malformed, reordered, wrong_type):
            result = export_cpp_semantics(record, source)["blind_input"]
            self.assertEqual(result["status"], "PARTIAL")
            self.assertEqual(result["stdout_sequence"], [])
            self.assertEqual(result["unknowns"][0]["reason"], "SOURCE_STRUCTURE_MISMATCH")

    def test_unavailable_parser_fails_closed(self):
        source = '#include <iostream>\nint main() { std::cout << "Alpha" << std::endl; return 0; }\n'
        record = parse(source)
        with patch("raven_knowledge.cpp_semantics.load_tree_sitter", return_value=None):
            result = export_cpp_semantics(record, source)["blind_input"]
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["stdout_sequence"], [])
        self.assertEqual(result["unknowns"][0]["reason"], "PARSER_UNAVAILABLE")

    def test_malformed_roots_and_untrusted_markers_are_not_echoed(self):
        source = '#include <iostream>\nint main() { std::cout << "Alpha" << std::endl; return 0; }\n'
        for root in (None, [], {"node_id": "UNTRUSTED-NODE-MARKER",
                                "syntax": "UNTRUSTED-SYNTAX-MARKER"}):
            record = parse(source)
            record["structure"] = root
            result = export_cpp_semantics(record, source)["blind_input"]
            self.assertEqual(result["status"], "PARTIAL")
            self.assertEqual(result["stdout_sequence"], [])
            self.assertEqual(result["unknowns"], [{
                "status": "UNKNOWN", "node_id": None, "syntax_kind": "UNKNOWN",
                "reason": "SOURCE_STRUCTURE_MISMATCH",
            }])
            self.assertNotIn("UNTRUSTED", str(result))

        for record in (None, []):
            result = export_cpp_semantics(record, source)["blind_input"]
            self.assertEqual(result["status"], "PARTIAL")
            self.assertEqual(result["stdout_sequence"], [])
            self.assertEqual(result["unknowns"][0]["reason"], "SOURCE_RECORD_UNVERIFIABLE")


if __name__ == "__main__":
    unittest.main()
