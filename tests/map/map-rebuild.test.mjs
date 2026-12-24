import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';

// The map hook without a browser: React's hooks and MapLibre are replaced by the few lines the hook needs. As in React,
// a state set while rendering renders again before anything is committed, and effects run after the commit.
const stub=code=>({url:'data:text/javascript,'+encodeURIComponent(code),shortCircuit:true});
const stubs={
 react:`const h=()=>globalThis.hooks;export const useState=v=>h().state(v),useRef=v=>h().ref(v),useEffect=(f,d)=>h().effect(f,d);`,
 'maplibre-gl':`export const addProtocol=()=>{};export class LngLat{};export class ScaleControl{};
  export class Map{handlers={};constructor(){globalThis.maps.push(this);}on(n,f){this.handlers[n]=f;}once(){}addControl(){}remove(){this.removed=true;}
  getCanvas(){return {setAttribute(){}};}getCenter(){return {lng:77,lat:12,wrap(){return this;}};}getZoom(){return 14;}getBearing(){return 0;}getPitch(){return 0;}}`,
 './map-release':`export const approvedResource=u=>u;export const mapRelease=async()=>({assets:{},assetPrefix:'/',revision:'r'});`,
 '../map-assets/load':`export const loadVerified=()=>{};export class VerifiedAssets{mapLoad(){}close(){}owns(){return false;}}`,
 './credit':`export const creditControl=()=>{},scaleAfterZoom=()=>{};`,
 './resource-observer':`export const observeMapResources=()=>{};`};
registerHooks({resolve(s,c,next){
 if(c.parentURL?.endsWith('/map/useMapInstance.ts')&&stubs[s])return stub(stubs[s]);
 return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);
}});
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
 return {renders,async settle(){for(let i=0;i<10;i++){await new Promise(done=>setImmediate(done));if(dirty)flush();}}};
}

test('a rebuilt map is not tied to the map before it: the render that its events belong to holds none',async()=>{
 const maps=globalThis.maps=[],nothing=()=>{},map={current:null},container={current:{}},fitCountry={current:false},viewRef={current:{lon:77,lat:12,zoom:14,bearing:0,pitch:0}};
 let owner;
 const page=mount(n=>useMapInstance({map,container,source:{releaseURL:'/r',isCountry:false},scope:'regional',fitCountry,
  style:{theme:'streets',styleReplaced:nothing,styleLoaded:nothing,readStates:nothing,styled:{current:null}},
  camera:{viewRef,setShare:nothing,setView(){owner=n;},shiftView:nothing},
  selection:{release:{current:''},mapReplaced:nothing,restore:nothing,moved:nothing},place:{detach:nothing},gestures:{press:nothing}}));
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
