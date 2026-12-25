"""Usage and evaluation records: deterministic aggregation tests, plus live persistence through the G2 port.

Unit tests need no server. Live tests are skipped (BLOCKED) without RAVEN_SURREAL_URL/USER/PASS and the SDK.
"""
import os
import unittest
import uuid
from pathlib import Path

from raven_memory.usage import aggregate, cost_per_accepted, evaluation_packet, usage_packets

RUN_JOURNAL = Path(__file__).resolve().parent.parent / ".raven" / "runs" / "g2-measure-1" / "bootstrap.jsonl"


def call(rid, model="m1", value=100, inp=10, out=5, provider="copilot", kind="persisted_call_usage"):
    return {"record_id": rid, "event_kind": kind, "provider": provider, "model_id": model,
            "cost": {"value": value, "unit": "nano_aiu"}, "tokens": {"input": inp, "output": out,
            "cache_read": None, "cache_write": None, "reasoning": None}}


class AggregationTests(unittest.TestCase):
    def test_positive_sums_per_model(self):
        got = aggregate([call("a", value=100, inp=10), call("b", value=50, inp=20), call("c", model="m2", value=7)])
        self.assertEqual(got["copilot/m1"]["cost_nano_aiu"]["known_sum"], 150)
        self.assertEqual(got["copilot/m1"]["tokens"]["input"]["known_sum"], 30)
        self.assertEqual(got["copilot/m2"]["events"], 1)

    def test_duplicates_are_counted_once(self):
        self.assertEqual(aggregate([call("a"), call("a")])["copilot/m1"]["events"], 1)

    def test_snapshots_never_count_as_incremental(self):
        snap = call("s", kind="session_cost", value=10**12)
        self.assertEqual(aggregate([snap, call("a", value=5)])["copilot/m1"]["cost_nano_aiu"]["known_sum"], 5)

    def test_missing_values_are_unknown_not_zero(self):
        got = aggregate([call("a", value=None), call("b", value=40)])
        cost = got["copilot/m1"]["cost_nano_aiu"]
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
