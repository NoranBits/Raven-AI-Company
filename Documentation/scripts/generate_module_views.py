"""Generate module lists, reciprocal connections and visual maps from canonical JSON.

Only recognized generated sections are replaced; authored responsibilities and
acceptance criteria remain intact. No AI, install, runtime or network calls.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import posixpath
import subprocess
from urllib.parse import unquote

from quality_views import GLOSSARY, VIEW, render_quality

ROOT = Path(__file__).resolve().parents[2]
CORE = "Architecture/Architecture-Graph.json"
EXTRAS = "Documentation/src/data/architecture-visual-extras.json"
TRANSLATIONS = "Documentation/src/data/architecture-translations.hu.json"
EN = "Documentation/src/data/architecture-map.json"
HU = "Documentation/src/data/architecture-map.hu.json"
CATEGORIES = {"governance":"Organizational hierarchy", "operations":"Execution and control",
              "builders":"Builder pipeline", "knowledge":"Memory and retrieval"}
TEXT_FIELDS = (2,5,6,7,8,9,10,11,12)

def project_graph(core, extras, translations):
    """Visual topology comes only from the canonical graph and visual annotations."""
    rows = core["data"] + extras["data"]
    edges = core["edges"] + extras["edges"]
    if any(len(n)!=14 or not re.fullmatch(r"[a-z][a-z0-9_]*",n[0]) or n[3] not in CATEGORIES for n in rows):
        raise ValueError("Invalid node identity, category or shape")
    ids = {n[0] for n in rows}
    if len(ids)!=len(rows) or len({n[1] for n in rows})!=len(rows):
        raise ValueError("Duplicate node ID or display number")
    if any(len(e)!=4 or e[0] not in ids or e[1] not in ids for e in edges):
        raise ValueError("Unknown connection endpoint")
    if len({(e[0],e[1]) for e in edges})!=len(edges):
        raise ValueError("Duplicate directed connection; combine the relation contract")
    en={"data":rows,"edges":edges,"logical_module_count":len(core["data"])}
    # Translate only display strings whose English baseline still matches.
    # Structural fields are always inherited; stale/missing translations fall
    # back to the current English text instead of retaining incorrect meaning.
    translated=[]
    for n in rows:
        row=list(n)
        t=translations["nodes"].get(n[0])
        if t and t["source"]==[n[i] for i in TEXT_FIELDS]:
            for i,value in zip(TEXT_FIELDS,t["text"]): row[i]=value
        translated.append(row)
    he=[]
    for e in edges:
        t=translations["edges"].get(e[0]+"->"+e[1])
        he.append(e[:2]+t["text"] if t and t["source"]==e[2:] else list(e))
    return en,{"data":translated,"edges":he,"logical_module_count":len(core["data"])}

def validate(core, plan, fixtures, exists, read):
    """Static contract coverage, not runtime proof."""
    ids={n[0] for n in core["data"]}
    edges=core["edges"]
    modules={f"Architecture/Modules/{n}.md" for n in ids}
    for path in modules:
        if not exists(path): raise ValueError(f"Missing module contract: {path}")
    for n in core["data"]:
        for ref in n[13]:
            if not exists(ref) and not ref.startswith("References/"):
                raise ValueError(f"Missing module source: {ref}")
    for e in edges:
        if e[0] not in ids or e[1] not in ids: raise ValueError("Core edge must join core modules")
    # Directed feedback is legitimate, but each operational module needs an
    # incoming and outgoing relationship and a route from/to the owner.
    def reachable(reverse=False):
        seen={"owner"}
        while True:
            new=seen|{(a if reverse else b) for a,b,*_ in edges if (b if reverse else a) in seen}
            if new==seen: return seen
            seen=new
    if reachable()!=ids or reachable(True)!=ids: raise ValueError("Broken operational feedback path")
    gates={n["id"]:n for n in plan["nodes"]}
    if len(gates)!=len(plan["nodes"]):raise ValueError("Duplicate gate ID")
    done=set()
    while len(done)<len(gates):
        ready={k for k,n in gates.items() if k not in done and set(n["depends_on"])<=done}
        if not ready:raise ValueError("Generation gate cycle or unknown dependency")
        done|=ready
    assigned={p for n in gates.values() for p in n["modules"]}
    if assigned!=modules:raise ValueError("Module/generation gate coverage mismatch")
    cases={f["id"]:f for f in fixtures["cases"]}
    if len(cases)!=len(fixtures["cases"]):raise ValueError("Duplicate fixture ID")
    linked={f for n in gates.values() for f in n["example_tests"]}
    if linked!=set(cases) or {f["module"] for f in cases.values()}!=modules:
        raise ValueError("Regression fixture coverage mismatch")
    for n in gates.values():
        local = n["example_tests"]
        if len(set(local)) != len(local):
            raise ValueError(f"Duplicate fixture within gate: {n['id']}")
        foreign = {f for f in local if cases[f]["module"] not in n["modules"]}
        exceptions = n.get("cross_module_examples", {})
        if foreign != set(exceptions) or any(not isinstance(v,str) or not v.strip() for v in exceptions.values()):
            raise ValueError(f"Gate-local fixture mismatch: {n['id']}: {sorted(foreign ^ set(exceptions))}")
        for p in n["contracts"]+n.get("reuse",[]):
            if not exists(p) and not p.startswith("References/"):raise ValueError(f"Missing gate source: {p}")
    return {"modules":len(ids),"connections":len(edges),"gates":len(gates),"fixtures":len(cases)}

def render_index(original, core):
    rows=core["data"]
    lookup={n[0]:n for n in rows}
    lines=["<!-- BEGIN GENERATED MODULE INDEX -->"]
    for i,(category,title) in enumerate(CATEGORIES.items(),1):
        lines+=["",f"## {i:02} · {title}",""]
        for n in rows:
            if n[3]==category:
                lines.append(f"- [{n[1]} {n[2]}](Modules/{n[0]}.md) – {n[5]}")
    lines+=["","## Connection map","","| From | To | Relation | Meaning |","|---|---|---|---|"]
    for a,b,label,detail in core["edges"]:
        lines.append(f"| [{lookup[a][2]}](Modules/{a}.md) | [{lookup[b][2]}](Modules/{b}.md) | {label.replace('|','&#124;')} | {detail.replace('|','&#124;')} |")
    lines+=["","<!-- END GENERATED MODULE INDEX -->",""]
    replacement="\n".join(lines)
    if "<!-- BEGIN GENERATED MODULE INDEX -->" in original:
        return re.sub(r"<!-- BEGIN GENERATED MODULE INDEX -->.*?<!-- END GENERATED MODULE INDEX -->\n?",lambda _:replacement,original,flags=re.S)
    # One-time migration of the existing manually repeated module list/table.
    return re.sub(r"## 01 · Organizational hierarchy.*?(?=\[Directed feedback audit\])",lambda _:replacement+"\n",original,flags=re.S,count=1)

def render_connections(original, core, module):
    lookup={n[0]:n for n in core["data"]}
    lines=["## Connections","", "<!-- BEGIN GENERATED CONNECTIONS -->"]
    for a,b,label,detail in core["edges"]:
        if a==module:other,direction=b,"Outgoing →"
        elif b==module:other,direction=a,"← Incoming"
        else:continue
        lines.append(f"- {direction} [{lookup[other][2]}]({other}.md): **{label}** — {detail}")
    lines+=["<!-- END GENERATED CONNECTIONS -->","",""]
    replacement="\n".join(lines)
    pattern=r"^## Connections\s*\n.*?(?=^## |\Z)"
    if not re.search(pattern,original,flags=re.M|re.S):raise ValueError(f"Missing Connections section: {module}")
    return re.sub(pattern,lambda _:replacement,original,flags=re.M|re.S,count=1)

def build_outputs(read,exists):
    core=json.loads(read(CORE))
    en,hu=project_graph(core,json.loads(read(EXTRAS)),json.loads(read(TRANSLATIONS)))
    plan=json.loads(read(".raven/generation-plan.json"))
    fixtures=json.loads(read("Architecture/Regression-Fixtures.json"))
    stats=validate(core,plan,fixtures,exists,read)
    outputs={EN:json.dumps(en,ensure_ascii=False,indent=2)+"\n",
             HU:json.dumps(hu,ensure_ascii=False,indent=2)+"\n",
             "Architecture/README.md":render_index(read("Architecture/README.md"),core)}
    outputs[VIEW]=render_quality(core,plan,fixtures,json.loads(read(GLOSSARY)),exists,read)
    for n in core["data"]:
        p=f"Architecture/Modules/{n[0]}.md"
        body=render_connections(read(p),core,n[0])
        body=re.sub(r"\n?<!-- BEGIN GENERATED QUALITY LINK -->.*?<!-- END GENERATED QUALITY LINK -->\n?", "",body,flags=re.S)
        outputs[p]=body.rstrip()+"\n\n<!-- BEGIN GENERATED QUALITY LINK -->\n[Module quality checks](../Quality-Guide.md#module-"+n[0]+")\n<!-- END GENERATED QUALITY LINK -->\n"
    return outputs,stats

def check_links(paths, read, exists, submodules=()):
    """Check local active Markdown paths/anchors without fetching external URLs."""
    paths=set(paths)
    unresolved=set()
    errors=[]
    count=0
    for path in sorted(paths):
        if not path.endswith(".md") or path.startswith(("Archive/","Documentation/Visual/")):
            continue
        if not exists(path):
            errors.append(f"Missing tracked source: {path}");continue
        body=re.sub(r"^```.*?^```", "", read(path), flags=re.M|re.S)
        for match in re.finditer(r"\]\(([^\s()]+)\)",body):
            target=match.group(1)
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^/",target):continue
            base,_,anchor=target.partition("#")
            dest=posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(base))) if base else path
            count+=1
            if dest not in paths and not any(p.startswith(dest+"/") for p in paths):
                if any(dest.startswith(s+"/") for s in submodules):
                    if not exists(dest):unresolved.add(dest)
                elif not exists(dest):errors.append(f"{path}: {target}")
            elif anchor and dest.endswith(".md") and exists(dest) and not re.fullmatch(r"L\d+(?:-L\d+)?",anchor):
                slug=lambda s:re.sub(r"\s","-",re.sub(r"[^\w\s-]","",s.lower().replace("_",""),flags=re.U).strip())
                anchors={slug(h) for h in re.findall(r"^#{1,6}\s+(.+)$",read(dest),flags=re.M)}
                # GitHub duplicate heading suffixes and explicit HTML anchors.
                if unquote(anchor) not in anchors and not any(unquote(anchor).startswith(a+"-") and unquote(anchor)[len(a)+1:].isdigit() for a in anchors) and f'id="{anchor}"' not in read(dest):
                    errors.append(f"{path}: {target} (anchor)")
    return {"checked_local_links":count,"unmaterialized_submodule_links":sorted(unresolved),"broken":errors}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,default=ROOT)
    parser.add_argument("--check",action="store_true")
    parser.add_argument('--links',action='store_true',help='Also check tracked active local Markdown links')
    args=parser.parse_args();root=args.repo
    def read(p):return (root/p).read_text(encoding="utf-8")
    outputs,stats=build_outputs(read,lambda p:(root/p).exists())
    stale=[p for p,body in outputs.items() if not (root/p).is_file() or read(p)!=body]
    if args.check:
        if stale: print("Stale generated views:",", ".join(stale));return 1
    else:
        for p in stale:
            dest=root/p;dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(outputs[p],encoding="utf-8",newline="\n")
    if args.links:
        records=subprocess.check_output(['git','-C',str(root),'ls-files','--stage','-z']).decode().split('\x00')
        paths=set();submodules=[]
        for record in records:
            if not record:continue
            meta,path=record.split('\t',1);paths.add(path)
            if meta.startswith('160000 '):submodules.append(path)
        paths.update(outputs)
        result=check_links(paths,lambda p:outputs[p] if p in outputs else read(p),lambda p:(root/p).exists(),submodules)
        print(json.dumps(result,ensure_ascii=False))
        if result['broken']:return 1
    print(json.dumps({**stats,"changed":len(stale)}))
    return 0
if __name__=="__main__":raise SystemExit(main())
