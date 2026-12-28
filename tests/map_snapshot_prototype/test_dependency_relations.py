"""MAP-03: synthetic current import/include relation refresh, not compiler invalidation."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from raven_core.records import ReadScope
from raven_knowledge import flow
from raven_knowledge.adapters import convert_file, load_atlas
from raven_knowledge.inventory import READY, take_inventory
from raven_knowledge.index import KnowledgeIndex
from tests.test_n6_revision_reuse import CountingContentEmbedder, manifest


class DependencyRelationRefreshTests(unittest.TestCase):
    def test_unchanged_python_cpp_importers_move_restore_and_clean_target(self):
        atlas = load_atlas()
        self.assertIsNotNone(atlas)
        project = 'map03-synthetic-dependencies'
        py, cpp = 'src/pkg/consumer.py', 'src/cpp/main.cpp'
        pyt, cppt = 'src/pkg/helper.py', 'src/cpp/rates.hpp'
        constant = {py: b'from .helper import rate\n', cpp: b'#include "rates.hpp"\nint get(){ return RATE; }\n'}
        stages = [
            ('initial', {**constant, pyt: b'def rate(): return 7\n', cppt: b'#define RATE 7\n'}),
            ('moved', {**constant, 'src/pkg/sub/helper.py': b'def rate(): return 7\n',
                       'src/cpp/sub/rates.hpp': b'#define RATE 7\n', 'outside/helper.py': b'def rate(): return 99\n'}),
            ('restored_changed', {**constant, pyt: b'def rate(): return 9\n', cppt: b'#define RATE 9\n'}),
        ]
        previous = None
        counts = []
        with tempfile.TemporaryDirectory(prefix='raven-map03-synthetic-') as tmp:
            root = Path(tmp).resolve()
            for i, (label, files) in enumerate(stages):
                if i:
                    for name in stages[i - 1][1]:
                        p = root / name
                        self.assertTrue(p.resolve().is_relative_to(root))
                        p.unlink()
                for name, raw in files.items():
                    p = root / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(raw)
                inv = take_inventory(manifest(project), root, run_id='map03-' + label)
                rev = inv['revision']
                scope = ReadScope(project, 'local', rev)
                converted = {}
                for item in inv['items']:
                    if item['type'] == 'FILE' and item['status'] == READY:
                        raw = (root / item['path']).read_bytes()
                        self.assertEqual(sha256(raw).hexdigest(), item['sha256'])
                        converted[item['path']] = convert_file(item['path'], raw, project=project,
                                                                revision=rev, atlas=atlas)
                packets = flow.build_packets(inv, converted, flow._coverage(inv, converted))
                by = {p['path']: p for p in packets if p['kind'] == 'FILE'}
                stats = {'fit_texts': [], 'query_texts': []}
                clean = KnowledgeIndex(packets, scope, embedder=CountingContentEmbedder('map03', stats))
                reused = 0
                if previous is not None:
                    old_packets, old_vectors = dict(previous.packets), dict(previous.vectors)
                    s = {'fit_texts': [], 'query_texts': []}
                    refreshed = previous.refresh(packets, target_scope=scope,
                                                 embedder=CountingContentEmbedder('map03', s))
                    self.assertEqual((refreshed.packets, refreshed.vectors, refreshed.order),
                                     (clean.packets, clean.vectors, clean.order))
                    self.assertEqual((previous.packets, previous.vectors), (old_packets, old_vectors))
                    reused = len(packets) - len(s['fit_texts'])
                for p in (py, cpp):
                    self.assertEqual(by[p]['source']['content_sha256'], sha256(constant[p]).hexdigest())
                if label == 'moved':
                    self.assertEqual(by[py]['relations'], [])
                    self.assertEqual(by[cpp]['relations'], [])
                    self.assertNotIn(pyt, by)
                    self.assertNotIn(cppt, by)
                    self.assertNotIn('outside/helper.py', by)
                    self.assertIn('.helper', by[py]['payload']['external_imports'])
                    self.assertIn('rates.hpp', by[cpp]['payload']['external_imports'])
                else:
                    self.assertIn(by[pyt]['logical_id'], [e['target_logical_id'] for e in by[py]['relations']])
                    self.assertIn(by[cppt]['logical_id'], [e['target_logical_id'] for e in by[cpp]['relations']])
                    for p in (pyt, cppt):
                        self.assertEqual(by[p]['source']['content_sha256'], sha256(files[p]).hexdigest())
                counts.append((label, len(converted), len(packets), reused))
                previous = clean
        self.assertEqual(counts, [('initial', 4, 10, 0), ('moved', 4, 12, 4), ('restored_changed', 4, 12, 4)])
        print('MAP03 stages (label, conversions, packets, vector reuse):', counts)
