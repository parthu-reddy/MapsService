import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {readings}=await import('../../apps/web/src/search/readings.ts');
const {recents,remember,forget}=await import('../../apps/web/src/search/recents.ts');
const {createTypeahead,DEBOUNCE_MS,CACHE}=await import('../../apps/web/src/search/typeahead.ts');

test('a pair inside India has one reading in either order, with the typed digits',()=>{
 const [a]=readings('12.9700, 77.59');
 assert.deepEqual(a,{point:[77.59,12.97],query:'lonlat:77.59,12.9700',label:'12.9700, 77.59 · latitude, longitude',order:'latlon'});
 for(const text of ['77.59,12.9700','  +77.59   +12.9700  ','77.59 , 12.9700']){
  const r=readings(text);assert.equal(r.length,1,text);assert.equal(r[0].order,'lonlat');assert.equal(r[0].query,'lonlat:77.59,12.9700');
 }
});
test('outside India every valid order is offered, latitude first',()=>{
 assert.deepEqual(readings('10, 20').map(r=>[r.order,r.query]),[['latlon','lonlat:20,10'],['lonlat','lonlat:10,20']]);
 assert.deepEqual(readings('\u221233.9 151.2').map(r=>[r.order,r.query]),[['latlon','lonlat:151.2,-33.9']]);
 assert.deepEqual(readings('151.2,-33.9').map(r=>r.order),['lonlat']);
 assert.deepEqual(readings('100, 120'),[]);assert.deepEqual(readings('100 10').map(r=>r.order),['lonlat']);
 assert.equal(readings('10, 10.0').length,1);
});
test('an explicit prefix gives that order only, and other text is not a coordinate',()=>{
 assert.deepEqual(readings('latlon:10,20').map(r=>r.query),['lonlat:20,10']);
 assert.deepEqual(readings(' LONLAT:10,20 ').map(r=>r.query),['lonlat:10,20']);
 assert.deepEqual(readings('lonlat:12.97,77.59').map(r=>r.point),[[12.97,77.59]]);
 for(const text of ['','560001','12.97','1,2,3','1e2,3','12.,77','.5,7','12;77','a 1,2','1,2 b','1,,2','lonlat:200,10','latlon:1','geo:1,2','- 1,2','MG Road'])assert.deepEqual(readings(text),[],text);
});

const KEY='maps.recent-searches.v1';
function storage(initial){
 const data=new Map(initial===undefined?[]:[[KEY,initial]]);
 const value={getItem:k=>data.get(k)??null,setItem:(k,v)=>{data.set(k,String(v));},removeItem:k=>{data.delete(k);}};
 Object.defineProperty(globalThis,'localStorage',{configurable:true,value});
 return data;
}
const place=(id,label='Indiranagar')=>({id,label,secondary:'Bengaluru'});
test('recent searches are newest first, never twice, at most 20, and can be forgotten',()=>{
 const data=storage();
 assert.deepEqual(recents(),[]);
 remember({text:'MG  Road'});remember({text:'cafe',place:place('osm:node:1')});
 assert.deepEqual(remember({text:' mg road '}).map(r=>r.text),['mg road','cafe']);
 assert.deepEqual(remember({text:'another name',place:place('osm:node:1')}).map(r=>r.text),['another name','mg road']);
 for(let i=0;i<30;i++)remember({text:'q'+i});
 assert.equal(recents().length,20);assert.equal(recents()[0].text,'q29');assert.equal(JSON.parse(data.get(KEY)).length,20);
 assert.deepEqual(forget(),[]);assert.equal(data.has(KEY),false);assert.deepEqual(recents(),[]);
});
test('coordinates, long or empty text and foreign place ids are not kept; labels are cut',t=>{
 const data=storage();t.mock.method(globalThis,'fetch',()=>assert.fail('recents must not fetch'));
 for(const text of ['12.97, 77.59','77 12','lonlat:x','LatLon:12,77',' lonlat:77,12','','   ','é'.repeat(65),'x'.repeat(129)])assert.deepEqual(remember({text}),[],text);
 for(const id of ['pin:560001','lonlat:77,12','osm:node:0','__proto__'])assert.deepEqual(remember({text:'home',place:place(id)}),[],id);
 assert.equal(data.has(KEY),false);
 assert.equal(remember({text:'é'.repeat(64)}).length,1);
 const [kept]=remember({text:'long',place:{id:'osm:way:2',label:'x'.repeat(500),secondary:'y'.repeat(199)+'😀'}});
 assert.equal(kept.place.label.length,200);assert.equal(kept.place.secondary,'y'.repeat(199));
});
test('hostile stored content is dropped silently',()=>{
 for(const raw of ['{','null','7','"text"','{"0":{"text":"a"},"length":1}']){storage(raw);assert.deepEqual(recents(),[],raw);}
 storage('[null,7,"a",[],{},{"text":7},{"text":""},{"text":"12.9,77.5"},{"__proto__":{"text":"inherited"}},{"text":"bad","place":null},{"text":"bad2","place":{"id":"osm:node:1","label":1,"secondary":""}},{"text":"good","extra":1,"__proto__":{"polluted":true}}]');
 assert.deepEqual(recents(),[{text:'good'}]);assert.equal({}.polluted,undefined);
 storage(JSON.stringify(Array.from({length:10000},(_,i)=>({text:'n'+i}))));
 assert.equal(recents().length,20);assert.equal(remember({text:'new'}).length,20);
});
test('storage that throws gives nothing and breaks nothing',()=>{
 const fail=()=>{throw Error('disabled');};
 Object.defineProperty(globalThis,'localStorage',{configurable:true,value:{getItem:fail,setItem:fail,removeItem:fail}});
 assert.deepEqual(recents(),[]);assert.deepEqual(remember({text:'cafe'}),[{text:'cafe'}]);assert.deepEqual(forget(),[]);
});

const release={release_id:'00000000-0000-4000-8000-000000001101',index_release:'sha256:'+'a'.repeat(64),source_id:'owned',source_sha256:'b'.repeat(64),prepared_sha256:'c'.repeat(64),coverage_release_id:'00000000-0000-4000-8000-000000001101',source_effective_at:null,production_admitted:false};
const item=label=>({kind:'place',id:'osm:node:7',label,secondary:'',category:'',group:'other',point:[77,12],match:'exact'});
const page=label=>({release,suggestions:[item(label)],exhaustive:false});
const flush=()=>new Promise(setImmediate);
// Each request is held until the test answers it.
function box(t,available=true){
 t.mock.timers.enable({apis:['setTimeout']});
 const asked=[],states=[];
 const ahead=createTypeahead({available,onChange:s=>states.push(s),ask:(params,signal)=>new Promise((resolve,reject)=>asked.push({params,signal,resolve,reject}))});
 const wait=async(ms=DEBOUNCE_MS)=>{t.mock.timers.tick(ms);await flush();};
 const answer=async(i,value=page(asked[i].params.get('q')))=>{asked[i].resolve(value);await flush();};
 const labels=()=>states.at(-1).items.map(s=>s.label);
 return {...ahead,asked,states,wait,answer,labels};
}
test('unavailable type-ahead asks nothing and sets no timer',async t=>{
 const b=box(t,false);const timer=t.mock.method(globalThis,'setTimeout');
 b.type('cafe',[77,12]);await b.wait(1000);
 assert.equal(b.asked.length,0);assert.equal(timer.mock.callCount(),0);assert.deepEqual(b.states,[{text:'cafe',items:[],known:false}]);
});
test('ten quick characters give one request, 120 ms after the last, with a coarse bias',async t=>{
 const b=box(t);
 for(let i=1;i<=10;i++){b.type('Indiranaga'.slice(0,i),[77.64123,12.97161]);await b.wait(DEBOUNCE_MS-1);}
 assert.equal(b.asked.length,0);await b.wait(1);assert.equal(b.asked.length,1);
 assert.deepEqual([...b.asked[0].params],[['q','Indiranaga'],['limit','8'],['lang','en'],['lon','77.6'],['lat','13.0']]);
 await b.answer(0);assert.deepEqual(b.labels(),['Indiranaga']);
 b.type('  x  ');await b.wait();assert.deepEqual([...b.asked[1].params],[['q','x'],['limit','8'],['lang','en']]);
});
test('empty, long and coordinate text abort the request in flight and ask nothing',async t=>{
 const b=box(t);
 for(const [i,text] of ['   ','é'.repeat(33),'12.97, 77.59','LATLON:12,77'].entries()){
  b.type('cafe'+i);await b.wait();assert.equal(b.asked[i].signal.aborted,false);
  b.type(text);assert.equal(b.asked[i].signal.aborted,true,text);assert.deepEqual(b.states.at(-1),{text,items:[],known:false});
  await b.answer(i);assert.deepEqual(b.labels(),[]);
 }
 await b.wait(1000);assert.equal(b.asked.length,4);
 b.type('é'.repeat(32));await b.wait();assert.equal(b.asked.length,5);
});
test('one request at a time, and a stale or aborted answer is neither shown nor cached',async t=>{
 const b=box(t);
 b.type('old');await b.wait();b.type('new');assert.equal(b.asked[0].signal.aborted,false);await b.wait();
 assert.equal(b.asked[0].signal.aborted,true);
 await b.answer(1);await b.answer(0,page('STALE'));assert.deepEqual(b.labels(),['new']);
 assert.ok(!JSON.stringify(b.states).includes('STALE'));
 b.type('old');assert.deepEqual(b.labels(),[]);await b.wait();assert.equal(b.asked.length,3);
 // An answer overtaken by typing, before the next request is sent.
 b.type('older');await b.answer(2,page('LATE'));assert.ok(!JSON.stringify(b.states).includes('LATE'));
});
test('earlier items stay only while the text extends or shortens the text they answered',async t=>{
 const b=box(t);
 b.type('ind');await b.wait();await b.answer(0);
 b.type('INDI');assert.deepEqual(b.labels(),['ind']);
 b.type('in');assert.deepEqual(b.labels(),['ind']);
 b.type('inx');assert.deepEqual(b.labels(),[]);
 b.type('ind  ');assert.deepEqual(b.labels(),['ind']);
 b.type('cafe');assert.deepEqual(b.labels(),[]);
});
test('answers are cached by text and rounded bias, least recently used dropped first',async t=>{
 const b=box(t);
 const ask=async(text,centre)=>{const before=b.asked.length;b.type(text,centre);await b.wait();if(b.asked.length>before)await b.answer(before);return b.asked.length-before;};
 assert.equal(await ask('Mg  Road',[77.61,12.97]),1);
 b.type(' mg road ',[77.64,13.02]);assert.equal(b.asked.length,1);assert.deepEqual(b.labels(),['Mg  Road']);
 assert.equal(await ask('mg road',[77.7,12.97]),1);assert.equal(await ask('mg road'),1);
 for(let i=0;i<CACHE-3;i++)await ask('n'+i);
 assert.equal(await ask('Mg Road',[77.6,13]),0);
 assert.equal(await ask('one more'),1);
 assert.equal(await ask('mg road',[77.6,13]),0);assert.equal(await ask('mg road',[77.7,13]),1);
});
test('failures and invalid pages show nothing, are not retried and are not cached',async t=>{
 const b=box(t);
 for(const [i,fail] of [r=>r.reject(Error('Search is busy.')),r=>r.resolve(null),r=>r.resolve({...page('x'),exhaustive:true})].entries()){
  b.type('cafe');await b.wait();fail(b.asked[i]);await flush();
  assert.deepEqual(b.states.at(-1),{text:'cafe',items:[],known:false});await b.wait(5000);assert.equal(b.asked.length,i+1);
 }
});
test('stop clears the timer, aborts and ignores anything late',async t=>{
 const b=box(t);
 b.type('cafe');b.stop();await b.wait(1000);assert.equal(b.asked.length,0);
 b.type('cafe');await b.wait();b.stop();assert.equal(b.asked[0].signal.aborted,true);
 const count=b.states.length;await b.answer(0);assert.equal(b.states.length,count);
});
