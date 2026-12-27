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
if(typeof module!=='undefined')module.exports={normalizePublicPull,safePublicBranch};
