import {test,mock,beforeEach,afterEach} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(specifier,context,nextResolve){return nextResolve(/^\.\.?\//.test(specifier)&&!/\.\w+$/.test(specifier)&&context.parentURL?.includes('/apps/web/src/')?specifier+'.ts':specifier,context);}});
const {MAX_STOPS,emptyStops,setStop,typeStop,addStop,removeStop,moveStop,swapStops,complete,dragged}=await import('../../apps/web/src/directions/stops.ts');
const {createCalculator}=await import('../../apps/web/src/directions/calculate.ts');
const {TURN_ICONS,stepText}=await import('../../apps/web/src/directions/turns.ts');
const {MANEUVER_TYPES,routeRequest}=await import('../../apps/web/src/map/directions.ts');
const hash=c=>'sha256:'+c.repeat(64);
const caps={graph_release:hash('1'),coverage_snapshot:hash('2'),profile_gate:hash('3'),production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:true,modes:['car','truck','bicycle','pedestrian'].map(profile=>({profile,available:true,reason:'SYNTHETIC_CORPUS_ONLY'}))};
const at=(lon,lat=12,label='Place '+lon)=>({label,id:'coordinate',point:[lon,lat]});
const stops=(...lons)=>{let rows=emptyStops();while(rows.length<lons.length)rows=addStop(rows);lons.forEach((v,i)=>{if(v!==null)rows=setStop(rows,i,at(v));});return rows;};
const plan=(lons=[77,77.001],extra={})=>({stops:stops(...lons),profile:'car',ferry:false,vehicle:['','','',''],...extra});
function answer(q){
 const legs=q.locations.slice(1).map((p,i)=>({index:i,coordinates:[[q.locations[i].lon,q.locations[i].lat],[p.lon,p.lat]],distance_m:110,duration_s:12,maneuvers:[{type:'continue',street_names:[],instruction:'Continue.',begin_shape_index:0,end_shape_index:1,distance_m:110,duration_s:12}]}));
 return {id:hash('4'),coverage_snapshot:q.coverage_snapshot,coverage_source_release_id:'00000000-0000-4000-8000-000000000905',profile_gate:q.profile_gate,alternatives_supported:q.locations.length===2&&q.alternatives!==false,routes:[{id:hash('5'),graph_release:q.graph_release,profile_release:hash('6'),profile:q.profile,eta_model:'static_model',production_admitted:false,coverage_validated:true,requested_locations:q.locations,summary:{via:[]},distance_m:110*legs.length,duration_s:12*legs.length,legs,maneuver_modes:legs.map(()=>[{travel_mode:'drive',travel_type:'car'}]),edge_walks:legs.map(()=>[{edge_id:'1',osm_way_id:'2',forward:true,begin_shape_index:0,end_shape_index:1}])}]};
}
let logs;
beforeEach(()=>{mock.timers.enable({apis:['setTimeout']});logs=[];mock.method(console,'info',line=>logs.push(JSON.parse(line)));});
afterEach(()=>{mock.timers.reset();mock.restoreAll();});
const settle=async()=>{for(let i=0;i<5;i++)await Promise.resolve();};
// Every request stays open until the test answers it, and ignores its abort signal.
function harness(capabilities=caps){
 const calls=[],states=[];
 const calc=createCalculator({capabilities,onChange:s=>states.push(s),ask:(request,signal)=>new Promise((resolve,reject)=>calls.push({request,signal,resolve,reject}))});
 return {calc,calls,states,last:()=>states.at(-1),ok:async i=>{calls[i].resolve(answer(calls[i].request));await settle();}};
}

test('stop list edits are immutable, keyed and leave no-ops as the same list',()=>{
 const empty=emptyStops();
 assert.deepEqual(empty,[{key:0,endpoint:null,text:''},{key:1,endpoint:null,text:''}]);assert.notEqual(emptyStops(),empty);
 const one=setStop(empty,0,at(77));assert.deepEqual(one[0],{key:0,endpoint:at(77),text:'Place 77'});assert.equal(empty[0].endpoint,null);assert.equal(complete(one),false);assert.equal(complete(setStop(one,1,at(78))),true);
 assert.equal(setStop(one,0,one[0].endpoint),one);assert.equal(typeStop(one,0,'Place 77'),one);assert.deepEqual(typeStop(one,0,'Pla')[0],{key:0,endpoint:null,text:'Pla'});
 const three=addStop(one);assert.deepEqual(three.map(r=>r.key),[0,2,1]);assert.equal(three[1].text,'');
 assert.deepEqual(removeStop(three,0).map(r=>r.key),[2,1]);
 assert.deepEqual(removeStop(one,0),empty);assert.equal(removeStop(empty,1),empty);
 assert.deepEqual(moveStop(three,0,2).map(r=>r.key),[2,1,0]);assert.equal(moveStop(three,0,2)[2],three[0]);assert.equal(moveStop(three,1,1),three);
 assert.deepEqual(swapStops(three).map(r=>r.key),[1,2,0]);assert.deepEqual(three.map(r=>r.key),[0,2,1]);
 for(const i of [-1,3,.5]){assert.equal(setStop(three,i,at(1)),three);assert.equal(typeStop(three,i,'x'),three);assert.equal(removeStop(three,i),three);assert.equal(moveStop(three,i,0),three);assert.equal(moveStop(three,0,i),three);}
});
test('the stop list holds sixteen stops with distinct keys',()=>{
 let rows=emptyStops();while(rows.length<MAX_STOPS)rows=addStop(rows);
 assert.equal(MAX_STOPS,16);assert.equal(addStop(rows),rows);assert.equal(new Set(rows.map(r=>r.key)).size,16);
});
test('a dragged pin is rounded to seven decimals and validated',()=>{
 assert.deepEqual(dragged([77.123456789,12.000000049]),{label:'Dropped pin',id:'coordinate',point:[77.1234568,12]});
 for(const bad of [[181,0],[0,91],[NaN,0],[Infinity,0]])assert.throws(()=>dragged(bad));
});
test('an incomplete list waits, and the first complete plan is asked at once',async()=>{
 const h=harness();h.calc.plan(plan([77,null]));
 assert.deepEqual(h.last(),{phase:'waiting',message:'Choose a start and a destination.',request:null,result:null,retryable:false});assert.equal(h.calls.length,0);
 h.calc.plan(plan());assert.equal(h.calls.length,1);assert.equal(h.last().phase,'calculating');assert.equal(h.last().message,'Finding your route…');assert.deepEqual(h.last().request,h.calls[0].request);
 await h.ok(0);assert.equal(h.last().phase,'ready');assert.equal(h.last().result.routes.length,1);
});
test('later changes are sent once, 250 ms after the last, without the old line',async()=>{
 const h=harness();h.calc.plan(plan());await h.ok(0);
 h.calc.plan(plan([77,77.002]));assert.equal(h.last().phase,'calculating');assert.equal(h.last().result,null);
 mock.timers.tick(200);h.calc.plan(plan([77,77.003]));mock.timers.tick(249);assert.equal(h.calls.length,1);
 mock.timers.tick(1);assert.equal(h.calls.length,2);assert.equal(h.calls[1].request.locations[1].lon,77.003);
});
test('a newer plan aborts the older one and a late answer is never reported',async()=>{
 const h=harness();h.calc.plan(plan());h.calc.plan(plan([77,77.002]));assert.equal(h.calls[0].signal.aborted,true);
 mock.timers.tick(250);await h.ok(1);const count=h.states.length;await h.ok(0);
 assert.equal(h.states.length,count);assert.equal(h.last().result.routes[0].requested_locations[1].lon,77.002);
 assert.deepEqual(logs.map(l=>l.error_kind),['cancelled']);
});
test('an identical plan changes nothing while pending, in flight, answered or failed',async()=>{
 const h=harness();h.calc.plan(plan());h.calc.plan(plan());assert.equal(h.calls.length,1);assert.equal(h.states.length,1);
 await h.ok(0);h.calc.plan(plan([77,77.001],{vehicle:['1','','','']}));assert.equal(h.states.length,2);
 h.calc.plan(plan([77,77.002]));mock.timers.tick(100);h.calc.plan(plan([77,77.002]));mock.timers.tick(150);assert.equal(h.calls.length,2);
 h.calls[1].reject(Error('Directions are busy. Try again in a moment.'));await settle();const count=h.states.length;
 h.calc.plan(plan([77,77.002]));mock.timers.tick(1000);assert.equal(h.states.length,count);assert.equal(h.calls.length,2);
});
test('incomplete and invalid plans cancel what is running and forget it',async()=>{
 for(const [bad,phase,message] of [
  [plan([77,null]),'waiting',/^Choose a start and a destination\.$/],
  [plan([77,77]),'failed',/^Two stops in a row are the same/],
  [plan([77,77.001],{profile:'truck'}),'failed',/^Truck needs height/]]){
  const h=harness();h.calc.plan(plan());h.calc.plan(bad);
  assert.equal(h.calls[0].signal.aborted,true);assert.equal(h.last().phase,phase);assert.match(h.last().message,message);assert.equal(h.last().retryable,false);assert.equal(h.last().request,null);
  const count=h.states.length;h.calc.retry();await h.ok(0);mock.timers.tick(30000);assert.equal(h.states.length,count);
  h.calc.plan(plan());mock.timers.tick(250);assert.equal(h.calls.length,2);
 }
 const h=harness({...caps,modes:caps.modes.map(m=>({...m,available:false}))});h.calc.plan(plan());
 assert.equal(h.last().message,'This way of travelling isn\'t available right now.');assert.equal(h.calls.length,0);
});
test('a pending plan is dropped when the list becomes incomplete',async()=>{
 const h=harness();h.calc.plan(plan());await h.ok(0);h.calc.plan(plan([77,77.002]));h.calc.plan(plan([77,null]));mock.timers.tick(1000);assert.equal(h.calls.length,1);
 h.calc.plan(plan());assert.equal(h.calls.length,2);
});
test('the deadline is 8 s, or 22 s for the country graph',async()=>{
 for(const [capabilities,ms] of [[caps,8000],[{...caps,scope:'country_development',alternatives_supported:true},22000]]){
  logs.length=0;const h=harness(capabilities);h.calc.plan(plan());mock.timers.tick(ms-1);assert.equal(h.last().phase,'calculating');
  mock.timers.tick(1);assert.equal(h.calls[0].signal.aborted,true);assert.equal(h.last().phase,'failed');assert.equal(h.last().message,'Directions took too long. Try again.');assert.equal(h.last().retryable,true);
  const count=h.states.length;h.calls[0].reject(new DOMException('aborted','AbortError'));await settle();assert.equal(h.states.length,count);
  assert.deepEqual(logs.map(l=>l.error_kind),['deadline_exceeded']);
 }
});
test('invalid answers and service errors fail, log without places, and can be retried',async()=>{
 const h=harness();h.calc.plan(plan());h.calls[0].resolve({...answer(h.calls[0].request),profile_gate:hash('9')});await settle();
 assert.match(h.last().message,/went wrong/);assert.equal(h.last().retryable,true);assert.equal(h.last().result,null);
 h.calc.retry();assert.equal(h.last().phase,'calculating');assert.equal(h.last().retryable,false);assert.deepEqual(h.calls[1].request,h.calls[0].request);h.calc.retry();assert.equal(h.calls.length,2);
 h.calls[1].reject(Error('Directions are busy. Try again in a moment.'));await settle();assert.equal(h.last().message,'Directions are busy. Try again in a moment.');assert.equal(h.last().retryable,true);
 h.calc.retry();await h.ok(2);assert.equal(h.last().phase,'ready');h.calc.retry();assert.equal(h.calls.length,3);
 assert.equal(logs.length,2);
 for(const line of logs){assert.deepEqual(Object.keys(line),['operation','stage','request_id','elapsed_ms','error_kind']);assert.equal(line.operation,'routing_workflow');assert.equal(line.stage,'directions');assert.equal(line.error_kind,'directions_rejected');const {request_id,...rest}=line;assert.match(request_id,/^[a-f0-9-]{36}$/);assert.doesNotMatch(JSON.stringify(rest),/Place|77/);}
 assert.notEqual(logs[0].request_id,logs[1].request_id);
});
test('stop aborts, clears timers and reports nothing more',async()=>{
 const h=harness();h.calc.plan(plan());h.calc.stop();assert.equal(h.calls[0].signal.aborted,true);const count=h.states.length;
 await h.ok(0);mock.timers.tick(30000);h.calc.plan(plan([77,77.002]));h.calc.retry();mock.timers.tick(30000);
 assert.equal(h.states.length,count);assert.equal(h.calls.length,1);
 const p=harness();p.calc.plan(plan());await p.ok(0);p.calc.plan(plan([77,77.002]));p.calc.stop();mock.timers.tick(30000);assert.equal(p.calls.length,1);
});
test('every maneuver type has an icon and bicycle steps on foot say to dismount',()=>{
 assert.deepEqual(Object.keys(TURN_ICONS).sort(),[...MANEUVER_TYPES].sort());
 for(const type of MANEUVER_TYPES)assert.equal(TURN_ICONS[type]?.$$typeof,Symbol.for('react.forward_ref'),type);
 const m={instruction:'Turn left.'};
 assert.equal(stepText(m,'bicycle','pedestrian'),'Dismount and walk your bicycle. Turn left.');
 for(const [profile,mode] of [['bicycle','bicycle'],['pedestrian','pedestrian'],['car','drive']])assert.equal(stepText(m,profile,mode),'Turn left.');
});
test('a request that throws at once is still reported after calculating',async()=>{
 const states=[];createCalculator({capabilities:caps,onChange:s=>states.push(s),ask:()=>{throw Error('Directions are busy. Try again in a moment.');}}).plan(plan());await settle();
 assert.deepEqual(states.map(s=>s.phase),['calculating','failed']);
});
