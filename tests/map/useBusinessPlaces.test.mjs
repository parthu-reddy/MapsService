import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
// Both layers run here as the page runs them, over a small stand-in for React that draws again after each change, and over a
// map that keeps what it is given.
const REACT=`data:text/javascript,${encodeURIComponent(`
let cells=[],at=0,queued=false,body=()=>{},result;
const same=(a,b)=>a&&b&&a.length===b.length&&a.every((v,i)=>Object.is(v,b[i]));
const cell=make=>cells[at++]??=make();
export const useRef=v=>cell(()=>({current:v})).valueOf();
export const useState=v=>{const c=cells[at++]??={v:typeof v==='function'?v():v};c.set??=next=>{const to=typeof next==='function'?next(c.v):next;if(!Object.is(to,c.v)){c.v=to;queued=true;}};return [c.v,c.set];};
export const useMemo=(f,d)=>{const c=cells[at++]??={};if(!same(c.d,d)){c.d=d;c.v=f();}return c.v;};
export const useCallback=(f,d)=>useMemo(()=>f,d);
export const useEffect=(f,d)=>{const c=cells[at++]??={effect:true};c.due=!same(c.d,d);c.d=d;c.f=f;};
export const render=next=>{if(next)body=next;let rounds=0;do{queued=false;at=0;result=body();const due=cells.filter(c=>c.effect&&c.due);for(const c of due){c.due=false;c.end?.();}for(const c of due)c.end=c.f()||undefined;if(++rounds>50)throw Error('it draws for ever');}while(queued);return result;};
export const reset=()=>{for(const c of cells)c.end?.();cells=[];queued=false;};
export const pending=()=>queued;
export const createElement=0,forwardRef=f=>f,createContext=()=>({}),useContext=0;export default {};`)}`;
registerHooks({resolve(s,c,next){
 if(s==='react'&&c.parentURL?.includes('/apps/web/src/'))return {url:REACT,shortCircuit:true};
 return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);
},load(url,c,next){const loaded=next(url,c);return url.endsWith('/map/business-places.ts')?{...loaded,source:String(loaded.source).replaceAll('import.meta.env','({BASE_URL:"/"})')}:loaded;}});
const react=await import(REACT);
const {FRESH_MS,GONE_MS,NAME_WAIT_MS,NoBusinessPlaces,checkBusinessPage,createBusinessPlaces,createNamedPlaces,linkedTo,oursFor}=await import('../../apps/web/src/map/business-places.ts');
const {WAIT_MS}=await import('../../apps/web/src/map/places-in-view.ts');
const {businessAt,openGroup,useBusinessPlaces}=await import('../../apps/web/src/map/useBusinessPlaces.ts');
const {placeAt,usePlacesInView}=await import('../../apps/web/src/map/usePlacesInView.ts');
const {businessImages}=await import('../../apps/web/src/map/business-images.ts');

const uuid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const ours=(n,over={})=>({id:uuid(n),kind:'SERVICE',name:'Ours '+n,categories:['PLUMBER'],point:[77.605,12.975],time_zone:'Asia/Kolkata',hours:[],...over});
const open=n=>({id:'osm:node:'+n,label:'Open '+n,secondary:'',category:'shop:hardware',group:'shops',point:[77.605,12.975]});
const page=(...places)=>({places,total:places.length,state:'current'});
const flush=async()=>{for(let i=0;i<8;i++)await new Promise(setImmediate);};

/** A map with layers, sources and a view, and the page with both hooks over it. */
function world(t){
 t.mock.timers.enable({apis:['setTimeout']});
 Object.assign(globalThis,{document:{documentElement:{},createElement:()=>({getContext:()=>null})},getComputedStyle:()=>({getPropertyValue:()=>'#123'})});
 const layers=[],sources=new Map(),listeners=new Map(),history=[],asked=[],canvas={style:{}};
 const names=id=>sources.get(id)?.data.features.map(f=>f.properties.name)??[];
 const map={
  getSource:id=>sources.get(id),getLayer:id=>layers.find(l=>l.id===id),getLayoutProperty:()=>undefined,setPaintProperty(id,name,to){const layer=layers.find(l=>l.id===id);layer.paint={...layer.paint,[name]:to};},setLayoutProperty(){},hasImage:()=>true,addImage(){},getCanvas:()=>canvas,
  addSource(id,{data}){sources.set(id,{data,setClusterOptions(o){this.gathered=o.cluster;},setData(next){this.data=next;history.push([names('business-places'),names('places-in-view')]);}});},
  addLayer(layer,before){const at=before?layers.findIndex(l=>l.id===before):layers.length;assert.ok(at>=0);layers.splice(at,0,layer);},
  on(event,id,run){const key=typeof id==='string'?event+id:event;(listeners.get(key)??listeners.set(key,new Set()).get(key)).add(run??id);},
  off(event,id,run){listeners.get(typeof id==='string'?event+id:event)?.delete(run??id);},
  view:[77.601,12.971,77.609,12.979],zoom:16,getZoom(){return this.zoom;},
  getBounds(){const [w,s,e,n]=this.view;return {getWest:()=>w,getSouth:()=>s,getEast:()=>e,getNorth:()=>n};},
 };
 t.mock.method(globalThis,'fetch',(url,{signal,...options})=>new Promise((resolve,reject)=>{asked.push({url:String(url),options,signal,resolve,reject});signal.addEventListener('abort',()=>reject(signal.reason));}));
 const at={groups:[],chosen:null,live:null,ready:map,theme:'light'},styled={current:map},release={fetch:(_,path,signal)=>fetch('open:'+path,{signal})};
 let shown;
 const frames=[],draw=()=>{shown=react.render(()=>{
  const mine=useBusinessPlaces({map:at.ready,styled,available:true,groups:at.groups,chosen:at.chosen,live:at.live,theme:at.theme});
  return {mine,others:usePlacesInView({map:at.ready,styled,release,available:true,groups:at.groups,chosen:null,linked:mine.linked,faded:!!at.live,theme:at.theme})};
 });frames.push([...names('business-places'),...names('places-in-view')]);};
 const settle=async()=>{await flush();if(react.pending())draw();await flush();};
 const answer=async(which,body,status=200)=>{const q=asked.findLast(q=>q.url.includes(which)&&!q.done);q.done=true;q.resolve(new Response(JSON.stringify(body),{status}));await settle();};
 t.after(()=>{react.reset();delete globalThis.document;delete globalThis.getComputedStyle;});
 draw();
 return {map,at,layers,history,frames,asked,draw,settle,answer,names,shown:()=>shown,questions:which=>asked.filter(q=>q.url.includes(which)),
  fire:async event=>{for(const run of [...listeners.get(event)??[]])run();await settle();},
  rest:async(ms=WAIT_MS)=>{t.mock.timers.tick(ms);await settle();},
  ours:async(...places)=>answer('map-places',page(...places)),
  open:async(...places)=>answer('open:',{release:RELEASE,places,total:places.length})};
}
const RELEASE={release_id:uuid(1),index_release:'sha256:'+'a'.repeat(64),source_id:'s',source_sha256:'b'.repeat(64),prepared_sha256:'c'.repeat(64),coverage_release_id:uuid(2),source_effective_at:null,production_admitted:false};

test('S-237 both sources are asked at once for the same rounded box, each has its own layer, ours on top, also after a new style',async t=>{
 const w=world(t);await w.rest();
 assert.equal(w.asked.length,2);
 for(const q of w.asked)assert.equal(new URL(q.url.replace('open:','http://x/'),'http://x').searchParams.get('bbox'),'77.6,12.97,77.61,12.98');
 const [mine]=w.questions('map-places');assert.match(mine.url,/^\/api\/v1\/marketplace\/map-places\?/);assert.deepEqual([mine.options.credentials,mine.options.referrerPolicy],['omit','no-referrer']);
 await w.ours(ours(1));await w.open(open(1));
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[['Ours 1'],['Open 1']]);
 const order=()=>w.layers.map(l=>l.source);
 assert.deepEqual(order(),['places-in-view','places-in-view','business-places','business-places','business-places','business-places']);
 w.layers.length=0;w.map.getSource=(get=>id=>w.layers.some(l=>l.source===id)?get(id):undefined)(w.map.getSource);
 await w.fire('style.load');
 assert.deepEqual(order(),['places-in-view','places-in-view','business-places','business-places','business-places','business-places']);assert.deepEqual(w.names('business-places'),['Ours 1']);
});
test('S-237 a press finds ours before the open place beneath it',()=>{
 const hits={'business-places':uuid(1),'places-in-view':'osm:node:1'},map={getLayer:()=>true,queryRenderedFeatures:(_,{layers})=>layers.filter(l=>hits[l]).map(l=>({properties:{id:hits[l]}}))};
 assert.equal(businessAt(map,{x:5,y:5}),uuid(1));assert.equal(placeAt(map,{x:5,y:5}),'osm:node:1');
 assert.equal(businessAt({...map,getLayer:()=>null},{x:5,y:5}),null);
});
test('S-238 the open places are there while ours are late, and ours join without anything going away in between',async t=>{
 const w=world(t);await w.rest();await w.open(open(1),open(2));
 assert.deepEqual(w.names('places-in-view'),['Open 1','Open 2']);
 const before=w.history.length;await w.ours(ours(1));
 assert.deepEqual(w.names('business-places'),['Ours 1']);
 for(const [,others] of w.history.slice(before))assert.deepEqual(others,['Open 1','Open 2']);
});
test('S-238 when ours do not come, the open places stay whole; when the open ones do not come, ours are there',async t=>{
 const w=world(t);await w.rest();await w.open(open(1));
 await w.answer('map-places',{},500);
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[[],['Open 1']]);
 w.map.view=[77.701,12.971,77.709,12.979];await w.fire('moveend');await w.rest();
 await w.ours(ours(2));await w.answer('open:',{},500);
 assert.deepEqual(w.names('business-places'),['Ours 2']);
});
test('S-239 a linked business has one pin, ours, and never none; the open one comes back in the same moment that ours goes',async t=>{
 const w=world(t);await w.rest();await w.open(open(1),open(2));
 const linked=ours(1,{open_place_id:'osm:node:1'});await w.ours(linked,ours(2));
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[['Ours 1','Ours 2'],['Open 2']]);
 assert.deepEqual(w.shown().others.visible.map(p=>p.id),['osm:node:2']);
 w.shown().mine.gone(uuid(1));await w.settle();
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[['Ours 2'],['Open 1','Open 2']]);
 // From the first answer on, everything the screen shows has the business exactly once.
 for(const frame of w.frames.slice(1))assert.equal(frame.filter(name=>['Ours 1','Open 1'].includes(name)).length,1,String(frame));
});
test('S-240 a link to an id that the open data no longer has breaks nothing: both pins are there',async t=>{
 const w=world(t);await w.rest();await w.ours(ours(1,{open_place_id:'osm:node:999'}));await w.open(open(1));
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[['Ours 1'],['Open 1']]);
});
test('a choice of groups shows only those groups: ours go, and what they stood for is there again',async t=>{
 const w=world(t);await w.rest();await w.ours(ours(1,{open_place_id:'osm:node:1'}));await w.open(open(1));
 w.at.groups=['shops'];w.draw();await w.settle();
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[[],['Open 1']]);
});
test('the place whose card is open is drawn by its card, and stays the one that hides the open pin',async t=>{
 const w=world(t);await w.rest();await w.ours(ours(1,{open_place_id:'osm:node:1'}));await w.open(open(1));
 w.at.chosen=uuid(1);w.draw();await w.settle();
 assert.deepEqual([w.names('business-places'),w.names('places-in-view')],[[],[]]);
});

test('S-161 what a search found takes the place of the copy and is gathered where it lies close, the open places fade, and all of it goes back',async t=>{
 const w=world(t);await w.rest();await w.ours(ours(1,{open_place_id:'osm:node:1'}),ours(2,{open_place_id:'osm:node:2'}));await w.open(open(1),open(2),open(3));
 const see=()=>[w.names('business-places'),w.names('places-in-view'),!!w.map.getSource('business-places').gathered,w.layers.filter(l=>l.source==='places-in-view').flatMap(l=>Object.entries(l.paint??{}).filter(([k])=>k.endsWith('opacity')).map(([,v])=>v))];
 w.at.live=[ours(1),ours(9)];w.draw();await w.settle();
 const [mine,others,gathered,faded]=see();
 assert.deepEqual([mine,gathered],[['Ours 1','Ours 9'],true]);assert.ok(faded.length&&faded.every(v=>v<1));
 // An open pin goes only for one that is drawn.
 assert.deepEqual(others,['Open 2','Open 3']);
 w.at.live=null;w.draw();await w.settle();
 const back=see();assert.deepEqual(back.slice(0,3),[['Ours 1','Ours 2'],['Open 3'],false]);assert.ok(back[3].every(v=>v===1));
});
test('S-161 a mark for several comes nearer when it is pressed, and nothing else does',async()=>{
 const eased=[],map={getLayer:()=>true,queryRenderedFeatures:()=>[{geometry:{type:'Point',coordinates:[77.6,12.9]},properties:{cluster_id:7}}],getSource:()=>({getClusterExpansionZoom:async id=>id===7?13:0}),easeTo:to=>eased.push(to)};
 assert.equal(openGroup(map,{x:1,y:1}),true);await flush();assert.deepEqual([eased[0].center,eased[0].zoom],[[77.6,12.9],13.2]);
 assert.equal(openGroup({...map,queryRenderedFeatures:()=>[]},{x:1,y:1}),false);assert.equal(openGroup({...map,getLayer:()=>null},{x:1,y:1}),false);
});
test('the page learns that this Maps has services also from a view too wide to list, and from nothing else',async t=>{
 const w=world(t);w.map.view=[70,5,90,30];await w.fire('moveend');assert.equal(w.shown().mine.on,false);
 await w.rest();const [q]=w.questions('map-places'),asked=new URL(q.url,'http://x').searchParams;assert.equal(asked.get('limit'),'1');
 await w.ours();assert.equal(w.shown().mine.on,true);assert.deepEqual(w.names('business-places'),[]);
});
test('a Maps without a door to the services has none',async t=>{
 const none=world(t);await none.rest();await none.answer('map-places',{},404);assert.equal(none.shown().mine.on,false);
});

function keeper(t){
 t.mock.timers.enable({apis:['setTimeout']});
 const asked=[],states=[];let clock=1000;
 const box=createBusinessPlaces({now:()=>clock,onChange:s=>states.push(s.places.map(p=>p.name)),ask:(params,signal)=>new Promise((resolve,reject)=>asked.push({params,signal,resolve,reject}))});
 return {box,asked,states,pass:ms=>{clock+=ms;},look:(over={})=>box.look({box:[77.601,12.971,77.609,12.979],wanted:true,...over}),rest:async()=>{t.mock.timers.tick(WAIT_MS);await flush();}};
}
test('an answer serves the views inside it for a minute; then the next look asks again and the pins stay meanwhile',async t=>{
 const k=keeper(t);k.look();k.look();await k.rest();assert.equal(k.asked.length,1);
 k.asked[0].resolve(page(ours(1)));await flush();
 k.look();await k.rest();assert.equal(k.asked.length,1);
 k.pass(FRESH_MS);k.look();await k.rest();assert.equal(k.asked.length,2);assert.deepEqual(k.states,[['Ours 1']]);
 k.look({box:[77.7,12.9,77.71,12.91]});k.asked[1].resolve(page(ours(9)));await flush();assert.deepEqual(k.states,[['Ours 1']],'a late answer counts');
});
test('S-242 a place that is not available any more goes at once, and an older copy does not bring it back',async t=>{
 const k=keeper(t);k.look();await k.rest();k.asked[0].resolve(page(ours(1),ours(2)));await flush();
 k.box.gone(uuid(1));assert.deepEqual(k.states.at(-1),['Ours 2']);
 k.pass(FRESH_MS);k.look();await k.rest();k.asked[1].resolve(page(ours(1),ours(2)));await flush();assert.deepEqual(k.states.at(-1),['Ours 2']);
 k.pass(GONE_MS);k.look();await k.rest();k.asked[2].resolve(page(ours(1),ours(2)));await flush();assert.deepEqual(k.states.at(-1),['Ours 1','Ours 2']);
});
test('S-243 a list that the server calls too old takes ours off the map; a mere fault does not; a Maps without a door is asked once',async t=>{
 const k=keeper(t);k.look();await k.rest();k.asked[0].resolve(page(ours(1)));await flush();
 const again=async(why,i)=>{k.pass(FRESH_MS);k.look();await k.rest();k.asked[i].reject(new NoBusinessPlaces(why));await flush();};
 await again('failed',1);assert.deepEqual(k.states.at(-1),['Ours 1']);
 await again('hidden',2);assert.deepEqual(k.states.at(-1),[]);
 await again('off',3);k.look();await k.rest();assert.equal(k.asked.length,4);
});
test('a view that is too wide has none of ours',async t=>{
 const k=keeper(t);k.look();await k.rest();k.asked[0].resolve(page(ours(1)));await flush();
 k.look({box:[77,12,78,13]});assert.deepEqual(k.states.at(-1),[]);await k.rest();assert.equal(k.asked.length,1);
});
test('an answer with anything odd in it is refused whole',()=>{
 assert.equal(checkBusinessPage(page(ours(1))).places.length,1);
 for(const bad of [null,{},{places:[],total:-1},{places:[ours(1)],total:0},page(ours(1),ours(1)),page(ours(1,{id:'x'})),page(ours(1,{name:' '})),page(ours(1,{point:[181,0]})),page(ours(1,{point:['1',2]})),page(ours(1,{point:null})),page(ours(1,{categories:['<b>']})),page(ours(1,{kind:'service'})),page(ours(1,{open_place_id:7})),page(null)])
  assert.throws(()=>checkBusinessPage(bad),NoBusinessPlaces,JSON.stringify(bad));
});

test('S-245 ours for a typed name are a question of their own, asked after a pause, for text and not for codes',async t=>{
 t.mock.timers.enable({apis:['setTimeout']});
 const asked=[],states=[],box=createNamedPlaces({onChange:s=>states.push(s.places.map(p=>p.name)),ask:(params,signal)=>new Promise((resolve,reject)=>asked.push({params,signal,resolve,reject}))});
 const type=async text=>{box.type(text,{lon:'77.6',lat:'13.0'});t.mock.timers.tick(NAME_WAIT_MS);await flush();};
 for(const text of ['','r','560001','12.97, 77.59'])await type(text);assert.equal(asked.length,0);
 box.type('ra',{});box.type('rav',{});await type('  ravi  re ');assert.equal(asked.length,1);
 assert.deepEqual([...asked[0].params],[['q','ravi re'],['limit','3'],['lon','77.6'],['lat','13.0']]);
 asked[0].resolve(page(ours(1)));await flush();assert.deepEqual(states,[['Ours 1']]);
 await type('ravi rep');assert.deepEqual(states.at(-1),['Ours 1'],'they flicker while the word grows');
 asked[1].reject(Error('down'));await flush();assert.deepEqual(states.at(-1),[]);
 await type('ravi');asked[2].resolve(page(ours(1)));await flush();box.type('asha',{});assert.deepEqual(states.at(-1),[],'another word keeps the old answer');
});
test('S-246 an open id leads to our place, and to nothing when there is none or no answer',async()=>{
 const signal=new AbortController().signal,asked=[];
 assert.equal((await oursFor('osm:node:1',signal,async params=>{asked.push(String(params));return page(ours(1));})).id,uuid(1));
 assert.deepEqual(asked,['open=osm%3Anode%3A1']);
 assert.equal(await oursFor('osm:node:1',signal,async()=>page()),null);assert.equal(await oursFor('osm:node:1',signal,async()=>{throw new NoBusinessPlaces('failed');}),null);
});
test('S-247 the mark has a shape of its own and a calendar, not only a colour',t=>{
 const drawn=[],path=class{constructor(d=''){this.steps=[d];}roundRect(...a){this.steps.push('rect');}moveTo(){}lineTo(){this.steps.push('line');}closePath(){}};
 Object.assign(globalThis,{Path2D:path,document:{createElement:()=>({getContext:()=>new Proxy({},{get:(o,k)=>k==='getImageData'?(_x,_y,w,h)=>({width:w,height:h}):o[k]??((...a)=>drawn.push([k,a[0]])),set:()=>true})})}});
 t.after(()=>{delete globalThis.Path2D;delete globalThis.document;});
 const images={};businessImages({hasImage:id=>id in images,addImage:(id,data)=>{images[id]=data;}},'#fff','#111');
 assert.deepEqual(Object.keys(images),['business-pin','business-small']);assert.ok(images['business-pin'].height>images['business-pin'].width);
 assert.ok(!drawn.some(([k])=>k==='arc'),'a disc is the mark of the other places');
 assert.ok(drawn.some(([k,p])=>k==='stroke'&&p?.steps[0].startsWith('M8 2v4M16 2v4')),'no calendar');
 assert.deepEqual([...linkedTo([ours(1),ours(2,{open_place_id:'osm:way:3'})])],['osm:way:3']);
});
