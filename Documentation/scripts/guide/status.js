const PUBLIC_PR_STATES=new Set(['OPEN','DRAFT','MERGED','CLOSED','UNKNOWN']);
function safePublicBranch(value){
 return typeof value==='string'&&value.length<=100&&/^[A-Za-z0-9._/-]+$/.test(value)&&!value.includes('..')&&!value.startsWith('/')&&!value.endsWith('/')?value:null;
}
function normalizePublicPull(payload,snapshot,checkedAt){
 const fallbackState=PUBLIC_PR_STATES.has(snapshot?.state)?snapshot.state:'UNKNOWN';
 const fallbackTarget=safePublicBranch(snapshot?.target)||'UNKNOWN';
 const fallback={state:fallbackState,target:fallbackTarget,checkedAt:snapshot?.verified||null,source:'snapshot',stale:true};
 if(!payload||!Number.isInteger(snapshot?.pr)||payload.number!==snapshot.pr)return fallback;
 const target=safePublicBranch(payload.base?.ref);
 let state='UNKNOWN';
 if(payload.merged===true||typeof payload.merged_at==='string')state='MERGED';
 else if(payload.state==='open')state=payload.draft===true?'DRAFT':'OPEN';
 else if(payload.state==='closed')state='CLOSED';
 if(state==='UNKNOWN'||!target)return fallback;
 return {state,target,checkedAt:typeof checkedAt==='string'?checkedAt:null,source:'github',stale:false};
}
function applyPublicPullStatus(status,nodes,labels,repositoryUrl){
 if(!nodes.state)return;
 const stageClass=status.state==='MERGED'?'accepted':status.state==='OPEN'||status.state==='DRAFT'?'review':status.state==='CLOSED'?'closed':'unknown';
 nodes.state.textContent=labels.state(status.state);
 nodes.state.className='work-state '+status.state.toLowerCase();
 if(nodes.stage)nodes.stage.className='work-stage '+stageClass;
 if(nodes.light)nodes.light.className='work-light '+status.state.toLowerCase();
 if(nodes.target){
  nodes.target.className='work-stage '+stageClass;
  if(status.target==='UNKNOWN')nodes.target.removeAttribute('href');
  else nodes.target.href=repositoryUrl+'/tree/'+encodeURIComponent(status.target);
 }
 if(nodes.targetName)nodes.targetName.textContent=status.target;
 if(nodes.targetNote)nodes.targetNote.textContent=labels.target(status.state);
 if(nodes.checked)nodes.checked.textContent=labels.checked(status);
 if(nodes.source)nodes.source.textContent=labels.source(status);
}
if(typeof module!=='undefined')module.exports={normalizePublicPull,safePublicBranch,applyPublicPullStatus};
