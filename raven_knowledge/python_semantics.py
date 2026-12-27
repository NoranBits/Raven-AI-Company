"""Fail-closed Python exporter for the first shared console-output IR subset."""
from __future__ import annotations

import ast
from hashlib import sha256
import io
import json
import tokenize
from typing import Any

from raven_knowledge.adapters import load_atlas
from raven_knowledge.semantic_ir import SCHEMA, SCHEMA_VERSION, TARGET, verify_semantic_ir


def _partial(reason: str) -> dict[str, Any]:
    return {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "status": "PARTIAL",
            "target": dict(TARGET), "entry": None, "operations": [], "unknowns": [{"reason": reason}]}


def _literal_segments(node: ast.AST) -> list[str] | None:
    if isinstance(node, ast.Constant) and type(node.value) is str and node.value.isascii():
        return [node.value]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _literal_segments(node.left), _literal_segments(node.right)
        return left + right if left is not None and right is not None else None
    return None


def _comments(text: str) -> list[dict[str, Any]]:
    comments = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            comments.append({"raw": token.string,
                             "codepoint_span": [token.start[0], token.start[1],
                                                token.end[0], token.end[1]]})
    return comments


def export_python_semantics(record: dict[str, Any], source: bytes) -> dict[str, Any]:
    """Export only one exact ``print(str + ..., flush=True)`` module.

    The pinned Pseudo Atlas Python AST record is reparsed from the supplied
    bytes and compared canonically before any semantic projection is trusted.
    """
    if not isinstance(source, bytes):
        raise TypeError("source must be the exact original bytes")
    raw_hash = sha256(source).hexdigest()
    evidence: dict[str, Any] = {"source_sha256": raw_hash, "language": "python"}
    if not isinstance(record, dict):
        return {"blind_input": _partial("SOURCE_RECORD_UNVERIFIABLE"), "source_evidence": evidence}
    evidence["record_version_id"] = record.get("version_id")
    evidence["source_map"] = record.get("source_map")
    if record.get("source_sha256") != raw_hash:
        return {"blind_input": _partial("SOURCE_HASH_MISMATCH"), "source_evidence": evidence}
    if (record.get("language") != "python" or record.get("status") != "PARSED"
            or any(not isinstance(record.get(field), str) or not record[field]
                   for field in ("path", "project", "revision"))):
        return {"blind_input": _partial("SOURCE_RECORD_UNVERIFIABLE"), "source_evidence": evidence}
    try:
        text = source.decode("utf-8")
    except UnicodeDecodeError:
        return {"blind_input": _partial("SOURCE_UTF8_INVALID"), "source_evidence": evidence}
    try:
        atlas = load_atlas()
    except (ImportError, ModuleNotFoundError):
        atlas = None
    if atlas is None:
        return {"blind_input": _partial("PINNED_ATLAS_PARSER_UNAVAILABLE"), "source_evidence": evidence}
    convert_python, _ = atlas
    try:
        reparsed = convert_python(text, record["path"], record["project"], record["revision"], raw=source)
    except (SyntaxError, ValueError, UnicodeError, RecursionError):
        return {"blind_input": _partial("SOURCE_PARSE_FAILED"), "source_evidence": evidence}
    try:
        supplied_json = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                   allow_nan=False)
        reparsed_json = json.dumps(reparsed, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                   allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return {"blind_input": _partial("SOURCE_RECORD_UNVERIFIABLE"), "source_evidence": evidence}
    if supplied_json != reparsed_json:
        return {"blind_input": _partial("SOURCE_STRUCTURE_MISMATCH"), "source_evidence": evidence}
    try:
        evidence["comments"] = _comments(text)
    except (tokenize.TokenError, IndentationError):
        return {"blind_input": _partial("TOKENIZATION_INCOMPLETE"), "source_evidence": evidence}
    evidence["parser"] = record.get("parser")

    try:
        module = ast.parse(text, filename=record["path"], type_comments=True)
    except (SyntaxError, ValueError, RecursionError):
        return {"blind_input": _partial("SOURCE_PARSE_FAILED"), "source_evidence": evidence}
    if len(module.body) != 1 or not isinstance(module.body[0], ast.Expr):
        return {"blind_input": _partial("MODULE_MUST_CONTAIN_ONE_OUTPUT_EXPRESSION"),
                "source_evidence": evidence}
    call = module.body[0].value
    if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
            or call.func.id != "print" or len(call.args) != 1 or len(call.keywords) != 1
            or call.keywords[0].arg != "flush"
            or not isinstance(call.keywords[0].value, ast.Constant)
            or call.keywords[0].value.value is not True):
        return {"blind_input": _partial("OUTPUT_MUST_BE_ONE_BUILTIN_PRINT_WITH_FLUSH_TRUE"),
                "source_evidence": evidence}
    try:
        segments = _literal_segments(call.args[0])
    except RecursionError:
        segments = None
    if segments is None:
        return {"blind_input": _partial("OUTPUT_REQUIRES_ASCII_STRING_LITERAL_CONCATENATION"),
                "source_evidence": evidence}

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


__all__ = ["export_python_semantics"]
