"""Normalized G0 usage feeds the canonical G5 budget reducer once."""
import unittest

from raven_core.budget import Ledger
from raven_telemetry.budget_bridge import apply_baseline_model_snapshots, apply_usage_records
from raven_telemetry.usage import Scope, normalize

PROJECT, RUN, SESSION = "raven", "budget-test", "session-test"
REVISION = "r1"


def ledger():
    result = Ledger(project_id=PROJECT, run_id=RUN, resource_key="copilot-aiu",
                    unit="nano_aiu", max_depth=1, account_scope="session")
    result.apply({"event_id": "grant", "utc": "2026-01-01T00:00:00Z", "type": "GRANT",
                  "approval_ref": "fixture", "reservation_id": "root", "task_id": "session",
                  "agent_id": "copilot-session", "attempt_id": "1", "revision": REVISION,
                  "cap": 10000})
    result.apply({"event_id": "reserve", "utc": "2026-01-01T00:00:00Z", "type": "RESERVE",
                  "parent_reservation_id": "root", "reservation_id": "work", "task_id": "task",
                  "agent_id": "copilot-session", "attempt_id": "1", "revision": REVISION, "cap": 5000})
    return result


def scope():
    return Scope(project=PROJECT, revision=REVISION, run_id=RUN, task_id="session",
                 session_id=SESSION, stream_id="events")


def call(sequence, model, cost):
    payload = {"type": "session.usage_record", "id": f"host-{sequence}",
               "timestamp": "2026-01-01T00:00:01Z", "data": {"usage": {
                   "accounting": {"sourceSessionId": SESSION, "sequence": sequence,
                                  "usageId": f"{SESSION}/call-{sequence}"},
                   "model": model, "inputTokens": 12, "outputTokens": 3,
                   "cacheReadTokens": 5, "cacheWriteTokens": 0, "reasoningTokens": 1,
                   "copilotUsage": {"totalNanoAiu": cost, "tokenDetails": [
                       {"tokenType": "input", "tokenCount": 7},
                       {"tokenType": "cache_read", "tokenCount": 5},
                       {"tokenType": "output", "tokenCount": 3}]}}}}
    return normalize("copilot", payload, scope(), f"offset-{sequence}")[0]


def compaction():
    payload = {"type": "session.compaction_complete", "id": "compact-1",
               "timestamp": "2026-01-01T00:00:02Z", "data": {"compactionTokensUsed": {
                   "model": "model-a", "inputTokens": 9, "outputTokens": 2,
                   "copilotUsage": {"totalNanoAiu": 40}}}}
    return normalize("copilot", payload, scope(), "offset-compact")[0]


class UsageBudgetBridgeTests(unittest.TestCase):
    def test_baseline_models_and_incremental_calls_are_not_double_counted(self):
        state = ledger()
        baseline = [
            {"record_id": "whole", "accounting_scope": "session_snapshot",
             "event_kind": "g0_baseline_snapshot", "scope": {"project": PROJECT, "run_id": RUN,
             "session_id": SESSION}, "model_id": None, "observed_at_utc": "2026-01-01T00:00:00Z",
             "cost": {"unit": "nano_aiu", "value": 3000}},
            {"record_id": "base-a", "accounting_scope": "session_snapshot",
             "event_kind": "g0_baseline_model_snapshot", "scope": {"project": PROJECT, "run_id": RUN,
             "session_id": SESSION}, "model_id": "model-a", "observed_at_utc": "2026-01-01T00:00:00Z",
             "cost": {"unit": "nano_aiu", "value": 1000}},
            {"record_id": "base-b", "accounting_scope": "session_snapshot",
             "event_kind": "g0_baseline_model_snapshot", "scope": {"project": PROJECT, "run_id": RUN,
             "session_id": SESSION}, "model_id": "model-b", "observed_at_utc": "2026-01-01T00:00:00Z",
             "cost": {"unit": "nano_aiu", "value": 2000}},
        ]
        result = apply_baseline_model_snapshots(state, baseline, reservation_id="root",
                                                project_id=PROJECT, run_id=RUN, session_id=SESSION)
        incremental = [call(1, "model-a", 100), call(2, "model-b", 250), compaction()]
        applied = apply_usage_records(state, incremental, reservation_id="work",
                                      project_id=PROJECT, run_id=RUN, session_id=SESSION)
        repeated = apply_usage_records(state, incremental, reservation_id="work",
                                       project_id=PROJECT, run_id=RUN, session_id=SESSION)
        self.assertEqual(result["nano_aiu_by_model"], {"model-a": 1000, "model-b": 2000})
        self.assertEqual(applied["nano_aiu_by_model"], {"model-a": 140, "model-b": 250})
        self.assertEqual(repeated["duplicates"], 3)
        self.assertEqual(state.snapshot("root")["own_accounted_spend"], 3000)
        self.assertEqual(state.snapshot("work")["own_accounted_spend"], 390)
        self.assertEqual(state.snapshot("work")["available"], 4610)

    def test_unknown_cost_is_unknown_and_blocks_settlement(self):
        state = ledger()
        event = call(3, "model-a", 100)
        event["cost"]["value"] = None
        applied = apply_usage_records(state, [event], reservation_id="work",
                                      project_id=PROJECT, run_id=RUN, session_id=SESSION)
        state.apply({"event_id": "stop", "utc": "2026-01-01T00:00:03Z", "type": "STOP",
                     "reservation_id": "work", "reason": "unknown_meter"})
        settlement = state.apply({"event_id": "settle", "utc": "2026-01-01T00:00:04Z", "type": "SETTLE",
                                  "reservation_id": "work", "stop_evidence": "stopped"})
        self.assertEqual(applied["unknown"], 1)
        self.assertEqual(state.snapshot("work")["usage_status"], "UNKNOWN")
        self.assertEqual(settlement["reasons"], ["UNSETTLED_CALLS"])

    def test_scope_and_unit_mismatch_are_refused(self):
        state = ledger()
        event = call(4, "model-a", 10)
        wrong_scope = {**event, "scope": {**event["scope"], "session_id": "other"}}
        with self.assertRaisesRegex(ValueError, "scope"):
            apply_usage_records(state, [wrong_scope], reservation_id="work",
                                project_id=PROJECT, run_id=RUN, session_id=SESSION)
        wrong_unit = {**event, "cost": {"unit": "USD", "value": 1}}
        with self.assertRaisesRegex(ValueError, "unit"):
            apply_usage_records(state, [wrong_unit], reservation_id="work",
                                project_id=PROJECT, run_id=RUN, session_id=SESSION)

    def test_non_call_snapshots_are_not_charged_as_calls(self):
        state = ledger()
        rows = [{"record_id": "snapshot", "accounting_scope": "session_snapshot",
                 "event_kind": "model_snapshot", "scope": {"project": PROJECT, "run_id": RUN,
                 "session_id": SESSION}, "model_id": "model-a", "cost": {"unit": "nano_aiu", "value": 900}}]
        result = apply_usage_records(state, rows, reservation_id="work",
                                     project_id=PROJECT, run_id=RUN, session_id=SESSION)
        self.assertEqual(result["ignored_non_metered"], 1)
        self.assertEqual(state.snapshot("work")["own_accounted_spend"], 0)

    def test_codex_token_only_window_is_not_charged_as_nano_aiu(self):
        state = ledger()
        token_window = {"record_id": "CODEX-DESKTOP", "accounting_scope": "turn_token_usage",
                        "event_kind": "turn_usage_delta",
                        "scope": {"project": PROJECT, "run_id": RUN, "session_id": SESSION},
                        "model_id": "model-a", "tokens": {"input": 100, "output": 20},
                        "cost": {"unit": None, "value": None, "basis": "not_reported"}}
        result = apply_usage_records(state, [token_window], reservation_id="work",
                                     project_id=PROJECT, run_id=RUN, session_id=SESSION)
        self.assertEqual(result["ignored_non_metered"], 1)
        self.assertEqual(state.snapshot("work")["own_accounted_spend"], 0)


if __name__ == "__main__":
    unittest.main()
