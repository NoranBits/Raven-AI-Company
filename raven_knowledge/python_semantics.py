"""Fail-closed Python exporter for the first shared console-output IR subset."""
from __future__ import annotations

import ast
import codecs
from hashlib import sha256
import io
import json
import tokenize
from typing import Any

from raven_knowledge.adapters import load_atlas
from raven_knowledge.semantic_ir import (I32_ADD_SCHEMA_VERSION, I32_BINDING_ADD_SCHEMA_VERSION,
                                         I32_BRANCH_LOOP_SCHEMA_VERSION,
                                         I32_CONDITION_SCHEMA_VERSION,
                                         I32_LOOP_MAX_ITERATIONS, I32_LOOP_SCHEMA_VERSION,
                                         I32_LOCAL_BINDING_SCHEMA_VERSION,
                                         SCHEMA, SCHEMA_VERSION, TARGET, make_i32_add_packet,
                                         make_i32_branch_loop_packet,
                                         make_i32_binding_add_packet, make_i32_local_binding_packet,
                                         make_i32_condition_packet,
                                         make_i32_counted_loop_packet,
                                         partial_semantic_ir,
                                         verify_semantic_ir)

RULESET_VERSION = "python-console-print-ascii-v1"
I32_ADD_RULESET_VERSION = "python-console-print-ascii-i32-add-v2"
LOCAL_BINDING_RULESET_VERSION = "python-console-single-i32-binding-v1"
I32_BINDING_ADD_RULESET_VERSION = "python-console-i32-binding-plus-literal-v1"
I32_CONDITION_RULESET_VERSION = "python-console-i32-gt-if-else-v1"
I32_LOOP_RULESET_VERSION = "python-console-i32-counted-while-v1"
I32_BRANCH_LOOP_RULESET_VERSION = "python-console-i32-gt-branch-counted-while-v1"


def _partial(reason: str) -> dict[str, Any]:
    packet = {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "status": "PARTIAL",
              "target": dict(TARGET), "entry": None, "operations": [], "unknowns": [{"reason": reason}]}
    return verify_semantic_ir(packet)


def _literal_segments(node: ast.AST) -> list[str] | None:
    if isinstance(node, ast.Constant) and type(node.value) is str:
        value = node.value
        if all(" " <= char <= "~" for char in value):
            return [value]
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _literal_segments(node.left), _literal_segments(node.right)
        return left + right if left is not None and right is not None else None
    return None


def _comments(text: str, *, utf8_bom: bool) -> list[dict[str, Any]]:
    lines = text.splitlines(keepends=True)

    def byte_column(row: int, column: int) -> int:
        prefix = lines[row - 1][:column].encode("utf-8")
        return len(prefix) + (3 if utf8_bom and row == 1 else 0)

    comments = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            comments.append({"raw": token.string,
                             "span_utf8_bytes": [token.start[0], byte_column(*token.start),
                                                  token.end[0], byte_column(*token.end)]})
    return comments


def _atlas_nodes(value: Any):
    if isinstance(value, dict):
        if isinstance(value.get("node_id"), str) and isinstance(value.get("syntax"), str):
            yield value
        for item in value.values():
            yield from _atlas_nodes(item)
    elif isinstance(value, list):
        for item in value:
            yield from _atlas_nodes(item)


def _verified_location(record: dict[str, Any], node: ast.AST | None, *, utf8_bom: bool) -> dict[str, Any]:
    if (node is None or any(type(getattr(node, name, None)) is not int
                            for name in ("lineno", "col_offset", "end_lineno", "end_col_offset"))):
        return {"status": "UNAVAILABLE", "reason": "NODE_SPAN_UNAVAILABLE"}
    span = [node.lineno, node.col_offset, node.end_lineno, node.end_col_offset]
    source_map = record["source_map"]
    syntax = type(node).__name__
    mapped_ids = {node_id for node_id, candidate_span in source_map.items()
                  if candidate_span == span and any(n.get("node_id") == node_id and n.get("syntax") == syntax
                                                     for n in _atlas_nodes(record["structure"]))}
    if len(mapped_ids) != 1:
        return {"status": "UNAVAILABLE", "reason": "NO_UNIQUE_VERIFIED_NODE_SPAN"}
    if utf8_bom:
        if span[0] == 1:
            span[1] += 3
        if span[2] == 1:
            span[3] += 3
    return {"status": "VERIFIED", "node_id": next(iter(mapped_ids)), "syntax": syntax,
            "span_utf8_bytes": span}


def _unsupported(reason: str, evidence: dict[str, Any], record: dict[str, Any],
                 node: ast.AST | None, *, utf8_bom: bool,
                 schema_version: int = SCHEMA_VERSION) -> dict[str, Any]:
    evidence["unsupported"] = {"reason": reason,
                                "source_location": _verified_location(record, node, utf8_bom=utf8_bom)}
    unknown = (_partial(reason) if schema_version == SCHEMA_VERSION
               else partial_semantic_ir(reason, schema_version=schema_version))
    return {"blind_input": unknown, "source_evidence": evidence}


def _signed_i32_literal(node: ast.AST) -> tuple[int | None, str | None]:
    value = None
    if isinstance(node, ast.Constant) and type(node.value) is int:
        value = node.value
    elif (isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub))
          and isinstance(node.operand, ast.Constant) and type(node.operand.value) is int):
        value = node.operand.value if isinstance(node.op, ast.UAdd) else -node.operand.value
    if value is None:
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    if not -(2 ** 31) <= value <= 2 ** 31 - 1:
        return None, "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE"
    return value, None


def _integer_add_values(node: ast.AST) -> tuple[int | None, int | None, str | None] | None:
    if not isinstance(node, ast.BinOp) or not isinstance(node.op, ast.Add):
        return None
    left, left_error = _signed_i32_literal(node.left)
    right, right_error = _signed_i32_literal(node.right)
    if left_error or right_error:
        return None, None, left_error or right_error
    if not -(2 ** 31) <= left + right <= 2 ** 31 - 1:
        return None, None, "INTEGER_ADD_RESULT_OVERFLOW"
    return left, right, None


def _is_local_binding_candidate(module: ast.Module) -> bool:
    has_binding = any(isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                      for statement in module.body for node in ast.walk(statement))
    has_name_output = any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                          and node.func.id == "print"
                          and any(isinstance(child, ast.Name) for arg in node.args for child in ast.walk(arg))
                          for statement in module.body for node in ast.walk(statement))
    return has_binding and has_name_output


def _local_binding_unknown(reason: str, evidence: dict[str, Any], record: dict[str, Any],
                           node: ast.AST | None, *, utf8_bom: bool) -> dict[str, Any]:
    evidence = {**evidence, "ruleset_version": LOCAL_BINDING_RULESET_VERSION}
    return _unsupported(reason, evidence, record, node, utf8_bom=utf8_bom,
                        schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION)


def _export_python_local_i32_binding(module: ast.Module, evidence: dict[str, Any],
                                     record: dict[str, Any], *, utf8_bom: bool) -> dict[str, Any]:
    def binding_add_unknown(reason: str, node: ast.AST) -> dict[str, Any]:
        versioned = {**evidence, "ruleset_version": I32_BINDING_ADD_RULESET_VERSION}
        return _unsupported(reason, versioned, record, node, utf8_bom=utf8_bom,
                            schema_version=I32_BINDING_ADD_SCHEMA_VERSION)

    body = module.body
    nested_scope = next((node for statement in body for node in ast.walk(statement)
                         if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                                              ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp,
                                              ast.GeneratorExp))), None)
    if nested_scope is not None:
        return _local_binding_unknown("I32_LOCAL_BINDING_SHADOWING_UNSUPPORTED", evidence,
                                      record, nested_scope, utf8_bom=utf8_bom)
    assignment_indexes = [index for index, stmt in enumerate(body)
                          if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign))]
    output_indexes = [index for index, stmt in enumerate(body)
                      if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
                      and isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "print"
                      and any(isinstance(child, ast.Name) for arg in stmt.value.args
                              for child in ast.walk(arg))]
    if not assignment_indexes or not output_indexes:
        return _local_binding_unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", evidence,
                                      record, body[0] if body else module, utf8_bom=utf8_bom)
    if len(assignment_indexes) > 1:
        assigned_names = []
        for index in assignment_indexes:
            statement = body[index]
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            assigned_names.extend(target.id for target in targets if isinstance(target, ast.Name))
        if len(assigned_names) != len(set(assigned_names)):
            return _local_binding_unknown("I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED", evidence,
                                          record, body[assignment_indexes[1]], utf8_bom=utf8_bom)
        return _local_binding_unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", evidence,
                                      record, body[assignment_indexes[1]], utf8_bom=utf8_bom)
    assignment_index, output_index = assignment_indexes[0], output_indexes[0]
    assignment = body[assignment_index]
    if isinstance(assignment, ast.AugAssign):
        return _local_binding_unknown("I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED", evidence,
                                      record, assignment, utf8_bom=utf8_bom)
    if output_index < assignment_index:
        return _local_binding_unknown("I32_LOCAL_BINDING_USE_BEFORE_DEFINITION", evidence,
                                      record, body[output_index], utf8_bom=utf8_bom)
    if len(body) != 2 or assignment_index != 0 or output_index != 1:
        return _local_binding_unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", evidence,
                                      record, body[0], utf8_bom=utf8_bom)
    if isinstance(assignment, ast.AnnAssign):
        return _local_binding_unknown("I32_LOCAL_BINDING_TYPE_UNSUPPORTED", evidence,
                                      record, assignment.annotation, utf8_bom=utf8_bom)
    if (not isinstance(assignment, ast.Assign) or len(assignment.targets) != 1
            or not isinstance(assignment.targets[0], ast.Name)
            or not isinstance(assignment.value, (ast.Constant, ast.UnaryOp))):
        return _local_binding_unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", evidence,
                                      record, assignment, utf8_bom=utf8_bom)
    name = assignment.targets[0].id
    if not name.isascii() or not name.isidentifier() or name == "print":
        return _local_binding_unknown("I32_LOCAL_BINDING_READ_UNRESOLVED", evidence,
                                      record, assignment.targets[0], utf8_bom=utf8_bom)
    value, literal_error = _signed_i32_literal(assignment.value)
    if literal_error == "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE":
        return _local_binding_unknown("I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE", evidence,
                                      record, assignment.value, utf8_bom=utf8_bom)
    if literal_error:
        return _local_binding_unknown("I32_LOCAL_BINDING_LITERAL_INVALID", evidence,
                                      record, assignment.value, utf8_bom=utf8_bom)
    output = body[output_index].value
    if (not isinstance(output, ast.Call) or not isinstance(output.func, ast.Name)
            or output.func.id != "print" or len(output.args) != 1
            or len(output.keywords) != 1 or output.keywords[0].arg != "flush"
            or not isinstance(output.keywords[0].value, ast.Constant)
            or output.keywords[0].value.value is not True):
        return _local_binding_unknown("I32_LOCAL_BINDING_READ_UNRESOLVED", evidence,
                                      record, output, utf8_bom=utf8_bom)
    expression = output.args[0]
    if isinstance(expression, ast.Name):
        read_name = expression.id
        if read_name != name:
            return _local_binding_unknown("I32_LOCAL_BINDING_READ_UNRESOLVED", evidence,
                                          record, expression, utf8_bom=utf8_bom)
        evidence = {**evidence, "ruleset_version": LOCAL_BINDING_RULESET_VERSION}
        return {"blind_input": make_i32_local_binding_packet(value, name=name, scope="module"),
                "source_evidence": evidence}
    if (not isinstance(expression, ast.BinOp) or not isinstance(expression.op, ast.Add)
            or not isinstance(expression.left, ast.Name) or expression.left.id != name):
        return binding_add_unknown("I32_BINDING_ADD_READ_UNRESOLVED", expression)
    literal, add_error = _signed_i32_literal(expression.right)
    if add_error == "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE":
        return binding_add_unknown("I32_BINDING_ADD_LITERAL_INVALID", expression.right)
    if add_error:
        return binding_add_unknown("I32_BINDING_ADD_LITERAL_INVALID", expression.right)
    if not -(2 ** 31) <= value + literal <= 2 ** 31 - 1:
        return binding_add_unknown("I32_BINDING_ADD_RESULT_OVERFLOW", expression)
    evidence = {**evidence, "ruleset_version": I32_BINDING_ADD_RULESET_VERSION}
    return {"blind_input": make_i32_binding_add_packet(value, literal, name=name, scope="module"),
            "source_evidence": evidence}


def _is_i32_condition_candidate(module: ast.Module) -> bool:
    return any(isinstance(statement, ast.If) for statement in module.body)


def _is_i32_loop_candidate(module: ast.Module) -> bool:
    return any(isinstance(node, ast.While) for node in ast.walk(module))


def _is_i32_branch_loop_candidate(module: ast.Module) -> bool:
    return any(isinstance(node, ast.While) and any(isinstance(child, ast.If) for child in ast.walk(node))
               for node in ast.walk(module))


def _export_python_i32_branch_loop(module: ast.Module, evidence: dict[str, Any],
                                   record: dict[str, Any], *, utf8_bom: bool) -> dict[str, Any]:
    versioned = {**evidence, "ruleset_version": I32_BRANCH_LOOP_RULESET_VERSION}

    def unknown(reason: str, node: ast.AST) -> dict[str, Any]:
        return _unsupported(reason, versioned, record, node, utf8_bom=utf8_bom,
                            schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION)

    body = module.body
    if len(body) != 2 or not isinstance(body[0], ast.Assign) or not isinstance(body[1], ast.While):
        node = next((node for node in ast.walk(module) if isinstance(node, ast.While)), module)
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", node)
    assignment, loop = body
    if (len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name)
            or not isinstance(assignment.value, (ast.Constant, ast.UnaryOp))):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", assignment)
    name = assignment.targets[0].id
    if not name.isascii() or not name.isidentifier() or name == "print":
        return unknown("I32_BRANCH_LOOP_TYPE_UNSUPPORTED", assignment.targets[0])
    start, error = _signed_i32_literal(assignment.value)
    if error or start < 0:
        return unknown("I32_BRANCH_LOOP_LITERAL_INVALID" if error != "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                       else "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", assignment.value)
    if loop.orelse or not isinstance(loop.test, ast.Compare) or len(loop.test.ops) != 1 \
            or len(loop.test.comparators) != 1 or not isinstance(loop.test.left, ast.Name) \
            or loop.test.left.id != name:
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", loop.test)
    if not isinstance(loop.test.ops[0], ast.Lt):
        return unknown("I32_BRANCH_LOOP_OPERATOR_UNSUPPORTED", loop.test)
    bound, error = _signed_i32_literal(loop.test.comparators[0])
    if error or bound < 0:
        return unknown("I32_BRANCH_LOOP_LITERAL_INVALID" if error != "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                       else "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", loop.test.comparators[0])
    if len(loop.body) != 2 or not isinstance(loop.body[0], ast.If):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", loop)
    conditional, update = loop.body
    if (conditional.orelse is None or len(conditional.orelse) != 1
            or not isinstance(conditional.test, ast.Compare) or len(conditional.test.ops) != 1
            or len(conditional.test.comparators) != 1 or not isinstance(conditional.test.left, ast.Name)
            or conditional.test.left.id != name):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", conditional)
    if not isinstance(conditional.test.ops[0], ast.Gt):
        return unknown("I32_BRANCH_LOOP_OPERATOR_UNSUPPORTED", conditional.test)
    threshold, error = _signed_i32_literal(conditional.test.comparators[0])
    if error:
        return unknown("I32_BRANCH_LOOP_LITERAL_INVALID" if error != "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                       else "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", conditional.test.comparators[0])

    def output_value(statements: list[ast.stmt]) -> tuple[int | None, ast.AST | None]:
        if len(statements) != 1 or not isinstance(statements[0], ast.Expr) \
                or not isinstance(statements[0].value, ast.Call):
            return None, statements[0] if statements else conditional
        call = statements[0].value
        if (not isinstance(call.func, ast.Name) or call.func.id != "print" or len(call.args) != 1
                or len(call.keywords) != 1 or call.keywords[0].arg != "flush"
                or not isinstance(call.keywords[0].value, ast.Constant)
                or call.keywords[0].value.value is not True):
            return None, call
        value, literal_error = _signed_i32_literal(call.args[0])
        return (value, None) if literal_error is None else (None, call.args[0])

    then_value, bad_node = output_value(conditional.body)
    if bad_node is not None:
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", bad_node)
    else_value, bad_node = output_value(conditional.orelse)
    if bad_node is not None:
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", bad_node)
    if (not isinstance(update, ast.AugAssign) or not isinstance(update.target, ast.Name)
            or update.target.id != name or not isinstance(update.op, ast.Add)):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", update)
    step, error = _signed_i32_literal(update.value)
    if error or step <= 0:
        return unknown("I32_BRANCH_LOOP_LITERAL_INVALID" if error != "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                       else "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", update.value)
    iterations = ((bound - start + step - 1) // step) if start < bound else 0
    if iterations > I32_LOOP_MAX_ITERATIONS:
        return unknown("I32_BRANCH_LOOP_ITERATION_LIMIT", loop)
    if start + iterations * step > 2 ** 31 - 1:
        return unknown("I32_BRANCH_LOOP_UPDATE_OVERFLOW", update.value)
    return {"blind_input": make_i32_branch_loop_packet(start, bound, step, threshold,
                                                         then_value, else_value,
                                                         name=name, scope="module"),
            "source_evidence": versioned}


def _export_python_i32_loop(module: ast.Module, evidence: dict[str, Any],
                            record: dict[str, Any], *, utf8_bom: bool) -> dict[str, Any]:
    versioned = {**evidence, "ruleset_version": I32_LOOP_RULESET_VERSION}

    def unknown(reason: str, node: ast.AST) -> dict[str, Any]:
        return _unsupported(reason, versioned, record, node, utf8_bom=utf8_bom,
                            schema_version=I32_LOOP_SCHEMA_VERSION)

    body = module.body
    if (len(body) != 2 or not isinstance(body[0], ast.Assign) or not isinstance(body[1], ast.While)):
        node = next((node for node in ast.walk(module) if isinstance(node, ast.While)), module)
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", node)
    assignment, loop = body
    if (len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name)
            or not isinstance(assignment.value, (ast.Constant, ast.UnaryOp))):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", assignment)
    name = assignment.targets[0].id
    if not name.isascii() or not name.isidentifier() or name == "print":
        return unknown("I32_LOOP_TYPE_UNSUPPORTED", assignment.targets[0])
    start, start_error = _signed_i32_literal(assignment.value)
    if start_error:
        reason = ("I32_LOOP_TYPE_UNSUPPORTED" if start_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_LOOP_LITERAL_INVALID")
        return unknown(reason, assignment.value)
    if not 0 <= start <= 2 ** 31 - 1:
        return unknown("I32_LOOP_LITERAL_INVALID", assignment.value)
    if loop.orelse:
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", loop)
    test = loop.test
    if (not isinstance(test, ast.Compare) or len(test.ops) != 1 or len(test.comparators) != 1
            or not isinstance(test.left, ast.Name) or test.left.id != name):
        return unknown("I32_LOOP_TYPE_UNSUPPORTED", test)
    if not isinstance(test.ops[0], ast.Lt):
        return unknown("I32_LOOP_OPERATOR_UNSUPPORTED", test)
    bound, bound_error = _signed_i32_literal(test.comparators[0])
    if bound_error:
        reason = ("I32_LOOP_TYPE_UNSUPPORTED" if bound_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_LOOP_LITERAL_INVALID")
        return unknown(reason, test.comparators[0])
    if not 0 <= bound <= 2 ** 31 - 1:
        return unknown("I32_LOOP_LITERAL_INVALID", test.comparators[0])
    statements = loop.body
    if len(statements) != 2:
        node = statements[2] if len(statements) > 2 else loop
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", node)
    output_statement, update = statements
    if not isinstance(output_statement, ast.Expr) or not isinstance(output_statement.value, ast.Call):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", output_statement)
    call = output_statement.value
    if (not isinstance(call.func, ast.Name) or call.func.id != "print" or len(call.args) != 1
            or not isinstance(call.args[0], ast.Name) or call.args[0].id != name
            or len(call.keywords) != 1 or call.keywords[0].arg != "flush"
            or not isinstance(call.keywords[0].value, ast.Constant)
            or call.keywords[0].value.value is not True):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", call)
    if (not isinstance(update, ast.AugAssign) or not isinstance(update.target, ast.Name)
            or update.target.id != name or not isinstance(update.op, ast.Add)):
        return unknown("I32_LOOP_STEP_UNSUPPORTED", update)
    step, step_error = _signed_i32_literal(update.value)
    if step_error:
        reason = ("I32_LOOP_TYPE_UNSUPPORTED" if step_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_LOOP_LITERAL_INVALID")
        return unknown(reason, update.value)
    if step <= 0:
        return unknown("I32_LOOP_STEP_UNSUPPORTED", update.value)
    if step > 2 ** 31 - 1:
        return unknown("I32_LOOP_LITERAL_INVALID", update.value)
    iterations = ((bound - start + step - 1) // step) if start < bound else 0
    if iterations > I32_LOOP_MAX_ITERATIONS:
        return unknown("I32_LOOP_ITERATION_LIMIT", loop)
    if start + iterations * step > 2 ** 31 - 1:
        return unknown("I32_LOOP_UPDATE_OVERFLOW", update.value)
    packet = make_i32_counted_loop_packet(start, bound, step, name=name, scope="module")
    return {"blind_input": packet, "source_evidence": versioned}


def _export_python_i32_condition(module: ast.Module, evidence: dict[str, Any],
                                 record: dict[str, Any], *, utf8_bom: bool) -> dict[str, Any]:
    versioned = {**evidence, "ruleset_version": I32_CONDITION_RULESET_VERSION}

    def unknown(reason: str, node: ast.AST) -> dict[str, Any]:
        return _unsupported(reason, versioned, record, node, utf8_bom=utf8_bom,
                            schema_version=I32_CONDITION_SCHEMA_VERSION)

    body = module.body
    if (len(body) != 2 or not isinstance(body[0], ast.Assign) or not isinstance(body[1], ast.If)):
        node = next((statement for statement in body if isinstance(statement, ast.If)), module)
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", node)
    assignment, conditional = body
    if (len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name)
            or not isinstance(assignment.value, (ast.Constant, ast.UnaryOp))):
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", assignment)
    name = assignment.targets[0].id
    if not name.isascii() or not name.isidentifier() or name == "print":
        return unknown("I32_CONDITION_TYPE_UNSUPPORTED", assignment.targets[0])
    value, value_error = _signed_i32_literal(assignment.value)
    if value_error:
        reason = ("I32_CONDITION_TYPE_UNSUPPORTED"
                  if value_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_CONDITION_LITERAL_INVALID")
        return unknown(reason, assignment.value)
    test = conditional.test
    if (not isinstance(test, ast.Compare) or len(test.ops) != 1 or len(test.comparators) != 1
            or not isinstance(test.left, ast.Name) or test.left.id != name):
        return unknown("I32_CONDITION_TYPE_UNSUPPORTED", test)
    if not isinstance(test.ops[0], ast.Gt):
        return unknown("I32_CONDITION_OPERATOR_UNSUPPORTED", test)
    threshold, threshold_error = _signed_i32_literal(test.comparators[0])
    if threshold_error:
        reason = ("I32_CONDITION_TYPE_UNSUPPORTED"
                  if threshold_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_CONDITION_LITERAL_INVALID")
        return unknown(reason, test.comparators[0])
    if len(conditional.orelse) != 1:
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", conditional)

    def branch_value(statements: list[ast.stmt]) -> tuple[int | None, str | None, ast.AST]:
        if len(statements) != 1 or not isinstance(statements[0], ast.Expr):
            node = statements[0] if statements else conditional
            return None, "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", node
        call = statements[0].value
        if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                or call.func.id != "print" or len(call.args) != 1 or len(call.keywords) != 1
                or call.keywords[0].arg != "flush"
                or not isinstance(call.keywords[0].value, ast.Constant)
                or call.keywords[0].value.value is not True):
            return None, "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", call
        result, error = _signed_i32_literal(call.args[0])
        if error:
            reason = ("I32_CONDITION_TYPE_UNSUPPORTED"
                      if error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                      else "I32_CONDITION_LITERAL_INVALID")
            return None, reason, call.args[0]
        return result, None, call.args[0]

    then_value, then_error, then_node = branch_value(conditional.body)
    if then_error:
        return unknown(then_error, then_node)
    else_value, else_error, else_node = branch_value(conditional.orelse)
    if else_error:
        return unknown(else_error, else_node)
    return {"blind_input": make_i32_condition_packet(value, threshold, then_value, else_value,
                                                      name=name, scope="module"),
            "source_evidence": versioned}


def _unverified(raw_hash: str, reason: str) -> dict[str, Any]:
    return {"blind_input": _partial(reason),
            "source_evidence": {"language": "python", "source_sha256": raw_hash,
                                "source_binding_status": "UNVERIFIED", "binding_reason": reason}}


def _decode_utf8_source(source: bytes) -> tuple[str | None, str | None, str | None]:
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(source).readline)
        canonical = codecs.lookup(encoding).name
    except (SyntaxError, UnicodeDecodeError, LookupError):
        return None, None, "SOURCE_ENCODING_INVALID"
    if canonical not in {"utf-8", "utf-8-sig"}:
        return None, canonical, "SOURCE_ENCODING_UNSUPPORTED"
    try:
        return source.decode(canonical), canonical, None
    except UnicodeDecodeError:
        return None, canonical, "SOURCE_ENCODING_INVALID"


def export_python_semantics(record: dict[str, Any], source: bytes) -> dict[str, Any]:
    """Export one exact ``print(str + ..., flush=True)`` module from canonical bytes.

    Python 3 source encoding is detected first. This adapter deliberately accepts
    only UTF-8/UTF-8-BOM source and reparses it with the pinned Atlas AST converter.
    """
    if not isinstance(source, bytes):
        raise TypeError("source must be the exact original bytes")
    raw_hash = sha256(source).hexdigest()
    if not isinstance(record, dict):
        return _unverified(raw_hash, "SOURCE_RECORD_UNVERIFIABLE")
    if record.get("source_sha256") != raw_hash:
        return _unverified(raw_hash, "SOURCE_HASH_MISMATCH")
    text, source_encoding, encoding_error = _decode_utf8_source(source)
    if encoding_error:
        return _unverified(raw_hash, encoding_error)
    if (record.get("language") != "python" or record.get("status") != "PARSED"
            or any(not isinstance(record.get(field), str) or not record[field]
                   for field in ("path", "project", "revision"))):
        return _unverified(raw_hash, "SOURCE_RECORD_UNVERIFIABLE")
    try:
        atlas = load_atlas()
    except (ImportError, ModuleNotFoundError):
        atlas = None
    if atlas is None:
        return _unverified(raw_hash, "PINNED_ATLAS_PARSER_UNAVAILABLE")
    convert_python, _ = atlas
    try:
        reparsed = convert_python(text, record["path"], record["project"], record["revision"], raw=source)
    except (SyntaxError, ValueError, UnicodeError, RecursionError, TypeError):
        return _unverified(raw_hash, "SOURCE_PARSE_FAILED")
    try:
        supplied_json = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                   allow_nan=False)
        reparsed_json = json.dumps(reparsed, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                   allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return _unverified(raw_hash, "SOURCE_RECORD_UNVERIFIABLE")
    if supplied_json != reparsed_json:
        return _unverified(raw_hash, "SOURCE_STRUCTURE_MISMATCH")

    utf8_bom = source_encoding == "utf-8-sig"
    parser_map = record["source_map"]
    source_map = {node_id: list(span) for node_id, span in parser_map.items()}
    if utf8_bom:
        for span in source_map.values():
            if span[0] == 1:
                span[1] += 3
            if span[2] == 1:
                span[3] += 3
    evidence: dict[str, Any] = {
        "language": "python", "source_binding_status": "VERIFIED", "source_sha256": raw_hash,
        "project": record["project"], "path": record["path"], "revision": record["revision"],
        "record_version_id": record["version_id"], "parser": record["parser"],
        "schema_version": record["schema_version"], "mapping_version": record["mapping_version"],
        "ruleset_version": RULESET_VERSION, "source_encoding": source_encoding,
        "source_map_coordinate_basis": "UTF-8 byte columns in original bytes",
        "source_map": source_map,
    }
    try:
        evidence["comments"] = _comments(text, utf8_bom=utf8_bom)
    except (tokenize.TokenError, IndentationError):
        return _unsupported("TOKENIZATION_INCOMPLETE", evidence, record, None, utf8_bom=utf8_bom)

    try:
        module = ast.parse(text, filename=record["path"], type_comments=True)
    except (SyntaxError, ValueError, RecursionError):
        return _unverified(raw_hash, "SOURCE_PARSE_FAILED")
    if _is_i32_branch_loop_candidate(module):
        return _export_python_i32_branch_loop(module, evidence, record, utf8_bom=utf8_bom)
    if _is_i32_loop_candidate(module):
        return _export_python_i32_loop(module, evidence, record, utf8_bom=utf8_bom)
    if _is_i32_condition_candidate(module):
        return _export_python_i32_condition(module, evidence, record, utf8_bom=utf8_bom)
    if _is_local_binding_candidate(module):
        return _export_python_local_i32_binding(module, evidence, record, utf8_bom=utf8_bom)
    if len(module.body) != 1 or not isinstance(module.body[0], ast.Expr):
        node = module.body[1] if len(module.body) > 1 else module.body[0] if module.body else module
        return _unsupported("MODULE_MUST_CONTAIN_ONE_OUTPUT_EXPRESSION", evidence, record, node,
                            utf8_bom=utf8_bom)
    call = module.body[0].value
    if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
            or call.func.id != "print" or len(call.args) != 1 or len(call.keywords) != 1
            or call.keywords[0].arg != "flush"
            or not isinstance(call.keywords[0].value, ast.Constant)
            or call.keywords[0].value.value is not True):
        node = call if isinstance(call, ast.AST) else module.body[0]
        return _unsupported("OUTPUT_MUST_BE_ONE_BUILTIN_PRINT_WITH_FLUSH_TRUE", evidence, record, node,
                            utf8_bom=utf8_bom)
    try:
        segments = _literal_segments(call.args[0])
    except RecursionError:
        segments = None
    if segments is None:
        integer_add = _integer_add_values(call.args[0])
        if integer_add is not None:
            left, right, arithmetic_error = integer_add
            if arithmetic_error:
                return _unsupported(arithmetic_error, evidence, record, call.args[0],
                                    utf8_bom=utf8_bom, schema_version=I32_ADD_SCHEMA_VERSION)
            arithmetic_evidence = {**evidence, "ruleset_version": I32_ADD_RULESET_VERSION}
            return {"blind_input": make_i32_add_packet(left, right),
                    "source_evidence": arithmetic_evidence}
        return _unsupported("OUTPUT_REQUIRES_PRINTABLE_ASCII_STRING_LITERAL_CONCATENATION",
                            evidence, record, call.args[0], utf8_bom=utf8_bom)

    packet = {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "status": "READY",
              "target": dict(TARGET), "entry": {"process_exit_status": 0},
              "operations": [
                  {"operation": "stdout.append_text",
                   "operand": {"type": "ascii-text", "segments": segments},
                   "effects": ["append_text"]},
                  {"operation": "stdout.newline_flush",
                   "operand": {"type": "line-terminator", "value": "\n"},
                   "effects": ["append_line_terminator", "flush_stdout"]}],
              "unknowns": []}
    return {"blind_input": verify_semantic_ir(packet), "source_evidence": evidence}


__all__ = ["I32_ADD_RULESET_VERSION", "LOCAL_BINDING_RULESET_VERSION", "RULESET_VERSION",
           "I32_BINDING_ADD_RULESET_VERSION", "I32_CONDITION_RULESET_VERSION", "I32_LOOP_RULESET_VERSION",
           "export_python_semantics"]
