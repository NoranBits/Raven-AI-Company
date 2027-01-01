"""Read-only inventory of one explicitly authorized project root.

Every discovered item ends up in the result: ready for conversion, metadata
only, excluded or unreadable, each with a reason. Nothing in the project runs.
"""
from __future__ import annotations

from fnmatch import fnmatchcase
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from raven_core.capabilities import CapabilityGrant
from raven_core.records import digest, path_validate, required

DEVICE = "local-host"
MAX_TEXT_BYTES = 1024 * 1024
MAX_COUNTED = 500_000
READY, METADATA, EXCLUDED, UNREADABLE = "READY", "METADATA_ONLY", "EXCLUDED", "UNREADABLE"
MANIFEST_FIELDS = {"schema_version", "project_id", "raven_module_path", "source_roots", "ignore",
                   "technology", "adapter_hints", "memory_backend", "capabilities", "budget", "activation"}
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)

SECRET_NAMES = (".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "*.jks", "*.keystore", "*.kdbx",
                "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".npmrc", ".pypirc", ".netrc", "_netrc",
                ".git-credentials", "credentials", "credentials.json", "secrets.*", "service-account*.json")
SECRET_NAME_EXAMPLES = (".example", ".sample", ".template", ".dist")
SECRET_CONTENT = re.compile(
    rb"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36,}\b"
    rb"|\bgithub_pat_[A-Za-z0-9_]{50,}\b|\bxox[abprs]-[A-Za-z0-9-]{20,}\b|\bsk-ant-[A-Za-z0-9_-]{30,}\b"
    rb"|\bAIza[0-9A-Za-z_-]{35}\b|\bglpat-[A-Za-z0-9_-]{20,}\b")


class ScopeError(ValueError):
    """The manifest does not describe an explicit, usable scope."""


class ReadRefused(RuntimeError):
    """A single item cannot be read safely; `reason` is recorded as coverage."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def load_manifest(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_manifest(value)


def validate_manifest(value):
    if not isinstance(value, dict) or set(value) != MANIFEST_FIELDS:
        raise ScopeError("Manifest fields must match Architecture/Project-Entrypoint-Template.md")
    if value["schema_version"] != 1 or value["activation"] != "OWNER_REQUEST_ONLY":
        raise ScopeError("Unsupported manifest version or activation mode")
    if value["memory_backend"] != "surrealdb":
        raise ScopeError("The canonical memory backend cannot be replaced by a manifest")
    required(value["project_id"], "project_id")
    for name in ("source_roots", "ignore", "adapter_hints", "capabilities"):
        if not isinstance(value[name], list) or any(not isinstance(x, str) or not x for x in value[name]):
            raise ScopeError(f"{name} must be a list of non-empty strings")
    if not value["source_roots"]:
        raise ScopeError("Empty source_roots means scope is missing, not unlimited access")
    for root in value["source_roots"]:
        path_validate(root)
    if "read_source" not in value["capabilities"]:
        raise ScopeError("Manifest does not grant the read_source capability")
    return value


def read_grant(manifest, *, run_id, workspace, revision):
    return CapabilityGrant(f"{run_id}:ingest", manifest["project_id"], workspace, revision,
                           "deterministic-worker", None, devices=(DEVICE,),
                           read_paths=tuple(manifest["source_roots"]))


class ProjectReader:
    """Reads regular, singly linked files under the root, and only as granted.

    BOUNDARY: checks happen before and after opening. This detects links and
    swaps, but is not an OS sandbox against a hostile concurrent writer.
    """

    def __init__(self, root, grant):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise ScopeError("Project root must be an existing directory")
        self.grant = grant

    def read(self, path, *, limit=None, expected_sha256=None):
        """Return (bytes or None when over `limit`, sha256, size)."""
        if not self.grant.allows(device=DEVICE, operation="read", target=path):
            raise ReadRefused("OUTSIDE_GRANT")
        target = self.root.joinpath(*path.split("/"))
        try:
            before = os.lstat(target)
            if not stat.S_ISREG(before.st_mode) or getattr(before, "st_file_attributes", 0) & REPARSE:
                raise ReadRefused("LINK_OR_SPECIAL_FILE")
            if target.resolve(strict=True) != target:
                raise ReadRefused("LINKED_PARENT")
            with target.open("rb") as stream:
                opened = os.fstat(stream.fileno())
                if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
                    raise ReadRefused("CHANGED_DURING_READ")
                if opened.st_nlink != 1:
                    raise ReadRefused("HARD_LINKED")
                hasher, size, parts = sha256(), 0, []
                while block := stream.read(1024 * 1024):
                    hasher.update(block)
                    size += len(block)
                    if limit is None or size <= limit:
                        parts.append(block)
        except OSError as exc:
            raise ReadRefused(f"OS_ERROR_{type(exc).__name__}") from exc
        found = hasher.hexdigest()
        if expected_sha256 is not None and found != expected_sha256:
            raise ReadRefused("CHANGED_DURING_INGEST")
        return (b"".join(parts) if limit is None or size <= limit else None), found, size


def _git(root, *args):
    # BOUNDARY: only plumbing that reads the index; `git status` could run the
    # project's configured filters or file-system monitor.
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    try:
        done = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                              capture_output=True, timeout=60, env=env, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def _git_facts(root):
    if not (root / ".git").exists():
        return {"state": "NOT_GIT", "head": None, "tracked": None, "ignored": set(), "gitlinks": set()}
    head, listed = _git(root, "rev-parse", "HEAD"), _git(root, "ls-files", "-s", "-z")
    ignored = _git(root, "ls-files", "-o", "-i", "--exclude-standard", "--directory", "-z")
    if head is None or listed is None or ignored is None:
        return {"state": "UNKNOWN_GIT_ERROR", "head": None, "tracked": None, "ignored": set(), "gitlinks": set()}
    tracked, gitlinks = set(), set()
    for row in listed.decode("utf-8", "surrogateescape").split("\0"):
        if row:
            meta, _, path = row.partition("\t")
            (gitlinks if meta.startswith("160000") else tracked).add(path)
    return {"state": "GIT", "head": head.decode().strip(), "tracked": tracked, "gitlinks": gitlinks,
            "ignored": {x.rstrip("/") for x in ignored.decode("utf-8", "surrogateescape").split("\0") if x}}


def _ignored_by_manifest(path, patterns):
    name = path.rsplit("/", 1)[-1]
    for pattern in patterns:
        pattern = pattern.rstrip("/")
        if "/" in pattern:
            if path == pattern or path.startswith(pattern + "/") or fnmatchcase(path, pattern):
                return True
        elif fnmatchcase(name, pattern):
            return True
    return False


def _secret_name(name):
    low = name.lower()
    return not low.endswith(SECRET_NAME_EXAMPLES) and any(fnmatchcase(low, p) for p in SECRET_NAMES)


def _count_files(folder):
    """Bounded count so an excluded folder still reports how much it hides."""
    total = 0
    for _, dirs, files in os.walk(folder, followlinks=False):
        dirs[:] = [d for d in dirs if not _is_link(Path(_) / d)]
        total += len(files)
        if total > MAX_COUNTED:
            return None
    return total


def _is_link(path):
    try:
        meta = os.lstat(path)
    except OSError:
        return True
    return stat.S_ISLNK(meta.st_mode) or bool(getattr(meta, "st_file_attributes", 0) & REPARSE)


def _within(path, roots):
    return any(r == "." or path == r or path.startswith(r + "/") for r in roots)


def _leads_to(path, roots):
    return any(r.startswith(path + "/") for r in roots)


def _classify(reader, path):
    raw, content_hash, size = reader.read(path, limit=MAX_TEXT_BYTES)
    item = {"path": path, "type": "FILE", "size": size, "sha256": content_hash}
    if raw is None:
        return {**item, "status": METADATA, "reason": "OVER_TEXT_LIMIT"}
    if SECRET_CONTENT.search(raw):
        # The hash is withheld too: it could confirm a guessed secret file.
        return {"path": path, "type": "FILE", "size": size, "sha256": None,
                "status": EXCLUDED, "reason": "SUSPECTED_SECRET_CONTENT"}
    if b"\0" in raw[:8192]:
        return {**item, "status": METADATA, "reason": "BINARY"}
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        return {**item, "status": METADATA, "reason": "NOT_UTF8"}
    return {**item, "status": READY, "reason": None}


def take_inventory(manifest, root, *, run_id, workspace="local"):
    """Walk the approved roots once and account for every file and folder."""
    validate_manifest(manifest)
    reader = ProjectReader(root, read_grant(manifest, run_id=run_id, workspace=workspace,
                                            revision="PENDING_INVENTORY"))
    git, roots = _git_facts(reader.root), manifest["source_roots"]
    items, folders = [], ["."]

    def exclude(path, reason, *, folder=None):
        entry = {"path": path, "type": "FOLDER" if folder else "FILE", "size": None, "sha256": None,
                 "status": EXCLUDED, "reason": reason}
        if folder:
            entry["contained_files"] = None if _is_link(folder) else _count_files(folder)
        items.append(entry)

    def visit(folder, prefix):
        try:
            entries = sorted(os.scandir(folder), key=lambda e: e.name)
        except OSError as exc:
            items.append({"path": prefix or ".", "type": "FOLDER", "size": None, "sha256": None,
                          "status": UNREADABLE, "reason": f"OS_ERROR_{type(exc).__name__}"})
            return
        for entry in entries:
            path = f"{prefix}/{entry.name}" if prefix else entry.name
            here = Path(entry.path)
            is_folder = entry.is_dir(follow_symlinks=False) or (_is_link(here) and here.is_dir())
            as_folder = here if is_folder else None
            try:
                path_validate(path)
                path.encode("utf-8")
            except ValueError:
                exclude(path.encode("utf-8", "backslashreplace").decode(), "NONCANONICAL_PATH", folder=as_folder)
                continue
            if not _within(path, roots) and not (is_folder and _leads_to(path, roots)):
                exclude(path, "OUTSIDE_SOURCE_ROOTS", folder=as_folder)
            elif _ignored_by_manifest(path, manifest["ignore"]) or entry.name == ".git":
                exclude(path, "MANIFEST_IGNORE" if entry.name != ".git" else "GIT_METADATA", folder=as_folder)
            elif _is_link(here):
                exclude(path, "LINK_NOT_FOLLOWED", folder=as_folder)
            elif path in git["ignored"]:
                exclude(path, "GIT_IGNORED", folder=as_folder)
            elif is_folder:
                if path in git["gitlinks"] or (here / ".git").exists():
                    exclude(path, "NESTED_REPOSITORY", folder=as_folder)
                else:
                    folders.append(path)
                    visit(here, path)
            elif _secret_name(entry.name):
                exclude(path, "SUSPECTED_SECRET_NAME")
            else:
                try:
                    items.append(_classify(reader, path))
                except ReadRefused as exc:
                    items.append({"path": path, "type": "FILE", "size": None, "sha256": None,
                                  "status": UNREADABLE, "reason": exc.reason})

    visit(reader.root, "")
    hidden = [i["path"] for i in items if i["type"] == "FOLDER"]
    seen = {i["path"] for i in items if i["type"] == "FILE"}
    missing = sorted(p for p in (git["tracked"] or ()) if p not in seen
                     and not any(p.startswith(h + "/") for h in hidden))
    tree = digest([[i["path"], i["type"], i["sha256"], i["status"], i["reason"]] for i in items])
    revision = f"git:{git['head']};tree:{tree}" if git["head"] else f"tree:{tree}"
    return {"schema_version": 1, "project_id": manifest["project_id"], "workspace": workspace,
            "revision": revision, "source_roots": roots,
            "git": {"state": git["state"], "head": git["head"],
                    "tracked_files": len(git["tracked"]) if git["tracked"] is not None else None,
                    "tracked_but_missing": missing},
            "folders": folders, "items": items}