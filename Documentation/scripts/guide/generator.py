"""Build the offline bilingual guide from the repository's canonical contracts."""
from __future__ import annotations
import json, re, subprocess
from pathlib import Path
from urllib.parse import quote

HERE=Path(__file__).parent
ROOT=HERE.parents[2]
G6='f33dbb2a747ad16f52b203328c9419971ffb3fa2'
ICON_ALIASES={'◆':'person','⬡':'board','◈':'crown','▦':'workbench','✦':'bot','↻':'sync','◫':'coin','▣':'screen','⋈':'network','⌘':'code','▤':'stack','⌕':'search','▥':'db','⌬':'filter','✓':'check','⚙':'gear','◉':'scope','◇':'box','↳':'branch','⚖':'balance'}
def _read(path): return json.loads((ROOT/path).read_text(encoding='utf-8'))
def _symbol_ids(): return set(re.findall(r'<symbol id="([^"]+)"', (HERE/'icons.svg').read_text(encoding='utf-8')))
def _favicon_data_uri():
 source=(HERE/'icons.svg').read_text(encoding='utf-8')
 symbol=re.search(r'<symbol id="raven" viewBox="([^"]+)">.*?</symbol>',source)
 gradients=re.findall(r'<linearGradient id="icon-(?:cyan|violet|amber|mint)"[^>]*>.*?</linearGradient>',source)
 if not symbol or symbol.group(1)!='0 0 48 48' or len(gradients)!=4: raise ValueError('Raven favicon source or color ramps are missing')
 svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><defs>'+''.join(gradients)+symbol.group(0)+'</defs><use href="#raven" fill="none" stroke="url(#icon-cyan)" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" color="#ffd27b"/></svg>'
 return 'data:image/svg+xml,'+quote(svg,safe='')
def _locale_registry():
 registry=json.loads((HERE/'locales.json').read_text(encoding='utf-8'))
 locales=registry['locales']; codes=[x['code'] for x in locales]
 if registry.get('canonical')!='en' or not locales or codes[0]!='en': raise ValueError('English must be the canonical first locale')
 if len(codes)!=len(set(codes)) or any(not re.fullmatch(r'[a-z]{2,3}(?:-[a-z0-9]{2,8})*',c) for c in codes): raise ValueError('invalid or duplicate locale code')
 for locale in locales:
  if not locale['name'] or Path(locale['file']).name!=locale['file'] or Path(locale['overlay']).name!=locale['overlay']: raise ValueError('invalid locale file or name')
  if not (HERE/locale['overlay']).is_file(): raise ValueError('locale overlay is missing: '+locale['overlay'])
  if '<symbol id="'+locale['flag']+'"' not in (HERE/'icons.svg').read_text(encoding='utf-8'): raise ValueError('locale flag icon is missing: '+locale['flag'])
 return locales
def _current_revision():
 try:
  return subprocess.run(['git','-c',f'safe.directory={ROOT}','-C',str(ROOT),'rev-parse','--verify','HEAD'],check=True,capture_output=True,text=True).stdout.strip()
 except (OSError,subprocess.CalledProcessError):
  return 'UNKNOWN'
def _current_branch():
 try:
  name=subprocess.run(['git','-c',f'safe.directory={ROOT}','-C',str(ROOT),'branch','--show-current'],check=True,capture_output=True,text=True).stdout.strip()
  return name or 'DETACHED'
 except (OSError,subprocess.CalledProcessError):
  return 'UNKNOWN'
def _validate(data):
 ids={m['id'] for m in data['modules']}
 if len(ids)!=len(data['modules']): raise ValueError('duplicate module IDs')
 if any(e['from'] not in ids or e['to'] not in ids for e in data['edges']): raise ValueError('edge references unknown module')
 if len({(e['from'],e['to']) for e in data['edges']})!=len(data['edges']): raise ValueError('duplicate directed edge')
 if len({g['id'] for g in data['gates']})!=len(data['gates']): raise ValueError('duplicate gate IDs')
 for m in data['modules']:
  if any(g<0 or g>=len(data['gates']) for g in m['gates']): raise ValueError('module references unknown gate: '+m['id'])
 if {f['id'] for f in data['fixtures']}!={f['id'] for f in data['fixtureRows']}: raise ValueError('fixture IDs differ')
 symbols=_symbol_ids()
 for item in [*data['modules'],*data['tours']]:
  if item.get('icon') not in symbols: raise ValueError('unknown SVG icon: '+str(item.get('icon')))
def _model(lang, atlas, core, plan, fixtures, maps, current_revision=None, current_branch=None, locales=None, overlay=None):
 old=json.loads((HERE/(overlay or f'{lang}.json')).read_text(encoding='utf-8'))
 titles=old['modules']
 rows=[]
 for n in maps['data']:
  ident,num,name,group,icon,short,desc,example,inp,out,ctx,risk,unknown,refs=n
  prior=titles.get(ident,{})
  rows.append(dict(id=ident,number=num,name=name,group=group,icon=ICON_ALIASES.get(icon,icon),refs=refs,gates=[i for i,g in enumerate(plan['nodes']) if any(p.endswith('/'+ident+'.md') for p in g['modules'])],title=prior.get('title',name),intro=prior.get('intro',desc),inputs=prior.get('inputs',inp),outputs=prior.get('outputs',out),failure=prior.get('failure',risk),future=prior.get('future',unknown)))
 old.update(modules=rows,edges=[dict(zip(('from','to','kind','meaning'),e)) for e in maps['edges']],snapshot=current_revision or _current_revision(),logical=len(core['data']),branch=current_branch or _current_branch(),gates=[],fixtureRows=fixtures['cases'],fixtures=fixtures['cases'],missing=[],revisions={},sourceModels=['Architecture/Architecture-Graph.json','Documentation/src/data/architecture-map.json','.raven/generation-plan.json','Architecture/Regression-Fixtures.json','Architecture/Language-Semantic-IR.md','Documentation/Visual/README.md'],files=['README.md','CONTINUE.md','Architecture/Architecture-Graph.json','Documentation/src/data/architecture-map.json','.raven/generation-plan.json','Architecture/Regression-Fixtures.json','Architecture/Language-Semantic-IR.md'],pins=['References/Pseudo-Atlas','References/Crawl4AI'])
 old['workSnapshot']=json.loads((HERE/'en.json').read_text(encoding='utf-8'))['workSnapshot']
 old['locales']=locales or _locale_registry()
 for i,g in enumerate(plan['nodes']):
  records=[]
  if g['id']=='G4_atlas': records=[dict(scope='G4 bounded semantic batch',branch='codex/g4-cpp-helloworld-blind',path='.raven/evidence/g4-semantic-building-blocks/README.md',tested='eafbcbcfb74d8dd7e88789737f46f075d0963b6a',commit='c798166a0dea31dd09f6d23d6d46dd82a680ae98',sources=['.raven/evidence/g4-semantic-building-blocks/composition-v3/runtime/runtime-batch-v3.json'])]
  if g['id']=='G6_integrate': records=[dict(scope='G6 local synthetic integration',branch='codex/g6-integrated-raven-local',path='.raven/evidence/g6-local-integrated-acceptance.md',tested='c7c4abd2aed8c499f8dbc180927e8c4255836e58',commit=G6,sources=['.raven/evidence/g6-local-integrated-acceptance.md'])]
  old['gates'].append(dict(id=g['id'],number=i,name=g.get('display_title',g['id']),level=g['state'].lower(),status=g['state'],state=g['state'],now='Evidence is revision-bound. Fixture specifications are not executed tests.',future='Run and independently record the gate acceptance checks.',depends_on=[x for x in g['depends_on']],modules=g['modules'],contracts=g['contracts'],example_tests=g['example_tests'],input='; '.join(g.get('inputs',[])),deliver='; '.join(g.get('generate',[])),accept=g['acceptance'],acceptance=g['acceptance'],evidence=g['contracts'],records=records,code=[]))
 if lang!='en':
  en=json.loads((HERE/'en.json').read_text(encoding='utf-8'))['tours']
  for k,v in old['tours'].items():
   v['icon']=en[k]['icon']
   v['steps']=[dict(module=en[k]['steps'][i]['module'],text=s['text']) for i,s in enumerate(v['steps'])]
 old['tours']=[dict(id=k,**v) for k,v in old['tours'].items()]
 _validate(old)
 old['lang']=lang
 return old
def generate(projected, target:Path, check=False):
 core=_read('Architecture/Architecture-Graph.json'); plan=_read('.raven/generation-plan.json');fixtures=_read('Architecture/Regression-Fixtures.json'); locales=_locale_registry(); atlases={x['code']:json.loads(projected[x['map']]) if x['map'] in projected else _read(x['map']) for x in locales}
 outputs={}
 for locale in locales:
  lang=locale['code']; data=_model(lang,atlases['en'],core,plan,fixtures,atlases[lang],locales=locales,overlay=locale['overlay'])
  outputs[target/locale['file']]=(HERE/'app.html').read_text(encoding='utf-8').replace('__LANG__',lang).replace('__CSS__',(HERE/'style.css').read_text(encoding='utf-8')).replace('__ICONS__',(HERE/'icons.svg').read_text(encoding='utf-8')).replace('__STATUS_HELPERS__',(HERE/'status.js').read_text(encoding='utf-8')).replace('__FAVICON__',_favicon_data_uri()).replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</script','<\\/script')).encode('utf-8')
 for name in ('style.css','icons.svg'):
  outputs[target/name]=(HERE/name).read_bytes()
 if check:
  stale=[str(p) for p,b in outputs.items() if not p.is_file() or p.read_bytes()!=b]
  if stale: raise SystemExit('Stale Visual Guide output: '+', '.join(stale))
 else:
  for p,b in outputs.items(): p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 return outputs
