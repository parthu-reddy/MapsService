import {test,beforeEach} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({
 resolve(s,c,next){return next(c.parentURL?.includes('/apps/web/src/')&&/^\.\.?\//.test(s)&&!/\.[a-z]+$/.test(s)?s+'.ts':s,c);},
 load(url,c,next){const r=next(url,c);if(url.includes('/apps/web/src/')&&r.source)r.source=String(r.source).replaceAll('import.meta.env.BASE_URL',"'/'").replaceAll('import.meta.env.VITE_MAPS_AUTH_MODE',"'java'");return r;},
});
const api=await import('../../apps/web/src/places/api.ts');
const requests=await import('../../apps/web/src/places/requests.ts');
const {PlacesStore,findSaved}=await import('../../apps/web/src/places/store.ts');

const csrf='c'.repeat(43),AT='2026-12-23T10:00:00.000000Z';
const uuid=n=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
const place=(n,extra={})=>({id:uuid(n),revision:1,label:'Secret label '+n,kind:'starred',point:[77.123456,12.5+n/1000],created_at:AT,updated_at:AT,...extra});
const receipt=(n,revision=2)=>({event_id:uuid(900),resource_id:uuid(n),revision,epoch:1});
const answer=(value,status=200,cache='private, no-store')=>new Response(JSON.stringify(value),{status,headers:{'content-type':'application/json','Cache-Control':cache}});
const refusal=(status,code)=>answer({error:{code,message:'private server text',request_id:'r'}},status);
let calls,queue,logs;
console.info=line=>logs.push(line);
beforeEach(()=>{
 calls=[];queue=[];logs=[];
 globalThis.fetch=async(url,init)=>{calls.push({url:String(url),...init});const next=queue.shift();if(next===undefined)throw Error('unexpected request '+url);return typeof next==='function'?next(init):next;};
});
function fake(session={authenticated:true,subject:'one'}){
 const port={session,cleared:0,getSnapshot:()=>({session:port.session}),mutationProof:()=>csrf,
  privateRead:async read=>{try{return await read(new AbortController().signal);}catch(error){port.cleared++;throw error;}}};
 return port;
}
const page=(items,next_after)=>answer({items,...(next_after?{next_after}:{})});
async function loaded(items,port=fake()){const store=new PlacesStore(port);queue.push(page(items));await store.load();assert.equal(store.getSnapshot().status,'ready');calls.length=0;return store;}
const home=extra=>place(1,{kind:'home',...extra});

test('signed out sends nothing',async()=>{
 const store=new PlacesStore(fake({authenticated:false}));
 await store.load();await store.validate(new AbortController().signal);await store.save(api.placeInput('starred','x',[1,2]),'a');await store.again();await store.undo();
 assert.deepEqual(calls,[]);assert.equal(store.getSnapshot().places.length,0);
});
test('each operation sends exactly its headers, body and cache rules',async()=>{
 const input=api.placeInput('starred','Cafe',[77.5,12.9],'osm:node:5'),old=place(1,{revision:3});
 for(const [write,method,path,match,body] of [
  [api.createWrite(input),'POST','',undefined,{label:'Cafe',kind:'starred',feature_ref:'osm:node:5',point:[77.5,12.9]}],
  [api.replaceWrite(old,input),'PUT','/'+old.id,`"place:${old.id}:3"`,input],
  [api.archiveWrite(old),'POST',`/${old.id}/archive`,`"place:${old.id}:3"`,{}],
  [api.archiveWrite(old,'restore'),'POST',`/${old.id}/restore`,`"place:${old.id}:3"`,{}]]){
  calls.length=0;queue.push(answer(receipt(1)));await requests.writePlace(write,csrf,new AbortController().signal);
  const [sent]=calls;
  assert.equal(sent.url,'/api/v1/places'+path);assert.equal(sent.method,method);assert.deepEqual(JSON.parse(sent.body),body);
  assert.deepEqual([sent.credentials,sent.cache,sent.redirect],['same-origin','no-store','error']);
  assert.match(write.key,/^[A-Za-z0-9_-]{16,128}$/);
  assert.deepEqual(sent.headers,{Accept:'application/json','Content-Type':'application/json','X-CSRF-Token':csrf,'Idempotency-Key':write.key,...(match?{'If-Match':match}:{})});
 }
 calls.length=0;queue.push(page([place(1)],uuid(1)),page([place(2)]));
 assert.equal((await requests.listPlaces(new AbortController().signal)).length,2);
 assert.deepEqual(calls.map(c=>[c.url,c.method,c.headers]),[['/api/v1/places?limit=50','GET',{Accept:'application/json'}],[`/api/v1/places?limit=50&after=${uuid(1)}`,'GET',{Accept:'application/json'}]]);
});
test('a list is at most ten pages and refuses repeats',async()=>{
 const signal=new AbortController().signal;
 for(let n=1;n<=10;n++)queue.push(page([place(n)],uuid(n)));
 assert.equal((await requests.listPlaces(signal)).length,10);assert.equal(queue.length,0);assert.equal(calls.length,10);
 queue.push(page([place(1)],uuid(1)),page([place(1)]));await assert.rejects(requests.listPlaces(signal),/INVALID_RESPONSE/);
 queue.push(page([place(2)],uuid(2)),page([place(3)],uuid(2)));await assert.rejects(requests.listPlaces(signal),/INVALID_RESPONSE/);
});
test('answers outside the contract are refused',async()=>{
 const bad=[{extra:1},{id:'x'},{revision:0},{revision:1.5},{kind:'shop'},{label:''},{label:'é'.repeat(33)},{label:'a\nb'},{point:[181,0]},{point:[0,91]},{point:[1]},{point:['1','2']},{feature_ref:'osm:node:0'},{feature_ref:null},{created_at:'2026-12-23'},{updated_at:undefined}];
 for(const change of bad)assert.throws(()=>requests.checkPlace(JSON.parse(JSON.stringify({...place(1),...change}))),/INVALID_RESPONSE/,JSON.stringify(change));
 assert.throws(()=>requests.checkPage({items:[],total:0}));assert.throws(()=>requests.checkPage({items:Array.from({length:51},(_,n)=>place(n))}));
 assert.throws(()=>requests.checkReceipt({...receipt(1),label:'x'}));
 for(const cache of ['public, no-store','private','no-store',''])await assert.rejects((queue.push(answer({items:[]},200,cache)),requests.listPlaces(new AbortController().signal)),/INVALID_RESPONSE/,cache);
 queue.push(answer({items:[],padding:'x'.repeat(70000)}));await assert.rejects(requests.listPlaces(new AbortController().signal),/UNREACHABLE/);
});
test('an answer after a clear, or for another account, is dropped',async()=>{
 for(const between of [(store)=>store.clear('inactive'),(store,port)=>{port.session={authenticated:true,subject:'two'};}])for(const use of ['load','validate']){
  const port=fake(),store=new PlacesStore(port);let release;
  queue.push(()=>new Promise(done=>release=done));
  const running=use==='load'?store.load():store.validate(new AbortController().signal);
  while(!release)await new Promise(setImmediate);
  between(store,port);release(page([place(1)]));await running;
  assert.equal(store.getSnapshot().places.length,0,use);
 }
});
test('a clear empties everything at once and tells the listeners',async()=>{
 const store=await loaded([place(1)]);let seen;store.subscribe(()=>seen=store.getSnapshot().places.length);
 store.clear('inactive');assert.equal(seen,0);assert.equal(store.getSnapshot().status,'idle');
});
test('the access check reloads, and empties on failure without throwing',async()=>{
 const port=fake(),store=await loaded([place(1)],port),signal=new AbortController().signal;
 queue.push(page([place(1),place(2)]));await store.validate(signal);assert.equal(store.getSnapshot().places.length,2);
 for(const failing of [refusal(503,'PLACES_UNAVAILABLE'),()=>{throw new TypeError('network');},answer({items:[1]})]){
  queue.push(failing);await store.validate(signal);assert.equal(store.getSnapshot().places.length,0);assert.equal(store.getSnapshot().status,'failed');
 }
 // Cleared, then checked again: the list comes back.
 store.clear('inactive');queue.push(page([place(1)]));await store.validate(signal);assert.equal(store.getSnapshot().places.length,1);
 queue.push(refusal(403,'DENIED'));await store.validate(signal);
 assert.equal(store.getSnapshot().problem,'Saved places are not available for this account.');
 calls.length=0;await store.validate(signal);assert.deepEqual(calls,[],'a denied account is not asked again');
 assert.equal(port.cleared,0);
});
test('the first read is asked for once, whichever of the two starts it',async()=>{
 const store=new PlacesStore(fake());queue.push(page([place(1)]));
 const checking=store.validate(new AbortController().signal);assert.equal(store.getSnapshot().status,'loading');await checking;
 assert.equal(store.getSnapshot().status,'ready');assert.equal(calls.length,1);
});
test('a refused list is returned to the private read, not thrown through it',async()=>{
 for(const status of [403,404,503]){const port=fake(),store=new PlacesStore(port);queue.push(refusal(status,'DENIED'));await store.load();assert.equal(port.cleared,0);assert.equal(store.getSnapshot().places.length,0);}
});
test('an unknown outcome keeps the key and body for the retry; account changes drop it',async()=>{
 const input=api.placeInput('starred','Mine',[1,2]);
 for(const failing of [()=>{throw new TypeError('network');},refusal(503,'PLACES_UNAVAILABLE'),refusal(504,'PLACES_UNAVAILABLE')]){
  const store=await loaded([]);queue.push(failing);await store.save(input,'a');
  assert.equal(store.getSnapshot().retry,true);const [first]=calls;calls.length=0;
  store.clear('inactive');assert.equal(store.getSnapshot().retry,true);
  queue.push(answer(receipt(1,1)),page([place(1)]));await store.again();
  assert.equal(calls[0].body,first.body);assert.equal(calls[0].headers['Idempotency-Key'],first.headers['Idempotency-Key']);assert.equal(store.getSnapshot().retry,false);
 }
 for(const reason of ['signed_out','account_changed','authority_changed']){
  const store=await loaded([]);queue.push(refusal(503,'X'));await store.save(input,'a');calls.length=0;
  store.clear(reason);assert.equal(store.getSnapshot().retry,false);await store.again();assert.deepEqual(calls,[]);
 }
 const port=fake(),other=await loaded([],port);queue.push(refusal(503,'X'));await other.save(input,'a');calls.length=0;
 port.session={authenticated:true,subject:'two'};await other.again();assert.deepEqual(calls,[],'another account never sends it');
});
test('refusals become sentences and are not retried',async()=>{
 for(const [status,code,text] of [[409,'PLACE_LIMIT','You have 500 saved places. Remove one to save another.'],[401,'SIGN_IN_REQUIRED','Sign in again to save places.'],
  [429,'ADMISSION_EXCEEDED','Too many requests. Wait a moment and try again.'],[403,'DENIED','Saved places are not available for this account.'],[409,'IDEMPOTENCY_CONFLICT','Your places are not available right now. Try again.']]){
  const port=fake(),store=await loaded([],port);queue.push(refusal(status,code));await store.save(api.placeInput('starred','x',[1,2]),'a');
  assert.equal(store.getSnapshot().notice.text,text);assert.equal(store.getSnapshot().retry,false);assert.equal(port.cleared,0);
 }
 const old=place(1),store=await loaded([old]);queue.push(refusal(412,'STALE_REVISION'),page([{...old,revision:2}]));await store.rename(old,'New');
 assert.equal(store.getSnapshot().notice.text,'This place changed somewhere else. Your list is up to date now.');assert.equal(store.getSnapshot().places[0].revision,2);
});
test('a taken Home is asked about once and then replaced',async()=>{
 const old=home({revision:4}),input=api.placeInput('home','New home',[3,4]),store=await loaded([old]);
 await store.save(input,'a');assert.deepEqual(calls,[]);assert.equal(store.getSnapshot().ask.input.kind,'home');
 queue.push(answer(receipt(1,5)),page([{...old,revision:5}]));await store.confirmReplace();
 assert.equal(calls[0].method,'PUT');assert.equal(calls[0].url,'/api/v1/places/'+old.id);assert.equal(calls[0].headers['If-Match'],`"place:${old.id}:4"`);assert.equal(store.getSnapshot().ask,null);
 // The list here did not know about the Work the server holds.
 const stale=await loaded([]),work=place(2,{kind:'work'});queue.push(refusal(409,'PLACE_KIND_TAKEN'),page([work]));
 await stale.save(api.placeInput('work','x',[1,2]),'a');
 assert.equal(stale.getSnapshot().notice.text,'You already have a Work. Replace it?');assert.equal(stale.getSnapshot().ask.input.kind,'work');
});
test('removing offers an undo that restores the new revision',async()=>{
 const old=place(1),store=await loaded([old]);
 queue.push(answer(receipt(1,2)),page([]));await store.remove(old);
 assert.equal(store.getSnapshot().notice.text,'Removed from your places.');
 calls.length=0;queue.push(answer(receipt(1,3)),page([old]));await store.undo();
 assert.equal(calls[0].url,`/api/v1/places/${old.id}/restore`);assert.equal(calls[0].headers['If-Match'],`"place:${old.id}:2"`);assert.equal(store.getSnapshot().removed,null);
});
test('labels are cut to 64 bytes between characters',()=>{
 assert.equal(api.cutLabel('a'.repeat(70)),'a'.repeat(64));
 assert.equal(api.cutLabel('é'.repeat(40)),'é'.repeat(32));
 assert.equal(api.cutLabel('a'+'ಕ'.repeat(30)),'a'+'ಕ'.repeat(21));
 assert.equal(api.cutLabel('a'.repeat(63)+'😀'),'a'.repeat(63));
 assert.equal(api.cutLabel(' \n\ud800 '),'Saved place');
 assert.ok(requests.checkPlace(place(1,{label:api.cutLabel('😀'.repeat(20))})));
 assert.equal('feature_ref' in api.placeInput('starred','x',[1,2],'pin:560001'),false);
 assert.throws(()=>api.placeInput('starred','x',[200,2]));
});
test('a place already saved is found by feature or by point to six decimals',()=>{
 const list=[place(1,{feature_ref:'osm:way:7'}),place(2)];
 assert.equal(findSaved(list,[0,0],'osm:way:7').id,uuid(1));
 assert.equal(findSaved(list,[77.1234562,12.502],'osm:way:9').id,uuid(2));
 assert.equal(findSaved(list,[77.123458,12.502]),undefined);
});
test('logs carry fixed fields and nothing private',async()=>{
 const store=await loaded([place(1,{feature_ref:'osm:node:424242'})]);
 queue.push(refusal(503,'PLACES_UNAVAILABLE'));await store.save(api.placeInput('starred','Secret home address',[77.987654,13.456789],'osm:node:515151'),'osm:node:515151');
 queue.push(answer({items:[place(3,{extra:'Secret'})]}));await store.validate(new AbortController().signal);
 assert.equal(logs.length,2);
 for(const line of logs){assert.deepEqual(Object.keys(JSON.parse(line)).sort(),['elapsed_ms','error_kind','operation','run_id','stage']);assert.doesNotMatch(line,/Secret|77\.|13\.45|osm:|private server text/);}
});

test('a sign-out before the request code has arrived sends nothing',async()=>{
 const port=fake(),store=await loaded([],port),signals=[];
 globalThis.fetch=async(url,init)=>{signals.push(init.signal.aborted);throw init.signal.reason;};
 const saving=store.save({kind:'starred',label:'Secret label',point:[77.1,12.5]},'x');
 port.session={authenticated:false};store.clear('logout');await saving;
 assert.deepEqual(signals.filter(aborted=>!aborted),[]);assert.deepEqual(store.getSnapshot().places,[]);
});
