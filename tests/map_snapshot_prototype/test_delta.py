"""MAP-02 parse-tree reuse checks against the clean MAP-01 mapper."""
import unittest

from tests.map_snapshot_prototype import mapper as clean_mapper
from tests.map_snapshot_prototype.incremental import Session


class DeltaAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.Session = Session
        cls.clean = clean_mapper

    def call(self, s, files, *, project='synthetic', workspace='delta-fixture', revision='r1', allowlist=None):
        if allowlist is None: allowlist = tuple(sorted(files))
        snapshot = s.refresh(project=project, workspace=workspace, revision=revision,
                             files=files, allowlist=allowlist)
        return snapshot, dict(s.stats)

    def clean_map(self, files, **scope):
        defaults=dict(project='synthetic',workspace='delta-fixture',revision='r1')
        defaults.update(scope)
        return self.clean.map_snapshot(**defaults,files=files,allowlist=tuple(sorted(files)))

    def test_change_rename_delete_add_unchanged_replay_and_scope(self):
        initial={
          'py/alpha.py':b'def alpha(x):\n    return x + 1\n',
          'cpp/beta.cpp':b'int beta(int x) { return x + 2; }\n',
          'py/gamma.py':b'def gamma():\n    return 3\n',
          'cpp/delta.cpp':b'int delta() { return 4; }\n',
        }
        s=self.Session()
        first,st=self.call(s,initial)
        self.assertEqual(st,{'parsed':sorted(initial),'reused':[],'removed':[]})
        self.assertEqual(first,self.clean_map(initial))
        updated={
          'py/alpha.py':initial['py/alpha.py'],
          'cpp/beta.cpp':b'int beta(int x) { return x + 9; }\n',
          'py/gamma_renamed.py':initial['py/gamma.py'],
          'cpp/new.cpp':b'bool fresh() { return true; }\n',
        }
        second,st=self.call(s,updated,revision='r2')
        self.assertEqual(st,{'parsed':['cpp/beta.cpp','cpp/new.cpp','py/gamma_renamed.py'],
                             'reused':['py/alpha.py'],'removed':['cpp/delta.cpp','py/gamma.py']})
        self.assertEqual(second,self.clean_map(updated,revision='r2'))
        replay,st=self.call(s,updated,revision='r2')
        self.assertEqual(st,{'parsed':[],'reused':sorted(updated),'removed':[]})
        self.assertEqual(replay,self.clean_map(updated,revision='r2'))
        changed_scope,st=self.call(s,updated,project='other-project',revision='r2')
        self.assertEqual(st,{'parsed':sorted(updated),'reused':[],'removed':[]})
        self.assertEqual(changed_scope,self.clean_map(updated,project='other-project',revision='r2'))

    def test_invalid_allowlist_rejected(self):
        s=self.Session()
        with self.assertRaises((ValueError,TypeError)):
            self.call(s,{'py/a.py':b'def a(): pass\n'},allowlist=('../escape.py',))
        with self.assertRaises((ValueError,TypeError)):
            self.call(s,{'py/a.py':b'def a(): pass\n'},allowlist=('py/a.py','py/a.py'))

if __name__=='__main__': unittest.main()
