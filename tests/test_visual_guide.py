"""Deterministic offline Visual Guide generation and input validation."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Documentation/scripts'))
from generate_module_views import build_outputs, EN
from guide.generator import generate, _model, _read, _validate

def projections():
    return build_outputs(lambda p:(ROOT/p).read_text(encoding='utf-8'),lambda p:(ROOT/p).exists())[0]

class VisualGuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projected=projections()
        cls.core=_read('Architecture/Architecture-Graph.json')
        cls.plan=_read('.raven/generation-plan.json')
        cls.fixtures=_read('Architecture/Regression-Fixtures.json')
        cls.en=json.loads(cls.projected[EN])
        cls.hu=json.loads(cls.projected['Documentation/src/data/architecture-map.hu.json'])

    def test_bilingual_topology_and_fixture_parity(self):
        en=_model('en',self.en,self.core,self.plan,self.fixtures,self.en)
        hu=_model('hu',self.en,self.core,self.plan,self.fixtures,self.hu)
        self.assertEqual([m['id'] for m in en['modules']],[m['id'] for m in hu['modules']])
        self.assertEqual([(e['from'],e['to']) for e in en['edges']],[(e['from'],e['to']) for e in hu['edges']])
        self.assertEqual(en['fixtures'],hu['fixtures'])
        self.assertEqual((len(en['modules']),len(en['edges']),len(en['gates']),len(en['fixtures'])),(21,58,8,60))

    def test_rejects_bad_ids_and_edges(self):
        data=_model('en',self.en,self.core,self.plan,self.fixtures,self.en)
        duplicate=copy.deepcopy(data);duplicate['modules'].append(copy.deepcopy(data['modules'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate module IDs'):_validate(duplicate)
        dangling=copy.deepcopy(data);dangling['edges'][0]['to']='missing'
        with self.assertRaisesRegex(ValueError,'unknown module'):_validate(dangling)

    def test_generation_is_deterministic_and_check_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'guide'
            first=generate(self.projected,target)
            before={p:p.read_bytes() for p in first}
            second=generate(self.projected,target)
            self.assertEqual({p:p.read_bytes() for p in second},before)
            self.assertEqual(generate(self.projected,target,check=True),second)

    def test_locale_picker_is_keyboard_native_and_bundled(self):
        with tempfile.TemporaryDirectory() as tmp:
            pages=generate(self.projected,Path(tmp)/'guide')
            html=pages[Path(tmp)/'guide'/'index.html'].decode('utf-8')
            self.assertIn('flag-en',html)
            self.assertIn('flag-hu',html)
            self.assertIn('aria-label="${x.name}"',html)
            self.assertIn('aria-current="page"',html)
            self.assertIn('<details class="locale">',html)
            self.assertIn("file:'hu.html'",html)
            self.assertIn('26fd7b5ae970a2ce7fcddfd06dfab821a7836569',html)
            self.assertIn('f33dbb2a747ad16f52b203328c9419971ffb3fa2',html)

if __name__=='__main__': unittest.main()
