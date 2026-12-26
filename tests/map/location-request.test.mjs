import {test,beforeEach,afterEach,mock} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
// The hook runs without a page: its states are plain values, and an effect hands over what ends it.
const module=source=>'data:text/javascript,'+encodeURIComponent(source);
const REACT=module('const h=globalThis.hook;export const useRef=v=>({current:v}),useState=v=>{const i=h.states.push(v)-1;return [v,n=>{h.states[i]=n;}];},useEffect=f=>{h.end=f();};');
registerHooks({resolve(s,c,next){
 if(s==='react')return {url:REACT,shortCircuit:true};
 if(s==='maplibre-gl')return {url:module('export class Marker{}'),shortCircuit:true};
 return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);
}});
globalThis.hook={states:[]};
globalThis.window={isSecureContext:true};
globalThis.sessionStorage={getItem:()=>null,setItem(){},removeItem(){}};
const {useLocation}=await import('../../apps/web/src/map/useLocation.ts');
const {COPY,LABEL}=await import('../../apps/web/src/shell/copy.ts');

const START=1800000000000,HOME=[77.6,12.975];
let device,place;
/** A device whose positions the test gives. One asked for once gets the first answer only, as the platform does it. */
function newDevice(){
 const asks=new Map();let ids=0;
 const ask=(once,ok,fail,options)=>{const id=++ids;asks.set(id,{once,ok,fail,options});return id;};
 const answer=how=>{for(const [id,a] of [...asks]){if(a.once)asks.delete(id);how(a);}};
 return {asks,geolocation:{getCurrentPosition:(...a)=>void ask(true,...a),watchPosition:(...a)=>ask(false,...a),clearWatch:id=>asks.delete(id)},
  /** A position measured `age` ms ago by the clock of this page. */
  give:({age=0,accuracy=10,point=HOME}={})=>answer(a=>a.ok({coords:{longitude:point[0],latitude:point[1],accuracy,heading:null},timestamp:Date.now()-age})),
  fail:code=>answer(a=>a.fail({code}))};
}
beforeEach(()=>{
 mock.timers.enable({apis:['setTimeout','Date'],now:START});mock.method(performance,'now',()=>Date.now()-START);
 device=newDevice();Object.defineProperty(globalThis,'navigator',{value:{geolocation:device.geolocation},configurable:true});
 hook.states=[];place=useLocation({map:{current:null},isCountry:true,onAsked(){},onShown(){}});
});
afterEach(()=>{mock.timers.reset();mock.restoreAll();});
const settle=async()=>{for(let i=0;i<10;i++)await Promise.resolve();};
const [message,locating,,,problem]=[0,1,2,3,4].map(i=>()=>hook.states[i]);

/** The two ways to ask, seen the same: the point or the words, once there is an answer. */
const WAYS={
 'a directions stop':()=>{const abort=new AbortController(),seen={abort:()=>abort.abort()};place.once(abort.signal).then(point=>{seen.found=!!point;seen.point=point;},error=>{seen.said=error.message;seen.retry=error.retry;});return seen;},
 'Locate me':()=>{const seen={abort:()=>place.clear()};void place.locate();return Object.defineProperties(seen,{found:{get:()=>!locating()&&/^Location shown/.test(message())||undefined},said:{get:()=>problem()?message():undefined},retry:{get:()=>hook.states[5]}});},
};
for(const [name,start] of Object.entries(WAYS)){
 test(name+' passes over an old position and takes the fresh one after it',async()=>{
  const seen=start();device.give({age:60000,point:[77,12]});await settle();
  assert.equal(seen.said,undefined);assert.equal(seen.found,undefined);
  mock.timers.tick(1000);device.give();await settle();
  assert.equal(seen.found,true);if(seen.point)assert.deepEqual(seen.point,HOME);assert.equal(device.asks.size,0);
 });
 test(name+' passes over a rough position and takes the good one after it',async()=>{
  const seen=start();device.give({accuracy:1001});await settle();assert.equal(seen.said,undefined);
  device.give({accuracy:1000});await settle();assert.equal(seen.found,true);assert.equal(device.asks.size,0);
 });
 test(name+' refuses positions that are all old or all rough, says which, and can be tried again',async()=>{
  for(const [poor,words] of [[{age:31000},COPY.location.old],[{accuracy:5000},COPY.location.rough]]){
   const seen=start();
   for(let i=0;i<9;i++){device.give(poor);mock.timers.tick(1000);}
   await settle();assert.equal(seen.said,undefined);mock.timers.tick(1000);await settle();
   assert.equal(seen.found,undefined);assert.equal(seen.said,words);assert.equal(seen.retry,true);assert.equal(device.asks.size,0);
  }
 });
 test(name+' takes a time ahead of the clock only once the positions are seen to be live',async()=>{
  const seen=start();device.give({age:-40000});await settle();assert.equal(seen.said,undefined);
  // The same kept position again, and a burst of kept ones a second apart, prove nothing.
  mock.timers.tick(1500);device.give({age:-38500});for(const age of [-39500,-40500,-41500])device.give({age});await settle();assert.equal(seen.found,undefined);
  for(let i=0;i<2;i++){mock.timers.tick(1000);device.give({age:-45000});await settle();assert.equal(seen.found,undefined);}
  mock.timers.tick(1000);device.give({age:-45000});await settle();assert.equal(seen.found,true);assert.equal(device.asks.size,0);
 });
 test(name+' never takes one kept position with a time ahead of the clock',async()=>{
  const seen=start();for(let i=0;i<10;i++){device.give({age:-60000+i*1000});mock.timers.tick(1000);}
  await settle();assert.equal(seen.found,undefined);assert.equal(seen.said,COPY.location.clock);assert.equal(seen.retry,true);assert.equal(device.asks.size,0);
 });
 test(name+' never takes a time in the past, however live it looks',async()=>{
  const seen=start();for(let i=0;i<10;i++){device.give({age:40000});mock.timers.tick(1000);}
  await settle();assert.equal(seen.found,undefined);assert.equal(seen.said,COPY.location.old);
 });
 test(name+' ends at once when refused, with no way to try again',async()=>{
  const seen=start();device.fail(1);await settle();
  assert.equal(seen.said,COPY.location.denied);assert.equal(seen.retry,false);assert.equal(device.asks.size,0);
 });
 test(name+' waits through a lost signal, and says so when it does not come back',async()=>{
  const seen=start();device.fail(2);await settle();assert.equal(seen.said,undefined);
  device.give();await settle();assert.equal(seen.found,true);
  const lost=start();device.fail(2);mock.timers.tick(10000);await settle();assert.equal(lost.said,COPY.location.unavailable);assert.equal(device.asks.size,0);
 });
 test(name+' says that it took too long when nothing came, and stops listening',async()=>{
  const seen=start();mock.timers.tick(10000);await settle();assert.equal(seen.said,COPY.location.timedOut);assert.equal(seen.retry,true);assert.equal(device.asks.size,0);
 });
 test(name+' stops listening when it is cancelled, and is not heard again',async()=>{
  const seen=start();device.give({age:60000});seen.abort();await settle();assert.equal(device.asks.size,0);
  device.give();mock.timers.tick(20000);await settle();
  assert.equal(seen.found,undefined);assert.equal(problem(),false);
  assert.equal(message(),name==='Locate me'?COPY.location.cleared:LABEL.yourLocationIsUsed);
 });
 test(name+' asks for the accurate position, and for no kept one',()=>{
  const seen=start();assert.deepEqual([...device.asks.values()].map(a=>[a.options.enableHighAccuracy,a.options.maximumAge]),[[true,0]]);seen.abort();
 });
}
test('leaving the page stops listening',async()=>{
 void place.locate();assert.equal(device.asks.size,1);hook.end();await settle();assert.equal(device.asks.size,0);
});
test('a second press while one is waiting leaves one request',async()=>{
 void place.locate();void place.locate();await settle();assert.equal(device.asks.size,1);assert.equal(locating(),true);
 device.give();await settle();assert.equal(locating(),false);assert.equal(problem(),false);
});
test('kept positions given all at once are not live, however close their times are',async()=>{
 const seen=WAYS['a directions stop']();for(const age of [-40000,-40300,-40600,-40900])device.give({age});await settle();assert.equal(seen.found,undefined);seen.abort();await settle();
});
test('a device that answers before the watch is known is stopped as well',async()=>{
 const {watchPosition}=device.geolocation;device.geolocation.watchPosition=(...a)=>{const id=watchPosition(...a);device.give();return id;};
 assert.deepEqual(await place.once(new AbortController().signal),HOME);assert.equal(device.asks.size,0);
});
