"""Pure controller decisions against the repository's existing G5 fixtures."""
import json
from pathlib import Path
import unittest

from raven_core.control import (device_decision, lease_decision, progress_guard, replay_outbox,
                                repeat_signature_decision)

ROOT = Path(__file__).resolve().parents[1]
CASES = {c["id"]: c for c in json.loads(
    (ROOT / "Architecture/Regression-Fixtures.json").read_text(encoding="utf-8"))["cases"]}


class ControlRuntimeTests(unittest.TestCase):
    def test_heartbeat_without_progress_fixture(self):
        case = CASES["runtime.heartbeat_without_progress"]
        got = progress_guard(**case["input"])
        for field in ("state", "reason", "new_dispatches", "lease_retained", "reservation_retained"):
            self.assertEqual(got[field], case["expected"][field])
        self.assertTrue(got["stop_request_required"])
        self.assertFalse(got["dispatch_allowed"])

    def test_repeated_stalled_candidate_fixture(self):
        case = CASES["runtime.repeat_stop"]
        got = repeat_signature_decision(**case["input"])
        self.assertEqual(got, case["expected"])

    def test_heartbeat_or_fingerprint_does_not_fake_progress_or_release(self):
        lost = progress_guard(heartbeat_fresh=False, meaningful_progress_age_seconds=0,
                              allowed_no_progress_seconds=10, same_candidate_fingerprint=False)
        changed = progress_guard(heartbeat_fresh=True, meaningful_progress_age_seconds=11,
                                 allowed_no_progress_seconds=10, same_candidate_fingerprint=False)
        confirmed = progress_guard(heartbeat_fresh=True, meaningful_progress_age_seconds=11,
                                   allowed_no_progress_seconds=10, same_candidate_fingerprint=True,
                                   stop_confirmed=True)
        self.assertEqual((lost["state"], lost["reason"]), ("STOPPING", "HEARTBEAT_LOST"))
        self.assertEqual(changed["state"], "RUNNING")
        self.assertEqual(confirmed["state"], "STOPPED")
        self.assertTrue(confirmed["lease_retained"])
        self.assertTrue(confirmed["reservation_retained"])

    def test_device_selection_and_offline_fixture(self):
        case = CASES["devices.select_capability"]
        self.assertEqual(device_decision(case["input"]["required_tool"], case["input"]["devices"])["selected"],
                         case["expected"]["selected"])
        case = CASES["devices.offline_lease"]
        got = device_decision(case["input"]["required_tool"], case["input"]["devices"])
        self.assertEqual((got["status"], got["dispatches"]),
                         (case["expected"]["status"], case["expected"]["dispatches"]))

    def test_live_lease_conflict_does_not_change_writer(self):
        case = CASES["workshop.lease_conflict"]["input"]
        got = lease_decision(resource=case["resource"], current_writer=case["current_writer"],
                             requested_writer=case["requested_writer"], lease_active=case["lease_active"])
        self.assertEqual(got, CASES["workshop.lease_conflict"]["expected"])

    def test_disconnected_outbox_replays_one_alert_after_reconnect(self):
        case = CASES["runtime.notification_replay"]
        event = {"sequence": case["input"]["outbox_sequence"],
                 "incident_id": case["input"]["incident_id"], "committed": case["input"]["committed"],
                 "stop_verified": False}
        disconnected = replay_outbox([event, dict(event)], consumer_checkpoint=case["input"]["consumer_checkpoint"],
                                     connected=False)
        self.assertTrue(disconnected["recover_incident_from_outbox"])
        self.assertEqual(disconnected["consumer_checkpoint"], 9)
        self.assertEqual(disconnected["accepted_alerts_after_reconnect"], 0)
        reconnected = replay_outbox([event, dict(event)],
                                    consumer_checkpoint=disconnected["consumer_checkpoint"],
                                    connected=True, accepted_ids=disconnected["accepted_incident_ids"])
        self.assertEqual(reconnected["accepted_alerts_after_reconnect"],
                         case["expected"]["accepted_alerts_after_reconnect"])
        self.assertEqual(reconnected["new_ai_calls_for_polling"],
                         case["expected"]["new_ai_calls_for_polling"])
        self.assertEqual(reconnected["unverified_stop_releases"],
                         case["expected"]["unverified_stop_releases"])
        replayed = replay_outbox([event], consumer_checkpoint=reconnected["consumer_checkpoint"],
                                 connected=True, accepted_ids=reconnected["accepted_incident_ids"])
        self.assertEqual(replayed["accepted_alerts_after_reconnect"], 0)

    def test_outbox_gap_does_not_advance_cursor(self):
        result = replay_outbox([{"sequence": 12, "incident_id": "later", "committed": True}],
                               consumer_checkpoint=9, connected=True)
        self.assertEqual(result["consumer_checkpoint"], 9)
        self.assertEqual(result["accepted_alerts_after_reconnect"], 0)


if __name__ == "__main__":
    unittest.main()
