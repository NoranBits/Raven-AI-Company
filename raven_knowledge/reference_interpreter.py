"""Pure reference semantics for the verified neutral console-output IR v1."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from typing import Any

from raven_knowledge.semantic_ir import I32_LOOP_MAX_ITERATIONS, verify_semantic_ir


class ReferenceExecutionError(ValueError):
    """The packet or requested console environment is outside supported IR contracts."""


@dataclass(frozen=True)
class ReferenceEvent:
    kind: str
    value: str | int | bool


@dataclass(frozen=True)
class ReferenceResult:
    stdout: bytes
    stderr: bytes
    process_exit_status: int
    events: tuple[ReferenceEvent, ...]
    output_encoding: str
    newline_mode: str


def _snapshot(packet: Any) -> Any:
    """Freeze a JSON packet before validation and interpretation."""
    active: set[int] = set()

    def exact_json_value(value: Any) -> None:
        value_type = type(value)
        if value is None or value_type in {str, bool, int}:
            return
        if value_type is float:
            if not math.isfinite(value):
                raise ReferenceExecutionError("packet contains a non-finite number")
            return
        if value_type not in {dict, list}:
            raise ReferenceExecutionError("packet contains a non-JSON Python value")
        identity = id(value)
        if identity in active:
            raise ReferenceExecutionError("packet contains a cycle")
        active.add(identity)
        try:
            if value_type is dict:
                for key, child in value.items():
                    if type(key) is not str:
                        raise ReferenceExecutionError("packet object keys must be exact strings")
                    exact_json_value(child)
            else:
                for child in value:
                    exact_json_value(child)
        finally:
            active.remove(identity)

    try:
        exact_json_value(packet)
        encoded = json.dumps(packet, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        return json.loads(encoded)
    except (TypeError, ValueError, RecursionError) as exc:
        if isinstance(exc, ReferenceExecutionError):
            raise
        raise ReferenceExecutionError("packet must be finite JSON data") from exc


def _validate_execution_contract(packet: Any) -> dict[str, Any]:
    """Independently validate the small operational subset after the shared gate."""
    if not isinstance(packet, dict) or set(packet) != {
            "schema", "schema_version", "status", "target", "entry", "operations", "unknowns"}:
        raise ReferenceExecutionError("packet fields are not canonical")
    if (type(packet["schema"]) is not str or packet["schema"] != "raven.semantic-ir"
            or type(packet["schema_version"]) is not int
            or packet["schema_version"] not in {1, 2, 3, 4, 5, 6, 7}):
        raise ReferenceExecutionError("unsupported semantic IR version")
    if packet["status"] != "READY" or packet["unknowns"] != []:
        raise ReferenceExecutionError("reference interpreter accepts READY packets only")
    if packet["target"] != {
            "language": "C++", "standard": "C++20", "program_kind": "standalone-console"}:
        raise ReferenceExecutionError("unsupported execution target")
    entry = packet["entry"]
    if (not isinstance(entry, dict) or set(entry) != {"process_exit_status"}
            or type(entry["process_exit_status"]) is not int or entry["process_exit_status"] != 0):
        raise ReferenceExecutionError("unsupported or inexact process exit status")
    operations = packet["operations"]
    if packet["schema_version"] == 2:
        if not isinstance(operations, list) or len(operations) != 3:
            raise ReferenceExecutionError("i32 addition requires add, decimal append, newline and flush")
        add, append, finish = operations
        if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
                or add["operation"] != "integer.add_i32"
                or add["effects"] != ["checked_signed_i32_add"]):
            raise ReferenceExecutionError("first arithmetic operation is not checked i32 addition")
        operand = add["operand"]
        minimum, maximum = -(2 ** 31), 2 ** 31 - 1
        if (not isinstance(operand, dict) or set(operand) != {"type", "left", "right"}
                or operand["type"] != "signed-i32-literals"
                or type(operand["left"]) is not int or type(operand["right"]) is not int
                or not minimum <= operand["left"] <= maximum
                or not minimum <= operand["right"] <= maximum
                or not minimum <= operand["left"] + operand["right"] <= maximum):
            raise ReferenceExecutionError("addition operands/result do not fit signed i32")
        if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
                or append["operation"] != "stdout.append_decimal"
                or append["effects"] != ["format_base10", "append_text"]):
            raise ReferenceExecutionError("second operation must append the decimal add result")
        append_operand = append["operand"]
        if (not isinstance(append_operand, dict) or set(append_operand) != {"type", "result_of"}
                or append_operand["type"] != "decimal-i32-result"
                or type(append_operand["result_of"]) is not int or append_operand["result_of"] != 0):
            raise ReferenceExecutionError("decimal output must reference the exact integer-add result")
        if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
                or finish["operation"] != "stdout.newline_flush"
                or finish["operand"] != {"type": "line-terminator", "value": "\n"}
                or finish["effects"] != ["append_line_terminator", "flush_stdout"]):
            raise ReferenceExecutionError("final operation must append newline and model a flush")
        return packet
    if packet["schema_version"] == 3:
        if not isinstance(operations, list) or len(operations) != 4:
            raise ReferenceExecutionError("single binding requires bind, read, decimal append and newline/flush")
        bind, read, append, finish = operations
        if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
                or bind["operation"] != "local.bind_i32_literal"
                or bind["effects"] != ["bind_single_i32_literal"]):
            raise ReferenceExecutionError("first operation must bind one i32 literal")
        binding = bind["operand"]
        minimum, maximum = -(2 ** 31), 2 ** 31 - 1
        if (not isinstance(binding, dict)
                or set(binding) != {"binding_id", "name", "scope", "type", "value"}
                or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
                or type(binding["name"]) is not str or not binding["name"].isascii()
                or not binding["name"] or type(binding["scope"]) is not str
                or binding["scope"] not in {"module", "entry-block"}
                or binding["type"] != "signed-i32" or type(binding["value"]) is not int
                or not minimum <= binding["value"] <= maximum):
            raise ReferenceExecutionError("binding must be one named, scoped signed-i32 literal")
        if (not isinstance(read, dict) or set(read) != {"operation", "operand", "effects"}
                or read["operation"] != "local.read_i32" or read["effects"] != ["read_bound_i32"]):
            raise ReferenceExecutionError("second operation must read the bound i32 value")
        reference = read["operand"]
        if (not isinstance(reference, dict)
                or set(reference) != {"binding_id", "name", "scope", "type"}
                or type(reference["binding_id"]) is not int or reference["binding_id"] != 0
                or type(reference["name"]) is not str or not reference["name"]
                or not reference["name"].isascii() or not reference["name"].isidentifier()
                or reference["name"] != binding["name"]
                or type(reference["scope"]) is not str or reference["scope"] != binding["scope"]
                or type(reference["type"]) is not str or reference["type"] != "signed-i32"):
            raise ReferenceExecutionError("read must refer to the exact binding identity")
        if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
                or append["operation"] != "stdout.append_decimal"
                or append["effects"] != ["format_base10", "append_text"]):
            raise ReferenceExecutionError("third operation must append the decimal read value")
        append_operand = append["operand"]
        if (not isinstance(append_operand, dict) or set(append_operand) != {"type", "result_of"}
                or append_operand["type"] != "decimal-i32-result"
                or type(append_operand["result_of"]) is not int or append_operand["result_of"] != 1):
            raise ReferenceExecutionError("decimal output must reference the exact binding read")
        if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
                or finish["operation"] != "stdout.newline_flush"
                or finish["operand"] != {"type": "line-terminator", "value": "\n"}
                or finish["effects"] != ["append_line_terminator", "flush_stdout"]):
            raise ReferenceExecutionError("final operation must append newline and model a flush")
        return packet
    if packet["schema_version"] == 4:
        if not isinstance(operations, list) or len(operations) != 5:
            raise ReferenceExecutionError("binding-add requires bind, read, add, append and finish")
        bind, read, add, append, finish = operations
        binding = bind.get("operand") if isinstance(bind, dict) else None
        reference = read.get("operand") if isinstance(read, dict) else None
        add_operand = add.get("operand") if isinstance(add, dict) else None
        if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
                or bind["operation"] != "local.bind_i32_literal"
                or bind["effects"] != ["bind_single_i32_literal"]
                or not isinstance(binding, dict)
                or set(binding) != {"binding_id", "name", "scope", "type", "value"}
                or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
                or type(binding["name"]) is not str or not binding["name"].isascii()
                or not binding["name"].isidentifier()
                or type(binding["scope"]) is not str
                or binding["scope"] not in {"module", "entry-block"}
                or type(binding["type"]) is not str or binding["type"] != "signed-i32"
                or type(binding["value"]) is not int
                or not -(2 ** 31) <= binding["value"] <= 2 ** 31 - 1):
            raise ReferenceExecutionError("invalid binding operation")
        if (not isinstance(read, dict) or set(read) != {"operation", "operand", "effects"}
                or read["operation"] != "local.read_i32" or read["effects"] != ["read_bound_i32"]
                or not isinstance(reference, dict)
                or set(reference) != {"binding_id", "name", "scope", "type"}
                or type(reference["binding_id"]) is not int or reference["binding_id"] != 0
                or type(reference["name"]) is not str or reference["name"] != binding["name"]
                or type(reference["scope"]) is not str or reference["scope"] != binding["scope"]
                or type(reference["type"]) is not str or reference["type"] != "signed-i32"):
            raise ReferenceExecutionError("read must preserve exact binding identity")
        if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
                or add["operation"] != "integer.add_i32"
                or add["effects"] != ["checked_signed_i32_add"]
                or not isinstance(add_operand, dict)
                or set(add_operand) != {"type", "read_result_of", "literal"}
                or add_operand["type"] != "signed-i32-read-plus-literal"
                or type(add_operand["read_result_of"]) is not int or add_operand["read_result_of"] != 1
                or type(add_operand["literal"]) is not int
                or not -(2 ** 31) <= add_operand["literal"] <= 2 ** 31 - 1
                or not -(2 ** 31) <= binding["value"] + add_operand["literal"] <= 2 ** 31 - 1):
            raise ReferenceExecutionError("invalid checked read-plus-literal operation")
        if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
                or append["operation"] != "stdout.append_decimal"
                or append["effects"] != ["format_base10", "append_text"]):
            raise ReferenceExecutionError("output must reference exact add result")
        append_operand = append["operand"]
        if (not isinstance(append_operand, dict)
                or set(append_operand) != {"type", "result_of"}
                or type(append_operand["type"]) is not str
                or append_operand["type"] != "decimal-i32-result"
                or type(append_operand["result_of"]) is not int
                or append_operand["result_of"] != 2):
            raise ReferenceExecutionError("output must reference exact add result")
        if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
                or finish["operation"] != "stdout.newline_flush"
                or finish["operand"] != {"type": "line-terminator", "value": "\n"}
                or finish["effects"] != ["append_line_terminator", "flush_stdout"]):
            raise ReferenceExecutionError("invalid final newline/flush operation")
        return packet
    if packet["schema_version"] == 5:
        if not isinstance(operations, list) or len(operations) != 4:
            raise ReferenceExecutionError("condition IR requires bind, read, compare and if/else output")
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
                or type(binding["name"]) is not str or not binding["name"].isascii()
                or not binding["name"].isidentifier()
                or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
                or type(binding["type"]) is not str or binding["type"] != "signed-i32"
                or type(binding["value"]) is not int or not minimum <= binding["value"] <= maximum):
            raise ReferenceExecutionError("invalid immutable signed-i32 binding")
        if (not isinstance(read, dict) or set(read) != {"operation", "operand", "effects"}
                or read["operation"] != "local.read_i32" or read["effects"] != ["read_bound_i32"]
                or not isinstance(reference, dict)
                or set(reference) != {"binding_id", "name", "scope", "type"}
                or type(reference["binding_id"]) is not int or reference["binding_id"] != 0
                or type(reference["name"]) is not str or reference["name"] != binding["name"]
                or type(reference["scope"]) is not str or reference["scope"] != binding["scope"]
                or type(reference["type"]) is not str or reference["type"] != "signed-i32"):
            raise ReferenceExecutionError("read must preserve the exact immutable binding identity")
        if (not isinstance(compare, dict) or set(compare) != {"operation", "operand", "effects"}
                or compare["operation"] != "integer.compare_gt_i32"
                or compare["effects"] != ["compare_signed_i32_gt"]
                or not isinstance(condition, dict)
                or set(condition) != {"type", "operator", "read_result_of", "literal"}
                or type(condition["type"]) is not str or condition["type"] != "signed-i32-comparison"
                or type(condition["operator"]) is not str or condition["operator"] != ">"
                or type(condition["read_result_of"]) is not int or condition["read_result_of"] != 1
                or type(condition["literal"]) is not int
                or not minimum <= condition["literal"] <= maximum):
            raise ReferenceExecutionError("comparison must be exact signed-i32 greater-than")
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
            raise ReferenceExecutionError("branch must reference the exact comparison result")
        for arm_name in ("then", "else"):
            arm = branch_operand[arm_name]
            if (not isinstance(arm, dict) or set(arm) != {"type", "value"}
                    or type(arm["type"]) is not str or arm["type"] != "signed-i32-literal"
                    or type(arm["value"]) is not int or not minimum <= arm["value"] <= maximum):
                raise ReferenceExecutionError("both branches require exact signed-i32 output literals")
        return packet
    if packet["schema_version"] == 6:
        if not isinstance(operations, list) or len(operations) != 11:
            raise ReferenceExecutionError("loop IR requires one fixed loop template")
        bind, condition_read, compare, loop_test, body_read, append, newline, add, assign, back_edge, loop_exit = operations
        binding = bind.get("operand") if isinstance(bind, dict) else None
        minimum, maximum = -(2 ** 31), 2 ** 31 - 1
        if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
                or bind["operation"] != "local.bind_i32_mutable_literal"
                or bind["effects"] != ["bind_mutable_i32_literal"]
                or not isinstance(binding, dict)
                or set(binding) != {"binding_id", "name", "scope", "type", "value"}
                or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
                or type(binding["name"]) is not str or not binding["name"].isascii()
                or not binding["name"].isidentifier()
                or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
                or type(binding["type"]) is not str or binding["type"] != "signed-i32"
                or type(binding["value"]) is not int or not 0 <= binding["value"] <= maximum):
            raise ReferenceExecutionError("loop must bind one nonnegative mutable signed-i32 counter")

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
            raise ReferenceExecutionError("loop reads must preserve binding, scope and purpose")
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
            raise ReferenceExecutionError("loop condition is not exact signed-i32 less-than")
        header = loop_test.get("operand") if isinstance(loop_test, dict) else None
        expected_header = {"loop_id": 0, "condition_result_of": 2, "body_start_operation": 4,
                           "back_edge_operation": 9, "exit_operation": 10,
                           "max_iterations": I32_LOOP_MAX_ITERATIONS}
        if (not isinstance(loop_test, dict) or set(loop_test) != {"operation", "operand", "effects"}
                or loop_test["operation"] != "control.while_test"
                or loop_test["effects"] != ["enter_body_if_true", "exit_if_false", "enforce_iteration_cap"]
                or not isinstance(header, dict) or set(header) != set(expected_header)
                or any(type(header[key]) is not int for key in expected_header)
                or header != expected_header):
            raise ReferenceExecutionError("loop control edges or fixed iteration cap are invalid")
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
                or newline["effects"] != ["append_line_terminator", "flush_stdout"]):
            raise ReferenceExecutionError("loop body output must read the current counter")
        add_operand = add.get("operand") if isinstance(add, dict) else None
        if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
                or add["operation"] != "integer.add_i32"
                or add["effects"] != ["checked_signed_i32_add"]
                or not isinstance(add_operand, dict)
                or set(add_operand) != {"type", "read_result_of", "literal"}
                or type(add_operand["type"]) is not str or add_operand["type"] != "signed-i32-read-plus-literal"
                or type(add_operand["read_result_of"]) is not int or add_operand["read_result_of"] != 4
                or type(add_operand["literal"]) is not int
                or not 1 <= add_operand["literal"] <= maximum):
            raise ReferenceExecutionError("loop update must add a positive signed-i32 literal")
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
            raise ReferenceExecutionError("loop assignment must update the exact mutable binding")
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
            raise ReferenceExecutionError("loop back-edge or exit is malformed")
        bound, step = condition["literal"], add_operand["literal"]
        iterations = ((bound - binding["value"] + step - 1) // step) if binding["value"] < bound else 0
        if (iterations > I32_LOOP_MAX_ITERATIONS
                or binding["value"] + iterations * step > maximum):
            raise ReferenceExecutionError("loop exceeds iteration cap or i32 update range")
        return packet
    if packet["schema_version"] == 7:
        if not isinstance(operations, list) or len(operations) != 11:
            raise ReferenceExecutionError("composed loop requires one exact operation sequence")
        bind, condition_read, loop_compare, loop_test, body_read, branch_compare, branch, add, assign, back, exit_ = operations
        minimum, maximum = -(2 ** 31), 2 ** 31 - 1
        binding = bind.get("operand") if isinstance(bind, dict) else None
        if (not isinstance(bind, dict) or set(bind) != {"operation", "operand", "effects"}
                or bind["operation"] != "local.bind_i32_mutable_literal"
                or bind["effects"] != ["bind_mutable_i32_literal"]
                or not isinstance(binding, dict)
                or set(binding) != {"binding_id", "name", "scope", "type", "value"}
                or type(binding["binding_id"]) is not int or binding["binding_id"] != 0
                or type(binding["name"]) is not str or not binding["name"].isascii()
                or not binding["name"].isidentifier()
                or type(binding["scope"]) is not str or binding["scope"] not in {"module", "entry-block"}
                or type(binding["type"]) is not str or binding["type"] != "signed-i32"
                or type(binding["value"]) is not int or not 0 <= binding["value"] <= maximum):
            raise ReferenceExecutionError("composition requires one mutable signed-i32 binding")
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
            raise ReferenceExecutionError("composition read is not bound to the exact scoped counter")
        def exact_compare(operation: Any, opname: str, ref: int, operator: str,
                          low: int, high: int, effects: list[str]) -> int:
            operand = operation.get("operand") if isinstance(operation, dict) else None
            if (not isinstance(operation, dict) or set(operation) != {"operation", "operand", "effects"}
                    or operation["operation"] != opname or operation["effects"] != effects
                    or not isinstance(operand, dict)
                    or set(operand) != {"type", "operator", "read_result_of", "literal"}
                    or type(operand["type"]) is not str or operand["type"] != "signed-i32-comparison"
                    or type(operand["operator"]) is not str or operand["operator"] != operator
                    or type(operand["read_result_of"]) is not int or operand["read_result_of"] != ref
                    or type(operand["literal"]) is not int or not low <= operand["literal"] <= high):
                raise ReferenceExecutionError("composition comparison is malformed")
            return operand["literal"]
        bound = exact_compare(loop_compare, "integer.compare_lt_i32", 1, "<", 0, maximum,
                              ["compare_signed_i32_lt"])
        exact_compare(branch_compare, "integer.compare_gt_i32", 4, ">", minimum, maximum,
                      ["compare_signed_i32_gt"])
        header = loop_test.get("operand") if isinstance(loop_test, dict) else None
        expected_header = {"loop_id": 0, "condition_result_of": 2, "body_start_operation": 4,
                           "back_edge_operation": 9, "exit_operation": 10,
                           "max_iterations": I32_LOOP_MAX_ITERATIONS}
        if (not isinstance(loop_test, dict) or set(loop_test) != {"operation", "operand", "effects"}
                or loop_test["operation"] != "control.while_test"
                or loop_test["effects"] != ["enter_body_if_true", "exit_if_false", "enforce_iteration_cap"]
                or not isinstance(header, dict) or set(header) != set(expected_header)
                or any(type(header[key]) is not int for key in expected_header) or header != expected_header):
            raise ReferenceExecutionError("composition loop control is malformed")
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
            raise ReferenceExecutionError("composition branch must refer to the branch comparison")
        for arm in ("then", "else"):
            value = branch_operand[arm]
            if (not isinstance(value, dict) or set(value) != {"type", "value"}
                    or type(value["type"]) is not str or value["type"] != "signed-i32-literal"
                    or type(value["value"]) is not int or not minimum <= value["value"] <= maximum):
                raise ReferenceExecutionError("composition branch literal is malformed")
        update = add.get("operand") if isinstance(add, dict) else None
        if (not isinstance(add, dict) or set(add) != {"operation", "operand", "effects"}
                or add["operation"] != "integer.add_i32" or add["effects"] != ["checked_signed_i32_add"]
                or not isinstance(update, dict) or set(update) != {"type", "read_result_of", "literal"}
                or type(update["type"]) is not str or update["type"] != "signed-i32-read-plus-literal"
                or type(update["read_result_of"]) is not int or update["read_result_of"] != 4
                or type(update["literal"]) is not int or not 1 <= update["literal"] <= maximum):
            raise ReferenceExecutionError("composition update is malformed")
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
            raise ReferenceExecutionError("composition update does not assign the bound counter")
        back_operand = back.get("operand") if isinstance(back, dict) else None
        exit_operand = exit_.get("operand") if isinstance(exit_, dict) else None
        if (not isinstance(back, dict) or set(back) != {"operation", "operand", "effects"}
                or back["operation"] != "control.loop_back_edge"
                or not isinstance(back_operand, dict) or set(back_operand) != {"loop_id", "target_operation"}
                or any(type(value) is not int for value in back_operand.values())
                or back_operand != {"loop_id": 0, "target_operation": 1}
                or back["effects"] != ["repeat_condition"]
                or not isinstance(exit_, dict) or set(exit_) != {"operation", "operand", "effects"}
                or exit_["operation"] != "control.loop_exit"
                or not isinstance(exit_operand, dict) or set(exit_operand) != {"loop_id", "condition_result_of"}
                or any(type(value) is not int for value in exit_operand.values())
                or exit_operand != {"loop_id": 0, "condition_result_of": 2}
                or exit_["effects"] != ["exit_loop"]):
            raise ReferenceExecutionError("composition control edges are malformed")
        step = update["literal"]
        iterations = ((bound - binding["value"] + step - 1) // step) if binding["value"] < bound else 0
        if iterations > I32_LOOP_MAX_ITERATIONS or binding["value"] + iterations * step > maximum:
            raise ReferenceExecutionError("composition exceeds iteration cap or i32 update range")
        return packet
    if not isinstance(operations, list) or len(operations) != 2:
        raise ReferenceExecutionError("operation sequence must contain text then newline/flush")
    append, finish = operations
    if (not isinstance(append, dict) or set(append) != {"operation", "operand", "effects"}
            or append["operation"] != "stdout.append_text" or append["effects"] != ["append_text"]):
        raise ReferenceExecutionError("first operation is not the supported text append")
    operand = append["operand"]
    if (not isinstance(operand, dict) or set(operand) != {"type", "segments"}
            or operand["type"] != "ascii-text" or not isinstance(operand["segments"], list)
            or not operand["segments"]
            or any(type(segment) is not str or any(not 0x20 <= ord(char) <= 0x7E for char in segment)
                   for segment in operand["segments"])):
        raise ReferenceExecutionError("text segments must be ordered printable ASCII strings")
    if (not isinstance(finish, dict) or set(finish) != {"operation", "operand", "effects"}
            or finish["operation"] != "stdout.newline_flush"
            or finish["operand"] != {"type": "line-terminator", "value": "\n"}
            or finish["effects"] != ["append_line_terminator", "flush_stdout"]):
        raise ReferenceExecutionError("final operation must append one newline and model a flush")
    return packet


def interpret_semantic_ir(packet: Any, *, output_encoding: str = "ascii",
                          newline_mode: str = "LF") -> ReferenceResult:
    """Interpret READY IR without source access or external side effects.

    The logical IR line terminator is translated to LF or CRLF by this explicit
    caller-selected environment. Only printable ASCII payloads are supported.
    The flush event is modeled in the returned trace; no real stream is flushed.
    """
    if output_encoding != "ascii":
        raise ReferenceExecutionError("reference output encoding is fixed to ASCII")
    if not isinstance(newline_mode, str) or newline_mode not in {"LF", "CRLF"}:
        raise ReferenceExecutionError("newline_mode must be LF or CRLF")
    snapshot = _snapshot(packet)
    try:
        verify_semantic_ir(snapshot)
    except (TypeError, ValueError, KeyError, RecursionError) as exc:
        raise ReferenceExecutionError("shared semantic IR validation failed") from exc
    contract = _validate_execution_contract(snapshot)

    output = bytearray()
    events: list[ReferenceEvent] = []
    if contract["schema_version"] == 2:
        operand = contract["operations"][0]["operand"]
        value = operand["left"] + operand["right"]
        events.append(ReferenceEvent("integer_add", value))
        text = str(value)
        output.extend(text.encode("ascii"))
        events.append(ReferenceEvent("stdout_append_decimal", text))
    elif contract["schema_version"] == 3:
        binding = contract["operations"][0]["operand"]
        read = contract["operations"][1]["operand"]
        value = binding["value"]
        events.extend((ReferenceEvent("local_bind", value),
                       ReferenceEvent("local_read", read["name"])))
        text = str(value)
        output.extend(text.encode("ascii"))
        events.append(ReferenceEvent("stdout_append_decimal", text))
    elif contract["schema_version"] == 4:
        binding = contract["operations"][0]["operand"]
        read = contract["operations"][1]["operand"]
        literal = contract["operations"][2]["operand"]["literal"]
        value = binding["value"] + literal
        events.extend((ReferenceEvent("local_bind", binding["value"]),
                       ReferenceEvent("local_read", read["name"]),
                       ReferenceEvent("integer_add", value)))
        text = str(value)
        output.extend(text.encode("ascii"))
        events.append(ReferenceEvent("stdout_append_decimal", text))
    elif contract["schema_version"] == 5:
        operations = contract["operations"]
        binding = operations[0]["operand"]
        read = operations[1]["operand"]
        condition = operations[2]["operand"]
        branch = operations[3]["operand"]
        condition_value = binding["value"] > condition["literal"]
        selected = "then" if condition_value else "else"
        output_value = branch[selected]["value"]
        events.extend((ReferenceEvent("local_bind", binding["value"]),
                       ReferenceEvent("local_read", read["name"]),
                       ReferenceEvent("integer_compare_gt", condition_value),
                       ReferenceEvent("branch_select", selected)))
        text = str(output_value)
        output.extend(text.encode("ascii"))
        events.append(ReferenceEvent("stdout_append_decimal", text))
    elif contract["schema_version"] == 6:
        operations = contract["operations"]
        binding = operations[0]["operand"]
        bound = operations[2]["operand"]["literal"]
        step = operations[7]["operand"]["literal"]
        current = binding["value"]
        iterations = 0
        events.append(ReferenceEvent("local_bind", current))
        while True:
            events.append(ReferenceEvent("loop_condition_read", current))
            condition_value = current < bound
            events.append(ReferenceEvent("integer_compare_lt", condition_value))
            events.append(ReferenceEvent("while_test", condition_value))
            if not condition_value:
                events.append(ReferenceEvent("loop_exit", 0))
                break
            if iterations >= I32_LOOP_MAX_ITERATIONS:
                raise ReferenceExecutionError("loop iteration cap exceeded")
            events.append(ReferenceEvent("local_read", binding["name"]))
            text = str(current)
            output.extend(text.encode("ascii"))
            events.append(ReferenceEvent("stdout_append_decimal", text))
            newline_bytes = b"\n" if newline_mode == "LF" else b"\r\n"
            output.extend(newline_bytes)
            events.extend((ReferenceEvent("stdout_newline", newline_mode),
                           ReferenceEvent("stdout_flush", True)))
            updated = current + step
            if not -(2 ** 31) <= updated <= 2 ** 31 - 1:
                raise ReferenceExecutionError("loop signed-i32 update overflow")
            events.extend((ReferenceEvent("integer_add", updated),
                           ReferenceEvent("local_assign", updated),
                           ReferenceEvent("loop_back_edge", 0)))
            current = updated
            iterations += 1
        events.append(ReferenceEvent("process_exit", contract["entry"]["process_exit_status"]))
        return ReferenceResult(bytes(output), b"", contract["entry"]["process_exit_status"],
                               tuple(events), output_encoding, newline_mode)
    elif contract["schema_version"] == 7:
        operations = contract["operations"]
        binding = operations[0]["operand"]
        bound = operations[2]["operand"]["literal"]
        threshold = operations[5]["operand"]["literal"]
        branch = operations[6]["operand"]
        step = operations[7]["operand"]["literal"]
        current = binding["value"]
        iterations = 0
        events.append(ReferenceEvent("local_bind", current))
        while True:
            events.append(ReferenceEvent("loop_condition_read", current))
            condition_value = current < bound
            events.append(ReferenceEvent("integer_compare_lt", condition_value))
            events.append(ReferenceEvent("while_test", condition_value))
            if not condition_value:
                events.append(ReferenceEvent("loop_exit", 0))
                break
            if iterations >= I32_LOOP_MAX_ITERATIONS:
                raise ReferenceExecutionError("loop iteration cap exceeded")
            events.append(ReferenceEvent("local_read", binding["name"]))
            branch_value = current > threshold
            selected = "then" if branch_value else "else"
            output_value = branch[selected]["value"]
            events.extend((ReferenceEvent("integer_compare_gt", branch_value),
                           ReferenceEvent("branch_select", selected)))
            text = str(output_value)
            output.extend(text.encode("ascii"))
            events.append(ReferenceEvent("stdout_append_decimal", text))
            newline_bytes = b"\n" if newline_mode == "LF" else b"\r\n"
            output.extend(newline_bytes)
            events.extend((ReferenceEvent("stdout_newline", newline_mode),
                           ReferenceEvent("stdout_flush", True)))
            updated = current + step
            if not -(2 ** 31) <= updated <= 2 ** 31 - 1:
                raise ReferenceExecutionError("composition signed-i32 update overflow")
            events.extend((ReferenceEvent("integer_add", updated),
                           ReferenceEvent("local_assign", updated),
                           ReferenceEvent("loop_back_edge", 0)))
            current = updated
            iterations += 1
        events.append(ReferenceEvent("process_exit", contract["entry"]["process_exit_status"]))
        return ReferenceResult(bytes(output), b"", contract["entry"]["process_exit_status"],
                               tuple(events), output_encoding, newline_mode)
    else:
        for segment in contract["operations"][0]["operand"]["segments"]:
            output.extend(segment.encode("ascii"))
            events.append(ReferenceEvent("stdout_append", segment))
    newline_bytes = b"\n" if newline_mode == "LF" else b"\r\n"
    output.extend(newline_bytes)
    events.extend((ReferenceEvent("stdout_newline", newline_mode),
                   ReferenceEvent("stdout_flush", True),
                   ReferenceEvent("process_exit", contract["entry"]["process_exit_status"])))
    return ReferenceResult(bytes(output), b"", contract["entry"]["process_exit_status"],
                           tuple(events), output_encoding, newline_mode)


__all__ = ["ReferenceEvent", "ReferenceExecutionError", "ReferenceResult", "interpret_semantic_ir"]
