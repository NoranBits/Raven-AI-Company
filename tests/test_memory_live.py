"""Live G2 tests against a real loopback SurrealDB server.

Skipped (reported as BLOCKED) unless RAVEN_SURREAL_URL, RAVEN_SURREAL_USER and RAVEN_SURREAL_PASS are set.
The in-memory double in test_records.py is not counted as live evidence.
"""
import os
import json
import threading
import unittest
import uuid

from raven_core.records import ReadScope
from raven_memory.fixtures import PROJECT, REVISION, WORKSPACE, lesson, symbol

try:
    from surrealdb.errors import ThrownError
    from raven_memory.surreal_port import (
        COMMIT_SQL, SCHEMA_VERSION, CommitFailed, CommitOutcomeUnknown, CommitRejected,
        Denied, MemoryConflict, MigrationError, RequestReused, StaleVersion, SurrealMemoryPort,
    )

    class FaultPort(SurrealMemoryPort):
        """Test-only: inserts one fixed statement before COMMIT, inside the same transaction."""

        def __init__(self, *args, fault, **kwargs):
            self._fault_stmt = fault
            super().__init__(*args, **kwargs)

        def _transaction_sql(self):
            return COMMIT_SQL.replace("COMMIT TRANSACTION;", self._fault_stmt + "\nCOMMIT TRANSACTION;")


    class LostAckProbePort(SurrealMemoryPort):
        """Offline logical store fake; models publish-before-ack-loss, not SurrealDB behavior."""

        def __init__(self, store=None, failure=None):
            self.store = store if store is not None else {"receipts": {}, "versions": {}, "outbox": [],
                                                          "transaction_ids": []}
            self.failure = failure

        def _request(self, request_id):
            return self.store["receipts"].get(request_id)

        def _transaction_sql(self):
            return COMMIT_SQL

        def _run_tx(self, sql, vars):
            if self.failure == "before_publish":
                raise ConnectionError("injected transport failure before publish")
            if self.failure == "rejected":
                raise ThrownError("THROWN", "injected server-side rejection")
            self.store["receipts"][vars["rid"]] = {"version_id": vars["vid"]}
            self.store["versions"][vars["vid"]] = vars["canon"]
            self.store["outbox"].append({"request_id": vars["rid"], "version_id": vars["vid"]})
            self.store["transaction_ids"].append(vars["rid"])
            if self.failure == "after_publish":
                raise ConnectionError("injected lost acknowledgement after publish")


    class CommitOutcomeTests(unittest.TestCase):
        def test_lost_ack_reconciles_receipt_and_same_id_retry_never_duplicates(self):
            packet = symbol()
            store = {"receipts": {}, "versions": {}, "outbox": [], "transaction_ids": []}
            first_connection = LostAckProbePort(store, failure="after_publish")

            result = first_connection.commit(packet, request_id="lost-ack-request")
            self.assertTrue(result["replayed"])

            reopened = LostAckProbePort(store)
            replay = reopened.commit(packet, request_id="lost-ack-request")
            self.assertTrue(replay["replayed"])
            self.assertEqual(len(store["versions"]), 1)
            self.assertEqual(len(store["receipts"]), 1)
            self.assertEqual(len(store["outbox"]), 1)
            self.assertEqual(store["transaction_ids"], ["lost-ack-request"])

            uncertain_store = {"receipts": {}, "versions": {}, "outbox": [], "transaction_ids": []}
            before_publish = LostAckProbePort(uncertain_store, failure="before_publish")
            with self.assertRaises(CommitOutcomeUnknown):
                before_publish.commit(packet, request_id="same-id-retry")
            retry = LostAckProbePort(uncertain_store)
            accepted = retry.commit(packet, request_id="same-id-retry")
            self.assertFalse(accepted["replayed"])
            self.assertEqual(uncertain_store["transaction_ids"], ["same-id-retry"])

            rejected_store = {"receipts": {}, "versions": {}, "outbox": [], "transaction_ids": []}
            rejected = LostAckProbePort(rejected_store, failure="rejected")
            with self.assertRaises(CommitRejected):
                rejected.commit(packet, request_id="rejected-request")
            self.assertEqual(rejected_store["transaction_ids"], [])

except ImportError:  # the SDK is absent in this interpreter; the class below is then skipped
    SurrealMemoryPort = None

LIVE = SurrealMemoryPort is not None and all(
    os.environ.get(k) for k in ("RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
SCOPE = ReadScope(PROJECT, WORKSPACE, REVISION)


class VersionScopeTests(unittest.TestCase):
    def test_exact_revision_and_explicit_history_scope(self):
        if SurrealMemoryPort is None:
            self.skipTest("SDK import unavailable")
        historical = symbol(revision="r0")
        port = SurrealMemoryPort.__new__(SurrealMemoryPort)
        port._rows = lambda sql, vars: [{"canonical": json.dumps(historical)}]
        self.assertEqual(port.get_version(SCOPE, historical["version_id"]), "DENIED")
        self.assertEqual(port.get_version(SCOPE, historical["version_id"], include_history=True), historical)
        wrong_workspace = ReadScope(PROJECT, "other", REVISION)
        self.assertEqual(port.get_version(wrong_workspace, historical["version_id"], include_history=True), "DENIED")


@unittest.skipUnless(LIVE, "BLOCKED: set RAVEN_SURREAL_URL/USER/PASS for a running loopback server")
class LiveMemoryPortTests(unittest.TestCase):
    def setUp(self):
        # A fresh database per test keeps fixtures disposable and isolated.
        self.db_name = "t_" + uuid.uuid4().hex[:12]
        self.port = SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                                      os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])

    def tearDown(self):
        self.port.db.query(f"REMOVE DATABASE {self.db_name}").execute()
        self.port.close()

    def count(self, table, where="true", vars=None):
        rows = self.port.db.query(f"SELECT count() AS n FROM {table} WHERE {where} GROUP ALL", vars or {}).execute()[-1]
        return rows[0]["n"] if rows else 0

    def test_write_readback_and_head(self):
        p = symbol()
        r = self.port.commit(p, request_id="req-1")
        self.assertEqual(self.port.get_version(SCOPE, r["version_id"]), p)
        self.assertEqual(self.port.head_version(p["logical_id"], REVISION, WORKSPACE), r["version_id"])

    def test_replay_is_idempotent_and_single_outbox_row(self):
        p = symbol()
        first = self.port.commit(p, request_id="req-1")
        again = self.port.commit(p, request_id="req-1")
        receipt_fields = ("request_id", "logical_id", "version_id")
        self.assertEqual({key: first[key] for key in receipt_fields},
                         {key: again[key] for key in receipt_fields})
        self.assertFalse(first["replayed"])
        self.assertTrue(again["replayed"])
        self.assertEqual(self.count("request", "meta::id(id) = 'req-1'"), 1)
        self.assertEqual(self.count("outbox", "request_id = 'req-1'"), 1)
        self.assertEqual(self.count("record_version"), 1)

    def test_request_id_cannot_carry_other_content(self):
        self.port.commit(symbol(), request_id="req-1")
        with self.assertRaises(RequestReused):
            self.port.commit(symbol({"returns": False}), request_id="req-1")

    def test_correct_expected_version_advances_head_and_keeps_history(self):
        first = self.port.commit(symbol(), request_id="req-1")
        other = symbol({"returns": False})
        second = self.port.commit(other, expected_version=first["version_id"], request_id="req-2")
        self.assertEqual(self.port.head_version(other["logical_id"], REVISION, WORKSPACE), second["version_id"])
        self.assertEqual(self.port.get_version(SCOPE, first["version_id"]), symbol())

    def test_stale_or_missing_expected_version_changes_nothing(self):
        first = self.port.commit(symbol(), request_id="req-1")
        other = symbol({"returns": False})
        for expected in ("not-current", None):
            with self.assertRaises(StaleVersion):
                self.port.commit(other, expected_version=expected, request_id=f"req-{expected}")
        self.assertEqual(self.port.head_version(other["logical_id"], REVISION, WORKSPACE), first["version_id"])
        self.assertEqual(self.count("record_version"), 1)
        self.assertEqual(self.count("outbox"), 1)

    def test_concurrent_writers_exactly_one_wins(self):
        first = self.port.commit(symbol(), request_id="req-0")
        barrier = threading.Barrier(2)
        results = []

        def writer(name):
            port = SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                                     os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])
            try:
                packet = symbol({"writer": name})
                barrier.wait()
                try:
                    port.commit(packet, expected_version=first["version_id"], request_id=name)
                    results.append(("ok", name))
                except MemoryConflict as exc:
                    results.append(("conflict", type(exc).__name__))
                except Exception as exc:  # recorded and asserted below, never swallowed
                    results.append(("unexpected", f"{type(exc).__name__}: {exc}"))
            finally:
                port.close()

        threads = [threading.Thread(target=writer, args=(n,)) for n in ("a", "b")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(r[0] for r in results), ["conflict", "ok"], results)
        self.assertEqual(self.count("outbox"), 2)
        self.assertEqual(self.count("record_version"), 2)

    def test_failure_after_outbox_rolls_back_everything(self):
        first = self.port.commit(symbol(), request_id="req-1")
        other = symbol({"returns": False})
        faulty = FaultPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                           os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"],
                           fault="THROW 'INJECTED_FAULT';")
        try:
            with self.assertRaises(CommitFailed):
                faulty.commit(other, expected_version=first["version_id"], request_id="req-2")
        finally:
            faulty.close()
        self.assertEqual(self.port.head_version(other["logical_id"], REVISION, WORKSPACE), first["version_id"])
        self.assertEqual(self.count("record_version", f"version_id = '{other['version_id']}'"), 0)
        self.assertEqual(self.count("outbox", "request_id = 'req-2'"), 0)
        self.assertEqual(self.count("request", "version_id = $v", {"v": other["version_id"]}), 0)
        self.assertEqual(self.count("edge"), 0)

    def test_unrecognized_engine_error_fails_closed(self):
        first = self.port.commit(symbol(), request_id="req-1")
        other = symbol({"returns": False})
        unknown = FaultPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                            os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"],
                            fault="THROW 'UNRECOGNIZED_BOOM';")
        try:
            with self.assertRaises(CommitFailed) as ctx:
                unknown.commit(other, expected_version=first["version_id"], request_id="req-2")
        finally:
            unknown.close()
        self.assertNotIsInstance(ctx.exception, MemoryConflict)
        self.assertEqual(self.count("record_version"), 1)
        self.assertEqual(self.count("outbox", "request_id = 'req-2'"), 0)

    def test_default_retrieval_is_head_only_and_history_is_explicit(self):
        first = self.port.commit(symbol(), request_id="req-1")
        second = self.port.commit(symbol({"returns": False}), expected_version=first["version_id"],
                                  request_id="req-2")
        self.assertEqual([h["version_id"] for h in self.port.search_exact(SCOPE, "check")],
                         [second["version_id"]])
        history = self.port.search_exact(SCOPE, "check", include_history=True)
        self.assertEqual(sorted(h["version_id"] for h in history),
                         sorted([first["version_id"], second["version_id"]]))

    def test_migration_records_version_and_refuses_newer_schema(self):
        self.assertEqual(self.port.schema_version(), SCHEMA_VERSION)
        self.port.db.query("UPSERT meta:schema CONTENT { version: 99 }").execute()
        with self.assertRaises(MigrationError):
            SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                              os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])
        self.port.db.query(f"UPSERT meta:schema CONTENT {{ version: {SCHEMA_VERSION} }}").execute()
        reopened = SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                                     os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])
        reopened.close()

    def test_cross_scope_write_and_read_are_denied(self):
        p = symbol()
        with self.assertRaises(Denied):
            self.port.commit(p, request_id="req-x", scope=ReadScope(PROJECT, "ws-b", REVISION))
        self.assertEqual(self.count("record_version"), 0)
        r = self.port.commit(p, request_id="req-1")
        self.assertEqual(self.port.get_version(ReadScope(PROJECT, "ws-b", REVISION), r["version_id"]), "DENIED")

    def test_version_read_requires_exact_revision_unless_history_is_explicit(self):
        old = symbol(revision="r0")
        receipt = self.port.commit(old, request_id="old-revision")
        other_revision = ReadScope(PROJECT, WORKSPACE, REVISION)
        self.assertEqual(self.port.get_version(other_revision, receipt["version_id"]), "DENIED")
        self.assertEqual(self.port.get_version(other_revision, receipt["version_id"], include_history=True), old)
        self.assertEqual(self.port.get_version(ReadScope(PROJECT, "ws-b", REVISION),
                                               receipt["version_id"], include_history=True), "DENIED")

    def test_evidence_lesson_and_relations_persist(self):
        target = symbol({"returns": False})["logical_id"]
        p = lesson(relations=[{"type": "CALLS", "target_logical_id": target, "status": "OBSERVED"}])
        r = self.port.commit(p, request_id="req-l")
        got = self.port.get_version(SCOPE, r["version_id"])
        self.assertEqual(got["evidence"], ["probe-evidence-1"])
        self.assertEqual(got["status"], "VERIFIED")
        self.assertEqual(self.count("edge", "logical_id = $l AND target_logical_id = $t",
                                    {"l": p["logical_id"], "t": target}), 1)

    def test_exact_retrieval_round_trip_respects_scope(self):
        p = symbol()
        self.port.commit(p, request_id="req-1")
        hits = self.port.search_exact(SCOPE, "check")
        self.assertEqual([h["version_id"] for h in hits], [p["version_id"]])
        self.assertEqual(self.port.search_exact(ReadScope(PROJECT, "ws-b", REVISION), "check"), [])
        self.assertEqual(self.port.search_exact(ReadScope(PROJECT, WORKSPACE, "r2"), "check"), [])


if __name__ == "__main__":
    unittest.main()
