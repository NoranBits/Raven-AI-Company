"""Durable G5 ledger tests through the real G2 record head and CAS."""
from __future__ import annotations

import os
import threading
import unittest
import uuid

from raven_core.records import ReadScope

try:
    from raven_memory.budget import BudgetEventConflict, BudgetGateError, DurableLedger
    from raven_memory.surreal_port import SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False

LIVE = SDK_OK and all(os.environ.get(k) for k in (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
REVISION = "g3-budget-fixture-r1"
PROJECT, WORKSPACE = "raven-g3-budget", "pilot"
UTC = "2026-12-25T22:00:00Z"


@unittest.skipUnless(LIVE, "BLOCKED: loopback SurrealDB and SDK required")
class DurableBudgetTests(unittest.TestCase):
    def setUp(self):
        self.db_name = os.environ.get("RAVEN_SURREAL_DB", "g2_probe_v2")
        self.workspace = WORKSPACE + "-" + uuid.uuid4().hex[:10]
        self.scope = ReadScope(PROJECT, self.workspace, REVISION)
        self.port = self.open()
        self.ledger_id = "run-model-budget-" + uuid.uuid4().hex[:10]
        self.ledger = DurableLedger(
            self.port, self.scope, ledger_id=self.ledger_id, run_id="g3-budget-run",
            resource_key="provider-nano-aiu", unit="nano_aiu", max_depth=2,
            account_scope="session",
        )

    def open(self):
        return SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                                 os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])

    def tearDown(self):
        self.port.close()

    def grant(self, cap=100):
        return self.ledger.grant_root(
            event_id="grant-1", utc=UTC, reservation_id="root", task_id="g3-task",
            agent_id="copilot-session", attempt_id="1", revision=REVISION,
            cap=cap, approval_ref="TEST_FIXTURE_ONLY",
        )

    def test_missing_grant_blocks_dispatch_and_writes_nothing(self):
        with self.assertRaisesRegex(BudgetGateError, "GRANT"):
            self.ledger.authorize_dispatch(event_id="hold-1", utc=UTC, reservation_id="root",
                                           call_id="call-1", amount=1)
        self.assertEqual(self.ledger.sequence, 0)

    def test_grant_and_dispatch_replay_are_safe(self):
        self.assertEqual(self.grant()["decision"], "ALLOW")
        self.assertEqual(self.grant()["duplicate"], True)
        self.assertEqual(self.ledger.authorize_dispatch(
            event_id="hold-1", utc=UTC, reservation_id="root", call_id="call-1", amount=60
        )["decision"], "ALLOW")
        with self.assertRaisesRegex(BudgetGateError, "already has a durable hold"):
            self.ledger.authorize_dispatch(event_id="hold-1", utc=UTC, reservation_id="root",
                                          call_id="call-1", amount=60)
        self.assertEqual(self.ledger.snapshot("root")["inflight_call_reserved"], 60)

    def test_scoped_budget_request_id_is_stable_across_replay(self):
        first = self.grant()
        receipt_ids = self.port._rows("SELECT VALUE meta::id(id) FROM request WHERE version_id = $v",
                                      {"v": first["ledger_version_id"]})
        self.assertEqual(len(receipt_ids), 1)
        self.assertIn(self.ledger_id, receipt_ids[0])
        self.assertIn("budget:", receipt_ids[0])
        self.assertTrue(self.grant()["duplicate"])

    def test_budget_exhaustion_is_durable_and_fail_closed(self):
        self.grant(cap=50)
        self.ledger.authorize_dispatch(event_id="hold-a", utc=UTC, reservation_id="root",
                                       call_id="a", amount=40)
        with self.assertRaisesRegex(BudgetGateError, "INSUFFICIENT_AVAILABLE"):
            self.ledger.authorize_dispatch(event_id="hold-b", utc=UTC, reservation_id="root",
                                           call_id="b", amount=11)
        self.assertEqual(self.ledger.snapshot("root")["available"], 10)
        self.port.close()
        self.port = self.open()
        self.ledger = DurableLedger(
            self.port, self.scope, ledger_id=self.ledger_id, run_id="g3-budget-run",
            resource_key="provider-nano-aiu", unit="nano_aiu", max_depth=2, account_scope="session")
        self.assertEqual(self.ledger.snapshot("root")["available"], 10)
        with self.assertRaises(BudgetEventConflict):
            self.ledger.apply({"event_id": "hold-b", "utc": UTC, "type": "HOLD",
                               "reservation_id": "root", "call_id": "b", "amount": 12})

    def test_unknown_actual_retains_hold_across_reopen(self):
        self.grant()
        self.ledger.authorize_dispatch(event_id="hold-a", utc=UTC, reservation_id="root",
                                      call_id="a", amount=25)
        self.ledger.book_usage(event_id="usage-a", utc=UTC, reservation_id="root",
                               call_id="a", actual=None)
        self.port.close()
        self.port = self.open()
        self.ledger = DurableLedger(
            self.port, self.scope, ledger_id=self.ledger_id, run_id="g3-budget-run",
            resource_key="provider-nano-aiu", unit="nano_aiu", max_depth=2, account_scope="session")
        snapshot = self.ledger.snapshot("root")
        self.assertEqual(snapshot["usage_status"], "UNKNOWN")
        self.assertEqual(snapshot["inflight_call_reserved"], 25)
        self.assertEqual(snapshot["available"], 75)

    def test_concurrent_reservations_cannot_overdraw(self):
        self.grant(cap=100)
        barrier, outcomes = threading.Barrier(2), []

        def worker(suffix):
            port = self.open()
            ledger = DurableLedger(
                port, self.scope, ledger_id=self.ledger_id, run_id="g3-budget-run",
                resource_key="provider-nano-aiu", unit="nano_aiu", max_depth=2, account_scope="session")
            barrier.wait()
            try:
                ledger.authorize_dispatch(event_id=f"hold-{suffix}", utc=UTC, reservation_id="root",
                                          call_id=f"call-{suffix}", amount=60)
                outcomes.append("ALLOW")
            except BudgetGateError:
                outcomes.append("DENY")
            finally:
                port.close()

        threads = [threading.Thread(target=worker, args=(x,)) for x in ("a", "b")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertCountEqual(outcomes, ["ALLOW", "DENY"])
        self.assertEqual(self.ledger.snapshot("root")["inflight_call_reserved"], 60)
        self.assertEqual(self.ledger.snapshot("root")["available"], 40)


if __name__ == "__main__":
    unittest.main()
