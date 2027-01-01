import json
from pathlib import Path
import tempfile
import unittest

from raven_core.journal import Journal, JournalError
from raven_telemetry.lifecycle import LifecycleError, collect, finish, report, start
from raven_telemetry.usage import Scope, normalize

SCOPE = Scope(project="raven", revision="r1", run_id="run1", task_id="t1", session_id="s1", stream_id="session-events")


def usage(seq, nano, *, session="s1", model="m1", uncached=10, read=80, write=10, out=5):
    return {"type": "session.usage_record", "id": f"env-{seq}", "timestamp": "2026-01-01T00:00:00Z", "data": {"usage": {
        "accounting": {"sourceSessionId": session, "sequence": seq, "usageId": f"{session}/" + "x" * 300 + str(seq)},
        "model": model, "inputTokens": uncached + read + write, "outputTokens": out, "cacheReadTokens": read,
        "cacheWriteTokens": write, "reasoningTokens": 1, "duration": 12,
        "copilotUsage": {"totalNanoAiu": nano, "tokenDetails": [
            {"tokenType": "input", "tokenCount": uncached}, {"tokenType": "cache_read", "tokenCount": read},
            {"tokenType": "cache_write", "tokenCount": write}, {"tokenType": "output", "tokenCount": out}]}}}}


def checkpoint(ident, nano):
    return {"type": "session.usage_checkpoint", "id": ident, "data": {"totalNanoAiu": nano, "totalPremiumRequests": 1}}


COMPACTION = {"type": "session.compaction_complete", "id": "c1", "data": {
    "summaryContent": "PRIVATE-SUMMARY", "compactionTokensUsed": {"model": "m1", "inputTokens": 9, "outputTokens": 2,
                                                                  "copilotUsage": {"totalNanoAiu": 7}}}}
START = {"type": "session.start", "id": "e0", "data": {"sessionId": "s1"}}
PRIVATE = {"type": "user.message", "id": "u1", "data": {"content": "PRIVATE-TEXT session.usage_record"}}


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.log = Path(self.dir.name) / "events.jsonl"
        self.journal = Journal(Path(self.dir.name) / "runs" / "run1" / "bootstrap.jsonl", project="raven", run_id="run1")
        self.log.write_bytes(b"")

    def write(self, *events, tail=b""):
        with self.log.open("ab") as stream:
            for event in events:
                stream.write(json.dumps(event, separators=(",", ":")).encode() + b"\n")
            stream.write(tail)

    def begin(self, *events):
        self.write(START, *events)
        return start(self.journal, self.log, SCOPE, authorization_ref="owner-request")

    def test_baseline_delta_dedup_and_privacy(self):
        self.begin(PRIVATE, usage(1, 100))
        repeated = usage(2, 30)
        self.write(repeated, repeated, PRIVATE, usage(9, 999, session="other"))
        entry = collect(self.journal, self.log)
        self.assertEqual((entry["new_events"], entry["counts"]["duplicates"], entry["counts"]["other_session"]), (1, 1, 1))
        self.assertEqual(entry["checkpoint_reconciliation"], "UNKNOWN_NO_NEW_CHECKPOINT")
        self.write(usage(3, 5))
        result = finish(self.journal, self.log)
        self.assertEqual(result["run_consistency"],
                         {"summed_call_nano_aiu": 35, "baseline_delta_nano_aiu": 35, "status": "MATCH"})
        self.assertEqual(result["finish_checkpoint_reconciliation"], "UNKNOWN_NO_NEW_CHECKPOINT")
        call = next(g for g in result["incremental_groups"] if g["group"][5] == "persisted_call_usage")
        self.assertEqual((call["events"], call["tokens"]["input"]["known_sum"]), (2, 200))
        self.assertNotIn("PRIVATE", self.journal.path.read_text(encoding="utf-8"))
        with self.assertRaises(LifecycleError):
            collect(self.journal, self.log)

    def test_compaction_is_separate_and_checkpoint_basis_is_reported(self):
        self.begin(usage(1, 100), checkpoint("k1", 100), COMPACTION)
        self.write(usage(2, 10), checkpoint("k2", 117), checkpoint("k3", 1))
        result = finish(self.journal, self.log)
        self.assertEqual([c["status"] for c in result["checkpoint_reconciliation"]],
                         ["MATCH_NO_COMPACTION_YET", "MATCH_INCLUDING_COMPACTION", "MISMATCH"])
        self.assertEqual([c["status"] for c in result["finish_checkpoint_reconciliation"]],
                         ["MATCH_INCLUDING_COMPACTION", "MISMATCH"])
        self.assertEqual(result["run_consistency"]["summed_call_nano_aiu"], 10)

    def test_partial_line_waits_and_rewritten_log_is_refused(self):
        self.begin(usage(1, 100))
        line = json.dumps(usage(2, 30), separators=(",", ":")).encode()
        self.write(tail=line[:40])
        self.assertEqual(collect(self.journal, self.log)["new_events"], 0)
        self.write(tail=line[40:] + b"\n")
        self.assertEqual(collect(self.journal, self.log)["new_events"], 1)
        original = self.log.read_bytes()
        self.log.write_bytes(original.replace(b'"totalNanoAiu":100', b'"totalNanoAiu":900'))
        with self.assertRaisesRegex(LifecycleError, "changed before"):
            collect(self.journal, self.log)
        self.log.write_bytes(original[:50])
        with self.assertRaisesRegex(LifecycleError, "shorter"):
            collect(self.journal, self.log)

    def test_unknown_stays_unknown_and_wrong_session_is_refused(self):
        missing = usage(2, 1)
        del missing["data"]["usage"]["copilotUsage"]
        self.begin(usage(1, 100))
        self.write(missing)
        result = finish(self.journal, self.log)
        self.assertEqual(result["run_consistency"]["status"], "UNKNOWN")
        self.assertIsNone(result["run_consistency"]["summed_call_nano_aiu"])
        other = Journal(self.journal.path.parent.parent / "run2" / "bootstrap.jsonl", project="raven", run_id="run2")
        with self.assertRaisesRegex(LifecycleError, "authorized session"):
            start(other, self.log, Scope(**{**SCOPE.__dict__, "session_id": "s2"}), authorization_ref="owner-request")
        self.assertEqual(other.entries(), [])

    def test_ccusage_import_compares_without_double_counting(self):
        self.begin()
        self.write(usage(1, 100))
        finish(self.journal, self.log)
        row = {"modelName": "m1", "inputTokens": 10, "outputTokens": 5, "cacheReadTokens": 80,
               "cacheCreationTokens": 10, "cost": 0, "missingPricing": True}
        document = {"session": [{"period": "s1", "agent": "copilot", "inputTokens": 10, "outputTokens": 5,
                                 "cacheReadTokens": 80, "cacheCreationTokens": 10, "totalTokens": 105,
                                 "totalCost": 0, "modelBreakdowns": [row]}], "totals": {}}
        external = normalize("ccusage", document, SCOPE, "x")
        self.assertTrue(all(r["cost"]["value"] is None for r in external))
        result = report(self.journal.entries(), external)
        self.assertEqual([c["status"] for c in result["external_comparison"]], ["MATCH"])
        self.assertFalse(any(g["group"][0] == "ccusage" for g in result["incremental_groups"]))
        row["inputTokens"] = 11
        changed = report(self.journal.entries(), normalize("ccusage", document, SCOPE, "x"))
        self.assertEqual(changed["external_comparison"][0]["status"], "MISMATCH")


class JournalTests(unittest.TestCase):
    def test_torn_tail_is_recovered_and_tampering_or_a_second_writer_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            journal = Journal(Path(root) / "bootstrap.jsonl", project="p", run_id="r")
            journal.append("one", "OK")
            with journal.path.open("ab") as stream:
                stream.write(b'{"half')
            self.assertEqual(journal.append("two", "OK")["recovered_torn_bytes"], 6)
            self.assertEqual([e["sequence"] for e in journal.entries()], [1, 2])
            with journal.session(), self.assertRaisesRegex(JournalError, "in use"):
                journal.append("three", "OK")
            journal.path.write_bytes(journal.path.read_bytes().replace(b'"one"', b'"ONE"'))
            with self.assertRaisesRegex(JournalError, "chain broken"):
                journal.append("four", "OK")


if __name__ == "__main__":
    unittest.main()
