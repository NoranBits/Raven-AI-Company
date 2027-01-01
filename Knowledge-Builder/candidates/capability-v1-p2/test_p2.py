import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import validator

ROOT = Path(__file__).parent


class P2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifact = json.loads((ROOT / "artifact.json").read_text(encoding="utf-8"))

    def test_candidate_package_and_knowledge_proof_pass(self):
        self.assertEqual([], validator.validate(self.artifact))
        skill = json.loads((ROOT / "skill-envelope.json").read_text(encoding="utf-8"))
        self.assertEqual([], validator.validate(skill))
        schema = json.loads((ROOT / "schema.json").read_text(encoding="utf-8"))
        self.assertEqual("https://json-schema.org/draft/2020-12/schema", schema["$schema"])

    def test_bundled_verifier_reports_fixture_match(self):
        command = [sys.executable, "-B", "evidence-hash-check/scripts/verify_manifest.py", "evidence-hash-check/assets/fixtures/manifest.json"]
        result = json.loads(subprocess.check_output(command, cwd=ROOT, text=True))
        self.assertTrue(result["valid"])
        self.assertEqual(1, len(result["pairs"]))

    def test_near_miss_scope_is_rejected(self):
        item = copy.deepcopy(self.artifact)
        item["scope"] = "other-project"
        item["digest"] = validator.digest(item)
        self.assertIn("WRONG_SCOPE", validator.validate(item))

    def test_stale_evidence_hash_fails_in_temporary_fixture(self):
        item = copy.deepcopy(self.artifact)
        with tempfile.TemporaryDirectory() as temp:
            evidence = Path(temp) / "evidence.txt"
            evidence.write_text("changed harmless fixture\n", encoding="utf-8")
            item["payload"]["evidence_ref"] = "evidence.txt"
            item["digest"] = validator.digest(item)
            self.assertIn("STALE_EVIDENCE", validator.validate(item, root=temp))

    def test_unsafe_evidence_refs_are_rejected_before_hash_read(self):
        for unsafe in ("../outside.txt", str(ROOT / "artifact.json"), "sub/../../outside.txt"):
            item = copy.deepcopy(self.artifact)
            item["payload"]["evidence_ref"] = unsafe
            item["digest"] = validator.digest(item)
            with mock.patch.object(validator, "file_hash", wraps=validator.file_hash) as hash_file:
                errors = validator.validate(item)
            self.assertIn("MISSING_OR_OUT_OF_SCOPE_EVIDENCE", errors)
            self.assertNotIn((ROOT / unsafe).resolve(), [Path(call.args[0]).resolve() for call in hash_file.call_args_list if call.args])

    def test_resolved_symlink_or_junction_escape_is_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            root = Path(temp)
            target = Path(outside) / "fixture.txt"
            target.write_text("synthetic external sentinel\n", encoding="utf-8")
            original_resolve = Path.resolve

            def resolved(path, strict=False):
                if path.name == "escape.txt":
                    return target
                return original_resolve(path, strict=strict)

            with mock.patch.object(Path, "resolve", new=resolved):
                self.assertIsNone(validator.resolve_scoped_file(root, "escape.txt"))

    def test_skill_evaluation_ref_and_member_paths_are_scoped(self):
        item = json.loads((ROOT / "skill-envelope.json").read_text(encoding="utf-8"))
        item["payload"]["evaluation_ref"] = "../outside-rubric.md"
        item["payload"]["members"].append(copy.deepcopy(item["payload"]["members"][0]))
        item["payload"]["members"].append({"path": "../outside.txt", "sha256": "0" * 64, "rights": "cleared"})
        alias = copy.deepcopy(item["payload"]["members"][0])
        alias["path"] = "./SKILL.md"
        item["payload"]["members"].append(alias)
        item["digest"] = validator.digest(item)
        errors = validator.validate(item)
        self.assertIn("MISSING_OR_OUT_OF_SCOPE_EVALUATION", errors)
        self.assertIn("MISSING_OR_OUT_OF_SCOPE_MEMBER:../outside.txt", errors)
        self.assertTrue(any(error.startswith("DUPLICATE_MEMBER_REF:") for error in errors))

        missing = json.loads((ROOT / "skill-envelope.json").read_text(encoding="utf-8"))
        missing["payload"]["evaluation_ref"] = "references/does-not-exist.md"
        missing["digest"] = validator.digest(missing)
        self.assertIn("MISSING_OR_OUT_OF_SCOPE_EVALUATION", validator.validate(missing))

    def test_malformed_artifacts_are_reported_without_raising(self):
        self.assertIn("MALFORMED_ARTIFACT", validator.validate(None))
        self.assertIn("MALFORMED_PAYLOAD", validator.validate({"payload": []}))
        self.assertIn("KIND", validator.validate({"kind": []}))
        with tempfile.TemporaryDirectory() as temp:
            malformed = Path(temp) / "bad.json"
            malformed.write_text("{not-json", encoding="utf-8")
            self.assertEqual(["MALFORMED_INPUT"], validator.validate_file(malformed))

    def test_missing_proof_fails(self):
        item = copy.deepcopy(self.artifact)
        item["evidence_status"] = "unknown"
        item["digest"] = validator.digest(item)
        self.assertIn("PROOF_NOT_VERIFIED", validator.validate(item))

    def test_payload_field_types_fail_closed(self):
        knowledge = copy.deepcopy(self.artifact)
        knowledge["payload"]["conditions"] = "only a string"
        knowledge["digest"] = validator.digest(knowledge)
        self.assertIn("KNOWLEDGE_PROOF", validator.validate(knowledge))

        skill = json.loads((ROOT / "skill-envelope.json").read_text(encoding="utf-8"))
        for field, value in (("trigger", ["wrong type"]), ("non_goals", "wrong type"),
                             ("proof_required", [None])):
            broken = copy.deepcopy(skill)
            broken["payload"][field] = value
            broken["digest"] = validator.digest(broken)
            self.assertIn("SKILL_ENVELOPE", validator.validate(broken))

    def test_skill_folder_matches_manifest_name(self):
        skill = json.loads((ROOT / "skill-envelope.json").read_text(encoding="utf-8"))
        declared_name = (ROOT / skill["payload"]["package_root"] / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: evidence-hash-check", declared_name)
        self.assertEqual([], validator.validate(skill))

    def test_wrong_scope_skill_fails(self):
        item = json.loads((ROOT / "skill-envelope.json").read_text(encoding="utf-8"))
        item["scope"] = "other-project"
        item["digest"] = validator.digest(item)
        self.assertIn("WRONG_SCOPE", validator.validate(item))

    def test_denied_write_stays_outside_scope(self):
        allowed = ROOT / "evidence-hash-check"
        self.assertFalse(validator.validate_write_request(ROOT / "outside.txt", allowed))
        self.assertTrue(validator.validate_write_request(allowed / "new.txt", allowed))

    def test_repeatable_output_and_p1_hash_parity(self):
        command = [sys.executable, "-B", "validator.py"]
        first = subprocess.check_output(command, cwd=ROOT, text=True)
        second = subprocess.check_output(command, cwd=ROOT, text=True)
        self.assertEqual(first, second)
        known = {
            "schemas/capability-artifact.json": "d153dec4094adb4b91484d1254409ce5dd030a4f2f1d2118cc1374de2cceccef",
            "validator.py": "8808773dd004439621252717097f140f4a0cfb6ac70a9e3aae1731cd52c2e0e8",
            "test_validator.py": "f09812e8e6552aceee68bd70e91d8e87a8b3935803ef168bfd65b9a27cc48a24",
        }
        p1 = ROOT.parent / "capability-v1"
        for rel, expected in known.items():
            actual = hashlib.sha256((p1 / rel).read_bytes()).hexdigest()
            self.assertEqual(expected, actual, rel)
        p1_command = [sys.executable, "-B", "-m", "unittest", "-v", "test_validator.py"]
        subprocess.check_call(p1_command, cwd=p1)


if __name__ == "__main__":
    unittest.main()


