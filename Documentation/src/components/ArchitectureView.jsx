import React, {useMemo,useState} from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import englishMap from '../data/architecture-map.json';
import hungarianMap from '../data/architecture-map.hu.json';
import huLabels from '../data/visual-labels.hu.json';
import sources from '../data/search-index.json';
function makeGroups(t){return {
  governance: ['01',t("Organizational hierarchy"),'#83a9ff'],
  operations: ['02',t("Execution and control"),'#5eead4'],
  builders: ['03',t("Builder pipeline"),'#c4b5fd'],
  knowledge: ['04',t("Memory and retrieval"),'#fbbf24']
};}

const href=id=>'/docs/modules/'+id+'/';
function SourceLink({url,children}){return url.startsWith('/generated/')?<a href={url}>{children}</a>:<Link to={url}>{children}</Link>}
const pos={owner:[376,20],boards:[376,110],ceo:[376,200],workshop:[376,290],agent:[376,380],runtime:[40,380],structure:[712,200],budget:[40,110],memory:[712,290],pseudo:[40,490],rollup:[376,490],retrieval:[712,490]};
function makePrimary(t){return [['owner','boards',t("mandate")],['boards','ceo',t("goal / budget")],['ceo','workshop',t("task")],['workshop','agent',t("result")],['agent','rollup',t("knowledge")],['rollup','memory',t("record")],['memory','retrieval','recall'],['budget','boards',t("budget")],['structure','ceo',t("recursion")],['runtime','agent',t("cycle")],['pseudo','rollup',t("rollup")],['workshop','memory',t("shared memory")]];}
function MainGraph({groups,byId,primary,t}){
 return <div className="raven-svgscroll"><svg viewBox="0 0 1000 570" role="img" aria-label={t("Raven main diagram, clickable nodes")}>
 <defs><marker id="ravenArrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#7186ad"/></marker></defs>
 {primary.map(([a,b,label])=>{let [x,y]=pos[a],[xx,yy]=pos[b];let [x1,y1,x2,y2]=Math.abs(x-xx)<30?[x+123,y+63,xx+123,yy]:Math.abs(y-yy)<30?[x<xx?x+246:x,y+31,x<xx?xx:xx+246,yy+31]:[x+123,y+63,xx+123,yy];return <g key={a+b}><path d={`M${x1} ${y1} L${x2} ${y2}`} stroke="#7186ad" strokeWidth="1.8" fill="none" markerEnd="url(#ravenArrow)"/><text x={(x1+x2)/2} y={(y1+y2)/2-5} textAnchor="middle" fill="#a8b7d0" fontSize="10">{label}</text></g>})}
 {Object.entries(pos).map(([id,[x,y]])=>{const n=byId[id],col=groups[n[3]][2];const words=n[2].split(' ');let first='',second='';for(const w of words){if(second||(first+' '+w).length>21) second+=' '+w;else first+=' '+w;}return <a key={id} href={href(id)} aria-label={n[2]}><rect x={x} y={y} width="246" height="63" rx="14" fill="#172237" stroke={col} strokeWidth="1.6"/><text x={x+16} y={y+25} fill={col} fontSize="16" fontWeight="800">{n[4]} {first.trim()}</text><text x={x+38} y={y+45} fill="#c8d6ed" fontSize="12">{second.trim()||t("MODULE ")+n[1]+t(" · Open")}</text></a>})}
 </svg></div>
}
export default function ArchitectureView({locale='en'}){
 const t=s=>locale==='hu'?(huLabels[s]??s):s; const data=locale==='hu'?hungarianMap:englishMap; const groups=makeGroups(t), primary=makePrimary(t), byId=Object.fromEntries(data.data.map(n=>[n[0],n]));
 const [query,setQuery]=useState(''),[relations,setRelations]=useState('all');
 const q=query.trim().toLocaleLowerCase(locale);
 const modules=useMemo(()=>data.data.filter(n=>!q||n.flat(Infinity).join(' ').toLocaleLowerCase(locale).includes(q)),[q,locale]);
 const found=useMemo(()=>q?sources.filter(s=>(s.title+' '+s.path+' '+s.body).toLocaleLowerCase(locale).includes(q)):[],[q]);
 return <Layout title={t("Interactive architecture map")} description={t("Raven AI Company – local documentation")}>
 <main className="raven-shell"><p><Link to={locale==="hu"?"/":"/hu/"}>{locale==="hu"?"English visual map":"Hungarian visual map"}</Link>{locale==="hu"&&<span> · Canonical docs are English.</span>}</p>
 <section className="raven-hero"><span className="raven-eyebrow">{t("◆ PRIVATE DESIGN · LOCAL / OFFLINE")}</span><h1>Raven AI Company</h1><p>{t("Recursive AI organization, Pseudo Atlas and canonical Memory Engine. One source of truth, verifiable decisions, targeted context.")}</p><div className="raven-badges"><span>{data.data.length}{t(" modules")}</span><span>{data.edges.length}{t(" connections")}</span><span>{t("Design status")}</span></div></section>
 <section className="raven-panel"><h2>{t("01 · Organization and knowledge flow")}</h2><p>{t("Choose a node. Incoming and outgoing relations appear on its detail page.")}</p><MainGraph groups={groups} byId={byId} primary={primary} t={t}/></section>
 <section className="raven-panel"><h2>{t("02 · Three primary components")}</h2><div className="raven-grid three">{[['Raven AI Company',t("Organization, decisions, budget and tasks"),'components'],['Pseudo Atlas',t("Code, dependencies, hierarchy and documentation"),'pseudo'],['Memory Engine',t("Canonical records, graph and retrieval"),'memory']].map(([title,desc,id])=><Link className="raven-card" style={{'--accent':groups[byId[id][3]][2]}} key={id} to={href(id)}><h3>{title}</h3><p>{desc}</p><b>{t("Open →")}</b></Link>)}</div></section>
 <section className="raven-panel"><h2>{t("03 · Modules and AI sources")}</h2><label htmlFor="raven-search">{t("Local search of modules and documents")}</label><input id="raven-search" className="raven-search" placeholder={t("e.g. RAG, SurrealDB, token budget…")} value={query} onChange={e=>setQuery(e.target.value)}/><small>{modules.length}{t(' modules')}{q?' · '+found.length+t(" sources"):''}</small>
 {Object.entries(groups).map(([key,[num,title,color]])=>{const nodes=modules.filter(n=>n[3]===key);return nodes.length>0&&<div key={key} className="raven-group"><h3 style={{color}}>{num} · {title}</h3><div className="raven-grid">{nodes.map(n=><Link className="raven-card" style={{'--accent':color}} key={n[0]} to={href(n[0])}><span className="raven-icon">{n[4]}</span><span className="raven-id">{t("MODULE ")}{n[1]}</span><h3>{n[2]}</h3><p>{n[5]}</p><b>{t("Open →")}</b></Link>)}</div></div>})}
 {q&&<div className="raven-results"><h3>{t("Source results")}</h3>{found.map(s=><SourceLink url={s.url} key={s.path}><strong>{s.title}</strong><small>{s.path}</small></SourceLink>)}</div>}
 <p><Link to="/docs/sources/">{t("Full source library →")}</Link></p></section>
 <section className="raven-panel"><h2>{t("04 · Connection network")}</h2><label htmlFor="raven-rel">{t("Filter connections")}</label><select id="raven-rel" value={relations} onChange={e=>setRelations(e.target.value)}><option value="all">{t("All connections")}</option>{data.data.map(n=><option key={n[0]} value={n[0]}>{n[2]}</option>)}</select><div className="raven-edges">{data.edges.filter(e=>relations==='all'||e[0]===relations||e[1]===relations).map(([a,b,label,detail],i)=><article key={a+b+i}><div><Link to={href(a)}>{byId[a][2]}</Link> <span>→</span> <Link to={href(b)}>{byId[b][2]}</Link></div><b>{label}</b><p>{detail}</p></article>)}</div></section>
 <section className="raven-panel"><h2>{t("05 · One goal across the company")}</h2><p>{t("Illustrative goal and feedback paths. Not an executed test.")}</p><div className="raven-walk">{['owner','boards','budget','ceo','workshop','structure','devices','adapter','license','agent','runtime','pseudo','rollup','acquire','memory','vector','retrieval','context','queue','proof'].map((id,i)=>{const n=byId[id];return <article key={id}><span style={{color:groups[n[3]][2]}}>{String(i+1).padStart(2,'0')}</span><div><h3><Link to={href(id)}>{n[2]} →</Link></h3><p>{n[7]}</p><small>{t("Output: ")}{n[9]}</small></div></article>})}</div><p>{t("Evidence returns to coordinators; covered decisions go to the board or delegated authority; reserved decisions and results return to the human.")}</p></section>
 <section className="raven-panel"><h2>{t("06 · Original visual map")}</h2><p>{t("Selected overview of the design. The complete directed graph is in the Connection Atlas.")}</p><img className="raven-original" src={locale==="hu"?"/visual/hu/Raven-Map.svg":"/generated/Architecture/Raven-Map.svg"} alt={t("Original Raven architecture diagram")}/><h3>{t("Visual reference guides")}</h3><div className="raven-results">{sources.filter(s=>s.path.endsWith('.pdf')).map(s=><SourceLink key={s.path} url={s.url}><strong>{s.title}</strong><small>{t("Local visual source")}</small></SourceLink>)}</div></section>
 </main></Layout>
}
