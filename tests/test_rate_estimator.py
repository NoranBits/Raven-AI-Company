"""Deterministic tests for the bounded G5 rate-estimator pilot."""
from dataclasses import replace
import unittest

from raven_telemetry.rates import RATE_SNAPSHOTS, estimate_usage, reconcile_estimate


SCOPE = {"project": "raven", "revision": "r1", "run_id": "run-1",
         "task_id": "task-1", "session_id": "session-1", "stream_id": "stream-1",
         "provider_account_ref": "account-1"}


def usage(provider="copilot", *, record_id="record-1", input_tokens=15,
          cache_read=5, cache_write=0, output=4, basis=None, cost=None,
          model="gpt-6-luna", event_kind=None, scope=None):
    if basis is None:
        basis = ("inclusive_of_cache_read_and_write" if provider == "copilot"
                 else "inclusive_of_cached_input")
    return {"record_id": record_id, "provider": provider, "model_id": model,
            "event_kind": event_kind or ("persisted_call_usage" if provider == "copilot"
                                          else "turn_usage_delta"),
            "scope": dict(SCOPE if scope is None else scope),
            "tokens": {"input": input_tokens, "output": output, "cache_read": cache_read,
                       "cache_write": cache_write, "reasoning": 2,
                       "input_basis": basis},
            "cost": cost or {"unit": None, "value": None, "basis": "not_reported"},
            "host_event": {"speed": "standard", "reasoning_effort": "low"}}


class RateEstimatorTests(unittest.TestCase):
    def test_codex_astra_standard_snapshot_and_distinct_units(self):
        astra = usage("codex", model="gpt-6.3-astra", input_tokens=10000, cache_read=5000, output=1000)
        luna = usage("codex", model="gpt-6-luna", input_tokens=10000, cache_read=5000, output=1000)
        expensive = estimate_usage(astra)
        economical = estimate_usage(luna)
        self.assertEqual(expensive["credit_estimate"], {"unit": "openai_chatgpt_credits", "value": "2.05"})
        self.assertEqual(economical["credit_estimate"], {"unit": "openai_chatgpt_credits", "value": "0.02625"})
        self.assertEqual(expensive["rate_snapshot"]["retrieved_on"], "2026-12-28")
        self.assertEqual(economical["rate_snapshot"]["retrieved_on"], "2026-12-26")
        self.assertEqual(reconcile_estimate(expensive, astra)["status"], "UNKNOWN")
        self.assertEqual(estimate_usage(astra, speed="fast")["status"], "UNKNOWN")
        self.assertEqual(estimate_usage(usage("copilot", model="gpt-6.3-astra"))["status"], "UNKNOWN")

    def test_copilot_per_call_tier_boundary_and_exact_reconciliation(self):
        standard = usage(input_tokens=272000, cache_read=0, cache_write=0)
        long = usage(record_id="long", input_tokens=272001, cache_read=0, cache_write=0)
        estimate = estimate_usage(standard)
        long_estimate = estimate_usage(long)
        self.assertEqual(estimate["tier"], "standard")
        self.assertEqual(long_estimate["tier"], "long")
        self.assertEqual(estimate["pricing_cost"]["value"], "0.027202")
        self.assertEqual(estimate["rate_snapshot"]["retrieved_on"], "2026-12-26")

    def test_copilot_tier_is_selected_from_supplied_snapshot_bounds(self):
        standard = next(s for s in RATE_SNAPSHOTS
                        if s.provider == "copilot" and s.tier == "standard")
        long = next(s for s in RATE_SNAPSHOTS
                    if s.provider == "copilot" and s.tier == "long")
        custom_standard = replace(standard, min_input_tokens=0, max_input_tokens=100_000)
        custom_long = replace(long, min_input_tokens=100_001, max_input_tokens=None)
        snapshots = (custom_standard, custom_long)

        estimate = estimate_usage(
            usage(input_tokens=150_000, cache_read=0, cache_write=0),
            rate_snapshots=snapshots,
        )

        self.assertEqual(estimate["status"], "ESTIMATED")
        self.assertEqual(estimate["tier"], "long")
        self.assertEqual(estimate["rate_snapshot"]["snapshot_id"], custom_long.snapshot_id)

    def test_exact_tier_boundary_uses_snapshot_bounds(self):
        standard = next(s for s in RATE_SNAPSHOTS
                        if s.provider == "copilot" and s.tier == "standard")
        long = next(s for s in RATE_SNAPSHOTS
                    if s.provider == "copilot" and s.tier == "long")
        custom_standard = replace(standard, min_input_tokens=0, max_input_tokens=150_000)
        custom_long = replace(long, min_input_tokens=150_001, max_input_tokens=None)
        snapshots = (custom_standard, custom_long)

        estimate = estimate_usage(
            usage(input_tokens=150_000, cache_read=0, cache_write=0),
            rate_snapshots=snapshots,
        )

        self.assertEqual(estimate["status"], "ESTIMATED")
        self.assertEqual(estimate["tier"], "standard")
        self.assertEqual(estimate["rate_snapshot"]["snapshot_id"], custom_standard.snapshot_id)

    def test_overlapping_snapshot_tiers_are_unknown(self):
        standard = next(s for s in RATE_SNAPSHOTS
                        if s.provider == "copilot" and s.tier == "standard")
        long = next(s for s in RATE_SNAPSHOTS
                    if s.provider == "copilot" and s.tier == "long")
        custom_standard = replace(standard, min_input_tokens=0, max_input_tokens=200_000)
        custom_long = replace(long, min_input_tokens=100_000, max_input_tokens=None)

        estimate = estimate_usage(
            usage(input_tokens=150_000, cache_read=0, cache_write=0),
            rate_snapshots=(custom_standard, custom_long),
        )

        self.assertEqual(estimate["status"], "UNKNOWN")
        self.assertEqual(estimate["reason"], "missing_or_ambiguous_rate_snapshot")

    def test_snapshot_without_applicable_tier_is_unknown(self):
        standard = next(s for s in RATE_SNAPSHOTS
                        if s.provider == "copilot" and s.tier == "standard")
        bounded = replace(standard, min_input_tokens=0, max_input_tokens=100_000)

        estimate = estimate_usage(
            usage(input_tokens=150_000, cache_read=0, cache_write=0),
            rate_snapshots=(bounded,),
        )

        self.assertEqual(estimate["status"], "UNKNOWN")
        self.assertEqual(estimate["reason"], "missing_or_ambiguous_rate_snapshot")

    def test_codex_uses_explicit_standard_speed_and_does_not_add_reasoning(self):
        record = usage("codex")
        estimate = estimate_usage(record)
        self.assertEqual(estimate["credit_estimate"],
                         {"unit": "openai_chatgpt_credits", "value": "0.00007625"})
        self.assertEqual(estimate["tokens"]["reasoning_subset"], 2)
        self.assertIsNone(estimate["pricing_cost"])
        no_speed = dict(record, host_event={"reasoning_effort": "low"})
        self.assertEqual(estimate_usage(no_speed)["status"], "UNKNOWN")

    def test_missing_ambiguous_aggregate_and_overlap_are_unknown(self):
        record = usage(basis="provider_defined")
        self.assertEqual(estimate_usage(record)["status"], "UNKNOWN")
        aggregate = usage(event_kind="session_usage_snapshot")
        self.assertEqual(estimate_usage(aggregate)["reason"], "not_a_per_call_or_turn_record")
        overlap = usage("codex")
        self.assertEqual(estimate_usage(overlap, overlap_status="UNKNOWN")["reason"],
                         "usage_overlap_unresolved")
        self.assertEqual(estimate_usage(overlap, overlap_status="UNVERIFIED")["status"],
                         "UNKNOWN")
        missing_scope = dict(record, scope={**SCOPE, "provider_account_ref": None})
        self.assertEqual(estimate_usage(missing_scope)["reason"], "missing_exact_accounting_scope")
        mismatch_tier = usage(input_tokens=272001, cache_read=0, cache_write=0)
        self.assertEqual(estimate_usage(mismatch_tier, tier="standard")["status"], "UNKNOWN")

    def test_reconciliation_unknown_zero_mismatch_and_scope_refusal(self):
        record = usage()
        estimate = estimate_usage(record)
        self.assertEqual(reconcile_estimate(estimate, record)["status"], "UNKNOWN")
        exact = estimate_usage(usage())
        self.assertEqual(exact["pricing_cost"]["value"], "0.00000305")
        self.assertEqual(exact["credit_estimate"]["value"], "0.000305")
        self.assertEqual(exact["comparison_cost"]["value"], "305000")
        actual = usage(cost={"unit": "nano_aiu", "value": 305000,
                             "basis": "provider_reported"})
        self.assertEqual(reconcile_estimate(exact, actual)["status"], "MATCH")
        zero = usage(cost={"unit": "nano_aiu", "value": 0, "basis": "provider_reported"})
        result = reconcile_estimate(estimate, zero)
        self.assertEqual(result["status"], "ZERO_ACTUAL")
        self.assertIsNone(result["relative_error"])
        mismatch = usage(cost={"unit": "nano_aiu", "value": 100, "basis": "provider_reported"})
        result = reconcile_estimate(estimate, mismatch)
        self.assertEqual(result["status"], "MISMATCH")
        self.assertEqual(result["absolute_error"], "304900")
        wrong_scope = usage(scope={**SCOPE, "task_id": "other"},
                            cost={"unit": "nano_aiu", "value": 305000})
        self.assertEqual(reconcile_estimate(estimate, wrong_scope)["status"], "UNKNOWN")
        incompatible = usage(cost={"unit": "openai_chatgpt_credits", "value": 1})
        self.assertEqual(reconcile_estimate(estimate, incompatible)["reason"],
                         "incompatible_actual_unit")

    def test_rate_snapshot_replay_changes_version_without_model_calls(self):
        record = usage()
        original = estimate_usage(record)
        original_snapshot = next(s for s in RATE_SNAPSHOTS if s.provider == "copilot"
                                 and s.tier == "standard")
        changed = replace(original_snapshot, version="2026-12-26-r2")
        snapshots = tuple(changed if s is original_snapshot else s for s in RATE_SNAPSHOTS)
        replay = estimate_usage(record, rate_snapshots=snapshots)
        self.assertNotEqual(original["estimate_id"], replay["estimate_id"])
        self.assertEqual(replay["rate_snapshot"]["version"], "2026-12-26-r2")
        self.assertEqual(estimate_usage(record)["estimate_id"], original["estimate_id"])


if __name__ == "__main__":
    unittest.main()
