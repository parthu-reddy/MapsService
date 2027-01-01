import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
const REACT='data:text/javascript,export const useCallback=0,useEffect=0,useMemo=0,useRef=0,useState=0,createElement=0,forwardRef=f=>f,createContext=()=>({}),useContext=0;export default {};';
registerHooks({resolve(s,c,next){
 if(s==='react'&&c.parentURL?.includes('/apps/web/src/'))return {url:REACT,shortCircuit:true};
 return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);
}});
const {MOST,WAIT_MS,askedBox,createPlaces,placeFeatures,placesIn,placesWanted}=await import('../../apps/web/src/map/places-in-view.ts');
const {ownPlaces,placeAt}=await import('../../apps/web/src/map/usePlacesInView.ts');

const place=(id,group='homes',point=[77.605,12.975])=>({id:'osm:node:'+id,label:'Place '+id,secondary:'',category:'building:apartments',group,point});
const view=(over={})=>({box:[77.601,12.971,77.609,12.979],zoom:16,groups:[],...over});
const flush=()=>new Promise(setImmediate);
/** Each request is held until the test answers it. */
function keeper(t){
 t.mock.timers.enable({apis:['setTimeout']});
 const asked=[],states=[];
 const box=createPlaces({onChange:state=>states.push(state),ask:(params,signal)=>new Promise((resolve,reject)=>asked.push({params,signal,resolve,reject}))});
 return {asked,states,look:v=>box.look(v),retry:v=>box.retry(v),now:()=>states.at(-1),ids:()=>states.at(-1).places.map(p=>p.id.slice(9)),
  rest:async(ms=WAIT_MS)=>{t.mock.timers.tick(ms);await flush();},
  answer:async(i,places,total=places.length)=>{asked[i].resolve({places,total});await flush();}};
}

test('the box asked for holds the whole view, says no more than a hundredth of a degree, and ends where the server does',()=>{
 assert.deepEqual(askedBox([77.601,12.971,77.609,12.979]),[77.6,12.97,77.61,12.98]);
 assert.deepEqual(askedBox([77.6,12.97,77.61,12.98]),[77.6,12.97,77.61,12.98]);
 assert.deepEqual(askedBox([-.001,-.001,.001,.001]),[-.01,-.01,.01,.01]);
 for(let i=0;i<200;i++){
  const w=68+i*.137,s=6+i*.129,v=[w,s,w+.0301,s+.0207],box=askedBox(v);
  assert.ok(box[0]<=v[0]&&box[1]<=v[1]&&box[2]>=v[2]&&box[3]>=v[3],String(v));assert.ok(box[2]-box[0]<.051&&box[3]-box[1]<.041,String(v));
 }
 assert.deepEqual(askedBox([77,12,77.25,12.25]),[77,12,77.25,12.25]);
 assert.equal(askedBox([77,12,77.251,12.1]),null);assert.equal(askedBox([NaN,12,77,13]),null);
});
test('our places are wanted from street level on, and with a choice at any zoom',()=>{
 assert.deepEqual([placesWanted(14.9,[]),placesWanted(15,[]),placesWanted(5,['homes'])],[false,true,true]);
});
test('a moving map asks nothing; at rest it asks once, for the box, and names the groups only when some are chosen',async t=>{
 const k=keeper(t);
 for(let i=0;i<5;i++){k.look(view());await k.rest(WAIT_MS-1);}
 assert.equal(k.asked.length,0);await k.rest(1);assert.equal(k.asked.length,1);
 assert.deepEqual([...k.asked[0].params],[['bbox','77.6,12.97,77.61,12.98'],['limit',String(MOST)],['lang','en']]);
 k.look(view({groups:['homes','food']}));await k.rest(0);assert.equal(k.asked[1].params.get('groups'),'homes,food');
});
test('a small move inside an answered box asks nothing, unless the answer was cut',async t=>{
 const k=keeper(t);
 k.look(view({box:[77.601,12.971,77.619,12.979]}));await k.rest();await k.answer(0,[place(1)]);
 k.look(view());await k.rest();assert.equal(k.asked.length,1);
 k.look(view({box:[77.621,12.971,77.639,12.979]}));await k.rest();await k.answer(1,[place(2)],900);assert.equal(k.now().more,true);
 // A cut answer keeps the most important of a wide view; a closer one can hold others.
 k.look(view({box:[77.621,12.971,77.629,12.979]}));await k.rest();assert.equal(k.asked.length,3);
});
test('a late answer for an older view or choice changes nothing',async t=>{
 const k=keeper(t);
 k.look(view());await k.rest();k.look(view({groups:['homes']}));await k.rest(0);
 assert.equal(k.asked[0].signal.aborted,true);
 await k.answer(1,[place(2)]);const states=k.states.length;await k.answer(0,[place(1,'food')]);
 assert.deepEqual(k.ids(),['2']);assert.equal(k.states.length,states);
 k.look(view({box:[77.7,12.9,77.71,12.91],groups:['homes']}));await k.rest();k.look(view({groups:['food']}));k.asked[2].reject(Error('late'));await flush();
 assert.equal(k.now().problem,'');
});
test('a new choice takes the others off the map at once; what is shown stays while the map moves',async t=>{
 const k=keeper(t);
 k.look(view());await k.rest();await k.answer(0,[place(1),place(2,'food')]);
 k.look(view({groups:['homes']}));assert.deepEqual(k.ids(),['1']);assert.equal(k.now().known,false);
 await k.rest(0);await k.answer(1,[place(1),place(3)]);assert.deepEqual(k.ids(),['1','3']);
 k.look(view({box:[77.7,12.9,77.71,12.91],groups:['homes']}));await k.rest();assert.deepEqual(k.ids(),['1','3']);
});
test('a view that is too wide says so; a failure keeps what is there, and can be asked again',async t=>{
 const k=keeper(t),wide={box:[77,12,78,13],zoom:9};
 k.look(view({...wide,groups:['homes']}));await k.rest();assert.deepEqual([k.now().problem,k.asked.length],['zoom',0]);
 k.look(view({groups:['homes']}));await k.rest();await k.answer(0,[place(1)]);
 k.look(view({box:[77.7,12.9,77.71,12.91],groups:['homes']}));await k.rest();k.asked[1].reject(Error('busy'));await flush();
 assert.equal(k.now().problem,'failed');assert.deepEqual(k.ids(),['1']);
 k.retry(view({box:[77.7,12.9,77.71,12.91],groups:['homes']}));await k.rest();await k.answer(2,[place(4)]);
 assert.deepEqual([k.now().problem,k.ids()],['',['4']]);
 k.look(view(wide));assert.deepEqual([k.now().problem,k.ids()],['',[]]);
});
test('only what is on screen is counted, and the chosen place is drawn once, by its card',()=>{
 const places=[place(1),place(2,'food',[77.7,12.9])];
 assert.deepEqual(placesIn(places,[77.6,12.97,77.61,12.98]).map(p=>p.id),['osm:node:1']);
 assert.deepEqual(placeFeatures(places,'osm:node:1').map(f=>[f.properties.id,f.properties.group,f.properties.order]),[['osm:node:2','food',1]]);
});
test('the map\'s own icons stand in until ours are there or when they fail, and never beside a choice',()=>{
 const state=(known,problem='')=>({places:[],groups:[],problem,known,more:false});
 assert.deepEqual([ownPlaces(state(false),[]),ownPlaces(state(true),[]),ownPlaces(state(true,'failed'),[])],[true,false,true]);
 for(const s of [state(false),state(true),state(false,'failed'),state(false,'zoom')])assert.equal(ownPlaces(s,['homes']),false);
});
test('a press finds the mark or the dot under the finger',()=>{
 const asked=[],map=(layers,hit)=>({getLayer:id=>layers.includes(id),queryRenderedFeatures:(box,o)=>{asked.push([box,o.layers]);return hit;}});
 assert.equal(placeAt(map([],[]),{x:1,y:1}),null);assert.equal(asked.length,0);
 assert.equal(placeAt(map(['places-in-view','places-in-view-dots'],[{properties:{id:'osm:node:1'}}]),{x:50,y:60}),'osm:node:1');
 assert.deepEqual(asked[0],[[[44,54],[56,66]],['places-in-view','places-in-view-dots']]);
 assert.equal(placeAt(map(['places-in-view'],[]),{x:1,y:1}),null);
});
