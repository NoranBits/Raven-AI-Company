"""Static report presentation over already persisted Raven outputs."""
import unittest

from raven_knowledge.report import render, usage_rows


class ReportTests(unittest.TestCase):
    def test_partial_and_omitted_coverage_is_listed_by_folder(self):
        summary = {
            "project_id": "fixture",
            "revision": "r1",
            "storage": "LOCAL_REBUILDABLE_ARTIFACT_NOT_DURABLE_MEMORY",
            "vector_model": "NON_SEMANTIC",
            "records": {"FILE": 2},
        }
        coverage = {
            ".": {"items": {"FILE_PARTIAL": 1}, "reasons": {"TEXT_CUT": 1},
                 "omitted": [], "partial": [{"path": "root.txt", "status": "PARTIAL", "reasons": ["TEXT_CUT"]}],
                 "hidden_files": 0},
            "nested": {"items": {"FILE_EXCLUDED": 1}, "reasons": {"SECRET": 1},
                       "omitted": [{"path": "nested/key.txt", "status": "EXCLUDED", "reasons": ["SECRET"]}],
                       "partial": [], "hidden_files": 0},
        }
        html = render(summary, coverage)
        self.assertIn("Omitted and partial items by folder", html)
        self.assertIn("<td>nested</td><td>nested/key.txt</td><td>EXCLUDED</td><td>SECRET</td>", html)
        self.assertIn("<td>.</td><td>root.txt</td><td>PARTIAL</td><td>TEXT_CUT</td>", html)
        self.assertNotIn("<script", html)

    def test_usage_unknowns_are_not_rendered_as_zero(self):
        usage = {"incremental_groups": [
            {"group": ["copilot", None, "s", "stream", "model", "persisted_call_usage"],
             "events": 1,
             "tokens": {k: {"known_sum": None, "unknown_count": 1}
                        for k in ("input", "output", "cache_read", "cache_write")},
             "cost": {}}]}
        row, = usage_rows(usage)
        self.assertEqual(row, ["persisted_call_usage", "model", 1, None, None, None, None, None])

    def test_budget_report_separates_reserve_and_host_enforcement(self):
        summary = {"project_id": "fixture", "revision": "r1", "storage": "LOCAL",
                   "vector_model": "NON_SEMANTIC", "records": {"FILE": 1}}
        coverage = {".": {"items": {}, "reasons": {}, "omitted": [], "partial": [], "hidden_files": 0}}
        budget = {"owner_cap_aiu": 3200, "known_usage_nano_aiu": 1_300_000_000_000,
                  "known_usage_aiu_rounded_up": 1300, "protected_reserve_aiu": 1000,
                  "work_available_aiu_rounded_down": 900, "usage_records": 10,
                  "unknown_usage_records": 0, "decision": "ALLOW",
                  "usage_by_model": {"fixture-model": {
                      "events": 10, "nano_aiu": 1_300_000_000_000, "unknown_costs": 0,
                      "tokens": {k: {"known_sum": v, "unknown_count": 0}
                                 for k, v in (("input", 500), ("output", 20), ("cache_read", 300),
                                              ("cache_write", 10), ("reasoning", 5))},
                      "input_basis": ["inclusive_of_cache_read_and_write"]}}}
        html = render(summary, coverage, budget=budget)
        self.assertIn("Session budget", html)
        self.assertIn("<td class=\"n\">900</td>", html)
        self.assertIn("Measured session usage by model", html)
        self.assertIn("<td>fixture-model</td>", html)
        self.assertIn("host pre-dispatch enforcement is not connected", html)


if __name__ == "__main__":
    unittest.main()
