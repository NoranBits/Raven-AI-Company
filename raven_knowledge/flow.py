"""Local ingest and retrieval over one authorized project.

ingest -> coverage / query / evaluate, stored in runs/<run_id>/knowledge.
The stored files are rebuildable local artifacts. They are not the canonical
Memory Engine, and reloading them is not evidence for the durable-memory gate.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import posixpath
import shutil
import sys
from time import perf_counter_ns

from raven_core.journal import Journal, JournalError
from raven_core.records import (ReadScope, Source, build_record, encode, logical_id_for, required, verify_packet)
from .adapters import VERSION, convert_file, load_atlas, source_lines
from .index import HashedTfidf, KnowledgeIndex, sufficient
from .inventory import (EXCLUDED, MAX_TEXT_BYTES, METADATA, READY, UNREADABLE, ProjectReader, ReadRefused, ScopeError,
                        load_manifest, read_grant, take_inventory)
from .preflight import QUESTIONS, atlas_preflight, memory_preflight, prior_answers

RUNS = Path(__file__).resolve().parents[1] / "runs"
WORKSPACE = "local"
ARTIFACTS = ("inventory.json", "records.jsonl", "vectors.jsonl", "coverage.json")
LEGACY_MANIFEST_SCHEMA_VERSIONS = frozenset({1})
MEMORY_NOTE = "LOCAL_REBUILDABLE_ARTIFACT_NOT_DURABLE_MEMORY"


class FlowError(RuntimeError):
    """The requested step is not valid for this project or run."""


def _run_folder(run_id, runs):
    if not required(run_id, "run_id").replace("-", "").replace("_", "").isalnum():
        raise FlowError("Run ID may contain only letters, digits, '-' and '_'")
    return Path(runs) / run_id


def _parent(path):
    return posixpath.dirname(path) or "."


def resolve_imports(conversions):
    """Link imports to project files; anything uncertain stays a hypothesis."""
    modules = defaultdict(set)
    paths = {p for p in conversions if p.endswith((".py", ".pyi"))}
    for path in paths:
        parts = path.rsplit(".", 1)[0].split("/")
        parts = parts[:-1] if parts[-1] == "__init__" else parts
        for start in range(len(parts)):
            modules[".".join(parts[start:])].add(path)

    def on_disk(base):
        return next((c for c in (f"{base}.py", f"{base}/__init__.py", f"{base}.pyi") if c in paths), None)

    edges, external = defaultdict(dict), defaultdict(set)
    for path, result in conversions.items():
        for item in result["imports"]:
            module, names = item["module"], item["names"]
            if item["level"]:
                base = _parent(path)
                for _ in range(item["level"] - 1):
                    base = _parent(base)
                base = "/".join(x for x in ([] if base == "." else [base]) + module.split(".") if x)
                found = {on_disk(f"{base}/{n}" if base else n) for n in names} | {on_disk(base) if base else None}
                found, status = found - {None}, "OBSERVED"
            else:
                found = set()
                for name in [f"{module}.{n}" for n in names] + [module]:
                    if len(modules.get(name, ())) == 1:
                        found |= modules[name]
                # A path suffix match does not prove the actual import search path.
                status = "HYPOTHESIS"
            for target in found - {path}:
                if edges[path].get(target) != "OBSERVED":
                    edges[path][target] = status
            if not found:
                external[path].add("." * item["level"] + module)
        for item in result.get("path_imports", ()):
            specifier = item["specifier"]
            found = set()
            if item["kind"] == "cpp_include":
                candidate = posixpath.normpath(posixpath.join(_parent(path), specifier))
                if candidate in conversions and not candidate.startswith("../"):
                    found.add(candidate)
            elif item["kind"] == "typescript" and specifier.startswith(("./", "../")):
                base = posixpath.normpath(posixpath.join(_parent(path), specifier))
                if base != ".." and not base.startswith("../"):
                    if Path(base).suffix:
                        candidates = (base,)
                    else:
                        candidates = tuple(f"{base}{suffix}" for suffix in (".ts", ".tsx", ".mts", ".cts"))
                    found = {candidate for candidate in candidates if candidate in conversions}
            if len(found) == 1:
                target = next(iter(found))
                if target != path:
                    edges[path][target] = "OBSERVED"
            else:
                external[path].add(specifier)
        external[path].update(result.get("unresolved_imports", ()))
    return edges, external


def _coverage(inventory, results):
    """Counts and omissions for every folder, each including its subfolders."""
    levels = {f: {"items": Counter(), "reasons": Counter(), "omitted": [], "partial": [],
                  "hidden_files": 0, "hidden_files_unknown": 0} for f in inventory["folders"]}
    for item in inventory["items"]:
        result = results.get(item["path"])
        status = result["status"] if result else item["status"]
        reasons = result["reasons"] if result else [item["reason"]]
        folder = item["path"] if item["path"] in levels else _parent(item["path"])
        line = {"path": item["path"], "type": item["type"], "status": status, "reasons": reasons}
        direct = True
        while True:
            level = levels[folder]
            level["items"][f"{item['type']}_{status}"] += 1
            level["reasons"].update(r for r in reasons if r)
            if item["type"] == "FOLDER":
                count = item.get("contained_files")
                level["hidden_files"] += count or 0
                level["hidden_files_unknown"] += count is None
            if direct and status in {EXCLUDED, UNREADABLE, METADATA, "FAILED"}:
                level["omitted"].append(line)
            elif direct and status == "PARTIAL":
                level["partial"].append(line)
            if folder == ".":
                break
            folder, direct = _parent(folder), False
    return {f: {**v, "items": dict(sorted(v["items"].items())), "reasons": dict(sorted(v["reasons"].items()))}
            for f, v in levels.items()}


def build_packets(inventory, results, coverage):
    if inventory.get("workspace", WORKSPACE) != WORKSPACE:
        raise FlowError(f"Packet building supports only the {WORKSPACE} workspace")
    project, revision = inventory["project_id"], inventory["revision"]
    common = {"project": project, "workspace": WORKSPACE, "revision": revision, "extractor_version": VERSION}
    edges, external = resolve_imports(results)

    def folder_id(path):
        return logical_id_for(project=project, workspace=WORKSPACE, kind="ROOT" if path == "." else "FOLDER",
                              anchor=path)

    def file_id(path):
        return logical_id_for(project=project, workspace=WORKSPACE, kind="FILE", anchor=path, path=path)

    packets = []
    for folder in inventory["folders"]:
        files = sorted(i["path"].rsplit("/", 1)[-1] for i in inventory["items"]
                       if i["type"] == "FILE" and _parent(i["path"]) == folder and i["status"] != EXCLUDED)
        packets.append(build_record(
            **common, kind="ROOT" if folder == "." else "FOLDER", anchor=folder, adapter="inventory",
            status="OBSERVED", parent_id=None if folder == "." else folder_id(_parent(folder)),
            payload={"text": "\n".join([folder, *files]), "coverage": coverage[folder]}).to_json())
    for item in inventory["items"]:
        path, result = item["path"], results.get(item["path"])
        if item["type"] != "FILE" or item["sha256"] is None or item["status"] == EXCLUDED:
            continue
        payload = {"size": item["size"], "conversion": result["status"] if result else item["status"],
                   "reasons": result["reasons"] if result else [item["reason"]]}
        if result:
            payload |= result["file_payload"]
            payload["external_imports"] = sorted(external[path])
        relations = [{"type": "IMPORTS", "target_logical_id": file_id(target), "status": status,
                      "evidence": [f"{path}@{item['sha256']}"]} for target, status in sorted(edges[path].items())]
        packets.append(build_record(
            **common, kind="FILE", anchor=path, adapter=result["adapter"] if result else "inventory",
            status="OBSERVED" if not result or result["status"] != "FAILED" else "UNKNOWN",
            source=Source(path, item["sha256"]), parent_id=folder_id(_parent(path)), payload=payload,
            relations=relations).to_json())
        known = {path: file_id(path)}
        for unit in result["units"] if result else ():
            record = build_record(
                **common, kind=unit["kind"], anchor=unit["anchor"], adapter=result["adapter"], status="OBSERVED",
                source=Source(path, item["sha256"], unit["symbol"], unit["start_line"], unit["end_line"]),
                parent_id=known[unit["parent_anchor"]], payload=unit["payload"])
            known[unit["anchor"]] = record.logical_id
            packets.append(record.to_json())
    return packets


def _write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8", newline="\n")


def _write_lines(path, values):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for value in values:
            stream.write(encode(value) + "\n")


def _file_hash(path):
    with path.open("rb") as stream:
        hasher = sha256()
        while block := stream.read(1024 * 1024):
            hasher.update(block)
        return hasher.hexdigest()


def ingest(manifest, root, *, run_id, runs=RUNS, atlas="PINNED"):
    """Inventory, convert and index a project once; existing output is refused."""
    began = perf_counter_ns()
    folder = _run_folder(run_id, runs)
    target, staging = folder / "knowledge", folder / "knowledge.partial"
    if target.exists():
        raise FlowError("This run already has a knowledge artifact; use a new run ID")
    journal = Journal(folder / "bootstrap.jsonl", project=manifest["project_id"], run_id=run_id)
    questions = prior_answers(QUESTIONS.read_text(encoding="utf-8"))
    if atlas == "PINNED":
        atlas = load_atlas()
    gates = {"pseudo_atlas": atlas_preflight(questions, atlas), "memory": memory_preflight(questions)}
    if gates["pseudo_atlas"]["status"] != "READY":
        atlas = None
    journal.append("knowledge_ingest_start", "STARTED",
                   preflight={k: {"status": v["status"], "checks": v["checks"],
                                  "consulted": [q["question_id"] for q in v["consulted_first"]]}
                              for k, v in gates.items()})
    try:
        inventory = take_inventory(manifest, root, run_id=run_id, workspace=WORKSPACE)
        grant = read_grant(manifest, run_id=run_id, workspace=WORKSPACE, revision=inventory["revision"])
        reader, results = ProjectReader(root, grant), {}
        for item in inventory["items"]:
            if item["status"] != READY:
                continue
            path = item["path"]
            try:
                raw, _, _ = reader.read(path, limit=MAX_TEXT_BYTES, expected_sha256=item["sha256"])
                results[path] = convert_file(path, raw, project=manifest["project_id"],
                                             revision=inventory["revision"], atlas=atlas)
            except ReadRefused as exc:
                results[path] = {"adapter": "none", "status": "FAILED", "reasons": [exc.reason], "units": [],
                                 "file_payload": {}, "imports": []}
        coverage = _coverage(inventory, results)
        packets = build_packets(inventory, results, coverage)
        scope = ReadScope(manifest["project_id"], WORKSPACE, inventory["revision"])
        index = KnowledgeIndex(packets, scope)
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True)
        _write_json(staging / "inventory.json", inventory)
        _write_json(staging / "coverage.json", coverage)
        _write_lines(staging / "records.jsonl", packets)
        _write_lines(staging / "vectors.jsonl", ({"version_id": v, "vector": sorted(index.vectors[v].items())}
                                                 for v in index.order))
        summary = {"schema_version": 2, "project_id": manifest["project_id"], "workspace": WORKSPACE,
                   "revision": inventory["revision"], "root": str(reader.root), "source_roots": grant.read_paths,
                   "grant_id": grant.grant_id, "storage": MEMORY_NOTE, "adapter_version": VERSION,
                   "vector_model": index.embedder.model_id, "index_fingerprint": index.fingerprint(),
                   "vector_query_state": (index.embedder.query_state()
                                          if isinstance(index.embedder, HashedTfidf) else None),
                   "records": dict(sorted(Counter(p["kind"] for p in packets).items())),
                   "coverage": coverage["."]["items"], "reasons": coverage["."]["reasons"],
                   "instructions": sum(r["file_payload"].get("total_instructions", 0) for r in results.values()),
                   "neutralized_type_comments": sum(r["file_payload"].get("neutralized_type_comments", 0)
                                                    for r in results.values()),
                   "hidden_files": coverage["."]["hidden_files"], "git": inventory["git"],
                   "artifacts": {name: _file_hash(staging / name) for name in ARTIFACTS}}
        _write_json(staging / "manifest.json", summary)
        # The folder appears under its final name only when every file is complete.
        staging.rename(target)
    except Exception as exc:
        journal.append("knowledge_ingest_finish", "FAILED", error=type(exc).__name__,
                       duration_ns=perf_counter_ns() - began)
        raise
    journal.append("knowledge_ingest_finish", "COMPLETED", revision=summary["revision"], records=summary["records"],
                   manifest_sha256=_file_hash(target / "manifest.json"), storage=MEMORY_NOTE,
                   memory_gate=gates["memory"]["status"], model_calls=0, duration_ns=perf_counter_ns() - began)
    return {**summary, "preflight": {k: v["status"] for k, v in gates.items()}}


def load(run_id, *, runs=RUNS):
    """Reload stored artifacts, rejecting any altered file or record."""
    folder = _run_folder(run_id, runs) / "knowledge"
    if not (folder / "manifest.json").is_file():
        raise FlowError("No finished knowledge artifact for this run")
    summary = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    journal = Journal(folder.parent / "bootstrap.jsonl", project=summary["project_id"], run_id=run_id)
    accepted = [e["manifest_sha256"] for e in journal.entries()
                if e["action"] == "knowledge_ingest_finish" and e["status"] == "COMPLETED"]
    if accepted[-1:] != [_file_hash(folder / "manifest.json")]:
        raise FlowError("Artifact manifest does not match the journal")
    for name in ARTIFACTS:
        if _file_hash(folder / name) != summary["artifacts"][name]:
            raise FlowError(f"Artifact {name} was altered")
    with (folder / "records.jsonl").open(encoding="utf-8") as stream:
        packets = [verify_packet(json.loads(line)).to_json() for line in stream]
    with (folder / "vectors.jsonl").open(encoding="utf-8") as stream:
        vectors = {row["version_id"]: dict(row["vector"]) for row in map(json.loads, stream)}
    scope = ReadScope(summary["project_id"], summary["workspace"], summary["revision"])
    index = KnowledgeIndex(packets, scope, vectors=vectors)
    if isinstance(index.embedder, HashedTfidf):
        legacy_artifact = (summary.get("schema_version") in LEGACY_MANIFEST_SCHEMA_VERSIONS
                           and "vector_query_state" not in summary)
        state = summary.get("vector_query_state")
        try:
            if legacy_artifact:
                # Legacy artifacts can rebuild only query statistics from canonical records.
                index.embedder.fit_query_weights(index.texts)
            elif state is None:
                # The key is part of the current manifest schema, so null is not legacy.
                raise ValueError("Missing stored hashed TF-IDF query state")
            else:
                index.embedder.restore_query_state(state)
        except (TypeError, ValueError) as exc:
            raise FlowError("Stored vector query weighting state is invalid") from exc
    fingerprint = index.fingerprint()
    valid_legacy_fingerprint = (
        isinstance(index.embedder, HashedTfidf) and legacy_artifact
        and index.legacy_fingerprint() == summary["index_fingerprint"]
    )
    if fingerprint != summary["index_fingerprint"] and not valid_legacy_fingerprint:
        raise FlowError("Index does not match the stored fingerprint")
    return summary, index


class Knowledge:
    """A reloaded artifact plus live, scope-checked access to its source."""

    def __init__(self, run_id, *, runs=RUNS):
        self.summary, self.index = load(run_id, runs=runs)
        manifest = {"project_id": self.summary["project_id"], "source_roots": self.summary["source_roots"]}
        grant = read_grant(manifest, run_id=run_id, workspace=self.summary["workspace"],
                           revision=self.summary["revision"])
        self.reader = ProjectReader(self.summary["root"], grant)

    def _evidence(self, hit):
        packet = self.index.packets[hit["version_id"]]
        source = packet["source"]
        out = {"kind": packet["kind"], "anchor": packet["anchor"], "score": round(hit["score"], 6),
               "routes": hit["routes"], "coverage": hit["coverage"], "version_id": hit["version_id"],
               "revision": packet["revision"], "source": source}
        payload = packet["payload"]
        if payload.get("pseudocode"):
            out["pseudocode"] = ["  " * d + text for d, text, _ in payload["pseudocode"][:12]]
        if source:
            limit = MAX_TEXT_BYTES if payload.get("conversion") not in {METADATA} else 0
            raw, _, _ = self.reader.read(source["path"], limit=limit, expected_sha256=source["content_sha256"])
            if raw is not None and source["start_line"]:
                lines = source_lines(raw.decode("utf-8").removeprefix("\ufeff"))
                out["excerpt"] = lines[source["start_line"] - 1:source["end_line"]][:12]
        return out

    def query(self, question, *, limit=8, routes=None):
        """Return an evidence packet; UNKNOWN when the evidence is too weak."""
        found = self.index.search(question, routes=routes)
        fresh, stale = [], []
        for hit in found["hits"]:
            if len(fresh) == limit:
                break
            try:
                fresh.append({**self._evidence(hit), "exact": hit["exact"]})
            except ReadRefused as exc:
                stale.append({"anchor": self.index.packets[hit["version_id"]]["anchor"], "reason": exc.reason})
        enough = sufficient(fresh)
        return {"question": question, "status": "EVIDENCE_FOUND" if enough else "UNKNOWN",
                "reason": None if enough else "INSUFFICIENT_EVIDENCE", "absent_terms": found["absent_terms"],
                "hits": fresh, "dropped_stale": stale, "model_calls": 0}


def evaluate(knowledge, cases, *, limit=8):
    """Score fixed questions whose expected paths were written down beforehand."""
    rows, routes = [], ("exact", "lexical", "vector", "graph", "hierarchy")

    def rank(result, expected):
        return next((n for n, h in enumerate(result["hits"], 1)
                     if h["source"] and h["source"]["path"] in expected), None)

    for case in cases:
        expected = case["expected_paths"]
        fused = knowledge.query(case["question"], limit=limit)
        row = {"question": case["question"], "expected_paths": expected, "status": fused["status"]}
        if expected:
            row["rank"] = rank(fused, expected)
            row["route_ranks"] = {r: rank(knowledge.query(case["question"], limit=limit, routes=[r]), expected)
                                  for r in routes}
        rows.append(row)
    known, unknown = [r for r in rows if r["expected_paths"]], [r for r in rows if not r["expected_paths"]]

    def score(ranks):
        return {"hit_at_1": sum(r == 1 for r in ranks), f"hit_at_{limit}": sum(r is not None for r in ranks),
                "mrr": round(sum(1 / r for r in ranks if r) / len(ranks), 4) if ranks else None}

    return {"answerable": len(known), "unanswerable": len(unknown),
            "fused": score([r["rank"] for r in known]),
            "by_route": {n: score([r["route_ranks"][n] for r in known]) for n in routes},
            "answerable_reported_unknown": sum(r["status"] == "UNKNOWN" for r in known),
            "unanswerable_reported_unknown": sum(r["status"] == "UNKNOWN" for r in unknown), "cases": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("ingest", "coverage", "query", "evaluate"):
        sub = commands.add_parser(name)
        sub.add_argument("--run-id", required=True)
        if name == "ingest":
            sub.add_argument("--manifest", required=True)
            sub.add_argument("--root", required=True)
        elif name == "coverage":
            sub.add_argument("--folder", default=".")
        elif name == "query":
            sub.add_argument("question")
            sub.add_argument("--limit", type=int, default=8)
        else:
            sub.add_argument("--questions", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "ingest":
            result = ingest(load_manifest(args.manifest), args.root, run_id=args.run_id)
        elif args.command == "coverage":
            load(args.run_id)
            stored = _run_folder(args.run_id, RUNS) / "knowledge" / "coverage.json"
            result = json.loads(stored.read_text(encoding="utf-8")).get(args.folder)
            if result is None:
                raise FlowError("Folder is not part of this run")
        elif args.command == "query":
            result = Knowledge(args.run_id).query(args.question, limit=args.limit)
        else:
            cases = json.loads(Path(args.questions).read_text(encoding="utf-8"))
            result = evaluate(Knowledge(args.run_id), cases)
    except (FlowError, ScopeError, JournalError, ReadRefused, ValueError, OSError) as exc:
        print(json.dumps({"status": "REFUSED", "error": type(exc).__name__, "detail": str(exc)}), file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
