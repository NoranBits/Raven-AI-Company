"""Pure reference semantics for the verified neutral console-output IR v1."""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from raven_knowledge.semantic_ir import verify_semantic_ir


class ReferenceExecutionError(ValueError):
    """The packet or requested console environment is outside the v1 contract."""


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
    try:
        encoded = json.dumps(packet, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        return json.loads(encoded)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ReferenceExecutionError("packet must be finite JSON data") from exc


def _validate_execution_contract(packet: Any) -> dict[str, Any]:
    """Independently validate the small operational subset after the shared gate."""
    if not isinstance(packet, dict) or set(packet) != {
            "schema", "schema_version", "status", "target", "entry", "operations", "unknowns"}:
        raise ReferenceExecutionError("packet fields are not canonical")
    if (type(packet["schema"]) is not str or packet["schema"] != "raven.semantic-ir"
            or type(packet["schema_version"]) is not int or packet["schema_version"] != 1):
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
        raise ReferenceExecutionError("v1 reference output encoding is fixed to ASCII")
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
