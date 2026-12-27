"""Generate disposable Docusaurus views of the repository's existing sources."""
import argparse, configparser, json, pathlib, re, shutil, posixpath, subprocess
from urllib.parse import unquote
ROOT=pathlib.Path(__file__).resolve().parents[2]
SITE=ROOT/'Documentation'
OUT=SITE/'generated/docs'
ASSETS=SITE/'static/generated'
from generate_module_views import build_outputs, EN
MAP=None
def path_id(p):
    return 'source-'+re.sub(r'[^a-z0-9]+','-',p.lower()).strip('-')
def route(p):
    return '/docs/source/'+path_id(p)+'/'
def safe_title(s): return json.dumps(s,ensure_ascii=False)
def write(path,s):
    p=OUT/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s,encoding='utf-8')
def title_for(p,s):
    if p.endswith('.md'):
        m=re.search(r'^#\s+(.+)$',s,re.M)
        if m: return m.group(1).strip()
    return pathlib.PurePosixPath(p).name
def front(title,slug,pos=100):
    return f'---\ntitle: {safe_title(title)}\nslug: "{slug}"\nsidebar_position: {pos}\n---\n\n'
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    global MAP
    projected,_=build_outputs(lambda p:(ROOT/p).read_text(encoding='utf-8'),lambda p:(ROOT/p).exists())
    from guide import generate
    if args.check:
        generate(projected, ASSETS/'guide', check=True)
        stale=[p for p,body in projected.items() if not (ROOT/p).is_file() or (ROOT/p).read_text(encoding="utf-8")!=body]
        if stale: raise SystemExit("Stale generated views: "+", ".join(stale))
        print("Canonical generated projections are current; no files rewritten.")
        return
    MAP=json.loads(projected[EN])
    for key,body in projected.items():
        dest=ROOT/key
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(body,encoding='utf-8')
    paths=[]
    for base in ['Architecture','Knowledge-Builder','Organization','References']:
        for p in ((ROOT/base).glob('*') if base == 'References' else (ROOT/base).rglob('*')):
            rel=p.relative_to(ROOT).as_posix()
            if p.is_file() and p.suffix.lower() in ['.md','.json','.pdf','.svg','.png'] and not any(rel.startswith('References/'+s+'/') for s in ['Crawl4AI','PMB','Pseudo-Atlas']):
                paths.append(rel)
    paths += [p for p in ['README.md','AGENTS.md','DESIGN-HANDOFF.md','CONTINUE.md','LICENSE','NOTICE','THIRD_PARTY_NOTICES','Documentation/README.md'] if (ROOT/p).is_file()]
    paths += [p.relative_to(ROOT).as_posix() for p in (ROOT/'.raven').glob('*') if p.is_file() and p.suffix in ('.md','.json')]
    if (ROOT/'START.md').is_file(): paths.append('START.md')
    if (ROOT/'Documentation/Visual/Raven-Progress.svg').is_file(): paths.append('Documentation/Visual/Raven-Progress.svg')
    paths=sorted(set(paths))
    assert len({path_id(p) for p in paths})==len(paths)
    if OUT.exists(): shutil.rmtree(OUT)
    if ASSETS.exists(): shutil.rmtree(ASSETS)
    OUT.mkdir(parents=True)
    ASSETS.mkdir(parents=True)
    pages=generate(projected, ASSETS/'guide')
    for path, body in pages.items():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(body)
    pins={}
    try:
        config=configparser.ConfigParser();config.read(ROOT/'.gitmodules',encoding='utf-8')
        reference_text=(ROOT/'References/README.md').read_text(encoding='utf-8')
        for section in config.sections():
            subpath=config.get(section,"path")
            upstream=config.get(section,"url").removesuffix(".git")
            if not upstream.startswith("https://github.com/"):continue
            try:
                row=subprocess.check_output(["git","-C",str(ROOT),"ls-tree","HEAD","--",subpath],stderr=subprocess.DEVNULL).decode().split()
            except (OSError,subprocess.CalledProcessError):
                row=[]
            if row and row[0]=="160000":
                pins[subpath]=(upstream,row[2])
            else:
                # A source export has no .git. Recover only an unambiguous exact
                # pin from its existing versioned reference document; never
                # create a second maintained pin list or a floating main link.
                matches=set(re.findall(re.escape(upstream)+r"/(?:commit|blob|tree)/([0-9a-f]{40})(?:[/#)\s]|$)",reference_text))
                if len(matches)==1:pins[subpath]=(upstream,next(iter(matches)))
    except (OSError,configparser.Error):
        pass
    lookup=set(paths)
    def link(p): return '/generated/'+p if pathlib.Path(p).suffix.lower() in ('.pdf','.svg','.png') else route(p)
    def rewrite(text,path):
        def sub(m):
            target=m.group(1)
            anchor='#'+target.split('#',1)[1] if '#' in target else ''
            if target.startswith('#') or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',target) or target.startswith('//'):
                prefix='https://github.com/NoranBits/Raven-AI-Company/blob/main/'
                if not target.startswith(prefix): return m.group(0)
                rel=target[len(prefix):].split('#',1)[0]
            else: rel=posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(target.split('#')[0])))
            if rel.endswith('.html') and rel.startswith('Architecture/'): dest='/'
            elif rel in lookup: dest=link(rel)
            else:
                # Not part of documentation (e.g. submodule or archive); explicit original repo fallback.
                sub=next((k for k in pins if rel==k or rel.startswith(k+'/')),None)
                if sub:
                    repo,sha=pins[sub]
                    tail=rel[len(sub):].lstrip('/')
                    dest=repo+('/blob/'+sha+'/'+tail if tail else '/tree/'+sha)
                elif rel.startswith('References/') and rel!='References/README.md':
                    # No exact pin available in an exported source snapshot.
                    dest=route('References/README.md');anchor=''
                else:
                    dest='https://github.com/NoranBits/Raven-AI-Company/blob/main/'+rel
            return ']('+dest+anchor+')'
        return re.sub(r'\]\(([^\s()]+)\)', sub, text)
    index=[]
    grouped={}
    for p in paths:
        f=ROOT/p
        if pathlib.Path(p).suffix.lower() in ('.pdf','.svg','.png'):
            dest=ASSETS/p
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,dest)
            title=f.stem
            body=''
        else:
            body=projected.get(p) if p in projected else f.read_text(encoding='utf-8')
            title=title_for(p,body)
            if p in ('LICENSE','NOTICE','THIRD_PARTY_NOTICES'):
                body='```text\n'+body+'\n```\n'
            elif p.endswith('.json'):
                body='\x60\x60\x60json\n'+body+'\n\x60\x60\x60\n'
            else:
                body=re.sub(r'<!-- (?:BEGIN|END) GENERATED [A-Z ]+ -->', '', body)
                body=rewrite(body,p)
            # Original source text stays in repo; local reader gets generated projection.
            write(pathlib.Path('source')/(path_id(p)+'.md'),front(title,'/source/'+path_id(p))+'**Original file:** \x60'+p+'\x60\n\n'+body)
        grouped.setdefault(p.split('/')[0] if '/' in p else 'Project',[]).append((title,p))
        index.append({'title':title,'path':p,'url':link(p),'body':body})
    lines=['[Visual Guide](/generated/guide/index.html) · [Magyar](/generated/guide/hu.html)', 'Canonical Markdown/JSON is authoritative. This library is its locally generated reader view.']
    for group, items in grouped.items():
        lines.append('## '+group)
        lines.extend(f'- [{t}]({link(p)}) — \x60{p}\x60' for t,p in items)
    write(pathlib.Path('sources.md'),front('Source library','/sources',1)+'\n\n'.join(lines))
    ids={a[0] for a in MAP['data']}
    assert len(ids)==len(MAP['data'])
    assert all(a in ids and b in ids for a,b,*_ in MAP['edges'])
    for a in MAP['data']:
        i,n,t,c,icon,short,desc,example,inp,out,ctx,risk,unknown,refs=a
        parts=[short,'## Behavior',desc,'## Example',example,'## Input',inp,'## Output',out,'## Agent context',ctx,'## Risk and mitigation',risk.replace('|','\n\n'),'## Open question',unknown,'## Connections']
        if i=='pseudo' and 'Architecture/Modules/pseudo-atlas-banner.png' in lookup:
            parts.insert(0,'![Pseudo Atlas – source code, made readable]('+link('Architecture/Modules/pseudo-atlas-banner.png')+')')
        for src,dst,label,detail in MAP['edges']:
            if src==i or dst==i:
                other=dst if src==i else src
                name=next(x[2] for x in MAP['data'] if x[0]==other)
                parts.append(f'- {"→" if src==i else "←"} [{name}](/docs/modules/{other}/) · {label}: {detail}')
        parts.append('## AI sources')
        for p in ([f'Architecture/Modules/{i}.md'] if f'Architecture/Modules/{i}.md' in lookup else [])+refs:
            if p not in lookup:
                parts.append(f'- \x60{p}\x60 (not present in local checkout)')
            else: parts.append(f'- [{p}]({link(p)})')
        write(pathlib.Path('modules')/(i+'.md'),front(n+' · '+t,'/modules/'+i,int(n))+'\n\n'.join(parts))
    write(pathlib.Path('modules/_category_.json'),json.dumps({'label':f'{len(ids)} modules','position':2},ensure_ascii=False))
    write(pathlib.Path('source/_category_.json'),json.dumps({'label':'Canonical sources','position':3},ensure_ascii=False))
    (SITE/'src/data/search-index.json').write_text(json.dumps(index,ensure_ascii=False),encoding='utf-8')
    print(f'{MAP["logical_module_count"]} logical modules, {len(ids)-MAP["logical_module_count"]} visual annotations, {len(MAP["edges"])} connections, {len(paths)} original source files')
if __name__=='__main__': main()
