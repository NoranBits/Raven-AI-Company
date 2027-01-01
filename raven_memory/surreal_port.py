"""G2 memory port over one SurrealDB canonical store.

Uses the identity, scope and verification helpers in raven_core.records. Each commit is one
SurrealQL transaction: request replay is checked first, then the head is compared with
expected_version inside the transaction, and the version, head, edges and outbox are written
together. Client-side transport failures can leave commit outcome unknown, so retries use the
original request ID. Sync client; one connection per port.
"""
from __future__ import annotations

import json
import os
from typing import Any

from surrealdb import Surreal
from surrealdb.errors import (
    AlreadyExistsError, QueryError, ThrownError, parse_query_error, parse_rpc_error,
)

from raven_core.records import ReadScope, digest, verify_packet

SCHEMA_VERSION = 2

# Migrations are applied in order, each atomically with its meta:schema version. Add later versions here.
MIGRATIONS = {
    1: """
DEFINE TABLE IF NOT EXISTS record_version SCHEMALESS;
DEFINE TABLE IF NOT EXISTS record_head SCHEMALESS;
DEFINE TABLE IF NOT EXISTS request SCHEMALESS;
DEFINE TABLE IF NOT EXISTS outbox SCHEMALESS;
DEFINE TABLE IF NOT EXISTS edge SCHEMALESS;
DEFINE INDEX IF NOT EXISTS version_anchor ON record_version FIELDS project, workspace, revision, anchor;
DEFINE INDEX IF NOT EXISTS head_anchor ON record_head FIELDS project, workspace, revision, anchor;
""",
    2: """
DEFINE TABLE IF NOT EXISTS write_queue SCHEMALESS;
DEFINE INDEX IF NOT EXISTS queue_state ON write_queue FIELDS state, seq;
""",
}

COMMIT_SQL = """
BEGIN TRANSACTION;
LET $cur = (SELECT VALUE version_id FROM type::record('record_head', $hk))[0];
IF ($cur ?? '') != $expected { THROW 'STALE_EXPECTED_VERSION'; };
CREATE type::record('request', $rid) CONTENT { version_id: $vid };
CREATE type::record('record_version', $vid) CONTENT { version_id: $vid, logical_id: $lid, project: $proj, workspace: $ws, revision: $rev, anchor: $anchor, status: $status, canonical: $canon };
UPSERT type::record('record_head', $hk) CONTENT { version_id: $vid, logical_id: $lid, project: $proj, workspace: $ws, revision: $rev, anchor: $anchor };
FOR $e IN $edges { CREATE edge CONTENT $e; };
CREATE outbox CONTENT { request_id: $rid, version_id: $vid, state: 'PENDING' };
COMMIT TRANSACTION;
"""


class MemoryConflict(Exception):
    """Stale, duplicate or concurrent write; nothing was published."""


class StaleVersion(MemoryConflict):
    pass


class RequestReused(MemoryConflict):
    """request_id was already used for different content."""


class Denied(Exception):
    """Scope mismatch on write or read; no data is returned or changed."""


class CommitFailed(Exception):
    """Commit was not confirmed; inspect the specific subclass before retrying."""


class CommitRejected(CommitFailed):
    """The server returned a definite rejection and no matching receipt exists."""


class CommitOutcomeUnknown(CommitFailed):
    """The write may have committed; reconcile or retry only with the same request_id."""


class MigrationError(Exception):
    """Database schema is newer than this code, or a migration failed; the store is not opened."""


def _head_key(logical_id: str, revision: str, workspace: str) -> str:
    return digest(["raven.head.v1", logical_id, revision, workspace])


class SurrealMemoryPort:
    def __init__(self, url: str, namespace: str, database: str, user: str, password: str):
        self.db = Surreal(url)
        self.db.connect()
        self.db.signin({"username": user, "password": password})
        self.db.use(namespace, database)
        self.db.query("DEFINE TABLE IF NOT EXISTS meta SCHEMALESS;").execute()
        self._migrate()

    def _migrate(self) -> None:
        """Apply missing migrations atomically; refuse a store written by a newer schema."""
        rows = self._rows("SELECT VALUE version FROM meta:schema")
        current = rows[0] if rows else 0
        if current > SCHEMA_VERSION:
            raise MigrationError(f"store schema {current} is newer than supported {SCHEMA_VERSION}")
        for version in range(current + 1, SCHEMA_VERSION + 1):
            try:
                self._run_tx("BEGIN TRANSACTION;\n" + MIGRATIONS[version]
                             + f"\nUPSERT meta:schema CONTENT {{ version: {version} }};\nCOMMIT TRANSACTION;", {})
            except Exception as exc:
                raise MigrationError(f"migration {version} failed; store not opened") from exc

    def schema_version(self) -> int:
        rows = self._rows("SELECT VALUE version FROM meta:schema")
        return rows[0] if rows else 0

    def close(self) -> None:
        self.db.close()

    def _rows(self, sql: str, vars: dict[str, Any] | None = None) -> list[Any]:
        return self.db.query(sql, vars or {}).execute()[-1]

    def _run_tx(self, sql: str, vars: dict[str, Any]) -> None:
        """Run a transaction and raise its root cause, not the SDK's generic 'failed transaction' text."""
        raw = self.db.query_raw(sql, vars)
        if raw.get("error") is not None:
            raise parse_rpc_error(raw["error"])
        statements = raw.get("result") or []
        failures = [parse_query_error(s) for s in statements
                    if isinstance(s, dict) and s.get("status") == "ERR"]
        if failures:
            cause = next((f for f in failures if "not executed due to a failed transaction" not in str(f)),
                         failures[0])
            raise cause

    def _transaction_sql(self) -> str:
        """Override only in tests, to inject a fault inside the same transaction."""
        return COMMIT_SQL

    def _request(self, request_id: str) -> dict[str, Any] | None:
        rows = self._rows("SELECT * FROM type::record('request', $rid)", {"rid": request_id})
        return rows[0] if rows else None

    def request_receipt(self, request_id: str) -> dict[str, Any] | None:
        """Stored receipt for an earlier request_id, or None; used by idempotent operations."""
        return self._request(request_id)

    def transaction(self, sql: str, vars: dict[str, Any]) -> None:
        """Run one SurrealQL transaction on this store, raising its root cause; used by operations."""
        self._run_tx(sql, vars)

    def commit(self, packet: dict[str, Any], expected_version: str | None = None,
               request_id: str | None = None, scope: ReadScope | None = None) -> dict[str, Any]:
        """Verify, then CAS-advance the head and publish atomically; replays return the stored receipt."""
        if not request_id:
            raise ValueError("request_id is required")
        p = verify_packet(packet).to_json()
        if scope is not None and (p["project"], p["workspace"], p["revision"]) != (
                scope.project, scope.workspace, scope.revision):
            raise Denied("write outside authorized scope")
        receipt = {"request_id": request_id, "logical_id": p["logical_id"], "version_id": p["version_id"]}

        try:
            known = self._request(request_id)
        except Exception as exc:
            raise CommitOutcomeUnknown(
                "request status could not be read; retry only with the same request_id"
            ) from exc
        if known is not None:
            if known["version_id"] != p["version_id"]:
                raise RequestReused("request_id was reused with different content")
            return {**receipt, "replayed": True}

        edges = [{**e, "logical_id": p["logical_id"], "version_id": p["version_id"]}
                 for e in p["relations"]]
        vars = {
            "hk": _head_key(p["logical_id"], p["revision"], p["workspace"]),
            "expected": expected_version or "",
            "rid": request_id, "vid": p["version_id"],
            "canon": verify_packet(packet).canonical_json,
            "anchor": p["anchor"], "status": p["status"],
            "edges": edges, "lid": p["logical_id"], "proj": p["project"],
            "ws": p["workspace"], "rev": p["revision"],
        }
        try:
            self._run_tx(self._transaction_sql(), vars)
        except (ThrownError, QueryError, AlreadyExistsError) as exc:
            # Structured classification: only our own THROW text and engine-typed errors are recognized.
            if isinstance(exc, ThrownError) and "STALE_EXPECTED_VERSION" in str(exc):
                raise StaleVersion("expected_version does not match the current head") from exc
            known, readable = self._receipt_after_error(request_id, p["version_id"])
            if known is not None:
                return {**receipt, "replayed": True}
            if isinstance(exc, AlreadyExistsError):
                if not readable:
                    raise CommitOutcomeUnknown(
                        "duplicate response could not be reconciled; retry only with the same request_id"
                    ) from exc
                raise MemoryConflict("version already exists") from exc
            if isinstance(exc, QueryError) and exc.is_transaction_conflict:
                raise MemoryConflict("transaction conflict; nothing published") from exc
            if not readable:
                raise CommitOutcomeUnknown(
                    f"engine error could not be reconciled; retry only with the same request_id: {type(exc).__name__}"
                ) from exc
            raise CommitRejected(f"server rejected commit: {type(exc).__name__}") from exc
        except Exception as exc:
            known, _ = self._receipt_after_error(request_id, p["version_id"])
            if known is not None:
                return {**receipt, "replayed": True}
            raise CommitOutcomeUnknown(
                f"client error left commit outcome unknown; retry only with the same request_id: {type(exc).__name__}"
            ) from exc
        return {**receipt, "replayed": False}

    def _receipt_after_error(self, request_id: str, version_id: str) -> tuple[dict[str, Any] | None, bool]:
        """Return the authoritative same-ID receipt and whether its lookup succeeded."""
        try:
            known = self._request(request_id)
        except Exception:
            return None, False
        if known is not None and known.get("version_id") != version_id:
            raise RequestReused("request_id was reused with different content")
        return known, True

    def get_version(self, scope: ReadScope, version_id: str, *, include_history: bool = False) -> dict[str, Any] | str:
        """Return an exact-scope version; historical revisions require explicit opt-in.

        `include_history` permits an older revision only within the same project/workspace.
        It does not broaden project or workspace access.
        """
        rows = self._rows("SELECT * FROM type::record('record_version', $vid)", {"vid": version_id})
        if not rows:
            return "MISSING"
        packet = json.loads(rows[0]["canonical"])
        if (packet["project"], packet["workspace"], packet["revision"]) != (
                scope.project, scope.workspace, scope.revision) and not (
                include_history and (packet["project"], packet["workspace"]) ==
                (scope.project, scope.workspace)):
            return "DENIED"
        verify_packet(packet)
        return packet

    def head_version(self, logical_id: str, revision: str, workspace: str) -> str | None:
        rows = self._rows("SELECT VALUE version_id FROM type::record('record_head', $hk)",
                          {"hk": _head_key(logical_id, revision, workspace)})
        return rows[0] if rows else None

    def current_records(self, scope: ReadScope, *, limit: int = 1000) -> list[dict[str, Any]]:
        """Read verified current heads for one exact scope; refuse rather than silently truncate."""
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("limit must be an integer from 1 through 10000")
        ids = self._rows(
            "SELECT VALUE version_id FROM record_head WHERE project = $p AND workspace = $w "
            "AND revision = $r ORDER BY version_id LIMIT $n",
            {"p": scope.project, "w": scope.workspace, "r": scope.revision, "n": limit + 1},
        )
        if len(ids) > limit:
            raise ValueError(f"Scoped memory contains more than the requested limit ({limit})")
        rows = []
        for version_id in ids:
            packet = self.get_version(scope, version_id)
            if isinstance(packet, dict) and scope.permits(packet):
                rows.append(packet)
        return rows

    def search_exact(self, scope: ReadScope, anchor: str, include_history: bool = False) -> list[dict[str, Any]]:
        """Exact lookup by anchor. Default returns only current heads; history needs include_history=True."""
        where = "project = $p AND workspace = $w AND revision = $r AND anchor = $a"
        params = {"p": scope.project, "w": scope.workspace, "r": scope.revision, "a": anchor}
        if include_history:
            ids = self._rows(f"SELECT VALUE version_id FROM record_version WHERE {where} "
                             "AND status NOT IN ['STALE', 'EXCLUDED'] ORDER BY version_id", params)
        else:
            ids = self._rows(f"SELECT VALUE version_id FROM record_head WHERE {where} ORDER BY version_id", params)
        out = []
        for vid in ids:
            got = self.get_version(scope, vid)
            if isinstance(got, dict) and scope.permits(got):
                out.append(got)
        return out

    def search_lexical(self, scope: ReadScope, term: str, include_history: bool = False) -> list[dict[str, Any]]:
        """Substring match over canonical record text, scoped to heads unless history is explicit."""
        if not isinstance(term, str) or not term:
            raise ValueError("term must be a non-empty string")
        where = "project = $p AND workspace = $w AND revision = $r"
        params = {"p": scope.project, "w": scope.workspace, "r": scope.revision, "t": term}
        if include_history:
            ids = self._rows(f"SELECT VALUE version_id FROM record_version WHERE {where} "
                             "AND status NOT IN ['STALE', 'EXCLUDED'] AND string::contains(canonical, $t) "
                             "ORDER BY version_id", params)
        else:
            heads = self._rows(f"SELECT VALUE version_id FROM record_head WHERE {where}", params)
            ids = self._rows(f"SELECT VALUE version_id FROM record_version WHERE {where} "
                             "AND version_id IN $heads AND string::contains(canonical, $t) ORDER BY version_id",
                             {**params, "heads": heads}) if heads else []
        out = []
        for version_id in ids:
            packet = self.get_version(scope, version_id)
            if isinstance(packet, dict) and scope.permits(packet):
                out.append(packet)
        return out


def citation(packet: dict[str, Any]) -> dict[str, Any]:
    """Provenance for a retrieved record: immutable version, revision, exact source span and content hash."""
    source = packet.get("source") or {}
    return {
        "version_id": packet["version_id"],
        "logical_id": packet["logical_id"],
        "revision": packet["revision"],
        "status": packet["status"],
        "path": source.get("path"),
        "symbol": source.get("symbol"),
        "start_line": source.get("start_line"),
        "end_line": source.get("end_line"),
        "content_sha256": source.get("content_sha256"),
    }


def connect_from_env() -> SurrealMemoryPort:
    """Read connection settings from the environment; the password is never logged or stored in code."""
    return SurrealMemoryPort(
        url=os.environ["RAVEN_SURREAL_URL"],
        namespace=os.environ.get("RAVEN_SURREAL_NS", "raven_g2"),
        database=os.environ.get("RAVEN_SURREAL_DB", "g2_probe"),
        user=os.environ["RAVEN_SURREAL_USER"],
        password=os.environ["RAVEN_SURREAL_PASS"],
    )


if __name__ == "__main__":
    # `write` commits fixtures in one process; `read` verifies them from a new process after a server restart.
    import json
    import sys

    from raven_core.records import ReadScope
    from raven_memory.fixtures import PROJECT, REVISION, WORKSPACE, lesson, symbol

    scope = ReadScope(PROJECT, WORKSPACE, REVISION)
    port = connect_from_env()
    try:
        if sys.argv[1] == "write":
            v1 = symbol()
            r1 = port.commit(v1, request_id="reopen-1")
            v2 = symbol({"returns": False})
            r2 = port.commit(v2, expected_version=r1["version_id"], request_id="reopen-2")
            lp = lesson(relations=[{"type": "CALLS", "target_logical_id": v1["logical_id"], "status": "OBSERVED"}])
            rl = port.commit(lp, request_id="reopen-3")
            print(json.dumps({"v1": r1["version_id"], "v2": r2["version_id"], "lesson": rl["version_id"],
                              "head": port.head_version(v1["logical_id"], REVISION, WORKSPACE)}))
        else:
            ids = json.load(open(sys.argv[2], encoding="utf-8-sig"))
            got = [port.get_version(scope, ids[k]) for k in ("v1", "v2", "lesson")]
            hits = port.search_exact(scope, "check")
            print(json.dumps({"versions_ok": all(isinstance(g, dict) for g in got),
                              "v1_is_old_head": got[0] == symbol() if isinstance(got[0], dict) else False,
                              "head": port.head_version(symbol()["logical_id"], REVISION, WORKSPACE),
                              "head_expected": ids["v2"],
                              "lesson_evidence": got[2]["evidence"] if isinstance(got[2], dict) else None,
                              "exact_hits": [h["version_id"] for h in hits],
                              "history_hits": sorted(h["version_id"] for h in port.search_exact(scope, "check", include_history=True))}))
    finally:
        port.close()
