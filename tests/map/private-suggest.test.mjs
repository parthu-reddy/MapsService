import {test,beforeEach} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {registerHooks} from 'node:module';
registerHooks({
 resolve(s,c,next){return next(c.parentURL?.includes('/apps/web/src/')&&/^\.\.?\//.test(s)&&!/\.[a-z]+$/.test(s)?s+'.ts':s,c);},
 load(url,c,next){const r=next(url,c);if(url.includes('/apps/web/src/')&&r.source)r.source=String(r.source).replaceAll('import.meta.env.BASE_URL',"'/'").replaceAll('import.meta.env.VITE_MAPS_AUTH_MODE',"'java'");return r;},
});
globalThis.location={origin:'https://maps.example'};
const {YourStuff,privateText,areaText,PRIVATE_DEBOUNCE_MS,PRIVATE_ROWS}=await import('../../apps/web/src/search/private-suggest.ts');
const {recents}=await import('../../apps/web/src/search/recents.ts');
const {createTypeahead,DEBOUNCE_MS}=await import('../../apps/web/src/search/typeahead.ts');

const uuid=n=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
const NAME='Secret depot';
const row=(n,revision=1)=>({id:uuid(n),kind:'area',label:NAME+' '+n,revision});
const answer=(value,cache='private, no-store')=>new Response(JSON.stringify(value),{headers:{'content-type':'application/json','Cache-Control':cache}});
const geometry={type:'Polygon',coordinates:[[[77,12],[77.1,12],[77.1,12.1],[77,12]]]};
function area(n,extra={}){
 const document={name:NAME,attributes:{},geometry},json=JSON.stringify(document),hex='a'.repeat(64);
 return {id:uuid(n),revision:1,lifecycle:'active',etag:`"area:${uuid(n)}:1"`,document_json:json,document_sha256:createHash('sha256').update(json).digest('hex'),metadata_json:'{"attributes":{}}',geometry,
  summary:{shape_sha256:'sha256:'+hex,coverage_snapshot:'sha256:'+hex,area_m2:12.5,perimeter_m:4,parts:1,holes:0,vertices:3},...extra};
}
const flush=()=>new Promise(done=>setImmediate(()=>setImmediate(done)));
let calls,logs;
console.info=line=>logs.push(line);
beforeEach(()=>{calls=[];logs=[];globalThis.fetch=(url,init)=>new Promise((resolve,reject)=>calls.push({url:String(url),signal:init.signal,resolve,reject}));});
// The controller's rule that matters here: a read that throws hides every private panel.
function setup(t,session={authenticated:true}){
 t.mock.timers.enable({apis:['setTimeout']});
 const shown=[],port={session,hidden:0,getSnapshot:()=>({session:port.session}),privateRead:async read=>{try{const value=await read(new AbortController().signal);port.late?.();return value;}catch(error){port.hidden++;throw error;}}};
 const store=new YourStuff(port,a=>shown.push(a));
 const wait=async(ms=PRIVATE_DEBOUNCE_MS)=>{t.mock.timers.tick(ms);await flush();};
 const reply=async(i,value)=>{calls[i].resolve(value);for(let n=0;n<5;n++)await flush();};
 const labels=()=>store.getSnapshot().items.map(i=>i.label);
 const settled=async check=>{for(let n=0;n<100&&!check();n++)await flush();assert.ok(check());};
 return {store,port,shown,wait,reply,labels,settled};
}
async function opened(t){
 const s=setup(t);const done=s.store.open(uuid(1),1);await flush();calls[0].resolve(answer(area(1)));await done;
 assert.equal(s.store.getSnapshot().area.document.name,NAME);return s;
}

test('signed out sends nothing',async t=>{
 for(const session of [null,{authenticated:false}]){
  t.mock.timers.reset();const s=setup(t,session);
  s.store.type('depot');await s.wait(5000);await s.store.open(uuid(1),1);await s.store.validate(new AbortController().signal);
  assert.equal(calls.length,0);assert.deepEqual(s.store.getSnapshot(),{items:[],area:null});
 }
});
test('a PIN, a coordinate, a prefixed or one-character text is never sent',async t=>{
 const s=setup(t);
 for(const text of ['','a',' b ','560001','560 001','pin:560001','pin:x','12.97, 77.59','\u221233.9 151.2','100, 120','lonlat:77,12','LatLon: 12,77','é'.repeat(65)]){
  assert.equal(privateText(text),null,text);s.store.type(text);await s.wait(1000);
 }
 assert.equal(calls.length,0);assert.equal(privateText(' Ab '),'Ab');
});
test('typing is debounced to one request, the newest wins, and at most five rows are kept',async t=>{
 const s=setup(t);
 for(const text of ['de','dep','depo']){s.store.type(text);await s.wait(PRIVATE_DEBOUNCE_MS-1);}
 assert.equal(calls.length,0);await s.wait(1);assert.equal(calls.length,1);
 assert.equal(new URL(calls[0].url).searchParams.get('q'),'depo');
 s.store.type('depot');assert.equal(calls[0].signal.aborted,true,'one request at a time');await s.wait();
 await s.reply(1,answer({items:[1,2,3,4,5,6,7].map(n=>row(n))}));
 await s.reply(0,answer({items:[row(9)]}));
 assert.equal(s.labels().length,PRIVATE_ROWS);assert.ok(!s.labels().includes(NAME+' 9'));assert.equal(s.port.hidden,0);
});
test('an answer after a clear is dropped, and a clear before the wait ends sends nothing',async t=>{
 const s=setup(t);
 s.store.type('depot');s.store.clear();await s.wait(1000);assert.equal(calls.length,0);
 s.store.type('depot');await s.wait();s.store.clear();assert.equal(calls[0].signal.aborted,true);
 await s.reply(0,answer({items:[row(1)]}));assert.deepEqual(s.labels(),[]);
 const done=s.store.open(uuid(1),1);await flush();s.store.clear();calls[1].resolve(answer(area(1)));await done;
 assert.equal(s.store.getSnapshot().area,null);assert.ok(s.shown.every(a=>a===null),'never drawn');
 // The answer is already read when the clear comes.
 s.port.late=()=>s.store.clear();
 s.store.type('depot');await s.wait();await s.reply(2,answer({items:[row(1)]}));assert.deepEqual(s.labels(),[]);
 const late=s.store.open(uuid(1),1);await flush();calls[3].resolve(answer(area(1)));await late;
 assert.equal(s.store.getSnapshot().area,null);assert.ok(s.shown.every(a=>a===null),'never drawn');
});
test('a failure or a refusal empties without a throw, so no other private panel is hidden; the log is fixed fields',async t=>{
 const s=setup(t);
 for(const [i,fail] of [c=>c.reject(Error(NAME)),c=>c.resolve(new Response('{}',{status:403})),c=>c.resolve(answer({items:[row(1)]},'public')),c=>c.resolve(answer({items:'no'}))].entries()){
  s.store.type('depot');await s.wait();fail(calls[i]);for(let n=0;n<5;n++)await flush();assert.deepEqual(s.labels(),[]);
 }
 assert.equal(s.port.hidden,0);assert.equal(logs.length,4);assert.ok(!logs.join().includes(NAME)&&!logs.join().includes('depot'));
});
test('opening checks id, revision and lifecycle, draws the area, and keeps nothing in recents or logs',async t=>{
 const written=[];Object.defineProperty(globalThis,'localStorage',{configurable:true,value:{getItem:()=>null,setItem:(...a)=>written.push(a),removeItem:()=>{}}});
 const s=await opened(t);
 assert.deepEqual(s.shown.at(-1).document.geometry,geometry);
 assert.deepEqual(written,[]);assert.deepEqual(recents(),[]);assert.deepEqual(logs,[]);
 s.store.close();assert.equal(s.shown.at(-1),null);assert.equal(s.store.getSnapshot().area,null);
 for(const [n,bad] of [area(2),area(1,{lifecycle:'archived'}),area(1,{revision:2,etag:`"area:${uuid(1)}:2"`})].entries()){
  const done=s.store.open(uuid(1),1);await flush();calls[n+1].resolve(answer(bad));await done;
  assert.equal(s.store.getSnapshot().area,null);assert.equal(s.shown.at(-1),null);
 }
 assert.equal(logs.length,3);assert.ok(!logs.join().includes(uuid(1)));assert.equal(s.port.hidden,0);
});
test('the access check keeps what is still permitted and empties only itself on a failure',async t=>{
 const s=setup(t),signal=new AbortController().signal;
 s.store.type('depot');await s.wait();await s.reply(0,answer({items:[row(1)]}));
 let done=s.store.validate(signal);await flush();await s.reply(1,answer({items:[row(1,2)]}));await done;
 assert.equal(s.store.getSnapshot().items[0].revision,2);
 done=s.store.validate(signal);await flush();calls[2].reject(Error('down'));await done;
 assert.deepEqual(s.labels(),[]);
 const open=s.store.open(uuid(1),1);await flush();calls[3].resolve(answer(area(1)));await open;
 done=s.store.validate(signal);await flush();calls[4].resolve(new Response('{}',{status:404}));await done;
 assert.equal(s.store.getSnapshot().area,null);assert.equal(s.shown.at(-1),null);assert.equal(s.port.hidden,0);
});
test('a private lookup that fails or hangs leaves the public suggestions as they are',async t=>{
 const s=setup(t),states=[];
 const release={release_id:'00000000-0000-4000-8000-000000001101',index_release:'sha256:'+'a'.repeat(64),source_id:'owned',source_sha256:'b'.repeat(64),prepared_sha256:'c'.repeat(64),coverage_release_id:'00000000-0000-4000-8000-000000001101',source_effective_at:null,production_admitted:false};
 const ahead=createTypeahead({available:true,onChange:state=>states.push(state),ask:async()=>({release,exhaustive:false,suggestions:[{kind:'place',id:'osm:node:7',label:'Depot Road',secondary:'',category:'',group:'other',point:[77,12],match:'exact'}]})});
 ahead.type('depot');s.store.type('depot');await s.wait(DEBOUNCE_MS);
 assert.deepEqual(states.at(-1).items.map(i=>i.label),['Depot Road'],'shown while nothing private was even asked');
 await s.wait(PRIVATE_DEBOUNCE_MS);calls[0].reject(Error('down'));await flush();
 assert.deepEqual(states.at(-1).items.map(i=>i.label),['Depot Road']);assert.equal(s.port.hidden,0);
});
test('an area is said in square metres or kilometres',()=>{
 assert.deepEqual([12.4,999999,2500000].map(areaText),['12 m²','9,99,999 m²','2.5 km²']);
});
