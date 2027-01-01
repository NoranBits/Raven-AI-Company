"""Deterministic offline Visual Guide generation and input validation."""
import copy
import json
import sys
import tempfile
import unittest
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Documentation/scripts'))
from generate_module_views import build_outputs, EN
from guide.generator import generate, _model, _locale_registry, _read, _validate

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

    def test_root_readme_points_to_live_guide_with_offline_fallback(self):
        readme=(ROOT/'README.md').read_text(encoding='utf-8')
        self.assertIn('[Visual Guide](https://noranbits.github.io/Raven-AI-Company/)',readme)
        self.assertIn('For offline use',readme)
        self.assertIn('download `Documentation/Visual/guide/index.html` from GitHub with **Raw**',readme)
        self.assertNotIn('[Visual Guide](Documentation/Visual/guide/index.html)',readme)

    def test_current_and_historical_revisions_stay_distinct(self):
        revision='a'*40
        en=_model('en',self.en,self.core,self.plan,self.fixtures,self.en,current_revision=revision,current_branch='review-fixture')
        self.assertEqual(en['snapshot'],revision)
        self.assertEqual(en['branch'],'review-fixture')
        self.assertEqual(en['revisions'],{})
        g4=en['gates'][4]['records'][0]
        self.assertEqual(g4['path'],'.raven/evidence/g4-semantic-building-blocks/README.md')
        self.assertEqual(g4['sources'],['.raven/evidence/g4-semantic-building-blocks/composition-v3/runtime/runtime-batch-v3.json'])
        self.assertEqual(g4['commit'],'c798166a0dea31dd09f6d23d6d46dd82a680ae98')
        self.assertEqual(g4['tested'],'eafbcbcfb74d8dd7e88789737f46f075d0963b6a')
        g6=en['gates'][6]['records'][0]
        self.assertEqual(g6['commit'],'f33dbb2a747ad16f52b203328c9419971ffb3fa2')
        self.assertEqual(g6['tested'],'c7c4abd2aed8c499f8dbc180927e8c4255836e58')

    def test_existing_usage_acceptance_checks_remain_in_gate_sections(self):
        quality=self.projected['Architecture/Quality-Guide.md']
        g5=quality.split('### Gate g5-control',1)[1].split('### Gate g6-integrate',1)[0]
        g6=quality.split('### Gate g6-integrate',1)[1].split('## Modules',1)[0]
        retained=(
            ('collect/reconcile provider-reported usage now at the narrowest available model/task/resource scope; keep missing attribution UNKNOWN, not zero',g5),
            ('after G0/G2 pass, enforce the owner-approved token ceiling at the host dispatch boundary; compare measured usage in the same unit, and never claim under-limit when any required measurement is unknown',g5),
            ('evaluate task success from the applicable gate/check matrix and its evidence; keep task outcome separate from model/provider cost and avoid a universal blended score',g5),
            ('keep adaptive learning/calibration NOT_STARTED until both G0 usage integration and G2 durable memory/reopen pass',g5),
            ('report each gate-matrix check with revision-bound evidence and measured model/task/resource usage; keep FIX/DEVELOP (or other goal-specific work class) as task metadata, not a fixed vendor policy',g6),
            ('pass an under-X claim only when the owner-set X and all relevant usage measurements use the same compatible token/resource unit',g6),
        )
        for text,gate in retained:
            with self.subTest(check=text[:32]): self.assertIn(f'- [ ] {text}',gate)

    def test_rejects_bad_ids_and_edges(self):
        data=_model('en',self.en,self.core,self.plan,self.fixtures,self.en)
        duplicate=copy.deepcopy(data);duplicate['modules'].append(copy.deepcopy(data['modules'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate module IDs'):_validate(duplicate)
        dangling=copy.deepcopy(data);dangling['edges'][0]['to']='missing'
        with self.assertRaisesRegex(ValueError,'unknown module'):_validate(dangling)
        invalid_icon=copy.deepcopy(data);invalid_icon['modules'][0]['icon']='missing-icon'
        with self.assertRaisesRegex(ValueError,'unknown SVG icon'):_validate(invalid_icon)

    def test_generation_is_deterministic_and_check_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'guide'
            first=generate(self.projected,target)
            before={p:p.read_bytes() for p in first}
            second=generate(self.projected,target)
            self.assertEqual({p:p.read_bytes() for p in second},before)
            self.assertEqual(generate(self.projected,target,check=True),second)

    def test_locale_picker_is_keyboard_native_and_bundled(self):
        registry=_locale_registry()
        self.assertEqual([x['code'] for x in registry],['en','hu'])
        self.assertTrue(all((ROOT/'Documentation/scripts/guide'/x['overlay']).is_file() for x in registry))
        with tempfile.TemporaryDirectory() as tmp:
            pages=generate(self.projected,Path(tmp)/'guide')
            html=pages[Path(tmp)/'guide'/'index.html'].decode('utf-8')
            self.assertIn('flag-en',html)
            self.assertIn('flag-hu',html)
            self.assertIn('aria-label="${x.name}"',html)
            self.assertIn('aria-current="page"',html)
            self.assertIn('<details class="locale">',html)
            self.assertIn('href="${x.file}"',html)
            self.assertIn('c798166a0dea31dd09f6d23d6d46dd82a680ae98',html)
            self.assertIn('f33dbb2a747ad16f52b203328c9419971ffb3fa2',html)
            self.assertIn('files([r.path],r.commit)',html)
            self.assertIn('link(p,r.commit)',html)
            self.assertIn('const LANGUAGES=D.locales',html)
            self.assertNotIn("const LANGUAGES=[",html)

    def test_public_work_snapshot_is_dated_and_not_live_telemetry(self):
        model=_model('en',self.en,self.core,self.plan,self.fixtures,self.en)
        self.assertEqual(model['workSnapshot']['pr'],8)
        self.assertEqual(model['workSnapshot']['target'],'experimental')
        self.assertEqual(model['workSnapshot']['next'],'main')
        for lang in ('en','hu'):
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as tmp:
                page=generate(self.projected,Path(tmp)/'guide')[Path(tmp)/'guide'/('index.html' if lang=='en' else 'hu.html')].decode('utf-8')
                self.assertIn('Public work status' if lang=='en' else 'Nyilvános munkaállapot',page)
                self.assertIn("Raven-AI-Company/pull/'+w.pr",page)
                self.assertIn('Promotion not evidenced' if lang=='en' else 'Továbblépés nem igazolt',page)
                self.assertIn('no agent activity is inferred' if lang=='en' else 'agent-aktivitásra nem következtetünk',page)
                self.assertIn('normalizePublicPull',page)
                self.assertIn('work-target-name',page)
                self.assertNotIn('target.textContent=status.target',page)
                self.assertIn("credentials:'omit'",page)
                self.assertEqual(page.count('api.github.com/repos/NoranBits/Raven-AI-Company/pulls/'),1)
                self.assertNotIn('setInterval(',page)
                self.assertIn('PR #8 status only' if lang=='en' else 'Csak a 8-as PR állapota',page)
                self.assertIn('@media(prefers-reduced-motion:reduce)',page)

    def test_hierarchy_and_tour_icons_reference_bundled_symbols(self):
        re=__import__('re')
        symbols=set(re.findall(r'<symbol id="([^"]+)"',(ROOT/'Documentation/scripts/guide/icons.svg').read_text(encoding='utf-8')))
        en=_model('en',self.en,self.core,self.plan,self.fixtures,self.en)
        hu=_model('hu',self.en,self.core,self.plan,self.fixtures,self.hu)
        for model in (en,hu):
            self.assertTrue(all(m['icon'] in symbols for m in model['modules']))
            self.assertTrue(all(t['icon'] in symbols for t in model['tours']))
            self.assertEqual([t['icon'] for t in model['tours']],[t['icon'] for t in en['tours']])
        hu_modules={m['id']:m for m in hu['modules']}
        self.assertEqual([hu_modules[i]['title'] for i in ('owner','boards','ceo','workshop','agent')],['Tulajdonos','Stratégiai és műszaki testületek','CEO / helyi koordinátor','Műhely','Agent / végrehajtó'])
        with tempfile.TemporaryDirectory() as tmp:
            pages=generate(self.projected,Path(tmp)/'guide')
            for output in pages.values():
                html=output.decode('utf-8')
                for icon in re.findall(r'<use href="#([^"]+)"',html):
                    if not icon.startswith('${'): self.assertIn(icon,symbols,icon)

    def test_original_icons_keep_shape_with_soft_gradients_and_favicon(self):
        import re
        from urllib.parse import unquote
        from xml.etree import ElementTree as ET
        source=(ROOT/'Documentation/scripts/guide/icons.svg').read_text(encoding='utf-8')
        app=(ROOT/'Documentation/scripts/guide/app.html').read_text(encoding='utf-8')
        css=(ROOT/'Documentation/scripts/guide/style.css').read_text(encoding='utf-8')
        original='M8 39c6-11 13-15 18-21-3-7 2-14 10-12l10 8-11 1c-1 16-9 24-23 27l-8 0zM9 35l-5-7 14 1M22 30l-7 14'
        raven=re.search(r'<symbol id="raven" viewBox="0 0 48 48">(.*?)</symbol>',source).group(1)
        self.assertIn(original,raven)
        self.assertIn('fill="#ffd27b"',raven)
        self.assertTrue({'icon-cyan','icon-violet','icon-amber','icon-mint'}<=set(re.findall(r'<linearGradient id="([^"]+)"',source)))
        self.assertIn('class="ico ico-${id}"',app)
        self.assertIn('stroke:var(--icon-paint,url(#icon-cyan))',css)
        self.assertIn('.ico-tree,.ico-code,.ico-stack,.ico-book,.ico-search,.ico-db,.ico-filter,.ico-vector,.ico-scope,.ico-lock,.ico-box,.ico-file',css)
        with tempfile.TemporaryDirectory() as tmp:
            pages=generate(self.projected,Path(tmp)/'guide')
            self.assertEqual({p.name for p in pages},{'index.html','hu.html','icons.svg','style.css'})
            for name in ('index.html','hu.html'):
                html=pages[Path(tmp)/'guide'/name].decode('utf-8')
                match=re.search(r'<link rel="icon" type="image/svg\+xml" href="(data:image/svg\+xml,[^"]+)"',html)
                self.assertIsNotNone(match)
                favicon=ET.fromstring(unquote(match.group(1).split(',',1)[1]))
                self.assertEqual(favicon.attrib['viewBox'],'0 0 48 48')
                self.assertEqual(favicon.find('{http://www.w3.org/2000/svg}use').attrib['href'],'#raven')
                self.assertIn(original,unquote(match.group(1)))

    def test_functional_color_roles_drive_graph_and_connection_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            pages=generate(self.projected,Path(tmp)/'guide')
            for name in ('index.html','hu.html'):
                html=pages[Path(tmp)/'guide'/name].decode('utf-8')
                self.assertIn('const moduleTones={owner:',html)
                self.assertIn('const edgeTone=e=>',html)
                self.assertIn('stroke="url(#icon-${tone})"',html)
                self.assertIn('marker-end="url(#arrow-${tone})"',html)
                self.assertIn('edge-arrow tone-${edgeTone(e)}',html)
                self.assertIn('colorKey()',html)
                self.assertIn('Evidence & verification',html)
                self.assertIn('Bizonyíték és ellenőrzés',html)
                self.assertIn('.tone-mint{--tone:#8cebc0}',html)
                self.assertIn('.tone-violet{--tone:#c3a5ff}',html)

if __name__=='__main__': unittest.main()
