from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest import mock

import selector

ROOT = Path(__file__).parent
LINK_ROOT = ROOT.parent / "capability-v2-link"
FIXTURE_ROOT = LINK_ROOT / "fixtures"
NOW = "2027-01-01T00:00:00Z"
SCOPE = "company-candidate"
LOCK_SHA = "1c610edcdfe35f09715c8e26dd25959f7985ab6fc9c33584fe06c83c76c19648"


def read_json(path):
    return selector.LINK._json_loads(Path(path).read_text(encoding="utf-8"))


def base_inputs():
    bundle = read_json(FIXTURE_ROOT / "bundle.json")
    by_kind = {row["expected_kind"]: row["ref"] for row in bundle["artifacts"]}
    refs = by_kind
    task = {
        "schema": selector.REQUEST_SCHEMA,
        "task_id": "FIX-SELECTION-01",
        "requester_actor": "peer-fixture",
        "goal": "Check that an explicit synthetic evidence manifest and preserved copy match.",
        "scope": SCOPE,
        "project": {"id": "raven-fixture-project", "revision": "fixture-revision-1",
                    "allowed_roots": ["raven-company-fixture-index"]},
        "context_budget_bytes": 1024,
        "now": NOW,
        "validation": {"bundle_path": "../capability-v2-link/fixtures/bundle.json",
                       "lock_path": "approval/lock.json", "lock_sha256": LOCK_SHA},
        "role_ref": refs["role"],
        "nominations": [
            {"ref": refs["skill"], "purpose": "primary-skill", "fit": "exact",
             "rationale": "Directly matches the requested integrity check.", "context_bytes": 256,
             "status": "synthetic-admitted-fixture", "rights": "cleared-fixture",
             "evidence": "verified-fixture", "self_approved": False,
             "discovery": {"root_id": "raven-company-fixture-index", "project_id": "raven-fixture-project",
                           "revision": "fixture-revision-1", "path": "knowledge/capability-index.json",
                           "metadata_digest": "a" * 64, "trust": "explicit-metadata-only"}},
            {"ref": refs["knowledge"], "purpose": "knowledge", "fit": "exact",
             "rationale": "Provides the hash integrity lesson.", "context_bytes": 128,
             "status": "synthetic-admitted-fixture", "rights": "cleared-fixture",
             "evidence": "verified-fixture", "self_approved": False,
             "discovery": {"root_id": "raven-company-fixture-index", "project_id": "raven-fixture-project",
                           "revision": "fixture-revision-1", "path": "knowledge/capability-index.json",
                           "metadata_digest": "b" * 64, "trust": "explicit-metadata-only"}},
            {"ref": refs["fragment"], "purpose": "fragment", "fit": "exact",
             "rationale": "Bounds cited evidence.", "context_bytes": 96,
             "status": "synthetic-admitted-fixture", "rights": "cleared-fixture",
             "evidence": "verified-fixture", "self_approved": False,
             "discovery": {"root_id": "raven-company-fixture-index", "project_id": "raven-fixture-project",
                           "revision": "fixture-revision-1", "path": "knowledge/capability-index.json",
                           "metadata_digest": "c" * 64, "trust": "explicit-metadata-only"}},
            {"ref": refs["brief-template"], "purpose": "brief-template", "fit": "exact",
             "rationale": "Supplies a bounded evidence review brief.", "context_bytes": 80,
             "status": "synthetic-admitted-fixture", "rights": "cleared-fixture",
             "evidence": "verified-fixture", "self_approved": False,
             "discovery": {"root_id": "raven-company-fixture-index", "project_id": "raven-fixture-project",
                           "revision": "fixture-revision-1", "path": "knowledge/capability-index.json",
                           "metadata_digest": "d" * 64, "trust": "explicit-metadata-only"}}
        ],
        "requested_tools": ["read"]
    }
    tool_map = {"schema": selector.TOOL_MAP_SCHEMA, "scope": SCOPE,
                "project_id": "raven-fixture-project", "revision": "fixture-revision-1",
                "observations": [
                    {"tool_id": "read", "declared": True, "mapped": True, "observed": True,
                     "authorized": True, "observed_at": "2026-12-31T23:00:00Z", "expires_at": "2027-01-02T00:00:00Z",
                     "evidence_ref": {"id": "fixture:tool-observation:read", "version": "1", "digest": "e" * 64,
                                      "scope": SCOPE, "kind": "knowledge"},
                     "grant_ref": {"id": "fixture:grant:read", "version": "1", "digest": "f" * 64,
                                   "scope": SCOPE, "kind": "knowledge"}}
                ]}
    return task, tool_map, refs


class SelectionTests(unittest.TestCase):
    def decide(self, task=None, tool_map=None):
        base_task, base_map, _ = base_inputs()
        return selector.select(task if task is not None else base_task,
                               tool_map if tool_map is not None else base_map)

    def test_exact_five_kind_link_reuses_one_primary_and_justified_secondaries(self):
        task, tool_map, _ = base_inputs()
        result = selector.select(task, tool_map)
        self.assertEqual("REUSE", result["decision"], result)
        self.assertEqual(5, len(result["selected"]))  # role plus four explicitly nominated kinds
        self.assertEqual(1, sum(row["purpose"] == "primary-skill" for row in result["selected"]))
        self.assertFalse(result["authorizes"])
        self.assertEqual(0, result["dispatches"])

    def test_partial_match_returns_bounded_adaptation_without_dispatch(self):
        task, tool_map, _ = base_inputs()
        task["nominations"][0]["fit"] = "partial"
        result = selector.select(task, tool_map)
        self.assertEqual("ADAPT/PARTIAL", result["decision"])
        self.assertFalse(result["adaptation"]["dispatch"])
        self.assertFalse(result["authorizes"])

    def test_candidate_metadata_is_discovery_only_and_yields_bounded_gap(self):
        task, tool_map, _ = base_inputs()
        task["nominations"][0]["status"] = "candidate"
        result = selector.select(task, tool_map)
        self.assertEqual("NO_MATCH/GAP", result["decision"])
        self.assertFalse(result["gap"]["dispatch"])

    def test_no_primary_skill_is_gap_and_no_dispatch(self):
        task, tool_map, _ = base_inputs()
        task["nominations"] = task["nominations"][1:]
        result = selector.select(task, tool_map)
        self.assertEqual("NO_MATCH/GAP", result["decision"])
        self.assertEqual("primary-skill", result["gap"]["need"])

    def test_wrong_kind_id_digest_and_scope_fail_closed(self):
        for field, value, expected in (
            ("kind", "role", "INVALID"), ("id", "wrong:id", "INVALID"),
            ("digest", "0" * 64, "INVALID"), ("scope", "other-project", "BLOCKED_SCOPE"),
        ):
            with self.subTest(field=field):
                task, tool_map, _ = base_inputs()
                task["nominations"][0]["ref"][field] = value
                self.assertEqual(expected, selector.select(task, tool_map)["decision"])

    def test_missing_rights_evidence_self_approval_and_revocation_fail_closed(self):
        cases = (("rights", "unknown", "RIGHTS_UNKNOWN"),
                 ("evidence", "missing", "STALE"),
                 ("self_approved", True, "BLOCKED_AUTHORITY"),
                 ("status", "revoked", "STALE"))
        for field, value, expected in cases:
            with self.subTest(field=field):
                task, tool_map, _ = base_inputs()
                task["nominations"][0][field] = value
                self.assertEqual(expected, selector.select(task, tool_map)["decision"])

    def test_malformed_nomination_and_tool_map_fail_without_raising(self):
        task, tool_map, _ = base_inputs()
        task["nominations"][0]["fit"] = ["exact"]
        self.assertEqual("INVALID", selector.select(task, tool_map)["decision"])
        task, tool_map, _ = base_inputs()
        tool_map["observations"][0]["surprise"] = True
        self.assertEqual("INVALID", selector.select(task, tool_map)["decision"])

    def test_scope_and_revision_are_gated_before_link_or_discovery_reads(self):
        task, tool_map, _ = base_inputs()
        task["scope"] = "wrong-scope"
        with mock.patch.object(selector.LINK, "validate_bundle", side_effect=AssertionError("must not read")):
            self.assertEqual("BLOCKED_SCOPE", selector.select(task, tool_map)["decision"])
        task, tool_map, _ = base_inputs()
        task["nominations"][0]["discovery"]["revision"] = "stale-revision"
        # A stale explicit index record is rejected before resolving nominated file content.
        self.assertEqual("STALE", selector.select(task, tool_map)["decision"])

    def test_wrong_project_metadata_is_blocked_scope(self):
        task, tool_map, _ = base_inputs()
        task["nominations"][0]["discovery"]["project_id"] = "unrelated-project"
        self.assertEqual("BLOCKED_SCOPE", selector.select(task, tool_map)["decision"])

    def test_discovery_path_is_metadata_only_and_rejects_traversal_without_reading_it(self):
        task, tool_map, _ = base_inputs()
        task["nominations"][0]["discovery"]["path"] = "../../unrelated/private.json"
        original_read_text = Path.read_text
        def guarded_read(path, *args, **kwargs):
            if "unrelated" in str(path):
                raise AssertionError("out-of-scope discovery path was read")
            return original_read_text(path, *args, **kwargs)
        with mock.patch.object(Path, "read_text", guarded_read):
            self.assertEqual("INVALID", selector.select(task, tool_map)["decision"])

    def test_cli_input_path_outside_candidate_fixture_root_is_not_opened(self):
        outside = FIXTURE_ROOT / "bundle.json"
        with mock.patch.object(Path, "read_text", side_effect=AssertionError("out-of-scope input read")):
            self.assertIsNone(selector._load_cli_input(outside))

    def test_duplicate_and_equal_fit_nominations_are_ambiguous(self):
        task, tool_map, _ = base_inputs()
        task["nominations"].append(copy.deepcopy(task["nominations"][1]))
        self.assertEqual("AMBIGUOUS", selector.select(task, tool_map)["decision"])
        task, tool_map, refs = base_inputs()
        second = copy.deepcopy(task["nominations"][0])
        second["ref"] = refs["skill"]
        second["rationale"] = "An equally fitting duplicate nomination."
        task["nominations"].append(second)
        self.assertEqual("AMBIGUOUS", selector.select(task, tool_map)["decision"])

    def test_context_budget_is_enforced(self):
        task, tool_map, _ = base_inputs()
        task["context_budget_bytes"] = 100
        result = selector.select(task, tool_map)
        self.assertEqual("INVALID", result["decision"])
        self.assertIn("CONTEXT_BUDGET_EXCEEDED", result["errors"])

    def test_unavailable_expired_and_ungranted_tools(self):
        task, tool_map, _ = base_inputs()
        tool_map["observations"][0]["observed"] = False
        self.assertEqual("BLOCKED_HOST", selector.select(task, tool_map)["decision"])
        task, tool_map, _ = base_inputs()
        tool_map["observations"][0]["expires_at"] = "2026-12-31T23:59:59Z"
        self.assertEqual("BLOCKED_HOST", selector.select(task, tool_map)["decision"])
        task, tool_map, _ = base_inputs()
        tool_map["observations"][0]["authorized"] = False
        result = selector.select(task, tool_map)
        self.assertEqual("BLOCKED_AUTHORITY", result["decision"])
        self.assertEqual("observed-but-not-authorized", result["tools"][0]["state"])

    def test_tool_outside_role_ceiling_never_becomes_permission(self):
        task, tool_map, _ = base_inputs()
        task["requested_tools"] = ["write"]
        self.assertEqual("BLOCKED_AUTHORITY", selector.select(task, tool_map)["decision"])

    def test_stale_lock_and_bundle_path_escape_fail_closed(self):
        task, tool_map, _ = base_inputs()
        task["validation"]["lock_sha256"] = "0" * 64
        self.assertEqual("STALE", selector.select(task, tool_map)["decision"])
        task, tool_map, _ = base_inputs()
        task["validation"]["bundle_path"] = "../../outside/secret.json"
        with mock.patch.object(selector.LINK, "validate_bundle", side_effect=AssertionError("must not read")):
            self.assertEqual("BLOCKED_SCOPE", selector.select(task, tool_map)["decision"])

    def test_order_permutations_produce_byte_identical_receipts(self):
        task, tool_map, _ = base_inputs()
        first = selector.select(task, tool_map)
        task["nominations"].reverse()
        tool_map["observations"].reverse()
        second = selector.select(task, tool_map)
        self.assertEqual(selector.canonical_bytes(first), selector.canonical_bytes(second))

    def test_tool_map_scope_or_revision_mismatch_blocks(self):
        task, tool_map, _ = base_inputs()
        tool_map["revision"] = "old-project-revision"
        self.assertEqual("BLOCKED_SCOPE", selector.select(task, tool_map)["decision"])

    def test_part_a_frozen_file_manifest_is_unchanged(self):
        manifest = LINK_ROOT / "SHA256SUMS.txt"
        checked = 0
        for line in manifest.read_text(encoding="utf-8").splitlines():
            expected, rel = line.split("  ", 1)
            path = LINK_ROOT / rel
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(expected, actual, rel)
            checked += 1
        self.assertEqual(29, checked)

    def test_schemas_and_json_examples_are_parseable(self):
        for name in ("request.schema.json", "tool-map.schema.json", "receipt.schema.json",
                     "fixtures/request.json", "fixtures/tool-map.json", "fixtures/receipt.json"):
            value = read_json(ROOT / name)
            self.assertIsInstance(value, dict, name)
        receipt = read_json(ROOT / "fixtures/receipt.json")
        self.assertEqual("REUSE", receipt["decision"])
        self.assertFalse(receipt["authorizes"])
        self.assertEqual(0, receipt["dispatches"])
        expected = selector.select(read_json(ROOT / "fixtures/request.json"),
                                   read_json(ROOT / "fixtures/tool-map.json"))
        self.assertEqual(selector.canonical_bytes(expected), selector.canonical_bytes(receipt))


if __name__ == "__main__":
    unittest.main()
