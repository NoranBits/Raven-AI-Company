"""Canonical record identity, scope and exact-version retrieval fusion.

Pure contract helpers. No storage, authorization grant, network or model call.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from pathlib import PurePosixPath
import json
import re
from typing import Iterable, Mapping, Sequence

SCHEMA_VERSION = 1
KINDS = frozenset({"ROOT","FOLDER","FILE","SYMBOL","BLOCK","DATA","TEST","LESSON",
                   "PROCEDURE","DOCUMENTATION","QUESTION","TASK","DECISION","EVENT"})
STATUSES = frozenset({"OBSERVED","VERIFIED","HYPOTHESIS","UNKNOWN","STALE","EXCLUDED"})
HEX = re.compile(r"^[a-f0-9]{64}$")


def encode(value):
    """Versioned JSON serialization; Python canonical representation, not RFC 8785."""
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)


def digest(value):
    return sha256(encode(value).encode("utf-8")).hexdigest()


def required(value, name):
    if not isinstance(value,str) or not value.strip():
        raise ValueError(f"Missing {name}")
    return value


def path_validate(path):
    required(path,"path")
    p=PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or "\\" in path or ":" in path:
        raise ValueError("Path must be canonical project-relative POSIX path")
    if path != p.as_posix():
        raise ValueError("Noncanonical path")
    return path


def logical_id_for(*, project, workspace, kind, anchor, path=None):
    """Identity of a record before it is built, so links can point at it."""
    return digest(["raven.logical.v1",{"project":project,"workspace":workspace,"kind":kind,
                                       "anchor":anchor,"path":path}])


@dataclass(frozen=True)
class Source:
    path: str
    content_sha256: str
    symbol: str | None = None
    start_line: int | None = None
    end_line: int | None = None

    def as_json(self):
        path_validate(self.path)
        if not isinstance(self.content_sha256,str) or not HEX.fullmatch(self.content_sha256):
            raise ValueError("Expected SHA-256 source hash")
        if (self.start_line is None)!=(self.end_line is None):
            raise ValueError("Incomplete span")
        if self.start_line is not None:
            if type(self.start_line) is not int or type(self.end_line) is not int or not 1<=self.start_line<=self.end_line:
                raise ValueError("Invalid line span")
        return {"path":self.path,"content_sha256":self.content_sha256,
                "symbol":self.symbol,"start_line":self.start_line,"end_line":self.end_line}


@dataclass(frozen=True)
class Record:
    """Store record bytes immutably; to_json returns a fresh independent object."""
    logical_id: str
    version_id: str
    canonical_json: str

    def to_json(self):
        return json.loads(self.canonical_json)


def build_record(*, project, workspace, kind, anchor, revision, adapter,
                 extractor_version, payload, status, source=None, parent_id=None,
                 evidence=(), relations=()):
    for name,value in (("project",project),("workspace",workspace),("anchor",anchor),
                       ("revision",revision),("adapter",adapter),("extractor_version",extractor_version)):
        required(value,name)
    if kind not in KINDS or status not in STATUSES:
        raise ValueError("Unknown kind or status")
    if not isinstance(payload,Mapping):
        raise ValueError("Payload must be an object")
    src=source.as_json() if source is not None else None
    if kind in {"FILE","SYMBOL","BLOCK"} and src is None:
        raise ValueError("Code records require source")
    if isinstance(evidence,(str,bytes)):
        raise ValueError("Evidence must be a collection of references")
    evidence=list(evidence)
    relations=list(relations)
    if status=="VERIFIED" and not evidence:
        raise ValueError("Verified status requires evidence reference")
    for edge in relations:
        if not isinstance(edge,Mapping) or edge.get("status") not in STATUSES:
            raise ValueError("Invalid relation status")
        for key in ("type","target_logical_id","status"):
            required(edge.get(key),f"relation.{key}")
        if edge["status"]=="VERIFIED" and not edge.get("evidence"):
            raise ValueError("Verified relation requires evidence")
    # Stable symbol/block anchor is supplied by the source adapter; positional
    # lines are evidence, not identity. Move/rename resolution is a separate gate.
    identity={"project":project,"workspace":workspace,"kind":kind,"anchor":anchor,
              "path":src["path"] if src else None}
    logical_id=logical_id_for(**identity)
    body={"schema_version":SCHEMA_VERSION,"logical_id":logical_id,**identity,
          "revision":revision,"adapter":adapter,"extractor_version":extractor_version,
          "source":src,"parent_id":parent_id,"payload":dict(payload),"status":status,
          "evidence":evidence,"relations":relations}
    version_id=digest(["raven.version.v1",body])
    packet={**body,"version_id":version_id}
    return Record(logical_id,version_id,encode(packet))


@dataclass(frozen=True)
class ReadScope:
    """Already-authorized exact scope supplied by the host; this is not authentication."""
    project: str
    workspace: str
    revision: str

    def permits(self, record: Mapping):
        return (record.get("project")==self.project and record.get("workspace")==self.workspace
                and record.get("revision")==self.revision
                and record.get("status") not in {"STALE","EXCLUDED"})


def verify_packet(packet):
    """Validate canonical payload by rebuilding; reject unknown/extraneous fields."""
    p=dict(packet)
    src=Source(**p["source"]) if p.get("source") else None
    r=build_record(project=p["project"],workspace=p["workspace"],kind=p["kind"],
                   anchor=p["anchor"],revision=p["revision"],adapter=p["adapter"],
                   extractor_version=p["extractor_version"],payload=p["payload"],
                   status=p["status"],source=src,parent_id=p["parent_id"],
                   evidence=p["evidence"],relations=p["relations"])
    if r.to_json()!=p:
        raise ValueError("Record identity or canonical payload mismatch")
    return r


def verify_packet_json(packet_json: str, scope: ReadScope | None = None):
    """Validate canonical JSON text, including unique keys and optional read scope."""
    if not isinstance(packet_json, str):
        raise ValueError("Record JSON must be text")

    def reject_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    try:
        packet = json.loads(
            packet_json,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (json.JSONDecodeError, UnicodeError, RecursionError) as error:
        raise ValueError("Malformed record JSON") from error
    if not isinstance(packet, dict):
        raise ValueError("Record JSON must contain an object")
    try:
        canonical = encode(packet)
    except (TypeError, ValueError, UnicodeError, RecursionError) as error:
        raise ValueError("Record JSON contains invalid values") from error
    if canonical != packet_json:
        raise ValueError("Record JSON is not canonical")
    try:
        record = verify_packet(packet)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Invalid or tampered record packet") from error
    if record.canonical_json != packet_json:
        raise ValueError("Record JSON does not match rebuilt canonical bytes")
    if scope is not None and not scope.permits(packet):
        raise ValueError("Record is outside the supplied read scope")
    return record


def export_jsonl(packets: Iterable[Mapping]) -> str:
    """Serialize verified packets as deterministic canonical JSON Lines."""
    lines = []
    seen = set()
    for packet in packets:
        record = verify_packet(packet)
        if record.version_id in seen:
            raise ValueError("Duplicate record version in JSONL export")
        seen.add(record.version_id)
        lines.append(record.canonical_json)
    return "\n".join(lines) + ("\n" if lines else "")


def import_jsonl(jsonl: str, scope: ReadScope) -> tuple[Record, ...]:
    """Import a complete scoped JSONL batch or fail without returning partial records."""
    if not isinstance(jsonl, str):
        raise ValueError("JSONL input must be text")
    if not isinstance(scope, ReadScope):
        raise ValueError("A read scope is required")
    if not jsonl:
        return ()
    lines = jsonl.split("\n")
    if lines[-1] == "":
        lines.pop()
    if any(not line for line in lines):
        raise ValueError("JSONL contains an empty record line")
    records = []
    seen = set()
    for line_number, line in enumerate(lines, 1):
        try:
            record = verify_packet_json(line, scope)
        except ValueError as error:
            raise ValueError(f"Invalid JSONL record on line {line_number}: {error}") from error
        if record.version_id in seen:
            raise ValueError(f"Duplicate record version on JSONL line {line_number}")
        seen.add(record.version_id)
        records.append(record)
    return tuple(records)


def fuse_ranked(routes: Mapping[str,Sequence[Mapping]], scope: ReadScope, *, k=60):
    """RRF over verified scope and immutable identity; never semantic dedup."""
    if type(k) is not int or k<1: raise ValueError("Invalid rank constant")
    hits={}
    for route in sorted(routes):
        seen=set()
        rank=0
        for packet in routes[route]:
            if not scope.permits(packet): continue
            record=verify_packet(packet)
            key=record.version_id
            if key in seen: continue
            seen.add(key)
            rank+=1
            h=hits.setdefault(key,{"version_id":key,"logical_id":record.logical_id,
                                   "score":0.0,"routes":[]})
            h["score"]+=1/(k+rank)
            h["routes"].append(route)
    return sorted(hits.values(),key=lambda h:(-h["score"],h["version_id"]))
