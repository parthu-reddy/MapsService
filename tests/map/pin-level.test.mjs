import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {officeName,splitOffices,neighboursMessage,pointMessage}=await import('../../apps/web/src/search/pin.ts');

test('the first five offices are listed and the rest folded away, each by its best known name',()=>{
 const offices=Array.from({length:7},(_,i)=>({name:'Office '+i}));
 assert.deepEqual(splitOffices(offices),{first:offices.slice(0,5),rest:offices.slice(5)});
 assert.deepEqual(splitOffices(offices.slice(0,5)).rest,[]);
 assert.deepEqual([{name:'MG Road',source_office_id:'7'},{source_office_id:'7'},{}].map(officeName),['MG Road','7','Office name unknown']);
});
test('a lookup says missing coverage before it says anything about matches',()=>{
 const said=(state,count)=>pointMessage({state,ambiguous:count>1,matches:Array(count).fill({})});
 assert.equal(said('INCOMPLETE_DATASET',2),'Postal coverage is incomplete. Additional boundaries may exist.');
 assert.equal(said('OUT_OF_COVERAGE',0),'This point is outside supported postal coverage.');
 assert.equal(said('AMBIGUOUS_MATCH',2),'This point matches multiple postal boundaries. No unique address is inferred.');
 assert.equal(said('COMPLETE_EMPTY',0),'No postal boundary matches this point in the complete release.');
 assert.equal(said('MATCH',1),'One postal boundary matches this point. This does not establish an address.');
 assert.equal(neighboursMessage('COMPLETE_EMPTY'),'No exact neighbours in this complete postal release.');
 assert.equal(neighboursMessage('COMPLETE'),'Postal boundary and exact neighbours loaded.');
});
