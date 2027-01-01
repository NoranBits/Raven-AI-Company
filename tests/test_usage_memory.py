"""Usage and evaluation records: deterministic aggregation tests, plus live persistence through the G2 port.

Unit tests need no server. Live tests are skipped (BLOCKED) without RAVEN_SURREAL_URL/USER/PASS and the SDK.
"""
import os
import unittest
import uuid
from copy import deepcopy
from pathlib import Path

from raven_memory.usage import aggregate, cost_per_accepted, evaluation_packet, usage_packets

RUN_JOURNAL = Path(__file__).resolve().parent.parent / ".raven" / "runs" / "g2-measure-1" / "bootstrap.jsonl"


def call(rid, model="m1", value=100, inp=10, out=5, provider="copilot",
         kind="persisted_call_usage", session_id="s1", run_id="r", revision="rev"):
    return {"record_id": rid, "event_kind": kind, "provider": provider, "model_id": model,
            "cost": {"value": value, "unit": "nano_aiu"}, "tokens": {"input": inp, "output": out,
            "cache_read": None, "cache_write": None, "reasoning": None},
            "scope": {"project": "p", "revision": revision, "run_id": run_id, "session_id": session_id,
                      "stream_id": "stream1", "provider_account_ref": "account1"}}


def series(groups, *, model="m1", kind="persisted_call_usage"):
    return groups[f"copilot/{model}"]["event_series"][kind]


class AggregationTests(unittest.TestCase):
    def test_positive_sums_per_model(self):
        got = aggregate([call("a", value=100, inp=10), call("b", value=50, inp=20), call("c", model="m2", value=7)])
        self.assertEqual(got["copilot/m1"]["events"], 2)
        self.assertEqual(got["copilot/m1"]["cost_nano_aiu"]["known_sum"], 150)
        self.assertEqual(series(got)["cost_nano_aiu"]["known_sum"], 150)
        self.assertEqual(series(got)["tokens"]["input"]["known_sum"], 30)
        self.assertEqual(series(got, model="m2")["events"], 1)

    def test_duplicates_are_counted_once(self):
        self.assertEqual(series(aggregate([call("a"), call("a")]))["events"], 1)

    def test_costs_keep_provider_accounts_and_units_separate(self):
        records = [
            call("a", value=100),
            call("b", value=25, session_id="s2"),
            call("c", value=7, session_id="s3"),
        ]
        records[1]["scope"]["provider_account_ref"] = "account2"
        records[2]["cost"] = {"unit": "usd_micros", "value": 7}

        totals = aggregate(records)["copilot/m1"]

        self.assertEqual(totals["cost_by_account_unit"], {
            "account1": {
                "nano_aiu": {"known_sum": 100, "unknown_count": 0},
                "usd_micros": {"known_sum": 7, "unknown_count": 0},
            },
            "account2": {"nano_aiu": {"known_sum": 25, "unknown_count": 0}},
        })
        self.assertEqual(totals["cost_nano_aiu"], {"known_sum": None, "unknown_count": 3})

    def test_cost_per_accepted_pools_one_account_and_unit_across_models(self):
        records = [call("a", model="m1", value=100), call("b", model="m2", value=50)]

        result = cost_per_accepted(records, accepted=3)

        self.assertEqual(result["nano_aiu_per_accepted"], 50)

    def test_cost_per_accepted_rejects_ambiguous_account_or_unit(self):
        account_mismatch = [call("a", model="m1", value=100), call("b", model="m2", value=50)]
        account_mismatch[1]["scope"]["provider_account_ref"] = "account2"

        missing_account = [call("a", model="m1", value=100), call("b", model="m2", value=50)]
        missing_account[1]["scope"].pop("provider_account_ref")

        unit_mismatch = [call("a", model="m1", value=100), call("b", model="m2", value=50)]
        unit_mismatch[1]["cost"]["unit"] = "usd_micros"

        for records in (account_mismatch, missing_account, unit_mismatch):
            with self.subTest(records=records):
                self.assertEqual(
                    cost_per_accepted(records, accepted=3)["nano_aiu_per_accepted"],
                    "UNKNOWN",
                )

    def test_cost_per_accepted_keeps_provider_dimension_when_account_refs_collide(self):
        records = [call("a", model="m1", value=10, provider="copilot"),
                   call("b", model="m2", value=20, provider="claude")]

        got = aggregate(records)

        self.assertEqual(got["copilot/m1"]["cost_nano_aiu"]["known_sum"], 10)
        self.assertEqual(got["claude/m2"]["cost_nano_aiu"]["known_sum"], 20)
        self.assertEqual(cost_per_accepted(records, accepted=1)["nano_aiu_per_accepted"], "UNKNOWN")

    def test_cost_per_accepted_requires_known_provider_and_account(self):
        records = [call("a", value=10)]
        missing_provider = deepcopy(records)
        missing_provider[0].pop("provider")
        invalid_provider = deepcopy(records)
        invalid_provider[0]["provider"] = "UNKNOWN"
        missing_account = deepcopy(records)
        missing_account[0]["scope"].pop("provider_account_ref")
        invalid_account = deepcopy(records)
        invalid_account[0]["scope"]["provider_account_ref"] = True

        for candidate in (missing_provider, invalid_provider, missing_account, invalid_account):
            with self.subTest(candidate=candidate):
                self.assertEqual(cost_per_accepted(candidate, accepted=1)["nano_aiu_per_accepted"],
                                 "UNKNOWN")

    def test_invalid_cost_values_remain_unknown_without_changing_raw_records(self):
        for value in (True, -10, float("nan"), float("inf"), "10"):
            with self.subTest(value=value):
                records = [call("valid", value=5), call("invalid", value=value)]
                before = deepcopy(records)

                got = aggregate(records)["copilot/m1"]

                self.assertEqual(got["cost_nano_aiu"], {"known_sum": 5, "unknown_count": 1})
                self.assertEqual(got["cost_by_account_unit"]["account1"]["nano_aiu"],
                                 {"known_sum": 5, "unknown_count": 1})
                self.assertEqual(cost_per_accepted(records, accepted=1)["nano_aiu_per_accepted"],
                                 "UNKNOWN")
                self.assertEqual(records, before)

    def test_zero_cost_is_known(self):
        records = [call("free", value=0)]
        got = aggregate(records)["copilot/m1"]
        self.assertEqual(got["cost_nano_aiu"], {"known_sum": 0, "unknown_count": 0})
        self.assertEqual(cost_per_accepted(records, accepted=1)["nano_aiu_per_accepted"], 0)

    def test_snapshots_never_count_as_incremental(self):
        snap = call("s", kind="session_cost", value=10**12)
        got = aggregate([snap, call("a", value=5)])
        self.assertEqual(series(got)["cost_nano_aiu"]["known_sum"], 5)
        self.assertEqual(len(got), 1)

    def test_call_and_compaction_series_remain_separate(self):
        calls = [call("a", value=100), call("b", value=200)]
        compaction = call("c", kind="compaction_usage", value=25)
        got = aggregate([*calls, compaction, call("snapshot", kind="session_cost", value=9999)])
        self.assertEqual(series(got)["events"], 2)
        self.assertEqual(series(got)["cost_nano_aiu"]["known_sum"], 300)
        self.assertEqual(got["copilot/m1"]["cost_nano_aiu"]["known_sum"], 325)
        self.assertEqual(series(got, kind="compaction_usage")["events"], 1)
        self.assertEqual(series(got, kind="compaction_usage")["cost_nano_aiu"]["known_sum"], 25)
        self.assertEqual(cost_per_accepted([*calls, compaction], accepted=1)["nano_aiu_per_accepted"], 325)

    def test_accounting_windows_do_not_merge(self):
        got = aggregate([
            call("a", value=10, session_id="session-a"),
            call("b", value=20, session_id="session-b"),
        ])["copilot/m1"]["accounting_windows"]
        self.assertEqual(len(got), 2)
        self.assertEqual(sorted(w["persisted_call_usage"]["cost_nano_aiu"]["known_sum"] for w in got.values()),
                         [10, 20])

    def test_unscoped_events_are_not_merged(self):
        first, second = call("a", value=10), call("b", value=20)
        first.pop("scope")
        second.pop("scope")
        got = aggregate([first, second])["copilot/m1"]["accounting_windows"]
        self.assertEqual(len(got), 2)
        self.assertTrue(all(window.startswith("UNKNOWN:") for window in got))

    def test_missing_values_are_unknown_not_zero(self):
        got = aggregate([call("a", value=None), call("b", value=40)])
        cost = series(got)["cost_nano_aiu"]
        self.assertEqual((cost["known_sum"], cost["unknown_count"]), (40, 1))
        self.assertEqual(cost_per_accepted([call("a", value=None)], accepted=1)["nano_aiu_per_accepted"], "UNKNOWN")

    def test_boundaries_empty_and_no_acceptance(self):
        self.assertEqual(aggregate([]), {})
        self.assertEqual(cost_per_accepted([call("a")], accepted=0)["nano_aiu_per_accepted"], "UNKNOWN")
        self.assertEqual(cost_per_accepted([call("a", value=300)], accepted=3)["nano_aiu_per_accepted"], 100)

    def test_packets_are_deterministic_and_deduplicated(self):
        records = [call("a"), call("a"), call("b")]
        first = usage_packets(records, project="p", run_id="r", revision="rev")
        second = usage_packets(records, project="p", run_id="r", revision="rev")
        self.assertEqual(len(first), 2)
        self.assertEqual([p["version_id"] for p in first], [p["version_id"] for p in second])

    def test_packets_reject_conflicting_duplicate_ids(self):
        first = call("same", value=100)
        conflict = call("same", value=101)

        with self.assertRaisesRegex(ValueError, "Conflicting duplicate usage record"):
            usage_packets([first, conflict], project="p", run_id="r", revision="rev")

    def test_packets_reject_scope_mismatch(self):
        for field, value in (("project", "other"), ("run_id", "other"), ("revision", "other")):
            with self.subTest(field=field):
                record = call("scoped")
                record["scope"][field] = value
                with self.assertRaisesRegex(ValueError, "does not match supplied"):
                    usage_packets([record], project="p", run_id="r1", revision="rev")

    def test_observation_clock_does_not_break_replay_identity(self):
        first = call("stable")
        first["observed_at_utc"] = "collector-time-1"
        first["host_event"] = {"event_at_utc": "2026-12-25T00:00:00Z"}
        again = {**first, "observed_at_utc": "collector-time-2"}
        p1 = usage_packets([first], project="p", run_id="r", revision="rev")[0]
        p2 = usage_packets([again], project="p", run_id="r", revision="rev")[0]
        self.assertEqual(p1["version_id"], p2["version_id"])
        self.assertEqual(p1["payload"]["observed_at_utc"], "2026-12-25T00:00:00Z")

    def test_evaluation_without_evidence_is_unknown(self):
        ok = evaluation_packet(project="p", run_id="r", revision="rev", name="g2", outcome="PASS",
                               evidence=["e1"], measures={"tests": 13})
        none = evaluation_packet(project="p", run_id="r", revision="rev", name="g2b", outcome="PASS",
                                 evidence=[], measures={})
        self.assertEqual(ok["status"], "VERIFIED")
        self.assertEqual(none["status"], "UNKNOWN")


LIVE = all(os.environ.get(k) for k in ("RAVEN_SURREAL_URL", "RAVEN_SURREAL_USER", "RAVEN_SURREAL_PASS"))
try:
    from raven_core.journal import Journal
    from raven_memory.surreal_port import SurrealMemoryPort
    SDK_OK = True
except ImportError:
    SDK_OK = False


@unittest.skipUnless(LIVE and SDK_OK, "BLOCKED: needs the loopback server and SDK")
class LiveUsagePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.db_name = "u_" + uuid.uuid4().hex[:12]
        self.port = self.open()

    def open(self):
        return SurrealMemoryPort(os.environ["RAVEN_SURREAL_URL"], "raven_g2", self.db_name,
                                 os.environ["RAVEN_SURREAL_USER"], os.environ["RAVEN_SURREAL_PASS"])

    def tearDown(self):
        self.port.db.query(f"REMOVE DATABASE {self.db_name}").execute()
        self.port.close()

    def persist(self, port, packets):
        new = 0
        for p in packets:
            if port.request_receipt("usage:" + p["logical_id"]) is None:
                new += 1
            port.commit(p, request_id="usage:" + p["logical_id"])
        return new

    def test_persist_replay_and_reopen_on_synthetic_records(self):
        packets = usage_packets([call("a", value=100), call("b", value=50)], project="p", run_id="r", revision="rev")
        self.assertEqual(self.persist(self.port, packets), 2)
        self.assertEqual(self.persist(self.port, packets), 0)  # replay after restart: nothing new
        self.port.close()
        self.port = self.open()                                # reopen in a new connection
        rows = self.port._rows("SELECT VALUE version_id FROM record_version")
        self.assertEqual(len(rows), 2)

    @unittest.skipUnless(RUN_JOURNAL.exists(), "BLOCKED: the G0 run journal is not present")
    def test_real_g0_journal_records_persist_once(self):
        entries = Journal(RUN_JOURNAL, project="raven-g2", run_id="g2-measure-1").entries()
        records = [r for e in entries for r in e.get("records", ())]
        packets = usage_packets(records, project="raven-g2", run_id="g2-measure-1", revision="6b2dadf")
        self.assertGreater(len(packets), 0)
        self.persist(self.port, packets)
        self.assertEqual(self.persist(self.port, packets), 0)


if __name__ == "__main__":
    unittest.main()
