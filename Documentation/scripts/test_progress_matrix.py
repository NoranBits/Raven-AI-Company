import unittest
from generate_progress_matrix import progress, render_md, render_svg

class MatrixTests(unittest.TestCase):
    graph={'data':[['a','1','A'],['b','2','B']]}
    plan={'nodes':[{'id':'g0','state':'DESIGN','example_tests':['a.1']},{'id':'g1','state':'DESIGN','example_tests':['a.1','b.1']}]}
    fixtures={'cases':[{'id':'a.1','module':'Architecture/Modules/a.md'},{'id':'b.1','module':'Architecture/Modules/b.md'}]}
    def run_report(self, statuses=()): return progress(self.graph,self.plan,self.fixtures,statuses,'rev','deps')
    def valid(self):return dict(module_id='a',revision='rev',dependency_fingerprint='deps',verification_status='VERIFIED',implementation_status='IMPLEMENTED',verification_scope='ISOLATED',verified_test_ids=['a.1'],evidence_refs=['receipt'])
    def test_missing_evidence_and_no_double_count(self):
        r=self.run_report(); self.assertEqual(r['total']['target'],2);self.assertEqual(r['total']['verified'],0);self.assertEqual(r['evidence_status'],'NOT_RUN');self.assertIn('not zero correctness',render_md(r));self.assertIn('RAVEN / MODULE PROGRESS',render_svg(r))
    def test_isolated_and_integration_are_distinct(self):
        a=self.valid();r=self.run_report([a]);self.assertEqual((r['total']['verified'],r['total']['integrated']),(1,0));a['verification_scope']='INTEGRATION';self.assertEqual(self.run_report([a])['total']['integrated'],1)
    def test_stale_and_wrong_module_are_rejected(self):
        a=self.valid();a['revision']='old';self.assertRaisesRegex(ValueError,'stale',self.run_report,[a]);a=self.valid();a['verified_test_ids']=['b.1'];self.assertRaisesRegex(ValueError,'belong',self.run_report,[a])
    def test_duplicate_unproven_records_rejected(self):
        a=self.valid();self.assertRaisesRegex(ValueError,'duplicate',self.run_report,[a,a]);a['evidence_refs']=[];self.assertRaisesRegex(ValueError,'lacks',self.run_report,[a])
    def test_partial_does_not_count(self):
        a=self.valid();a['verification_status']='PARTIAL';self.assertEqual(self.run_report([a])['total']['verified'],0)

if __name__=='__main__':unittest.main()
