"""Synthetic-only regression: canonical anchors may contain punctuation."""
from hashlib import sha256
import unittest
from raven_core.records import ReadScope, Source, build_record
from tests.test_g3_retrieval_live import SDK_OK
if SDK_OK:
    from raven_memory.retrieval import DurableRetriever
    from tests.test_g3_retrieval_live import OfflineHeadPort

RAW = b'header\nneedle value\n'
SCOPE = ReadScope('anchor-fixture', 'local', 'r1')
ANCHOR = 'config:opaque:entry'


def packet(path='docs/a.md', anchor=ANCHOR, project=SCOPE.project):
    return build_record(project=project,workspace=SCOPE.workspace,revision=SCOPE.revision,
                        kind='DATA',anchor=anchor,adapter='synthetic',extractor_version='1',
                        payload={'text':'needle value'},status='OBSERVED',
                        source=Source(path,sha256(RAW).hexdigest(),'needle',2,2)).to_json()


@unittest.skipUnless(SDK_OK, "BLOCKED: SDK unavailable")
class ExactAnchorTests(unittest.TestCase):
    def test_exact_punctuated_anchor_and_existing_symbol_path(self):
        p=packet(); r=DurableRetriever(OfflineHeadPort([p]),SCOPE,source_bytes={'docs/a.md':RAW})
        for query in (ANCHOR,'needle','docs/a.md'):
            with self.subTest(query=query):
                result=r.search(query,routes=['exact']); self.assertEqual([x['version_id'] for x in result['hits']],[p['version_id']])
                self.assertEqual(result['hits'][0]['citation']['verification']['status'],'VERIFIED')
        for query in ('CONFIG:opaque:entry','config:opaque:missing'):
            self.assertEqual(r.search(query,routes=['exact'])['answer_status'],'UNKNOWN')

    def test_duplicate_anchor_preserves_scoped_distinct_sources(self):
        a,b,foreign=packet(),packet('docs/b.md'),packet('docs/foreign.md',project='foreign')
        r=DurableRetriever(OfflineHeadPort([a,b,foreign]),SCOPE,source_bytes={'docs/a.md':RAW,'docs/b.md':RAW,'docs/foreign.md':RAW})
        self.assertEqual({x['version_id'] for x in r.search(ANCHOR,routes=['exact'])['hits']},{a['version_id'],b['version_id']})

    def test_opaque_whitespace_anchors_remain_distinct(self):
        a,b=packet(anchor=ANCHOR),packet(anchor=" "+ANCHOR+" ")
        r=DurableRetriever(OfflineHeadPort([a,b]),SCOPE,source_bytes={"docs/a.md":RAW})
        self.assertEqual([x["version_id"] for x in r.search(ANCHOR,routes=["exact"])["hits"]],[a["version_id"]])
        self.assertEqual([x["version_id"] for x in r.search(" "+ANCHOR+" ",routes=["exact"])["hits"]],[b["version_id"]])

    def test_stale_and_hash_mismatch_remain_denied(self):
        p=packet()
        for port,source in ((OfflineHeadPort([p],heads={p['logical_id']:'different'}),RAW),(OfflineHeadPort([p]),b'tampered')):
            r=DurableRetriever(port,SCOPE,source_bytes={'docs/a.md':source}); self.assertEqual(r.search(ANCHOR,routes=['exact'])['answer_status'],'UNKNOWN')

if __name__=='__main__': unittest.main()
