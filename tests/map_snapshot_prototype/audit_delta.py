"""Independent MAP-02 measurement. Run under the pinned interpreter with -I -B."""
import ast, copy, hashlib, json, os, sys, time, tree_sitter, tree_sitter_cpp
from pathlib import Path
from importlib.metadata import version
from tests.map_snapshot_prototype import mapper
from tests.map_snapshot_prototype.incremental import Session

assert version('tree-sitter')=='0.25.2' and version('tree-sitter-cpp')=='0.23.4'
assert hashlib.sha256(Path(mapper.__file__).read_bytes()).hexdigest()=='12c42ff4e737f2c42c651eba9a484a2742281b58fda57df871e4043caabe055e'
violations=[]
def guard(event,args):
    if event=='open' and not args[2] & (os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC|os.O_EXCL):
        return
    if event in ('open','exec','os.remove','os.chdir','os.system','os.startfile','os.mkdir','os.rename','os.rmdir','os.link','os.symlink','os.truncate','os.utime','os.chmod','os.spawn') or event.startswith(('subprocess.','socket.','shutil.')):
        violations.append(event)
        raise PermissionError(event)
sys.addaudithook(guard)
for event,args in [('open',('mock','w',os.O_WRONLY)),('exec',()),('socket.connect',()),('subprocess.Popen',())]:
    try: sys.audit(event,*args)
    except PermissionError: pass
assert len(violations)==4
violations.clear()
def measure(fn,kw):
    counts=[0,0]
    def profile(frame,event,arg):
        if event=='call' and frame.f_code is ast.parse.__code__: counts[0]+=1
        if event=='c_call' and getattr(arg,'__name__','')=='parse' and isinstance(getattr(arg,'__self__',None),tree_sitter.Parser): counts[1]+=1
    sys.setprofile(profile)
    try: result=fn(**kw)
    finally: sys.setprofile(None)
    return result, counts

files={}
for i in range(5):
    files[f'p/f{i}.py']=f'# \u0151\ndef f{i}():\n    return {i}\n'.encode()
    files[f'c/f{i}.cpp']=f'// \u0151\nint f{i}() {{return {i};}}\n'.encode()
delta=files.copy()
delta['p/f1.py']=delta['p/f1.py'].replace(b'return 1',b'return 8')
delta['c/f1.cpp']=delta['c/f1.cpp'].replace(b'return 1',b'return 8')
delta['c/moved.cpp']=delta.pop('c/f2.cpp')
del delta['p/f2.py']
delta['p/new.py']=b'def added(): return 10\n'
stages=[('cold',files,'r0','w','p'),('mixed',delta,'r1','w','p'),('repeat',delta,'r1','w','p'),('revision',delta,'r2','w','p'),('restore',files,'r3','w','p'),('workspace',files,'r3','z','p'),('project',files,'r3','z','q')]
session=Session()
prev={}
old_scope=None
rows=[]
for label,inputs,rev,w,p in stages:
    kw=dict(files=dict(inputs),allowlist=tuple(reversed(inputs)),revision=rev,workspace=w,project=p)
    ref,full=measure(mapper.map_snapshot,kw)
    result,actual=measure(session.refresh,kw)
    assert kw['files']==inputs
    assert json.dumps(result,sort_keys=True)==json.dumps(ref,sort_keys=True),label
    reuse={k for k in inputs if old_scope==(p,w) and inputs[k]==prev.get(k)}
    changed=set(inputs)-reuse
    expect=lambda paths:[sum(k.endswith(ext) for k in paths) for ext in ('.py','.cpp')]
    assert actual==expect(changed) and full==expect(inputs),(label,actual,full,changed)
    for k,paths in [('parsed',changed),('reused',reuse),('removed',set(prev)-set(inputs))]:
        assert session.stats[k]==sorted(paths),(label,k,session.stats)
    rows.append([label,actual,full])
    prev=inputs
    old_scope=(p,w)
    if label=='mixed':
        result['files'].clear()
        try: session.refresh(**{**kw,'allowlist':()})
        except ValueError: pass
        else: raise AssertionError('bad allowlist accepted')
assert not violations,violations
print(json.dumps(dict(stages=rows,violations=violations,controls=4)))
