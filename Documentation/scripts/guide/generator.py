"""Build the offline bilingual guide from the repository's canonical contracts."""
from __future__ import annotations
import json, re
from pathlib import Path

HERE=Path(__file__).parent
ROOT=HERE.parents[2]
G4='26fd7b5ae970a2ce7fcddfd06dfab821a7836569'
G6='f33dbb2a747ad16f52b203328c9419971ffb3fa2'
LOCALES=('en','hu')
def _read(path): return json.loads((ROOT/path).read_text(encoding='utf-8'))
def _revision(path): return G4 if path.startswith('.raven/evidence/g4-') or 'semantic-batch-v3' in path else G6 if path=='.raven/evidence/g6-local-integrated-acceptance.md' else '31eb5ac3fc76ad6e1921d41cfc3e60d55ab1a0fa'
def _validate(data):
 ids={m['id'] for m in data['modules']}
 if len(ids)!=len(data['modules']): raise ValueError('duplicate module IDs')
 if any(e['from'] not in ids or e['to'] not in ids for e in data['edges']): raise ValueError('edge references unknown module')
 if len({(e['from'],e['to']) for e in data['edges']})!=len(data['edges']): raise ValueError('duplicate directed edge')
 if len({g['id'] for g in data['gates']})!=len(data['gates']): raise ValueError('duplicate gate IDs')
 for m in data['modules']:
  if any(g<0 or g>=len(data['gates']) for g in m['gates']): raise ValueError('module references unknown gate: '+m['id'])
 if {f['id'] for f in data['fixtures']}!={f['id'] for f in data['fixtureRows']}: raise ValueError('fixture IDs differ')
def _model(lang, atlas, core, plan, fixtures, maps):
 old=json.loads((HERE/f'{lang}.json').read_text(encoding='utf-8'))
 titles=old['modules']
 rows=[]
 for n in maps['data']:
  ident,num,name,group,icon,short,desc,example,inp,out,ctx,risk,unknown,refs=n
  prior=titles.get(ident,{})
  rows.append(dict(id=ident,number=num,name=name,group=group,icon=icon,refs=refs,gates=[i for i,g in enumerate(plan['nodes']) if any(p.endswith('/'+ident+'.md') for p in g['modules'])],title=prior.get('title',name),intro=prior.get('intro',desc),inputs=prior.get('inputs',inp),outputs=prior.get('outputs',out),failure=prior.get('failure',risk),future=prior.get('future',unknown)))
 old.update(modules=rows,edges=[dict(zip(('from','to','kind','meaning'),e)) for e in maps['edges']],snapshot='31eb5ac3fc76ad6e1921d41cfc3e60d55ab1a0fa',logical=len(core['data']),branch='origin/experimental',gates=[],fixtureRows=fixtures['cases'],fixtures=fixtures['cases'],missing=[],revisions={},sourceModels=['Architecture/Architecture-Graph.json','Documentation/src/data/architecture-map.json','.raven/generation-plan.json','Architecture/Regression-Fixtures.json','Architecture/Language-Semantic-IR.md','Documentation/Visual/README.md'],files=['README.md','CONTINUE.md','Architecture/Architecture-Graph.json','Documentation/src/data/architecture-map.json','.raven/generation-plan.json','Architecture/Regression-Fixtures.json','Architecture/Language-Semantic-IR.md'],pins=['References/Pseudo-Atlas','References/Crawl4AI'])
 for i,g in enumerate(plan['nodes']):
  records=[]
  if g['id']=='G4_atlas': records=[dict(scope='G4 bounded semantic batch',branch='codex/g4-cpp-helloworld-blind',path='.raven/evidence/g4-semantic-building-blocks/README.md',tested='eafbcbcfb74d8dd7e88789737f46f075d0963b6a',commit='c798166a0dea31dd09f6d23d6d46dd82a680ae98',sources=['.raven/evidence/g4-semantic-building-blocks/composition-v3/runtime/runtime-batch-v3.json'])]
  if g['id']=='G4_atlas': old['revisions']['.raven/evidence/g4-semantic-building-blocks/README.md']=G4;old['revisions']['.raven/evidence/g4-semantic-building-blocks/composition-v3/runtime/runtime-batch-v3.json']=G4
  if g['id']=='G6_integrate': records=[dict(scope='G6 local synthetic integration',branch='codex/g6-integrated-raven-local',path='.raven/evidence/g6-local-integrated-acceptance.md',tested='c7c4abd2aed8c499f8dbc180927e8c4255836e58',commit=G6,sources=['.raven/evidence/g6-local-integrated-acceptance.md'])];old['revisions']['.raven/evidence/g6-local-integrated-acceptance.md']=G6
  old['gates'].append(dict(id=g['id'],number=i,name=g.get('display_title',g['id']),level=g['state'].lower(),status=g['state'],state=g['state'],now='Evidence is revision-bound. Fixture specifications are not executed tests.',future='Run and independently record the gate acceptance checks.',depends_on=[x for x in g['depends_on']],modules=g['modules'],contracts=g['contracts'],example_tests=g['example_tests'],input='; '.join(g.get('inputs',[])),deliver='; '.join(g.get('generate',[])),accept=g['acceptance'],acceptance=g['acceptance'],evidence=g['contracts'],records=records,code=[]))
  for path in g['contracts']:
   old['revisions'][path]=G4 if g['id']=='G4_atlas' else G6 if g['id']=='G6_integrate' else old['snapshot']
 if lang=='hu':
  en=json.loads((HERE/'en.json').read_text(encoding='utf-8'))['tours']
  for k,v in old['tours'].items():
   v['steps']=[dict(module=en[k]['steps'][i]['module'],text=s['text']) for i,s in enumerate(v['steps'])]
 old['tours']=[dict(id=k,**v) for k,v in old['tours'].items()]
 _validate(old)
 old['lang']=lang
 return old
def generate(projected, target:Path, check=False):
 core=_read('Architecture/Architecture-Graph.json'); plan=_read('.raven/generation-plan.json');fixtures=_read('Architecture/Regression-Fixtures.json');atlas=json.loads(projected['Documentation/src/data/architecture-map.json']); atlas_hu=json.loads(projected['Documentation/src/data/architecture-map.hu.json'])
 outputs={}
 for lang in LOCALES:
  data=_model(lang,atlas,core,plan,fixtures,atlas if lang=='en' else atlas_hu)
  outputs[target/f'{"index" if lang=="en" else "hu"}.html']=(HERE/'app.html').read_text(encoding='utf-8').replace('__LANG__',lang).replace('__CSS__',(HERE/'style.css').read_text(encoding='utf-8')).replace('__ICONS__',(HERE/'icons.svg').read_text(encoding='utf-8')).replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</script','<\\/script')).encode('utf-8')
 for name in ('style.css','icons.svg'):
  outputs[target/name]=(HERE/name).read_bytes()
 if check:
  stale=[str(p) for p,b in outputs.items() if not p.is_file() or p.read_bytes()!=b]
  if stale: raise SystemExit('Stale Visual Guide output: '+', '.join(stale))
 else:
  for p,b in outputs.items(): p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 return outputs
