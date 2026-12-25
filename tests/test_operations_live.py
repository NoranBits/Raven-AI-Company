"""Live G2 operation tests: bootstrap cutover, snapshot restore, bounded write queue, procedure recovery.

Skipped (BLOCKED) unless RAVEN_SURREAL_URL/USER/PASS are set and the SDK is importable.
Each test uses a disposable database that is removed afterwards.
"""
import os
import unittest
import uuid

from raven_core.records import ReadScope
from raven_memory.fixtures import PROJECT, REVISION, WORKSPACE, anchored, procedure, symbol

try:
    from raven_memory.operations import (
        CutoverRefused, MAX_ATTEMPTS, QueueFull, RestoreRefused, SnapshotInvalid,
        cutover, drain, enqueue, export_snapshot, import_bootstrap, restore_snapshot, verify_snapshot,
    )
    from raven_memory.surreal_port import CommitFailed, SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False

LIVE = SDK_OK and all(os.environ.get(k) for k in ("RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
SCOPE = ReadScope(PROJECT, WORKSPACE, REVISION)


def open_port(db_name, cls=None):
    cls = cls or SurrealMemoryPort
    return cls(os.environ["RAVEN_SURREAL_URL"], "raven_g2", db_name,
               os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])


if SDK_OK:
    class FaultPort(SurrealMemoryPort):
        """Test-only: inserts a THROW inside the commit transaction (unrecognized error, nothing published)."""

        def _transaction_sql(self):
            from raven_memory.surreal_port import COMMIT_SQL
            return COMMIT_SQL.replace("COMMIT TRANSACTION;", "THROW 'UNRECOGNIZED_BOOM';\nCOMMIT TRANSACTION;")


@unittest.skipUnless(LIVE, "BLOCKED: set RAVEN_SURREAL_URL/USER/PASS for a running loopback server")
class LiveOperationTests(unittest.TestCase):
    def setUp(self):
        self.db_name = "o_" + uuid.uuid4().hex[:12]
        self.port = open_port(self.db_name)

    def tearDown(self):
        self.port.db.query(f"REMOVE DATABASE {self.db_name}").execute()
        self.port.close()

    def count(self, table, where="true", vars=None):
        rows = self.port.db.query(f"SELECT count() AS n FROM {table} WHERE {where} GROUP ALL", vars or {}).execute()[-1]
        return rows[0]["n"] if rows else 0

    # --- 1. bootstrap import and cutover -------------------------------------------------------

    def test_bootstrap_import_cutover_positive(self):
        batch = [anchored("a1"), anchored("a2"), anchored("a3")]
        report = import_bootstrap(self.port, "b1", batch)
        self.assertEqual(report, {"imported": 3, "replayed": 0, "conflicts": []})
        manifest = cutover(self.port, "b1", batch)
        self.assertEqual(len(manifest), 64)

    def test_bootstrap_replay_is_idempotent(self):
        batch = [anchored("a1"), anchored("a2")]
        import_bootstrap(self.port, "b1", batch)
        again = import_bootstrap(self.port, "b1", batch)
        self.assertEqual(again, {"imported": 0, "replayed": 2, "conflicts": []})
        self.assertEqual(self.count("record_version"), 2)

    def test_bootstrap_never_overwrites_a_different_head(self):
        existing = anchored("a1", payload={"name": "current"})
        self.port.commit(existing, request_id="current-1")
        provisional = anchored("a1", payload={"name": "provisional"})
        report = import_bootstrap(self.port, "b1", [provisional])
        self.assertEqual(report["conflicts"], [provisional["version_id"]])
        self.assertEqual(self.port.head_version(existing["logical_id"], REVISION, WORKSPACE), existing["version_id"])

    def test_bootstrap_empty_batch_and_cutover_refused_before_import(self):
        self.assertEqual(import_bootstrap(self.port, "b0", []), {"imported": 0, "replayed": 0, "conflicts": []})
        pending = [anchored("a1")]
        with self.assertRaises(CutoverRefused):
            cutover(self.port, "b1", pending)
        self.assertEqual(self.count("meta", "id = meta:cutover"), 0)

    def test_interrupted_import_recovers_without_duplicates(self):
        batch = [anchored("a1"), anchored("a2")]
        import_bootstrap(self.port, "b1", batch[:1])          # simulated interruption after one record
        report = import_bootstrap(self.port, "b1", batch)     # restart: finish the same batch
        self.assertEqual(report, {"imported": 1, "replayed": 1, "conflicts": []})
        cutover(self.port, "b1", batch)
        self.assertEqual(self.count("record_version"), 2)

    # --- 2. snapshot export and verified restore -----------------------------------------------

    def _populate(self):
        first = self.port.commit(symbol(), request_id="s-1")
        self.port.commit(symbol({"returns": False}), expected_version=first["version_id"], request_id="s-2")

    def test_snapshot_restore_round_trip_positive(self):
        self._populate()
        snap = export_snapshot(self.port)
        verify_snapshot(snap)
        target = open_port(self.db_name + "_r")
        try:
            restore_snapshot(target, snap)
            self.assertEqual(export_snapshot(target)["manifest"], snap["manifest"])
            head = target.head_version(symbol()["logical_id"], REVISION, WORKSPACE)
            self.assertEqual(head, symbol({"returns": False})["version_id"])
        finally:
            target.db.query(f"REMOVE DATABASE {self.db_name}_r").execute()
            target.close()

    def test_snapshot_tampering_and_non_empty_restore_are_refused(self):
        self._populate()
        snap = export_snapshot(self.port)
        tampered = {"manifest": snap["manifest"], "body": {**snap["body"], "heads": []}}
        with self.assertRaises(SnapshotInvalid):
            verify_snapshot(tampered)
        with self.assertRaises(RestoreRefused):
            restore_snapshot(self.port, snap)  # same store already has records

    def test_empty_store_snapshot_boundary(self):
        snap = export_snapshot(self.port)
        verify_snapshot(snap)
        target = open_port(self.db_name + "_e")
        try:
            restore_snapshot(target, snap)
            self.assertEqual(export_snapshot(target)["manifest"], snap["manifest"])
        finally:
            target.db.query(f"REMOVE DATABASE {self.db_name}_e").execute()
            target.close()

    def test_restored_store_replays_original_request_without_duplicate(self):
        self._populate()
        snap = export_snapshot(self.port)
        target = open_port(self.db_name + "_p")
        try:
            restore_snapshot(target, snap)
            replay = target.commit(symbol(), request_id="s-1")
            self.assertEqual(replay["version_id"], symbol()["version_id"])
            self.assertEqual(len(target._rows("SELECT VALUE version_id FROM record_version")), 2)
        finally:
            target.db.query(f"REMOVE DATABASE {self.db_name}_p").execute()
            target.close()

    # --- 3. bounded durable write queue ----------------------------------------------------------

    def test_queue_drain_positive(self):
        a, b = anchored("q1"), anchored("q2")
        self.assertEqual(enqueue(self.port, a, None, "qa", capacity=2), "QUEUED")
        self.assertEqual(enqueue(self.port, b, None, "qb", capacity=2), "QUEUED")
        self.assertEqual(drain(self.port), {"done": 2, "rejected": 0, "retry": 0, "failed": 0})
        self.assertEqual(self.port.head_version(a["logical_id"], REVISION, WORKSPACE), a["version_id"])

    def test_queue_capacity_boundary_and_backpressure(self):
        enqueue(self.port, anchored("q1"), None, "qa", capacity=2)
        enqueue(self.port, anchored("q2"), None, "qb", capacity=2)
        with self.assertRaises(QueueFull):
            enqueue(self.port, anchored("q3"), None, "qc", capacity=2)
        self.assertEqual(self.count("write_queue", "request_id = 'qc'"), 0)
        drain(self.port)
        self.assertEqual(enqueue(self.port, anchored("q3"), None, "qc", capacity=2), "QUEUED")

    def test_duplicate_enqueue_and_stale_write_are_not_retried(self):
        first = anchored("q1")
        self.assertEqual(enqueue(self.port, first, None, "qa", capacity=5), "QUEUED")
        self.assertEqual(enqueue(self.port, first, None, "qa", capacity=5), "DUPLICATE")
        self.port.commit(anchored("q1", payload={"name": "current"}), request_id="cur")
        self.assertEqual(drain(self.port)["rejected"], 1)
        state = self.port._rows("SELECT VALUE state FROM write_queue WHERE meta::id(id) = 'qa'")
        self.assertEqual(state, ["REJECTED"])

    def test_failure_then_restart_completes_once(self):
        packet = anchored("q1")
        enqueue(self.port, packet, None, "qa", capacity=5)
        faulty = open_port(self.db_name, cls=FaultPort)
        try:
            self.assertEqual(drain(faulty)["retry"], 1)                 # unrecognized error: stays PENDING
        finally:
            faulty.close()
        restarted = open_port(self.db_name)                              # new connection after restart
        try:
            self.assertEqual(drain(restarted)["done"], 1)
        finally:
            restarted.close()
        self.assertEqual(self.count("record_version"), 1)

    def test_repeated_failures_end_in_failed_state(self):
        enqueue(self.port, anchored("q1"), None, "qa", capacity=5)
        faulty = open_port(self.db_name, cls=FaultPort)
        try:
            for _ in range(MAX_ATTEMPTS):
                last = drain(faulty)
        finally:
            faulty.close()
        self.assertEqual(last["failed"], 1)
        self.assertEqual(self.port._rows("SELECT VALUE state FROM write_queue WHERE meta::id(id) = 'qa'"), ["FAILED"])
        self.assertEqual(self.count("record_version"), 0)

    def test_commit_then_crash_before_marking_is_replayed_not_duplicated(self):
        packet = anchored("q1")
        enqueue(self.port, packet, None, "qa", capacity=5)
        self.port.commit(packet, request_id="qa")  # committed, but the queue row was never marked DONE
        self.assertEqual(drain(self.port)["done"], 1)
        self.assertEqual(self.count("record_version"), 1)

    # --- 4. maintenance procedure recovery after replay -------------------------------------------

    def test_procedure_survives_replay_restore_and_queue_without_duplicates(self):
        proc = procedure()
        self.port.commit(proc, request_id="proc-1")
        batch = [anchored("a1")]
        import_bootstrap(self.port, "b1", batch)
        enqueue(self.port, anchored("q1"), None, "qa", capacity=5)
        drain(self.port)
        snap = export_snapshot(self.port)
        target = open_port(self.db_name + "_m")
        try:
            restore_snapshot(target, snap)
            import_bootstrap(target, "b1", batch)            # replay after restore
            self.assertEqual(target.head_version(proc["logical_id"], REVISION, WORKSPACE), proc["version_id"])
            got = target.get_version(SCOPE, proc["version_id"])
            self.assertEqual(got["source"]["path"], "Architecture/Implementation-Runbook.md")
            self.assertEqual(got["evidence"], ["procedure-evidence-1"])
            self.assertEqual(len(target._rows(
                "SELECT VALUE version_id FROM record_head WHERE logical_id = $l", {"l": proc["logical_id"]})), 1)
        finally:
            target.db.query(f"REMOVE DATABASE {self.db_name}_m").execute()
            target.close()


if __name__ == "__main__":
    unittest.main()
