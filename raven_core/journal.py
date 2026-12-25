"""Append-only local evidence journal for the period before the Memory Engine exists.

Provisional evidence only, never a second canonical store. Entries carry a
sequence and hash chain so a later verified cutover can freeze, check and import
them idempotently. See Architecture/Generation-State-and-Handoff.md.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from .records import digest, encode, required

GENESIS = "0" * 64


class JournalError(RuntimeError):
    """The journal is locked, altered or not usable for this run."""


@contextmanager
def _exclusive(path):
    # Byte-range locks are released by the OS when a process dies, so a crash
    # cannot leave a stale lock behind.
    handle = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise JournalError("Journal is in use by another process") from exc
        try:
            yield
        finally:
            if os.name == "nt":
                os.lseek(handle, 0, os.SEEK_SET)
                msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)
    finally:
        os.close(handle)


class Journal:
    def __init__(self, path, *, project, run_id):
        self.path = Path(path)
        self.project = required(project, "project")
        self.run_id = required(run_id, "run_id")
        if self.path.is_symlink():
            raise JournalError("Symlink journal not allowed")

    def _load(self):
        """Return verified entries and the byte length of the complete prefix."""
        if not self.path.exists():
            return [], 0
        raw = self.path.read_bytes()
        complete = raw.rfind(b"\n") + 1
        entries, previous = [], GENESIS
        for number, line in enumerate(raw[:complete].splitlines(), 1):
            try:
                entry = json.loads(line)
                claimed = entry.pop("entry_hash")
            except (ValueError, KeyError, AttributeError, TypeError) as exc:
                raise JournalError(f"Unreadable journal entry {number}") from exc
            if (entry.get("sequence"), entry.get("previous_hash")) != (number, previous) or digest(entry) != claimed:
                raise JournalError(f"Journal chain broken at entry {number}")
            if (entry.get("project"), entry.get("run_id")) != (self.project, self.run_id):
                raise JournalError("Journal belongs to a different project or run")
            entries.append({**entry, "entry_hash": claimed})
            previous = claimed
        return entries, complete

    def entries(self):
        return self._load()[0]

    def head(self):
        entries = self.entries()
        last = entries[-1] if entries else {"sequence": 0, "entry_hash": GENESIS}
        return {"sequence": last["sequence"], "entry_hash": last["entry_hash"]}

    @contextmanager
    def session(self):
        """Hold the lock across read-decide-append so two writers cannot interleave."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with _exclusive(self.path.with_suffix(self.path.suffix + ".lock")):
            yield _Writer(self)

    def append(self, action, status, **fields):
        with self.session() as writer:
            return writer.append(action, status, **fields)


class _Writer:
    def __init__(self, journal):
        self.journal = journal
        self.entries, self._complete = journal._load()

    def append(self, action, status, **fields):
        reserved = {"sequence", "previous_hash", "entry_hash", "project", "run_id", "at_utc"} & set(fields)
        if reserved:
            raise ValueError(f"Reserved journal fields: {sorted(reserved)}")
        path = self.journal.path
        torn = (path.stat().st_size if path.exists() else 0) - self._complete
        entry = {"schema_version": 1, "sequence": len(self.entries) + 1,
                 "previous_hash": self.entries[-1]["entry_hash"] if self.entries else GENESIS,
                 "project": self.journal.project, "run_id": self.journal.run_id,
                 "at_utc": datetime.now(timezone.utc).isoformat(),
                 "action": required(action, "action"), "status": required(status, "status"), **fields}
        if torn:
            # A fragment without its newline was never an accepted entry.
            entry["recovered_torn_bytes"] = torn
        entry["entry_hash"] = digest(entry)
        with path.open("r+b" if path.exists() else "xb") as stream:
            stream.seek(self._complete)
            stream.truncate()
            stream.write(encode(entry).encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            self._complete = stream.tell()
        self.entries.append(entry)
        return entry
