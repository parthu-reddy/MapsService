import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';

// The map hook without a browser: React's hooks and MapLibre are replaced by the few lines the hook needs. As in React,
// a state set while rendering renders again before anything is committed, and effects run after the commit.
const stub=code=>({url:'data:text/javascript,'+encodeURIComponent(code),shortCircuit:true});
const stubs={
 react:`const h=()=>globalThis.hooks;export const useState=v=>h().state(v),useRef=v=>h().ref(v),useEffect=(f,d)=>h().effect(f,d);`,
 'maplibre-gl':`export const addProtocol=()=>{};export class LngLat{};export class ScaleControl{};
  export class Map{handlers={};constructor(){globalThis.maps.push(this);}on(n,f){const before=this.handlers[n];this.handlers[n]=e=>{before?.(e);f(e);};}once(n,f){this.on(n,f);}setStyle(){}addControl(){}remove(){this.removed=true;}
  getSource(){return {type:'vector'};}refreshTiles(){}isSourceLoaded(){return true;}
  getCanvas(){return {setAttribute(){}};}getCenter(){return {lng:77,lat:12,wrap(){return this;}};}getZoom(){return 14;}getBearing(){return 0;}getPitch(){return 0;}}`,
 './map-release':`export const approvedResource=u=>u,askForTiles=(from,signal)=>globalThis.asked?.push({from,signal,maps:globalThis.maps.length});export const mapRelease=async()=>({assets:{},assetPrefix:'/',revision:'r'});`,
 '../map-assets/load':`export const loadVerified=()=>{};export class VerifiedAssets{mapLoad(kind){globalThis.loads?.push(kind);}tilesMissing(){}async bytes(){return new TextEncoder().encode('{}');}close(){}owns(){return false;}}`,
 './credit':`export const creditControl=()=>{},scaleAfterZoom=()=>{};`,
 './resource-observer':`export const observeMapResources=()=>{};`};
registerHooks({resolve(s,c,next){
 if(c.parentURL?.endsWith('/map/useMapInstance.ts')&&stubs[s])return stub(stubs[s]);
 return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);
}});
globalThis.window=new EventTarget();
const {useMapInstance}=await import('../../apps/web/src/map/useMapInstance.ts');

function mount(render){
 const cells=[];let at=0,dirty=false,effects=[];
 const cell=make=>cells[at++]??=make();cells.length=0;
 globalThis.hooks={
  state(initial){const c=cell(()=>({value:initial}));return [c.value,next=>{const v=typeof next==='function'?next(c.value):next;if(!Object.is(v,c.value)){c.value=v;dirty=true;}}];},
  ref:initial=>cell(()=>({current:initial})),
  effect(run,deps){const c=cell(()=>({}));if(!c.deps||deps.some((d,i)=>!Object.is(d,c.deps[i])))effects.push(()=>{c.end?.();c.deps=deps;c.end=run();});}};
 const renders=[];
 const flush=()=>{do{let rounds=0;
  do{assert.ok(++rounds<20,'renders for ever');dirty=false;effects=[];at=0;renders.push(render(renders.length));}while(dirty);
  for(const run of effects)run();}while(dirty);};
 flush();
 return {renders,again:flush,async settle(){for(let i=0;i<10;i++){await new Promise(done=>setImmediate(done));if(dirty)flush();}}};
}

function workspace(owns=()=>{}){const style={theme:'streets'};
 const maps=globalThis.maps=[],nothing=()=>{},map={current:null},container={current:{}},fitCountry={current:false},viewRef={current:{lon:77,lat:12,zoom:14,bearing:0,pitch:0}};
 const page=mount(n=>useMapInstance({map,container,source:{releaseURL:'/r',isCountry:false},scope:'regional',fitCountry,
  style:{...style,styleReplaced:nothing,styleLoaded:nothing,readStates:nothing,styled:{current:null}},
  camera:{viewRef,setShare:nothing,setView(){owns(n);},shiftView:nothing},
  selection:{release:{current:''},mapReplaced:nothing,restore:nothing,moved:nothing},place:{detach:nothing},gestures:{press:nothing}}));
 return {maps,page,style};
}

test('the tile description is asked for once per map, before MapLibre starts, and dropped with it',async()=>{
 const asked=globalThis.asked=[],{maps,page}=workspace();
 try{
  await page.settle();assert.deepEqual(asked.map(a=>[a.from.revision,a.maps,a.signal.aborted]),[['r',0,false]]);
  page.renders.at(-1).retry();await page.settle();
  assert.equal(maps.length,2);assert.deepEqual(asked.map(a=>[a.maps,a.signal.aborted]),[[0,true],[1,false]]);
 }finally{delete globalThis.asked;}
});

test('one lost tile leaves the map ready and says that a part is missing; a lost style loses the map',async()=>{
 const {maps,page}=workspace();await page.settle();
 const {handlers}=maps[0],at=x=>({tileID:{canonical:{x,y:1,z:14}}}),now=async()=>{await page.settle();return page.renders.at(-1);};
 handlers.sourcedata({sourceId:'basemap',tile:at(1)});
 const lost=at(2);handlers.error({sourceId:'basemap',tile:lost,error:{status:400}});handlers.idle();
 let seen=await now();assert.deepEqual([seen.failed,seen.holes,seen.ready],[false,true,true]);assert.match(seen.status,/^Part of the map/);
 handlers.sourcedata({sourceId:'basemap',tile:lost});
 seen=await now();assert.deepEqual([seen.failed,seen.holes,seen.ready],[false,false,true]);assert.match(seen.status,/ready/);
 handlers.error({error:Error('style')});
 seen=await now();assert.deepEqual([seen.failed,seen.holes,seen.ready],[true,false,false]);
});

test('a map without a single tile is neither ready nor loaded, and lost once the tile is given up',async()=>{
 const loads=globalThis.loads=[],{maps,page}=workspace();await page.settle();
 const {handlers}=maps[0],tile={tileID:{canonical:{x:1,y:1,z:14}}},fail=status=>handlers.error({sourceId:'basemap',tile,error:{status}});
 fail(503);handlers.load();handlers.idle();await page.settle();
 let seen=page.renders.at(-1);assert.deepEqual([seen.failed,seen.ready,loads],[false,false,[]]);
 fail(400);await page.settle();
 seen=page.renders.at(-1);assert.deepEqual([seen.failed,seen.holes,seen.ready,loads],[true,false,false,['resources_unavailable']]);
 seen.retry();await page.settle();assert.equal(page.renders.at(-1).failed,false);assert.equal(maps.length,2);
});

test('what was missing is forgotten with its style and with its graphics',async()=>{
 const {maps,page,style}=workspace();await page.settle();
 const {handlers}=maps[0],at=x=>({tileID:{canonical:{x,y:1,z:14}}}),lose=async()=>{handlers.error({sourceId:'basemap',tile:at(2),error:{status:400}});await page.settle();assert.equal(page.renders.at(-1).holes,true);};
 handlers.sourcedata({sourceId:'basemap',tile:at(1)});
 await lose();handlers.webglcontextlost();handlers.webglcontextrestored();await page.settle();
 assert.deepEqual([page.renders.at(-1).failed,page.renders.at(-1).holes],[false,false]);
 await lose();style.theme='dark';page.again();await page.settle();assert.equal(page.renders.at(-1).holes,false);assert.equal(maps.length,1);
});

test('a rebuilt map is not tied to the map before it: the render that its events belong to holds none',async()=>{
 let owner;const {maps,page}=workspace(n=>{owner=n;});
 await page.settle();
 for(let cycle=1;cycle<=3;cycle++){
  assert.equal(maps.length,cycle);assert.equal(page.renders.at(-1).instance,maps[cycle-1]);
  // The event answers through the functions of the render that built the map, so what that render held stays in memory.
  owner=undefined;maps[cycle-1].handlers.moveend({});
  assert.equal(page.renders[owner].instance,null,`map ${cycle} keeps the one before it`);
  page.renders.at(-1).retry();await page.settle();
  assert.ok(maps[cycle-1].removed);
 }
});
