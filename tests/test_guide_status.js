'use strict';
const assert = require('node:assert/strict');
const {normalizePublicPull, safePublicBranch, applyPublicPullStatus} = require('../Documentation/scripts/guide/status.js');
const snapshot = {pr:8, state:'MERGED', target:'experimental', verified:'2026-12-27'};
const pull = (overrides={}) => ({number:8, state:'open', draft:false, merged:false, merged_at:null, base:{ref:'experimental'}, ...overrides});

assert.deepEqual(normalizePublicPull(pull(), snapshot, '2026-12-27 12:00'), {
  state:'OPEN', target:'experimental', checkedAt:'2026-12-27 12:00', source:'github', stale:false
});
assert.equal(normalizePublicPull(pull({draft:true}),snapshot).state,'DRAFT');
assert.equal(normalizePublicPull(pull({state:'closed',merged:true,merged_at:'2026-12-27'}),snapshot).state,'MERGED');
assert.equal(normalizePublicPull(pull({state:'closed',merged:false}),snapshot).state,'CLOSED');
for (const payload of [null, pull({number:9}), pull({base:{ref:'bad branch'}}), pull({state:'mystery'})]) {
  const result=normalizePublicPull(payload,snapshot);
  assert.equal(result.source,'snapshot');
  assert.equal(result.stale,true);
  assert.equal(result.state,'MERGED');
  assert.equal(result.target,'experimental');
}
assert.equal(safePublicBranch('release/v1.0'),'release/v1.0');
for (const value of ['../main','a/../b','/main','main/','main?x','']) assert.equal(safePublicBranch(value),null);

const icon={kind:'svg-icon'};
const targetName={textContent:'experimental'};
const targetNote={textContent:'Merged into'};
const target={children:[icon,targetName,targetNote],href:'',className:'work-stage'};
Object.defineProperty(target,'textContent',{set(){this.children=[];}});
const state={textContent:'Merged',className:'work-state'};
const stage={className:'work-stage'};
const nodes={state,target,targetName,targetNote,stage,light:{className:''},checked:{textContent:''},source:{textContent:''}};
const labels={state:s=>s,target:s=>'target '+s,checked:s=>s.checkedAt,source:s=>s.source};
const live=normalizePublicPull(pull(),snapshot,'2026-12-27 12:00');
applyPublicPullStatus(live,nodes,labels,'https://github.com/NoranBits/Raven-AI-Company');
assert.deepEqual(target.children,[icon,targetName,targetNote]);
assert.equal(targetName.textContent,'experimental');
assert.equal(targetNote.textContent,'target OPEN');
assert.equal(target.href,'https://github.com/NoranBits/Raven-AI-Company/tree/experimental');
assert.equal(state.textContent,'OPEN');
const fallback=normalizePublicPull(null,snapshot);
applyPublicPullStatus(fallback,nodes,labels,'https://github.com/NoranBits/Raven-AI-Company');
assert.deepEqual(target.children,[icon,targetName,targetNote]);
assert.equal(targetName.textContent,'experimental');
assert.equal(targetNote.textContent,'target MERGED');
assert.equal(target.className,'work-stage accepted');
console.log('Public PR status normalization checks passed.');
