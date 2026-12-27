"""Versioned language-neutral IR for a narrowly defined console-output subset."""
from __future__ import annotations

from typing import Any

SCHEMA = "raven.semantic-ir"
SCHEMA_VERSION = 1
I32_ADD_SCHEMA_VERSION = 2
I32_LOCAL_BINDING_SCHEMA_VERSION = 3
I32_BINDING_ADD_SCHEMA_VERSION = 4
I32_CONDITION_SCHEMA_VERSION = 5
I32_LOOP_SCHEMA_VERSION = 6
I32_LOOP_MAX_ITERATIONS = 32
I32_BRANCH_LOOP_SCHEMA_VERSION = 7
TARGET = {"language": "C++", "standard": "C++20", "program_kind": "standalone-console"}
TEXT_EFFECTS = ["append_text"]
NEWLINE_EFFECTS = ["append_line_terminator", "flush_stdout"]
TRUSTED_UNKNOWN_REASONS = frozenset({
    "SOURCE_RECORD_UNVERIFIABLE", "SOURCE_HASH_MISMATCH", "SOURCE_ENCODING_INVALID",
    "SOURCE_ENCODING_UNSUPPORTED", "SOURCE_UTF8_INVALID", "PINNED_ATLAS_PARSER_UNAVAILABLE",
    "SOURCE_PARSE_FAILED", "SOURCE_STRUCTURE_MISMATCH", "TOKENIZATION_INCOMPLETE",
    "MODULE_MUST_CONTAIN_ONE_OUTPUT_EXPRESSION", "OUTPUT_MUST_BE_ONE_BUILTIN_PRINT_WITH_FLUSH_TRUE",
    "OUTPUT_REQUIRES_PRINTABLE_ASCII_STRING_LITERAL_CONCATENATION",
    "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE",
    "INTEGER_ADD_RESULT_OVERFLOW", "OUTPUT_REQUIRES_STRING_OR_I32_LITERAL_ADD",
    "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", "I32_LOCAL_BINDING_LITERAL_INVALID",
    "I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE", "I32_LOCAL_BINDING_READ_UNRESOLVED",
    "I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED", "I32_LOCAL_BINDING_USE_BEFORE_DEFINITION",
    "I32_LOCAL_BINDING_SHADOWING_UNSUPPORTED", "I32_LOCAL_BINDING_TYPE_UNSUPPORTED",
    "I32_LOCAL_BINDING_SCOPE_UNSUPPORTED",
    "I32_BINDING_ADD_SHAPE_UNSUPPORTED", "I32_BINDING_ADD_READ_UNRESOLVED",
    "I32_BINDING_ADD_LITERAL_INVALID", "I32_BINDING_ADD_RESULT_OVERFLOW",
    "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", "I32_CONDITION_OPERATOR_UNSUPPORTED",
    "I32_CONDITION_TYPE_UNSUPPORTED", "I32_CONDITION_LITERAL_INVALID",
    "I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", "I32_LOOP_TYPE_UNSUPPORTED",
    "I32_LOOP_OPERATOR_UNSUPPORTED", "I32_LOOP_STEP_UNSUPPORTED",
    "I32_LOOP_ITERATION_LIMIT", "I32_LOOP_UPDATE_OVERFLOW", "I32_LOOP_LITERAL_INVALID",
    "I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", "I32_BRANCH_LOOP_OPERATOR_UNSUPPORTED",
    "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", "I32_BRANCH_LOOP_LITERAL_INVALID",
    "I32_BRANCH_LOOP_ITERATION_LIMIT", "I32_BRANCH_LOOP_UPDATE_OVERFLOW",
})


def _partial(reason: str, *, schema_version: int = SCHEMA_VERSION) -> dict[str, Any]:
    if not isinstance(reason, str) or reason not in TRUSTED_UNKNOWN_REASONS:
        raise ValueError("unregistered semantic IR unknown reason")
    if schema_version not in {SCHEMA_VERSION, I32_ADD_SCHEMA_VERSION, I32_LOCAL_BINDING_SCHEMA_VERSION,
                              I32_BINDING_ADD_SCHEMA_VERSION, I32_CONDITION_SCHEMA_VERSION,
                              I32_LOOP_SCHEMA_VERSION, I32_BRANCH_LOOP_SCHEMA_VERSION}:
        raise ValueError("unsupported semantic IR schema version")
    return {"schema": SCHEMA, "schema_version": schema_version, "status": "PARTIAL",
            "target": dict(TARGET), "entry": None, "operations": [],
            "unknowns": [{"reason": reason}]}


def verify_semantic_ir(packet: Any) -> dict[str, Any]:
    """Independently validate schema, operation set, operand types, order and effects."""
    fields = {"schema", "schema_version", "status", "target", "entry", "operations", "unknowns"}
    if not isinstance(packet, dict) or set(packet) != fields:
        raise ValueError("semantic IR fields are not canonical")
    if (packet["schema"] != SCHEMA or type(packet["schema_version"]) is not int
            or packet["schema_version"] not in {
                SCHEMA_VERSION, I32_ADD_SCHEMA_VERSION, I32_LOCAL_BINDING_SCHEMA_VERSION,
                I32_BINDING_ADD_SCHEMA_VERSION, I32_CONDITION_SCHEMA_VERSION, I32_LOOP_SCHEMA_VERSION,
                I32_BRANCH_LOOP_SCHEMA_VERSION}):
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
    if packet["schema_version"] == I32_ADD_SCHEMA_VERSION:
        return _verify_i32_add_ir(packet)
    if packet["schema_version"] == I32_LOCAL_BINDING_SCHEMA_VERSION:
        return _verify_i32_local_binding_ir(packet)
    if packet["schema_version"] == I32_BINDING_ADD_SCHEMA_VERSION:
        return _verify_i32_binding_add_ir(packet)
    if packet["schema_version"] == I32_CONDITION_SCHEMA_VERSION:
        return _verify_i32_condition_ir(packet)
    if packet["schema_version"] == I32_LOOP_SCHEMA_VERSION:
        return _verify_i32_loop_ir(packet)
    if packet["schema_version"] == I32_BRANCH_LOOP_SCHEMA_VERSION:
        return _verify_i32_branch_loop_ir(packet)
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


def _verify_i32_add_ir(packet: dict[str, Any]) -> dict[str, Any]:
    if packet["status"] != "READY" or packet["unknowns"] != []:
        raise ValueError("ready arithmetic IR cannot contain unknowns")
    entry = packet["entry"]
    if (not isinstance(entry, dict) or set(entry) != {"process_exit_status"}
            or type(entry["process_exit_status"]) is not int or entry["process_exit_status"] != 0):
        raise ValueError("unsupported arithmetic entry or exit contract")
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 3:
        raise ValueError("i32 addition requires add, decimal append, newline and flush")
    add, append, finish = operations
    if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
            or add["operation"] != "integer.add_i32"
            or add["effects"] != ["checked_signed_i32_add"]):
        raise ValueError("first arithmetic operation must be checked signed i32 addition")
    operand = add["operand"]
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if (not isinstance(operand, dict) or set(operand) != {"type", "left", "right"}
            or operand["type"] != "signed-i32-literals"
            or type(operand["left"]) is not int or type(operand["right"]) is not int
            or not minimum <= operand["left"] <= maximum
            or not minimum <= operand["right"] <= maximum
            or not minimum <= operand["left"] + operand["right"] <= maximum):
        raise ValueError("addition operands and result must fit signed i32")
    if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
            or append["operation"] != "stdout.append_decimal"
            or append["effects"] != ["format_base10", "append_text"]):
        raise ValueError("second operation must append the decimal add result")
    append_operand = append["operand"]
    if (not isinstance(append_operand, dict) or set(append_operand) != {"type", "result_of"}
            or append_operand["type"] != "decimal-i32-result"
            or type(append_operand["result_of"]) is not int or append_operand["result_of"] != 0):
        raise ValueError("decimal output must reference the exact integer-add result")
    if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
            or finish["operation"] != "stdout.newline_flush"
            or finish["operand"] != {"type": "line-terminator", "value": "\n"}
            or finish["effects"] != NEWLINE_EFFECTS):
        raise ValueError("final operation must append one newline and flush stdout")
    return packet


def make_i32_add_packet(left: int, right: int) -> dict[str, Any]:
    """Build the v2 typed operation packet; operands stay intact until interpretation."""
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if type(left) is not int or type(right) is not int:
        return _partial("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", schema_version=I32_ADD_SCHEMA_VERSION)
    if not minimum <= left <= maximum or not minimum <= right <= maximum:
        return _partial("INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE", schema_version=I32_ADD_SCHEMA_VERSION)
    if not minimum <= left + right <= maximum:
        return _partial("INTEGER_ADD_RESULT_OVERFLOW", schema_version=I32_ADD_SCHEMA_VERSION)
    packet = {"schema": SCHEMA, "schema_version": I32_ADD_SCHEMA_VERSION, "status": "READY",
              "target": dict(TARGET), "entry": {"process_exit_status": 0},
              "operations": [
                  {"operation": "integer.add_i32",
                   "operand": {"type": "signed-i32-literals", "left": left, "right": right},
                   "effects": ["checked_signed_i32_add"]},
                  {"operation": "stdout.append_decimal",
                   "operand": {"type": "decimal-i32-result", "result_of": 0},
                   "effects": ["format_base10", "append_text"]},
                  {"operation": "stdout.newline_flush",
                   "operand": {"type": "line-terminator", "value": "\n"},
                   "effects": list(NEWLINE_EFFECTS)}], "unknowns": []}
    return verify_semantic_ir(packet)


def _valid_binding_name(name: Any) -> bool:
    return (type(name) is str and bool(name) and (name[0].isalpha() or name[0] == "_")
            and name.isascii() and all(char.isalnum() or char == "_" for char in name))


def _verify_i32_local_binding_ir(packet: dict[str, Any]) -> dict[str, Any]:
    if packet["status"] != "READY" or packet["unknowns"] != []:
        raise ValueError("ready local-binding IR cannot contain unknowns")
    if (not isinstance(packet["entry"], dict) or set(packet["entry"]) != {"process_exit_status"}
            or type(packet["entry"]["process_exit_status"]) is not int
            or packet["entry"]["process_exit_status"] != 0):
        raise ValueError("unsupported local-binding entry or exit contract")
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 4:
        raise ValueError("single binding requires bind, read, decimal append and newline/flush")
    bind, read, append, finish = operations
    if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
            or bind["operation"] != "local.bind_i32_literal"
            or bind["effects"] != ["bind_single_i32_literal"]):
        raise ValueError("first operation must bind one i32 literal")
    binding = bind["operand"]
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if (not isinstance(binding, dict)
            or set(binding) != {"binding_id", "name", "scope", "type", "value"}
            or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
            or not _valid_binding_name(binding["name"])
            or type(binding["scope"]) is not str or binding["scope"] not in ("module", "entry-block")
            or binding["type"] != "signed-i32" or type(binding["value"]) is not int
            or not minimum <= binding["value"] <= maximum):
        raise ValueError("binding must be one named, scoped signed-i32 literal")
    if (not isinstance(read, dict) or set(read) != {"operation", "operand", "effects"}
            or read["operation"] != "local.read_i32"
            or read["effects"] != ["read_bound_i32"]):
        raise ValueError("second operation must read the bound i32 value")
    reference = read["operand"]
    if (not isinstance(reference, dict)
            or set(reference) != {"binding_id", "name", "scope", "type"}
            or type(reference["binding_id"]) is not int or reference["binding_id"] != 0
            or not _valid_binding_name(reference["name"])
            or reference["name"] != binding["name"]
            or type(reference["scope"]) is not str or reference["scope"] != binding["scope"]
            or type(reference["type"]) is not str or reference["type"] != "signed-i32"):
        raise ValueError("read must refer to the exact binding identity")
    if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
            or append["operation"] != "stdout.append_decimal"
            or append["effects"] != ["format_base10", "append_text"]):
        raise ValueError("third operation must append the decimal read value")
    append_operand = append["operand"]
    if (not isinstance(append_operand, dict) or set(append_operand) != {"type", "result_of"}
            or append_operand["type"] != "decimal-i32-result"
            or type(append_operand["result_of"]) is not int or append_operand["result_of"] != 1):
        raise ValueError("decimal output must reference the exact binding read")
    if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
            or finish["operation"] != "stdout.newline_flush"
            or finish["operand"] != {"type": "line-terminator", "value": "\n"}
            or finish["effects"] != NEWLINE_EFFECTS):
        raise ValueError("final operation must append one newline and flush stdout")
    return packet


def make_i32_local_binding_packet(value: int, *, name: str, scope: str) -> dict[str, Any]:
    """Build v3 IR retaining one binding, its one read and exact dependency identity."""
    if type(value) is not int:
        return _partial("I32_LOCAL_BINDING_LITERAL_INVALID", schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION)
    if not -(2 ** 31) <= value <= 2 ** 31 - 1:
        return _partial("I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE",
                        schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION)
    if not _valid_binding_name(name):
        return _partial("I32_LOCAL_BINDING_READ_UNRESOLVED", schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION)
    if type(scope) is not str or scope not in ("module", "entry-block"):
        return _partial("I32_LOCAL_BINDING_SCOPE_UNSUPPORTED",
                        schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION)
    packet = {"schema": SCHEMA, "schema_version": I32_LOCAL_BINDING_SCHEMA_VERSION,
              "status": "READY", "target": dict(TARGET),
              "entry": {"process_exit_status": 0}, "operations": [
                  {"operation": "local.bind_i32_literal",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "value": value},
                   "effects": ["bind_single_i32_literal"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope, "type": "signed-i32"},
                   "effects": ["read_bound_i32"]},
                  {"operation": "stdout.append_decimal",
                   "operand": {"type": "decimal-i32-result", "result_of": 1},
                   "effects": ["format_base10", "append_text"]},
                  {"operation": "stdout.newline_flush",
                   "operand": {"type": "line-terminator", "value": "\n"},
                   "effects": list(NEWLINE_EFFECTS)}], "unknowns": []}
    return verify_semantic_ir(packet)


def _verify_i32_binding_add_ir(packet: dict[str, Any]) -> dict[str, Any]:
    """Validate one immutable binding, one read, one checked read-plus-literal and output."""
    if packet["status"] != "READY" or packet["unknowns"] != []:
        raise ValueError("ready binding-add IR cannot contain unknowns")
    if (not isinstance(packet["entry"], dict) or set(packet["entry"]) != {"process_exit_status"}
            or type(packet["entry"]["process_exit_status"]) is not int
            or packet["entry"]["process_exit_status"] != 0):
        raise ValueError("unsupported binding-add exit contract")
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 5:
        raise ValueError("binding-add requires bind, read, add, decimal output and newline/flush")
    bind, read, add, append, finish = operations
    if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
            or bind["operation"] != "local.bind_i32_literal"
            or bind["effects"] != ["bind_single_i32_literal"]):
        raise ValueError("first operation must bind one i32 literal")
    binding = bind["operand"]
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if (not isinstance(binding, dict)
            or set(binding) != {"binding_id", "name", "scope", "type", "value"}
            or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
            or not _valid_binding_name(binding["name"])
            or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
            or type(binding["type"]) is not str or binding["type"] != "signed-i32"
            or type(binding["value"]) is not int
            or not minimum <= binding["value"] <= maximum):
        raise ValueError("binding must be one named, scoped signed-i32 literal")
    if (not isinstance(read, dict) or set(read) != {"operation", "operand", "effects"}
            or read["operation"] != "local.read_i32" or read["effects"] != ["read_bound_i32"]):
        raise ValueError("second operation must read the exact binding")
    reference = read["operand"]
    if (not isinstance(reference, dict)
            or set(reference) != {"binding_id", "name", "scope", "type"}
            or type(reference["binding_id"]) is not int or reference["binding_id"] != binding["binding_id"]
            or not _valid_binding_name(reference["name"]) or reference["name"] != binding["name"]
            or type(reference["scope"]) is not str or reference["scope"] != binding["scope"]
            or type(reference["type"]) is not str or reference["type"] != "signed-i32"):
        raise ValueError("read must preserve exact binding identity")
    if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
            or add["operation"] != "integer.add_i32"
            or add["effects"] != ["checked_signed_i32_add"]):
        raise ValueError("third operation must be checked signed-i32 addition")
    add_operand = add["operand"]
    if (not isinstance(add_operand, dict)
            or set(add_operand) != {"type", "read_result_of", "literal"}
            or add_operand["type"] != "signed-i32-read-plus-literal"
            or type(add_operand["read_result_of"]) is not int or add_operand["read_result_of"] != 1
            or type(add_operand["literal"]) is not int
            or not minimum <= add_operand["literal"] <= maximum
            or not minimum <= binding["value"] + add_operand["literal"] <= maximum):
        raise ValueError("addition must reference the prior read and fit signed i32")
    if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
            or append["operation"] != "stdout.append_decimal"
            or append["effects"] != ["format_base10", "append_text"]):
        raise ValueError("decimal output must reference the exact add result")
    append_operand = append["operand"]
    if (not isinstance(append_operand, dict)
            or set(append_operand) != {"type", "result_of"}
            or type(append_operand["type"]) is not str
            or append_operand["type"] != "decimal-i32-result"
            or type(append_operand["result_of"]) is not int
            or append_operand["result_of"] != 2):
        raise ValueError("decimal output must reference the exact add result")
    if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
            or finish["operation"] != "stdout.newline_flush"
            or finish["operand"] != {"type": "line-terminator", "value": "\n"}
            or finish["effects"] != NEWLINE_EFFECTS):
        raise ValueError("final operation must append newline and flush")
    return packet


def make_i32_binding_add_packet(value: int, literal: int, *, name: str, scope: str) -> dict[str, Any]:
    """Build the composable bind/read/add/output operation sequence."""
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if type(value) is not int or type(literal) is not int:
        return _partial("I32_BINDING_ADD_LITERAL_INVALID", schema_version=I32_BINDING_ADD_SCHEMA_VERSION)
    if not minimum <= value <= maximum or not minimum <= literal <= maximum:
        return _partial("I32_BINDING_ADD_LITERAL_INVALID", schema_version=I32_BINDING_ADD_SCHEMA_VERSION)
    if not minimum <= value + literal <= maximum:
        return _partial("I32_BINDING_ADD_RESULT_OVERFLOW", schema_version=I32_BINDING_ADD_SCHEMA_VERSION)
    if not _valid_binding_name(name) or type(scope) is not str or scope not in {"module", "entry-block"}:
        return _partial("I32_BINDING_ADD_SHAPE_UNSUPPORTED", schema_version=I32_BINDING_ADD_SCHEMA_VERSION)
    packet = {"schema": SCHEMA, "schema_version": I32_BINDING_ADD_SCHEMA_VERSION, "status": "READY",
              "target": dict(TARGET), "entry": {"process_exit_status": 0},
              "operations": [
                  {"operation": "local.bind_i32_literal",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "value": value},
                   "effects": ["bind_single_i32_literal"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope, "type": "signed-i32"},
                   "effects": ["read_bound_i32"]},
                  {"operation": "integer.add_i32",
                   "operand": {"type": "signed-i32-read-plus-literal", "read_result_of": 1,
                               "literal": literal},
                   "effects": ["checked_signed_i32_add"]},
                  {"operation": "stdout.append_decimal",
                   "operand": {"type": "decimal-i32-result", "result_of": 2},
                   "effects": ["format_base10", "append_text"]},
                  {"operation": "stdout.newline_flush",
                   "operand": {"type": "line-terminator", "value": "\n"},
                   "effects": list(NEWLINE_EFFECTS)}], "unknowns": []}
    return verify_semantic_ir(packet)


def _verify_i32_condition_ir(packet: dict[str, Any]) -> dict[str, Any]:
    """Validate one immutable binding, strict greater-than and two decimal branches."""
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 4:
        raise ValueError("condition IR requires bind, read, compare and if/else output")
    bind, read, compare, branch = operations
    binding = bind.get("operand") if isinstance(bind, dict) else None
    reference = read.get("operand") if isinstance(read, dict) else None
    condition = compare.get("operand") if isinstance(compare, dict) else None
    branch_operand = branch.get("operand") if isinstance(branch, dict) else None
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
            or bind["operation"] != "local.bind_i32_literal"
            or bind["effects"] != ["bind_immutable_i32_literal"]
            or not isinstance(binding, dict)
            or set(binding) != {"binding_id", "name", "scope", "type", "value"}
            or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
            or not _valid_binding_name(binding["name"])
            or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
            or type(binding["type"]) is not str or binding["type"] != "signed-i32"
            or type(binding["value"]) is not int or not minimum <= binding["value"] <= maximum):
        raise ValueError("condition IR requires one immutable signed-i32 binding")
    if (not isinstance(read, dict) or set(read) != {"operation", "operand", "effects"}
            or read["operation"] != "local.read_i32" or read["effects"] != ["read_bound_i32"]
            or not isinstance(reference, dict)
            or set(reference) != {"binding_id", "name", "scope", "type"}
            or type(reference["binding_id"]) is not int or reference["binding_id"] != 0
            or type(reference["name"]) is not str or reference["name"] != binding["name"]
            or type(reference["scope"]) is not str or reference["scope"] != binding["scope"]
            or type(reference["type"]) is not str or reference["type"] != "signed-i32"):
        raise ValueError("condition IR read must reference the exact binding")
    if (not isinstance(compare, dict) or set(compare) != {"operation", "operand", "effects"}
            or compare["operation"] != "integer.compare_gt_i32"
            or compare["effects"] != ["compare_signed_i32_gt"]
            or not isinstance(condition, dict)
            or set(condition) != {"type", "operator", "read_result_of", "literal"}
            or type(condition["type"]) is not str or condition["type"] != "signed-i32-comparison"
            or type(condition["operator"]) is not str or condition["operator"] != ">"
            or type(condition["read_result_of"]) is not int or condition["read_result_of"] != 1
            or type(condition["literal"]) is not int or not minimum <= condition["literal"] <= maximum):
        raise ValueError("condition IR comparison must be exact signed-i32 greater-than")
    branch_effects = ["select_then_or_else_branch", "format_base10", "append_text",
                      "append_line_terminator", "flush_stdout"]
    if (not isinstance(branch, dict) or set(branch) != {"operation", "operand", "effects"}
            or branch["operation"] != "control.if_else_stdout_i32"
            or branch["effects"] != branch_effects
            or not isinstance(branch_operand, dict)
            or set(branch_operand) != {"type", "condition_result_of", "then", "else"}
            or type(branch_operand["type"]) is not str
            or branch_operand["type"] != "if-else-decimal-i32-output"
            or type(branch_operand["condition_result_of"]) is not int
            or branch_operand["condition_result_of"] != 2):
        raise ValueError("condition IR branch must depend on the exact comparison")
    for arm_name in ("then", "else"):
        arm = branch_operand[arm_name]
        if (not isinstance(arm, dict) or set(arm) != {"type", "value"}
                or type(arm["type"]) is not str or arm["type"] != "signed-i32-literal"
                or type(arm["value"]) is not int or not minimum <= arm["value"] <= maximum):
            raise ValueError("both condition branches must provide one signed-i32 output literal")
    return packet


def make_i32_condition_packet(value: int, comparison_literal: int, then_value: int, else_value: int,
                              *, name: str, scope: str) -> dict[str, Any]:
    """Build the supported signed-i32 greater-than if/else output sequence."""
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    values = (value, comparison_literal, then_value, else_value)
    if any(type(number) is not int for number in values):
        return _partial("I32_CONDITION_TYPE_UNSUPPORTED", schema_version=I32_CONDITION_SCHEMA_VERSION)
    if any(not minimum <= number <= maximum for number in values):
        return _partial("I32_CONDITION_LITERAL_INVALID", schema_version=I32_CONDITION_SCHEMA_VERSION)
    if not _valid_binding_name(name) or type(scope) is not str or scope not in {"module", "entry-block"}:
        return _partial("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED",
                        schema_version=I32_CONDITION_SCHEMA_VERSION)
    packet = {"schema": SCHEMA, "schema_version": I32_CONDITION_SCHEMA_VERSION, "status": "READY",
              "target": dict(TARGET), "entry": {"process_exit_status": 0},
              "operations": [
                  {"operation": "local.bind_i32_literal",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "value": value},
                   "effects": ["bind_immutable_i32_literal"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope, "type": "signed-i32"},
                   "effects": ["read_bound_i32"]},
                  {"operation": "integer.compare_gt_i32",
                   "operand": {"type": "signed-i32-comparison", "operator": ">",
                               "read_result_of": 1, "literal": comparison_literal},
                   "effects": ["compare_signed_i32_gt"]},
                  {"operation": "control.if_else_stdout_i32",
                   "operand": {"type": "if-else-decimal-i32-output", "condition_result_of": 2,
                               "then": {"type": "signed-i32-literal", "value": then_value},
                               "else": {"type": "signed-i32-literal", "value": else_value}},
                   "effects": ["select_then_or_else_branch", "format_base10", "append_text",
                               "append_line_terminator", "flush_stdout"]}], "unknowns": []}
    return verify_semantic_ir(packet)


def _i32_loop_bounds_are_safe(start: int, bound: int, step: int) -> bool:
    if step <= 0:
        return False
    iterations = ((bound - start + step - 1) // step) if start < bound else 0
    return iterations <= I32_LOOP_MAX_ITERATIONS and start + iterations * step <= 2 ** 31 - 1


def _verify_i32_loop_ir(packet: dict[str, Any]) -> dict[str, Any]:
    """Validate one bounded mutable counter loop template, never an unrolled trace."""
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 11:
        raise ValueError("loop IR requires binding, condition, body, update, back-edge and exit")
    bind, condition_read, compare, loop_test, body_read, append, newline, add, assign, back_edge, loop_exit = operations
    binding = bind.get("operand") if isinstance(bind, dict) else None
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
            or bind["operation"] != "local.bind_i32_mutable_literal"
            or bind["effects"] != ["bind_mutable_i32_literal"]
            or not isinstance(binding, dict)
            or set(binding) != {"binding_id", "name", "scope", "type", "value"}
            or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
            or not _valid_binding_name(binding["name"])
            or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
            or type(binding["type"]) is not str or binding["type"] != "signed-i32"
            or type(binding["value"]) is not int or not 0 <= binding["value"] <= maximum):
        raise ValueError("loop IR requires one mutable signed-i32 binding")

    def exact_read(operation: Any, purpose: str) -> bool:
        return (isinstance(operation, dict) and set(operation) == {"operation", "operand", "effects"}
                and operation["operation"] == "local.read_i32" and operation["effects"] == ["read_bound_i32"]
                and isinstance(operation["operand"], dict)
                and set(operation["operand"]) == {"binding_id", "name", "scope", "type", "purpose", "loop_id"}
                and type(operation["operand"]["binding_id"]) is int and operation["operand"]["binding_id"] == 0
                and type(operation["operand"]["name"]) is str and operation["operand"]["name"] == binding["name"]
                and type(operation["operand"]["scope"]) is str and operation["operand"]["scope"] == binding["scope"]
                and type(operation["operand"]["type"]) is str and operation["operand"]["type"] == "signed-i32"
                and type(operation["operand"]["purpose"]) is str and operation["operand"]["purpose"] == purpose
                and type(operation["operand"]["loop_id"]) is int and operation["operand"]["loop_id"] == 0)

    if not exact_read(condition_read, "loop-condition") or not exact_read(body_read, "loop-body"):
        raise ValueError("loop reads must reference the exact mutable binding and purpose")
    condition = compare.get("operand") if isinstance(compare, dict) else None
    if (not isinstance(compare, dict) or set(compare) != {"operation", "operand", "effects"}
            or compare["operation"] != "integer.compare_lt_i32"
            or compare["effects"] != ["compare_signed_i32_lt"]
            or not isinstance(condition, dict)
            or set(condition) != {"type", "operator", "read_result_of", "literal"}
            or type(condition["type"]) is not str or condition["type"] != "signed-i32-comparison"
            or type(condition["operator"]) is not str or condition["operator"] != "<"
            or type(condition["read_result_of"]) is not int or condition["read_result_of"] != 1
            or type(condition["literal"]) is not int or not 0 <= condition["literal"] <= maximum):
        raise ValueError("loop condition must be exact signed-i32 less-than")
    bound, step = condition["literal"], None
    header = loop_test.get("operand") if isinstance(loop_test, dict) else None
    if (not isinstance(loop_test, dict) or set(loop_test) != {"operation", "operand", "effects"}
            or loop_test["operation"] != "control.while_test"
            or loop_test["effects"] != ["enter_body_if_true", "exit_if_false", "enforce_iteration_cap"]
            or not isinstance(header, dict)
            or set(header) != {"loop_id", "condition_result_of", "body_start_operation",
                               "back_edge_operation", "exit_operation", "max_iterations"}
            or any(type(header[key]) is not int for key in header)
            or header != {"loop_id": 0, "condition_result_of": 2, "body_start_operation": 4,
                          "back_edge_operation": 9, "exit_operation": 10,
                          "max_iterations": I32_LOOP_MAX_ITERATIONS}):
        raise ValueError("loop control must use the exact finite loop header")
    append_operand = append.get("operand") if isinstance(append, dict) else None
    if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
            or append["operation"] != "stdout.append_decimal"
            or not isinstance(append_operand, dict)
            or set(append_operand) != {"type", "result_of"}
            or type(append_operand["type"]) is not str or append_operand["type"] != "decimal-i32-result"
            or type(append_operand["result_of"]) is not int or append_operand["result_of"] != 4
            or append["effects"] != ["format_base10", "append_text"]
            or not isinstance(newline, dict) or set(newline) != {"operation", "operand", "effects"}
            or newline["operation"] != "stdout.newline_flush"
            or newline["operand"] != {"type": "line-terminator", "value": "\n"}
            or newline["effects"] != NEWLINE_EFFECTS):
        raise ValueError("loop body must append the current read then newline/flush")
    add_operand = add.get("operand") if isinstance(add, dict) else None
    if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
            or add["operation"] != "integer.add_i32"
            or add["effects"] != ["checked_signed_i32_add"]
            or not isinstance(add_operand, dict)
            or set(add_operand) != {"type", "read_result_of", "literal"}
            or type(add_operand["type"]) is not str or add_operand["type"] != "signed-i32-read-plus-literal"
            or type(add_operand["read_result_of"]) is not int or add_operand["read_result_of"] != 4
            or type(add_operand["literal"]) is not int or not 1 <= add_operand["literal"] <= maximum):
        raise ValueError("loop update must add one positive signed-i32 literal to the body read")
    step = add_operand["literal"]
    assignment = assign.get("operand") if isinstance(assign, dict) else None
    if (not isinstance(assign, dict) or set(assign) != {"operation", "operand", "effects"}
            or assign["operation"] != "local.assign_i32"
            or assign["effects"] != ["update_mutable_i32_binding"]
            or not isinstance(assignment, dict)
            or set(assignment) != {"binding_id", "name", "scope", "type", "result_of"}
            or type(assignment["binding_id"]) is not int or assignment["binding_id"] != 0
            or type(assignment["name"]) is not str or assignment["name"] != binding["name"]
            or type(assignment["scope"]) is not str or assignment["scope"] != binding["scope"]
            or type(assignment["type"]) is not str or assignment["type"] != "signed-i32"
            or type(assignment["result_of"]) is not int or assignment["result_of"] != 7):
        raise ValueError("loop update assignment must target the exact mutable binding")
    back_edge_operand = back_edge.get("operand") if isinstance(back_edge, dict) else None
    exit_operand = loop_exit.get("operand") if isinstance(loop_exit, dict) else None
    if (not isinstance(back_edge, dict) or set(back_edge) != {"operation", "operand", "effects"}
            or back_edge["operation"] != "control.loop_back_edge"
            or not isinstance(back_edge_operand, dict)
            or set(back_edge_operand) != {"loop_id", "target_operation"}
            or any(type(value) is not int for value in back_edge_operand.values())
            or back_edge_operand != {"loop_id": 0, "target_operation": 1}
            or back_edge["effects"] != ["repeat_condition"]
            or not isinstance(loop_exit, dict) or set(loop_exit) != {"operation", "operand", "effects"}
            or loop_exit["operation"] != "control.loop_exit"
            or not isinstance(exit_operand, dict)
            or set(exit_operand) != {"loop_id", "condition_result_of"}
            or any(type(value) is not int for value in exit_operand.values())
            or exit_operand != {"loop_id": 0, "condition_result_of": 2}
            or loop_exit["effects"] != ["exit_loop"]):
        raise ValueError("loop must preserve the condition back-edge and false exit")
    if not _i32_loop_bounds_are_safe(binding["value"], bound, step):
        raise ValueError("loop iteration cap or signed-i32 update safety is violated")
    return packet


def _verify_i32_branch_loop_ir(packet: dict[str, Any]) -> dict[str, Any]:
    """Validate one reusable GT branch nested in a bounded mutable-i32 loop."""
    operations = packet["operations"]
    if not isinstance(operations, list) or len(operations) != 11:
        raise ValueError("composed loop requires binding, tests, branch, update and control edges")
    (bind, condition_read, loop_compare, loop_test, body_read, branch_compare,
     branch, add, assign, back_edge, loop_exit) = operations
    maximum, minimum = 2 ** 31 - 1, -(2 ** 31)
    binding = bind.get("operand") if isinstance(bind, dict) else None
    if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
            or bind["operation"] != "local.bind_i32_mutable_literal"
            or bind["effects"] != ["bind_mutable_i32_literal"]
            or not isinstance(binding, dict)
            or set(binding) != {"binding_id", "name", "scope", "type", "value"}
            or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
            or not _valid_binding_name(binding["name"])
            or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
            or type(binding["type"]) is not str or binding["type"] != "signed-i32"
            or type(binding["value"]) is not int or not 0 <= binding["value"] <= maximum):
        raise ValueError("composition requires one mutable nonnegative signed-i32 binding")

    def exact_read(operation: Any, purpose: str) -> bool:
        operand = operation.get("operand") if isinstance(operation, dict) else None
        return (isinstance(operation, dict) and set(operation) == {"operation", "operand", "effects"}
                and operation["operation"] == "local.read_i32"
                and operation["effects"] == ["read_bound_i32"]
                and isinstance(operand, dict)
                and set(operand) == {"binding_id", "name", "scope", "type", "purpose", "loop_id"}
                and type(operand["binding_id"]) is int and operand["binding_id"] == 0
                and type(operand["name"]) is str and operand["name"] == binding["name"]
                and type(operand["scope"]) is str and operand["scope"] == binding["scope"]
                and type(operand["type"]) is str and operand["type"] == "signed-i32"
                and type(operand["purpose"]) is str and operand["purpose"] == purpose
                and type(operand["loop_id"]) is int and operand["loop_id"] == 0)
    if not exact_read(condition_read, "loop-condition") or not exact_read(body_read, "loop-body"):
        raise ValueError("composition reads must preserve exact binding identity and purpose")

    def exact_compare(operation: Any, *, name: str, ref: int, literal_min: int,
                      literal_max: int, operator: str, effects: list[str]) -> int:
        operand = operation.get("operand") if isinstance(operation, dict) else None
        if (not isinstance(operation, dict) or set(operation) != {"operation", "operand", "effects"}
                or operation["operation"] != name or operation["effects"] != effects
                or not isinstance(operand, dict)
                or set(operand) != {"type", "operator", "read_result_of", "literal"}
                or type(operand["type"]) is not str or operand["type"] != "signed-i32-comparison"
                or type(operand["operator"]) is not str or operand["operator"] != operator
                or type(operand["read_result_of"]) is not int or operand["read_result_of"] != ref
                or type(operand["literal"]) is not int
                or not literal_min <= operand["literal"] <= literal_max):
            raise ValueError("composition comparison is malformed or has an invalid dependency")
        return operand["literal"]
    bound = exact_compare(loop_compare, name="integer.compare_lt_i32", ref=1,
                          literal_min=0, literal_max=maximum, operator="<",
                          effects=["compare_signed_i32_lt"])
    threshold = exact_compare(branch_compare, name="integer.compare_gt_i32", ref=4,
                              literal_min=minimum, literal_max=maximum, operator=">",
                              effects=["compare_signed_i32_gt"])

    header = loop_test.get("operand") if isinstance(loop_test, dict) else None
    expected_header = {"loop_id": 0, "condition_result_of": 2, "body_start_operation": 4,
                       "back_edge_operation": 9, "exit_operation": 10,
                       "max_iterations": I32_LOOP_MAX_ITERATIONS}
    if (not isinstance(loop_test, dict) or set(loop_test) != {"operation", "operand", "effects"}
            or loop_test["operation"] != "control.while_test"
            or loop_test["effects"] != ["enter_body_if_true", "exit_if_false", "enforce_iteration_cap"]
            or not isinstance(header, dict) or set(header) != set(expected_header)
            or any(type(header[key]) is not int for key in expected_header) or header != expected_header):
        raise ValueError("composition loop control edges or cap are invalid")

    branch_operand = branch.get("operand") if isinstance(branch, dict) else None
    if (not isinstance(branch, dict) or set(branch) != {"operation", "operand", "effects"}
            or branch["operation"] != "control.if_else_stdout_i32"
            or branch["effects"] != ["select_then_or_else_branch", "format_base10", "append_text",
                                     "append_line_terminator", "flush_stdout"]
            or not isinstance(branch_operand, dict)
            or set(branch_operand) != {"type", "condition_result_of", "then", "else"}
            or type(branch_operand["type"]) is not str
            or branch_operand["type"] != "if-else-decimal-i32-output"
            or type(branch_operand["condition_result_of"]) is not int
            or branch_operand["condition_result_of"] != 5):
        raise ValueError("composition branch must depend on its exact GT comparison")
    for arm in ("then", "else"):
        value = branch_operand[arm]
        if (not isinstance(value, dict) or set(value) != {"type", "value"}
                or type(value["type"]) is not str or value["type"] != "signed-i32-literal"
                or type(value["value"]) is not int or not minimum <= value["value"] <= maximum):
            raise ValueError("composition branches require exact signed-i32 literal outputs")

    update = add.get("operand") if isinstance(add, dict) else None
    if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
            or add["operation"] != "integer.add_i32" or add["effects"] != ["checked_signed_i32_add"]
            or not isinstance(update, dict)
            or set(update) != {"type", "read_result_of", "literal"}
            or type(update["type"]) is not str or update["type"] != "signed-i32-read-plus-literal"
            or type(update["read_result_of"]) is not int or update["read_result_of"] != 4
            or type(update["literal"]) is not int or not 1 <= update["literal"] <= maximum):
        raise ValueError("composition update must add a positive i32 step to the body read")
    assignment = assign.get("operand") if isinstance(assign, dict) else None
    if (not isinstance(assign, dict) or set(assign) != {"operation", "operand", "effects"}
            or assign["operation"] != "local.assign_i32"
            or assign["effects"] != ["update_mutable_i32_binding"]
            or not isinstance(assignment, dict)
            or set(assignment) != {"binding_id", "name", "scope", "type", "result_of"}
            or type(assignment["binding_id"]) is not int or assignment["binding_id"] != 0
            or type(assignment["name"]) is not str or assignment["name"] != binding["name"]
            or type(assignment["scope"]) is not str or assignment["scope"] != binding["scope"]
            or type(assignment["type"]) is not str or assignment["type"] != "signed-i32"
            or type(assignment["result_of"]) is not int or assignment["result_of"] != 7):
        raise ValueError("composition update must assign the exact mutable binding")
    back_operand = back_edge.get("operand") if isinstance(back_edge, dict) else None
    exit_operand = loop_exit.get("operand") if isinstance(loop_exit, dict) else None
    if (not isinstance(back_edge, dict) or set(back_edge) != {"operation", "operand", "effects"}
            or back_edge["operation"] != "control.loop_back_edge"
            or not isinstance(back_operand, dict) or set(back_operand) != {"loop_id", "target_operation"}
            or any(type(value) is not int for value in back_operand.values())
            or back_operand != {"loop_id": 0, "target_operation": 1}
            or back_edge["effects"] != ["repeat_condition"]
            or not isinstance(loop_exit, dict) or set(loop_exit) != {"operation", "operand", "effects"}
            or loop_exit["operation"] != "control.loop_exit"
            or not isinstance(exit_operand, dict) or set(exit_operand) != {"loop_id", "condition_result_of"}
            or any(type(value) is not int for value in exit_operand.values())
            or exit_operand != {"loop_id": 0, "condition_result_of": 2}
            or loop_exit["effects"] != ["exit_loop"]):
        raise ValueError("composition back-edge or loop exit is malformed")
    start, step = binding["value"], update["literal"]
    if not _i32_loop_bounds_are_safe(start, bound, step):
        raise ValueError("composition exceeds iteration cap or i32 update range")
    # The branch literal was validated above; retain explicit access to require both values.
    if type(threshold) is not int:
        raise ValueError("composition branch threshold is invalid")
    return packet


def make_i32_branch_loop_packet(start: int, bound: int, step: int, threshold: int,
                                then_value: int, else_value: int, *, name: str, scope: str) -> dict[str, Any]:
    """Compose one checked counted loop with one GT branch and branch-specific output."""
    values = (start, bound, step, threshold, then_value, else_value)
    minimum, maximum = -(2 ** 31), 2 ** 31 - 1
    if any(type(value) is not int for value in values):
        return _partial("I32_BRANCH_LOOP_TYPE_UNSUPPORTED", schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)
    if (not 0 <= start <= maximum or not 0 <= bound <= maximum
            or not minimum <= threshold <= maximum
            or not minimum <= then_value <= maximum or not minimum <= else_value <= maximum):
        return _partial("I32_BRANCH_LOOP_LITERAL_INVALID", schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)
    if not 1 <= step <= maximum:
        return _partial("I32_BRANCH_LOOP_LITERAL_INVALID", schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)
    iterations = ((bound - start + step - 1) // step) if start < bound else 0
    if iterations > I32_LOOP_MAX_ITERATIONS:
        return _partial("I32_BRANCH_LOOP_ITERATION_LIMIT", schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)
    if start + iterations * step > maximum:
        return _partial("I32_BRANCH_LOOP_UPDATE_OVERFLOW", schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)
    if not _valid_binding_name(name) or type(scope) is not str or scope not in {"module", "entry-block"}:
        return _partial("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED",
                        schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)
    packet = {"schema": SCHEMA, "schema_version": I32_BRANCH_LOOP_SCHEMA_VERSION, "status": "READY",
              "target": dict(TARGET), "entry": {"process_exit_status": 0}, "operations": [
                  {"operation": "local.bind_i32_mutable_literal",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "value": start},
                   "effects": ["bind_mutable_i32_literal"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope, "type": "signed-i32",
                               "purpose": "loop-condition", "loop_id": 0},
                   "effects": ["read_bound_i32"]},
                  {"operation": "integer.compare_lt_i32",
                   "operand": {"type": "signed-i32-comparison", "operator": "<",
                               "read_result_of": 1, "literal": bound},
                   "effects": ["compare_signed_i32_lt"]},
                  {"operation": "control.while_test",
                   "operand": {"loop_id": 0, "condition_result_of": 2, "body_start_operation": 4,
                               "back_edge_operation": 9, "exit_operation": 10,
                               "max_iterations": I32_LOOP_MAX_ITERATIONS},
                   "effects": ["enter_body_if_true", "exit_if_false", "enforce_iteration_cap"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope, "type": "signed-i32",
                               "purpose": "loop-body", "loop_id": 0},
                   "effects": ["read_bound_i32"]},
                  {"operation": "integer.compare_gt_i32",
                   "operand": {"type": "signed-i32-comparison", "operator": ">",
                               "read_result_of": 4, "literal": threshold},
                   "effects": ["compare_signed_i32_gt"]},
                  {"operation": "control.if_else_stdout_i32",
                   "operand": {"type": "if-else-decimal-i32-output", "condition_result_of": 5,
                               "then": {"type": "signed-i32-literal", "value": then_value},
                               "else": {"type": "signed-i32-literal", "value": else_value}},
                   "effects": ["select_then_or_else_branch", "format_base10", "append_text",
                               "append_line_terminator", "flush_stdout"]},
                  {"operation": "integer.add_i32",
                   "operand": {"type": "signed-i32-read-plus-literal", "read_result_of": 4,
                               "literal": step},
                   "effects": ["checked_signed_i32_add"]},
                  {"operation": "local.assign_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "result_of": 7},
                   "effects": ["update_mutable_i32_binding"]},
                  {"operation": "control.loop_back_edge",
                   "operand": {"loop_id": 0, "target_operation": 1}, "effects": ["repeat_condition"]},
                  {"operation": "control.loop_exit",
                   "operand": {"loop_id": 0, "condition_result_of": 2}, "effects": ["exit_loop"]}],
              "unknowns": []}
    return verify_semantic_ir(packet)


def make_i32_counted_loop_packet(start: int, bound: int, step: int, *, name: str, scope: str) -> dict[str, Any]:
    """Build one bounded ``while counter < bound`` template with a mutable i32 counter."""
    values = (start, bound, step)
    if any(type(value) is not int for value in values):
        return _partial("I32_LOOP_TYPE_UNSUPPORTED", schema_version=I32_LOOP_SCHEMA_VERSION)
    if start < 0 or bound < 0 or start > 2 ** 31 - 1 or bound > 2 ** 31 - 1:
        return _partial("I32_LOOP_LITERAL_INVALID", schema_version=I32_LOOP_SCHEMA_VERSION)
    if step <= 0:
        return _partial("I32_LOOP_STEP_UNSUPPORTED", schema_version=I32_LOOP_SCHEMA_VERSION)
    if step > 2 ** 31 - 1:
        return _partial("I32_LOOP_LITERAL_INVALID", schema_version=I32_LOOP_SCHEMA_VERSION)
    iterations = ((bound - start + step - 1) // step) if start < bound else 0
    if iterations > I32_LOOP_MAX_ITERATIONS:
        return _partial("I32_LOOP_ITERATION_LIMIT", schema_version=I32_LOOP_SCHEMA_VERSION)
    if start + iterations * step > 2 ** 31 - 1:
        return _partial("I32_LOOP_UPDATE_OVERFLOW", schema_version=I32_LOOP_SCHEMA_VERSION)
    if not _valid_binding_name(name) or type(scope) is not str or scope not in {"module", "entry-block"}:
        return _partial("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", schema_version=I32_LOOP_SCHEMA_VERSION)
    packet = {"schema": SCHEMA, "schema_version": I32_LOOP_SCHEMA_VERSION, "status": "READY",
              "target": dict(TARGET), "entry": {"process_exit_status": 0}, "operations": [
                  {"operation": "local.bind_i32_mutable_literal",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "value": start},
                   "effects": ["bind_mutable_i32_literal"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "purpose": "loop-condition", "loop_id": 0},
                   "effects": ["read_bound_i32"]},
                  {"operation": "integer.compare_lt_i32",
                   "operand": {"type": "signed-i32-comparison", "operator": "<",
                               "read_result_of": 1, "literal": bound},
                   "effects": ["compare_signed_i32_lt"]},
                  {"operation": "control.while_test",
                   "operand": {"loop_id": 0, "condition_result_of": 2,
                               "body_start_operation": 4, "back_edge_operation": 9,
                               "exit_operation": 10, "max_iterations": I32_LOOP_MAX_ITERATIONS},
                   "effects": ["enter_body_if_true", "exit_if_false", "enforce_iteration_cap"]},
                  {"operation": "local.read_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "purpose": "loop-body", "loop_id": 0},
                   "effects": ["read_bound_i32"]},
                  {"operation": "stdout.append_decimal",
                   "operand": {"type": "decimal-i32-result", "result_of": 4},
                   "effects": ["format_base10", "append_text"]},
                  {"operation": "stdout.newline_flush",
                   "operand": {"type": "line-terminator", "value": "\n"},
                   "effects": list(NEWLINE_EFFECTS)},
                  {"operation": "integer.add_i32",
                   "operand": {"type": "signed-i32-read-plus-literal", "read_result_of": 4,
                               "literal": step},
                   "effects": ["checked_signed_i32_add"]},
                  {"operation": "local.assign_i32",
                   "operand": {"binding_id": 0, "name": name, "scope": scope,
                               "type": "signed-i32", "result_of": 7},
                   "effects": ["update_mutable_i32_binding"]},
                  {"operation": "control.loop_back_edge",
                   "operand": {"loop_id": 0, "target_operation": 1},
                   "effects": ["repeat_condition"]},
                  {"operation": "control.loop_exit",
                   "operand": {"loop_id": 0, "condition_result_of": 2},
                   "effects": ["exit_loop"]}], "unknowns": []}
    return verify_semantic_ir(packet)


def partial_semantic_ir(reason: str, *, schema_version: int = SCHEMA_VERSION) -> dict[str, Any]:
    """Create a registered UNKNOWN packet for a source adapter without changing v1 defaults."""
    return verify_semantic_ir(_partial(reason, schema_version=schema_version))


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


__all__ = ["I32_ADD_SCHEMA_VERSION", "I32_LOCAL_BINDING_SCHEMA_VERSION", "SCHEMA", "SCHEMA_VERSION",
           "I32_BINDING_ADD_SCHEMA_VERSION", "I32_CONDITION_SCHEMA_VERSION", "I32_LOOP_SCHEMA_VERSION",
           "I32_BRANCH_LOOP_SCHEMA_VERSION", "I32_LOOP_MAX_ITERATIONS", "TRUSTED_UNKNOWN_REASONS",
           "make_i32_condition_packet", "make_i32_counted_loop_packet", "make_i32_branch_loop_packet",
           "cpp_packet_to_semantic_ir",
           "make_i32_add_packet", "make_i32_binding_add_packet", "make_i32_local_binding_packet",
           "partial_semantic_ir", "verify_semantic_ir"]
