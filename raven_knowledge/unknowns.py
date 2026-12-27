"""Deterministic local collector for verified Python/C++ semantic UNKNOWN cases."""
from __future__ import annotations

import argparse
import codecs
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import tokenize
from typing import Any

from raven_core.records import path_validate
from raven_knowledge.adapters import load_atlas, load_tree_sitter
from raven_knowledge.cpp_semantics import (I32_ADD_RULESET_VERSION as CPP_I32_ADD_RULESET_VERSION,
                                          I32_BINDING_ADD_RULESET_VERSION as CPP_I32_BINDING_ADD_RULESET_VERSION,
                                          I32_CONDITION_RULESET_VERSION as CPP_I32_CONDITION_RULESET_VERSION,
                                          I32_LOOP_RULESET_VERSION as CPP_I32_LOOP_RULESET_VERSION,
                                          LOCAL_BINDING_RULESET_VERSION as CPP_LOCAL_BINDING_RULESET_VERSION,
                                          SEMANTIC_DISPATCH_VERSION as CPP_SEMANTIC_DISPATCH_VERSION,
                                          RULESET_VERSION as CPP_RULESET_VERSION,
                                          export_cpp_semantics_dispatch)
from raven_knowledge.inventory import (MAX_TEXT_BYTES, ProjectReader, ReadRefused, ScopeError,
                                       _ignored_by_manifest, _secret_name, load_manifest, read_grant)
from raven_knowledge.python_semantics import (I32_ADD_RULESET_VERSION as PYTHON_I32_ADD_RULESET_VERSION,
                                              I32_BINDING_ADD_RULESET_VERSION as PYTHON_I32_BINDING_ADD_RULESET_VERSION,
                                              I32_CONDITION_RULESET_VERSION as PYTHON_I32_CONDITION_RULESET_VERSION,
                                              I32_LOOP_RULESET_VERSION as PYTHON_I32_LOOP_RULESET_VERSION,
                                              LOCAL_BINDING_RULESET_VERSION as PYTHON_LOCAL_BINDING_RULESET_VERSION,
                                              RULESET_VERSION as PYTHON_RULESET_VERSION,
                                              export_python_semantics)
from raven_knowledge.semantic_ir import (I32_ADD_SCHEMA_VERSION, I32_BINDING_ADD_SCHEMA_VERSION,
                                         I32_CONDITION_SCHEMA_VERSION,
                                         I32_LOOP_SCHEMA_VERSION,
                                         I32_LOCAL_BINDING_SCHEMA_VERSION,
                                         TRUSTED_UNKNOWN_REASONS, cpp_packet_to_semantic_ir,
                                         verify_semantic_ir)

REGISTRY_SCHEMA_VERSION = 2
GROUP_ID_SCHEMA_VERSION = 1
LEGACY_COLLECTOR_VERSION = "raven-atlas-unknowns-v1"
COLLECTOR_VERSION = "raven-atlas-unknowns-v2"
CLASSIFICATION_VERSION = "atlas-unknown-classification-v1"
DEFAULT_REGISTRY_RELATIVE = Path(".raven") / "atlas" / "unknowns.jsonl"
CPP_UNKNOWN_REASONS = frozenset({
    "CPP_PARSE_RECORD_UNAVAILABLE", "CPP_TRANSLATION_UNIT_REQUIRED",
    "REQUIRED_IOSTREAM_HEADER_NOT_UNAMBIGUOUS", "ENTRY_POINT_MUST_BE_ONE_UNAMBIGUOUS_MAIN",
    "ENTRY_SIGNATURE_OR_BODY_UNSUPPORTED", "MAIN_BODY_STATEMENT_SHAPE_UNSUPPORTED",
    "OUTPUT_EXPRESSION_SHAPE_UNSUPPORTED", "MAIN_RETURN_VALUE_NOT_SUPPORTED_ZERO",
    "TOP_LEVEL_DECLARATION_UNSUPPORTED", "OUTPUT_OPERAND_NOT_STRING_LITERAL",
    "STRING_LITERAL_ESCAPE_OR_NON_ASCII_UNSUPPORTED", "STRING_LITERAL_FORM_UNSUPPORTED",
    "STRING_LITERAL_PREFIX_OR_DELIMITER_UNSUPPORTED", "STRING_LITERAL_CONTENT_UNSUPPORTED",
    "STREAM_INSERTION_FIELDS_MISSING", "STDOUT_STREAM_CHAIN_UNSUPPORTED",
    "STD_ENDL_MUST_TERMINATE_SUPPORTED_STREAM_CHAIN",
})
COLLECTOR_REASONS = frozenset({
    "SOURCE_READ_REFUSED", "SOURCE_TOO_LARGE", "SOURCE_ENCODING_INVALID",
    "SOURCE_ENCODING_UNSUPPORTED", "SOURCE_PARSE_FAILED", "PARSER_UNAVAILABLE",
    "EXPORT_BINDING_UNVERIFIED", "EXPORT_PACKET_INVALID",
})
ALL_REASONS = TRUSTED_UNKNOWN_REASONS | CPP_UNKNOWN_REASONS | COLLECTOR_REASONS
LANGUAGE_RULES = {"python": PYTHON_RULESET_VERSION, "cpp": CPP_RULESET_VERSION}
LANGUAGE_RULE_POINTERS = {
    "python": {PYTHON_RULESET_VERSION: "raven_knowledge/python_semantics.py#RULESET_VERSION",
               PYTHON_I32_ADD_RULESET_VERSION:
                   "raven_knowledge/python_semantics.py#I32_ADD_RULESET_VERSION",
               PYTHON_LOCAL_BINDING_RULESET_VERSION:
                   "raven_knowledge/python_semantics.py#LOCAL_BINDING_RULESET_VERSION",
               PYTHON_I32_BINDING_ADD_RULESET_VERSION:
                   "raven_knowledge/python_semantics.py#I32_BINDING_ADD_RULESET_VERSION",
               PYTHON_I32_CONDITION_RULESET_VERSION:
                   "raven_knowledge/python_semantics.py#I32_CONDITION_RULESET_VERSION",
               PYTHON_I32_LOOP_RULESET_VERSION:
                   "raven_knowledge/python_semantics.py#I32_LOOP_RULESET_VERSION"},
    "cpp": {CPP_RULESET_VERSION: "raven_knowledge/cpp_semantics.py#RULESET_VERSION",
            CPP_I32_ADD_RULESET_VERSION: "raven_knowledge/cpp_semantics.py#I32_ADD_RULESET_VERSION",
            CPP_LOCAL_BINDING_RULESET_VERSION:
                "raven_knowledge/cpp_semantics.py#LOCAL_BINDING_RULESET_VERSION",
            CPP_I32_BINDING_ADD_RULESET_VERSION:
                "raven_knowledge/cpp_semantics.py#I32_BINDING_ADD_RULESET_VERSION",
            CPP_I32_CONDITION_RULESET_VERSION:
                "raven_knowledge/cpp_semantics.py#I32_CONDITION_RULESET_VERSION",
            CPP_I32_LOOP_RULESET_VERSION:
                "raven_knowledge/cpp_semantics.py#I32_LOOP_RULESET_VERSION"},
}
PROVENANCE_STATES = frozenset({"BOUND", "BYTES_ONLY", "SCOPE_ONLY"})
BINDING_STATES = frozenset({"VERIFIED", "UNVERIFIED", "NOT_AVAILABLE"})
STALE_STATES = frozenset({"CURRENT", "STALE", "OUT_OF_SCOPE"})
PARSER_REASONS = frozenset({"PARSER_UNAVAILABLE", "PINNED_ATLAS_PARSER_UNAVAILABLE",
                            "SOURCE_PARSE_FAILED", "CPP_PARSE_RECORD_UNAVAILABLE",
                            "TOKENIZATION_INCOMPLETE"})
BINDING_REASONS = frozenset({"EXPORT_BINDING_UNVERIFIED", "EXPORT_PACKET_INVALID",
                             "SOURCE_RECORD_UNVERIFIABLE", "SOURCE_HASH_MISMATCH",
                             "SOURCE_STRUCTURE_MISMATCH"})
READ_REASONS = frozenset({"SOURCE_READ_REFUSED", "SOURCE_TOO_LARGE", "SOURCE_ENCODING_INVALID",
                          "SOURCE_ENCODING_UNSUPPORTED", "SOURCE_UTF8_INVALID"})
LANGUAGE_CORE_REASONS = ((TRUSTED_UNKNOWN_REASONS | CPP_UNKNOWN_REASONS)
                         - PARSER_REASONS - BINDING_REASONS - READ_REASONS)
ORIGIN_KINDS = frozenset({"LANGUAGE_CORE", "PARSER", "SOURCE_BINDING", "IMPORT", "FRAMEWORK",
                          "LIBRARY", "UNRESOLVED", "UNAVAILABLE"})


class RegistryError(ValueError):
    """The registry or selected source scope is malformed or inconsistent."""


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _group_id(language: str, reason: str, parser_version: str | None, ruleset_version: str) -> str:
    return sha256(_canonical([GROUP_ID_SCHEMA_VERSION, language, reason, parser_version,
                              ruleset_version])).hexdigest()


def _classification(language: str, reason: str, ruleset_version: str) -> tuple[dict[str, str], dict[str, str], dict[str, Any]]:
    if reason in BINDING_REASONS:
        origin, cause = "SOURCE_BINDING", {
            "EXPORT_PACKET_INVALID": "MALFORMED_EVIDENCE",
            "SOURCE_HASH_MISMATCH": "SOURCE_HASH_MISMATCH",
            "SOURCE_STRUCTURE_MISMATCH": "SOURCE_STRUCTURE_MISMATCH",
            "SOURCE_RECORD_UNVERIFIABLE": "SOURCE_RECORD_UNVERIFIABLE",
            "EXPORT_BINDING_UNVERIFIED": "BINDING_UNVERIFIED",
        }[reason]
    elif reason in PARSER_REASONS:
        origin = "PARSER"
        cause = {"PARSER_UNAVAILABLE": "PARSER_UNAVAILABLE",
                 "PINNED_ATLAS_PARSER_UNAVAILABLE": "PARSER_UNAVAILABLE",
                 "SOURCE_PARSE_FAILED": "PARSE_FAILED",
                 "CPP_PARSE_RECORD_UNAVAILABLE": "PARSE_RECORD_UNAVAILABLE",
                 "TOKENIZATION_INCOMPLETE": "PARSER_INCOMPLETE"}[reason]
    elif reason in READ_REASONS:
        origin = "UNAVAILABLE"
        cause = {"SOURCE_READ_REFUSED": "SOURCE_READ_REFUSED", "SOURCE_TOO_LARGE": "SOURCE_SIZE_LIMIT",
                 "SOURCE_ENCODING_INVALID": "INPUT_ENCODING_INVALID",
                 "SOURCE_ENCODING_UNSUPPORTED": "INPUT_ENCODING_UNSUPPORTED",
                 "SOURCE_UTF8_INVALID": "INPUT_ENCODING_INVALID"}[reason]
    elif reason in LANGUAGE_CORE_REASONS:
        origin, cause = "LANGUAGE_CORE", "UNSUPPORTED_OPERATION"
    else:
        origin, cause = "UNRESOLVED", "UNCLASSIFIED_REASON"

    origin_tag = {"kind": origin, "language": language}
    cause_tag = {"kind": cause}
    rule_ref = LANGUAGE_RULE_POINTERS[language].get(ruleset_version)
    if origin == "LANGUAGE_CORE" and rule_ref:
        lead = {"status": "POINTER_ONLY", "kind": "VERSIONED_RULESET",
                "ref": rule_ref,
                "version": ruleset_version, "authoritative": False}
    else:
        lead = {"status": "NONE", "reason": "NO_VERIFIED_RULE_OR_DOCUMENT_POINTER"}
    return origin_tag, cause_tag, lead


def _occurrence_identity(group_id: str, occurrence: dict[str, Any]) -> dict[str, Any]:
    return {"group_id": group_id, **{key: occurrence[key] for key in (
        "project", "workspace", "path", "revision", "source_sha256", "provenance_status",
        "record_binding_status", "location")}}


def _occurrence_id(group_id: str, occurrence: dict[str, Any]) -> str:
    return sha256(_canonical(_occurrence_identity(group_id, occurrence))).hexdigest()


def _in_source_roots(path: str, roots: list[str]) -> bool:
    return any(root == "." or path == root or path.startswith(root.rstrip("/") + "/") for root in roots)


def _validate_selected_path(path: str, manifest: dict[str, Any]) -> str:
    try:
        path_validate(path)
    except (TypeError, ValueError) as exc:
        raise ScopeError("Selected path is not a canonical project-relative POSIX path") from exc
    parts = path.split("/")
    if ".raven" in parts or ".git" in parts:
        raise ScopeError("Atlas registry and repository metadata paths are not source inputs")
    if not _in_source_roots(path, manifest["source_roots"]):
        raise ScopeError("Selected path is outside manifest source roots")
    if _ignored_by_manifest(path, manifest["ignore"]):
        raise ScopeError("Selected path is ignored by the project manifest")
    if _secret_name(parts[-1]):
        raise ScopeError("Selected path matches a protected secret-file pattern")
    suffix = Path(path).suffix.lower()
    if suffix != ".py" and suffix not in {".cpp", ".cc", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".inl", ".ipp"}:
        raise ScopeError("Only registered Python and C++ source paths are supported")
    return path


def _parser_node_map(record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    stack = [record.get("structure")]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        node_id = node.get("node_id")
        if isinstance(node_id, str):
            if node_id in found:
                raise RegistryError("Parser record contains duplicate node IDs")
            found[node_id] = node
        stack.extend(value for value in node.values() if isinstance(value, (dict, list)))
    return found


def _validate_span(raw: bytes, span: Any) -> list[int] | None:
    if (not isinstance(span, list) or len(span) != 4
            or any(type(value) is not int for value in span)):
        return None
    start_line, start_column, end_line, end_column = span
    if start_line < 1 or end_line < start_line or min(start_column, end_column) < 0:
        return None
    lines = raw.split(b"\n")
    if end_line > len(lines):
        return None
    if start_column > len(lines[start_line - 1]) or end_column > len(lines[end_line - 1]):
        return None
    if start_line == end_line and end_column < start_column:
        return None
    return list(span)


def _verified_location(record: dict[str, Any], raw: bytes, node_id: Any, syntax: Any,
                       *, python_bom: bool = False) -> dict[str, Any] | None:
    if not isinstance(node_id, str) or not isinstance(syntax, str):
        return None
    nodes = _parser_node_map(record)
    node = nodes.get(node_id)
    source_map = record.get("source_map")
    if (node is None or node.get("syntax") != syntax or not isinstance(source_map, dict)
            or node_id not in source_map):
        return None
    span = source_map[node_id]
    if python_bom and isinstance(span, list) and len(span) == 4:
        span = list(span)
        if span[0] == 1:
            span[1] += 3
        if span[2] == 1:
            span[3] += 3
    span = _validate_span(raw, span)
    if span is None:
        return None
    return {"status": "VERIFIED", "node_id": node_id, "syntax": syntax,
            "span_utf8_bytes": span}


def _new_occurrence(*, language: str, reason: str, parser_version: str | None,
                    project: str, workspace: str, path: str, revision: str,
                    source_sha256: str | None, provenance_status: str,
                    record_binding_status: str, location: dict[str, Any] | None,
                    ruleset_version: str | None = None) -> tuple[str, dict[str, Any]]:
    ruleset = ruleset_version or LANGUAGE_RULES[language]
    group_id = _group_id(language, reason, parser_version, ruleset)
    occurrence = {"project": project, "workspace": workspace, "path": path, "revision": revision,
                  "source_sha256": source_sha256, "provenance_status": provenance_status,
                  "record_binding_status": record_binding_status, "location": location,
                  "stale_status": "CURRENT"}
    occurrence["occurrence_id"] = _occurrence_id(group_id, occurrence)
    return group_id, occurrence


def _diagnostic(language: str, reason: str, *, project: str, workspace: str,
                path: str, revision: str, source_hash: str | None,
                provenance: str, binding: str, parser_version: str | None = None):
    if reason not in ALL_REASONS:
        reason = "EXPORT_PACKET_INVALID"
    group_id, occurrence = _new_occurrence(
        language=language, reason=reason, parser_version=parser_version,
        project=project, workspace=workspace, path=path, revision=revision,
        source_sha256=source_hash, provenance_status=provenance,
        record_binding_status=binding, location=None)
    return (language, reason, parser_version, LANGUAGE_RULES[language]), group_id, occurrence


def _record_is_bound(record: Any, raw: bytes, *, language: str, project: str,
                     path: str, revision: str) -> bool:
    return (isinstance(record, dict) and record.get("language") == language
            and record.get("status") == "PARSED" and record.get("project") == project
            and record.get("path") == path and record.get("revision") == revision
            and record.get("source_sha256") == sha256(raw).hexdigest()
            and isinstance(record.get("parser"), str) and bool(record["parser"])
            and isinstance(record.get("version_id"), str) and bool(record["version_id"])
            and isinstance(record.get("source_map"), dict))


def _python_encoding(raw: bytes) -> tuple[str | None, str | None]:
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        canonical = codecs.lookup(encoding).name
    except (SyntaxError, UnicodeDecodeError, LookupError):
        return None, "SOURCE_ENCODING_INVALID"
    if canonical not in {"utf-8", "utf-8-sig"}:
        return None, "SOURCE_ENCODING_UNSUPPORTED"
    return canonical, None


def _python_findings(raw: bytes, *, project: str, workspace: str, path: str, revision: str):
    source_hash = sha256(raw).hexdigest()
    encoding, error = _python_encoding(raw)
    if error:
        return [_diagnostic("python", error, project=project, workspace=workspace, path=path,
                            revision=revision, source_hash=source_hash, provenance="BYTES_ONLY",
                            binding="NOT_AVAILABLE")]
    try:
        atlas = load_atlas()
    except (ImportError, ModuleNotFoundError, OSError):
        atlas = None
    if atlas is None:
        return [_diagnostic("python", "PARSER_UNAVAILABLE", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="NOT_AVAILABLE")]
    convert, _ = atlas
    try:
        text = raw.decode(encoding)
        record = convert(text, path, project, revision, raw=raw)
    except (SyntaxError, UnicodeError, ValueError, RecursionError, TypeError):
        return [_diagnostic("python", "SOURCE_PARSE_FAILED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="NOT_AVAILABLE")]
    if not _record_is_bound(record, raw, language="python", project=project, path=path, revision=revision):
        return [_diagnostic("python", "EXPORT_BINDING_UNVERIFIED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="UNVERIFIED")]
    try:
        exported = export_python_semantics(record, raw)
    except (TypeError, ValueError, UnicodeError, RecursionError):
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    if not isinstance(exported, dict):
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    evidence = exported.get("source_evidence")
    evidence_matches = (isinstance(evidence, dict) and evidence.get("source_binding_status") == "VERIFIED"
                        and evidence.get("source_sha256") == source_hash and evidence.get("project") == project
                        and evidence.get("path") == path and evidence.get("revision") == revision
                        and evidence.get("parser") == record["parser"]
                        and evidence.get("record_version_id") == record["version_id"]
                        and evidence.get("source_map") == _raw_coordinate_map(record, encoding))
    if not evidence_matches:
        return [_diagnostic("python", "EXPORT_BINDING_UNVERIFIED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="UNVERIFIED")]
    try:
        packet = verify_semantic_ir(exported.get("blind_input"))
    except (TypeError, ValueError):
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    if packet["status"] == "READY":
        return []
    if len(packet["unknowns"]) != 1:
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    unknown = packet["unknowns"][0]
    ruleset_version = evidence.get("ruleset_version", PYTHON_RULESET_VERSION)
    if (type(ruleset_version) is not str
            or ruleset_version not in LANGUAGE_RULE_POINTERS["python"]):
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    unsupported = evidence.get("unsupported")
    if (not isinstance(unsupported, dict) or set(unsupported) != {"reason", "source_location"}
            or unsupported["reason"] != unknown["reason"]):
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    raw_location = unsupported["source_location"]
    location = None
    if isinstance(raw_location, dict) and raw_location.get("status") == "VERIFIED":
        location = _verified_location(record, raw, raw_location.get("node_id"), raw_location.get("syntax"),
                                      python_bom=encoding == "utf-8-sig")
        if location != raw_location:
            location = None
    elif raw_location != {"status": "UNAVAILABLE", "reason": "NODE_SPAN_UNAVAILABLE"} and raw_location != {
            "status": "UNAVAILABLE", "reason": "NO_UNIQUE_VERIFIED_NODE_SPAN"}:
        return [_diagnostic("python", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    group_id, occurrence = _new_occurrence(
        language="python", reason=unknown["reason"], parser_version=record["parser"],
        project=project, workspace=workspace, path=path, revision=revision,
        source_sha256=source_hash, provenance_status="BOUND", record_binding_status="VERIFIED",
        location=location, ruleset_version=ruleset_version)
    return [(("python", unknown["reason"], record["parser"], ruleset_version),
             group_id, occurrence)]


def _raw_coordinate_map(record: dict[str, Any], encoding: str) -> dict[str, list[int]]:
    source_map = {node_id: list(span) for node_id, span in record["source_map"].items()}
    if encoding == "utf-8-sig":
        for span in source_map.values():
            if span[0] == 1:
                span[1] += 3
            if span[2] == 1:
                span[3] += 3
    return source_map


def _cpp_semantic_ir_findings(packet: Any, evidence: dict[str, Any], record: dict[str, Any], raw: bytes,
                             *, project: str, workspace: str, path: str, revision: str,
                             source_hash: str, parser_version: str, schema_version: int,
                             ruleset_version: str):
    try:
        verified = verify_semantic_ir(packet)
    except (TypeError, ValueError):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=parser_version)]
    if (verified["schema_version"] != schema_version
            or evidence.get("semantic_schema_version") != schema_version):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=parser_version)]
    if verified["status"] == "READY":
        return []
    unknowns = verified["unknowns"]
    unsupported = evidence.get("unsupported")
    if (len(unknowns) != 1 or not isinstance(unsupported, dict)
            or set(unsupported) != {"reason", "source_location"}
            or unsupported["reason"] != unknowns[0]["reason"]
            or evidence.get("ruleset_version") != ruleset_version):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=parser_version)]
    raw_location = unsupported["source_location"]
    location = None
    if isinstance(raw_location, dict) and raw_location.get("status") == "VERIFIED":
        location = _verified_location(record, raw, raw_location.get("node_id"), raw_location.get("syntax"))
        if location != raw_location:
            return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                                path=path, revision=revision, source_hash=source_hash,
                                provenance="BOUND", binding="VERIFIED", parser_version=parser_version)]
    elif raw_location != {"status": "UNAVAILABLE", "reason": "NODE_SPAN_UNAVAILABLE"}:
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=parser_version)]
    reason = unknowns[0]["reason"]
    group_id, occurrence = _new_occurrence(
        language="cpp", reason=reason, parser_version=parser_version,
        project=project, workspace=workspace, path=path, revision=revision,
        source_sha256=source_hash, provenance_status="BOUND", record_binding_status="VERIFIED",
        location=location, ruleset_version=ruleset_version)
    return [(("cpp", reason, parser_version, ruleset_version), group_id, occurrence)]


def _cpp_findings(raw: bytes, *, project: str, workspace: str, path: str, revision: str,
                  parser: tuple[Any, dict[str, str]] | None):
    source_hash = sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [_diagnostic("cpp", "SOURCE_ENCODING_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="NOT_AVAILABLE")]
    if parser is None:
        return [_diagnostic("cpp", "PARSER_UNAVAILABLE", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="NOT_AVAILABLE")]
    convert, suffixes = parser
    try:
        record = convert(text, path, project, revision, raw=raw, language="cpp")
    except (SyntaxError, UnicodeError, ValueError, RecursionError, TypeError):
        return [_diagnostic("cpp", "SOURCE_PARSE_FAILED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="NOT_AVAILABLE")]
    if (not isinstance(record, dict) or record.get("language") != "cpp"
            or record.get("project") != project or record.get("path") != path
            or record.get("revision") != revision or record.get("source_sha256") != source_hash):
        return [_diagnostic("cpp", "EXPORT_BINDING_UNVERIFIED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="UNVERIFIED")]
    if record.get("status") != "PARSED":
        parser_version = record.get("parser") if isinstance(record.get("parser"), str) else None
        return [_diagnostic("cpp", "SOURCE_PARSE_FAILED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="NOT_AVAILABLE", parser_version=parser_version)]
    if (not isinstance(record.get("parser"), str) or not record["parser"]
            or not isinstance(record.get("version_id"), str) or not record["version_id"]
            or not isinstance(record.get("source_map"), dict)):
        return [_diagnostic("cpp", "EXPORT_BINDING_UNVERIFIED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="UNVERIFIED")]
    try:
        exported = export_cpp_semantics_dispatch(record, raw)
    except (TypeError, ValueError, UnicodeError, RecursionError):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    if not isinstance(exported, dict):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    evidence = exported.get("source_evidence")
    evidence_matches = (isinstance(evidence, dict) and "source_binding_status" not in evidence
                        and evidence.get("source_sha256") == source_hash
                        and evidence.get("parser") == record["parser"]
                        and evidence.get("version_id") == record["version_id"]
                        and evidence.get("source_map") == record["source_map"]
                        and evidence.get("semantic_dispatch_version") == CPP_SEMANTIC_DISPATCH_VERSION)
    if not evidence_matches:
        return [_diagnostic("cpp", "EXPORT_BINDING_UNVERIFIED", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BYTES_ONLY", binding="UNVERIFIED")]
    packet = exported.get("blind_input")
    selection = evidence.get("semantic_selection") if isinstance(evidence, dict) else None
    if selection == "V2_I32_ADD":
        return _cpp_semantic_ir_findings(
            packet, evidence, record, raw, project=project, workspace=workspace, path=path,
            revision=revision, source_hash=source_hash, parser_version=record["parser"],
            schema_version=I32_ADD_SCHEMA_VERSION, ruleset_version=CPP_I32_ADD_RULESET_VERSION)
    if selection == "V3_SINGLE_BINDING":
        return _cpp_semantic_ir_findings(
            packet, evidence, record, raw, project=project, workspace=workspace, path=path,
            revision=revision, source_hash=source_hash, parser_version=record["parser"],
            schema_version=I32_LOCAL_BINDING_SCHEMA_VERSION,
            ruleset_version=CPP_LOCAL_BINDING_RULESET_VERSION)
    if selection == "V4_BINDING_ADD":
        return _cpp_semantic_ir_findings(
            packet, evidence, record, raw, project=project, workspace=workspace, path=path,
            revision=revision, source_hash=source_hash, parser_version=record["parser"],
            schema_version=I32_BINDING_ADD_SCHEMA_VERSION,
            ruleset_version=CPP_I32_BINDING_ADD_RULESET_VERSION)
    if selection == "V5_I32_GT_IF_ELSE":
        return _cpp_semantic_ir_findings(
            packet, evidence, record, raw, project=project, workspace=workspace, path=path,
            revision=revision, source_hash=source_hash, parser_version=record["parser"],
            schema_version=I32_CONDITION_SCHEMA_VERSION,
            ruleset_version=CPP_I32_CONDITION_RULESET_VERSION)
    if selection == "V6_I32_COUNTED_WHILE":
        return _cpp_semantic_ir_findings(
            packet, evidence, record, raw, project=project, workspace=workspace, path=path,
            revision=revision, source_hash=source_hash, parser_version=record["parser"],
            schema_version=I32_LOOP_SCHEMA_VERSION,
            ruleset_version=CPP_I32_LOOP_RULESET_VERSION)
    if selection != "V1_LITERAL_STREAM":
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    if not isinstance(packet, dict):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    if packet.get("status") == "READY":
        try:
            cpp_packet_to_semantic_ir(packet)
        except (TypeError, ValueError):
            return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                                path=path, revision=revision, source_hash=source_hash,
                                provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
        return []
    expected_fields = {"schema_version", "target", "status", "entry_point", "required_standard_library",
                       "stdout_sequence", "unknowns"}
    partial_target = {"language": "C++", "standard": "C++20",
                      "program_kind": "standalone command-line program"}
    partial_library = [{"header": "<iostream>", "interfaces": [
        {"name": "std::cout", "role": "narrow standard-output stream"},
        {"name": "std::endl", "role": "output-stream manipulator",
         "effects": ["write_newline", "flush_stream"]}]}]
    entry = packet.get("entry_point") if isinstance(packet, dict) else None
    valid_entry = entry is None or (isinstance(entry, dict)
                                    and set(entry) == {"name", "return_type", "parameters", "process_exit_status"}
                                    and entry["name"] == "main" and entry["return_type"] == "int"
                                    and entry["parameters"] == []
                                    and type(entry["process_exit_status"]) is int
                                    and entry["process_exit_status"] == 0)
    if (set(packet) != expected_fields or type(packet.get("schema_version")) is not int
            or packet["schema_version"] != 1 or packet.get("status") != "PARTIAL"
            or packet.get("target") != partial_target or packet.get("required_standard_library") != partial_library
            or not valid_entry or not isinstance(packet.get("stdout_sequence"), list)
            or not isinstance(packet.get("unknowns"), list) or not packet["unknowns"]):
        return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                            path=path, revision=revision, source_hash=source_hash,
                            provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
    rows = []
    for unknown in packet["unknowns"]:
        if (not isinstance(unknown, dict) or set(unknown) != {"status", "node_id", "syntax_kind", "reason"}
                or unknown["status"] != "UNKNOWN" or not isinstance(unknown["reason"], str)
                or unknown["reason"] not in CPP_UNKNOWN_REASONS
                or not isinstance(unknown["syntax_kind"], str)):
            return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                                path=path, revision=revision, source_hash=source_hash,
                                provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
        location = None
        if unknown["node_id"] is not None:
            location = _verified_location(record, raw, unknown["node_id"], unknown["syntax_kind"])
            if location is None:
                return [_diagnostic("cpp", "EXPORT_PACKET_INVALID", project=project, workspace=workspace,
                                    path=path, revision=revision, source_hash=source_hash,
                                    provenance="BOUND", binding="VERIFIED", parser_version=record["parser"])]
        group_id, occurrence = _new_occurrence(
            language="cpp", reason=unknown["reason"], parser_version=record["parser"],
            project=project, workspace=workspace, path=path, revision=revision,
            source_sha256=source_hash, provenance_status="BOUND", record_binding_status="VERIFIED",
            location=location)
        rows.append((("cpp", unknown["reason"], record["parser"], CPP_RULESET_VERSION),
                     group_id, occurrence))
    return rows


def _read_source_rows(root: Path, manifest: dict[str, Any], *, project: str, workspace: str,
                      revision: str, paths: list[str]):
    grant = read_grant(manifest, run_id="atlas-unknown-collector", workspace=workspace, revision=revision)
    reader = ProjectReader(root, grant)
    try:
        tree_sitter = load_tree_sitter()
    except (ImportError, ModuleNotFoundError, OSError):
        tree_sitter = None
    rows = []
    ready_count = 0
    for path in paths:
        language = "python" if Path(path).suffix.lower() == ".py" else "cpp"
        try:
            raw, content_hash, _ = reader.read(path, limit=MAX_TEXT_BYTES)
        except ReadRefused:
            rows.append(_diagnostic(language, "SOURCE_READ_REFUSED", project=project, workspace=workspace,
                                    path=path, revision=revision, source_hash=None,
                                    provenance="SCOPE_ONLY", binding="NOT_AVAILABLE"))
            continue
        if raw is None:
            rows.append(_diagnostic(language, "SOURCE_TOO_LARGE", project=project, workspace=workspace,
                                    path=path, revision=revision, source_hash=content_hash,
                                    provenance="BYTES_ONLY", binding="NOT_AVAILABLE"))
            continue
        actual_hash = sha256(raw).hexdigest()
        if actual_hash != content_hash:
            raise RegistryError("ProjectReader returned bytes inconsistent with its digest")
        if language == "python":
            findings = _python_findings(raw, project=project, workspace=workspace,
                                        path=path, revision=revision)
        else:
            if tree_sitter is None or tree_sitter[1].get(Path(path).suffix.lower()) != "cpp":
                findings = [_diagnostic("cpp", "PARSER_UNAVAILABLE", project=project, workspace=workspace,
                                        path=path, revision=revision, source_hash=actual_hash,
                                        provenance="BYTES_ONLY", binding="NOT_AVAILABLE")]
            else:
                findings = _cpp_findings(raw, project=project, workspace=workspace, path=path,
                                         revision=revision, parser=tree_sitter)
        if not findings:
            ready_count += 1
        rows.extend(findings)
    return rows, ready_count


def _parse_json_line(line: str) -> dict[str, Any]:
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise RegistryError("Registry JSON contains duplicate keys")
            result[key] = value
        return result

    def reject_constant(_value):
        raise RegistryError("Registry JSON contains a non-finite value")

    try:
        value = json.loads(line, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (json.JSONDecodeError, TypeError) as exc:
        raise RegistryError("Registry JSON line is malformed") from exc
    if not isinstance(value, dict):
        raise RegistryError("Registry line must be an object")
    return value


def _validate_occurrence(group_id: str, value: Any) -> dict[str, Any]:
    fields = {"occurrence_id", "project", "workspace", "path", "revision", "source_sha256",
              "provenance_status", "record_binding_status", "location", "stale_status"}
    if not isinstance(value, dict) or set(value) != fields:
        raise RegistryError("Registry occurrence fields are not canonical")
    for key in ("project", "workspace", "revision"):
        if not isinstance(value[key], str) or not value[key]:
            raise RegistryError("Registry occurrence scope is malformed")
    try:
        path_validate(value["path"])
    except (TypeError, ValueError) as exc:
        raise RegistryError("Registry occurrence path is malformed") from exc
    source_hash = value["source_sha256"]
    if source_hash is not None and (not isinstance(source_hash, str) or len(source_hash) != 64
                                    or any(ch not in "0123456789abcdef" for ch in source_hash)):
        raise RegistryError("Registry occurrence digest is malformed")
    if (not isinstance(value["provenance_status"], str) or value["provenance_status"] not in PROVENANCE_STATES
            or not isinstance(value["record_binding_status"], str)
            or value["record_binding_status"] not in BINDING_STATES):
        raise RegistryError("Registry occurrence provenance state is malformed")
    if not isinstance(value["stale_status"], str) or value["stale_status"] not in STALE_STATES:
        raise RegistryError("Registry occurrence stale state is malformed")
    if value["provenance_status"] == "SCOPE_ONLY":
        if source_hash is not None or value["record_binding_status"] != "NOT_AVAILABLE" or value["location"] is not None:
            raise RegistryError("Scope-only occurrence contains unbound byte or location claims")
    elif source_hash is None:
        raise RegistryError("Byte-bound occurrence is missing its source digest")
    if value["location"] is not None:
        location = value["location"]
        if (value["provenance_status"] != "BOUND" or value["record_binding_status"] != "VERIFIED"
                or not isinstance(location, dict)
                or set(location) != {"status", "node_id", "syntax", "span_utf8_bytes"}
                or location["status"] != "VERIFIED" or not isinstance(location["node_id"], str)
                or not isinstance(location["syntax"], str)
                or not _valid_registry_span(location["span_utf8_bytes"])):
            raise RegistryError("Registry occurrence location is malformed or unbound")
    expected_id = _occurrence_id(group_id, value)
    if value["occurrence_id"] != expected_id:
        raise RegistryError("Registry occurrence identity does not match its fields")
    return value


def _validate_group(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        raise RegistryError("Registry group fields are not canonical")
    version = value["schema_version"]
    base_fields = {"schema_version", "collector_version", "group_id", "language", "reason_code",
                   "parser_version", "ruleset_version", "revision_history", "occurrences"}
    v2_fields = base_fields | {"classification_version", "origin_tag", "cause_tag", "lead"}
    if version == 1:
        if set(value) != base_fields or value["collector_version"] != LEGACY_COLLECTOR_VERSION:
            raise RegistryError("Legacy registry group fields are not canonical")
    elif version == REGISTRY_SCHEMA_VERSION:
        if (set(value) != v2_fields or value["collector_version"] != COLLECTOR_VERSION
                or value["classification_version"] != CLASSIFICATION_VERSION):
            raise RegistryError("Registry group fields are not canonical")
    else:
        raise RegistryError("Unsupported registry schema")
    language, reason = value["language"], value["reason_code"]
    if (not isinstance(language, str) or language not in LANGUAGE_RULES
            or not isinstance(reason, str) or reason not in ALL_REASONS):
        raise RegistryError("Registry group language or reason is not registered")
    parser_version = value["parser_version"]
    if parser_version is not None and (not isinstance(parser_version, str) or not parser_version):
        raise RegistryError("Registry parser version is malformed")
    if not isinstance(value["ruleset_version"], str) or not value["ruleset_version"]:
        raise RegistryError("Registry ruleset version is malformed")
    expected_group = _group_id(language, reason, parser_version, value["ruleset_version"])
    if value["group_id"] != expected_group:
        raise RegistryError("Registry group identity does not match its fields")
    if not isinstance(value["occurrences"], list) or not value["occurrences"]:
        raise RegistryError("Registry group requires occurrences")
    occurrences = [_validate_occurrence(expected_group, occurrence) for occurrence in value["occurrences"]]
    ids = [occurrence["occurrence_id"] for occurrence in occurrences]
    if len(set(ids)) != len(ids):
        raise RegistryError("Registry group contains duplicate occurrences")
    revisions = sorted({occurrence["revision"] for occurrence in occurrences})
    if value["revision_history"] != revisions:
        raise RegistryError("Registry revision history does not match its occurrences")
    if ids != sorted(ids):
        raise RegistryError("Registry occurrences are not deterministically ordered")
    origin_tag, cause_tag, lead = _classification(language, reason, value["ruleset_version"])
    if version == REGISTRY_SCHEMA_VERSION:
        if (not isinstance(value["origin_tag"], dict)
                or not isinstance(value["origin_tag"].get("kind"), str)
                or value["origin_tag"].get("kind") not in ORIGIN_KINDS
                or value["origin_tag"] != origin_tag or value["cause_tag"] != cause_tag
                or value["lead"] != lead):
            raise RegistryError("Registry classification tags or lead do not match trusted reason mapping")
        return value
    # v1 group/occurrence identities remain unchanged; only the derived fields and schema envelope advance.
    upgraded = dict(value)
    upgraded.update({"schema_version": REGISTRY_SCHEMA_VERSION, "collector_version": COLLECTOR_VERSION,
                     "classification_version": CLASSIFICATION_VERSION, "origin_tag": origin_tag,
                     "cause_tag": cause_tag, "lead": lead})
    return upgraded


def _valid_registry_span(span: Any) -> bool:
    if not isinstance(span, list) or len(span) != 4 or any(type(value) is not int for value in span):
        return False
    start_line, start_column, end_line, end_column = span
    return (start_line >= 1 and end_line >= start_line and start_column >= 0 and end_column >= 0
            and (start_line != end_line or end_column >= start_column))


def _load_registry(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    if path.is_symlink() or not path.is_file():
        raise RegistryError("Registry output must be a regular file")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise RegistryError("Registry cannot be read as UTF-8") from exc
    groups = {}
    for line in text.splitlines():
        if not line:
            raise RegistryError("Registry contains a blank line")
        group = _validate_group(_parse_json_line(line))
        if group["group_id"] in groups:
            raise RegistryError("Registry contains duplicate group rows")
        groups[group["group_id"]] = group
    return groups


def _add_finding(groups: dict[str, dict[str, Any]], finding) -> bool:
    (language, reason, parser_version, ruleset_version), group_id, occurrence = finding
    group = groups.get(group_id)
    if group is None:
        origin_tag, cause_tag, lead = _classification(language, reason, ruleset_version)
        group = {"schema_version": REGISTRY_SCHEMA_VERSION, "collector_version": COLLECTOR_VERSION,
                 "classification_version": CLASSIFICATION_VERSION,
                 "group_id": group_id, "language": language, "reason_code": reason,
                 "parser_version": parser_version, "ruleset_version": ruleset_version,
                 "origin_tag": origin_tag, "cause_tag": cause_tag, "lead": lead,
                 "revision_history": [], "occurrences": []}
        groups[group_id] = group
    if any(item["occurrence_id"] == occurrence["occurrence_id"] for item in group["occurrences"]):
        return False
    group["occurrences"].append(occurrence)
    return True


def _refresh_groups(groups: dict[str, dict[str, Any]], *, project: str, workspace: str,
                    revision: str) -> None:
    for group in groups.values():
        for occurrence in group["occurrences"]:
            if occurrence["project"] != project or occurrence["workspace"] != workspace:
                occurrence["stale_status"] = "OUT_OF_SCOPE"
            else:
                occurrence["stale_status"] = "CURRENT" if occurrence["revision"] == revision else "STALE"
        group["occurrences"].sort(key=lambda row: row["occurrence_id"])
        group["revision_history"] = sorted({row["revision"] for row in group["occurrences"]})


def _write_atomic(path: Path, groups: dict[str, dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [_canonical(groups[group_id]) + b"\n" for group_id in sorted(groups)]
    payload = b"".join(rows)
    descriptor, temporary = tempfile.mkstemp(prefix=".unknowns-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return sha256(payload).hexdigest()


def _registry_path(root: Path, output_path: str | Path | None, selected: list[str]) -> Path:
    requested = Path(output_path) if output_path is not None else DEFAULT_REGISTRY_RELATIVE
    candidate = Path(os.path.abspath(requested if requested.is_absolute() else root / requested))
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise RegistryError("Registry output must remain inside the project root") from exc
    current = root
    try:
        for part in candidate.relative_to(root).parts:
            current = current / part
            if current.is_symlink():
                raise RegistryError("Registry output path cannot traverse symbolic links")
    except OSError as exc:
        raise RegistryError("Registry output path cannot be inspected safely") from exc
    resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise RegistryError("Registry output cannot resolve outside the project root") from exc
    designated = (root / DEFAULT_REGISTRY_RELATIVE).resolve(strict=False)
    if resolved != designated:
        raise RegistryError("Registry output must be the designated .raven/atlas/unknowns.jsonl file")
    if any(resolved == (root / path).resolve(strict=False) for path in selected):
        raise RegistryError("Registry output cannot replace a selected source file")
    return resolved


def collect_unknowns(project_root: str | Path, *, project: str, workspace: str,
                     revision: str, paths: list[str], output_path: str | Path | None = None) -> dict[str, Any]:
    """Read explicit scoped paths, run pinned exporters and atomically merge UNKNOWNs."""
    root = Path(project_root).resolve(strict=True)
    if not all(isinstance(value, str) and value for value in (project, workspace, revision)):
        raise ScopeError("Project, workspace and revision must be explicit non-empty strings")
    manifest = load_manifest(root / ".raven" / "project.json")
    if manifest["project_id"] != project:
        raise ScopeError("Caller project scope does not match the project manifest")
    if not isinstance(paths, list) or not paths:
        raise ScopeError("At least one explicit source path is required")
    selected = sorted({_validate_selected_path(path, manifest) for path in paths})
    output = _registry_path(root, output_path, selected)
    findings, ready_count = _read_source_rows(root, manifest, project=project, workspace=workspace,
                                              revision=revision, paths=selected)
    groups = _load_registry(output)
    prior_count = sum(len(group["occurrences"]) for group in groups.values())
    added = sum(_add_finding(groups, finding) for finding in findings)
    _refresh_groups(groups, project=project, workspace=workspace, revision=revision)
    digest = _write_atomic(output, groups)
    total = sum(len(group["occurrences"]) for group in groups.values())
    return {"registry_path": str(output), "group_count": len(groups), "occurrence_count": total,
            "new_occurrence_count": added, "ready_source_count": ready_count,
            "prior_occurrence_count": prior_count, "registry_sha256": digest,
            "schema_version": REGISTRY_SCHEMA_VERSION}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect local Python/C++ semantic UNKNOWN cases.")
    parser.add_argument("--root", required=True, help="authorized local project root")
    parser.add_argument("--project", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", help="registry path; defaults to <root>/.raven/atlas/unknowns.jsonl")
    parser.add_argument("paths", nargs="+", help="explicit project-relative .py or registered C++ paths")
    args = parser.parse_args(argv)
    try:
        result = collect_unknowns(args.root, project=args.project, workspace=args.workspace,
                                  revision=args.revision, paths=args.paths, output_path=args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
