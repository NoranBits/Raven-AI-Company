import sys
import json, hashlib, os, copy, time
from pathlib import Path
srcs={}
truth={}
for i in range(10):
    py=i%2==0
    name='probe'+str(i//2)
    path='pkg'+str(i//2)+'/'+name+('.py' if py else '.cpp')
    prefix=('# ' if py else '// ')+'\u0151\u00fc'
    lf='\r\n' if i%4<2 else '\n'
    decl=(f'def {name}():{lf}    return {i}' if py else f'int {name}() {{ return {i}; }}')
    srcs[path]=(prefix+lf+decl+lf).encode()
    truth[path]=(name,[2,0,3 if py else 2,len(decl.splitlines()[-1].encode())])
scope=dict(project='map01',workspace='isolated',revision='snap-77')
digest=lambda b:hashlib.sha256(b).hexdigest()
print('frozen pack',digest(repr((srcs,truth)).encode()))
from tests.map_snapshot_prototype import mapper
import tree_sitter, tree_sitter_cpp
print('mapper', digest(Path(mapper.__file__).read_bytes()))
import email.parser, email.policy, importlib.metadata
for dep in ('tree-sitter','tree-sitter-cpp'): importlib.metadata.version(dep)
violations=[]
def deny(event,args):
    if event=='open' and not ((args[2] or 0)&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND|os.O_EXCL)):
        return
    if event in ('open','exec','os.system','os.remove','os.mkdir','os.rename','os.rmdir','os.chmod','os.truncate','os.utime','os.link','os.symlink','os.startfile','os.spawn','os.chdir','os.putenv') or event.startswith(('subprocess.','socket.','shutil.')):
        violations.append(event)
        raise PermissionError(event)
sys.addaudithook(deny)
for e,a in [('open',('mock','w',os.O_WRONLY)),('subprocess.Popen',()),('socket.connect',()),('exec',())]:
    try: sys.audit(e,*a)
    except PermissionError: pass
assert len(violations)==4
violations.clear()
before=repr(srcs)
t=time.monotonic()
run=lambda: mapper.map_snapshot(**scope,files=srcs,allowlist=tuple(srcs))
r=run()
assert r==run() and r['accounted']==10 and len(r['files'])==10
assert {row['path'] for row in r['files']}==set(srcs)
for row in r['files']:
    p=row['path']; name,span=truth[p]
    assert row['scope']==scope and row['sha256']==digest(srcs[p])
    assert row['status']=='STRUCTURAL_MAPPED' and row['projection']['instructions'],p
    assert [(f['name'],f['span_utf8_bytes']) for f in row['facts']]==[(name,span)],p
    q=dict(**scope,path=p,raw=srcs[p],name=name)
    assert mapper.verify_fact(r,**q) is True,p
print('10/10 exact and reproducible')
for k,v in [('workspace','wrong'),('revision','old'),('name','absent'),('raw',srcs[p]+b' ')]:
    assert mapper.verify_fact(r,**{**q,k:v}) is False,k
bad=copy.deepcopy(r)
bad['files'][-1]['facts'][0]['span_utf8_bytes'][1]+=1
assert mapper.verify_fact(bad,**q) is False
x=mapper.map_snapshot(**scope,files={'a.zz':b'unsupported'},allowlist=('a.zz',))
assert x['files'][0]['status'] in ('UNKNOWN','PARTIAL') and not x['files'][0]['facts']
assert mapper.verify_fact(x,**scope,path='a.zz',raw=b'unsupported',name='absent') is False
for path in ('../a.cpp','/a.cpp','C:/a.cpp','a\\x.cpp','./a.py','a//b.py'):
    try: mapper.map_snapshot(**scope,files={path:b''},allowlist=(path,))
    except mapper.MapError: continue
    raise AssertionError(path)
for key in ('workspace','revision'):
    bad=copy.deepcopy(r)
    bad['files'][-1]['scope'][key]='wrong'
    assert mapper.verify_fact(bad,**q) is False
assert before==repr(srcs) and not violations,violations
print('6 negative checks PASS, 4 audit controls PASS, violations',violations,'elapsed ms',round((time.monotonic()-t)*1000))