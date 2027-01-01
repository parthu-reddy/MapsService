// The selected feature's mark, its camera move and the point directions use. A file of its own: they share a fake map
// and need no part of the workspace fixtures.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {HIGHLIGHT,selectionOf}=await import('../../apps/web/src/map/selection.ts');
const {applyFilters}=await import('../../apps/web/src/map/filters.ts');
const {DEFAULT_FILTERS}=await import('../../apps/web/src/map/model.ts');
const {shareReason}=await import('../../apps/web/src/map/camera.ts');
const {uncovered}=await import('../../apps/web/src/map/camera.ts'),{boundsOf,uncover,uncoverOne}=await import('../../apps/web/src/map/uncover.ts');

test('a point feature carries its own position, a line or an area none',()=>{
  const properties={feature_ref:'osm:node:2',osm_type:'node',osm_id:'2'};
  assert.deepEqual(selectionOf({sourceLayer:'pois',properties,geometry:{type:'Point',coordinates:[77.6,12.9]}},'r').at,[77.6,12.9]);
  assert.equal('at' in selectionOf({sourceLayer:'roads',properties,geometry:{type:'LineString',coordinates:[[77,12],[78,13]]}},'r'),false);
});
test('the layer filters leave the mark alone, so it never takes another feature\'s filter',()=>{
  const touched=[],layers=['roads',HIGHLIGHT+'line',HIGHLIGHT+'casing'].map(id=>({id,'source-layer':'roads'}));
  applyFilters({getStyle:()=>({layers}),getFilter:()=>['==',1,1],getLayer:()=>undefined,setLayoutProperty:id=>touched.push(id),setFilter:id=>touched.push(id)},DEFAULT_FILTERS,'',new Map());
  assert.deepEqual([...new Set(touched)],['roads']);
});
test('the box covers every position of every piece',()=>{
  assert.deepEqual(boundsOf([[[[1,5],[3,2]]],[[0,4],[2,9]]]),[[0,2],[3,9]]);
  assert.deepEqual(boundsOf([[4,6]]),[[4,6],[4,6]]);
  assert.equal(boundsOf([undefined,[]]),null);
});
// One unit per pixel; a phone with the half sheet up.
function phone(){const moves=[];return {moves,getPadding:()=>({top:84,left:0,right:0,bottom:400}),getContainer:()=>({clientWidth:390,clientHeight:800}),project:([x,y])=>({x,y}),easeTo:(o,data)=>{moves.push(o.center);assert.equal(uncovered({type:'movestart',...data}),true);}};}
test('the camera moves only for a feature with nothing of it on the free map',()=>{
  for(const box of [[[200,200],[200,200]],[[-500,300],[900,300]],[[100,380],[120,700]]]){const map=phone();uncover(map,box);assert.deepEqual(map.moves,[],JSON.stringify(box));}
  for(const [box,centre] of [[[[200,600],[200,600]],[200,600]],[[[200,390],[210,450]],[205,420]],[[[500,200],[700,300]],[600,250]],[[[200,40],[200,60]],[200,50]]]){const map=phone();uncover(map,box);assert.deepEqual(map.moves,[centre],JSON.stringify(box));}
});
test('a paused share says why, and a used location is not said to be clearable',()=>{
  const why=(state)=>shareReason({privateFocus:false,sensitiveLocation:false,locating:false,...state});
  assert.equal(why({}),'');
  assert.match(why({locating:true}),/being found/);
  assert.match(why({locating:true,sensitiveLocation:true}),/being found/);
  assert.match(why({sensitiveLocation:true}),/in this tab because your location was used\. Open the map in a new tab/);
  assert.doesNotMatch(why({sensitiveLocation:true}),/[Cc]lear/);
  assert.match(why({privateFocus:true,sensitiveLocation:true}),/private selection/);
});
test('a visitor\'s own move is not taken for the card\'s',()=>{assert.equal(uncovered({type:'movestart',originalEvent:{}}),false);});
test('of several pins the first comes into the free part of the map, unless one of them shows there',()=>{
 const none=phone();uncoverOne(none,[[200,600],[200,700]]);assert.deepEqual(none.moves,[[200,600]]);
 // Two that lie on both sides of the free part do not show, although a box around them would.
 const around=phone();uncoverOne(around,[[-300,200],[700,200]]);assert.equal(around.moves.length,1);
 for(const pins of [[],[[200,600],[200,200]]]){const map=phone();uncoverOne(map,pins);assert.equal(map.moves.length,0);}
});
