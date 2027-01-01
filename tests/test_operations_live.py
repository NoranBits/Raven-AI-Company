"""Live G2 operation tests: bootstrap cutover, snapshot restore, bounded write queue, procedure recovery.

Skipped (BLOCKED) unless RAVEN_SURREAL_URL/USER/PASS are set and the SDK is importable.
Each test uses a disposable database that is removed afterwards.
"""
import os
import copy
import json
import unittest
import uuid

from surrealdb.errors import ThrownError

from raven_core.records import ReadScope
from raven_core.records import digest
from raven_memory.fixtures import PROJECT, REVISION, WORKSPACE, anchored, lesson, procedure, symbol
from raven_memory.operations import SnapshotInvalid, verify_snapshot

try:
    from raven_memory.operations import (
        CutoverRefused, MAX_ATTEMPTS, QueueFull, RestoreRefused, drain,
        cutover, enqueue, export_snapshot, import_bootstrap, restore_snapshot, verify_snapshot,
    )
    from raven_memory.surreal_port import CommitFailed, CommitOutcomeUnknown, SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False

LIVE = SDK_OK and all(os.environ.get(k) for k in ("RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
SCOPE = ReadScope(PROJECT, WORKSPACE, REVISION)


def open_port(db_name, cls=None, **kwargs):
    cls = cls or SurrealMemoryPort
    return cls(os.environ["RAVEN_SURREAL_URL"], "raven_g2", db_name,
               os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"], **kwargs)


class SnapshotVerifierTests(unittest.TestCase):
    """Offline structural regressions; no SDK, engine or service is required."""

    def setUp(self):
        version = symbol()
        request_id = "request-1"
        self.snapshot = {"body": {
            "versions": [{"version_id": version["version_id"], "canonical": json.dumps(
                version, ensure_ascii=False, sort_keys=True, separators=(",", ":"))}],
            "heads": [{k: version[k] for k in ("version_id", "logical_id", "project", "workspace", "revision", "anchor")}],
            "requests": [{"rid": request_id, "version_id": version["version_id"]}],
            "edges": [],
            "outbox": [{"request_id": request_id, "version_id": version["version_id"], "state": "PENDING"}],
        }}
        self.rehash()

    def rehash(self):
        self.snapshot["manifest"] = digest(["raven.snapshot.v1", self.snapshot["body"]])

    def test_valid_snapshot_passes(self):
        verify_snapshot(self.snapshot)

    def test_missing_outbox_or_request_and_outbox_fails_with_recomputed_manifest(self):
        candidate = copy.deepcopy(self.snapshot)
        candidate["body"]["outbox"].clear()
        self.rehash_candidate(candidate)
        with self.assertRaisesRegex(SnapshotInvalid, "request and outbox rows"):
            verify_snapshot(candidate)

        candidate = copy.deepcopy(self.snapshot)
        candidate["body"]["requests"].clear()
        candidate["body"]["outbox"].clear()
        self.rehash_candidate(candidate)
        with self.assertRaisesRegex(SnapshotInvalid, "missing request/outbox"):
            verify_snapshot(candidate)

    @staticmethod
    def rehash_candidate(candidate):
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])

    def test_valid_historical_versions_share_one_head(self):
        older = symbol({"returns": False})
        body = self.snapshot["body"]
        body["versions"].append({"version_id": older["version_id"], "canonical": json.dumps(
            older, ensure_ascii=False, sort_keys=True, separators=(",", ":"))})
        body["requests"].append({"rid": "request-2", "version_id": older["version_id"]})
        body["outbox"].append({"request_id": "request-2", "version_id": older["version_id"], "state": "PENDING"})
        self.rehash()
        verify_snapshot(self.snapshot)

    def test_recomputed_digest_rejects_multiple_request_outbox_pairs_for_one_version(self):
        candidate = copy.deepcopy(self.snapshot)
        version_id = candidate["body"]["versions"][0]["version_id"]
        candidate["body"]["requests"].append({"rid": "request-2", "version_id": version_id})
        candidate["body"]["outbox"].append({"request_id": "request-2", "version_id": version_id,
                                             "state": "PENDING"})
        self.rehash_candidate(candidate)
        with self.assertRaisesRegex(SnapshotInvalid, "exactly one request/outbox pair"):
            verify_snapshot(candidate)

    def test_recomputed_digest_does_not_hide_head_mismatch_or_missing_head(self):
        for mutate in (
            lambda b: b["heads"][0].update(anchor="wrong"),
            lambda b: b["heads"].clear(),
        ):
            candidate = copy.deepcopy(self.snapshot)
            mutate(candidate["body"])
            candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
            with self.assertRaises(SnapshotInvalid):
                verify_snapshot(candidate)

    def test_recomputed_digest_does_not_hide_duplicate_identity_or_dangling_ref(self):
        candidate = copy.deepcopy(self.snapshot)
        candidate["body"]["heads"].append(dict(candidate["body"]["heads"][0]))
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
        with self.assertRaises(SnapshotInvalid):
            verify_snapshot(candidate)

        candidate = copy.deepcopy(self.snapshot)
        second = symbol({"returns": False})
        candidate["body"]["versions"].append({"version_id": second["version_id"], "canonical": json.dumps(
            second, ensure_ascii=False, sort_keys=True, separators=(",", ":"))})
        candidate["body"]["heads"].append({k: second[k] for k in
            ("version_id", "logical_id", "project", "workspace", "revision", "anchor")})
        candidate["body"]["requests"].append({"rid": "request-2", "version_id": second["version_id"]})
        candidate["body"]["outbox"].append({"request_id": "request-2", "version_id": second["version_id"],
                                            "state": "PENDING"})
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
        with self.assertRaises(SnapshotInvalid):
            verify_snapshot(candidate)

    def test_outbox_pairing_and_canonical_edge_alignment(self):
        candidate = copy.deepcopy(self.snapshot)
        other = symbol({"returns": False})
        candidate["body"]["versions"].append({"version_id": other["version_id"], "canonical": json.dumps(
            other, ensure_ascii=False, sort_keys=True, separators=(",", ":"))})
        candidate["body"]["heads"].append({k: other[k] for k in
            ("version_id", "logical_id", "project", "workspace", "revision", "anchor")})
        candidate["body"]["requests"].append({"rid": "request-2", "version_id": other["version_id"]})
        candidate["body"]["outbox"][0]["version_id"] = other["version_id"]
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
        with self.assertRaises(SnapshotInvalid):
            verify_snapshot(candidate)

        source = lesson(relations=[{"type": "CALLS", "target_logical_id": "unresolved-target",
                                   "status": "OBSERVED"}])
        candidate = copy.deepcopy(self.snapshot)
        candidate["body"]["versions"].append({"version_id": source["version_id"], "canonical": json.dumps(
            source, ensure_ascii=False, sort_keys=True, separators=(",", ":"))})
        candidate["body"]["heads"].append({k: source[k] for k in
            ("version_id", "logical_id", "project", "workspace", "revision", "anchor")})
        candidate["body"]["edges"].append({"version_id": source["version_id"], "logical_id": source["logical_id"],
            **source["relations"][0]})
        candidate["body"]["requests"].append({"rid": "request-3", "version_id": source["version_id"]})
        candidate["body"]["outbox"].append({"request_id": "request-3", "version_id": source["version_id"],
                                            "state": "PENDING"})
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
        verify_snapshot(candidate)

        candidate["body"]["edges"][0]["target_logical_id"] = "tampered-target"
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
        with self.assertRaises(SnapshotInvalid):
            verify_snapshot(candidate)

    def test_missing_canonical_edge_fails_even_with_recomputed_manifest(self):
        source = lesson(relations=[{"type": "CALLS", "target_logical_id": "unresolved-target",
                                   "status": "OBSERVED"}])
        candidate = copy.deepcopy(self.snapshot)
        candidate["body"]["versions"].append({"version_id": source["version_id"], "canonical": json.dumps(
            source, ensure_ascii=False, sort_keys=True, separators=(",", ":"))})
        candidate["body"]["heads"].append({k: source[k] for k in
            ("version_id", "logical_id", "project", "workspace", "revision", "anchor")})
        candidate["body"]["requests"].append({"rid": "request-3", "version_id": source["version_id"]})
        candidate["body"]["outbox"].append({"request_id": "request-3", "version_id": source["version_id"],
                                            "state": "PENDING"})
        candidate["manifest"] = digest(["raven.snapshot.v1", candidate["body"]])
        with self.assertRaisesRegex(SnapshotInvalid, "edges do not match"):
            verify_snapshot(candidate)

    def test_rejected_queue_entry_without_receipt_is_valid(self):
        rejected = symbol({"returns": False})
        self.snapshot["body"]["write_queue"] = [{
            "rid": "rejected-request", "seq": 1, "state": "REJECTED", "attempts": 1,
            "expected": "", "packet": json.dumps(rejected, ensure_ascii=False, sort_keys=True,
                                                   separators=(",", ":")), "reason": "STALE_VERSION",
        }]
        self.rehash()
        verify_snapshot(self.snapshot)

    def test_queue_snapshot_without_queue_is_legacy_compatible(self):
        self.snapshot["body"].pop("write_queue", None)
        self.rehash()
        verify_snapshot(self.snapshot)


if SDK_OK:
    class RestoreProbePort:
        """Minimal offline port fixture for restore transaction guard probes."""

        def __init__(self, tables=None):
            self.tables = tables or {}
            self.transaction_calls = []
            self.probes = []

        def _rows(self, sql, vars=None):
            table = next((name for name in ("record_version", "record_head", "request", "edge", "outbox",
                                             "write_queue") if f"FROM {name}" in sql), None)
            self.probes.append(table)
            rows = self.tables.get(table, [])
            if "LIMIT 1" in sql:
                return rows[:1]
            return copy.deepcopy(rows)

        def transaction(self, sql, vars):
            self.transaction_calls.append((sql, vars))
            marker = "RESTORE_TARGET_NOT_EMPTY"
            write_start = sql.index("FOR $v IN $versions")
            if marker not in sql or sql.index(marker) > write_start:
                raise AssertionError("restore emptiness guard must precede writes in the transaction")
            if any(self.tables.get(table) for table in (
                    "record_version", "record_head", "request", "edge", "outbox", "write_queue")):
                raise ThrownError("Thrown", marker)


    class SnapshotRestorePreflightTests(unittest.TestCase):
        @staticmethod
        def snapshot(include_queue=True, extra_head_field=False):
            version = symbol()
            head = {k: version[k] for k in ("version_id", "logical_id", "project", "workspace", "revision", "anchor")}
            if extra_head_field:
                head["unexpected"] = "would be dropped by restore projection"
            body = {
                "versions": [{"version_id": version["version_id"], "canonical": json.dumps(
                    version, ensure_ascii=False, sort_keys=True, separators=(",", ":"))}],
                "heads": [head],
                "requests": [{"rid": "request-1", "version_id": version["version_id"]}],
                "edges": [],
                "outbox": [{"request_id": "request-1", "version_id": version["version_id"], "state": "PENDING"}],
            }
            if include_queue:
                body["write_queue"] = []
            return {"manifest": digest(["raven.snapshot.v1", body]), "body": body}

        def test_queue_only_target_is_refused_inside_restore_transaction(self):
            snapshot = {"body": {"versions": [], "heads": [], "requests": [], "edges": [], "outbox": [],
                                "write_queue": []}}
            snapshot["manifest"] = digest(["raven.snapshot.v1", snapshot["body"]])
            existing_queue = {"rid": "already-queued", "seq": 1, "state": "PENDING", "attempts": 0,
                              "expected": "", "packet": "{}", "reason": ""}
            port = RestoreProbePort({"write_queue": [existing_queue]})

            with self.assertRaises(RestoreRefused):
                restore_snapshot(port, snapshot)

            self.assertEqual(len(port.transaction_calls), 1)
            self.assertEqual(port.tables, {"write_queue": [existing_queue]})

        def test_each_persisted_collection_is_checked_inside_restore_transaction(self):
            snapshot = {"body": {"versions": [], "heads": [], "requests": [], "edges": [], "outbox": [],
                                "write_queue": []}}
            snapshot["manifest"] = digest(["raven.snapshot.v1", snapshot["body"]])
            for table in ("record_version", "record_head", "request", "edge", "outbox", "write_queue"):
                with self.subTest(table=table):
                    port = RestoreProbePort({table: [{"id": "occupied"}]})
                    with self.assertRaises(RestoreRefused):
                        restore_snapshot(port, snapshot)
                    self.assertEqual(len(port.transaction_calls), 1)
                    self.assertIn("RESTORE_TARGET_NOT_EMPTY", port.transaction_calls[0][0])
                    self.assertEqual(port.tables, {table: [{"id": "occupied"}]})

        def test_restore_projection_mismatch_is_rejected_before_transaction(self):
            snapshot = self.snapshot(extra_head_field=True)
            port = RestoreProbePort()
            with self.assertRaisesRegex(SnapshotInvalid, "restore plan"):
                restore_snapshot(port, snapshot)
            self.assertEqual(port.transaction_calls, [])

        def test_restore_rejects_lossy_request_and_queue_fields_before_transaction(self):
            for collection, row_index in (("requests", 0), ("write_queue", 0)):
                with self.subTest(collection=collection):
                    snapshot = self.snapshot()
                    if collection == "write_queue":
                        snapshot["body"]["write_queue"] = [{
                            "rid": "rejected-queue-item", "seq": 1, "state": "REJECTED", "attempts": 1,
                            "expected": "", "packet": snapshot["body"]["versions"][0]["canonical"],
                            "reason": "STALE_VERSION",
                        }]
                    snapshot["body"][collection][row_index]["unsupported"] = "would be dropped by SQL"
                    snapshot["manifest"] = digest(["raven.snapshot.v1", snapshot["body"]])
                    port = RestoreProbePort()
                    initial_tables = copy.deepcopy(port.tables)

                    with self.assertRaisesRegex(SnapshotInvalid, "restore plan"):
                        restore_snapshot(port, snapshot)

                    self.assertEqual(port.transaction_calls, [])
                    self.assertEqual(port.tables, initial_tables)

        def test_valid_current_and_legacy_plans_reach_single_transaction(self):
            for include_queue in (True, False):
                with self.subTest(include_queue=include_queue):
                    snapshot = self.snapshot(include_queue=include_queue)
                    port = RestoreProbePort()
                    restore_snapshot(port, snapshot)
                    self.assertEqual(len(port.transaction_calls), 1)
                    sql = port.transaction_calls[0][0]
                    self.assertLess(sql.index("RESTORE_TARGET_NOT_EMPTY"), sql.index("FOR $v IN $versions"))
                    for table in ("record_version", "record_head", "request", "edge", "outbox", "write_queue"):
                        self.assertIn(f"FROM {table} LIMIT 1", sql)


    class DrainProbeQuery:
        def __init__(self, port, vars):
            self.port, self.vars = port, vars

        def execute(self):
            row = self.port.row
            row.update(state=self.vars["s"], attempts=self.vars["a"], reason=self.vars["r"])
            return [[row]]


    class DrainProbeDb:
        def __init__(self, port):
            self.port = port

        def query(self, sql, vars):
            return DrainProbeQuery(self.port, vars)


    class DrainProbePort:
        def __init__(self, behavior):
            self.packet = symbol()
            self.behavior = behavior
            self.row = {"rid": "queue-original-id", "seq": 1, "state": "PENDING", "attempts": 0,
                        "expected": "", "packet": json.dumps(self.packet, ensure_ascii=False,
                                                                   sort_keys=True, separators=(",", ":"))}
            self.receipts = {}
            self.versions = {}
            self.outbox = []
            self.commit_ids = []
            self.transaction_ids = []
            self.unknown_raised = False
            self.db = DrainProbeDb(self)

        def _rows(self, sql, vars=None):
            return [copy.deepcopy(self.row)] if self.row["state"] == "PENDING" else []

        def request_receipt(self, request_id):
            return self.receipts.get(request_id)

        def commit(self, packet, *, expected_version, request_id):
            self.commit_ids.append(request_id)
            if self.behavior == "receipt_after_unknown" and not self.transaction_ids:
                self._publish(request_id, packet)
                raise CommitOutcomeUnknown("injected acknowledgement loss")
            if self.behavior == "unknown_then_success" and not self.unknown_raised:
                self.unknown_raised = True
                raise CommitOutcomeUnknown("injected unknown outcome without receipt")
            if self.behavior == "known_failure":
                raise CommitFailed("injected definite known failure")
            if request_id not in self.receipts:
                self._publish(request_id, packet)
            return {"request_id": request_id, "version_id": packet["version_id"], "replayed": False}

        def _publish(self, request_id, packet):
            self.transaction_ids.append(request_id)
            self.receipts[request_id] = {"version_id": packet["version_id"]}
            self.versions[packet["version_id"]] = packet
            self.outbox.append({"request_id": request_id, "version_id": packet["version_id"]})


    class DrainOutcomeTests(unittest.TestCase):
        def test_ambiguous_write_recovers_receipt_or_stays_pending_for_same_id_retry(self):
            recovered = DrainProbePort("receipt_after_unknown")
            report = drain(recovered)
            self.assertEqual(report, {"done": 1, "rejected": 0, "retry": 0, "failed": 0})
            self.assertEqual(recovered.row["state"], "DONE")
            self.assertEqual(recovered.transaction_ids, ["queue-original-id"])
            self.assertEqual(len(recovered.receipts), 1)
            self.assertEqual(len(recovered.versions), 1)
            self.assertEqual(len(recovered.outbox), 1)

            uncertain = DrainProbePort("unknown_then_success")
            first = drain(uncertain)
            self.assertEqual(first, {"done": 0, "rejected": 0, "retry": 1, "failed": 0})
            self.assertEqual(uncertain.row["state"], "PENDING")
            self.assertEqual(uncertain.row["attempts"], 0)
            second = drain(uncertain)
            self.assertEqual(second["done"], 1)
            self.assertEqual(uncertain.commit_ids, ["queue-original-id", "queue-original-id"])
            self.assertEqual(uncertain.transaction_ids, ["queue-original-id"])
            self.assertEqual(len(uncertain.outbox), 1)

        def test_known_failure_keeps_existing_bounded_failed_behavior(self):
            port = DrainProbePort("known_failure")
            for _ in range(MAX_ATTEMPTS):
                report = drain(port)
            self.assertEqual(report, {"done": 0, "rejected": 0, "retry": 0, "failed": 1})
            self.assertEqual(port.row["state"], "FAILED")
            self.assertEqual(port.row["attempts"], MAX_ATTEMPTS)
            self.assertEqual(port.commit_ids, ["queue-original-id"] * MAX_ATTEMPTS)


    class FaultPort(SurrealMemoryPort):
        """Test-only: inserts a THROW inside the commit transaction (unrecognized error, nothing published)."""

        def _transaction_sql(self):
            from raven_memory.surreal_port import COMMIT_SQL
            return COMMIT_SQL.replace("COMMIT TRANSACTION;", "THROW 'UNRECOGNIZED_BOOM';\nCOMMIT TRANSACTION;")


    class CompetingRestoreWriterPort(SurrealMemoryPort):
        """Commit a competing write immediately before the restore transaction is submitted."""

        def __init__(self, *args, competing_packet, competing_request_id, **kwargs):
            self.competing_packet = competing_packet
            self.competing_request_id = competing_request_id
            self.competitor_receipt = None
            self.injected = False
            super().__init__(*args, **kwargs)

        def transaction(self, sql, vars):
            if "RESTORE_TARGET_NOT_EMPTY" in sql and not self.injected:
                self.injected = True
                self.competitor_receipt = super().commit(
                    self.competing_packet, request_id=self.competing_request_id)
            return super().transaction(sql, vars)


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

    def test_legacy_snapshot_without_queue_restores_and_reexports(self):
        self._populate()
        snap = export_snapshot(self.port)
        snap["body"].pop("write_queue")
        snap["manifest"] = digest(["raven.snapshot.v1", snap["body"]])
        target = open_port(self.db_name + "_legacy")
        try:
            restore_snapshot(target, snap)
            self.assertEqual(export_snapshot(target)["body"]["write_queue"], [])
        finally:
            target.db.query(f"REMOVE DATABASE {self.db_name}_legacy").execute()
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

    def test_restore_refuses_competing_writer_committed_before_restore_transaction(self):
        snapshot_packet = lesson(relations=[{
            "type": "CALLS", "target_logical_id": "snapshot-target", "status": "OBSERVED",
        }])
        self.port.commit(snapshot_packet, request_id="restore-snapshot-source")
        snapshot = export_snapshot(self.port)

        competitor = symbol({"returns": "competing-writer"})
        competitor_request_id = "restore-competing-writer"
        target_name = "restore_race_" + uuid.uuid4().hex[:12]
        target = open_port(
            target_name, cls=CompetingRestoreWriterPort, competing_packet=competitor,
            competing_request_id=competitor_request_id)
        try:
            with self.assertRaises(RestoreRefused):
                restore_snapshot(target, snapshot)

            self.assertTrue(target.injected)
            self.assertEqual(target.competitor_receipt["version_id"], competitor["version_id"])
            receipt = target.request_receipt(competitor_request_id)
            self.assertEqual(receipt["version_id"], competitor["version_id"])
            self.assertIsNone(target.request_receipt("restore-snapshot-source"))
            self.assertEqual(target.head_version(competitor["logical_id"], REVISION, WORKSPACE),
                             competitor["version_id"])
            stored = target.get_version(SCOPE, competitor["version_id"])
            self.assertEqual(stored["version_id"], competitor["version_id"])
            outbox = target._rows(
                "SELECT request_id, version_id, state FROM outbox WHERE request_id = $rid",
                {"rid": competitor_request_id})
            self.assertEqual(outbox, [{"request_id": competitor_request_id,
                                       "version_id": competitor["version_id"], "state": "PENDING"}])
            counts = {}
            for table in ("record_version", "record_head", "request", "edge", "outbox", "write_queue"):
                rows = target._rows(f"SELECT count() AS n FROM {table} GROUP ALL")
                counts[table] = rows[0]["n"] if rows else 0
            self.assertEqual(counts, {
                "record_version": 1, "record_head": 1, "request": 1,
                "edge": 0, "outbox": 1, "write_queue": 0,
            })
        finally:
            target.db.query(f"REMOVE DATABASE {target_name}").execute()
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
