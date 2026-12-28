import {test} from 'node:test';
import assert from 'node:assert/strict';
import {tileRetry} from '../../apps/web/src/map/tile-retry.ts';

/** A map that only fails and delivers tiles on command, with a clock that moves only when told. */
function bench({arrived=true}={}){
 const handlers={},asked=[],told=[],online=new EventTarget(),view={now:0,settled:true,lost:0};let timer;
 const map={on:(name,run)=>{handlers[name]=run;},getSource:id=>({basemap:{type:'vector'},drawn:{type:'geojson'}})[id],refreshTiles:(source,at)=>{asked.push({at:view.now,source,tiles:at.map(t=>`${t.z}/${t.x}/${t.y}`)});},isSourceLoaded:()=>view.settled};
 const retry=tileRetry(map,{changed:now=>told.push(now),nothing:()=>{view.lost++;},online,random:()=>.5,
  time:{now:()=>view.now,after:(ms,run)=>{const mine=timer={at:view.now+ms,run};return()=>{if(timer===mine)timer=undefined;};}}});
 const tile=(x,z=14)=>({tileID:{canonical:{x,y:1,z}}});
 const come=t=>handlers.sourcedata({sourceId:'basemap',tile:t});
 if(arrived)come(tile(0));
 return {view,retry,idle:()=>handlers.idle(),asked,told,online,tile,come,
  fail:(t,status=503)=>retry.failed({sourceId:'basemap',tile:t,error:status===null?Error('decode'):{status}}),
  leave:t=>{t.aborted=true;handlers.sourcedataabort({sourceId:'basemap',tile:t});},
  pass(ms){const end=view.now+ms;while(timer&&timer.at<=end){const {at,run}=timer;timer=undefined;view.now=Math.max(view.now,at);run();}view.now=end;}};
}

test('a lost tile is asked for again and the visitor is told nothing when it comes',()=>{
 // Without a status the answer broke off on its way.
 for(const status of [0,408,429,500,503,null]){
  const b=bench(),t=b.tile(5);
  assert.equal(b.fail(t,status),true);b.pass(999);assert.equal(b.asked.length,0);b.pass(1);
  assert.deepEqual(b.asked,[{at:1000,source:'basemap',tiles:['14/5/1']}],`status ${status}`);
  b.come(t);b.pass(60000);assert.equal(b.asked.length,1);assert.deepEqual(b.told,[]);
 }
});
test('after four retries, each later than the last, the tile is given up and Retry asks for it alone',()=>{
 const b=bench(),t=b.tile(5);b.fail(t);
 for(let i=0;i<4;i++){b.pass(20000);assert.equal(b.asked.length,i+1);assert.deepEqual(b.told,[]);b.fail(t);}
 assert.deepEqual(b.told,[true]);b.pass(60000);assert.equal(b.asked.length,4);assert.equal(b.view.lost,0);
 b.retry.again();b.pass(0);assert.deepEqual(b.told,[true,false]);assert.deepEqual(b.asked.at(-1).tiles,['14/5/1']);
 const waits=bench(),u=waits.tile(6),at=[];waits.fail(u);
 for(const wait of [1000,2000,4000,8000]){const from=waits.view.now;waits.pass(wait);at.push(waits.asked.at(-1).at-from);waits.fail(u);}
 assert.deepEqual(at,[1000,2000,4000,8000]);
});
test('a tile the server refuses for good is not asked for again',()=>{
 for(const status of [400,403]){const b=bench();b.fail(b.tile(5),status);assert.deepEqual(b.told,[true],`status ${status}`);b.pass(60000);assert.equal(b.asked.length,0);}
});
test('a tile that left the view, or belongs to the style before, is forgotten',()=>{
 const b=bench(),waiting=b.tile(5),lost=b.tile(6);b.fail(waiting);b.fail(lost,400);assert.deepEqual(b.told,[true]);
 b.leave(lost);assert.deepEqual(b.told,[true,false]);b.leave(waiting);b.pass(60000);assert.equal(b.asked.length,0);
 b.fail(b.tile(7));b.retry.clear();b.pass(60000);assert.equal(b.asked.length,0);
 b.fail(b.tile(8));b.retry.stop();b.pass(60000);b.online.dispatchEvent(new Event('online'));b.pass(60000);assert.equal(b.asked.length,0);
});
test('a connection that comes back asks at once, also for what was given up',()=>{
 const b=bench(),t=b.tile(5),lost=b.tile(6);b.fail(t,0);b.fail(lost,400);
 b.online.dispatchEvent(new Event('online'));b.pass(0);assert.deepEqual(b.asked.map(a=>[a.at,a.tiles]),[[0,['14/5/1','14/6/1']]]);
});
test('many lost tiles are asked for six at a time, and copies of one address once',()=>{
 const b=bench();for(let x=1;x<=14;x++)b.fail(b.tile(x));b.fail(b.tile(1));b.pass(5000);
 assert.deepEqual(b.asked.map(a=>[a.at,a.tiles.length]),[[1000,6],[1500,6],[2000,2]]);
 assert.equal(new Set(b.asked.flatMap(a=>a.tiles)).size,14);
});
test('the whole map is lost only when not one tile came and the last has failed three times',()=>{
 const b=bench({arrived:false}),t=b.tile(5);
 b.fail(t);assert.equal(b.retry.waiting(),true);b.pass(20000);b.fail(t);b.pass(20000);assert.equal(b.view.lost,0);
 b.view.settled=false;b.fail(t);assert.equal(b.view.lost,0,'another tile is still on its way');
 b.view.settled=true;const last=b.tile(6);b.fail(last);b.pass(20000);b.fail(last);b.pass(20000);b.fail(last);assert.equal(b.view.lost,1);assert.deepEqual(b.told,[],'never also a part');
 const other=bench({arrived:false}),only=other.tile(5);other.view.settled=false;for(let i=0;i<3;i++){other.fail(only);other.pass(20000);}
 other.idle();assert.equal(other.view.lost,0);other.view.settled=true;other.idle();other.idle();assert.equal(other.view.lost,1,'told once, when the map comes to rest');
 const some=bench({arrived:false}),u=some.tile(5);some.fail(u);some.come(some.tile(6));assert.equal(some.retry.waiting(),false);
 for(let i=0;i<4;i++){some.pass(20000);some.fail(u);}assert.equal(some.view.lost,0);assert.deepEqual(some.told,[true]);
});
test('errors that are not a tile of the base map stay with the caller',()=>{
 const b=bench();
 assert.equal(b.retry.failed({error:Error('style')}),false);
 assert.equal(b.retry.failed({sourceId:'basemap',error:Error('tilejson')}),false);
 assert.equal(b.retry.failed({sourceId:'drawn',tile:b.tile(1),error:Error('worker')}),false);
});
