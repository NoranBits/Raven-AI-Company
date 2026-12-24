"""Derive module/gate progress from existing contracts; no runtime or AI calls."""
from __future__ import annotations
import argparse, json, subprocess
from collections import defaultdict
from html import escape
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
MD = 'Architecture/Progress-Matrix.md'
SVG = 'Documentation/Visual/Raven-Progress.svg'

def progress(graph, plan, fixtures, statuses=(), revision=None, dependency_fingerprint=None):
    modules = {n[0]: n[2] for n in graph['data']}
    by_id = {c['id']: c for c in fixtures['cases']}
    if len(by_id) != len(fixtures['cases']):
        raise ValueError('duplicate fixture IDs')
    owners = {key: c['module'].rsplit('/', 1)[-1].removesuffix('.md') for key,c in by_id.items()}
    if set(owners.values()) - modules.keys():
        raise ValueError('unknown fixture module')
    accepted, integrated = set(), set()
    if statuses and (not revision or not dependency_fingerprint):
        raise ValueError('evidence requires exact source revision and dependency fingerprint')
    seen=set()
    for s in statuses:
        m=s.get('module_id'); scope=s.get('verification_scope')
        if m not in modules or m in seen:
            raise ValueError('unknown or duplicate module status')
        seen.add(m)
        if s.get('revision') != revision or s.get('dependency_fingerprint') != dependency_fingerprint:
            raise ValueError('stale status evidence')
        if s.get('verification_status') != 'VERIFIED':
            continue
        ids=s.get('verified_test_ids',[])
        if s.get('implementation_status') != 'IMPLEMENTED' or scope not in ('ISOLATED','INTEGRATION','HOST') or not ids or not s.get('evidence_refs'):
            raise ValueError('verified status lacks required evidence')
        if len(set(ids))!=len(ids) or any(owners.get(x)!=m for x in ids):
            raise ValueError('test evidence does not belong to this module')
        accepted.update(ids)
        if scope in ('INTEGRATION','HOST'):
            integrated.update(ids)
    def row(label,ids):
        ids=set(ids)
        if ids - by_id.keys(): raise ValueError('unknown gate fixture')
        return {'label':label,'design':len(ids),'target':len(ids),'verified':len(ids&accepted),'integrated':len(ids&integrated)}
    rows=[row(label,[i for i,m in owners.items() if m==mid])|{'id':mid} for mid,label in modules.items()]
    gates=[row(g.get('display_title',g['id']),g['example_tests'])|{'id':g['id'],'design_state':g['state']} for g in plan['nodes']]
    return {'schema_version':1,'evidence_status':'ATTESTED_RECORDS' if statuses else 'NOT_RUN','modules':rows,'gates':gates,'total':row('Unique fixture catalogue',by_id),'revision':revision if statuses else None,'dependency_fingerprint':dependency_fingerprint if statuses else None}

def fmt(n,total): return f'{n}/{total} ({100*n/total:.1f}%)' if total else 'N/A'
def render_md(r):
    lines=['# Raven progress matrix','','Generated from the architecture graph, generation plan and regression fixture catalogue. The denominator is the versioned **example fixture catalogue**, not all possible behavior. No implementation or integration is inferred from design.', '', 'The three bars represent specified fixtures, independently attested implementation tests, and independently attested integration/host evidence. Zero accepted evidence means **not demonstrated**, not zero correctness. Current record source: `'+r['evidence_status']+'`. The report reconciles existing module-status attestations; it does not execute tests, certify evidence, or initiate an AI.', '', '![Three-stage progression](../Documentation/Visual/Raven-Progress.svg)', '']
    for title,rows in [('Modules',r['modules']+[r['total']]),('Generation gates',r['gates'])]:
        lines += ['## '+title,'','| Module / gate | Specified | Verified implementation | Integrated evidence |','|---|---:|---:|---:|']
        for a in rows: lines.append('| '+a['label']+' | '+' | '.join(fmt(a[k],a['target']) for k in ('design','verified','integrated'))+' |')
        lines+=['']
    lines += ['Gates may share fixtures, so never add their denominators. A passing isolated unit suite is separate evidence until mapped to the relevant fixture IDs and exact source/dependency revision. See [current checkpoint](../CONTINUE.md), [quality guide](Quality-Guide.md), and [module-status schema](../Organization/contracts/Module-Status.json).','', 'Refresh: `python Documentation/scripts/generate_progress_matrix.py`; `--check` verifies generated views; `--json` emits the structured view. An authorized host can supply validated module status records via `--evidence <file> --revision <commit> --dependency-fingerprint <verified fingerprint>`; the renderer never writes or promotes evidence.','']
    return '\n'.join(lines)

def render_svg(r):
    rows=r['modules']; W=1050; H=120+len(rows)*45+35
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>Raven module progress</title><rect width="100%" height="100%" rx="8" fill="#101827"/>','<g font-family="Arial,sans-serif" fill="#e9f2ff"><text x="24" y="34" font-size="24" font-weight="bold">RAVEN / MODULE PROGRESS</text><text x="24" y="61" font-size="13">Versioned fixture scope; missing evidence is not measured accuracy.</text>']
    cols=[(400,'Specification','#7ba8ef','design'),(615,'Implementation','#5dd4af','verified'),(830,'Integration','#f0b765','integrated')]
    for x,label,_,_ in cols:parts.append(f'<text x="{x}" y="92" font-size="14">{label}</text>')
    for i,a in enumerate(rows):
        y=114+i*45; total=a['target'];parts.append(f'<text x="24" y="{y+15}" font-size="14">{escape(a["label"])}</text>')
        for x,_,color,key in cols:
            value=a[key];width=180*value/total if total else 0
            parts += [f'<rect x="{x}" y="{y}" width="180" height="11" rx="5" fill="#334157"/>',f'<rect x="{x}" y="{y}" width="{width:.3f}" height="11" rx="5" fill="{color}"/>',f'<text x="{x}" y="{y+28}" font-size="12">{fmt(value,total)}</text>']
    parts.append('</g></svg>\n');return ''.join(parts)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=ROOT);p.add_argument('--check',action='store_true');p.add_argument('--json',action='store_true');p.add_argument('--evidence',type=Path);p.add_argument('--revision');p.add_argument('--dependency-fingerprint');a=p.parse_args()
    def read(n):return json.loads((a.repo/n).read_text(encoding='utf-8'))
    if a.evidence:
        if not (a.revision and a.dependency_fingerprint):p.error('evidence requires revision and dependency fingerprint')
        actual=subprocess.check_output(['git','-C',str(a.repo),'rev-parse','HEAD'],text=True).strip()
        if a.revision!=actual:raise ValueError('evidence revision must equal current committed source')
    r=progress(read('Architecture/Architecture-Graph.json'),read('.raven/generation-plan.json'),read('Architecture/Regression-Fixtures.json'),json.loads(a.evidence.read_text()) if a.evidence else (),a.revision,a.dependency_fingerprint)
    if a.json:print(json.dumps(r,indent=2));return 0
    for n,v in [(MD,render_md(r)),(SVG,render_svg(r))]:
        f=a.repo/n
        if a.check:
            if not f.is_file() or f.read_text()!=v:raise SystemExit('Stale generated view: '+n)
        else:f.parent.mkdir(parents=True,exist_ok=True);f.write_text(v,encoding='utf-8')
    print(f'{len(r["modules"])} modules, {len(r["gates"])} gates, {r["total"]["target"]} unique fixture specifications; {r["evidence_status"]}')
    return 0
if __name__=='__main__':raise SystemExit(main())
