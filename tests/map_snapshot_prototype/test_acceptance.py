import sys, unittest, hashlib, subprocess, socket, builtins
from unittest.mock import patch
from pathlib import Path
from tests.map_snapshot_prototype import mapper
SOURCES={
'py/a.py':b'def alpha(x):\n    return x\n', 'py/b.py':b'def beta():\n    return 7\n', 'py/c.py':'# café\ndef shared():\n    return 1\n'.encode(), 'py/d.py':b'def shared(y):\n    return y + 1\n', 'py/e.py':b'def omega():\n    return False\n',
'cpp/a.cpp':b'int alpha(int x) {\n return x;\n}\n', 'cpp/b.cpp':b'int beta() {\n return 7;\n}\n', 'cpp/c.cpp':'// café\nbool shared() {\n return true;\n}\n'.encode(), 'cpp/d.cpp':b'int shared(int y) {\n return y + 1;\n}\n', 'cpp/e.cpp':b'bool omega() {\n return false;\n}\n'}

class Acceptance(unittest.TestCase):
 def setUp(self): self.kw=dict(project='synthetic-map',workspace='fixture-only',revision='rev-1',files=SOURCES,allowlist=tuple(SOURCES))
 def test_scope_accounting_determinism(self):
  a=mapper.map_snapshot(**self.kw); b=mapper.map_snapshot(**self.kw)
  self.assertEqual(a,b); self.assertEqual(a['accounted'],10); self.assertEqual(len(a['files']),10)
  self.assertEqual({x['status'] for x in a['files']},{'STRUCTURAL_MAPPED'})
  self.assertTrue(all(x['scope']=={k:self.kw[k] for k in ('project','workspace','revision')} for x in a['files']))
  for f in a['files']: self.assertEqual(f['sha256'],hashlib.sha256(SOURCES[f['path']]).hexdigest())
 def test_expected_definitions(self):
  out=mapper.map_snapshot(**self.kw); names={x['path']:[f['name'] for f in x['facts']] for x in out['files']}
  for p,n in [('py/a.py','alpha'),('py/b.py','beta'),('py/c.py','shared'),('py/d.py','shared'),('py/e.py','omega'),('cpp/a.cpp','alpha'),('cpp/b.cpp','beta'),('cpp/c.cpp','shared'),('cpp/d.cpp','shared'),('cpp/e.cpp','omega')]: self.assertEqual(names[p],[n])
  for f in out['files']:
   for fact in f['facts']:
    self.assertEqual(fact['kind'],'function_definition')
    lines = SOURCES[f['path']].splitlines()
    start = 2 if lines[0].startswith((b'#',b'//')) else 1
    self.assertEqual(fact['span_utf8_bytes'], [start,0,len(lines),len(lines[-1])])
 def test_verify_positive_and_negative(self):
  out=mapper.map_snapshot(**self.kw); entry=next(x for x in out['files'] if x['path']=='cpp/c.cpp'); raw=SOURCES['cpp/c.cpp']
  self.assertTrue(mapper.verify_fact(out,project='synthetic-map',workspace='fixture-only',revision='rev-1',path='cpp/c.cpp',raw=raw,name='shared'))
  self.assertFalse(mapper.verify_fact(out,project='synthetic-map',workspace='fixture-only',revision='rev-1',path='cpp/c.cpp',raw=raw,name='missing'))
  self.assertFalse(mapper.verify_fact(out,project='synthetic-map',workspace='fixture-only',revision='rev-2',path='cpp/c.cpp',raw=raw,name='shared'))
  self.assertFalse(mapper.verify_fact(out,project='synthetic-map',workspace='other',revision='rev-1',path='cpp/c.cpp',raw=raw,name='shared'))
  bad={**out,'files':[dict(x) for x in out['files']]}; badentry=next(x for x in bad['files'] if x['path']=='cpp/c.cpp'); badentry['facts']=[dict(x) for x in badentry['facts']]; badentry['facts'][0]['span_utf8_bytes']=[1,0,1,1]
  self.assertFalse(mapper.verify_fact(bad,project='synthetic-map',workspace='fixture-only',revision='rev-1',path='cpp/c.cpp',raw=raw,name='shared'))
  unsupported={**out,'files':[x for x in out['files'] if x['path']!='cpp/c.cpp']}; self.assertFalse(mapper.verify_fact(unsupported,project='synthetic-map',workspace='fixture-only',revision='rev-1',path='cpp/c.cpp',raw=raw,name='shared'))
 def test_scope_escape_and_bad_accounting(self):
  for p in ('../escape.cpp','/abs.cpp','x\\y.cpp'):
   with self.assertRaises(mapper.MapError): mapper.map_snapshot(project='p',workspace='w',revision='r',files={p:b'int f(){return 0;}'},allowlist=(p,))
  with self.assertRaises(mapper.MapError): mapper.map_snapshot(project='p',workspace='w',revision='r',files={'a.cpp':b''},allowlist=())
 def test_no_write_network_process_or_fixture_execution(self):
  real_open=builtins.open
  def guarded_open(file,*a,**kw):
   if isinstance(file,(str,bytes,Path)): raise AssertionError('filesystem access attempted')
   return real_open(file,*a,**kw)
  with patch('builtins.open',guarded_open), patch.object(subprocess,'Popen',side_effect=AssertionError('subprocess attempted')), patch.object(socket,'create_connection',side_effect=AssertionError('network attempted')):
   a=mapper.map_snapshot(**self.kw); self.assertEqual(a['accounted'],10)

if __name__=='__main__': unittest.main()
