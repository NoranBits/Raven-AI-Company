import unittest
from unittest.mock import patch

from tests.map_snapshot_prototype.mapper import MapError, map_snapshot, verify_fact
class Map01(unittest.TestCase):
 def test_mixed_repeat_and_verify(self):
  files={'x.py':b'def pyfun():\n    return 3\n','y.cpp':b'int cppfun() { return 4; }\n'}; allow=tuple(files)
  kw=dict(project='synth',workspace='fixture',revision='rev1',files=files,allowlist=allow)
  a=map_snapshot(**kw); b=map_snapshot(**kw); self.assertEqual(a,b); self.assertEqual(a['accounted'],2)
  for path,name in [('x.py','pyfun'),('y.cpp','cppfun')]:
   f=next(x for x in a['files'] if x['path']==path); self.assertEqual(f['status'],'STRUCTURAL_MAPPED'); self.assertEqual(f['semantic_claim'],'STRUCTURE_ONLY_NOT_VERIFIED_BEHAVIOR')
   fact=next(x for x in f['facts'] if x['name']==name); self.assertTrue(verify_fact(a,project='synth',workspace='fixture',revision='rev1',path=path,raw=files[path],name=name))
   bad=dict(a); bad['revision']='stale'; self.assertFalse(verify_fact(bad,project='synth',workspace='fixture',revision='rev1',path=path,raw=files[path],name=name))
 def test_reject_escape_and_abstain_unsupported(self):
  with self.assertRaises(MapError): map_snapshot(project='p',workspace='w',revision='r',files={'../x.py':b'x'},allowlist=('../x.py',))
  f=map_snapshot(project='p',workspace='w',revision='r',files={'x.txt':b'hi'},allowlist=('x.txt',))['files'][0]; self.assertEqual(f['status'],'UNKNOWN')
 def test_allowlist_mismatch(self):
  with self.assertRaises(MapError): map_snapshot(project='p',workspace='w',revision='r',files={},allowlist=('x.py',))

 def test_partial_and_unknown_projection_are_not_promoted(self):
  raw=b"def visible():\n    return 3\n"
  for projected,expected in (("PARTIAL","PARTIAL"),("UNAVAILABLE","UNKNOWN")):
   with patch("tests.map_snapshot_prototype.mapper.project_pseudocode",
              return_value={"status":projected,"reason":"TEST_GAP","instructions":[]}):
    snapshot=map_snapshot(project="p",workspace="w",revision="r",files={"x.py":raw},allowlist=("x.py",))
   entry=snapshot["files"][0]
   self.assertEqual(entry["status"],expected)
   self.assertFalse(verify_fact(snapshot,project="p",workspace="w",revision="r",path="x.py",raw=raw,name="visible"))

if __name__=='__main__': unittest.main()