import {test,beforeEach,afterEach,mock} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {offline,sendOnline,onlineTimeout}=await import('../../apps/web/src/online.ts');
const {ReleaseClient}=await import('../../apps/web/src/map/release.ts');
const kept={navigator:Object.getOwnPropertyDescriptor(globalThis,'navigator'),fetch:globalThis.fetch};
let on;const go=value=>{on=value;window.dispatchEvent(new Event(value?'online':'offline'));};
const settle=()=>new Promise(done=>setImmediate(done));
beforeEach(()=>{on=true;globalThis.window=new EventTarget();Object.defineProperty(globalThis,'navigator',{configurable:true,value:{get onLine(){return on;}}});mock.method(console,'info',()=>{});});
afterEach(()=>{delete globalThis.window;Object.defineProperty(globalThis,'navigator',kept.navigator);globalThis.fetch=kept.fetch;mock.timers.reset();mock.restoreAll();});

test('a question waits while offline, is sent once when the connection is back, and is dropped when the visitor moves on',async()=>{
 let sent=0;const send=async()=>++sent;
 assert.equal(await sendOnline(send),1);
 go(false);assert.ok(offline());
 const waiting=sendOnline(send);await settle();assert.equal(sent,1);
 const left=new AbortController(),dropped=sendOnline(send,left.signal);left.abort();
 await assert.rejects(dropped,{name:'AbortError'});await assert.rejects(sendOnline(send,left.signal),{name:'AbortError'});
 go(true);assert.equal(await waiting,2);assert.equal(sent,2);
});
test('an answer lost with the connection is asked for again; any other failure is reported at once',async()=>{
 let tries=0;
 const lost=sendOnline(async()=>{if(++tries===1){go(false);throw TypeError('network');}return 'answer';});
 await settle();assert.equal(tries,1);go(true);assert.equal(await lost,'answer');assert.equal(tries,2);
 await assert.rejects(sendOnline(async()=>{tries++;throw Error('refused');}),/refused/);assert.equal(tries,3);
});
test('a time limit does not run while offline, starts afresh afterwards, and fires once at most',()=>{
 mock.timers.enable({apis:['setTimeout']});let fired=0;
 onlineTimeout(()=>fired++,8000);mock.timers.tick(7000);go(false);mock.timers.tick(60000);assert.equal(fired,0);
 go(true);mock.timers.tick(7999);assert.equal(fired,0);mock.timers.tick(1);assert.equal(fired,1);
 go(false);go(true);mock.timers.tick(60000);assert.equal(fired,1);
 const end=onlineTimeout(()=>fired++,8000);end();go(false);go(true);mock.timers.tick(60000);assert.equal(fired,1);
});
test('a pinned release waits with its question, and the start of the page does not',async()=>{
 const base='https://maps.example/',release='a'.repeat(64);let calls=0;
 globalThis.fetch=async()=>{calls++;if(offline())throw TypeError('network');return new Response('{}',{headers:{'X-Maps-Release':release,'X-Maps-Contract':'1'}});};
 const client=new ReleaseClient(base),failures=[];client.onFailure=code=>failures.push(code);
 client.adopt({contract:1,release,synthetic:true,expires_at_utc:new Date(Date.now()+60000).toISOString(),services:Object.fromEntries(['graph','tiles','search'].map(s=>[s,base+`v1/sets/${release}/${s}/`]))});
 go(false);const answer=client.fetch('search','search?q=x');await settle();assert.equal(calls,0);
 go(true);assert.ok((await answer).ok);assert.equal(calls,1);assert.deepEqual(failures,[]);
 go(false);await assert.rejects(new ReleaseClient(base).connect(),/RELEASE_UNAVAILABLE/);assert.equal(calls,2);
});
test('only questions wait: nothing that saves is sent later, unseen',async()=>{
 const src=new URL('../../apps/web/src/',import.meta.url),users=[];
 for(const file of (await readdir(src,{recursive:true})).filter(f=>/\.tsx?$/.test(f)))if(/\bsendOnline\(/.test(await readFile(new URL(file,src),'utf8')))users.push(file);
 assert.deepEqual(users.sort(),['map/business-places.ts','map/directions.ts','map/discovery.ts','map/postal.ts','map/release.ts']);
});
