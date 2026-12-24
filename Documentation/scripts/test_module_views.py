"""Synthetic extension tests; no Raven runtime or model dispatch."""
import json
import unittest
from generate_module_views import build_outputs, CORE, EXTRAS, TRANSLATIONS, EN, HU
from quality_views import GLOSSARY, VIEW

def node(key, number):
    return [key, number, key.title(), "governance", "◆", "Purpose", "Behavior",
            "Example", "Input", "Output", "Context", "Risk", "Unknown", []]

class ModuleViewsTests(unittest.TestCase):
    def fixture(self):
        names=["owner","worker"]
        core={"data":[node(n,str(i+1)) for i,n in enumerate(names)],
              "edges":[["owner","worker","task","request"],["worker","owner","result","return"]]}
        plan={"nodes":[{"id":"G0", "depends_on":[], "modules":[f"Architecture/Modules/{n}.md" for n in names],
                        "contracts":[], "example_tests":names}]}
        fixtures={"cases":[{"id":n,"module":f"Architecture/Modules/{n}.md"} for n in names]}
        docs={CORE:json.dumps(core),EXTRAS:json.dumps({"data":[],"edges":[]}),
              TRANSLATIONS:json.dumps({"nodes":{},"edges":{}}),GLOSSARY:json.dumps({"terms":[]}),".raven/generation-plan.json":json.dumps(plan),
              "Architecture/Regression-Fixtures.json":json.dumps(fixtures),
              "Architecture/README.md":"# Index\n<!-- BEGIN GENERATED MODULE INDEX -->\n<!-- END GENERATED MODULE INDEX -->\n",
              **{f"Architecture/Modules/{n}.md":"# "+n+"\n## Connections\nold\n## Responsibility\nPreserve me.\n" for n in names}}
        return core,plan,fixtures,docs

    def render(self,core,plan,fixtures,docs):
        docs.update({CORE:json.dumps(core),".raven/generation-plan.json":json.dumps(plan),
                     "Architecture/Regression-Fixtures.json":json.dumps(fixtures)})
        return build_outputs(docs.__getitem__,docs.__contains__)

    def test_new_module_propagates_to_both_ends_and_maps(self):
        core,plan,fixtures,docs=self.fixture()
        core["data"].append(node("reviewer","3"))
        core["edges"] += [["worker","reviewer","review","request"],["reviewer","worker","evidence","return"]]
        path="Architecture/Modules/reviewer.md"
        docs[path]="# Reviewer\n## Connections\nplaceholder\n## Responsibility\nPreserve me.\n"
        plan["nodes"][0]["modules"].append(path)
        plan["nodes"][0]["example_tests"].append("reviewer")
        fixtures["cases"].append({"id":"reviewer","module":path})
        outputs,stats=self.render(core,plan,fixtures,docs)
        self.assertEqual(stats,{"modules":3,"connections":4,"gates":1,"fixtures":3})
        self.assertIn("reviewer.md",outputs["Architecture/Modules/worker.md"])
        self.assertIn("worker.md",outputs[path])
        self.assertIn("Preserve me.",outputs[path])
        self.assertIn("reviewer.md",outputs["Architecture/README.md"])
        self.assertIn("### Module reviewer",outputs[VIEW])
        self.assertIn("Quality-Guide.md#module-reviewer",outputs[path])
        self.assertEqual(json.loads(outputs[EN])["edges"],json.loads(outputs[HU])["edges"])
        self.assertEqual(json.loads(outputs[EN])["logical_module_count"],3)
        self.assertEqual(json.loads(outputs[HU])["logical_module_count"],3)
        docs.update(outputs)
        self.assertEqual(self.render(core,plan,fixtures,docs)[0],outputs)

    def test_missing_return_path_blocks(self):
        core,plan,fixtures,docs=self.fixture();core["edges"].pop()
        with self.assertRaisesRegex(ValueError,"feedback"):
            self.render(core,plan,fixtures,docs)

    def test_missing_fixture_blocks(self):
        core,plan,fixtures,docs=self.fixture();fixtures["cases"].pop()
        with self.assertRaisesRegex(ValueError,"fixture"):
            self.render(core,plan,fixtures,docs)

    def test_gate_cycle_blocks(self):
        core,plan,fixtures,docs=self.fixture();plan["nodes"][0]["depends_on"]=["G0"]
        with self.assertRaisesRegex(ValueError,"cycle"):
            self.render(core,plan,fixtures,docs)

    def test_unknown_edge_blocks(self):
        core,plan,fixtures,docs=self.fixture();core["edges"].append(["worker","missing","x","y"])
        with self.assertRaisesRegex(ValueError,"endpoint"):
            self.render(core,plan,fixtures,docs)

    def test_wrong_gate_assignment_blocks_even_with_full_global_coverage(self):
        core,plan,fixtures,docs=self.fixture()
        plan["nodes"]=[{"id":"G0", "depends_on":[], "modules":["Architecture/Modules/owner.md"], "contracts":[], "example_tests":["worker"]},
                       {"id":"G1", "depends_on":["G0"], "modules":["Architecture/Modules/worker.md"], "contracts":[], "example_tests":["owner"]}]
        with self.assertRaisesRegex(ValueError,"Gate-local fixture mismatch"):
            self.render(core,plan,fixtures,docs)
        plan["nodes"][0]["cross_module_examples"]={"worker":"Explicit cross-module boundary"}
        plan["nodes"][1]["cross_module_examples"]={"owner":"Explicit cross-module boundary"}
        self.render(core,plan,fixtures,docs)

    def test_glossary_definition_required(self):
        core,plan,fixtures,docs=self.fixture()
        docs[GLOSSARY]=json.dumps({"terms":[{"id":"scope","term":"Scope","modules":["owner"],"definition":"missing.md"}]})
        with self.assertRaisesRegex(ValueError,"Missing glossary definition"):
            self.render(core,plan,fixtures,docs)

if __name__=="__main__":unittest.main()
