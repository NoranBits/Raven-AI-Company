"""Provider event logs are metered against one reserved session ceiling."""
import unittest

from raven_telemetry.session_budget import build_session_budget, NANO_PER_AIU

PROJECT, RUN, SESSION = "raven", "meter-test", "session-test"


def record(ident, *, model="model-a", amount=100, layer="call", kind="persisted_call_usage"):
    return {
        "record_id": ident, "provider": "copilot", "accounting_scope": layer, "event_kind": kind,
        "model_id": model,
        "scope": {"project": PROJECT, "run_id": RUN, "session_id": SESSION},
        "host_event": {"event_at_utc": "2026-01-01T00:00:00Z"},
        "observed_at_utc": "2026-01-01T00:00:00Z",
        "cost": {"unit": "nano_aiu", "value": amount},
        "tokens": {"input": 10, "output": 2, "cache_read": 5, "cache_write": 0,
                   "reasoning": 1, "input_basis": "inclusive_of_cache_read_and_write"},
    }


def budget(records, **kwargs):
    return build_session_budget(records, project=PROJECT, run_id=RUN, revision="r1",
                                session_id=SESSION, owner_cap_aiu=10,
                                protected_reserve_aiu=3, **kwargs)


class SessionBudgetTests(unittest.TestCase):
    def test_usage_by_model_is_charged_once_and_work_reserve_is_preserved(self):
        result = budget([record("a", amount=2 * NANO_PER_AIU),
                         record("b", model="model-b", amount=NANO_PER_AIU)])
        self.assertEqual(result["decision"], "ALLOW")
        self.assertEqual(result["known_usage_aiu_rounded_up"], 3)
        self.assertEqual(result["usage_by_model"]["model-a"]["nano_aiu"], 2 * NANO_PER_AIU)
        self.assertEqual(result["usage_by_model"]["model-b"]["nano_aiu"], NANO_PER_AIU)
        self.assertEqual(result["snapshots"]["session-root"]["protected_reserve"],
                         3 * NANO_PER_AIU)
        self.assertEqual(result["snapshots"]["session-work"]["available"], 4 * NANO_PER_AIU)

    def test_compactions_are_metered_and_call_turn_overlap_blocks(self):
        rows = [record("call", amount=NANO_PER_AIU),
                record("compact", amount=NANO_PER_AIU // 2, kind="compaction_usage")]
        self.assertEqual(budget(rows)["known_usage_nano_aiu"], NANO_PER_AIU + NANO_PER_AIU // 2)
        overlap = rows + [record("turn", amount=NANO_PER_AIU, layer="turn", kind="turn_usage")]
        self.assertEqual(budget(overlap)["decision"], "BLOCK_OVERLAPPING_SOURCES")

    def test_unknown_usage_never_creates_work_reservation(self):
        unknown = record("unknown", amount=None)
        result = budget([unknown])
        self.assertEqual(result["decision"], "BLOCK_USAGE_UNKNOWN")
        self.assertEqual(result["unknown_usage_records"], 1)
        self.assertNotIn("session-work", result["snapshots"])

    def test_incomplete_or_empty_metering_blocks_dispatch(self):
        self.assertEqual(budget([])["decision"], "BLOCK_NO_USAGE_EVENTS")
        self.assertEqual(budget([record("call")], scope_counts={"malformed": 1})["decision"],
                         "BLOCK_INCOMPLETE_SCAN")

    def test_usage_over_the_owner_cap_is_blocked(self):
        result = build_session_budget(
            [record("over", amount=11 * NANO_PER_AIU)], project=PROJECT, run_id=RUN,
            revision="r1", session_id=SESSION, owner_cap_aiu=10, protected_reserve_aiu=3)
        self.assertEqual(result["decision"], "BLOCK_CAP_EXCEEDED")
        self.assertEqual(result["snapshots"]["session-root"]["state"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
