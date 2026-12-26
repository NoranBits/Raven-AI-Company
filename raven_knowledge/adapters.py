"""Turn one verified text file into traceable units, without running it.

Python goes through the pinned Pseudo Atlas converter. Markdown, notebooks,
data files and other text keep their source text in line-addressed units.
Anything without a structural converter is reported as PARTIAL, never as
pseudocode.
"""
from __future__ import annotations

from collections import Counter
import io
import json
from pathlib import Path
import re
import sys
import tokenize
import tomllib
import warnings

from raven_core.records import digest

VERSION = "raven-adapters-3"
SEARCH_ATOM_LIMIT = 512
SEARCH_TEXT_LIMIT = 32_768
SEARCH_NAME_LIMIT = 4_096
ATLAS_ROOT = Path(__file__).resolve().parents[1] / "References" / "Pseudo-Atlas"
CHUNK_LINES, CHUNK_CHARS = 60, 8000
PYTHON = {".py", ".pyi"}
MARKDOWN = {".md", ".mdx", ".markdown"}
PROSE = {".rst", ".txt", ".adoc"}
DATA = {".json", ".jsonl", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".conf", ".lock", ".csv", ".tsv", ".xml"}
DEFINITIONS = {"FUNCTION", "ASYNC_FUNCTION", "CLASS"}
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
TYPE_COMMENT = re.compile(r"^#\s*type:")


class ConversionError(RuntimeError):
    """The converter output does not account for its own instructions."""


def load_atlas(root=ATLAS_ROOT):
    """Import the pinned converter, or return None when it is not checked out."""
    if not (Path(root) / "pseudo_atlas" / "python_converter.py").is_file():
        return None
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from pseudo_atlas.linguistic import project_pseudocode
    from pseudo_atlas.python_converter import convert_python
    return convert_python, project_pseudocode


def load_tree_sitter(root=ATLAS_ROOT):
    """Return the pinned structural parser and its explicit suffix registry."""
    if not (Path(root) / "pseudo_atlas" / "tree_sitter_converter.py").is_file():
        return None
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from pseudo_atlas.parser_config import REGISTRY
    from pseudo_atlas.tree_sitter_converter import convert_tree_sitter
    suffixes = {suffix: language for language, adapter in REGISTRY["adapters"].items()
                if adapter["backend"] == "tree_sitter" for suffix in adapter["extensions"]}
    return convert_tree_sitter, suffixes


def source_lines(text):
    # str.splitlines also splits at form feeds and Unicode separators, which
    # would shift every later line number away from the editor and the parser.
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return lines[:-1] if lines[-1] == "" else lines


def _unit(kind, anchor, payload, *, symbol=None, start=None, end=None, parent=None):
    return {"kind": kind, "anchor": anchor, "symbol": symbol, "start_line": start,
            "end_line": end, "parent_anchor": parent, "payload": payload}


def _result(adapter, status, *, reasons=(), units=(), payload=None, imports=(),
            path_imports=(), unresolved_imports=()):
    return {"adapter": adapter, "status": status, "reasons": sorted(set(reasons)),
            "units": list(units), "file_payload": payload or {}, "imports": list(imports),
            "path_imports": list(path_imports), "unresolved_imports": list(unresolved_imports)}


def _byte_span(raw, span):
    start_line, start_column, end_line, end_column = span
    lines = raw.splitlines(keepends=True)
    if start_line < 1 or end_line < start_line or end_line > len(lines):
        return ""
    selected = lines[start_line - 1:end_line]
    if start_line == end_line:
        selected[0] = selected[0][start_column:end_column]
    else:
        selected[0] = selected[0][start_column:]
        selected[-1] = selected[-1][:end_column]
    return b"".join(selected).decode("utf-8", errors="replace")


def _tree_nodes(structure):
    stack, found = [structure], []
    while stack:
        node = stack.pop()
        if not isinstance(node, dict):
            continue
        if node.get("op") in {"IMPORT", "COMMENT"}:
            found.append(node)
        stack.extend(item["node"] for item in reversed(node.get("children", ())) if "node" in item)
    return found


def _search_content(structure):
    """Keep precise semantic leaves searchable without indexing a raw code dump."""
    terms, names, seen_terms, seen_names, stack = [], [], set(), set(), [structure]
    used_chars, truncated = 0, False
    while stack:
        node = stack.pop()
        if not isinstance(node, dict):
            continue
        operation, text = node.get("op"), node.get("text")
        if operation in {"REFERENCE", "LITERAL", "NATIVE_SYNTAX"} and isinstance(text, str) and text.strip():
            value = text.strip()
            if operation == "REFERENCE" and value not in seen_names:
                if len(value) <= SEARCH_ATOM_LIMIT and len(names) < SEARCH_NAME_LIMIT:
                    names.append(value)
                    seen_names.add(value)
                else:
                    truncated = True
            if value not in seen_terms:
                if len(value) > SEARCH_ATOM_LIMIT or used_chars + len(value) + 1 > SEARCH_TEXT_LIMIT:
                    truncated = True
                else:
                    terms.append(value)
                    seen_terms.add(value)
                    used_chars += len(value) + 1
        stack.extend(item["node"] for item in reversed(node.get("children", ())) if "node" in item)
    return "\n".join(terms), names, truncated


def convert_tree_sitter_file(path, raw, *, project, revision, suffix, parser):
    text = raw.decode("utf-8").removeprefix("\ufeff")
    convert, suffixes = parser
    language = suffixes.get(suffix)
    if language is None:
        return _fallback(path, text, "source-text", [f"NO_STRUCTURAL_CONVERTER_{suffix}"])
    try:
        packet = convert(text, path, project, revision, raw=raw, language=language)
    except (ModuleNotFoundError, ImportError) as exc:
        return _fallback(path, text, f"pseudo-atlas-{language}-text",
                         [f"MISSING_DEPENDENCY_{getattr(exc, 'name', None) or type(exc).__name__}"])
    except (ValueError, RecursionError, UnicodeError) as exc:
        return _fallback(path, text, f"pseudo-atlas-{language}-text", [f"PARSE_FAILED_{type(exc).__name__}"])
    if packet["status"] != "PARSED":
        return _fallback(path, text, f"pseudo-atlas-{language}-text", ["PARSE_FAILED_TREE_SITTER"])

    spans, nodes = packet["source_map"], _tree_nodes(packet["structure"])
    operation_parents = {item["node_id"]: item.get("parent_op_id") for item in packet["operation_index"]}
    used = Counter()
    units, anchor_by_node, path_imports, unresolved = [], {}, [], []
    for node in nodes:
        span = spans.get(node["node_id"])
        if not span:
            continue
        body = _byte_span(raw, span).strip()
        if not body:
            continue
        anchor = _unique(f"{path}::atlas-{node['node_id'][:16]}", used)
        parent_node = operation_parents.get(node["node_id"])
        parent_anchor = anchor_by_node.get(parent_node, path)
        units.append(_unit("BLOCK", anchor,
                           {"form": "STRUCTURAL_SOURCE", "op": node["op"], "syntax": node["syntax"],
                            "text": body, "node_id": node["node_id"], "parser": packet["parser"]},
                           start=span[0], end=span[2], parent=parent_anchor))
        anchor_by_node[node["node_id"]] = anchor
        if node["op"] != "IMPORT":
            continue
        if language == "cpp":
            match = re.fullmatch(r"\s*#\s*include\s*\"([^\"]+)\"\s*", body, re.S)
            if match:
                path_imports.append({"kind": "cpp_include", "specifier": match[1]})
            else:
                unresolved.append(body)
        else:
            match = re.search(r"\b(?:import|export)\b[\s\S]*?\bfrom\s*[\"']([^\"']+)[\"']|\bimport\s*[\"']([^\"']+)[\"']", body)
            specifier = next((value for value in match.groups() if value), None) if match else None
            if specifier and specifier.startswith("."):
                path_imports.append({"kind": "typescript", "specifier": specifier})
            else:
                unresolved.append(specifier or body)
    if language != "cpp":
        unresolved.extend(re.findall(r"\bimport\s*\(\s*[\"']([^\"']+)[\"']\s*\)", text))
    search_text, search_names, search_truncated = _search_content(packet["structure"])
    return _result(f"pseudo-atlas-{language}", "CONVERTED", units=units,
                   path_imports=path_imports, unresolved_imports=unresolved,
                   payload={"form": "STRUCTURAL_SOURCE", "language": language,
                            "search_text": search_text, "search_names": search_names,
                            "search_text_truncated": search_truncated,
                            "semantic_status": packet["semantic_status"], "parser": packet["parser"],
                            "mapping_version": packet["mapping_version"], "structure": packet["structure"],
                            "source_map": packet["source_map"], "operation_index": packet["operation_index"],
                            "parse_diagnostics": packet["parse_diagnostics"], "coverage": packet["coverage"],
                            "source_sha256": packet["source_sha256"], "atlas_version_id": packet["version_id"]})


def _unique(anchor, used):
    used[anchor] += 1
    return anchor if used[anchor] == 1 else f"{anchor}#{used[anchor]}"


def _chunks(path, text, kind, *, first=1, parent=None, label="lines", extra=None):
    """Split text at line ends; an overlong single line is cut and counted."""
    lines, units, start, cut_total = source_lines(text), [], 0, 0
    while start < len(lines):
        end, size = start, 0
        while end < len(lines) and end - start < CHUNK_LINES:
            if end > start and size + len(lines[end]) + 1 > CHUNK_CHARS:
                break
            size += len(lines[end]) + 1
            end += 1
        body = "\n".join(lines[start:end])
        cut = max(0, len(body) - CHUNK_CHARS)
        cut_total += cut
        if body.strip():
            units.append(_unit(kind, f"{path}::{label}-{first + start}",
                               {"text": body[:CHUNK_CHARS], "cut_characters": cut, **(extra or {})},
                               start=first + start, end=first + end - 1, parent=parent))
        start = end
    return units, cut_total


def _neutral_type_comments(text):
    # WORKAROUND: pinned Pseudo Atlas fails on `# type: ignore` (its AST node has
    # no end position). Same-length replacement keeps every offset valid. Remove
    # when the converter handles TypeIgnore.
    lines, count = text.split("\n"), 0
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT and TYPE_COMMENT.match(token.string):
            row, col = token.start
            line = lines[row - 1]
            lines[row - 1] = line[:col] + line[col:].replace("type:", "type_", 1)
            count += 1
    return "\n".join(lines), count


def _index_structure(root):
    """Collect definition nodes by ID, and imports, in source order."""
    definitions, imports, stack = {}, [], [root]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(reversed(node))
        elif isinstance(node, dict):
            syntax = node.get("syntax")
            if syntax in {"FunctionDef", "AsyncFunctionDef", "ClassDef"}:
                definitions[node["node_id"]] = node
            elif syntax == "Import":
                imports += [{"module": a["name"], "level": 0, "names": []} for a in node["names"]]
            elif syntax == "ImportFrom":
                imports.append({"module": node["module"] or "", "level": node["level"] or 0,
                                "names": [a["name"] for a in node["names"]]})
            stack.extend(reversed([v for v in node.values() if isinstance(v, (dict, list))]))
    return definitions, imports


def _count(instructions):
    total, stack = 0, list(instructions)
    while stack:
        item = stack.pop()
        total += 1
        for branch in item.get("branches", ()):
            stack.extend(branch["instructions"])
    return total


def convert_python_file(path, text, raw, *, project, revision, atlas):
    if atlas is None:
        return _fallback(path, text, "python-text", ["MISSING_DEPENDENCY_PSEUDO_ATLAS"])
    convert, project_text = atlas
    neutralized = 0
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                packet = convert(text, path, project, revision, raw=raw)
            except (AttributeError, SyntaxError):
                changed, neutralized = _neutral_type_comments(text)
                if not neutralized:
                    raise
                packet = convert(changed, path, project, revision, raw=raw)
            projection = project_text(packet, text)
    except (SyntaxError, ValueError, AttributeError, RecursionError, tokenize.TokenError) as exc:
        return _fallback(path, text, "python-text", [f"PARSE_FAILED_{type(exc).__name__}"])

    spans = packet["source_map"]
    definitions, imports = _index_structure(packet["structure"])
    used, order, scopes = Counter(), [], {}

    def scope(anchor, symbol, start, end, parent, node=None):
        entry = {"anchor": anchor, "symbol": symbol, "start": start, "end": end, "parent": parent,
                 "lines": [], "count": 0, "comments": [], "node": node}
        scopes[anchor] = entry
        order.append(entry)
        return entry

    top = scope(path, None, 1, spans[packet["structure"]["node_id"]][2], None)

    def walk(instructions, owner, depth, names):
        for item in instructions:
            span = spans.get(item["node_id"])
            target, level, inner = owner, depth, names
            if item["op"] in DEFINITIONS:
                node = definitions[item["node_id"]]
                inner = names + [node["name"]]
                decorated = [spans[d["node_id"]][0] for d in node["decorator_list"] if d["node_id"] in spans]
                target = scope(_unique(f"{path}::{'.'.join(inner)}", used), ".".join(inner),
                               min([span[0], *decorated]), span[2], owner["anchor"], node)
                # The parent keeps a pointer line, which is not counted as an instruction.
                owner["lines"].append([depth, f"[{item['op'].lower()} {'.'.join(inner)}: own record]", span[0]])
                for value in item.get("decorators", {}).get("evaluation_order", ()):
                    target["lines"].append([0, f"Apply the decorator {value}.", target["start"]])
                level = 0
            target["lines"].append([level, item["text"], span[0] if span else None])
            target["count"] += 1
            for branch in item.get("branches", ()):
                if branch["branch"] not in {"body", "then"}:
                    target["lines"].append([level, f"{branch['branch']}:", None])
                walk(branch["instructions"], target, level + 1, inner)

    walk(projection["instructions"], top, 0, [])
    total = _count(projection["instructions"])
    # INVARIANT: every instruction belongs to exactly one record.
    if sum(e["count"] for e in order) != total:
        raise ConversionError(f"Instruction count mismatch in {path}")

    comments = 0
    for entry in projection["source_order"]:
        if entry["kind"] == "COMMENT":
            comments += 1
            line = entry["source_span"][0]
            holder = min((e for e in order if e["start"] <= line <= e["end"]),
                         key=lambda e: e["end"] - e["start"], default=top)
            holder["comments"].append([line, entry["text"].strip()])

    units = [_unit("SYMBOL", e["anchor"],
                   {"form": "STRUCTURAL_PSEUDOCODE", "syntax": e["node"]["syntax"],
                    "pseudocode": e["lines"], "instructions": e["count"], "comments": e["comments"]},
                   symbol=e["symbol"], start=e["start"], end=e["end"], parent=e["parent"])
             for e in order[1:]]
    reasons = [f"UNKNOWN_SLOT_{slot}" for u in projection["unknowns"] for slot in u["missing_slots"]]
    if projection["comment_status"] != "EXTRACTED":
        reasons.append("COMMENTS_NOT_EXTRACTED")
    payload = {"form": "STRUCTURAL_PSEUDOCODE", "pseudocode": top["lines"], "instructions": top["count"],
               "total_instructions": total, "comments": top["comments"], "comment_count": comments,
               "unknown_slots": len(projection["unknowns"]), "neutralized_type_comments": neutralized,
               "semantic_status": packet["semantic_status"],
               "atlas": {"parser": packet["parser"], "logical_id": packet["logical_id"],
                         "version_id": packet["version_id"], "projection_id": projection["projection_id"],
                         "source_map_digest": digest(spans)}}
    # Truncated excerpts stay recoverable from the recorded span; only truly
    # unknown slots make the structural conversion partial.
    partial = any(r != "UNKNOWN_SLOT_source_excerpt_truncated" for r in reasons)
    return _result("pseudo-atlas-python", "PARTIAL" if partial else "CONVERTED",
                   reasons=reasons, units=units, payload=payload, imports=imports)


def convert_markdown(path, text):
    lines, used = source_lines(text), Counter()
    sections, fence = [{"level": 0, "title": None, "start": 1, "parent": path}], None
    stack = [(0, path, [])]
    for number, line in enumerate(lines, 1):
        mark = FENCE.match(line)
        if mark:
            if fence is None:
                fence = mark[1]
            elif mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        heading = None if fence else HEADING.match(line)
        if heading:
            level = len(heading[1])
            while stack[-1][0] >= level:
                stack.pop()
            trail = stack[-1][2] + [heading[2]]
            anchor = _unique(f"{path}::{' > '.join(trail)}", used)
            sections.append({"level": level, "title": heading[2], "trail": trail, "anchor": anchor,
                             "start": number, "parent": stack[-1][1]})
            stack.append((level, anchor, trail))
    units, cut = [], 0
    for index, section in enumerate(sections):
        end = sections[index + 1]["start"] - 1 if index + 1 < len(sections) else len(lines)
        body = "\n".join(lines[section["start"] - 1:end])
        if not body.strip():
            continue
        lost = max(0, len(body) - CHUNK_CHARS * 4)
        cut += lost
        units.append(_unit("DOCUMENTATION", section.get("anchor", f"{path}::preamble"),
                           {"form": "SOURCE_TEXT", "text": body[:CHUNK_CHARS * 4], "cut_characters": lost,
                            "heading": section["title"], "level": section["level"]},
                           symbol=" > ".join(section.get("trail", [])) or None,
                           start=section["start"], end=end, parent=section["parent"]))
    return _result("markdown-sections", "PARTIAL" if cut else "CONVERTED",
                   reasons=["TEXT_CUT"] if cut else [], units=units,
                   payload={"form": "SOURCE_TEXT", "sections": len(units)})


def convert_notebook(path, text):
    try:
        cells = json.loads(text)["cells"]
        units = []
        for number, cell in enumerate(cells, 1):
            body = cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])
            if body.strip():
                units.append(_unit("DOCUMENTATION" if cell["cell_type"] == "markdown" else "BLOCK",
                                   f"{path}::cell-{number}",
                                   {"form": "SOURCE_TEXT", "text": body[:CHUNK_CHARS], "cell": number,
                                    "cut_characters": max(0, len(body) - CHUNK_CHARS)}, parent=path))
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return _fallback(path, text, "notebook-text", ["PARSE_FAILED_NOTEBOOK"])
    return _result("notebook-cells", "PARTIAL", units=units, payload={"form": "SOURCE_TEXT"},
                   reasons=["NOTEBOOK_CODE_NOT_STRUCTURED", "CELL_LINE_SPANS_UNAVAILABLE", "OUTPUTS_OMITTED"])


def convert_data(path, text, suffix):
    keys, reasons = None, []
    try:
        if suffix == ".json":
            value = json.loads(text)
        elif suffix == ".toml" or path.endswith(("uv.lock", "poetry.lock", "Cargo.lock")):
            value = tomllib.loads(text)
        else:
            value = None
            reasons.append("NO_STRUCTURAL_PARSER")
        keys = sorted(map(str, value))[:200] if isinstance(value, dict) else None
    except (ValueError, RecursionError):
        reasons.append("PARSE_FAILED_DATA")
    units, cut = _chunks(path, text, "DATA", parent=path, extra={"form": "SOURCE_TEXT"})
    if cut:
        reasons.append("TEXT_CUT")
    return _result("data-text", "PARTIAL" if reasons else "CONVERTED", reasons=reasons, units=units,
                   payload={"form": "SOURCE_TEXT", "top_level_keys": keys})


def _fallback(path, text, adapter, reasons, kind="BLOCK"):
    units, cut = _chunks(path, text, kind, parent=path, extra={"form": "SOURCE_TEXT"})
    return _result(adapter, "PARTIAL", reasons=[*reasons, *(["TEXT_CUT"] if cut else [])],
                   units=units, payload={"form": "SOURCE_TEXT"})


def convert_file(path, raw, *, project, revision, atlas):
    text, suffix = raw.decode("utf-8"), Path(path).suffix.lower()
    text = text.removeprefix("\ufeff")
    if not text.strip():
        return _result("empty", "CONVERTED", reasons=["EMPTY_FILE"], payload={"form": "EMPTY"})
    if suffix in PYTHON:
        return convert_python_file(path, text, raw, project=project, revision=revision, atlas=atlas)
    parser = load_tree_sitter() if atlas is not None else None
    if parser is not None and suffix in parser[1]:
        return convert_tree_sitter_file(path, raw, project=project, revision=revision, suffix=suffix, parser=parser)
    if suffix in {".cpp", ".cc", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".inl", ".ipp",
                  ".ts", ".mts", ".cts", ".tsx"} and parser is None:
        return _fallback(path, text, "source-text", ["MISSING_DEPENDENCY_PSEUDO_ATLAS_PARSER"])
    if suffix in MARKDOWN:
        return convert_markdown(path, text)
    if suffix == ".ipynb":
        return convert_notebook(path, text)
    if suffix in PROSE:
        return _fallback(path, text, "prose-text", ["NO_SECTION_PARSER"], "DOCUMENTATION")
    if suffix in DATA:
        return convert_data(path, text, suffix)
    return _fallback(path, text, "source-text", [f"NO_STRUCTURAL_CONVERTER_{suffix or 'NO_SUFFIX'}"])
