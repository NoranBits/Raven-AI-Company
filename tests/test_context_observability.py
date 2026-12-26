"""Deterministic G5-U4 context-window observation tests."""
import unittest

from raven_telemetry.context import summarize_context_observations


SCOPE = {"project": "raven", "revision": "r1", "run_id": "context-1",
         "task_id": "task-1", "session_id": "session-1", "stream_id": "stream-1",
         "provider_account_ref": "account-1"}


def request(record_id, input_tokens, *, limit=872000, metric="effective_prompt_tokens",
            provider="copilot", model="gpt-6-luna", event_kind="persisted_call_usage",
            scope=None, input_basis="inclusive_of_cache_read_and_write", speed=None,
            effort="low"):
    if speed is None:
        speed = "not_applicable" if provider == "copilot" else "standard"
    return {"record_id": record_id, "provider": provider, "model_id": model,
            "event_kind": event_kind, "scope": dict(SCOPE if scope is None else scope),
            "tokens": {"input": input_tokens, "cache_read": 0, "cache_write": 0,
                       "output": 1, "reasoning": 0, "input_basis": input_basis},
            "host_event": {"speed": speed, "reasoning_effort": effort,
                           "context_observation": {
                               "input": {"value": input_tokens, "unit": "tokens",
                                         "metric": metric},
                               "limit": {"value": limit, "unit": "tokens",
                                         "metric": metric}}}}


def boundary(record_id, kind, *, provider="copilot", model="gpt-6-luna"):
    speed = "not_applicable" if provider == "copilot" else "standard"
    return {"record_id": record_id, "provider": provider, "model_id": model,
            "event_kind": "context_boundary", "scope": dict(SCOPE), "tokens": {},
            "host_event": {"speed": speed, "reasoning_effort": "low",
                           "context_observation": {"boundary_event": kind}}}


class ContextObservabilityTests(unittest.TestCase):
    def test_exact_scoped_summary_replay_and_strict_copilot_threshold(self):
        records = [request("standard-boundary", 272000),
                   request("long-crossing", 272001), request("below", 516285)]
        result = summarize_context_observations(records + [records[0]])
        self.assertEqual(result["status"], "SUMMARIZED")
        self.assertEqual(result["request_count"], 3)
        self.assertEqual(result["replay_count"], 1)
        self.assertEqual(result["peak_input"]["value"], 516285)
        self.assertEqual(result["peak_utilization_fraction"], "0.592069954128")
        self.assertEqual(result["pricing_tiers_observed"], ["long", "standard"])
        self.assertEqual(result["long_tier_crossing_record_ids"], ["long-crossing", "below"])
        self.assertEqual(result["tier_threshold_tokens"], 272000)
        self.assertEqual(result["summary_id"], summarize_context_observations(records + [records[0]])["summary_id"])

    def test_input_decrease_does_not_infer_compaction_or_reset(self):
        result = summarize_context_observations([request("larger", 1000), request("smaller", 5)])
        self.assertEqual(result["status"], "SUMMARIZED")
        self.assertEqual(result["boundary_events"], [])

    def test_explicit_compaction_and_reset_are_separate_boundary_events(self):
        result = summarize_context_observations([
            request("call-a", 1000), boundary("compact-a", "compaction"),
            request("call-b", 5), boundary("reset-b", "reset")])
        self.assertEqual(result["request_count"], 2)
        self.assertEqual([(row["event"], row["record_id"]) for row in result["boundary_events"]],
                         [("compaction", "compact-a"), ("reset", "reset-b")])

    def test_missing_or_incompatible_scope_limit_metric_and_attributes_are_unknown(self):
        no_scope = request("no-scope", 10, scope={**SCOPE, "provider_account_ref": None})
        self.assertEqual(summarize_context_observations([no_scope])["reason"], "missing_exact_scope")
        bad_limit = request("zero-limit", 10, limit=0)
        self.assertEqual(summarize_context_observations([bad_limit])["reason"],
                         "invalid_context_input_or_limit")
        missing_limit = request("missing-limit", 10)
        del missing_limit["host_event"]["context_observation"]["limit"]
        self.assertEqual(summarize_context_observations([missing_limit])["reason"],
                         "missing_context_input_or_limit")
        mismatch = request("metric-mismatch", 10)
        mismatch["host_event"]["context_observation"]["limit"]["metric"] = "maxPromptTokens"
        self.assertEqual(summarize_context_observations([mismatch])["reason"],
                         "incompatible_context_input_limit_metric")
        missing_effort = request("no-effort", 10, effort=None)
        self.assertEqual(summarize_context_observations([missing_effort])["reason"],
                         "missing_provider_model_speed_or_effort")
        mixed = [request("scope-a", 10), request("scope-b", 12,
                 scope={**SCOPE, "task_id": "other"})]
        self.assertEqual(summarize_context_observations(mixed)["reason"],
                         "incompatible_observation_scope")

    def test_conflicting_replay_and_nonrequest_totals_are_unknown(self):
        first = request("same-id", 10)
        second = request("same-id", 11)
        self.assertEqual(summarize_context_observations([first, second])["reason"],
                         "conflicting_replay_for_record_id")
        total = request("snapshot", 10, event_kind="session_usage_snapshot")
        self.assertEqual(summarize_context_observations([total])["reason"],
                         "not_a_request_or_explicit_boundary_event")

    def test_codex_keeps_context_and_rate_categories_distinct(self):
        result = summarize_context_observations([
            request("codex-1", 226202, limit=258400, provider="codex", model="gpt-6-luna",
                    metric="native_context_input_tokens")])
        self.assertEqual(result["status"], "SUMMARIZED")
        self.assertEqual(result["peak_utilization_fraction"], "0.875394736842")
        self.assertEqual(result["pricing_tiers_observed"], [])
        self.assertIsNone(result["tier_threshold_tokens"])


if __name__ == "__main__":
    unittest.main()
