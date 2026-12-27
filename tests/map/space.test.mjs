import {test} from 'node:test';
import assert from 'node:assert/strict';
import {BELOW_PILL,CARD_WIDTH,EDGE,PILL_HEIGHT,freeSpace,underSheet} from '../../apps/web/src/shell/space.ts';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {keepClear,madeRoom,opening,putBack}=await import('../../apps/web/src/map/camera.ts');

const sheet=height=>({sheet:height,list:false}),list={sheet:0,list:true},nothing={sheet:0,list:false};
test('beside a card the whole height is free; its own height changes nothing',()=>{
  assert.deepEqual(freeSpace(true,sheet(900),900),{top:0,left:EDGE+CARD_WIDTH,right:0,bottom:0});
  assert.deepEqual(freeSpace(true,sheet(100),900),freeSpace(true,sheet(900),900));
  // The open list of the search bar takes the same place; with neither, the whole map is free.
  assert.deepEqual(freeSpace(true,list,900),freeSpace(true,sheet(900),900));
  assert.deepEqual(freeSpace(true,nothing,900),{top:0,left:0,right:0,bottom:0});
});
test('over a bottom sheet the free part ends at the sheet, but never above the middle of the screen',()=>{
  assert.ok(BELOW_PILL>EDGE+PILL_HEIGHT);
  assert.deepEqual(freeSpace(false,sheet(112),800),{top:BELOW_PILL,left:0,right:0,bottom:112});
  assert.equal(freeSpace(false,sheet(400),800).bottom,400);
  assert.equal(freeSpace(false,sheet(792),800).bottom,400);
  assert.equal(freeSpace(false,nothing,800).bottom,0);
});
test('under a phone\'s open list the lower half is free',()=>{
  assert.deepEqual(freeSpace(false,list,800),{top:400,left:0,right:0,bottom:0});
});
test('a place is under the sheet below the free part of a phone, or beside the card of a wide screen',()=>{
  const bottom=freeSpace(false,sheet(400),800),card=freeSpace(true,sheet(400),800);
  // Half a pin (16) and the source line (24) above the sheet's edge at 400.
  assert.equal(underSheet({x:200,y:361},bottom,800),true);assert.equal(underSheet({x:200,y:360},bottom,800),false);
  assert.equal(underSheet({x:EDGE+CARD_WIDTH+15,y:100},card,800),true);assert.equal(underSheet({x:EDGE+CARD_WIDTH+16,y:790},card,800),false);
});

// A flat map of one unit per pixel, whose centre is drawn in the middle of its free part, as MapLibre does. Like
// MapLibre it works with the size it last measured, which its container can already have left behind.
function flatMap(from={lng:0,lat:0}){
  const box={clientWidth:1000,clientHeight:800},calls=[],resizes=[];let size={...box},centre=from,pad={top:0,left:0,right:0,bottom:0};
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
test('what is remembered or shared under a card opens as the same picture without it',()=>{
  const bare={top:84,left:0,right:0,bottom:0};
  for(const covered of [{top:84,left:0,right:0,bottom:400},{top:0,left:396,right:0,bottom:0}]){
    const map=flatMap();let given=keepClear(map,bare,null);const before=at(map,700,300);
    given=keepClear(map,covered,given);
    const kept=opening(map,{lon:map.centre().lng,lat:map.centre().lat,zoom:16,bearing:0,pitch:0,theme:'light'},bare);
    // The next page: a new map at the view that was kept, with nothing over it.
    const next=flatMap({lng:kept.lon,lat:kept.lat});keepClear(next,bare,null);
    assert.deepEqual(at(next,700,300),before);
  }
});
test('a kept picture comes back the same under another card than it was kept under',()=>{
  const bare={top:0,left:0,right:0,bottom:0},card={top:0,left:396,right:0,bottom:0};
  for(const [then,now] of [[bare,card],[card,bare],[card,card]]){
    const map=flatMap();let given=keepClear(map,bare,null);given=keepClear(map,then,given);
    const before=at(map,700,300),{lng:lon,lat}=map.centre(),kept={view:{lon,lat,zoom:16,bearing:0,pitch:0,theme:'light'},space:then};
    // A private place is shown, and another card opens over it.
    map.jumpTo({padding:then,center:{lng:5000,lat:900}});given=keepClear(map,now,given);
    given=putBack(map,kept,given);
    assert.deepEqual(at(map,700,300),before);assert.deepEqual(map.getPadding(),now);
  }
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
