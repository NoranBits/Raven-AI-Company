from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import link_validator as link

ROOT = Path(__file__).parent
FIXTURES = ROOT / "fixtures"
SCOPE = "company-candidate"
NOW = "2027-01-01T00:00:00Z"
LOCK_SHA256 = "1c610edcdfe35f09715c8e26dd25959f7985ab6fc9c33584fe06c83c76c19648"
PINNED = {
    "Knowledge-Builder/candidates/capability-v1/schemas/capability-artifact.json": "d153dec4094adb4b91484d1254409ce5dd030a4f2f1d2118cc1374de2cceccef",
    "Knowledge-Builder/candidates/capability-v1/validator.py": "8808773dd004439621252717097f140f4a0cfb6ac70a9e3aae1731cd52c2e0e8",
    "Knowledge-Builder/candidates/capability-v1/test_validator.py": "f09812e8e6552aceee68bd70e91d8e87a8b3935803ef168bfd65b9a27cc48a24",
    "Knowledge-Builder/candidates/capability-v1/examples/brief-template.json": "1830b528b3f29e056ed890ea4d4c80191ccc4da996e49d31cd10e756b1a6257a",
    "Knowledge-Builder/candidates/capability-v1/examples/fragment.json": "832d660ea3fcd46bcaea7480417a545ec17e326919fe1c9ab71bdaa855513f33",
    "Knowledge-Builder/candidates/capability-v1/examples/role.json": "58d89d8c2650d4cb597180fd58c98f6d5207a9eabfce18d03574381fd8f0d184",
    "Knowledge-Builder/candidates/capability-v1/examples/task-brief.json": "53957dcbabab3af3e2f1dbe85fd45a40d5947588a2c9d68d83cafb295fcae887",
    "Knowledge-Builder/candidates/capability-v1-p2/schema.json": "69c343cdb93e4c05527daea513d333357fc99896d87e626f24085ad326328b33",
    "Knowledge-Builder/candidates/capability-v1-p2/validator.py": "1552d4c0ee533db8cdf58124b719a8f32e73cb54e23761c9e7ed84b96329e446",
    "Knowledge-Builder/candidates/capability-v1-p2/test_p2.py": "1686f0ab1e413512f60b1b460ddc02094279550b37472d9beeafb6cb89f695a8",
    "Knowledge-Builder/candidates/capability-v1-p2/artifact.json": "554f5cc8a5e635fc73705bcb2d6a178b9fa49d2247e2ae279263574aa07c22f5",
    "Knowledge-Builder/candidates/capability-v1-p2/skill-envelope.json": "1b7113061c2ca2d641cd123af3236c7cdc00f92383a725be4317cdbfd7923b57",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def p1ref(item, kind):
    ref = link._artifact_ref(item, kind)
    ref.pop("kind")
    return ref


class CapabilityLinkTests(unittest.TestCase):
    def validate(self, root=FIXTURES, mode="authoring", **kwargs):
        options = {"mode": mode, "authorized_scope": SCOPE,
                   "estimated_context_bytes": 1024, "now": NOW}
        options.update(kwargs)
        return link.validate_bundle(root / "bundle.json", **options)

    def clone(self):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name) / "fixtures"
        shutil.copytree(FIXTURES, root)
        return temp, root

    def save_bundle(self, root, bundle):
        bundle["digest"] = link.bundle_digest(bundle)
        write_json(root / "bundle.json", bundle)

    def update_receipts_for_item(self, root, row, item, kind):
        row["ref"] = link._artifact_ref(item, kind)
        for field in ("rights", "evidence"):
            receipt_path = root / row[field]["path"]
            receipt = read_json(receipt_path)
            receipt["artifact_ref"] = row["ref"]
            write_json(receipt_path, receipt)
            row[field]["sha256"] = sha(receipt_path)

    def test_synthetic_bundle_resolves_all_five_candidate_kinds(self):
        result = self.validate()
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(5, len(result["artifacts"]))
        self.assertEqual("company-candidate", read_json(FIXTURES / "bundle.json")["task_scope"])

    def test_selection_requires_externally_anchored_bounded_lock(self):
        denied = self.validate(mode="selection")
        self.assertIn("ADMISSION_LOCK_REQUIRED", denied["errors"])
        accepted = self.validate(mode="selection", lock_path="approval/lock.json",
                                 expected_lock_sha256=LOCK_SHA256)
        self.assertTrue(accepted["valid"], accepted["errors"])

    def test_wrong_kind_role_cannot_resolve_as_primary_skill(self):
        temp, root = self.clone()
        with temp:
            task = read_json(root / "task-brief.json")
            role_row = next(row for row in read_json(root / "bundle.json")["artifacts"]
                            if row["expected_kind"] == "role")
            task["primary_skill"] = p1ref(read_json(root / role_row["path"]), "role")
            write_json(root / "task-brief.json", task)
            bundle = read_json(root / "bundle.json")
            bundle["task_brief"]["sha256"] = sha(root / "task-brief.json")
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertTrue(any(error.startswith("WRONG_KIND_REFERENCE:task.primary_skill")
                                for error in result["errors"]), result["errors"])

    def test_role_bare_ids_must_equal_exact_typed_dependencies(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            row = next(row for row in bundle["artifacts"] if row["expected_kind"] == "role")
            role = read_json(root / row["path"])
            role["skills"] = []
            role["digest"] = link.P1.content_digest(role)
            write_json(root / row["path"], role)
            self.update_receipts_for_item(root, row, role, "role")
            brief_row = next(row for row in bundle["artifacts"] if row["expected_kind"] == "brief-template")
            brief = read_json(root / brief_row["path"])
            brief["role"] = p1ref(role, "role")
            brief["depends_on"] = [brief["role"], brief["fragments"][0]]
            brief["digest"] = link.P1.content_digest(brief)
            write_json(root / brief_row["path"], brief)
            self.update_receipts_for_item(root, brief_row, brief, "brief-template")
            task = read_json(root / "task-brief.json")
            task["role"] = p1ref(role, "role")
            write_json(root / "task-brief.json", task)
            bundle["task_brief"]["sha256"] = sha(root / "task-brief.json")
            bundle["template_ref"] = brief_row["ref"]
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertIn("ROLE_SKILLS_DEPENDENCY_MISMATCH:role.json", result["errors"])

    def test_brief_template_references_must_equal_its_exact_dependencies(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            row = next(row for row in bundle["artifacts"] if row["expected_kind"] == "brief-template")
            brief = read_json(root / row["path"])
            brief["fragments"] = []
            brief["digest"] = link.P1.content_digest(brief)
            write_json(root / row["path"], brief)
            self.update_receipts_for_item(root, row, brief, "brief-template")
            bundle["template_ref"] = row["ref"]
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertIn("TEMPLATE_DEPENDENCY_MISMATCH:brief-template.json", result["errors"])

    def test_stale_reference_and_duplicate_or_ambiguous_ids_fail(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["artifacts"][0]["ref"]["digest"] = "0" * 64
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertIn("ARTIFACT_REF_MISMATCH:brief-template.json", result["errors"])
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["artifacts"].append(copy.deepcopy(bundle["artifacts"][0]))
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertTrue(any(error.startswith("DUPLICATE_REF:") for error in result["errors"]))
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            duplicate = copy.deepcopy(bundle["artifacts"][0])
            duplicate["ref"]["version"] = "2.0.0"
            bundle["artifacts"].append(duplicate)
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertTrue(any(error.startswith("AMBIGUOUS_ID:") for error in result["errors"]))

    def test_cross_project_scope_is_rejected_before_any_artifact_hash_read(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["task_scope"] = "other-project"
            self.save_bundle(root, bundle)
            with mock.patch.object(link, "file_hash", wraps=link.file_hash) as hash_file:
                result = link.validate_bundle(root / "bundle.json", mode="authoring",
                                              authorized_scope=SCOPE,
                                              estimated_context_bytes=1024, now=NOW)
            self.assertEqual(["TASK_SCOPE_MISMATCH"], result["errors"])
            hash_file.assert_not_called()

    def test_parent_traversal_artifact_path_is_rejected_before_hash_read(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["artifacts"][0]["path"] = "../outside.json"
            self.save_bundle(root, bundle)
            with mock.patch.object(link, "file_hash", wraps=link.file_hash) as hash_file:
                result = self.validate(root)
            self.assertTrue(any(error.startswith("ARTIFACT_PATH:") for error in result["errors"]))
            hash_file.assert_not_called()

    def test_dependency_cycle_and_wrong_scope_reference_fail(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            relation = copy.deepcopy(bundle["relations"][0])
            relation["from"], relation["to"] = relation["to"], relation["from"]
            bundle["relations"].append(relation)
            self.save_bundle(root, bundle)
            self.assertTrue(any(error.startswith("LINK_CYCLE:") for error in self.validate(root)["errors"]))
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["template_ref"]["scope"] = "other-project"
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertIn("CROSS_SCOPE_REF:bundle.template_ref", result["errors"])

    def test_retired_and_self_declared_approved_states_fail(self):
        for status, expected in (("retired", "RETIRED_OR_REJECTED:role.json"),
                                 ("approved", "SELF_DECLARED_APPROVAL:role.json")):
            temp, root = self.clone()
            with temp:
                row = next(row for row in read_json(root / "bundle.json")["artifacts"]
                           if row["expected_kind"] == "role")
                role = read_json(root / row["path"])
                role["status"] = status
                write_json(root / row["path"], role)
                result = self.validate(root)
                self.assertIn(expected, result["errors"])

    def test_rights_and_evidence_receipts_fail_closed_when_missing_or_unknown(self):
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            del bundle["artifacts"][0]["rights"]
            self.save_bundle(root, bundle)
            self.assertTrue(any(error.startswith("ARTIFACT_ROW_FIELD_SET:")
                                for error in self.validate(root)["errors"]))
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            row = bundle["artifacts"][0]
            receipt_path = root / row["evidence"]["path"]
            receipt = read_json(receipt_path)
            receipt["status"] = "unknown"
            write_json(receipt_path, receipt)
            row["evidence"]["sha256"] = sha(receipt_path)
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertTrue(any(error.startswith("EVIDENCE_NOT_CLEARED_OR_VERIFIED:")
                                for error in result["errors"]))
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            row = bundle["artifacts"][0]
            receipt_path = root / row["rights"]["path"]
            receipt = read_json(receipt_path)
            receipt["status"] = "unknown"
            write_json(receipt_path, receipt)
            row["rights"]["sha256"] = sha(receipt_path)
            self.save_bundle(root, bundle)
            result = self.validate(root)
            self.assertTrue(any(error.startswith("RIGHTS_NOT_CLEARED_OR_VERIFIED:")
                                for error in result["errors"]))

    def test_unlisted_skill_member_and_changed_evaluation_rubric_fail(self):
        temp, root = self.clone()
        with temp:
            (root / "evidence-hash-check/unlisted.tmp").write_text("synthetic extra file\n", encoding="utf-8")
            result = self.validate(root)
            self.assertTrue(any(error.startswith("UNLISTED_OR_MISSING_PACKAGE_MEMBER:")
                                for error in result["errors"]))
        temp, root = self.clone()
        with temp:
            (root / "evaluation-rubric.md").write_text("changed synthetic evaluation\n", encoding="utf-8")
            result = self.validate(root)
            self.assertTrue(any(error.startswith("EVIDENCE_ATTACHMENT_STALE:")
                                or error.startswith("EVALUATION_NOT_DIGEST_BOUND:")
                                for error in result["errors"]), result["errors"])

    def test_skill_root_reparse_escape_is_rejected_by_scoped_resolver(self):
        original = Path.is_symlink

        def marked_root(path):
            if Path(path).name == "evidence-hash-check":
                return True
            return original(path)

        with mock.patch.object(Path, "is_symlink", new=marked_root):
            result = self.validate()
        self.assertTrue(any(error.startswith("SKILL_PACKAGE_PATH:") for error in result["errors"]))

    def test_budget_must_be_positive_and_not_exceeded(self):
        self.assertIn("INVALID_ESTIMATED_CONTEXT", self.validate(estimated_context_bytes=0)["errors"])
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["estimated_context_bytes"] = 5000
            self.save_bundle(root, bundle)
            self.assertIn("CONTEXT_BUDGET_EXCEEDED",
                          self.validate(root, estimated_context_bytes=5000)["errors"])

    def test_delegation_is_actor_scope_action_and_expiry_bounded(self):
        for mutation, expected, now in (
            (lambda lock: lock.update(approver_actor="builder-fixture"), "SELF_APPROVAL", NOW),
            (lambda lock: lock["grant"].update(scope="other-project"), "DELEGATION_SCOPE_MISMATCH", NOW),
            (lambda lock: lock["grant"].update(actions=["admit-candidate", "exec"]),
             "DELEGATION_ACTION_TOO_BROAD", NOW),
            (lambda lock: None, "DELEGATION_EXPIRED_OR_INVALID", "2027-01-03T00:00:00Z"),
        ):
            temp, root = self.clone()
            with temp:
                path = root / "approval/lock.json"
                lock = read_json(path)
                mutation(lock)
                grant = lock["grant"]
                grant.pop("digest", None)
                grant["digest"] = link.content_digest(grant)
                lock["grant_digest"] = grant["digest"]
                write_json(path, lock)
                result = self.validate(root, mode="selection", lock_path="approval/lock.json",
                                       expected_lock_sha256=sha(path), now=now)
                self.assertIn(expected, result["errors"], result["errors"])

    def test_admission_lock_binds_the_exact_artifact_set(self):
        temp, root = self.clone()
        with temp:
            path = root / "approval/lock.json"
            lock = read_json(path)
            lock["artifact_refs"].pop()
            write_json(path, lock)
            result = self.validate(root, mode="selection", lock_path="approval/lock.json",
                                   expected_lock_sha256=sha(path))
            self.assertIn("LOCK_ARTIFACT_BINDING_MISMATCH", result["errors"])

    def test_order_is_deterministic_for_set_like_artifact_rows(self):
        original = self.validate()
        temp, root = self.clone()
        with temp:
            bundle = read_json(root / "bundle.json")
            bundle["artifacts"].reverse()
            self.save_bundle(root, bundle)
            reversed_result = self.validate(root)
            self.assertEqual(original["valid"], reversed_result["valid"])
            self.assertEqual(original["errors"], reversed_result["errors"])
            self.assertEqual(original["artifacts"], reversed_result["artifacts"])
            self.assertEqual(original["bundle_digest"], reversed_result["bundle_digest"])

    def test_upstream_p1_p2_hashes_remain_pinned(self):
        for relative, expected in PINNED.items():
            path = link.COMPANY_ROOT / relative
            self.assertEqual(expected, sha(path), relative)


if __name__ == "__main__":
    unittest.main()
