"""Deterministic file inventory for public design-alpha review. Not a legal or semantic certification."""
from __future__ import annotations
import argparse, collections, hashlib, re, subprocess, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT='Architecture/Public-Review.md'
# Explicit project-specific disclosure patterns. Never print matched credentials.
PATTERNS=(r'github\.com/NoranBits/(?:CreatRPGPT|Pseudo-Atlas-Public|Raven-AI-Company-Public)(?=[/\s"\)\.]|$)',r'C:\\Users\\',r'/home/agent/',r'/workspace/scratch/',r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----',r'gh[pousr]_[A-Za-z0-9]{30,}',r'github_pat_[A-Za-z0-9_]{40,}')
GEN_PREFIX=('Documentation/Visual/','Documentation/src/data/architecture-map')
GEN_NAMES={'Architecture/Quality-Guide.md','Architecture/Progress-Matrix.md'}
EXCLUDED={OUT}

def check(root):
    records=subprocess.check_output(['git','-C',str(root),'ls-files','--stage','-z']).decode().split('\0')
    rows=[]; hashes=collections.defaultdict(list); errors=[]
    for record in records:
        if not record:continue
        meta,name=record.split('\t',1);mode,sha,stage=meta.split()
        if name in EXCLUDED:continue
        if stage!='0' or name.startswith(('Archive/','.raven/state/','.raven/runs/','Documentation/build/','Documentation/generated/','Documentation/static/generated/')):
            errors.append(name+': excluded or conflicted');continue
        if mode=='160000':rows.append((name,'Pinned reference',sha,'PIN CHECK REQUIRED'));continue
        p=root/name
        if not p.is_file():errors.append(name+': missing file');continue
        raw=p.read_bytes(); digest=hashlib.sha256(raw).hexdigest(); hashes[digest].append(name)
        suffix=p.suffix.lower(); status='SCANNED'
        if suffix=='.pdf':
            if not (shutil.which('pdftotext') and shutil.which('pdfinfo')):status='PDF SCAN UNAVAILABLE';errors.append(name+': PDF scan unavailable');content=''
            else:content=subprocess.check_output(['pdftotext',str(p),'-'],text=True)+subprocess.check_output(['pdfinfo','-url',str(p)],text=True)
        elif suffix=='.png':
            if not raw.startswith(b'\x89PNG\r\n\x1a\n'):errors.append(name+': invalid PNG header')
            content='';status='IMAGE HEADER CHECKED; VISUAL REVIEW SEPARATE'
        else:
            try:content=raw.decode('utf-8')
            except UnicodeDecodeError:content='';errors.append(name+': unknown binary format')
        # The scanner itself declares illustrative patterns, not disclosed data.
        if name!='Documentation/scripts/generate_public_review.py' and any(re.search(pat,content,re.I) for pat in PATTERNS):errors.append(name+': disclosure pattern found');status='REVIEW REQUIRED'
        kind='Generated view' if name.startswith(GEN_PREFIX) or name in GEN_NAMES else ('Visual artifact' if suffix in ('.pdf','.png','.svg') else 'Versioned source / contract')
        rows.append((name,kind,digest[:12],status))
    return rows,errors,[(h[:12],v) for h,v in hashes.items() if len(v)>1]

def render(rows,errors,duplicates):
    lines=['# Public design-alpha review','','Generated file inventory from the Git index. **Scope:** tracked release content only. SCANNED means the bounded disclosure pattern check completed; it does not establish absence of secrets, semantic correctness, license ownership, or a functioning runtime. Image visual review and live dependency access are separate gates.','',f'Files and pins: {len(rows)} · flagged checks: {len(errors)} · exact byte-duplicate groups: {len(duplicates)}.','','| Path | Category | SHA-256 prefix / Git pin | Check |','|---|---|---|---|']
    lines += [f'| `{name}` | {kind} | `{digest}` | {status} |' for name,kind,digest,status in rows]
    lines += ['','## Unresolved checks','']+(['- '+x for x in errors] or ['- None from this bounded scan.'])+['','## Exact duplicate bytes','']+(['- `'+h+'`: '+', '.join('`'+p+'`' for p in paths) for h,paths in duplicates] or ['- None.'])+['','The generated views are deliberate projections of shared source, not competing policies; the file inventory itself is excluded to avoid recursive hashing. Use [module boundary review](Module-Boundary-Review.md), [progress matrix](Progress-Matrix.md), [quality guide](Quality-Guide.md) and [current checkpoint](../CONTINUE.md) for semantic and runtime status. Do not mark the entire product verified based on this inventory.','']
    return '\n'.join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=ROOT);p.add_argument('--check',action='store_true');a=p.parse_args();rows,errors,duplicates=check(a.repo);out=a.repo/OUT;body=render(rows,errors,duplicates)
    if a.check:
        if not out.is_file() or out.read_text()!=body:raise SystemExit('Stale public review inventory')
    else:out.write_text(body,encoding='utf-8')
    print(f'{len(rows)} files/pins, {len(errors)} flagged, {len(duplicates)} exact duplicate groups')
    for e in errors:print(e)
    return bool(errors)
if __name__=='__main__':raise SystemExit(main())
