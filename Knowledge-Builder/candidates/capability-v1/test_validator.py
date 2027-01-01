import copy
import json
import unittest
from pathlib import Path

import validator

ROOT = Path(__file__).parent


def load(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))


def seal(item):
    item["digest"] = validator.content_digest(item)
    return item


def fixture_catalog():
    fragment = load("fragment")
    role = load("role")
    fragment["status"] = role["status"] = "approved"
    fragment["evidence_status"] = role["evidence_status"] = "verified"
    seal(fragment)
    role["depends_on"][0]["digest"] = fragment["digest"]
    seal(role)
    return [role, fragment]


def ref(item):
    return {"id": item["id"], "version": item["version"],
            "digest": item["digest"], "scope": item["scope"]}


class ContractTests(unittest.TestCase):
    def test_schema_declaration_and_local_refs_are_well_formed(self):
        self.assertEqual("https://json-schema.org/draft/2020-12/schema", validator.SCHEMA["$schema"])
        self.assertEqual("urn:raven:capability-artifact:1", validator.SCHEMA["$id"])
        self.assertIn("role", validator.SCHEMA["$defs"])
        self.assertIn("task-brief", validator.SCHEMA["$defs"])
        refs = []
        def collect(node):
            if isinstance(node, dict):
                if "$ref" in node: refs.append(node["$ref"])
                for child in node.values(): collect(child)
            elif isinstance(node, list):
                for child in node: collect(child)
        collect(validator.SCHEMA)
        for ref in refs:
            self.assertTrue(ref.startswith("#/"), ref)
            target = validator.SCHEMA
            for part in ref[2:].split("/"):
                target = target[part.replace("~1", "/").replace("~0", "~")]

    def test_four_examples_are_schema_valid(self):
        for name in ("role", "fragment", "brief-template", "task-brief"):
            with self.subTest(name=name):
                self.assertEqual([], validator.errors_for_schema(load(name)))

    def test_missing_and_stale_reference_fail(self):
        catalog = fixture_catalog()
        catalog[0]["depends_on"][0]["id"] = "raven:fragment:missing"
        self.assertTrue(any(x.startswith("MISSING_OR_STALE_REF") for x in validator.validate_catalog(catalog)))
        catalog = fixture_catalog()
        catalog[0]["depends_on"][0]["digest"] = "0" * 64
        self.assertIn("STALE_REF:raven:fragment:handoff@1.0.0", validator.validate_catalog(catalog))

    def test_same_id_version_with_conflicting_bytes_fails(self):
        catalog = fixture_catalog()
        twin = copy.deepcopy(catalog[0])
        twin["summary"] = "Conflicting bytes with reused immutable identity."
        seal(twin)
        self.assertTrue(any(x.startswith("CONFLICTING_ID_VERSION") for x in validator.validate_catalog(catalog + [twin])))

    def test_rename_keeps_logical_id_but_changes_digest(self):
        original = load("fragment")
        moved = copy.deepcopy(original)
        moved["provenance"]["source"] = "renamed/location.md"
        seal(moved)
        self.assertEqual(original["id"], moved["id"])
        self.assertEqual(original["logical_id"], moved["logical_id"])
        self.assertNotEqual(original["digest"], moved["digest"])
        self.assertNotIn("PATH_DERIVED_ID", validator.validate_catalog([moved]))

    def test_identical_bytes_across_scopes_are_not_deduplicated(self):
        left, right = load("fragment"), load("fragment")
        right["scope"] = "another-project:design"
        right["id"] = "other:fragment:handoff"
        right["logical_id"] = validator.canonical_logical_id(right)
        seal(left); seal(right)
        self.assertEqual(left["provenance"]["sha256"], right["provenance"]["sha256"])
        self.assertNotEqual(left["digest"], right["digest"])
        self.assertNotEqual(left["id"], right["id"])
        self.assertEqual([], validator.validate_catalog([left, right]))

    def test_unknown_capability_fails_schema(self):
        task = load("task-brief")
        task["capabilities"].append("teleport")
        self.assertTrue(any("capabilities" in x for x in validator.errors_for_schema(task)))

    def test_duplicate_primary_secondary_is_rejected(self):
        catalog = fixture_catalog()
        task = load("task-brief")
        task["role"] = ref(catalog[0]); task["primary_skill"] = ref(catalog[0])
        task["secondary_skill"] = {**ref(catalog[0]), "distinct_check": "different evidence check"}
        self.assertIn("DUPLICATE_PRIMARY_SKILL", validator.validate_catalog(catalog, task))

    def test_unapproved_or_retired_dependency_is_rejected(self):
        catalog = fixture_catalog()
        catalog[1]["status"] = "retired"; seal(catalog[1])
        catalog[0]["depends_on"][0]["digest"] = catalog[1]["digest"]; seal(catalog[0])
        found = validator.validate_catalog(catalog)
        self.assertTrue(any(x.startswith("UNAPPROVED_DEPENDENCY") for x in found))
        self.assertTrue(any(x.startswith("RETIRED_DEPENDENCY") for x in found))

    def test_over_ceiling_and_unknown_compatibility_fail_closed(self):
        catalog = fixture_catalog()
        task = load("task-brief")
        task["role"] = ref(catalog[0]); task["primary_skill"] = ref(catalog[0])
        task["capabilities"] = ["write"]
        self.assertIn("OVER_ROLE_CEILING", validator.validate_catalog(catalog, task))
        self.assertIn("HOST_COMPATIBILITY_UNKNOWN_OR_INCOMPATIBLE",
                      validator.validate_catalog(catalog, task, host="unreal"))

    def test_missing_required_field_has_named_schema_error(self):
        brief = load("task-brief"); del brief["rollback"]
        self.assertTrue(any("rollback" in x for x in validator.errors_for_schema(brief)))

    def test_dependency_cycle_is_rejected(self):
        catalog = fixture_catalog()
        catalog[1]["depends_on"] = [ref(catalog[0])]; seal(catalog[1])
        catalog[0]["depends_on"][0]["digest"] = catalog[1]["digest"]; seal(catalog[0])
        self.assertTrue(any(x.startswith("DEPENDENCY_CYCLE") for x in validator.validate_catalog(catalog)))

    def test_deterministic_byte_output(self):
        value = load("task-brief")
        self.assertEqual(validator.deterministic_bytes(value), validator.deterministic_bytes(value))
        self.assertEqual(validator.deterministic_bytes(value), validator.deterministic_bytes(json.loads(json.dumps(value))))

    def test_unknown_rights_never_resolve_as_approved(self):
        catalog = fixture_catalog()
        catalog[1]["rights"] = "unknown"; seal(catalog[1])
        catalog[0]["depends_on"][0]["digest"] = catalog[1]["digest"]; seal(catalog[0])
        self.assertTrue(any(x.startswith("RIGHTS_NOT_CLEARED") for x in validator.validate_catalog(catalog)))


if __name__ == "__main__":
    unittest.main()
