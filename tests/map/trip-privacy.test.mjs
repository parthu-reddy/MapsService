// Where a trip's positions go, on the real position and trip code: into the memory of the page and nowhere else.
import {test,mock} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {drive,offset,route,withTexts} from './drive.mjs';
const module=source=>'data:text/javascript,'+encodeURIComponent(source);
const REACT=module('const h=()=>globalThis.hook;export const useRef=v=>h().cell(()=>({current:v})),useState=v=>{const c=h().cell(()=>({v}));return [c.v,n=>{c.v=n;}];},useEffect=f=>{h().cell(()=>({end:h().ends.push(f())}));};');
registerHooks({resolve(s,c,next){
 if(c.parentURL?.includes('/apps/web/src/')){if(s==='react')return {url:REACT,shortCircuit:true};if(s==='maplibre-gl')return {url:module('export class Marker{}'),shortCircuit:true};}
 return next(s,c);
}});
// Everything that a page can write to or send from, kept as text.
const out=[],note=where=>(...values)=>{out.push(where+' '+values.map(v=>typeof v==='string'?v:JSON.stringify(v)).join(' '));};
const store=name=>({getItem:()=>null,setItem:note(name),removeItem(){}});
globalThis.localStorage=store('localStorage');globalThis.sessionStorage=store('sessionStorage');
globalThis.history={pushState:note('history'),replaceState:note('history')};globalThis.location={search:'',href:'https://localhost/'};
globalThis.fetch=async(...a)=>{note('fetch')(...a);throw Error('no network');};globalThis.XMLHttpRequest=class{open(...a){note('xhr')(...a);}send(...a){note('xhr')(...a);}};globalThis.WebSocket=class{constructor(...a){note('socket')(...a);}};
const nowhere={addEventListener(){},removeEventListener(){}};globalThis.window={...nowhere,isSecureContext:true};globalThis.document={...nowhere,visibilityState:'visible',set title(v){note('title')(v);},set cookie(v){note('cookie')(v);}};
let watching=null;
Object.defineProperty(globalThis,'navigator',{configurable:true,value:{sendBeacon:note('beacon'),geolocation:{watchPosition:ok=>{watching=ok;return 1;},clearWatch(){watching=null;}}}});
const spoken=[];globalThis.SpeechSynthesisUtterance=class{constructor(text){this.text=text;}};window.speechSynthesis={getVoices:()=>[{lang:'en-IN',localService:true}],speak(u){spoken.push(u.text);u.onstart?.();u.onend?.();},cancel(){}};
const {useTrip}=await import('../../apps/web/src/navigate/useTrip.ts');
const {useLocation}=await import('../../apps/web/src/map/useLocation.ts');

const settle=async()=>{for(let i=0;i<20;i++)await Promise.resolve();};
test('a whole trip leaves no digit of a position anywhere but in the memory of the page',async t=>{
 for(const level of ['log','info','warn','error','debug'])mock.method(console,level,note('console'));
 mock.timers.enable({apis:['setTimeout','setInterval','Date'],now:1.8e12});t.after(()=>{mock.timers.reset();mock.restoreAll();});
 const cells=[];let at=0;globalThis.hook={cell:make=>cells[at++]??=make(),ends:[]};
 const page=()=>{at=0;return useTrip({place:useLocation({map:{current:null},isCountry:true,onAsked(){},onShown(){}}),load:async()=>'view'});};
 const ROUTE=withTexts(route([[0,0],[0,700],[700,700]],[1])),steps=drive(ROUTE,{noise:10,seed:3}),aside=offset(steps[20].truth,150,0);let asked;
 // The digits of each position, long enough that they are in nothing else.
 const digits=[...steps.flatMap(s=>s.reading.point),...aside].map(n=>n.toFixed(5));
 const give=(point,more={})=>watching?.({coords:{longitude:point[0],latitude:point[1],accuracy:10,heading:null,speed:null,...more},timestamp:Date.now()});
 void page().start(ROUTE,async from=>{asked=from;throw Error('no route from '+from);});await settle();give(steps[0].reading.point);await settle();assert.equal(page().trip.phase,'following');
 for(const [i,{reading}] of steps.slice(1).entries()){
  mock.timers.tick(1000);give(reading.point,{heading:reading.heading,speed:reading.speed});
  if(i!==20)continue;
  for(let n=0;n<14;n++){mock.timers.tick(1000);give(aside,{speed:5,heading:90});}
  await settle();assert.equal(page().trip.phase,'off_route');
 }
 assert.equal(page().trip.ended,'arrived');assert.equal(watching,null);
 // The one way out: what a new route is asked with, handed to the directions. Its failure is written without it.
 assert.deepEqual(asked,aside);
 await settle();const written=out.filter(l=>l.startsWith('console')).map(l=>JSON.parse(l.slice(8)));assert.deepEqual(written.map(l=>l.stage).sort(),['end','new_route'],out.join('\n'));
 for(const line of out)for(const value of digits)assert.ok(!line.includes(value),line);
 assert.deepEqual(Object.keys(written.find(l=>l.stage==='end')).sort(),['cause','elapsed_ms','operation','routes_asked','run_id','seconds','sentences','stage','voice']);
 // The voice was given the turns. The line about the trip holds one of four words and a number for it, and no line, address or store holds a text of the route.
 const end=written.find(l=>l.stage==='end');assert.ok(['on','muted','blocked','none'].includes(end.voice),end.voice);assert.ok(Number.isInteger(end.sentences));
 const about=spoken.filter(text=>/Street/.test(text));assert.ok(about.length>1,spoken.join('|'));assert.equal(end.sentences,spoken.length-1);
 for(const line of out)for(const text of ['Street',...spoken])assert.ok(!line.includes(text),line);
});
