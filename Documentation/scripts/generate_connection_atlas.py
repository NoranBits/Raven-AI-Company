"""Build the offline Connection Atlas from one immutable Git source revision."""
import argparse, configparser, html, json, pathlib, posixpath, re, shutil, subprocess, tempfile
from collections import defaultdict
from generate_module_views import build_outputs, EN, HU
ROOT=pathlib.Path(__file__).resolve().parents[2]
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])
def load_git(root):
    revision=git(root,"rev-parse","HEAD").decode().strip()
    rows=[]
    for entry in git(root,"ls-tree","-r","-z","--full-tree",revision).split(b"\0"):
        if not entry: continue
        meta,path=entry.split(b"\t",1)
        mode,kind,sha=meta.decode().split()
        rows.append((mode,kind,sha,path.decode()))
    def read(path):
        return git(root,"show",revision+":"+path).decode("utf-8")
    paths={x[3] for x in rows}
    projected,_=build_outputs(read,lambda path:path in paths or any(p.startswith(path+'/') for p in paths))
    graph=json.loads(projected[EN])
    hu=json.loads(projected[HU])
    config=configparser.ConfigParser();config.read_string(read(".gitmodules"))
    repos={}
    for section in config.sections():
        url=config.get(section,"url")
        if url.startswith("https://github.com/"):
            repos[config.get(section,"path")]=url.split("https://github.com/",1)[1].removesuffix(".git")
    docs={}
    for mode,kind,sha,path in rows:
        if kind!="blob" or path=="Architecture/Public-Review.md" or path.startswith(("Archive/","Documentation/Visual/","Documentation/src/data/")) or path.endswith((".hu.json","package-lock.json")):continue
        if path.endswith((".md",".json")) or path in ("LICENSE","NOTICE","THIRD_PARTY_NOTICES"):
            docs[path]=projected[path] if path in projected else read(path)
    return {"revision":revision,"docs":docs,"graph":graph,"plan":json.loads(read(".raven/generation-plan.json")),"sourcePaths":[x[3] for x in rows],"pins":[{"path":path,"sha":sha,"repo":repos.get(path,"")} for mode,kind,sha,path in rows if mode=="160000"]}
def render(d,p):
    nodes=d['graph']['data']; edges=d['graph']['edges']; gates=d['plan']['nodes']; docs=d['docs']; src=set(d['sourcePaths'])
    assert len({n[0] for n in nodes})==len(nodes) and len({g['id'] for g in gates})==len(gates)
    assert all(a in {n[0] for n in nodes} and b in {n[0] for n in nodes} for a,b,*_ in edges)
    colors={'governance':'#a990ff','operations':'#f9b561','builders':'#58d8d1','knowledge':'#68a8ff'}
    labels={'governance':'01  ORGANIZATION','operations':'02  EXECUTION & CONTROL','builders':'03  BUILDERS','knowledge':'04  MEMORY & RETRIEVAL'}
    q=lambda t:json.dumps(str(t),ensure_ascii=False)
    base='graph [bgcolor="#0b101b", fontname="DejaVu Sans", fontcolor="#e7edf9", pad="0.35", nodesep="0.35", ranksep="0.85", splines=polyline]; node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=11, fontcolor="#eef4ff", margin="0.15,0.12", fillcolor="#192335", penwidth=1.6]; edge [fontname="DejaVu Sans", fontsize=8.5, fontcolor="#91a2bc", color="#647a97", arrowsize=0.7];'
    def wrap(s,w=25):
     import textwrap
     return '\n'.join(textwrap.wrap(s,width=w,break_long_words=False))
    g=['digraph Raven {',base,'rankdir=LR; labelloc=t; label="RAVEN AI COMPANY  /  COMPLETE CONNECTION MAP"; fontsize=23;']
    for cat,color in colors.items():
     g += [f'subgraph cluster_{cat} {{ label={q(labels[cat])}; fontcolor={q(color)}; color={q(color)}; style="rounded"; penwidth=1.2; margin=16;']
     for n in nodes:
      if n[3]==cat:g.append(f'{n[0]} [label={q(n[1]+"  "+wrap(n[2]))}, color={q(color)}, URL={q("#module="+n[0])}, tooltip={q(n[5])}];')
     g.append('}')
    for a,b,l,detail in edges:
     g.append(f'{a} -> {b} [label={q(wrap(l,24))}, tooltip={q(detail)}, color={q(colors[next(n[3] for n in nodes if n[0]==a)])}, fontcolor="#b7c3d6"];')
    g.append('}')
    (p/'modules.dot').write_text('\n'.join(g),encoding='utf-8')
    gatecolors={'DESIGN':'#f9b561','PARTIAL_TESTED':'#5bcfc3','NOT_INSTALLED':'#8893aa'}
    g=['digraph Gates {',base,'rankdir=LR; labelloc=t; label="GENERATION GATES  /  DEPENDENCY ORDER"; fontsize=23;']
    titles=[n.get('display_title', n['id'].replace('_',' ')) for n in gates]
    for i,n in enumerate(gates):
     g.append(f'{n["id"]} [label={q("G"+str(i)+"  "+titles[i]+"\n"+n["state"].replace("_"," ")+"\n"+str(len(n["contracts"]))+" linked contracts")}, color={q(gatecolors.get(n["state"],"#8893aa"))}, URL={q("#gate="+n["id"])}];')
     for parent in n['depends_on']:g.append(f'{parent} -> {n["id"]};')
    g.append('}')
    (p/'gates.dot').write_text('\n'.join(g),encoding='utf-8')
    for name in ['modules','gates']:
     subprocess.run(['dot','-Tsvg',str(p/(name+'.dot')),'-o',str(p/(name+'.svg'))],check=True)
    
    # Document graph: real file references and all backlinks; pinned submodule targets are explicit external source references.
    def pathref(path,ref):
     ref=ref.split('#')[0]
     if not ref or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:|^/',ref): return None
     return posixpath.normpath(posixpath.join(posixpath.dirname(path),ref))
    out=defaultdict(set); back=defaultdict(set)
    for path,body in docs.items():
     if path.endswith('.md'):
      for x in re.findall(r'\]\(([^\s()]+)\)',body):
       dest=pathref(path,x)
       if dest and (dest in src or dest in docs or any(v.startswith(dest+'/') for v in src) or dest.startswith('References/')):
        out[path].add(dest);back[dest].add(path)
    for n in nodes:
     for ref in n[13]+(['Architecture/Modules/'+n[0]+'.md'] if 'Architecture/Modules/'+n[0]+'.md' in docs else []):
      out['module:'+n[0]].add(ref);back[ref].add('module:'+n[0])
    for g in gates:
     for ref in g['contracts']+g['modules']+g.get('reuse',[])+[d['plan']['execution']['quality_reference'][k] for k in ('view','glossary') if d['plan'].get('execution',{}).get('quality_reference',{}).get(k)]:
      out['gate:'+g['id']].add(ref);back[ref].add('gate:'+g['id'])
    d['links']={k:sorted(v) for k,v in out.items()};d['backlinks']={k:sorted(v) for k,v in back.items()}
    d['stats']={'docs':len(docs),'md':sum(x.endswith('.md') for x in docs),'links':sum(len(v) for v in out.values()),'fixtures':len(json.loads(docs['Architecture/Regression-Fixtures.json'])['cases'])}
    return d

def run():
    ap=argparse.ArgumentParser()
    ap.add_argument("--repo",type=pathlib.Path,default=ROOT)
    ap.add_argument("--output",type=pathlib.Path)
    ap.add_argument("--snapshot-json",type=pathlib.Path,help="Local test fixture or authorized source export only")
    args=ap.parse_args()
    root=args.repo.resolve()
    out=(args.output or root/"Documentation/Visual").resolve()
    if not shutil.which("dot"):raise SystemExit("Graphviz dot is required (visual tooling only).")
    d=json.loads(args.snapshot_json.read_text(encoding="utf-8")) if args.snapshot_json else load_git(root)
    with tempfile.TemporaryDirectory() as work:
        p=pathlib.Path(work)
        d=render(d,p)
        template=pathlib.Path(__file__).with_name("connection_atlas.template.html").read_text(encoding="utf-8")
        def svg(n):
            s=(p/n).read_text(encoding="utf-8");return s[s.index("<svg"):]
        data=json.dumps(d,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
        result=template.replace("__MODULESVG__",svg("modules.svg")).replace("__GATESVG__",svg("gates.svg")).replace("__DATA__",data)
        assert "__DATA__" not in result
        out.mkdir(parents=True,exist_ok=True)
        (out/"Raven-Connection-Atlas.html").write_text(result,encoding="utf-8")
        shutil.copyfile(p/"modules.svg",out/"Raven-Company-Connections.svg")
        shutil.copyfile(p/"gates.svg",out/"Raven-Generation-Gates.svg")
        md=f"""# Raven Visual Guide

Run `python Documentation/scripts/generate.py` from the repository root. Open [English](../static/generated/guide/index.html) or [Magyar](../static/generated/guide/hu.html) locally. [Verification and source policy](../scripts/guide/README.md).

## Historical Connection Atlas

Generated visual snapshot of `{d['revision']}`. Not live runtime status or a second canonical source.

- [Interactive HTML](Raven-Connection-Atlas.html) — download raw file and open offline.
- [Complete directed module map](Raven-Company-Connections.svg)
- [Generation gates](Raven-Generation-Gates.svg)

{len(d['graph']['data'])} visual nodes · {len(d['graph']['edges'])} directed edges · {len(d['plan']['nodes'])} generation gates · {d['stats']['docs']} embedded sources · {d['stats']['fixtures']} illustrative regression examples.

![Module map](Raven-Company-Connections.svg)

![Generation gates](Raven-Generation-Gates.svg)

Canonical sources: [architecture graph](../../Architecture/Architecture-Graph.json), [visual projection](../src/data/architecture-map.json), [generation plan](../../.raven/generation-plan.json), [current checkpoint](../../CONTINUE.md). Refresh with `python Documentation/scripts/generate_connection_atlas.py` from the repository root.
"""
        (out/"README.md").write_text(md,encoding="utf-8")
        print(d["stats"])
if __name__=="__main__":run()
