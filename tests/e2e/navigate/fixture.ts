import {createHash} from 'node:crypto';
import {expect,type Page} from '@playwright/test';
import {REQUIRED_ASSETS} from '../../../apps/web/src/map-assets/load';
import {openLevel,typeStop} from '../shell';
import {bengaluru,withTexts} from '../../map/drive.mjs';

// The product's own types come with code that needs Vite, so only what is used here is named.
type Maneuver={type:string;street_names:string[];instruction:string;begin_shape_index:number;end_shape_index:number;distance_m:number;duration_s:number};
type Stop={lon:number;lat:number;heading?:number};
type Direction={id:string;graph_release:string;requested_locations:Stop[];summary:{via:string[]};edge_walks:object[][];distance_m:number;duration_s:number;maneuver_modes:object[][];legs:{index:number;coordinates:[number,number][];distance_m:number;duration_s:number;maneuvers:Maneuver[]}[]};
type RouteRequest={locations:Stop[];alternatives:boolean};

/** The answer of the live service for this route, recorded on 23 December 2026. */
export const ROUTE=withTexts(bengaluru()) as unknown as Direction;
const RELEASE='b'.repeat(64),REVISION='a'.repeat(64),TILES='c'.repeat(64),BASE='/api/v1/release/',SET=BASE+'v1/sets/'+RELEASE+'/';
const sha=(text:string)=>createHash('sha256').update(text).digest('hex'),points=ROUTE.legs[0].coordinates;
/** A street map drawn from the route itself and a grid, in the plain colours of the two styles. No tile is asked for, only their description. */
function style(dark:boolean){
 const line=(coordinates:number[][])=>({type:'Feature',properties:{},geometry:{type:'LineString',coordinates}}),grid=[];
 for(let i=0;i<24;i++){const lon=77.585+i*.0013,lat=12.955+i*.0011;grid.push(line([[lon,12.95],[lon+.002,12.985]]),line([[77.58,lat],[77.615,lat+.0015]]));}
 return JSON.stringify({version:8,sources:{streets:{type:'geojson',data:{type:'FeatureCollection',features:grid}},roads:{type:'geojson',data:{type:'FeatureCollection',features:[line(points)]}}},
  layers:[{id:'ground',type:'background',paint:{'background-color':dark?'#1b212a':'#f3efe8'}},{id:'streets',type:'line',source:'streets',paint:{'line-color':dark?'#39424f':'#ffffff','line-width':7}},{id:'roads',type:'line',source:'roads',paint:{'line-color':dark?'#4a5565':'#ffffff','line-width':18}}]});
}
/** The route from a new first stop: straight to the road a little ahead of it, and on along the recorded route. */
function routeFrom(request:RouteRequest):Direction{
 const {lon,lat}=request.locations[0],recorded=ROUTE.requested_locations[0];
 if(lon===recorded.lon&&lat===recorded.lat)return ROUTE;
 const leg=ROUTE.legs[0],near=points.reduce((best,p,i)=>Math.hypot(p[0]-lon,p[1]-lat)<Math.hypot(points[best][0]-lon,points[best][1]-lat)?i:best,0);
 const next=leg.maneuvers.findIndex(m=>m.begin_shape_index>near+3),from=near+3,rest=leg.maneuvers.slice(next).map(m=>({...m,begin_shape_index:m.begin_shape_index-from+1,end_shape_index:m.end_shape_index-from+1}));
 const first={...leg.maneuvers[0],type:'start',instruction:'Drive to the next street.',street_names:[],begin_shape_index:0,end_shape_index:rest[0].begin_shape_index,distance_m:1200,duration_s:120},maneuvers=[first,...rest];
 const distance_m=maneuvers.reduce((n,m)=>n+m.distance_m,0),duration_s=maneuvers.reduce((n,m)=>n+m.duration_s,0),coordinates:[number,number][]=[[lon,lat],...points.slice(from)];
 return {...ROUTE,id:'sha256:'+sha(lon+','+lat),requested_locations:request.locations.map(({lon,lat})=>({lon,lat})),distance_m,duration_s,summary:{via:[]},maneuver_modes:[maneuvers.map(()=>ROUTE.maneuver_modes[0][0])],
  edge_walks:[[{edge_id:'1',osm_way_id:'1',forward:true,begin_shape_index:0,end_shape_index:coordinates.length-1}]],legs:[{index:0,coordinates,maneuvers,distance_m,duration_s}]};
}
/** Answers everything the page asks for. Anything unknown is refused and kept in `unknown`. While `state.busy` is set, no route is found. */
export async function serve(page:Page){
 const origin=new URL(page.url()==='about:blank'?process.env.MAPS_NAVIGATE_ORIGIN??'http://127.0.0.1:8793':page.url()).origin,asked:RouteRequest[]=[],unknown:string[]=[],state={busy:false};
 const styles:Record<string,string>={'styles/streets.json':style(false),'styles/dark.json':style(true)};
 const release={version:1,revision:REVISION,asset_url:origin+'/assets/'+REVISION,tilejson:origin+'/public/'+TILES+'/basemap.json',files:Object.fromEntries(REQUIRED_ASSETS.map(name=>[name,{sha256:sha(styles[name]??''),content_type:'application/json'}]))};
 const caps={scope:'country_development',alternatives_supported:true,graph_release:ROUTE.graph_release,coverage_snapshot:'sha256:'+'d'.repeat(64),profile_gate:'sha256:'+'e'.repeat(64),production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:true,modes:['car','truck','bicycle','pedestrian'].map(profile=>({profile,available:true,reason:'RELEASE_ACTIVE'}))};
 const feature=(available:boolean)=>({available,reason:available?'RELEASE_ACTIVE':'DATA_RELEASE_UNAVAILABLE'});
 const documents:Record<string,()=>unknown>={
  ['/public/'+TILES+'/basemap.json']:()=>({tilejson:'3.0.0',tiles:[]}),
  [BASE+'bootstrap']:()=>({version:1,base:BASE,context:{contract:1,release:RELEASE,expires_at_utc:new Date(Date.now()+3600000).toISOString(),synthetic:true,services:{graph:SET+'graph/',tiles:SET+'tiles/',search:SET+'search/',postal:SET+'postal/'}},route_capabilities:caps,search_options:null,attribution:null,assets:release,
   features:{map:feature(true),postal:feature(false),routing:feature(true),editing:feature(false),search:feature(false),terrain:feature(false)},suggest:feature(false)}),
  '/api/v1/maps-session/session':()=>({available:true,authenticated:false,mfa:false}),
  ['/assets/'+REVISION+'/release.json']:()=>release};
 await page.route(url=>/^\/(api|public|assets\/a{64})\//.test(url.pathname),async route=>{
  const url=new URL(route.request().url()),name=url.pathname.replace('/assets/'+REVISION+'/',''),headers={'X-Maps-Release':RELEASE,'X-Maps-Contract':'1'};
  if(documents[url.pathname])return route.fulfill({json:documents[url.pathname]()});
  if(styles[name])return route.fulfill({body:styles[name],contentType:'application/json'});
  if(url.pathname===SET+'graph/directions'){
   const request=route.request().postDataJSON() as RouteRequest;asked.push(request);if(state.busy)return route.fulfill({status:429,json:{error:{code:'ROUTING_BUSY'}},headers});const found=routeFrom(request);
   const answer={id:'sha256:'+sha(found.id),routes:[found],coverage_snapshot:caps.coverage_snapshot,coverage_source_release_id:'ac4a79b5-4db8-44b1-a8fe-61ba04b5f176',profile_gate:caps.profile_gate,alternatives_supported:request.alternatives};
   return route.fulfill({json:answer,headers});
  }
  unknown.push(url.pathname);return route.fulfill({status:404,json:{error:{code:'NOT_FOUND'}},headers});
 });
 return {asked,unknown,state};
}
type Told={watches:Map<number,{ok:PositionCallback;fail?:PositionErrorCallback}>;locks:{released:boolean}[]};
/** A device whose positions the test gives, before the page's own code runs. */
export const device=(page:Page)=>page.addInitScript(()=>{
 const told:Told={watches:new Map(),locks:[]};let ids=0;(window as unknown as {told:Told}).told=told;
 Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition(ok:PositionCallback,fail?:PositionErrorCallback){told.watches.set(++ids,{ok,fail});return ids;},clearWatch(id:number){told.watches.delete(id);},getCurrentPosition(){throw Error('not used');}}});
 Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{async request(){const lock=Object.assign(new EventTarget(),{released:false,async release(){lock.released=true;lock.dispatchEvent(new Event('release'));}});told.locks.push(lock);return lock;}}});
});
export type Position={point:readonly [number,number]|number[];accuracy?:number;heading?:number|null;speed?:number|null};
export const give=(page:Page,position:Position)=>page.evaluate(({point,accuracy=8,heading=null,speed=null})=>{
 for(const {ok} of [...(window as unknown as {told:Told}).told.watches.values()])ok({coords:{longitude:point[0],latitude:point[1],accuracy,heading,speed,altitude:null,altitudeAccuracy:null},timestamp:Date.now()} as unknown as GeolocationPosition);
},position);
/** How many watches are open and how many screen locks are held. */
export const held=(page:Page)=>page.evaluate(()=>{const {told}=window as unknown as {told:Told};return {watches:told.watches.size,locks:told.locks.filter(l=>!l.released).length};});
/** From an empty page to the recorded route on its card. */
export async function directions(page:Page){
 await page.goto('/');await expect(page.getByRole('status',{name:'Map status'})).toHaveText(/map ready\.$/,{timeout:25000});
 await openLevel(page,'directions');for(const [i,{lon,lat}] of ROUTE.requested_locations.entries())await typeStop(page,i+1,lon,lat);
 await expect(page.getByRole('radio',{name:/^Route 1/})).toBeChecked({timeout:20000});
}

/** A made-up voice of the browser, in place of its own: what it was given to say, and voices on the phone (`en-IN`) or only on a server. */
export const mouth=(page:Page,onPhone=true)=>page.addInitScript(localService=>{
 const said:string[]=[];let present:{onend?:()=>void}|null=null;
 const synth={speaking:false,pending:false,getVoices:()=>[{lang:'en-IN',localService,default:true,name:'Made up'}],cancel(){present=null;synth.speaking=false;},
  speak(u:{text:string;onstart?:()=>void;onend?:()=>void}){said.push(u.text);present=u;synth.speaking=true;setTimeout(()=>{if(present===u)u.onstart?.();},20);setTimeout(()=>{if(present===u){synth.cancel();u.onend?.();}},500+u.text.length*70);}};
 Object.defineProperty(window,'speechSynthesis',{configurable:true,value:synth});Object.defineProperty(window,'SpeechSynthesisUtterance',{configurable:true,value:class{constructor(public text:string){}}});Object.assign(window,{said});
},onPhone);
export const said=(page:Page)=>page.evaluate(()=>(window as unknown as {said:string[]}).said);
