'use strict';
const assert = require('node:assert/strict');
const {normalizePublicPull, safePublicBranch} = require('../Documentation/scripts/guide/status.js');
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
console.log('Public PR status normalization checks passed.');
