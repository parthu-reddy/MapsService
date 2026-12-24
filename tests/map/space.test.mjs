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

// A flat map of one unit per pixel, whose centre is drawn in the middle of its free part, as MapLibre does. Like
// MapLibre it works with the size it last measured, which its container can already have left behind.
function flatMap(padding={}){
  const box={clientWidth:1000,clientHeight:800},calls=[],resizes=[];let size={...box},centre={lng:0,lat:0},pad={top:0,left:0,right:0,bottom:0,...padding};
  const middle=()=>[(pad.left+size.clientWidth-pad.right)/2,(pad.top+size.clientHeight-pad.bottom)/2];
  return {calls,resizes,box,centre:()=>centre,getPadding:()=>pad,getContainer:()=>box,resize(data){size={...box};resizes.push(data);},
    unproject:([x,y])=>{const [cx,cy]=middle();return {lng:centre.lng+x-cx,lat:centre.lat+y-cy};},
    jumpTo(o,data){calls.push(data);centre=o.center??centre;pad=o.padding;}};
}
const at=(map,x,y)=>map.unproject([x,y]);
test('the picture stays still when the free part changes, and the centre is then the middle of it',()=>{
  const map=flatMap(),before=at(map,700,300);let given=keepClear(map,map.getPadding(),null);assert.equal(map.calls.length,0);
  keepClear(map,{top:84,left:0,right:0,bottom:400},given);
  assert.deepEqual(at(map,700,300),before);assert.deepEqual(map.centre(),{lng:0,lat:-158});
  keepClear(map,{top:0,left:396,right:0,bottom:0},given);
  assert.deepEqual(at(map,700,300),before);
});
test('a map that was just built keeps its centre, which moves into the free part',()=>{
  const map=flatMap();keepClear(map,{top:0,left:396,right:0,bottom:0},null);
  assert.deepEqual(map.centre(),{lng:0,lat:0});assert.deepEqual(at(map,698,400),{lng:0,lat:0});
});
test('making room is told apart from a visitor\'s move, and the same room moves nothing',()=>{
  const map=flatMap();let given=keepClear(map,{top:0,left:0,right:0,bottom:0},null);assert.equal(map.calls.length,0);
  given=keepClear(map,{top:84,left:0,right:0,bottom:112},given);keepClear(map,{top:84,left:0,right:0,bottom:112},given);
  assert.equal(map.calls.length,1);assert.equal(madeRoom({type:'movestart',...map.calls[0]}),true);
  assert.equal(madeRoom({type:'movestart',originalEvent:{}}),false);
});
test('a window made narrow shows the same place, in the free part of the new shape',()=>{
  const map=flatMap();let given=keepClear(map,{top:0,left:396,right:0,bottom:0},null);
  map.box.clientWidth=400;given=keepClear(map,{top:84,left:0,right:0,bottom:400},given);
  assert.deepEqual(map.centre(),{lng:0,lat:0});assert.deepEqual(at(map,200,242),{lng:0,lat:0});
  assert.equal(map.resizes.length,1);assert.equal(madeRoom({type:'movestart',...map.resizes[0]}),true);
  // From then on the size is known again, and the picture stays still.
  const before=at(map,100,200);keepClear(map,{top:84,left:0,right:0,bottom:112},given);
  assert.deepEqual(at(map,100,200),before);assert.equal(map.resizes.length,1);
});
