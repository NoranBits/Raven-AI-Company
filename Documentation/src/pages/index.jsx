import React, {useMemo,useState} from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import data from '../data/architecture-map.json';
import sources from '../data/search-index.json';
const groups = {
  governance: ['01','Szervezeti hierarchia','#83a9ff'],
  operations: ['02','Végrehajtás és kontroll','#5eead4'],
  builders: ['03','Builder-létra','#c4b5fd'],
  knowledge: ['04','Memória és visszakeresés','#fbbf24']
};
const byId=Object.fromEntries(data.data.map(n=>[n[0],n]));
const href=id=>'/docs/modules/'+id+'/';
function SourceLink({url,children}){return url.startsWith('/generated/')?<a href={url}>{children}</a>:<Link to={url}>{children}</Link>}
const pos={owner:[376,20],boards:[376,110],ceo:[376,200],workshop:[376,290],agent:[376,380],runtime:[40,380],structure:[712,200],budget:[40,110],memory:[712,290],pseudo:[40,490],rollup:[376,490],retrieval:[712,490]};
const primary=[['owner','boards','mandátum'],['boards','ceo','cél / keret'],['ceo','workshop','feladat'],['workshop','agent','eredmény'],['agent','rollup','tudás'],['rollup','memory','rekord'],['memory','retrieval','recall'],['budget','boards','keret'],['structure','ceo','rekurzió'],['runtime','agent','ciklus'],['pseudo','rollup','összegzés'],['workshop','memory','közös memória']];
function MainGraph(){
 return <div className="raven-svgscroll"><svg viewBox="0 0 1000 570" role="img" aria-label="Raven fődiagram, kattintható csomópontok">
 <defs><marker id="ravenArrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#7186ad"/></marker></defs>
 {primary.map(([a,b,label])=>{let [x,y]=pos[a],[xx,yy]=pos[b];let [x1,y1,x2,y2]=Math.abs(x-xx)<30?[x+123,y+63,xx+123,yy]:Math.abs(y-yy)<30?[x<xx?x+246:x,y+31,x<xx?xx:xx+246,yy+31]:[x+123,y+63,xx+123,yy];return <g key={a+b}><path d={`M${x1} ${y1} L${x2} ${y2}`} stroke="#7186ad" strokeWidth="1.8" fill="none" markerEnd="url(#ravenArrow)"/><text x={(x1+x2)/2} y={(y1+y2)/2-5} textAnchor="middle" fill="#a8b7d0" fontSize="10">{label}</text></g>})}
 {Object.entries(pos).map(([id,[x,y]])=>{const n=byId[id],col=groups[n[3]][2];const words=n[2].split(' ');let first='',second='';for(const w of words){if(second||(first+' '+w).length>21) second+=' '+w;else first+=' '+w;}return <a key={id} href={href(id)} aria-label={n[2]}><rect x={x} y={y} width="246" height="63" rx="14" fill="#172237" stroke={col} strokeWidth="1.6"/><text x={x+16} y={y+25} fill={col} fontSize="16" fontWeight="800">{n[4]} {first.trim()}</text><text x={x+38} y={y+45} fill="#c8d6ed" fontSize="12">{second.trim()||'MODUL '+n[1]+' · Nyisd meg'}</text></a>})}
 </svg></div>
}
export default function Home(){
 const [query,setQuery]=useState(''),[relations,setRelations]=useState('all');
 const q=query.trim().toLocaleLowerCase('hu');
 const modules=useMemo(()=>data.data.filter(n=>!q||n.flat(Infinity).join(' ').toLocaleLowerCase('hu').includes(q)),[q]);
 const found=useMemo(()=>q?sources.filter(s=>(s.title+' '+s.path+' '+s.body).toLocaleLowerCase('hu').includes(q)):[],[q]);
 return <Layout title="Interaktív rendszertérkép" description="Raven AI Company – helyi dokumentáció">
 <main className="raven-shell">
 <section className="raven-hero"><span className="raven-eyebrow">◆ PRIVATE DESIGN · HELYI / OFFLINE</span><h1>Raven AI Company</h1><p>Rekurzív AI-szervezet, Pseudo Atlas és kanonikus Memory Engine. Egyetlen forrás, ellenőrizhető döntések, célzott kontextus.</p><div className="raven-badges"><span>{data.data.length} modul</span><span>{data.edges.length} kapcsolat</span><span>Tervezési állapot</span></div></section>
 <section className="raven-panel"><h2>01 · Szervezeti és tudásáramlási térkép</h2><p>Válassz egy csomópontot. A bejövő és kimenő kapcsolatok a részoldalon láthatók.</p><MainGraph/></section>
 <section className="raven-panel"><h2>02 · Három fő egység</h2><div className="raven-grid three">{[['Raven AI Company','Szervezet, döntés, keret és feladat','components'],['Pseudo Atlas','Kód, függőségek, hierarchia, dokumentáció','pseudo'],['Memory Engine','Kanonikus rekord, gráf, visszakeresés','memory']].map(([title,desc,id])=><Link className="raven-card" style={{'--accent':groups[byId[id][3]][2]}} key={id} to={href(id)}><h3>{title}</h3><p>{desc}</p><b>Megnyitás →</b></Link>)}</div></section>
 <section className="raven-panel"><h2>03 · Modulok és AI-források</h2><label htmlFor="raven-search">Helyi keresés modulokban és dokumentumokban</label><input id="raven-search" className="raven-search" placeholder="pl. RAG, PGlite, tokenkeret…" value={query} onChange={e=>setQuery(e.target.value)}/><small>{modules.length} modul{q?' · '+found.length+' forrás':''}</small>
 {Object.entries(groups).map(([key,[num,title,color]])=>{const nodes=modules.filter(n=>n[3]===key);return nodes.length>0&&<div key={key} className="raven-group"><h3 style={{color}}>{num} · {title}</h3><div className="raven-grid">{nodes.map(n=><Link className="raven-card" style={{'--accent':color}} key={n[0]} to={href(n[0])}><span className="raven-icon">{n[4]}</span><span className="raven-id">MODUL {n[1]}</span><h3>{n[2]}</h3><p>{n[5]}</p><b>Megnyitás →</b></Link>)}</div></div>})}
 {q&&<div className="raven-results"><h3>Forrástalálatok</h3>{found.map(s=><SourceLink url={s.url} key={s.path}><strong>{s.title}</strong><small>{s.path}</small></SourceLink>)}</div>}
 <p><Link to="/docs/sources/">Teljes forráskönyvtár →</Link></p></section>
 <section className="raven-panel"><h2>04 · Kapcsolati háló</h2><label htmlFor="raven-rel">Kapcsolatok szűrése</label><select id="raven-rel" value={relations} onChange={e=>setRelations(e.target.value)}><option value="all">Minden kapcsolat</option>{data.data.map(n=><option key={n[0]} value={n[0]}>{n[2]}</option>)}</select><div className="raven-edges">{data.edges.filter(e=>relations==='all'||e[0]===relations||e[1]===relations).map(([a,b,label,detail],i)=><article key={a+b+i}><div><Link to={href(a)}>{byId[a][2]}</Link> <span>→</span> <Link to={href(b)}>{byId[b][2]}</Link></div><b>{label}</b><p>{detail}</p></article>)}</div></section>
 <section className="raven-panel"><h2>05 · Egy cél, végig a cégen</h2><p>Elméleti példa: a forduló animáció helyes beillesztése és ellenőrzése. Nem ténylegesen lefuttatott teszt.</p><div className="raven-walk">{['owner','boards','budget','ceo','workshop','structure','devices','adapter','license','agent','runtime','pseudo','rollup','acquire','memory','vector','retrieval','context','queue','proof'].map((id,i)=>{const n=byId[id];return <article key={id}><span style={{color:groups[n[3]][2]}}>{String(i+1).padStart(2,'0')}</span><div><h3><Link to={href(id)}>{n[2]} →</Link></h3><p>{n[7]}</p><small>Kimenet: {n[9]}</small></div></article>})}</div><p>A bizonyíték visszajut a CEO-hoz, a szükséges döntés a boardhoz, és a tulajdonos az eredményt kapja.</p></section>
 <section className="raven-panel"><h2>06 · Eredeti vizuális térkép</h2><p>Korábbi, változatlan referenciaábra.</p><img className="raven-original" src="/generated/Architecture/Raven-Map.svg" alt="Eredeti Raven architektúraábra"/><h3>Korábbi vizuális útmutatók</h3><div className="raven-results">{sources.filter(s=>s.path.endsWith('.pdf')).map(s=><SourceLink key={s.path} url={s.url}><strong>{s.title}</strong><small>Helyi eredeti vizuális forrás</small></SourceLink>)}</div></section>
 </main></Layout>
}
