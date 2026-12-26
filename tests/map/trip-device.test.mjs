import {test,beforeEach,afterEach,mock} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {drive,offset,route,withTexts} from './drive.mjs';
// Hooks without a page. Each render reads the same cells again; an effect runs once and hands over what ends it.
const module=source=>'data:text/javascript,'+encodeURIComponent(source);
const REACT=module('const h=()=>globalThis.hook;export const useRef=v=>h().cell(()=>({current:v})),useState=v=>{const c=h().cell(()=>({v}));return [c.v,n=>{c.v=n;}];},useEffect=f=>{h().cell(()=>({end:h().ends.push(f())}));};');
registerHooks({resolve(s,c,next){
 if(c.parentURL?.includes('/apps/web/src/')){if(s==='react')return {url:REACT,shortCircuit:true};if(s==='maplibre-gl')return {url:module('export class Marker{}'),shortCircuit:true};}
 return next(s,c);
}});
globalThis.localStorage={getItem:k=>kept.get(k)??null,setItem:(k,v)=>kept.set(k,v),removeItem:k=>kept.delete(k)};
globalThis.SpeechSynthesisUtterance=class{constructor(text){this.text=text;}};
globalThis.sessionStorage={getItem:()=>null,setItem(){},removeItem(){}};
const {useTrip}=await import('../../apps/web/src/navigate/useTrip.ts');
const {useLocation}=await import('../../apps/web/src/map/useLocation.ts');
const {metres}=await import('../../apps/web/src/search/results.ts');
const {RouteError}=await import('../../apps/web/src/map/directions.ts');
const {COPY}=await import('../../apps/web/src/shell/copy.ts');

const START=1800000000000,ROUTE=route([[0,0],[0,1000],[1000,1000]],[1]),HOME=ROUTE.legs[0].coordinates[0];
const events=()=>{const on=new Map();return {addEventListener(n,f){on.set(n,[...on.get(n)??[],f]);},removeEventListener(n,f){on.set(n,(on.get(n)??[]).filter(g=>g!==f));},say:n=>(on.get(n)??[]).forEach(f=>f({})),left:()=>[...on.values()].flat().length};};
let kept=new Map(),synth,cells,at,ends,watches,opened,locks,permission,lines,load,page;
const cell=make=>cells[at++]??=make();
/** The trip as the page has it now, on the real useLocation. */
function now(){at=0;const place=useLocation({map:{current:null},isCountry:true,onAsked(){},onShown(){}});return Object.assign(useTrip({place,load:()=>load()}),{place});}
const settle=async()=>{for(let i=0;i<20;i++)await Promise.resolve();};
const give=(point=HOME,more={})=>{for(const w of [...watches.values()])w.ok({coords:{longitude:point[0],latitude:point[1],accuracy:10,heading:null,speed:null,...more},timestamp:Date.now()-(more.age??0)});};
const held=()=>locks.filter(l=>!l.released).length;
beforeEach(()=>{
 mock.timers.enable({apis:['setTimeout','setInterval','Date'],now:START});mock.method(performance,'now',()=>Date.now()-START);
 cells=[];ends=[];watches=new Map();opened=0;locks=[];lines=[];load=async()=>'view';
 globalThis.hook={cell,get ends(){return ends;}};mock.method(console,'info',line=>lines.push(JSON.parse(line)));
 permission=Object.assign(events(),{state:'granted'});
 kept.clear();synth={spoken:[],speaking:false,getVoices:()=>[{lang:'en-IN',localService:true}],speak(u){this.spoken.push(u.text);this.speaking=true;this.last=u;u.onstart?.();},cancel(){this.speaking=false;}};
 globalThis.window=Object.assign(events(),{isSecureContext:true,speechSynthesis:synth});globalThis.document=Object.assign(events(),{visibilityState:'visible'});
 const lock=()=>{const l=Object.assign(events(),{released:false,async release(){if(!l.released){l.released=true;l.say('release');}}});locks.push(l);return l;};
 Object.defineProperty(globalThis,'navigator',{configurable:true,value:{permissions:{query:async()=>permission},wakeLock:{request:async()=>lock()},
  geolocation:{watchPosition(ok,fail,options){watches.set(++opened,{ok,fail,options});return opened;},clearWatch:id=>watches.delete(id)}}});
 page=now();
});
afterEach(()=>{for(const end of ends)end?.();assert.equal(watches.size,0,'a watch outlived the page');mock.timers.reset();mock.restoreAll();});
let asked;const ask=(from,heading,signal)=>new Promise((yes,no)=>{asked.push({from,heading,signal,yes,no});signal.addEventListener('abort',()=>no(signal.reason));});
async function begin(point=HOME){asked=[];void now().start(ROUTE,ask);await settle();give(point);await settle();return now();}
const nothingHeld=()=>{assert.equal(watches.size,0,'a watch is open');assert.equal(held(),0,'the screen is held');};
const see=async state=>{document.visibilityState=state;document.say('visibilitychange');await settle();};

test('nothing is asked of the device before Start, and one watch and one lock are held after it',async()=>{
 await settle();assert.equal(opened,0);assert.equal(locks.length,0);
 const trip=await begin();assert.equal(trip.trip.phase,'following');assert.equal(trip.View,'view');assert.equal(trip.starting,false);
 assert.equal(watches.size,1);assert.equal(held(),1);assert.deepEqual([...watches.values()][0].options,{enableHighAccuracy:true,maximumAge:0});
 // A second press changes nothing.
 void now().start(ROUTE);await settle();assert.equal(watches.size,1);assert.equal(locks.length,1);
});
test('the screen is asked for in the press itself',()=>{void now().start(ROUTE);assert.equal(locks.length,1);now().cancel();});
/** Every way a trip ends by itself or by the visitor. After each, nothing is read and nothing is held. */
const ENDS={
 end_pressed:()=>now().end(),
 arrived:()=>{for(const {reading} of drive(ROUTE)){mock.timers.tick(1000);give(reading.point,{heading:reading.heading,speed:reading.speed});}},
 refused:()=>{for(const w of [...watches.values()])w.fail({code:1});},
 'refused by the permission':()=>{permission.state='denied';permission.say('change');},
 idle:()=>{for(let i=0;i<17;i++){mock.timers.tick(60000);give();}},
 page_closed:()=>window.say('pagehide'),
 'page_closed by the page going away':()=>{for(const end of ends)end?.();},
};
for(const [name,how] of Object.entries(ENDS))test('no watch and no lock is left after: '+name,async()=>{
 await begin();const stale=[...watches.values()][0];mock.timers.tick(2000);how();await settle();nothingHeld();
 const line=lines.at(-1);assert.deepEqual([lines.length,line.operation,line.stage,line.cause],[1,'navigation_trip','end',name.split(' ')[0]]);
 // Neither a late position nor the clock nor a return to the page begins it again.
 const {trip}=now();stale.ok({coords:{longitude:HOME[0],latitude:HOME[1],accuracy:5},timestamp:Date.now()});mock.timers.tick(20000);await see('hidden');await see('visible');
 nothingHeld();assert.equal(now().trip,trip);assert.equal(lines.length,1);
 if(['end_pressed','page_closed'].includes(line.cause))assert.equal(trip,null);else{now().close();assert.equal(now().trip,null);}
});
test('a hidden page reads nothing, and its return asks again for the position and the screen',async()=>{
 await begin();const stale=[...watches.values()][0];await see('hidden');assert.equal(watches.size,0);
 stale.ok({coords:{longitude:HOME[0],latitude:HOME[1],accuracy:5},timestamp:Date.now()});assert.equal(now().trip.phase,'paused');
 locks[0].released=true;locks[0].say('release');mock.timers.tick(60000);
 await see('visible');assert.equal(watches.size,1);assert.equal(held(),1);assert.equal(locks.length,2);assert.equal(now().awake,true);assert.equal(now().trip.phase,'paused');
 give(offset(HOME,0,300));assert.equal(now().trip.phase,'following');
});
test('a phone that does not keep the screen on is said, and the trip goes on',async()=>{
 navigator.wakeLock.request=async()=>{throw new DOMException('no','NotAllowedError');};
 assert.equal((await begin()).awake,false);assert.equal(now().trip.phase,'following');
 delete navigator.wakeLock;now().end();assert.equal((await begin()).awake,false);
});
test('a lock that comes after the end is given back',async()=>{
 let give;navigator.wakeLock.request=()=>new Promise(done=>{give=done;});
 await begin();now().end();const late=Object.assign(events(),{released:false,async release(){this.released=true;}});give(late);await settle();assert.equal(late.released,true);
});
test('old, rough and unusable positions are not where the car is, and are said after ten seconds',async()=>{
 await begin();const {place}=now().trip,far=offset(HOME,0,400);
 for(const poor of [{age:31000},{age:10001},{accuracy:1001},{accuracy:101},{accuracy:NaN}]){mock.timers.tick(1000);give(far,poor);assert.equal(now().trip.place,place,JSON.stringify(poor));}
 mock.timers.tick(5000);assert.equal(now().trip.phase,'waiting');
 // A lost signal ends nothing.
 for(const w of watches.values())w.fail({code:2});assert.equal(now().trip.phase,'waiting');assert.equal(watches.size,1);
 give(far);assert.equal(now().trip.phase,'following');
});
test('far from the route it does not start, says how far and offers a route from there',async()=>{
 const away=offset(HOME,-1500,0),trip=await begin(away);assert.equal(trip.trip,null);nothingHeld();
 assert.match(trip.problem.message,/1\.50 km from this route/);assert.deepEqual(trip.problem.from,away);
 assert.deepEqual(lines.map(l=>[l.stage,l.error_kind]),[['start','away_from_route']]);
 now().forget();assert.equal(now().problem,null);
 assert.equal((await begin(offset(HOME,-90,0))).trip.joined,false);
});
test('a start without a position, permission or view says why and holds nothing',async()=>{
 void now().start(ROUTE);await settle();mock.timers.tick(10000);await settle();assert.equal(now().problem.message,COPY.location.timedOut);assert.equal(now().problem.retry,true);nothingHeld();
 void now().start(ROUTE);await settle();for(const w of [...watches.values()])w.fail({code:1});await settle();assert.equal(now().problem.message,COPY.location.denied);assert.equal(now().problem.retry,false);nothingHeld();
 load=async()=>{throw Error('chunk https://x/y.js');};
 void now().start(ROUTE);await settle();assert.equal(now().problem.message,COPY.trip.notLoaded);assert.equal(now().trip,null);nothingHeld();
 assert.equal(now().starting,false);assert.ok(lines.every(l=>l.stage==='start'&&l.error_kind==='position_unavailable'));
});
test('a start that is cancelled, or whose page goes, holds nothing and begins nothing',async()=>{
 for(const stop of [()=>now().cancel(),()=>window.say('pagehide')]){
  void now().start(ROUTE);await settle();assert.equal(now().starting,true);stop();await settle();nothingHeld();
  give();await settle();assert.equal(now().trip,null);assert.equal(now().starting,false);assert.equal(now().problem,null);
 }
});
test('a start while the page is hidden reads nothing until it is seen',async()=>{
 let ready;load=()=>new Promise(done=>{ready=done;});void now().start(ROUTE);await settle();give();await settle();
 document.visibilityState='hidden';ready('view');await settle();assert.equal(watches.size,0);assert.equal(now().trip.phase,'paused');
 await see('visible');assert.equal(watches.size,1);
});
const AWAY=route([[0,0],[-3000,0]]);
/** Drives away from the start, one position a second, until `done` or for `seconds`. */
async function away(seconds,done=()=>false){for(const {reading} of drive(AWAY).slice(1,seconds+1)){mock.timers.tick(1000);give(reading.point,{heading:270,speed:10});await settle();if(done())return;}}
const awayAndAsked=()=>away(60,()=>asked.length>0);

test('off the route it asks by itself, once, and the old route stays until the new one is here',async()=>{
 await begin();const old=now().trip.track;await awayAndAsked();assert.equal(asked.length,1);assert.equal(asked[0].heading,270);assert.ok(metres(asked[0].from,now().trip.place.point)<=11);assert.equal(now().trip.track,old);
 asked[0].yes(AWAY);await settle();assert.notEqual(now().trip.track,old);assert.equal(now().trip.phase,'following');assert.equal(watches.size,1);assert.equal(asked.length,1);
});
test('a new route that begins across the way of the car is followed at once, and nothing more is being looked for',async()=>{
 await begin();await awayAndAsked();const [lon,lat]=asked[0].from,metresEast=(lon-HOME[0])*108400;
 asked[0].yes(route([[metresEast,(lat-HOME[1])*111195],[metresEast,2000]]));await settle();
 assert.equal(now().trip.phase,'following');assert.equal(now().trip.joined,true);assert.equal(now().reroute.state,'idle');assert.equal(now().reroute.off,null);
});
test('End, a closed page, a refusal and a hidden page take the request back, and its answer changes nothing',async()=>{
 for(const [how,ended] of [[()=>now().end(),true],[()=>window.say('pagehide'),true],[()=>{for(const w of [...watches.values()])w.fail({code:1});},true],[()=>see('hidden'),false]]){
  await begin();const old=now().trip.track;await awayAndAsked();assert.equal(asked[0].signal.aborted,false);
  await how();await settle();assert.equal(asked[0].signal.aborted,true);asked[0].yes(AWAY);await settle();
  if(ended)nothingHeld();else assert.equal(now().trip.track,old);
  assert.equal(asked.length,1);now().end();now().close();
 }
});
test('a request that takes too long is given up, counts as a failure and is written without a place',async()=>{
 await begin();await awayAndAsked();lines.length=0;mock.timers.tick(12000);await settle();
 assert.equal(asked[0].signal.aborted,true);assert.equal(now().reroute.failures,1);assert.deepEqual(lines.map(l=>[l.operation,l.stage,l.error_kind]),[['navigation_trip','new_route','deadline_exceeded']]);
 assert.deepEqual(Object.keys(lines[0]).sort(),['elapsed_ms','error_kind','operation','run_id','stage']);
});
test('after three failures it stops, and Try again asks once more',async()=>{
 await begin();const seen=[];await away(150,()=>{for(const a of asked.splice(0)){seen.push(a);a.no(new RouteError('busy','ROUTING_BUSY'));}return false;});
 assert.equal(seen.length,3);assert.equal(now().reroute.state,'stopped');now().tryAgain();await away(2);assert.equal(asked.length,1);
});
test('Back only asks, and a second trip begins without what the first one asked',async()=>{
 await begin();now().askToLeave();assert.equal(now().leaving,true);assert.equal(watches.size,1);now().stay();assert.equal(now().leaving,false);assert.equal(now().trip.ended,null);
 await awayAndAsked();now().end();await begin();assert.equal(now().reroute.id,0);assert.equal(now().reroute.asked,null);
 for(const {reading} of drive(ROUTE)){mock.timers.tick(1000);give(reading.point,{heading:reading.heading,speed:reading.speed});}
 assert.equal(now().trip.ended,'arrived');now().askToLeave();assert.equal(now().trip,null);
});

const SPOKEN=withTexts(route([[0,0],[0,1000],[1000,1000]],[1]));
/** Drives a trip that is told, and lets each sentence end before the next second. */
async function told(steps,each=()=>{}){asked=[];void now().start(SPOKEN,ask);await settle();give();await settle();for(const [i,{reading}] of steps.entries()){mock.timers.tick(1000);if(synth.speaking&&i%4===3){synth.speaking=false;synth.last.onend?.();}give(reading.point,{heading:reading.heading,speed:reading.speed});await each(i);}}
test('the voice begins in the press itself, tells the turns and the arrival, and is silent after the end',async()=>{
 void now().start(ROUTE,ask);assert.deepEqual(synth.spoken,[COPY.trip.starting]);now().cancel();assert.equal(synth.speaking,false);synth.spoken=[];
 await told(drive(SPOKEN));assert.ok(synth.spoken.includes('Turn right onto Street 1.'),synth.spoken.join('|'));assert.equal(synth.spoken.at(-1),COPY.trip.arrived);
 const count=synth.spoken.length;mock.timers.tick(60000);assert.equal(synth.spoken.length,count);assert.deepEqual([lines.at(-1).voice,lines.at(-1).sentences],['on',count-1]);
});
test('End, a hidden page and a closed one stop the voice in the middle of a sentence',async()=>{
 for(const stop of [()=>now().end(),()=>see('hidden'),()=>window.say('pagehide')]){
  await begin();synth.speaking=true;await stop();assert.equal(synth.speaking,false,String(stop));const count=synth.spoken.length;mock.timers.tick(5000);assert.equal(synth.spoken.length,count);
  await see('visible');now().end();now().close();
 }
});
test('a start that fails says nothing more',async()=>{await begin(offset(HOME,-1500,0));assert.equal(now().trip,null);assert.equal(synth.speaking,false);assert.deepEqual(synth.spoken,[COPY.trip.starting]);});
test('mute stops the voice and nothing else, and is there at the next trip',async()=>{
 await told(drive(SPOKEN).slice(0,20));now().toggleVoice();assert.equal(now().voice,'muted');assert.equal(synth.speaking,false);const count=synth.spoken.length,{trip}=now();
 for(const {reading} of drive(SPOKEN).slice(20,101)){mock.timers.tick(1000);give(reading.point,{heading:reading.heading,speed:reading.speed});}
 assert.equal(synth.spoken.length,count);assert.ok(now().trip.place.along>trip.place.along);assert.equal(watches.size,now().trip.ended?0:1);now().end();now().close();
 await begin();assert.equal(now().voice,'muted');assert.equal(synth.spoken.length,count);now().toggleVoice();assert.equal(now().voice,'on');assert.equal(synth.spoken[count],COPY.trip.voiceOn);
});
