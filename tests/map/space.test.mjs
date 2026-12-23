import {test} from 'node:test';
import assert from 'node:assert/strict';
import {BELOW_PILL,CARD_WIDTH,EDGE,PILL_HEIGHT,freeSpace,underSheet} from '../../apps/web/src/shell/space.ts';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {keepClear,madeRoom}=await import('../../apps/web/src/map/camera.ts');

test('beside a card the whole height is free; its own height changes nothing',()=>{
  assert.deepEqual(freeSpace(true,900,900),{top:0,left:EDGE+CARD_WIDTH,right:0,bottom:0});
  assert.deepEqual(freeSpace(true,100,900),freeSpace(true,900,900));
});
test('over a bottom sheet the free part ends at the sheet, but never above the middle of the screen',()=>{
  assert.ok(BELOW_PILL>EDGE+PILL_HEIGHT);
  assert.deepEqual(freeSpace(false,112,800),{top:BELOW_PILL,left:0,right:0,bottom:112});
  assert.equal(freeSpace(false,400,800).bottom,400);
  assert.equal(freeSpace(false,792,800).bottom,400);
});

test('a place is under the sheet below the free part of a phone, or beside the card of a wide screen',()=>{
  const bottom=freeSpace(false,400,800),card=freeSpace(true,400,800);
  // Half a pin (16) and the source line (24) above the sheet's edge at 400.
  assert.equal(underSheet({x:200,y:361},bottom,800),true);assert.equal(underSheet({x:200,y:360},bottom,800),false);
  assert.equal(underSheet({x:EDGE+CARD_WIDTH+15,y:100},card,800),true);assert.equal(underSheet({x:EDGE+CARD_WIDTH+16,y:790},card,800),false);
});

// A flat map of one unit per pixel, whose centre is drawn in the middle of its free part, as MapLibre does.
function flatMap(padding={}){
  const size={clientWidth:1000,clientHeight:800},calls=[];let centre={lng:0,lat:0},pad={top:0,left:0,right:0,bottom:0,...padding};
  const middle=()=>[(pad.left+size.clientWidth-pad.right)/2,(pad.top+size.clientHeight-pad.bottom)/2];
  return {calls,getPadding:()=>padding.top===undefined&&!calls.length?{}:pad,getContainer:()=>size,centre:()=>centre,
    unproject:([x,y])=>({lng:centre.lng+x-middle()[0],lat:centre.lat+y-middle()[1]}),
    jumpTo(options,data){calls.push(data);if(options.center)centre=options.center;pad=options.padding;}};
}
const at=(map,x,y)=>map.unproject([x,y]);
test('the picture stays still when the free part changes, and the centre is then the middle of it',()=>{
  const map=flatMap(),before=at(map,700,300);
  keepClear(map,{top:84,left:0,right:0,bottom:400},false);
  assert.deepEqual(at(map,700,300),before);assert.deepEqual(map.centre(),{lng:0,lat:-158});
  keepClear(map,{top:0,left:396,right:0,bottom:0},false);
  assert.deepEqual(at(map,700,300),before);
});
test('a map that was just built keeps its centre, which moves into the free part',()=>{
  const map=flatMap();keepClear(map,{top:0,left:396,right:0,bottom:0},true);
  assert.deepEqual(map.centre(),{lng:0,lat:0});assert.deepEqual(at(map,698,400),{lng:0,lat:0});
});
test('making room is told apart from a visitor\'s move, and the same room moves nothing',()=>{
  const map=flatMap();keepClear(map,{top:0,left:0,right:0,bottom:0},true);assert.equal(map.calls.length,0);
  keepClear(map,{top:84,left:0,right:0,bottom:112},false);keepClear(map,{top:84,left:0,right:0,bottom:112},false);
  assert.equal(map.calls.length,1);assert.equal(madeRoom({type:'movestart',...map.calls[0]}),true);
  assert.equal(madeRoom({type:'movestart',originalEvent:{}}),false);
});
