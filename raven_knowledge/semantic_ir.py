"""Versioned language-neutral IR for a narrowly defined console-output subset."""
from __future__ import annotations

from typing import Any

SCHEMA = "raven.semantic-ir"
SCHEMA_VERSION = 1
TARGET = {"language": "C++", "standard": "C++20", "program_kind": "standalone-console"}
TEXT_EFFECTS = ["append_text"]
NEWLINE_EFFECTS = ["append_line_terminator", "flush_stdout"]
TRUSTED_UNKNOWN_REASONS = frozenset({
    "SOURCE_RECORD_UNVERIFIABLE", "SOURCE_HASH_MISMATCH", "SOURCE_ENCODING_INVALID",
    "SOURCE_ENCODING_UNSUPPORTED", "SOURCE_UTF8_INVALID", "PINNED_ATLAS_PARSER_UNAVAILABLE",
    "SOURCE_PARSE_FAILED", "SOURCE_STRUCTURE_MISMATCH", "TOKENIZATION_INCOMPLETE",
    "MODULE_MUST_CONTAIN_ONE_OUTPUT_EXPRESSION", "OUTPUT_MUST_BE_ONE_BUILTIN_PRINT_WITH_FLUSH_TRUE",
    "OUTPUT_REQUIRES_PRINTABLE_ASCII_STRING_LITERAL_CONCATENATION",
})


def _partial(reason: str) -> dict[str, Any]:
    if not isinstance(reason, str) or reason not in TRUSTED_UNKNOWN_REASONS:
        raise ValueError("unregistered semantic IR unknown reason")
    return {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "status": "PARTIAL",
            "target": dict(TARGET), "entry": None, "operations": [],
            "unknowns": [{"reason": reason}]}


def verify_semantic_ir(packet: Any) -> dict[str, Any]:
    """Independently validate schema, operation set, operand types, order and effects."""
    fields = {"schema", "schema_version", "status", "target", "entry", "operations", "unknowns"}
    if not isinstance(packet, dict) or set(packet) != fields:
        raise ValueError("semantic IR fields are not canonical")
    if packet["schema"] != SCHEMA or type(packet["schema_version"]) is not int or packet["schema_version"] != SCHEMA_VERSION:
        raise ValueError("unsupported semantic IR schema")
    if not isinstance(packet["target"], dict) or packet["target"] != TARGET:
        raise ValueError("unsupported semantic IR target")
    if packet["status"] == "PARTIAL":
        if packet["entry"] is not None or packet["operations"] != []:
            raise ValueError("partial semantic IR cannot expose executable operations")
        unknowns = packet["unknowns"]
        if (not isinstance(unknowns, list) or not unknowns
                or any(not isinstance(item, dict) or set(item) != {"reason"}
                       or not isinstance(item["reason"], str)
                       or item["reason"] not in TRUSTED_UNKNOWN_REASONS for item in unknowns)):
            raise ValueError("partial semantic IR requires explicit unknown reasons")
        return packet
    if packet["status"] != "READY" or packet["unknowns"] != []:
        raise ValueError("ready semantic IR cannot contain unknowns")
    entry = packet["entry"]
    if (not isinstance(entry, dict) or set(entry) != {"process_exit_status"}
            or type(entry["process_exit_status"]) is not int or entry["process_exit_status"] != 0):
        raise ValueError("unsupported entry or exit contract")
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 2:
        raise ValueError("complete output requires text append followed by newline and flush")
    append, finish = operations
    if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
            or append["operation"] != "stdout.append_text" or append["effects"] != TEXT_EFFECTS):
        raise ValueError("first operation must append text")
    operand = append["operand"]
    if (not isinstance(operand, dict) or set(operand) != {"type", "segments"}
            or operand["type"] != "ascii-text" or not isinstance(operand["segments"], list)
            or not operand["segments"]
            or any(not isinstance(segment, str)
                   or any(char < " " or char > "~" for char in segment) for segment in operand["segments"])):
        raise ValueError("text operand must contain ordered printable-ASCII string segments")
    if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
            or finish["operation"] != "stdout.newline_flush"
            or finish["operand"] != {"type": "line-terminator", "value": "\n"}
            or finish["effects"] != NEWLINE_EFFECTS):
        raise ValueError("final operation must append one newline and flush stdout")
    return packet


def cpp_packet_to_semantic_ir(packet: dict[str, Any]) -> dict[str, Any]:
    """Normalize the existing C++ exporter contract without changing that contract."""
    fields = {"schema_version", "target", "status", "entry_point", "required_standard_library",
              "stdout_sequence", "unknowns"}
    if not isinstance(packet, dict) or set(packet) != fields:
        raise ValueError("C++ packet fields are not canonical")
    if type(packet["schema_version"]) is not int or packet["schema_version"] != 1:
        raise ValueError("unsupported C++ packet schema")
    if type(packet["status"]) is not str or packet["status"] != "READY":
        raise ValueError("C++ packet is not complete")
    if packet.get("target") != {"language": "C++", "standard": "C++20",
                                 "program_kind": "standalone command-line program"}:
        raise ValueError("unsupported C++ target")
    entry = packet["entry_point"]
    if (not isinstance(entry, dict)
            or set(entry) != {"name", "return_type", "parameters", "process_exit_status"}
            or entry["name"] != "main" or entry["return_type"] != "int"
            or entry["parameters"] != [] or type(entry["process_exit_status"]) is not int
            or entry["process_exit_status"] != 0 or packet["unknowns"] != []):
        raise ValueError("unsupported C++ entry contract")
    required = packet.get("required_standard_library")
    expected_library = [{"header": "<iostream>", "interfaces": [
        {"name": "std::cout", "role": "narrow standard-output stream"},
        {"name": "std::endl", "role": "output-stream manipulator",
         "effects": ["write_newline", "flush_stream"]}]}]
    if required != expected_library:
        raise ValueError("unsupported C++ output interface")
    actions = packet.get("stdout_sequence")
    if not isinstance(actions, list) or len(actions) < 2:
        raise ValueError("C++ output sequence is incomplete")
    segments = []
    for action in actions[:-1]:
        if (not isinstance(action, dict) or set(action) != {"operation", "operand", "effect"}
                or action["operation"] != "ostream_insert"
                or action["effect"] != "write_literal_value_to_stdout"):
            raise ValueError("unsupported C++ output operation")
        operand = action["operand"]
        if not isinstance(operand, dict) or set(operand) != {"kind", "type", "value"}:
            raise ValueError("unsupported C++ output operand")
        value = operand["value"]
        if (operand["kind"] != "string_literal" or not isinstance(value, str)
                or any(char < " " or char > "~" for char in value)
                or operand["type"] != f"const char[{len(value) + 1}]"):
            raise ValueError("C++ literal type or value cannot be normalized")
        segments.append(value)
    if actions[-1] != {"operation": "ostream_endl",
                       "effects": ["write_newline", "flush_stream"]}:
        raise ValueError("C++ output must end with std::endl")
    return verify_semantic_ir({"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "status": "READY",
                               "target": dict(TARGET), "entry": {"process_exit_status": 0},
                               "operations": [
                                   {"operation": "stdout.append_text",
                                    "operand": {"type": "ascii-text", "segments": segments},
                                    "effects": list(TEXT_EFFECTS)},
                                   {"operation": "stdout.newline_flush",
                                    "operand": {"type": "line-terminator", "value": "\n"},
                                    "effects": list(NEWLINE_EFFECTS)}], "unknowns": []})


__all__ = ["SCHEMA", "SCHEMA_VERSION", "TRUSTED_UNKNOWN_REASONS",
           "cpp_packet_to_semantic_ir", "verify_semantic_ir"]
