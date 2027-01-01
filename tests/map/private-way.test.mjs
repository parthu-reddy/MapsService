import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {act,component,createElement,mount} from './live.mjs';
const react=createRequire(new URL('../../apps/web/package.json',import.meta.url))('react');
const [{SessionProvider},{useTasks},{useRouteMap},{BY_CARD}]=await Promise.all(['Session.tsx','shell/useTasks.ts','directions/useRouteMap.ts','map/camera.ts'].map(component));

test('S-229 the way to a private point keeps the public view first; the way to a public place does not',async t=>{
 t.mock.method(globalThis,'fetch',async()=>new Response(JSON.stringify({available:false,authenticated:false,mfa:false})));
 let tasks,kept=0;const opened=[],nothing=()=>{};
 function Page(){tasks=useTasks({scope:'india',instance:null,location:{at:()=>null},selected:{selection:null,setSearch:nothing,unchoose:nothing},camera:{beginPrivateFocus:()=>{kept++;}},navigation:{open:level=>opened.push(level),stack:['home','booking']},pin:null,dropPinAt:nothing,removePin:nothing});return null;}
 const page=await mount(()=>createElement(SessionProvider,null,createElement(Page)),{});t.after(page.end);
 const way=saved=>({endpoint:{label:'Asha Rao',id:'coordinate',point:[77.6,12.9],saved},destination:true,sequence:1});
 await act(async()=>tasks.directions(way(undefined)));assert.equal(kept,0);
 await act(async()=>tasks.directions(way(true)));assert.equal(kept,1);
 await act(async()=>tasks.directionsToPlace({label:'Home',point:[77.6,12.9]}));assert.equal(kept,2);assert.deepEqual(opened,Array(3).fill('directions'));
});
test('a route that comes into view is not a move of the visitor',async t=>{
 const sources=new Map(),fits=[],map={isStyleLoaded:()=>true,getSource:id=>sources.get(id),addSource:id=>sources.set(id,{setData(){}}),addLayer(){},on(){},off(){},fitBounds:(_,__,data)=>fits.push(data)};
 const route={id:'r',requested_locations:[],legs:[{coordinates:[[77.6,12.9],[77.7,13]],maneuvers:[]}],coordinates:[[77.6,12.9],[77.7,13]]},set={id:'s',routes:[route]};
 function Way(){useRouteMap(map,set,0,null,()=>{});return react.createElement('i');}
 const page=await mount(Way,{});t.after(page.end);
 assert.deepEqual(fits,[BY_CARD]);
});
