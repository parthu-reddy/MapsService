import {test} from 'node:test';
import assert from 'node:assert/strict';
import {ReleaseClient,publicJSON,publicStartup} from '../../apps/web/src/map/release.ts';
const base='https://maps.example/maps-service/';
function context(c='a'){const release=c.repeat(64);return {contract:1,release,synthetic:true,expires_at_utc:new Date(Date.now()+60000).toISOString(),services:Object.fromEntries(['graph','tiles','search'].map(s=>[s,base+`v1/sets/${release}/${s}/`]))};}
const json=(body,status=200,release='a'.repeat(64))=>new Response(JSON.stringify(body),{status,headers:{'X-Maps-Release':release,'X-Maps-Contract':'1'}});
test('concurrent context responses pin the whole workspace once',async()=>{
 const original=globalThis.fetch;const waiting=[];globalThis.fetch=()=>new Promise(r=>waiting.push(r));
 try{const client=new ReleaseClient(base);const first=client.connect(),second=client.connect();waiting[1](json(context('b')));await second;waiting[0](json(context()));assert.equal((await first).release,'b'.repeat(64));assert.equal((await client.connect()).release,'b'.repeat(64));assert.ok(Object.isFrozen(client.pin.services));}finally{globalThis.fetch=original;}
});
test('public POST and encoded query use the original pin and omit all credentials',async()=>{
 const original=globalThis.fetch,rows=[];globalThis.fetch=async(url,init)=>{rows.push({url:String(url),init});return rows.length===1?json(context()):json({ok:true});};
 try{const c=new ReleaseClient(base);await c.connect();await c.fetch('search','search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));await c.fetch('graph','directions',undefined,{locations:[{lon:77,lat:12}]});assert.equal(rows[1].url,context().services.search+'search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));assert.equal(rows[2].init.method,'POST');assert.deepEqual(JSON.parse(rows[2].init.body),{locations:[{lon:77,lat:12}]});for(const r of rows){assert.equal(r.init.credentials,'omit');assert.equal(r.init.redirect,'error');assert.equal(r.init.cache,'no-store');}for(const p of ['../query','%2e%2e/query','/query','query#x','https://other/query'])assert.throws(()=>c.url('graph',p));for(const p of [base+'v1/sets/'+'b'.repeat(64)+'/tiles/style.json','https://other/style.json',c.pin.services.tiles+'x?secret=1'])assert.throws(()=>c.resource(p));assert.equal(c.resource(c.pin.services.tiles+'glyphs/{fontstack}/{range}.pbf'),c.pin.services.tiles+'glyphs/%7Bfontstack%7D/%7Brange%7D.pbf');}finally{globalThis.fetch=original;}
});
test('expiry, mismatch and unavailable fail without fetching a new context; domain errors retain status',async()=>{
 const original=globalThis.fetch;let response=json(context()),count=0;globalThis.fetch=async()=>{count++;return response;};
 try{const c=new ReleaseClient(base);await c.connect();for(const [status,release,code] of [[409,'a','RELEASE_RELOAD_REQUIRED'],[426,'a','RELEASE_RELOAD_REQUIRED'],[503,'a','RELEASE_UNAVAILABLE'],[200,'b','RELEASE_CONTEXT_MISMATCH']]){response=json({},status,release.repeat(64));await assert.rejects(c.fetch('graph','query'),new RegExp(code));assert.equal(c.pin.release,'a'.repeat(64));}response=json({error:{code:'NO_ROUTE'}},422);assert.equal((await c.fetch('graph','query')).status,422);assert.equal(count,6);const p=context();p.expires_at_utc=new Date(Date.now()-1000).toISOString();response=json(p);await assert.rejects(new ReleaseClient(base).connect(),/INVALID_RELEASE_CONTEXT/);for(const mutate of [p=>p.services.search='https://other/',p=>p.services=null,p=>p.contract=2,p=>p.release=['a'.repeat(64)],p=>p.expires_at_utc=[p.expires_at_utc]]){const p=context();mutate(p);response=json(p);await assert.rejects(new ReleaseClient(base).connect());}}finally{globalThis.fetch=original;}
});
test('context and bootstrap decoding are bounded independently of declared length',async()=>{
 await assert.rejects(publicJSON(new Response('x'.repeat(65537))),/INVALID_RELEASE_CONTEXT/);await assert.rejects(publicJSON(new Response(new Uint8Array([255]))),/INVALID_RELEASE_CONTEXT/);assert.deepEqual(await publicJSON(json({ok:true})),{ok:true});
 const original=globalThis.fetch;const rows=[];let response;
 globalThis.fetch=async(url,init)=>{rows.push({url,init});return response;};
 try{
  for(const prefix of ['/','/maps-service/']){
   const expected=prefix+'api/v1/release/';response=new Response(JSON.stringify({version:1,base:expected}),{headers:{'content-type':'application/json'}});
   assert.equal(await publicStartup(prefix,new AbortController().signal),expected);assert.equal(rows.at(-1).url,expected+'bootstrap');assert.equal(rows.at(-1).init.credentials,'omit');assert.equal(rows.at(-1).init.redirect,'error');
  }
  for(const body of ['{}','null','{',' '.repeat(1025),JSON.stringify({version:1,base:'https://other.example/'}),JSON.stringify({version:2,base:'/api/v1/release/'})]){response=new Response(body,{headers:{'content-type':'application/json'}});assert.equal(await publicStartup('/',new AbortController().signal),null);}
  response=new Response('{}',{status:404});assert.equal(await publicStartup('/',new AbortController().signal),null);
 }finally{globalThis.fetch=original;}
});

test('cancelled context cannot leave a pin; transport logs contain safe categories only',async()=>{
 const original=globalThis.fetch,log=console.info,rows=[];console.info=s=>rows.push(JSON.parse(s));
 try{const abort=new AbortController();globalThis.fetch=async()=>{abort.abort();return json(context());};const c=new ReleaseClient(base);await assert.rejects(c.connect(abort.signal));assert.equal(c.pin,undefined);
 globalThis.fetch=async()=>{throw Error('private raw canary');};await assert.rejects(c.connect(),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).stage,'context_transport');assert.equal(rows.at(-1).operation,'public_release');assert.equal(typeof rows.at(-1).elapsed_ms,'number');assert.ok(!JSON.stringify(rows).includes('private raw canary'));
 assert.equal(await publicStartup('/',new AbortController().signal),null);assert.equal(rows.at(-1).stage,'startup_discovery_transport');assert.equal(rows.at(-1).cause,'discovery_unavailable');assert.ok(!JSON.stringify(rows).includes('private raw canary'));
 }finally{globalThis.fetch=original;console.info=log;}
});
