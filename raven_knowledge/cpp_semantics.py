"""Bounded semantic export for a small, explicit C++ console subset.

This consumes Pseudo Atlas' versioned Tree-sitter structure. It does not
execute source or treat native excerpts as pseudocode.
"""
from __future__ import annotations

from hashlib import sha256
import json

from raven_knowledge.adapters import load_tree_sitter
from raven_knowledge.semantic_ir import (I32_ADD_SCHEMA_VERSION, I32_BINDING_ADD_SCHEMA_VERSION,
                                         I32_BRANCH_LOOP_SCHEMA_VERSION,
                                         I32_CONDITION_SCHEMA_VERSION,
                                         I32_LOOP_MAX_ITERATIONS, I32_LOOP_SCHEMA_VERSION,
                                         I32_LOCAL_BINDING_SCHEMA_VERSION, make_i32_add_packet,
                                         make_i32_binding_add_packet, make_i32_local_binding_packet,
                                         make_i32_condition_packet,
                                         make_i32_branch_loop_packet,
                                         make_i32_counted_loop_packet,
                                         partial_semantic_ir)

RULESET_VERSION = "cpp-console-literal-stream-v1"
I32_ADD_RULESET_VERSION = "cpp-cstdint-i32-add-v1"
LOCAL_BINDING_RULESET_VERSION = "cpp-cstdint-single-local-binding-v1"
I32_BINDING_ADD_RULESET_VERSION = "cpp-cstdint-binding-plus-literal-v1"
I32_CONDITION_RULESET_VERSION = "cpp-cstdint-gt-if-else-v1"
I32_LOOP_RULESET_VERSION = "cpp-cstdint-counted-while-v1"
I32_BRANCH_LOOP_RULESET_VERSION = "cpp-cstdint-gt-branch-counted-while-v1"
SEMANTIC_DISPATCH_VERSION = "cpp-semantic-selection-v1"


def _children(node):
    return [edge for edge in node.get("children", ()) if isinstance(edge.get("node"), dict)]


def _named_children(node):
    return [edge["node"] for edge in _children(node) if edge["node"].get("named")]


def _field(node, name):
    return next((edge["node"] for edge in _children(node) if edge.get("field") == name), None)


def _walk(node):
    yield node
    for edge in _children(node):
        yield from _walk(edge["node"])


def _source_bytes(source, span):
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    start_line, start_column, end_line, end_column = span
    # Tree-sitter advances rows only on LF; a bare CR remains a byte column.
    lines = raw.split(b"\n")
    if start_line < 1 or end_line < start_line or end_line > len(lines):
        raise ValueError("source span is outside the supplied bytes")
    if min(start_column, end_column) < 0:
        raise ValueError("source span contains a negative byte column")
    start_limit = len(lines[start_line - 1])
    end_limit = len(lines[end_line - 1])
    if start_column > start_limit or end_column > end_limit:
        raise ValueError("source span byte column is outside the supplied bytes")
    if start_line == end_line:
        if end_column < start_column:
            raise ValueError("source span ends before it starts")
        return lines[start_line - 1][start_column:end_column]
    return b"\n".join([lines[start_line - 1][start_column:],
                       *lines[start_line:end_line - 1],
                       lines[end_line - 1][:end_column]])


def _span_text(record, source, node):
    span = record.get("source_map", {}).get(node.get("node_id"))
    if span is None:
        raise ValueError("Atlas node has no source span")
    return _source_bytes(source, span).decode("utf-8")


def _token_text(node):
    if not node.get("children"):
        return node.get("text", "")
    return "".join(_token_text(edge["node"]) for edge in _children(node))


def _unknown(node, reason):
    return {"status": "UNKNOWN", "node_id": node.get("node_id"),
            "syntax_kind": node.get("syntax", "UNKNOWN"), "reason": reason}


def _source_binding_error(record, raw):
    source_hash = record.get("source_sha256")
    actual_hash = sha256(raw).hexdigest()
    if not isinstance(source_hash, str) or not source_hash:
        return "SOURCE_HASH_MISSING"
    if source_hash != actual_hash:
        return "SOURCE_HASH_MISMATCH"
    if not isinstance(record.get("source_map"), dict):
        return "SOURCE_MAP_UNAVAILABLE"
    if any(not isinstance(record.get(field), str) or not record[field]
           for field in ("path", "project", "revision")):
        return "SOURCE_IDENTITY_UNAVAILABLE"
    try:
        parser = load_tree_sitter()
        if parser is None:
            return "PARSER_UNAVAILABLE"
        convert, _ = parser
        parsed = convert(raw.decode("utf-8"), record["path"], record["project"],
                         record["revision"], raw=raw, language="cpp")
        # JSON encoding is deterministic here and preserves bool/int distinctions.
        supplied = json.dumps(record, sort_keys=True, separators=(",", ":"),
                              ensure_ascii=True, allow_nan=False)
        canonical = json.dumps(parsed, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=True, allow_nan=False)
    except Exception:
        return "PARSER_UNAVAILABLE"
    if parsed.get("status") != "PARSED" or supplied != canonical:
        return "SOURCE_STRUCTURE_MISMATCH"
    return None


def _unbound_result(record, raw, reason):
    safe_record = record if isinstance(record, dict) else {}
    packet = {
        "schema_version": 1,
        "target": {"language": "C++", "standard": "C++20",
                   "program_kind": "standalone command-line program"},
        "status": "PARTIAL",
        "entry_point": None,
        "required_standard_library": [],
        "stdout_sequence": [],
        # Binding failures must not copy untrusted node identifiers or syntax labels.
        "unknowns": [_unknown({}, reason)],
    }
    return {"blind_input": packet,
            "source_evidence": {"source_sha256": sha256(raw).hexdigest(),
                                "record_source_sha256": safe_record.get("source_sha256"),
                                "source_binding_status": reason,
                                "parser": safe_record.get("parser"),
                                "version_id": safe_record.get("version_id")}}


def _literal_value(record, source, node):
    if node.get("syntax") != "string_literal":
        return None, "OUTPUT_OPERAND_NOT_STRING_LITERAL"
    children = _named_children(node)
    if any(child.get("syntax") == "escape_sequence" for child in children):
        return None, "STRING_LITERAL_ESCAPE_OR_NON_ASCII_UNSUPPORTED"
    if any(child.get("syntax") != "string_content" for child in children):
        return None, "STRING_LITERAL_FORM_UNSUPPORTED"
    spelling = _span_text(record, source, node)
    if not (spelling.startswith('"') and spelling.endswith('"')):
        return None, "STRING_LITERAL_PREFIX_OR_DELIMITER_UNSUPPORTED"
    content = "".join(_span_text(record, source, child) for child in children)
    if "\\" in content or any(ord(char) > 0x7F for char in content):
        return None, "STRING_LITERAL_ESCAPE_OR_NON_ASCII_UNSUPPORTED"
    if '"' in content or "\n" in content or "\r" in content:
        return None, "STRING_LITERAL_CONTENT_UNSUPPORTED"
    return {"kind": "string_literal", "type": f"const char[{len(content.encode('ascii')) + 1}]",
            "value": content}, None


def _flatten_left_shift(node):
    if node.get("syntax") != "binary_expression":
        return [node], None
    operator = _field(node, "operator")
    if operator is None or _token_text(operator) != "<<":
        return [node], None
    left, right = _field(node, "left"), _field(node, "right")
    if left is None or right is None:
        return [], "STREAM_INSERTION_FIELDS_MISSING"
    prefix, error = _flatten_left_shift(left)
    return prefix + [right], error


def _is_qualified_name(node, expected):
    return (node.get("syntax") == "qualified_identifier" and _token_text(node) == expected)


def _parse_output(record, source, expression):
    operands, error = _flatten_left_shift(expression)
    if error or len(operands) < 3 or not _is_qualified_name(operands[0], "std::cout"):
        return [], [_unknown(expression, error or "STDOUT_STREAM_CHAIN_UNSUPPORTED")]
    actions, unknowns = [], []
    endl_positions = [index for index, node in enumerate(operands[1:], 1)
                      if _is_qualified_name(node, "std::endl")]
    if endl_positions != [len(operands) - 1]:
        unknowns.append(_unknown(operands[-1], "STD_ENDL_MUST_TERMINATE_SUPPORTED_STREAM_CHAIN"))
    for node in operands[1:]:
        if _is_qualified_name(node, "std::endl"):
            actions.append({"operation": "ostream_endl",
                            "effects": ["write_newline", "flush_stream"]})
            continue
        value, reason = _literal_value(record, source, node)
        if reason:
            unknowns.append(_unknown(node, reason))
        else:
            actions.append({"operation": "ostream_insert", "operand": value,
                            "effect": "write_literal_value_to_stdout"})
    return actions, unknowns


def export_cpp_semantics(record: dict, source: str | bytes) -> dict:
    """Export only a verified subset; retain provenance outside blind input.

    Supported programs have one ``int main()`` with one ``std::cout`` literal
    insertion chain terminated by ``std::endl``, followed by ``return 0``.
    Every other executable form is surfaced as UNKNOWN rather than inferred.
    """
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    if not isinstance(record, dict):
        return _unbound_result({}, raw, "SOURCE_RECORD_UNVERIFIABLE")
    structure = record.get("structure", {})
    binding_error = _source_binding_error(record, raw)
    if binding_error:
        return _unbound_result(record, raw, binding_error)
    unknowns = []
    if record.get("language") != "cpp" or record.get("status") != "PARSED":
        unknowns.append(_unknown(structure, "CPP_PARSE_RECORD_UNAVAILABLE"))
        top = []
    elif structure.get("syntax") != "translation_unit":
        unknowns.append(_unknown(structure, "CPP_TRANSLATION_UNIT_REQUIRED"))
        top = []
    else:
        top = [node for node in _named_children(structure) if node.get("syntax") != "comment"]

    includes = [node for node in top if node.get("syntax") == "preproc_include"]
    include_nodes = [node for node in includes
                     if any(child.get("syntax") == "system_lib_string"
                            and _token_text(child) == "<iostream>" for child in _named_children(node))]
    if len(includes) != 1 or len(include_nodes) != 1:
        culprit = includes[0] if includes else structure
        unknowns.append(_unknown(culprit, "REQUIRED_IOSTREAM_HEADER_NOT_UNAMBIGUOUS"))

    functions = [node for node in top if node.get("syntax") == "function_definition"]
    main_functions = []
    for function in functions:
        declarations = [node for node in _named_children(function)
                        if node.get("syntax") == "function_declarator"]
        if len(declarations) == 1:
            names = [node for node in _named_children(declarations[0])
                     if node.get("syntax") == "identifier"]
            if len(names) == 1 and _token_text(names[0]) == "main":
                main_functions.append((function, declarations[0]))
    if len(functions) != 1 or len(main_functions) != 1:
        unknowns.append(_unknown(functions[0] if functions else structure,
                                 "ENTRY_POINT_MUST_BE_ONE_UNAMBIGUOUS_MAIN"))
        function = declarator = None
    else:
        function, declarator = main_functions[0]

    actions = []
    entry_point = None
    if function is not None:
        function_nodes = _named_children(function)
        return_types = [node for node in function_nodes if node.get("syntax") == "primitive_type"]
        bodies = [node for node in function_nodes if node.get("syntax") == "compound_statement"]
        parameters = [node for node in _named_children(declarator)
                      if node.get("syntax") == "parameter_list"]
        parameter_nodes = _named_children(parameters[0]) if len(parameters) == 1 else [None]
        if (len(return_types) != 1 or _token_text(return_types[0]) != "int"
                or len(parameters) != 1 or parameter_nodes or len(bodies) != 1):
            unknowns.append(_unknown(function, "ENTRY_SIGNATURE_OR_BODY_UNSUPPORTED"))
        else:
            entry_point = {"name": "main", "return_type": "int", "parameters": [],
                           "process_exit_status": 0}
            statements = [node for node in _named_children(bodies[0])
                          if node.get("syntax") != "comment"]
            if len(statements) != 2 or [node.get("syntax") for node in statements] != [
                    "expression_statement", "return_statement"]:
                unknowns.append(_unknown(bodies[0], "MAIN_BODY_STATEMENT_SHAPE_UNSUPPORTED"))
            else:
                expressions = _named_children(statements[0])
                return_values = _named_children(statements[1])
                if len(expressions) != 1:
                    unknowns.append(_unknown(statements[0], "OUTPUT_EXPRESSION_SHAPE_UNSUPPORTED"))
                else:
                    actions, output_unknowns = _parse_output(record, source, expressions[0])
                    unknowns.extend(output_unknowns)
                if (len(return_values) != 1 or return_values[0].get("syntax") != "number_literal"
                        or _token_text(return_values[0]) != "0"):
                    unknowns.append(_unknown(statements[1], "MAIN_RETURN_VALUE_NOT_SUPPORTED_ZERO"))

    unexpected_top = [node for node in top if node.get("syntax") not in {
        "preproc_include", "function_definition", "comment"}]
    unknowns.extend(_unknown(node, "TOP_LEVEL_DECLARATION_UNSUPPORTED") for node in unexpected_top)

    packet = {
        "schema_version": 1,
        "target": {"language": "C++", "standard": "C++20",
                   "program_kind": "standalone command-line program"},
        "status": "READY" if not unknowns else "PARTIAL",
        "entry_point": entry_point,
        "required_standard_library": [{
            "header": "<iostream>",
            "interfaces": [
                {"name": "std::cout", "role": "narrow standard-output stream"},
                {"name": "std::endl", "role": "output-stream manipulator",
                 "effects": ["write_newline", "flush_stream"]},
            ],
        }],
        "stdout_sequence": actions,
        "unknowns": unknowns,
    }
    comments = []
    for node in _walk(structure):
        if node.get("syntax") == "comment":
            span = record.get("source_map", {}).get(node.get("node_id"))
            if span is not None:
                comments.append({"node_id": node["node_id"], "span": span,
                                 "raw": _source_bytes(raw, span).decode("utf-8")})
    return {
        "blind_input": packet,
        "source_evidence": {"source_sha256": sha256(raw).hexdigest(),
                            "parser": record.get("parser"),
                            "version_id": record.get("version_id"),
                            "source_map": record.get("source_map", {}),
                            "comments": comments},
    }


def _include_is(node, header):
    return (node.get("syntax") == "preproc_include"
            and any(child.get("syntax") == "system_lib_string" and _token_text(child) == header
                    for child in _named_children(node)))


def _i32_cast_literal(record, source, node):
    if node.get("syntax") != "call_expression":
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    call_edges = _children(node)
    if (len(call_edges) != 2 or [edge.get("field") for edge in call_edges] != ["function", "arguments"]
            or any(_tree_has_error(edge["node"]) for edge in call_edges)):
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    function = _field(node, "function")
    if function is None or function.get("syntax") != "template_function":
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    function_edges = _children(function)
    name = _field(function, "name")
    if (len(function_edges) != 2 or [edge.get("field") for edge in function_edges] != ["name", "arguments"]
            or name is None or name.get("syntax") != "identifier" or name.get("text") != "static_cast"
            or _children(name)):
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    template = _field(function, "arguments")
    template_children = _named_children(template) if template is not None else []
    template_edges = _children(template) if template is not None else []
    if (template is None or template.get("syntax") != "template_argument_list" or len(template_edges) != 3
            or [edge["node"].get("syntax") for edge in template_edges] != ["<", "type_descriptor", ">"]
            or [edge.get("field") for edge in template_edges] != [None, None, None]
            or len(template_children) != 1 or template_children[0].get("syntax") != "type_descriptor"):
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    type_descriptor = template_children[0]
    descriptor_edges = _children(type_descriptor)
    target = _field(type_descriptor, "type")
    target_edges = _children(target) if target is not None else []
    if (len(descriptor_edges) != 1 or descriptor_edges[0].get("field") != "type"
            or target is None or target.get("syntax") != "qualified_identifier"
            or _token_text(target) != "std::int32_t" or len(target_edges) != 3
            or [edge.get("field") for edge in target_edges] != ["scope", None, "name"]
            or [edge["node"].get("syntax") for edge in target_edges]
            != ["namespace_identifier", "::", "type_identifier"]
            or target_edges[0]["node"].get("text") != "std"
            or target_edges[2]["node"].get("text") != "int32_t"):
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    arguments = _field(node, "arguments")
    values = _named_children(arguments) if arguments is not None else []
    argument_edges = _children(arguments) if arguments is not None else []
    if (arguments is None or arguments.get("syntax") != "argument_list" or len(argument_edges) != 3
            or [edge["node"].get("syntax") for edge in argument_edges]
            != ["(", "number_literal", ")"]
            or [edge.get("field") for edge in argument_edges] != [None, None, None]
            or len(values) != 1 or values[0].get("syntax") != "number_literal"
            or _children(values[0])):
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    spelling = _span_text(record, source, values[0])
    import re
    if re.fullmatch(r"-?(?:0|[1-9][0-9]*)", spelling) is None:
        return None, "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
    try:
        value = int(spelling, 10)
    except ValueError:
        return None, "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE"
    if not -(2 ** 31) <= value <= 2 ** 31 - 1:
        return None, "INTEGER_ADD_OPERAND_OUT_OF_I32_RANGE"
    return value, None


def _tree_has_error(node):
    return (not isinstance(node, dict) or node.get("missing") is True or node.get("syntax") == "ERROR"
            or any(_tree_has_error(edge.get("node")) for edge in node.get("children", ())))


def export_cpp_i32_add_semantics(record: dict, source: str | bytes) -> dict:
    """Export only ``std::int32_t`` literal addition through a separate IR v2 adapter."""
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    source_hash = sha256(raw).hexdigest()
    legacy = export_cpp_semantics(record, raw)
    evidence = legacy.get("source_evidence") if isinstance(legacy, dict) else None
    bound = (isinstance(record, dict) and isinstance(evidence, dict)
             and "source_binding_status" not in evidence
             and evidence.get("source_sha256") == source_hash
             and evidence.get("parser") == record.get("parser")
             and evidence.get("version_id") == record.get("version_id")
             and evidence.get("source_map") == record.get("source_map"))
    if not bound:
        raw_reason = evidence.get("source_binding_status") if isinstance(evidence, dict) else None
        if raw_reason == "SOURCE_HASH_MISMATCH":
            reason = "SOURCE_HASH_MISMATCH"
        elif raw_reason == "PARSER_UNAVAILABLE":
            reason = "PINNED_ATLAS_PARSER_UNAVAILABLE"
        elif raw_reason in {"SOURCE_RECORD_UNVERIFIABLE", "SOURCE_HASH_MISSING",
                            "SOURCE_MAP_UNAVAILABLE", "SOURCE_IDENTITY_UNAVAILABLE"}:
            reason = "SOURCE_RECORD_UNVERIFIABLE"
        else:
            reason = "SOURCE_STRUCTURE_MISMATCH"
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_ADD_SCHEMA_VERSION),
                "source_evidence": {"source_sha256": source_hash,
                                    "source_binding_status": "UNVERIFIED"}}

    def unknown(reason: str, node: dict | None) -> dict:
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_ADD_SCHEMA_VERSION),
                "source_evidence": {**evidence, "ruleset_version": I32_ADD_RULESET_VERSION,
                                    "unsupported": {"reason": reason,
                                                    "source_location": _cpp_binding_location(record, node)}}}

    structure = record["structure"]
    top = [node for node in _named_children(structure) if node.get("syntax") != "comment"]
    includes = [node for node in top if node.get("syntax") == "preproc_include"]
    functions = [node for node in top if node.get("syntax") == "function_definition"]
    if (structure.get("syntax") != "translation_unit" or len(includes) != 2
            or sum(_include_is(node, "<iostream>") for node in includes) != 1
            or sum(_include_is(node, "<cstdint>") for node in includes) != 1
            or len(functions) != 1 or len(top) != 3):
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", structure)

    function = functions[0]
    declarations = [node for node in _named_children(function) if node.get("syntax") == "function_declarator"]
    names = [_token_text(node) for declaration in declarations
             for node in _named_children(declaration) if node.get("syntax") == "identifier"]
    types = [node for node in _named_children(function) if node.get("syntax") == "primitive_type"]
    bodies = [node for node in _named_children(function) if node.get("syntax") == "compound_statement"]
    parameters = [node for declaration in declarations for node in _named_children(declaration)
                  if node.get("syntax") == "parameter_list"]
    if (names != ["main"] or len(types) != 1 or _token_text(types[0]) != "int"
            or len(parameters) != 1 or _named_children(parameters[0]) or len(bodies) != 1):
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", function)
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    if (len(statements) != 2 or [node.get("syntax") for node in statements]
            != ["expression_statement", "return_statement"]):
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", bodies[0])

    expressions = _named_children(statements[0])
    return_values = _named_children(statements[1])
    if (len(expressions) != 1 or len(return_values) != 1
            or return_values[0].get("syntax") != "number_literal" or _token_text(return_values[0]) != "0"):
        node = statements[1] if len(expressions) == 1 else statements[0]
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", node)

    operands, flatten_error = _flatten_left_shift(expressions[0])
    if (flatten_error or len(operands) != 3 or not _is_qualified_name(operands[0], "std::cout")
            or not _is_qualified_name(operands[2], "std::endl")
            or operands[1].get("syntax") != "parenthesized_expression"):
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", expressions[0])
    inner = _named_children(operands[1])
    if len(inner) != 1 or inner[0].get("syntax") != "binary_expression":
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", operands[1])
    addition = inner[0]
    addition_edges = _children(addition)
    if (len(addition_edges) != 3 or [edge.get("field") for edge in addition_edges]
            != ["left", "operator", "right"]
            or addition_edges[1]["node"].get("syntax") != "+"
            or _token_text(addition_edges[1]["node"]) != "+"):
        return unknown("INTEGER_ADD_OPERANDS_NOT_I32_LITERALS", addition)
    left, right = _field(addition, "left"), _field(addition, "right")
    left_value, left_error = _i32_cast_literal(record, raw, left or {})
    right_value, right_error = _i32_cast_literal(record, raw, right or {})
    if left_error or right_error:
        reason = left_error or right_error
        return unknown(reason, left if left_error else right)
    elif not -(2 ** 31) <= left_value + right_value <= 2 ** 31 - 1:
        reason = "INTEGER_ADD_RESULT_OVERFLOW"
        return unknown(reason, addition)
    else:
        result = make_i32_add_packet(left_value, right_value)
        return {"blind_input": result,
                "source_evidence": {**evidence, "ruleset_version": I32_ADD_RULESET_VERSION}}
    return unknown(reason, addition)


def _cpp_binding_location(record: dict, node: dict | None) -> dict:
    if not isinstance(node, dict):
        return {"status": "UNAVAILABLE", "reason": "NODE_SPAN_UNAVAILABLE"}
    node_id, syntax = node.get("node_id"), node.get("syntax")
    span = record.get("source_map", {}).get(node_id) if isinstance(node_id, str) else None
    if (not isinstance(syntax, str) or not isinstance(span, list) or len(span) != 4
            or any(type(value) is not int for value in span)):
        return {"status": "UNAVAILABLE", "reason": "NODE_SPAN_UNAVAILABLE"}
    return {"status": "VERIFIED", "node_id": node_id, "syntax": syntax,
            "span_utf8_bytes": list(span)}


def is_cpp_local_binding_candidate(record: dict) -> bool:
    """Select only parsed main functions that combine a local declaration and output statement."""
    if (not isinstance(record, dict) or record.get("language") != "cpp"
            or record.get("status") != "PARSED"):
        return False
    structure = record.get("structure")
    if not isinstance(structure, dict) or structure.get("syntax") != "translation_unit":
        return False
    functions = [node for node in _named_children(structure)
                 if node.get("syntax") == "function_definition"]
    if len(functions) != 1:
        return False
    function = functions[0]
    declarators = [node for node in _named_children(function)
                   if node.get("syntax") == "function_declarator"]
    names = [_token_text(node) for declaration in declarators for node in _named_children(declaration)
             if node.get("syntax") == "identifier"]
    bodies = [node for node in _named_children(function) if node.get("syntax") == "compound_statement"]
    if names != ["main"] or len(bodies) != 1:
        return False
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    kinds = [node.get("syntax") for node in statements]
    has_stdout_reference = any(_is_qualified_name(node, "std::cout") for node in _walk(bodies[0]))
    return ("declaration" in kinds and "expression_statement" in kinds and has_stdout_reference)


def is_cpp_i32_condition_candidate(record: dict) -> bool:
    """Select a parsed parameterless main with a direct local declaration and if statement."""
    if (not isinstance(record, dict) or record.get("language") != "cpp"
            or record.get("status") != "PARSED"):
        return False
    structure = record.get("structure")
    if not isinstance(structure, dict) or structure.get("syntax") != "translation_unit":
        return False
    functions = [node for node in _named_children(structure)
                 if node.get("syntax") == "function_definition"]
    if len(functions) != 1:
        return False
    function = functions[0]
    declarators = [node for node in _named_children(function) if node.get("syntax") == "function_declarator"]
    names = [_token_text(node) for declaration in declarators for node in _named_children(declaration)
             if node.get("syntax") == "identifier"]
    bodies = [node for node in _named_children(function) if node.get("syntax") == "compound_statement"]
    if names != ["main"] or len(bodies) != 1:
        return False
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    return any(node.get("syntax") == "if_statement" for node in statements)


def export_cpp_i32_condition_semantics(record: dict, source: str | bytes) -> dict:
    """Export one immutable binding, signed-i32 greater-than and two output branches as v5."""
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    source_hash = sha256(raw).hexdigest()
    legacy = export_cpp_semantics(record, raw)
    evidence = legacy.get("source_evidence") if isinstance(legacy, dict) else None
    bound = (isinstance(record, dict) and isinstance(evidence, dict)
             and "source_binding_status" not in evidence
             and evidence.get("source_sha256") == source_hash
             and evidence.get("parser") == record.get("parser")
             and evidence.get("version_id") == record.get("version_id")
             and evidence.get("source_map") == record.get("source_map"))
    if not bound:
        raw_reason = evidence.get("source_binding_status") if isinstance(evidence, dict) else None
        reason = (raw_reason if raw_reason in {"SOURCE_HASH_MISMATCH", "SOURCE_RECORD_UNVERIFIABLE",
                                               "SOURCE_STRUCTURE_MISMATCH"}
                  else "SOURCE_RECORD_UNVERIFIABLE")
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_CONDITION_SCHEMA_VERSION),
                "source_evidence": {"source_sha256": source_hash, "source_binding_status": "UNVERIFIED"}}
    source_evidence = {**evidence, "ruleset_version": I32_CONDITION_RULESET_VERSION}

    def unknown(reason: str, node: dict | None) -> dict:
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_CONDITION_SCHEMA_VERSION),
                "source_evidence": {**source_evidence,
                                    "unsupported": {"reason": reason,
                                                    "source_location": _cpp_binding_location(record, node)}}}

    structure = record.get("structure")
    top = [node for node in _named_children(structure) if node.get("syntax") != "comment"]
    includes = [node for node in top if node.get("syntax") == "preproc_include"]
    functions = [node for node in top if node.get("syntax") == "function_definition"]
    if (not isinstance(structure, dict) or structure.get("syntax") != "translation_unit"
            or len(includes) != 2 or sum(_include_is(node, "<iostream>") for node in includes) != 1
            or sum(_include_is(node, "<cstdint>") for node in includes) != 1
            or len(functions) != 1 or len(top) != 3):
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", structure)
    function = functions[0]
    declarations = [node for node in _named_children(function) if node.get("syntax") == "function_declarator"]
    names = [_token_text(node) for declaration in declarations
             for node in _named_children(declaration) if node.get("syntax") == "identifier"]
    types = [node for node in _named_children(function) if node.get("syntax") == "primitive_type"]
    bodies = [node for node in _named_children(function) if node.get("syntax") == "compound_statement"]
    params = [node for declaration in declarations for node in _named_children(declaration)
              if node.get("syntax") == "parameter_list"]
    function_edges = _children(function)
    if (names != ["main"] or len(types) != 1 or _token_text(types[0]) != "int"
            or len(declarations) != 1 or len(params) != 1 or _named_children(params[0])
            or len(bodies) != 1 or len(function_edges) != 3
            or [edge.get("field") for edge in function_edges] != ["type", "declarator", "body"]
            or function_edges[0]["node"] is not types[0]
            or function_edges[1]["node"] is not declarations[0]
            or function_edges[2]["node"] is not bodies[0]):
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", function)
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    if (len(statements) != 3
            or [node.get("syntax") for node in statements]
            != ["declaration", "if_statement", "return_statement"]):
        node = next((item for item in statements if item.get("syntax") == "if_statement"), bodies[0])
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", node)
    declaration, conditional, return_statement = statements
    declaration_children = _named_children(declaration)
    qualifiers = [node for node in declaration_children if node.get("syntax") == "type_qualifier"]
    declared_type = _field(declaration, "type")
    declarator = _field(declaration, "declarator")
    if (len(qualifiers) != 1 or _token_text(qualifiers[0]) != "const"
            or not _is_qualified_name(declared_type or {}, "std::int32_t")
            or not isinstance(declarator, dict) or declarator.get("syntax") != "init_declarator"
            or len(declaration_children) != 3 or declaration_children[0] is not qualifiers[0]
            or declaration_children[1] is not declared_type or declaration_children[2] is not declarator):
        return unknown("I32_CONDITION_TYPE_UNSUPPORTED", declaration)
    name_node, value_node = _field(declarator, "declarator"), _field(declarator, "value")
    if (not isinstance(name_node, dict) or name_node.get("syntax") != "identifier"
            or not isinstance(value_node, dict) or _named_children(declarator) != [name_node, value_node]
            or not _token_text(name_node).isascii() or not _token_text(name_node).isidentifier()):
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", declarator)
    import re
    binding_spelling = _span_text(record, raw, value_node)
    if re.fullmatch(r"-?(?:0|[1-9][0-9]*)", binding_spelling) is None:
        return unknown("I32_CONDITION_LITERAL_INVALID", value_node)
    binding_value = int(binding_spelling, 10)
    if not -(2 ** 31) <= binding_value <= 2 ** 31 - 1:
        return unknown("I32_CONDITION_LITERAL_INVALID", value_node)
    returns = _named_children(return_statement)
    if (len(returns) != 1 or returns[0].get("syntax") != "number_literal"
            or _token_text(returns[0]) != "0"):
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", return_statement)

    condition_node = _field(conditional, "condition")
    consequence = _field(conditional, "consequence")
    alternative = _field(conditional, "alternative")
    condition_edges = _children(conditional)
    condition_clause_edges = _children(condition_node) if isinstance(condition_node, dict) else []
    if (condition_node is None or condition_node.get("syntax") != "condition_clause"
            or [edge.get("field") for edge in condition_clause_edges] != [None, "value", None]
            or not isinstance(consequence, dict) or consequence.get("syntax") != "compound_statement"
            or not isinstance(alternative, dict) or alternative.get("syntax") != "else_clause"
            or [edge.get("field") for edge in condition_edges] != [None, "condition", "consequence", "alternative"]
            or any(_tree_has_error(edge["node"]) for edge in condition_edges)):
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", conditional)
    comparison = _field(condition_node, "value")
    comparison_edges = _children(comparison) if isinstance(comparison, dict) else []
    if (not isinstance(comparison, dict) or comparison.get("syntax") != "binary_expression"
            or len(comparison_edges) != 3
            or [edge.get("field") for edge in comparison_edges] != ["left", "operator", "right"]):
        return unknown("I32_CONDITION_TYPE_UNSUPPORTED", condition_node)
    operator = _field(comparison, "operator")
    if not isinstance(operator, dict) or _token_text(operator) != ">":
        return unknown("I32_CONDITION_OPERATOR_UNSUPPORTED", operator or comparison)
    read_node = _field(comparison, "left")
    if (not isinstance(read_node, dict) or read_node.get("syntax") != "identifier"
            or _token_text(read_node) != _token_text(name_node)):
        return unknown("I32_CONDITION_TYPE_UNSUPPORTED", read_node or comparison)
    threshold_node = _field(comparison, "right")
    threshold, threshold_error = _i32_cast_literal(record, raw, threshold_node or {})
    if threshold_error:
        reason = ("I32_CONDITION_TYPE_UNSUPPORTED"
                  if threshold_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_CONDITION_LITERAL_INVALID")
        return unknown(reason, threshold_node or comparison)

    def branch_value(body: dict) -> tuple[int | None, str | None, dict]:
        branch_statements = [node for node in _named_children(body) if node.get("syntax") != "comment"]
        if len(branch_statements) != 1 or branch_statements[0].get("syntax") != "expression_statement":
            node = branch_statements[0] if branch_statements else body
            return None, "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", node
        expressions = _named_children(branch_statements[0])
        if len(expressions) != 1:
            return None, "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", branch_statements[0]
        operands, error = _flatten_left_shift(expressions[0])
        if (error or len(operands) != 3 or not _is_qualified_name(operands[0], "std::cout")
                or not _is_qualified_name(operands[2], "std::endl")):
            return None, "I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", expressions[0]
        literal, literal_error = _i32_cast_literal(record, raw, operands[1])
        if literal_error:
            reason = ("I32_CONDITION_TYPE_UNSUPPORTED"
                      if literal_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                      else "I32_CONDITION_LITERAL_INVALID")
            return None, reason, operands[1]
        return literal, None, operands[1]

    then_value, then_error, then_node = branch_value(consequence)
    if then_error:
        return unknown(then_error, then_node)
    else_bodies = [node for node in _named_children(alternative) if node.get("syntax") != "comment"]
    if len(else_bodies) != 1 or else_bodies[0].get("syntax") != "compound_statement":
        return unknown("I32_CONDITION_STATEMENT_SHAPE_UNSUPPORTED", alternative)
    else_value, else_error, else_node = branch_value(else_bodies[0])
    if else_error:
        return unknown(else_error, else_node)
    return {"blind_input": make_i32_condition_packet(
        binding_value, threshold, then_value, else_value,
        name=_token_text(name_node), scope="entry-block"),
        "source_evidence": source_evidence}


def is_cpp_i32_loop_candidate(record: dict) -> bool:
    """Select any source containing a parsed while statement for v6 fail-closed handling."""
    if (not isinstance(record, dict) or record.get("language") != "cpp"
            or record.get("status") != "PARSED"):
        return False
    structure = record.get("structure")
    return (isinstance(structure, dict) and structure.get("syntax") == "translation_unit"
            and any(node.get("syntax") == "while_statement" for node in _walk(structure)))


def export_cpp_i32_loop_semantics(record: dict, source: str | bytes) -> dict:
    """Export one bounded mutable-counter while loop or a source-located v6 UNKNOWN."""
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    source_hash = sha256(raw).hexdigest()
    legacy = export_cpp_semantics(record, raw)
    evidence = legacy.get("source_evidence") if isinstance(legacy, dict) else None
    bound = (isinstance(record, dict) and isinstance(evidence, dict)
             and "source_binding_status" not in evidence
             and evidence.get("source_sha256") == source_hash
             and evidence.get("parser") == record.get("parser")
             and evidence.get("version_id") == record.get("version_id")
             and evidence.get("source_map") == record.get("source_map"))
    if not bound:
        return {"blind_input": partial_semantic_ir("SOURCE_RECORD_UNVERIFIABLE",
                                                   schema_version=I32_LOOP_SCHEMA_VERSION),
                "source_evidence": {"source_sha256": source_hash,
                                    "source_binding_status": "UNVERIFIED"}}
    source_evidence = {**evidence, "ruleset_version": I32_LOOP_RULESET_VERSION}

    def unknown(reason: str, node: dict | None) -> dict:
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_LOOP_SCHEMA_VERSION),
                "source_evidence": {**source_evidence,
                                    "unsupported": {"reason": reason,
                                                    "source_location": _cpp_binding_location(record, node)}}}

    structure = record.get("structure")
    top = [node for node in _named_children(structure) if node.get("syntax") != "comment"]
    includes = [node for node in top if node.get("syntax") == "preproc_include"]
    functions = [node for node in top if node.get("syntax") == "function_definition"]
    if (structure.get("syntax") != "translation_unit" or len(top) != 3 or len(includes) != 2
            or sum(_include_is(node, "<iostream>") for node in includes) != 1
            or sum(_include_is(node, "<cstdint>") for node in includes) != 1 or len(functions) != 1):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", structure)
    function = functions[0]
    function_edges = _children(function)
    function_nodes = _named_children(function)
    declarators = [node for node in function_nodes if node.get("syntax") == "function_declarator"]
    return_types = [node for node in function_nodes if node.get("syntax") == "primitive_type"]
    bodies = [node for node in function_nodes if node.get("syntax") == "compound_statement"]
    if (len(function_nodes) != 3 or len(function_edges) != 3
            or [edge.get("field") for edge in function_edges] != ["type", "declarator", "body"]
            or len(return_types) != 1 or _token_text(return_types[0]) != "int"
            or len(declarators) != 1 or len(bodies) != 1):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", function)
    declaration = declarators[0]
    decl_children = _named_children(declaration)
    parameter_lists = [node for node in decl_children if node.get("syntax") == "parameter_list"]
    identifiers = [node for node in decl_children if node.get("syntax") == "identifier"]
    if len(parameter_lists) != 1 or len(identifiers) != 1:
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", declaration)
    if (_token_text(identifiers[0]) != "main" or _named_children(parameter_lists[0])
            or len(decl_children) != 2):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", declaration)
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    body_edges = _children(bodies[0])
    if (len(statements) != 3 or [node.get("syntax") for node in statements]
            != ["declaration", "while_statement", "return_statement"]
            or [edge["node"].get("syntax") for edge in body_edges]
            != ["{", "declaration", "while_statement", "return_statement", "}"]):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", bodies[0])
    declaration_node, while_node, return_node = statements
    declaration_edges = _children(declaration_node)
    declaration_nodes = _named_children(declaration_node)
    types = [node for node in declaration_nodes if node.get("syntax") == "qualified_identifier"]
    declarators = [node for node in declaration_nodes if node.get("syntax") == "init_declarator"]
    if (len(declaration_nodes) != 2 or len(declaration_edges) != 3
            or [edge.get("field") for edge in declaration_edges] != ["type", "declarator", None]
            or [edge["node"].get("syntax") for edge in declaration_edges]
            != ["qualified_identifier", "init_declarator", ";"]
            or len(types) != 1 or not _is_qualified_name(types[0], "std::int32_t")
            or len(declarators) != 1):
        return unknown("I32_LOOP_TYPE_UNSUPPORTED", declaration_node)
    init = declarators[0]
    init_edges = _children(init)
    init_nodes = _named_children(init)
    name_node = _field(init, "declarator")
    initial_node = _field(init, "value")
    if (len(init_edges) != 3 or [edge.get("field") for edge in init_edges]
            != ["declarator", None, "value"] or len(init_nodes) != 2
            or name_node is None or name_node.get("syntax") != "identifier"
            or initial_node is None or init_nodes != [name_node, initial_node]):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", init)
    name = _token_text(name_node)
    start, start_error = _i32_cast_literal(record, raw, initial_node)
    if start_error:
        reason = ("I32_LOOP_TYPE_UNSUPPORTED" if start_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_LOOP_LITERAL_INVALID")
        return unknown(reason, initial_node)

    while_edges = _children(while_node)
    condition_clause = _field(while_node, "condition")
    loop_body = _field(while_node, "body")
    if (len(while_edges) != 3 or [edge.get("field") for edge in while_edges] != [None, "condition", "body"]
            or while_edges[0]["node"].get("syntax") != "while"
            or condition_clause is None or condition_clause.get("syntax") != "condition_clause"
            or loop_body is None or loop_body.get("syntax") != "compound_statement"
            or any(_tree_has_error(edge["node"]) for edge in while_edges)):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", while_node)
    condition_edges = _children(condition_clause)
    if ([edge["node"].get("syntax") for edge in condition_edges] != ["(", "binary_expression", ")"]
            or [edge.get("field") for edge in condition_edges] != [None, "value", None]):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", condition_clause)
    comparison = _field(condition_clause, "value")
    comparison_edges = _children(comparison) if isinstance(comparison, dict) else []
    if (not isinstance(comparison, dict) or comparison.get("syntax") != "binary_expression"
            or len(comparison_edges) != 3
            or [edge.get("field") for edge in comparison_edges] != ["left", "operator", "right"]):
        return unknown("I32_LOOP_TYPE_UNSUPPORTED", condition_clause)
    operator = _field(comparison, "operator")
    if operator is None or _token_text(operator) != "<":
        return unknown("I32_LOOP_OPERATOR_UNSUPPORTED", operator or comparison)
    read_node = _field(comparison, "left")
    if read_node is None or read_node.get("syntax") != "identifier" or _token_text(read_node) != name:
        return unknown("I32_LOOP_TYPE_UNSUPPORTED", read_node or comparison)
    bound_node = _field(comparison, "right")
    stop, stop_error = _i32_cast_literal(record, raw, bound_node or {})
    if stop_error:
        reason = ("I32_LOOP_TYPE_UNSUPPORTED" if stop_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_LOOP_LITERAL_INVALID")
        return unknown(reason, bound_node or comparison)

    loop_statements = [node for node in _named_children(loop_body) if node.get("syntax") != "comment"]
    loop_edges = _children(loop_body)
    if ([node.get("syntax") for node in loop_statements] != ["expression_statement", "expression_statement"]
            or [edge["node"].get("syntax") for edge in loop_edges]
            != ["{", "expression_statement", "expression_statement", "}"]):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", loop_body)
    output_statement, update_statement = loop_statements
    output_statement_edges = _children(output_statement)
    update_statement_edges = _children(update_statement)
    if ([edge["node"].get("syntax") for edge in output_statement_edges] != ["binary_expression", ";"]
            or [edge["node"].get("syntax") for edge in update_statement_edges]
            != ["assignment_expression", ";"]):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", loop_body)
    output_nodes = _named_children(output_statement)
    if len(output_nodes) != 1:
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", output_statement)
    operands, stream_error = _flatten_left_shift(output_nodes[0])
    if (stream_error or len(operands) != 3 or not _is_qualified_name(operands[0], "std::cout")
            or not _is_qualified_name(operands[2], "std::endl")
            or operands[1].get("syntax") != "identifier" or _token_text(operands[1]) != name):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", output_nodes[0])
    update_nodes = _named_children(update_statement)
    update = update_nodes[0] if len(update_nodes) == 1 else None
    update_edges = _children(update) if isinstance(update, dict) else []
    update_operator = _field(update, "operator") if isinstance(update, dict) else None
    update_name = _field(update, "left") if isinstance(update, dict) else None
    step_node = _field(update, "right") if isinstance(update, dict) else None
    if (not isinstance(update, dict) or update.get("syntax") != "assignment_expression"
            or len(update_edges) != 3 or [edge.get("field") for edge in update_edges]
            != ["left", "operator", "right"] or update_name is None
            or update_name.get("syntax") != "identifier" or _token_text(update_name) != name):
        return unknown("I32_LOOP_STEP_UNSUPPORTED", update or update_statement)
    if update_operator is None or _token_text(update_operator) != "+=":
        return unknown("I32_LOOP_STEP_UNSUPPORTED", update_operator or update)
    step, step_error = _i32_cast_literal(record, raw, step_node or {})
    if step_error:
        reason = ("I32_LOOP_TYPE_UNSUPPORTED" if step_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                  else "I32_LOOP_LITERAL_INVALID")
        return unknown(reason, step_node or update)
    if step <= 0:
        return unknown("I32_LOOP_STEP_UNSUPPORTED", step_node)
    return_nodes = _named_children(return_node)
    return_edges = _children(return_node)
    if (len(return_nodes) != 1 or return_nodes[0].get("syntax") != "number_literal"
            or _token_text(return_nodes[0]) != "0"
            or [edge["node"].get("syntax") for edge in return_edges] != ["return", "number_literal", ";"]):
        return unknown("I32_LOOP_STATEMENT_SHAPE_UNSUPPORTED", return_node)
    iterations = ((stop - start + step - 1) // step) if start < stop else 0
    if iterations > I32_LOOP_MAX_ITERATIONS:
        return unknown("I32_LOOP_ITERATION_LIMIT", while_node)
    if start + iterations * step > 2 ** 31 - 1:
        return unknown("I32_LOOP_UPDATE_OVERFLOW", step_node)
    return {"blind_input": make_i32_counted_loop_packet(start, stop, step, name=name, scope="entry-block"),
            "source_evidence": source_evidence}


def is_cpp_i32_branch_loop_candidate(record: dict) -> bool:
    if (not isinstance(record, dict) or record.get("language") != "cpp"
            or record.get("status") != "PARSED"):
        return False
    structure = record.get("structure")
    return (isinstance(structure, dict) and structure.get("syntax") == "translation_unit"
            and any(node.get("syntax") == "while_statement"
                    and any(child.get("syntax") == "if_statement" for child in _walk(node))
                    for node in _walk(structure)))


def export_cpp_i32_branch_loop_semantics(record: dict, source: str | bytes) -> dict:
    """Export one exact GT branch inside the bounded mutable i32 loop composition."""
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    source_hash = sha256(raw).hexdigest()
    legacy = export_cpp_semantics(record, raw)
    evidence = legacy.get("source_evidence") if isinstance(legacy, dict) else None
    bound = (isinstance(record, dict) and isinstance(evidence, dict)
             and "source_binding_status" not in evidence
             and evidence.get("source_sha256") == source_hash
             and evidence.get("parser") == record.get("parser")
             and evidence.get("version_id") == record.get("version_id")
             and evidence.get("source_map") == record.get("source_map"))
    if not bound:
        return {"blind_input": partial_semantic_ir("SOURCE_RECORD_UNVERIFIABLE",
                                                   schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION),
                "source_evidence": {"source_sha256": source_hash,
                                    "source_binding_status": "UNVERIFIED"}}
    source_evidence = {**evidence, "ruleset_version": I32_BRANCH_LOOP_RULESET_VERSION}

    def unknown(reason: str, node: dict | None) -> dict:
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_BRANCH_LOOP_SCHEMA_VERSION),
                "source_evidence": {**source_evidence,
                                    "unsupported": {"reason": reason,
                                                    "source_location": _cpp_binding_location(record, node)}}}

    structure = record.get("structure")
    top = [node for node in _named_children(structure) if node.get("syntax") != "comment"]
    includes = [node for node in top if node.get("syntax") == "preproc_include"]
    functions = [node for node in top if node.get("syntax") == "function_definition"]
    if (structure.get("syntax") != "translation_unit" or len(top) != 3 or len(includes) != 2
            or sum(_include_is(node, "<iostream>") for node in includes) != 1
            or sum(_include_is(node, "<cstdint>") for node in includes) != 1 or len(functions) != 1):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", structure)
    function = functions[0]
    function_edges, function_nodes = _children(function), _named_children(function)
    declarators = [node for node in function_nodes if node.get("syntax") == "function_declarator"]
    return_types = [node for node in function_nodes if node.get("syntax") == "primitive_type"]
    bodies = [node for node in function_nodes if node.get("syntax") == "compound_statement"]
    if (len(function_nodes) != 3 or len(function_edges) != 3
            or [edge.get("field") for edge in function_edges] != ["type", "declarator", "body"]
            or len(return_types) != 1 or _token_text(return_types[0]) != "int"
            or len(declarators) != 1 or len(bodies) != 1):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", function)
    declaration = declarators[0]
    decl_children = _named_children(declaration)
    parameters = [node for node in decl_children if node.get("syntax") == "parameter_list"]
    identifiers = [node for node in decl_children if node.get("syntax") == "identifier"]
    if (len(parameters) != 1 or len(identifiers) != 1 or _token_text(identifiers[0]) != "main"
            or _named_children(parameters[0]) or len(decl_children) != 2):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", declaration)
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    body_edges = _children(bodies[0])
    if ([node.get("syntax") for node in statements] != ["declaration", "while_statement", "return_statement"]
            or [edge["node"].get("syntax") for edge in body_edges]
            != ["{", "declaration", "while_statement", "return_statement", "}"]):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", bodies[0])
    declaration_node, while_node, return_node = statements
    declaration_edges, declaration_nodes = _children(declaration_node), _named_children(declaration_node)
    types = [node for node in declaration_nodes if node.get("syntax") == "qualified_identifier"]
    initializers = [node for node in declaration_nodes if node.get("syntax") == "init_declarator"]
    if (len(declaration_nodes) != 2 or len(declaration_edges) != 3
            or [edge.get("field") for edge in declaration_edges] != ["type", "declarator", None]
            or [edge["node"].get("syntax") for edge in declaration_edges]
            != ["qualified_identifier", "init_declarator", ";"]
            or len(types) != 1 or not _is_qualified_name(types[0], "std::int32_t") or len(initializers) != 1):
        return unknown("I32_BRANCH_LOOP_TYPE_UNSUPPORTED", declaration_node)
    init = initializers[0]
    init_edges, init_nodes = _children(init), _named_children(init)
    name_node, initial_node = _field(init, "declarator"), _field(init, "value")
    if (len(init_edges) != 3 or [edge.get("field") for edge in init_edges] != ["declarator", None, "value"]
            or len(init_nodes) != 2 or name_node is None or name_node.get("syntax") != "identifier"
            or initial_node is None or init_nodes != [name_node, initial_node]):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", init)
    name = _token_text(name_node)
    start, error = _i32_cast_literal(record, raw, initial_node)
    if error or start < 0:
        return unknown("I32_BRANCH_LOOP_TYPE_UNSUPPORTED" if error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                       else "I32_BRANCH_LOOP_LITERAL_INVALID", initial_node)

    while_edges = _children(while_node)
    condition_clause, loop_body = _field(while_node, "condition"), _field(while_node, "body")
    if (len(while_edges) != 3 or [edge.get("field") for edge in while_edges] != [None, "condition", "body"]
            or while_edges[0]["node"].get("syntax") != "while"
            or condition_clause is None or condition_clause.get("syntax") != "condition_clause"
            or loop_body is None or loop_body.get("syntax") != "compound_statement"
            or any(_tree_has_error(edge["node"]) for edge in while_edges)):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", while_node)

    def parse_comparison(clause: dict, operator_text: str, low: int, high: int):
        if not isinstance(clause, dict):
            return None, "I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", structure
        edges = _children(clause)
        comparison = _field(clause, "value")
        cmp_edges = _children(comparison) if isinstance(comparison, dict) else []
        if ([edge["node"].get("syntax") for edge in edges] != ["(", "binary_expression", ")"]
                or [edge.get("field") for edge in edges] != [None, "value", None]
                or not isinstance(comparison, dict) or len(cmp_edges) != 3
                or [edge.get("field") for edge in cmp_edges] != ["left", "operator", "right"]):
            return None, "I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", clause
        operator = _field(comparison, "operator")
        if operator is None or _token_text(operator) != operator_text:
            return None, "I32_BRANCH_LOOP_OPERATOR_UNSUPPORTED", operator or comparison
        left, right = _field(comparison, "left"), _field(comparison, "right")
        if left is None or left.get("syntax") != "identifier" or _token_text(left) != name:
            return None, "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", left or comparison
        value, parse_error = _i32_cast_literal(record, raw, right or {})
        if parse_error:
            reason = ("I32_BRANCH_LOOP_TYPE_UNSUPPORTED"
                      if parse_error == "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                      else "I32_BRANCH_LOOP_LITERAL_INVALID")
            return None, reason, right or comparison
        if not low <= value <= high:
            return None, "I32_BRANCH_LOOP_LITERAL_INVALID", right
        return value, None, None

    bound, error, bad = parse_comparison(condition_clause, "<", 0, 2 ** 31 - 1)
    if error:
        return unknown(error, bad)
    loop_statements = [node for node in _named_children(loop_body) if node.get("syntax") != "comment"]
    loop_edges = _children(loop_body)
    if ([node.get("syntax") for node in loop_statements] != ["if_statement", "expression_statement"]
            or [edge["node"].get("syntax") for edge in loop_edges]
            != ["{", "if_statement", "expression_statement", "}"]):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", loop_body)
    if_node, update_statement = loop_statements
    if_edges = _children(if_node)
    if_clause, then_body, alternative = (_field(if_node, "condition"), _field(if_node, "consequence"),
                                         _field(if_node, "alternative"))
    if (len(if_edges) != 4 or [edge.get("field") for edge in if_edges]
            != [None, "condition", "consequence", "alternative"]
            or if_edges[0]["node"].get("syntax") != "if"
            or then_body is None or then_body.get("syntax") != "compound_statement"
            or alternative is None or alternative.get("syntax") != "else_clause"):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", if_node)
    branch_edges = _children(alternative)
    else_body = branch_edges[1]["node"] if len(branch_edges) == 2 else None
    if ([edge["node"].get("syntax") for edge in branch_edges] != ["else", "compound_statement"]
            or len(branch_edges) != 2 or else_body is None or else_body.get("syntax") != "compound_statement"):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", alternative)
    threshold, error, bad = parse_comparison(if_clause, ">", -(2 ** 31), 2 ** 31 - 1)
    if error:
        return unknown(error, bad)

    def parse_output(compound: dict):
        body = [node for node in _named_children(compound) if node.get("syntax") != "comment"]
        edges = _children(compound)
        if (len(body) != 1 or body[0].get("syntax") != "expression_statement"
                or len(edges) != 3 or [edge["node"].get("syntax") for edge in edges]
                != ["{", "expression_statement", "}"]):
            return None, body[0] if body else compound
        statement_children = _named_children(body[0])
        if len(statement_children) != 1:
            return None, body[0]
        operands, stream_error = _flatten_left_shift(statement_children[0])
        if (stream_error or len(operands) != 3 or not _is_qualified_name(operands[0], "std::cout")
                or not _is_qualified_name(operands[2], "std::endl")):
            return None, statement_children[0]
        value, parse_error = _i32_cast_literal(record, raw, operands[1])
        return (value, None) if parse_error is None else (None, operands[1])

    then_value, bad = parse_output(then_body)
    if bad is not None:
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", bad)
    else_value, bad = parse_output(else_body)
    if bad is not None:
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", bad)
    update_children = _named_children(update_statement)
    update = update_children[0] if len(update_children) == 1 else None
    update_edges = _children(update) if isinstance(update, dict) else []
    update_name, update_operator, step_node = (_field(update, "left"), _field(update, "operator"), _field(update, "right")) \
        if isinstance(update, dict) else (None, None, None)
    if (not isinstance(update, dict) or update.get("syntax") != "assignment_expression"
            or len(update_edges) != 3 or [edge.get("field") for edge in update_edges]
            != ["left", "operator", "right"] or update_name is None
            or update_name.get("syntax") != "identifier" or _token_text(update_name) != name
            or update_operator is None or _token_text(update_operator) != "+="):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", update or update_statement)
    step, error = _i32_cast_literal(record, raw, step_node or {})
    if error or step <= 0:
        return unknown("I32_BRANCH_LOOP_LITERAL_INVALID" if error != "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS"
                       else "I32_BRANCH_LOOP_TYPE_UNSUPPORTED", step_node or update)
    return_nodes = _named_children(return_node)
    if (len(return_nodes) != 1 or return_nodes[0].get("syntax") != "number_literal"
            or _token_text(return_nodes[0]) != "0"):
        return unknown("I32_BRANCH_LOOP_STATEMENT_SHAPE_UNSUPPORTED", return_node)
    iterations = ((bound - start + step - 1) // step) if start < bound else 0
    if iterations > I32_LOOP_MAX_ITERATIONS:
        return unknown("I32_BRANCH_LOOP_ITERATION_LIMIT", while_node)
    if start + iterations * step > 2 ** 31 - 1:
        return unknown("I32_BRANCH_LOOP_UPDATE_OVERFLOW", step_node)
    return {"blind_input": make_i32_branch_loop_packet(start, bound, step, threshold,
                                                        then_value, else_value,
                                                        name=name, scope="entry-block"),
            "source_evidence": source_evidence}


def is_cpp_i32_add_candidate(record: dict) -> bool:
    """Select a source-bound main output expression that structurally contains integer addition."""
    if (not isinstance(record, dict) or record.get("language") != "cpp"
            or record.get("status") != "PARSED"):
        return False
    structure = record.get("structure")
    if not isinstance(structure, dict) or structure.get("syntax") != "translation_unit":
        return False
    functions = [node for node in _named_children(structure)
                 if node.get("syntax") == "function_definition"]
    if len(functions) != 1:
        return False
    function = functions[0]
    declarators = [node for node in _named_children(function)
                   if node.get("syntax") == "function_declarator"]
    names = [_token_text(node) for declaration in declarators for node in _named_children(declaration)
             if node.get("syntax") == "identifier"]
    bodies = [node for node in _named_children(function) if node.get("syntax") == "compound_statement"]
    if names != ["main"] or len(bodies) != 1:
        return False
    for statement in _named_children(bodies[0]):
        if statement.get("syntax") != "expression_statement":
            continue
        expressions = _named_children(statement)
        if len(expressions) != 1:
            continue
        nodes = list(_walk(expressions[0]))
        if (any(_is_qualified_name(node, "std::cout") for node in nodes)
                and any(node.get("syntax") == "binary_expression"
                        and _token_text(_field(node, "operator") or {}) == "+" for node in nodes)):
            return True
    return False


def export_cpp_i32_local_binding_semantics(record: dict, source: str | bytes) -> dict:
    """Export one const i32 binding/read as v3, or its checked literal-add composition as v4."""
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    source_hash = sha256(raw).hexdigest()
    legacy = export_cpp_semantics(record, raw)
    evidence = legacy.get("source_evidence") if isinstance(legacy, dict) else None
    bound = (isinstance(record, dict) and isinstance(evidence, dict)
             and "source_binding_status" not in evidence
             and evidence.get("source_sha256") == source_hash
             and evidence.get("parser") == record.get("parser")
             and evidence.get("version_id") == record.get("version_id")
             and evidence.get("source_map") == record.get("source_map"))
    if not bound:
        raw_reason = evidence.get("source_binding_status") if isinstance(evidence, dict) else None
        reason = (raw_reason if raw_reason in {"SOURCE_HASH_MISMATCH", "SOURCE_RECORD_UNVERIFIABLE",
                                               "SOURCE_STRUCTURE_MISMATCH"}
                  else "SOURCE_RECORD_UNVERIFIABLE")
        return {"blind_input": partial_semantic_ir(reason,
                                                   schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION),
                "source_evidence": {"source_sha256": source_hash,
                                    "source_binding_status": "UNVERIFIED"}}

    source_evidence = {**evidence, "ruleset_version": LOCAL_BINDING_RULESET_VERSION}

    def unknown(reason: str, node: dict | None) -> dict:
        return {"blind_input": partial_semantic_ir(reason,
                                                   schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION),
                "source_evidence": {**source_evidence,
                                    "unsupported": {"reason": reason,
                                                    "source_location": _cpp_binding_location(record, node)}}}

    def add_unknown(reason: str, node: dict | None) -> dict:
        return {"blind_input": partial_semantic_ir(reason, schema_version=I32_BINDING_ADD_SCHEMA_VERSION),
                "source_evidence": {**source_evidence, "ruleset_version": I32_BINDING_ADD_RULESET_VERSION,
                                    "unsupported": {"reason": reason,
                                                    "source_location": _cpp_binding_location(record, node)}}}

    structure = record.get("structure")
    top = [node for node in _named_children(structure) if node.get("syntax") != "comment"]
    includes = [node for node in top if node.get("syntax") == "preproc_include"]
    functions = [node for node in top if node.get("syntax") == "function_definition"]
    if (not isinstance(structure, dict) or structure.get("syntax") != "translation_unit"
            or len(includes) != 2 or sum(_include_is(node, "<iostream>") for node in includes) != 1
            or sum(_include_is(node, "<cstdint>") for node in includes) != 1
            or len(functions) != 1 or len(top) != 3):
        return unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", structure)
    function = functions[0]
    declarations = [node for node in _named_children(function) if node.get("syntax") == "function_declarator"]
    names = [_token_text(node) for declaration in declarations
             for node in _named_children(declaration) if node.get("syntax") == "identifier"]
    types = [node for node in _named_children(function) if node.get("syntax") == "primitive_type"]
    bodies = [node for node in _named_children(function) if node.get("syntax") == "compound_statement"]
    params = [node for declaration in declarations for node in _named_children(declaration)
              if node.get("syntax") == "parameter_list"]
    function_children = _named_children(function)
    declaration_children = _named_children(declarations[0]) if len(declarations) == 1 else []
    if (names != ["main"] or len(types) != 1 or _token_text(types[0]) != "int"
            or len(params) != 1 or _named_children(params[0]) or len(bodies) != 1):
        return unknown("I32_LOCAL_BINDING_SCOPE_UNSUPPORTED", function)
    if (len(function_children) != 3 or function_children[0] is not types[0]
            or function_children[1] is not declarations[0] or function_children[2] is not bodies[0]
            or len(declaration_children) != 2 or declaration_children[0].get("syntax") != "identifier"
            or declaration_children[1] is not params[0]):
        return unknown("I32_LOCAL_BINDING_SCOPE_UNSUPPORTED", function)
    statements = [node for node in _named_children(bodies[0]) if node.get("syntax") != "comment"]
    if (len(statements) != 3 or [node.get("syntax") for node in statements]
            != ["declaration", "expression_statement", "return_statement"]):
        kinds = [node.get("syntax") for node in statements]
        later_declarations = [node for node in statements[1:] if node.get("syntax") == "declaration"]
        later_names = {_token_text(name_node) for node in later_declarations
                       for declarator_node in _named_children(node)
                       if declarator_node.get("syntax") == "init_declarator"
                       for name_node in [_field(declarator_node, "declarator")]
                       if isinstance(name_node, dict) and name_node.get("syntax") == "identifier"}
        earlier_reads = {_token_text(node) for node in _walk(statements[0])
                         if node.get("syntax") == "identifier"} if statements else set()
        if kinds and kinds[0] == "expression_statement" and later_names & earlier_reads:
            reason = "I32_LOCAL_BINDING_USE_BEFORE_DEFINITION"
        elif kinds and kinds[0] == "declaration" and kinds.count("declaration") > 1:
            reason = "I32_LOCAL_BINDING_REASSIGNMENT_UNSUPPORTED"
        else:
            reason = "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED"
        return unknown(reason, bodies[0])

    declaration, output_statement, return_statement = statements
    declaration_children = _named_children(declaration)
    qualifiers = [node for node in _named_children(declaration) if node.get("syntax") == "type_qualifier"]
    declared_type = _field(declaration, "type")
    declarator = _field(declaration, "declarator")
    if (len(qualifiers) != 1 or _token_text(qualifiers[0]) != "const"
            or not _is_qualified_name(declared_type or {}, "std::int32_t")
            or not isinstance(declarator, dict) or declarator.get("syntax") != "init_declarator"):
        reason = ("I32_LOCAL_BINDING_TYPE_UNSUPPORTED"
                  if declared_type is not None else "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED")
        return unknown(reason, declaration)
    if (len(declaration_children) != 3 or declaration_children[0] is not qualifiers[0]
            or declaration_children[1] is not declared_type or declaration_children[2] is not declarator):
        return unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", declaration)
    name_node = _field(declarator, "declarator")
    value_node = _field(declarator, "value")
    if (not isinstance(name_node, dict) or name_node.get("syntax") != "identifier"
            or not isinstance(value_node, dict) or value_node.get("syntax") != "number_literal"
            or _named_children(declarator) != [name_node, value_node]):
        return unknown("I32_LOCAL_BINDING_LITERAL_INVALID", declarator)
    name = _token_text(name_node)
    spelling = _span_text(record, raw, value_node)
    import re
    if not name or not name.isascii() or not name.isidentifier():
        return unknown("I32_LOCAL_BINDING_READ_UNRESOLVED", name_node)
    if re.fullmatch(r"-?(?:0|[1-9][0-9]*)", spelling) is None:
        return unknown("I32_LOCAL_BINDING_LITERAL_INVALID", value_node)
    try:
        value = int(spelling, 10)
    except ValueError:
        return unknown("I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE", value_node)
    if not -(2 ** 31) <= value <= 2 ** 31 - 1:
        return unknown("I32_LOCAL_BINDING_VALUE_OUT_OF_I32_RANGE", value_node)

    expressions = _named_children(output_statement)
    returns = _named_children(return_statement)
    if (len(expressions) != 1 or len(returns) != 1 or returns[0].get("syntax") != "number_literal"
            or _token_text(returns[0]) != "0"):
        return unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", output_statement)
    if _named_children(output_statement) != expressions or _named_children(return_statement) != returns:
        return unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", output_statement)
    operands, flatten_error = _flatten_left_shift(expressions[0])
    if (flatten_error or len(operands) != 3 or not _is_qualified_name(operands[0], "std::cout")
            or not _is_qualified_name(operands[2], "std::endl")):
        return unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", expressions[0])
    output_value = operands[1]
    if output_value.get("syntax") == "parenthesized_expression":
        nested = _named_children(output_value)
        if len(nested) != 1 or nested[0].get("syntax") != "binary_expression":
            return unknown("I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED", output_value)
        output_value = nested[0]
    if output_value.get("syntax") == "binary_expression":
        addition = output_value
        addition_edges = _children(addition)
        if (len(addition_edges) != 3 or [edge.get("field") for edge in addition_edges]
                != ["left", "operator", "right"]
                or addition_edges[1]["node"].get("syntax") != "+"
                or _token_text(addition_edges[1]["node"]) != "+"):
            return add_unknown("I32_BINDING_ADD_SHAPE_UNSUPPORTED", addition)
        read_node, literal_node = _field(addition, "left"), _field(addition, "right")
        if not isinstance(read_node, dict) or read_node.get("syntax") != "identifier" \
                or _token_text(read_node) != name:
            return add_unknown("I32_BINDING_ADD_READ_UNRESOLVED", read_node or addition)
        literal, literal_error = _i32_cast_literal(record, raw, literal_node or {})
        if literal_error:
            return add_unknown("I32_BINDING_ADD_LITERAL_INVALID", literal_node or addition)
        if not -(2 ** 31) <= value + literal <= 2 ** 31 - 1:
            return add_unknown("I32_BINDING_ADD_RESULT_OVERFLOW", addition)
        return {"blind_input": make_i32_binding_add_packet(value, literal, name=name,
                                                           scope="entry-block"),
                "source_evidence": {**source_evidence, "ruleset_version": I32_BINDING_ADD_RULESET_VERSION}}
    if operands[1].get("syntax") != "identifier" or _token_text(operands[1]) != name:
        reason = ("I32_LOCAL_BINDING_READ_UNRESOLVED"
                  if operands[1].get("syntax") == "identifier"
                  else "I32_LOCAL_BINDING_STATEMENT_SHAPE_UNSUPPORTED")
        return unknown(reason, operands[1])
    # Preserve the frozen v3 packet's original module scope.  The v4 addition and
    # v5 condition contracts explicitly use entry-block scope instead.
    return {"blind_input": make_i32_local_binding_packet(value, name=name, scope="module"),
            "source_evidence": source_evidence}


def export_cpp_semantics_dispatch(record: dict, source: str | bytes) -> dict:
    """Select one source-bound v1-v7 contract with versioned structural rules.

    Selection is structural and ordered: counted loop, condition, local binding,
    typed integer addition, then the backward-compatible v1 literal-stream exporter. A binding failure cannot
    enter a READY path; the existing exporter returns its fixed PARTIAL packet.
    """
    raw = source.encode("utf-8") if isinstance(source, str) else bytes(source)
    binding_error = _source_binding_error(record, raw) if isinstance(record, dict) else "SOURCE_RECORD_UNVERIFIABLE"
    if binding_error is not None:
        selection, result = "SOURCE_BINDING_FAILED", export_cpp_semantics(record, raw)
    elif is_cpp_i32_branch_loop_candidate(record):
        selection, result = "V7_I32_GT_BRANCH_COUNTED_WHILE", export_cpp_i32_branch_loop_semantics(record, raw)
    elif is_cpp_i32_loop_candidate(record):
        selection, result = "V6_I32_COUNTED_WHILE", export_cpp_i32_loop_semantics(record, raw)
    elif is_cpp_i32_condition_candidate(record):
        selection, result = "V5_I32_GT_IF_ELSE", export_cpp_i32_condition_semantics(record, raw)
    elif is_cpp_local_binding_candidate(record):
        result = export_cpp_i32_local_binding_semantics(record, raw)
        packet = result.get("blind_input") if isinstance(result, dict) else None
        selection = ("V4_BINDING_ADD" if isinstance(packet, dict)
                     and packet.get("schema_version") == I32_BINDING_ADD_SCHEMA_VERSION
                     else "V3_SINGLE_BINDING")
    elif is_cpp_i32_add_candidate(record):
        selection, result = "V2_I32_ADD", export_cpp_i32_add_semantics(record, raw)
    else:
        selection, result = "V1_LITERAL_STREAM", export_cpp_semantics(record, raw)
    evidence = result.get("source_evidence") if isinstance(result, dict) else None
    if isinstance(evidence, dict):
        packet = result.get("blind_input")
        evidence = {**evidence, "semantic_dispatch_version": SEMANTIC_DISPATCH_VERSION,
                    "semantic_selection": selection,
                    "semantic_schema_version": (packet.get("schema_version")
                                                if isinstance(packet, dict) else None)}
        return {**result, "source_evidence": evidence}
    return result


__all__ = ["I32_ADD_RULESET_VERSION", "LOCAL_BINDING_RULESET_VERSION", "RULESET_VERSION",
           "SEMANTIC_DISPATCH_VERSION",
           "I32_BINDING_ADD_RULESET_VERSION", "I32_CONDITION_RULESET_VERSION", "I32_LOOP_RULESET_VERSION",
           "I32_BRANCH_LOOP_RULESET_VERSION",
           "export_cpp_i32_add_semantics",
           "export_cpp_i32_condition_semantics",
           "export_cpp_i32_loop_semantics",
           "export_cpp_i32_branch_loop_semantics",
           "export_cpp_i32_local_binding_semantics",
           "export_cpp_semantics_dispatch", "is_cpp_i32_add_candidate",
           "is_cpp_i32_condition_candidate", "is_cpp_i32_loop_candidate",
           "is_cpp_i32_branch_loop_candidate",
           "is_cpp_local_binding_candidate", "export_cpp_semantics"]
