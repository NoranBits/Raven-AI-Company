"""Test-only scoped structural mapper; does not execute or persist source."""
from __future__ import annotations
from hashlib import sha256
from pathlib import PurePosixPath
from typing import Mapping
from raven_knowledge.adapters import load_atlas, load_tree_sitter

_atlas_python = load_atlas()
_atlas_tree_sitter = load_tree_sitter()
if _atlas_python is None or _atlas_tree_sitter is None:
    raise RuntimeError("The repository-pinned Pseudo Atlas submodule is unavailable")
convert_python, project_pseudocode = _atlas_python
convert_tree_sitter, _tree_sitter_suffixes = _atlas_tree_sitter

class MapError(ValueError): pass

def _path(path):
    if not isinstance(path,str) or ":" in path or chr(0) in path or not path or "\\" in path: raise MapError("path must be canonical relative POSIX")
    p=PurePosixPath(path)
    if p.is_absolute() or str(p)!=path or any(x in {".","..",""} for x in path.split("/")): raise MapError("path must be canonical relative POSIX")
    return p

def _facts(node, source_map, language):
    facts=[]
    kinds={"python":{"FunctionDef":"function_definition","AsyncFunctionDef":"function_definition","ClassDef":"class_definition"},"cpp":{"function_definition":"function_definition"}}
    def walk(v):
        if isinstance(v,dict):
            syntax=v.get("syntax"); kind=kinds[language].get(syntax)
            if kind:
                name=v.get("name")
                if isinstance(name,dict): name=name.get("value")
                if language == "cpp":
                    # Accept only a direct function declarator with a single identifier.
                    current = v
                    for expected in ("function_declarator", "identifier"):
                        children = [c["node"] for c in current.get("children", []) if c.get("field") == "declarator"]
                        if len(children) != 1 or children[0].get("syntax") != expected:
                            name = None
                            break
                        current = children[0]
                    else:
                        name = current.get("text")
                span=source_map.get(v.get("node_id"))
                if isinstance(name,str) and span is not None:
                    facts.append({"kind":kind,"name":name,"node_id":v["node_id"],"span_utf8_bytes":span})
            for x in v.values(): walk(x)
        elif isinstance(v,list):
            for x in v: walk(x)
    walk(node); return facts

def map_snapshot(*, project: str, workspace: str, revision: str, files: Mapping[str,bytes], allowlist: tuple[str,...]) -> dict:
    if not all(isinstance(x,str) and x for x in (project,workspace,revision)): raise MapError("scope identity is required")
    if not isinstance(files,Mapping) or not isinstance(allowlist,tuple) or len(set(allowlist))!=len(allowlist) or set(files)!=set(allowlist): raise MapError("file accounting must exactly match allowlist")
    mapped=[]
    for path in sorted(allowlist):
        p=_path(path); raw=files[path]
        if type(raw) is not bytes: raise MapError("source must be immutable bytes")
        digest=sha256(raw).hexdigest(); base={"path":path,"sha256":digest,"scope":{"project":project,"workspace":workspace,"revision":revision}}
        try: source=raw.decode("utf-8")
        except UnicodeDecodeError:
            mapped.append({**base,"status":"UNKNOWN","reason":"UNSUPPORTED_ENCODING","facts":[]}); continue
        suffix=p.suffix.lower()
        if suffix in {".py",".pyi"}: rec=convert_python(source,path,project,revision,raw=raw)
        elif suffix in {".cpp",".cc",".cxx",".hpp",".h"}: rec=convert_tree_sitter(source,path,project,revision,raw=raw,language="cpp")
        else:
            mapped.append({**base,"status":"UNKNOWN","reason":"UNSUPPORTED_OPERATION","facts":[]}); continue
        if rec.get("status") not in {"PARSED","CONVERTED"}:
            mapped.append({**base,"status":"UNKNOWN","reason":rec.get("status","PARSER_UNAVAILABLE"),"facts":[]}); continue
        projection=project_pseudocode(rec,source); source_map=rec.get("source_map",{}); facts=_facts(rec.get("structure",{}),source_map,"python" if suffix in {".py",".pyi"} else "cpp")
        status=projection.get("status")
        if status=="RENDERED_STRUCTURAL_PSEUDOCODE": map_status,reason="STRUCTURAL_MAPPED",None
        elif status=="PARTIAL": map_status,reason="PARTIAL",projection.get("reason","PROJECTION_PARTIAL")
        else: map_status,reason="UNKNOWN",projection.get("reason",f"UNSUPPORTED_PROJECTION_STATUS:{status}")
        mapped.append({**base,"status":map_status,"reason":reason,"facts":facts,"projection":{"status":status,"instructions":projection.get("instructions",[]),"source_order":projection.get("source_order",[]),"projection_id":projection.get("projection_id"),"source_map":source_map,"record_id":rec.get("version_id"),"source_hash":digest},"semantic_claim":"STRUCTURE_ONLY_NOT_VERIFIED_BEHAVIOR"})
    return {"project":project,"workspace":workspace,"revision":revision,"files":mapped,"accounted":len(mapped)}

def verify_fact(snapshot, *, project, workspace, revision, path, raw, name):
    try:
        _path(path)
        if type(raw) is not bytes or not isinstance(name,str) or not name: return False
        if (snapshot.get("project"),snapshot.get("workspace"),snapshot.get("revision"))!=(project,workspace,revision): return False
        entries = [item for item in snapshot["files"] if item.get("path") == path]
        if len(entries) != 1 or entries[0].get("status") != "STRUCTURAL_MAPPED":
            return False
        expected = map_snapshot(project=project, workspace=workspace, revision=revision,
                                files={path: raw}, allowlist=(path,))["files"][0]
        if entries[0] != expected:
            return False
        matches = [fact for fact in expected.get("facts", []) if fact["name"] == name
                   and fact["kind"] == "function_definition"]
        return len(matches) == 1 and all(type(n) is int for fact in entries[0]["facts"]
                                        for n in fact["span_utf8_bytes"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return False
