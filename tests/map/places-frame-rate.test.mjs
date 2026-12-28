// The pure parts of the frame-rate measurement with 200 places. The frame counting itself is tested in ux-baseline.test.mjs.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {CASES,CENTRE,PLACES,judgeHeld,onScreen,options,verdict} from '../../scripts/testing/places_frame_rate.mjs';

const runs=(change={})=>CASES.flatMap(c=>['pan','zoom','rotate'].map(gesture=>({case:c.id,gesture,round:1,ok:true,message:'measured',fps:60,...(change[c.id+' '+gesture]??{})})));
test('one slow judged run fails the measurement; the cases for information do not',()=>{
  assert.equal(verdict(runs()).passed,true);
  assert.equal(verdict(runs({'food pan':{fps:55}})).passed,true);
  assert.match(verdict(runs({'food pan':{fps:54.9}})).problems.join(),/food pan round 1: 54\.9/);
  assert.equal(verdict(runs({'food-slow pan':{fps:20},'control pan':{fps:20}})).passed,true);
});
test('a failed or missing run is never dropped',()=>{
  assert.match(verdict(runs({'control zoom':{ok:false,message:'broken'}})).problems.join(),/control zoom round 1: broken/);
  assert.match(verdict(runs().slice(1)).problems.join(),/control pan: not measured/);
});
test('a run without its 200 places is no measurement',()=>{
  assert.equal(judgeHeld({ok:true},PLACES,PLACES).ok,true);
  assert.deepEqual(judgeHeld({ok:true},199,PLACES),{ok:false,message:'199 places held, not 200'});
  assert.equal(judgeHeld({ok:true},3,0).ok,false);
});
test('places in view are counted by the size of the map',()=>{
  const [lon,lat]=CENTRE,degrees=pixels=>pixels*360/(512*2**14),size={width:1280,height:1000};
  assert.equal(onScreen([[lon,lat],[lon+degrees(639),lat],[lon+degrees(641),lat],[lon,lat+.03]],CENTRE,14,size),2);
});
test('refuses bad options',()=>{
  for(const bad of [[],['--origin','http://maps.example.test','--out','x'],['--origin','https://maps.example.test','--out','x','--rounds','9']])assert.throws(()=>options(bad));
});
