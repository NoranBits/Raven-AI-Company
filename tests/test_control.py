"""Budget and task rules, driven by the repository's own fixture catalog."""
import json
from pathlib import Path
import unittest

from raven_core.budget import FLOWS, Ledger, LedgerError, estimate, rate_guard
from raven_core.tasks import RECONFIRM, TaskError, compile_tasks, move, ready, verification

ROOT = Path(__file__).resolve().parents[1]
CASES = {c["id"]: c for c in json.loads(
    (ROOT / "Architecture/Regression-Fixtures.json").read_text(encoding="utf-8"))["cases"]}


def fixture(name):
    return CASES[name]["input"], CASES[name]["expected"]


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.count = 0
        self.ledger = Ledger(project_id="p", run_id="r", resource_key="tokens", unit="token", max_depth=3)

    def do(self, kind, **fields):
        self.count += 1
        return self.ledger.apply({"event_id": f"e{self.count}", "utc": "2026-01-01T00:00:00Z", "type": kind, **fields})

    def open(self, name, cap, parent=None, agent=None, **fields):
        ids = {"reservation_id": name, "task_id": f"t-{name}", "agent_id": agent or f"a-{name}", "attempt_id": "1",
               "revision": "r1", "cap": cap, **fields}
        if parent:
            return self.do("RESERVE", parent_reservation_id=parent, **ids)
        return self.do("GRANT", approval_ref="owner", **ids)

    def spend(self, name, amount):
        return self.do("USAGE", reservation_id=name, call_id=f"c{self.count}", actual=amount)

    def settle(self, name, **fields):
        self.do("STOP", reservation_id=name, reason="TEST_VERIFIED_STOP")
        return self.do("SETTLE", reservation_id=name, stop_evidence="stopped", **fields)

    def test_conservation(self):
        given, expected = fixture("budget.conserve")
        self.open("root", given["root"], protected=given["protected"])
        self.spend("root", given["own_consumed"])
        for number, cap in enumerate(given["child_reserved"]):
            self.open(f"child{number}", cap, "root")
        now = self.ledger.snapshot("root")
        self.assertEqual(now["available"], expected["unallocated"])
        self.assertEqual(sum(now[f] for f in FLOWS), expected["total"])

    def test_overallocation_is_denied_without_change(self):
        given, expected = fixture("budget.deny_overallocation")
        self.open("root", given["available"])
        before = {f: self.ledger.snapshot("root")[f] for f in FLOWS}
        self.assertEqual(self.open("child", given["requested"], "root")["decision"], expected["decision"])
        self.assertEqual({f: self.ledger.snapshot("root")[f] for f in FLOWS}, before)
        self.assertEqual(self.do("HOLD", reservation_id="root", call_id="x", amount=3001)["decision"], "DENY")

    def test_settlement_counts_once(self):
        given, expected = fixture("budget.settle_once")
        self.open("root", 10000)
        self.open("child", given["reserved"], "root")
        self.spend("child", given["actual"])
        self.do("STOP", reservation_id="child", reason="TEST_VERIFIED_STOP")
        event = {"event_id": given["settlement_id"], "utc": "2026-01-01T00:00:00Z", "type": "SETTLE",
                 "reservation_id": "child", "stop_evidence": "stopped"}
        first, again = self.ledger.apply(event), self.ledger.apply(event)
        self.assertEqual((first["spent"], first["released"]), (expected["spent"], expected["released"]))
        self.assertTrue(again["duplicate"])
        self.assertEqual(self.ledger.snapshot("root")["available"], 10000 - expected["spent"])
        with self.assertRaises(LedgerError):
            self.ledger.apply({**event, "stop_evidence": "other"})

    def test_nested_settlement(self):
        given, expected = fixture("budget.nested_settlement")
        self.open("root", given["root_cap"], protected=given["root_protected"])
        self.spend("root", given["root_own"])
        self.open("a", given["child_a_cap"], "root")
        self.open("b", given["child_b_cap"], "root")
        self.spend("a", given["child_a_own"])
        self.open("g", given["grandchild_cap"], "a")
        self.spend("g", given["grandchild_spent"])
        self.assertEqual(self.settle("a")["reasons"], ["ACTIVE_CHILDREN"])
        self.settle("g")
        done = self.settle("a")
        root = self.ledger.snapshot("root")
        self.assertEqual((done["spent"], done["released"]),
                         (expected["child_a_final_spent"], expected["child_a_returned"]))
        self.assertEqual(root["own_accounted_spend"] + root["settled_child_accounted_spend"],
                         expected["root_accounted_spent"])
        self.assertEqual((root["active_child_reserved"], root["available"], sum(root[f] for f in FLOWS)),
                         (expected["root_active_child_reserved"], expected["root_available"], expected["root_total"]))

    def test_unknown_usage_keeps_the_hold(self):
        given, expected = fixture("budget.unknown_hold")
        self.open("root", 5000)
        self.open("child", given["reservation"], "root")
        self.do("HOLD", reservation_id="child", call_id="c", amount=given["inflight_call_reserved"])
        self.do("USAGE", reservation_id="child", call_id="c", actual=given["usage"])
        self.assertEqual(self.settle("child")["settlement"], expected["settlement"])
        now = self.ledger.snapshot("child")
        self.assertEqual((now["observed_own_usage"], now["usage_status"], now["inflight_call_reserved"], now["available"]),
                         (expected["observed_usage"], expected["usage_status"], expected["held"], expected["available"]))
        self.do("USAGE", reservation_id="child", call_id="c", actual=250)
        self.assertEqual(self.settle("child")["released"], 750)

    def test_same_call_from_several_sources(self):
        given, expected = fixture("budget.duplicate_usage_sources")
        self.open("root", given["reservation"])
        for source in ("provider_call_usage", "provider_snapshot_same_call", "ccusage_import_same_call"):
            self.do("USAGE", reservation_id="root", call_id="same", actual=given[source])
        now = self.ledger.snapshot("root")
        self.assertEqual((now["own_accounted_spend"], now["available"]),
                         (expected["accounted_spent"], expected["available"]))
        self.assertEqual(self.do("USAGE", reservation_id="root", call_id="same", actual=301)["status"], "CONFLICT")
        self.assertEqual(self.ledger.snapshot("root")["state"], "BLOCKED")

    def test_agent_and_subtree_queries(self):
        given, expected = fixture("budget.query_agent_and_subtree")
        self.open("root", 5000)
        self.open("child", 2000, "root", agent="same")
        self.open("grandchild", 1000, "child", agent="same")
        for name, amount in (("root", "parent_own"), ("child", "child_own"), ("grandchild", "grandchild_own")):
            self.spend(name, given[amount])
        self.settle("grandchild")
        self.settle("child")
        self.assertEqual(self.ledger.subtree("root")["own_spend_total"], expected["parent_subtree_total"])
        self.assertEqual(self.ledger.subtree("child")["own_spend_total"], expected["child_subtree_total"])
        self.assertEqual(self.ledger.agent_total("same"), expected["child_agent_own_total"])
        root = self.ledger.snapshot("root")
        self.assertEqual(root["own_accounted_spend"] + root["settled_child_accounted_spend"], expected["root_total"])

    def test_overrun_is_recorded_and_blocks_new_work(self):
        self.open("root", 1000)
        self.open("child", 100, "root")
        self.do("HOLD", reservation_id="child", call_id="c", amount=100)
        self.do("USAGE", reservation_id="child", call_id="c", actual=130)
        self.assertEqual(self.ledger.snapshot("child")["own_accounted_spend"], 130)
        self.assertEqual(self.ledger.incidents("child")["overrun"], 30)
        self.assertEqual(self.do("HOLD", reservation_id="child", call_id="d", amount=0)["decision"], "DENY")
        self.assertEqual(self.settle("child")["reasons"], ["INCIDENT_NOT_RECONCILED"])
        self.settle("child", reconciliation_ref="owner")
        self.assertEqual(self.ledger.snapshot("root")["available"], 870)

    def test_stop_keeps_the_reservation(self):
        given, expected = fixture("budget.usage_rate_guard")
        verdict = rate_guard(measured_delta=given["measured_delta"], elapsed_seconds=given["elapsed_seconds"],
                             limit_per_second=given["configured_rate_guard_per_second"])
        self.assertEqual(verdict["rate_anomaly"], expected["rate_anomaly"])
        self.assertTrue(rate_guard(measured_delta=None, elapsed_seconds=1, limit_per_second=1)["pause_new_spend"])
        self.open("root", 5000)
        self.open("child", given["remaining_reservation"], "root")
        self.do("STOP", reservation_id="child", reason=verdict["reason"])
        self.assertEqual(self.do("HOLD", reservation_id="child", call_id="c", amount=1)["decision"], "DENY")
        self.assertEqual(self.ledger.snapshot("root")["active_child_reserved"],
                         given["remaining_reservation"])
        self.assertEqual(self.do("SETTLE", reservation_id="child")["reasons"], ["STOP_NOT_VERIFIED"])

    def test_protected_reserve_needs_release_approval(self):
        self.open("root", 1000)
        self.open("child", 100, "root", protected=40)
        self.assertEqual(self.settle("child")["reasons"], ["PROTECTED_RELEASE_NOT_APPROVED"])
        self.assertEqual(self.settle("child", protected_release_ref="owner")["released"], 100)

    def test_depth_limit_and_stale_sequence(self):
        given, expected = fixture("structure.depth_stop")
        self.open("d0", 100)
        for depth in range(1, given["max_depth"] + 1):
            self.open(f"d{depth}", 100, f"d{depth - 1}")
        self.assertEqual(self.open("deeper", 1, f"d{given['depth']}")["decision"], expected["decision"])
        self.assertNotIn("deeper", self.ledger.accounts)
        with self.assertRaises(LedgerError):
            self.ledger.apply({"event_id": "z", "utc": "u", "type": "STOP", "reservation_id": "d0", "reason": "x"},
                              expected_sequence=0)

    def test_active_child_cannot_be_settled_from_a_claim_alone(self):
        self.open("root", 1000)
        self.open("child", 100, "root")
        result = self.do("SETTLE", reservation_id="child", stop_evidence="claimed")
        self.assertEqual(result["reasons"], ["NOT_STOPPING"])
        self.assertEqual(self.ledger.snapshot("root")["active_child_reserved"], 100)

    def test_replay_and_contract_shape(self):
        self.open("root", 1000)
        self.open("child", 400, "root")
        self.spend("child", 90)
        self.settle("child")
        again = Ledger(project_id="p", run_id="r", resource_key="tokens", unit="token", max_depth=3)
        for event in self.ledger.log:
            again.apply(event)
        schema = json.loads((ROOT / "Organization/contracts/Budget-Ledger.json").read_text(encoding="utf-8"))
        for name in ("root", "child"):
            self.assertEqual(again.snapshot(name), self.ledger.snapshot(name))
            self.assertLessEqual(set(schema["required"]), set(again.snapshot(name)))
            self.assertLessEqual(set(again.snapshot(name)), set(schema["properties"]))

    def test_estimate_ignores_incomparable_samples(self):
        given, expected = fixture("budget.central_estimator")
        kind = {"task_class": given["task_class"], "unit": given["unit"]}
        rows = [{**kind, "accepted": True, "amount": a} for a in given["comparable_accepted_samples"]]
        noise = [{**rows[0], "unit": "credit", "amount": given["incompatible_credit_sample"]},
                 {**rows[0], "amount": given["unknown_usage_sample"]}, {**rows[0], "accepted": False}]
        limits = {"minimum_samples": given["configured_minimum_samples"],
                  "available": given["root_available"] - given["protected_reserve"]}
        result = estimate(rows + noise, **kind, **limits)
        self.assertEqual((result["samples"], result["median"], result["status"]),
                         (expected["accepted_comparable_samples"], expected["median_tokens"], "ESTIMATED"))
        self.assertEqual(estimate(rows[:2], **kind, **limits)["status"], "UNKNOWN")


class TaskTests(unittest.TestCase):
    def test_decomposition_and_dependencies(self):
        given, expected = fixture("ceo.decompose")
        self.assertEqual(compile_tasks(given["tasks"], max_depth=1), ["index", "search"])
        self.assertEqual(ready(given["tasks"], {}), expected["ready"])
        self.assertEqual(ready(given["tasks"], {"index": "PASS"}), ["search"])
        self.assertEqual(ready(given["tasks"], {"index": "FAIL"}), [])

    def test_invalid_graphs_are_refused(self):
        given, expected = fixture("ceo.cycle")
        chain = [{"id": "a"}, {"id": "b", "parent_id": "a"}, {"id": "c", "parent_id": "b"}]
        for tasks, reason in ((given["tasks"], expected["status"]), (chain, "STOP_DEPTH"),
                              ([{"id": "a", "parent_id": "a"}], "INVALID_DAG"),
                              ([{"id": "a", "depends_on": ["x"]}], "UNKNOWN_REFERENCE"),
                              ([{"id": "a"}, {"id": "a"}], "DUPLICATE_TASK")):
            with self.assertRaisesRegex(TaskError, reason):
                compile_tasks(tasks, max_depth=1)

    def test_pass_and_resume_need_proof(self):
        with self.assertRaises(TaskError):
            move("VERIFYING", "PASS")
        self.assertEqual(move("VERIFYING", "PASS", verification={"status": "VERIFIED"}), "PASS")
        with self.assertRaises(TaskError):
            move("PAUSED", "READY", reconfirmed=RECONFIRM[:-1])
        self.assertEqual(move("PAUSED", "READY", reconfirmed=RECONFIRM), "READY")
        with self.assertRaises(TaskError):
            move("FAIL", "READY")

    def test_verification_follows_revision_and_dependencies(self):
        good = {"test_id": "x", "revision": "r1", "dependencies": "d1", "passed": True, "ref": "log-1"}

        def status(evidence, revision="r1", dependencies="d1", tests=("x",)):
            return verification(revision=revision, dependencies=dependencies, expected_tests=tests,
                                evidence=evidence)["status"]
        self.assertEqual(status([good]), CASES["proof.matching_revision"]["expected"]["status"])
        self.assertEqual(status([good], revision="r2"), CASES["proof.wrong_revision"]["expected"]["status"])
        self.assertEqual(status([good], dependencies="d2"),
                         CASES["proof.dependency_changed"]["expected"]["verification_status"])
        self.assertEqual(status([]), CASES["proof.running_not_verified"]["expected"]["verification_status"])
        self.assertEqual(status([good, {**good, "passed": False}]), "FAILED")
        self.assertEqual(status([good], tests=("x", "y")), "PARTIAL")


if __name__ == "__main__":
    unittest.main()
