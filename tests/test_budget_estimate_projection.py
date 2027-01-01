"""Read-only G5 projection tests over canonical usage and rate contracts."""
from copy import deepcopy
from dataclasses import replace
import unittest

from raven_telemetry.budget_estimate import project_budget_estimates
from raven_telemetry.rates import RATE_SNAPSHOTS


SCOPE = {"project": "raven", "revision": "r1", "run_id": "run-1",
         "task_id": "task-1", "session_id": "session-1", "stream_id": "stream-1",
         "provider_account_ref": "account-1"}


def usage(provider="copilot", *, record_id="record-1", event_kind=None, turn_id=None,
          input_tokens=15, cache_read=5, cache_write=0, output=4, cost=None,
          source=None, scope=None):
    basis = ("inclusive_of_cache_read_and_write" if provider == "copilot"
             else "inclusive_of_cached_input")
    event_kind = event_kind or ("persisted_call_usage" if provider == "copilot"
                                else "turn_usage_delta")
    if source is None and provider == "codex":
        source = "codex_desktop_token_count_delta"
    host = {"speed": "standard", "reasoning_effort": "low"}
    if source:
        host["source"] = source
    if turn_id:
        host["turn_id"] = turn_id
    return {"record_id": record_id, "provider": provider, "model_id": "gpt-6-luna",
            "event_kind": event_kind, "scope": dict(SCOPE if scope is None else scope),
            "tokens": {"input": input_tokens, "output": output, "cache_read": cache_read,
                       "cache_write": cache_write, "reasoning": 2, "input_basis": basis},
            "cost": cost or {"unit": None, "value": None, "basis": "not_reported"},
            "host_event": host, **({"source": source} if source else {})}


def project(rows, **kwargs):
    """Test helper makes the caller's acceptance decision explicit for each supplied row."""
    return project_budget_estimates(
        rows, accepted_record_ids={record["record_id"] for record in rows}, **kwargs)


class BudgetEstimateProjectionTests(unittest.TestCase):
    def test_paired_fixture_match_and_unknown_actual_are_read_only_and_replayable(self):
        matched = usage(cost={"unit": "nano_aiu", "value": 305000, "basis": "provider_reported"})
        unknown = usage(record_id="record-2", cost={"unit": None, "value": None,
                                                      "basis": "not_reported"})
        source = [matched, unknown]
        before = deepcopy(source)
        result = project(source)
        replay = project(source)

        self.assertEqual(source, before)
        self.assertEqual(result, replay)
        self.assertEqual(result["eligible_count"], 2)
        self.assertEqual(result["unknown_count"], 0)
        self.assertEqual(result["calibration_status"], "INSUFFICIENT_REAL_SCOPED_SAMPLES")
        self.assertEqual(result["records"][0]["reconciliation"]["status"], "MATCH")
        self.assertEqual(result["records"][1]["reconciliation"]["status"], "UNKNOWN")
        self.assertEqual(result["groups"][0]["estimated_total"],
                         {"unit": "nano_aiu", "value": "610000"})
        self.assertEqual(result["groups"][0]["measured_totals"], [{"unit": "nano_aiu", "value": "305000"}])
        self.assertEqual(result["groups"][0]["measured_unknown_count"], 1)

    def test_u2_exact_turn_overlap_counts_one_and_conflict_is_unknown(self):
        delta = usage("codex", record_id="desktop", turn_id="turn-1")
        exec_row = usage("codex", record_id="exec", event_kind="turn_usage", turn_id="turn-1",
                         source="codex_exec_json")
        duplicate = project([delta, exec_row])
        self.assertEqual(duplicate["eligible_count"], 1)
        self.assertEqual(duplicate["overlap_deduplicated_count"], 1)
        self.assertEqual(sum(row["status"] == "DEDUPLICATED" for row in duplicate["records"]), 1)

        conflicting = usage("codex", record_id="exec-conflict", event_kind="turn_usage",
                            turn_id="turn-1", source="codex_exec_json", output=9)
        conflict_result = project([delta, conflicting])
        self.assertEqual(conflict_result["eligible_count"], 0)
        self.assertEqual(conflict_result["unknown_count"], 2)
        self.assertTrue(all(row["status"] == "UNKNOWN" for row in conflict_result["records"]))

    def test_provider_units_and_task_scopes_remain_separate(self):
        codex_scope = {**SCOPE, "task_id": "task-2", "session_id": "session-2",
                       "stream_id": "stream-2"}
        rows = [usage(cost={"unit": "nano_aiu", "value": 305000}, record_id="copilot"),
                usage("codex", record_id="codex", scope=codex_scope,
                      cost={"unit": "openai_chatgpt_credits", "value": "0.00007625"})]
        result = project(rows)
        self.assertEqual(len(result["groups"]), 2)
        self.assertEqual({group["estimate_unit"] for group in result["groups"]},
                         {"nano_aiu", "openai_chatgpt_credits"})
        self.assertEqual({group["scope"]["task_id"] for group in result["groups"]},
                         {"task-1", "task-2"})

    def test_conflicting_replay_and_historical_aggregate_fail_closed(self):
        first = usage()
        altered = deepcopy(first)
        altered["tokens"]["output"] += 1
        conflict = project([first, altered])
        self.assertEqual(conflict["status"], "UNKNOWN")
        self.assertEqual(conflict["eligible_count"], 0)

        # Dot's historic observation is an aggregate window, not per-call evidence.
        historical = {"record_id": "historical-window", "provider": "copilot",
                      "model_id": "gpt-6-luna", "event_kind": "session_usage_snapshot",
                      "scope": dict(SCOPE), "tokens": {"input": 33809074, "output": 48936},
                      "cost": {"unit": "nano_aiu", "value": 83593902000}}
        historical_projection = project([historical])
        self.assertEqual(historical_projection["eligible_count"], 0)
        self.assertEqual(historical_projection["ineligible_count"], 1)
        self.assertEqual(historical_projection["groups"], [])

    def test_rate_replay_changes_projection_but_not_actual_or_source(self):
        record = usage(cost={"unit": "nano_aiu", "value": 305000, "basis": "provider_reported"})
        before = deepcopy(record)
        original = project([record])
        changed_standard = replace(next(s for s in RATE_SNAPSHOTS
                                        if s.provider == "copilot" and s.tier == "standard"),
                                  version="2026-12-26-u5-fixture-r2")
        snapshots = tuple(changed_standard if s.provider == "copilot" and s.tier == "standard" else s
                          for s in RATE_SNAPSHOTS)
        replay = project([record], rate_snapshots=snapshots)
        self.assertNotEqual(original["projection_id"], replay["projection_id"])
        self.assertNotEqual(original["records"][0]["rate_snapshot_id"],
                            replay["records"][0]["rate_snapshot_id"])
        self.assertEqual(original["records"][0]["measured_actual"],
                         replay["records"][0]["measured_actual"])
        self.assertEqual(record, before)
        self.assertEqual(replay["records"][0]["reconciliation"]["status"], "MATCH")

    def test_explicit_context_observations_are_projected_separately(self):
        record = usage()
        record["host_event"]["context_observation"] = {
            "input": {"value": 15, "unit": "tokens", "metric": "request_input_tokens"},
            "limit": {"value": 100, "unit": "tokens", "metric": "request_input_tokens"},
        }
        boundary = usage(record_id="boundary", event_kind="context_boundary")
        boundary["host_event"]["context_observation"] = {"boundary_event": "compaction"}
        result = project([record, boundary])
        self.assertEqual(len(result["context"]), 1)
        self.assertEqual(result["context"][0]["status"], "SUMMARIZED")
        self.assertEqual(result["context"][0]["peak_utilization_fraction"], "0.15")
        self.assertEqual(result["context"][0]["boundary_events"][0]["event"], "compaction")

    def test_only_explicitly_accepted_records_enter_projection(self):
        accepted = usage(record_id="accepted")
        pending = usage(record_id="pending")
        result = project_budget_estimates([accepted, pending], accepted_record_ids={"accepted"})
        self.assertEqual(result["eligible_count"], 1)
        self.assertEqual(result["ineligible_count"], 1)
        self.assertEqual([row["source_record_id"] for row in result["records"]], ["accepted"])

    def test_unaccepted_overlap_record_cannot_suppress_accepted_estimate(self):
        accepted = usage("codex", record_id="accepted-desktop", turn_id="turn-1")
        unaccepted = usage("codex", record_id="unaccepted-exec", turn_id="turn-1",
                           event_kind="turn_usage", source="codex_exec_json")

        result = project_budget_estimates(
            [accepted, unaccepted], accepted_record_ids={"accepted-desktop"})

        self.assertEqual(result["eligible_count"], 1)
        self.assertEqual(result["unknown_count"], 0)
        self.assertEqual(result["ineligible_count"], 1)
        self.assertEqual(
            [(row["source_record_id"], row["status"]) for row in result["records"]],
            [("accepted-desktop", "ESTIMATED")],
        )
        self.assertEqual(result["groups"][0]["record_ids"], ["accepted-desktop"])


if __name__ == "__main__":
    unittest.main()
