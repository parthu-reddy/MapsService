import {test} from 'node:test';
import assert from 'node:assert/strict';
import {HOME,LEVELS,historyStep,levelOf,navigate,readEntry} from '../../apps/web/src/shell/navigation.ts';
const go=(...moves)=>moves.reduce((state,move)=>navigate(state,typeof move==='string'?{type:'open',level:move}:move),HOME);
const back={type:'back'},home={type:'home'};

test('each level opens over the last one, at the height it needs, and Back returns one at a time',()=>{
  const deep=go('results','place','directions','studio');
  assert.deepEqual([levelOf(deep),deep.detent],['studio','full']);
  const once=navigate(deep,back);assert.deepEqual([levelOf(once),once.detent],['directions','half']);
  assert.deepEqual(go('results','place',back,back),HOME);
  assert.deepEqual(go('results','place',home),HOME);
});
test('Back at home does nothing, so it can leave the page',()=>{
  assert.equal(navigate(HOME,back),HOME);assert.equal(navigate(HOME,home),HOME);
});
test('opening a level that is already open returns to it instead of stacking it twice',()=>{
  assert.deepEqual(go('results','place','directions','results').stack,['home','results']);
  assert.deepEqual(go('results','home'),HOME);
});
test('opening the current level again keeps the height the visitor chose, but raises it from peek',()=>{
  const full=go('place',{type:'detent',detent:'full'});assert.equal(navigate(full,{type:'open',level:'place'}),full);
  assert.equal(go('place',{type:'detent',detent:'peek'},'place').detent,'half');
});
test('the history follows the stack: one entry per level opened, and as many steps back as levels closed',()=>{
  assert.equal(historyStep(['home'],['home']),null);
  assert.deepEqual(historyStep(['home'],['home','place']),{push:['home','place']});
  assert.deepEqual(historyStep(['home','results','place'],['home']),{back:2});
  assert.deepEqual(historyStep(['home','results','place'],['home','layers']),{push:['home','layers']});
});
test('only an entry this page could have written is restored',()=>{
  for(const level of LEVELS.slice(1))assert.deepEqual(readEntry({sheet:['home',level]}),['home',level]);
  for(const bad of [null,undefined,'home',{},{sheet:null},{sheet:[]},{sheet:['place']},{sheet:['home','home']},{sheet:['home','admin']},{sheet:['home',{}]}])assert.equal(readEntry(bad),null,JSON.stringify(bad));
  const state=go('place');assert.equal(navigate(state,{type:'restored',stack:['home','place']}),state);
  assert.deepEqual(navigate(state,{type:'restored',stack:['home']}),HOME);
});
