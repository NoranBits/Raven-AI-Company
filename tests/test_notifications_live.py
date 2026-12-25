"""Deterministic coordinator notifications are durable G2 EVENTs with replay protection."""
import os
import unittest
import uuid

from raven_core.records import ReadScope

try:
    from raven_memory.budget import BudgetGateError
    from raven_memory.notifications import (
        NotificationConflict, acknowledge_notification, pending_notifications,
        persist_notification, run_notified,
    )
    from raven_memory.surreal_port import SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False

LIVE = SDK_OK and all(os.environ.get(k) for k in (
    "RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
PROJECT, REVISION = "raven-g3-notification", "g3-notify-r1"


@unittest.skipUnless(LIVE, "BLOCKED: loopback SurrealDB and SDK required")
class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.db_name = os.environ.get("RAVEN_SURREAL_DB", "g2_probe_v2")
        self.scope = ReadScope(PROJECT, "pilot-" + uuid.uuid4().hex[:10], REVISION)
        self.port = self.open()

    def open(self):
        return SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                                 os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])

    def tearDown(self):
        self.port.close()

    def test_completion_and_failure_notifications_are_idempotent(self):
        calls = []
        result = run_notified(lambda: calls.append("run") or 42, self.port, self.scope,
                              notification_id="complete-1", coordinator_ref="local-runner",
                              run_id="run-1", task_id="task-1", evidence=["test-evidence"])
        self.assertEqual(result, 42)
        first = persist_notification(
            self.port, self.scope, notification_id="complete-1", coordinator_ref="local-runner",
            run_id="run-1", task_id="task-1", status="COMPLETED", evidence=["test-evidence"])
        self.assertTrue(first["duplicate"])
        with self.assertRaisesRegex(ValueError, "phase failure"):
            run_notified(lambda: (_ for _ in ()).throw(ValueError("phase failure")), self.port, self.scope,
                         notification_id="failure-1", coordinator_ref="local-runner",
                         run_id="run-1", task_id="task-2")
        self.assertEqual(len(self.port.search_exact(self.scope, "notification:complete-1")), 1)
        failure = self.port.search_exact(self.scope, "notification:failure-1")[0]
        self.assertEqual(failure["payload"]["status"], "FAILED")

    def test_budget_intervention_notification_and_scope_filter(self):
        with self.assertRaises(BudgetGateError):
            run_notified(lambda: (_ for _ in ()).throw(BudgetGateError("no GRANT")),
                         self.port, self.scope, notification_id="intervention-1",
                         coordinator_ref="local-runner", run_id="run-1", task_id="task-3")
        packet = self.port.search_exact(self.scope, "notification:intervention-1")[0]
        self.assertEqual(packet["payload"]["status"], "NEEDS_INTERVENTION")
        self.assertEqual(self.port.search_exact(ReadScope("other", self.scope.workspace, REVISION),
                                                "notification:intervention-1"), [])

    def test_outbox_ack_and_missed_delivery_replay_after_restart(self):
        persisted = persist_notification(
            self.port, self.scope, notification_id="missed-2", coordinator_ref="local-runner",
            run_id="run-2", task_id="task-5", status="FAILED", evidence=[],
            error_class="RuntimeError",
        )
        self.assertFalse(persisted["duplicate"])
        self.port.close()                                      # consumer missed delivery while offline
        self.port = self.open()                                # reopen the same G2 database
        pending = pending_notifications(self.port, self.scope, coordinator_ref="local-runner")
        self.assertEqual(len(pending), 1)
        ack = acknowledge_notification(
            self.port, self.scope, notification_id="missed-2", coordinator_ref="local-runner",
            acknowledgement_id="ack-2", delivery_ref="local-consumer-2",
            acknowledged_at="2026-12-25T23:15:00Z",
        )
        self.assertEqual(ack["state"], "DELIVERED")
        self.assertFalse(ack["duplicate"])
        self.assertEqual(pending_notifications(self.port, self.scope, coordinator_ref="local-runner"), [])
        self.assertTrue(persist_notification(
            self.port, self.scope, notification_id="missed-2", coordinator_ref="local-runner",
            run_id="run-2", task_id="task-5", status="FAILED", evidence=[],
            error_class="RuntimeError",
        )["duplicate"])
        self.assertTrue(acknowledge_notification(
            self.port, self.scope, notification_id="missed-2", coordinator_ref="local-runner",
            acknowledgement_id="ack-2", delivery_ref="local-consumer-2",
            acknowledged_at="2026-12-25T23:15:00Z",
        )["duplicate"])

    def test_missed_notification_replays_after_reopen_and_ack_is_idempotent(self):
        persist_notification(
            self.port, self.scope, notification_id="missed-1", coordinator_ref="local-runner",
            run_id="run-1", task_id="task-4", status="FAILED", evidence=[],
            error_class="RuntimeError",
        )
        self.port.close()                               # simulated consumer/process restart before delivery
        self.port = self.open()
        pending = pending_notifications(self.port, self.scope, coordinator_ref="local-runner")
        self.assertEqual([row["packet"]["payload"]["notification_id"] for row in pending], ["missed-1"])
        ack = acknowledge_notification(
            self.port, self.scope, notification_id="missed-1", coordinator_ref="local-runner",
            acknowledgement_id="ack-1", delivery_ref="local-consumer-1",
            acknowledged_at="2026-12-25T23:00:00Z",
        )
        self.assertEqual(ack, {"notification_id": "missed-1", "state": "DELIVERED", "duplicate": False})
        self.assertEqual(pending_notifications(self.port, self.scope, coordinator_ref="local-runner"), [])
        replay = acknowledge_notification(
            self.port, self.scope, notification_id="missed-1", coordinator_ref="local-runner",
            acknowledgement_id="ack-1", delivery_ref="local-consumer-1",
            acknowledged_at="2026-12-25T23:00:00Z",
        )
        self.assertTrue(replay["duplicate"])
        with self.assertRaises(NotificationConflict):
            acknowledge_notification(
                self.port, self.scope, notification_id="missed-1", coordinator_ref="local-runner",
                acknowledgement_id="ack-other", delivery_ref="other",
                acknowledged_at="2026-12-25T23:00:01Z",
            )


if __name__ == "__main__":
    unittest.main()
