import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {ReleaseClient,publicJSON}=await import('../../apps/web/src/map/release.ts');
const base='https://maps.example/maps-service/';
function context(c='a'){const release=c.repeat(64);return {contract:1,release,synthetic:true,expires_at_utc:new Date(Date.now()+60000).toISOString(),services:Object.fromEntries(['graph','tiles','search'].map(s=>[s,base+`v1/sets/${release}/${s}/`]))};}
const json=(body,status=200,release='a'.repeat(64))=>new Response(JSON.stringify(body),{status,headers:{'X-Maps-Release':release,'X-Maps-Contract':'1'}});
test('context upgrade refusals retain reload classification without replacing a pin',async()=>{
 const original=globalThis.fetch;let calls=0;
 try{for(const status of [409,426]){globalThis.fetch=async()=>{calls++;return json({code:'CLIENT_UPGRADE_REQUIRED'},status);};const client=new ReleaseClient(base);await assert.rejects(client.connect(),/RELEASE_RELOAD_REQUIRED/);assert.equal(client.pin,undefined);}assert.equal(calls,2);}finally{globalThis.fetch=original;}
});
test('explicit compiled candidate contract pins versioned context and response identity',async()=>{
 const original=globalThis.fetch,rows=[],p=context();p.contract=2;for(const k of Object.keys(p.services))p.services[k]=p.services[k].replace('/v1/','/v2/');
 globalThis.fetch=async(url,init)=>{rows.push(String(url));return rows.length===1?json(p):new Response('{}',{headers:{'X-Maps-Release':p.release,'X-Maps-Contract':'2'}});};
 try{const c=new ReleaseClient(base,2);assert.equal((await c.connect()).contract,2);await c.fetch('graph','units');assert.ok(rows[0].endsWith('/v2/context'));assert.ok(rows[1].includes('/v2/sets/'));assert.throws(()=>new ReleaseClient(base,3),/INVALID_RELEASE_BASE/);}finally{globalThis.fetch=original;}
});
test('release base URL constructor validates protocol, credentials, query, fragment and trailing slash',()=>{
 assert.ok(new ReleaseClient(base));
 for(const bad of ['ftp://maps.example/maps-service/','https://user:pass@maps.example/maps-service/','https://maps.example/maps-service/?query=1','https://maps.example/maps-service/#frag','https://maps.example/maps-service'])
  assert.throws(()=>new ReleaseClient(bad),/INVALID_RELEASE_BASE/);
});
test('concurrent context responses pin the whole workspace once',async()=>{
 const original=globalThis.fetch;const waiting=[];globalThis.fetch=()=>new Promise(r=>waiting.push(r));
 try{const client=new ReleaseClient(base);const first=client.connect(),second=client.connect();waiting[1](json(context('b')));await second;waiting[0](json(context()));assert.equal((await first).release,'b'.repeat(64));assert.equal((await client.connect()).release,'b'.repeat(64));assert.ok(Object.isFrozen(client.pin.services));}finally{globalThis.fetch=original;}
});
test('public POST and encoded query use the original pin and omit all credentials',async()=>{
 const original=globalThis.fetch,rows=[],pinned=context();pinned.services.postal=base+`v1/sets/${pinned.release}/postal/`;globalThis.fetch=async(url,init)=>{rows.push({url:String(url),init});return rows.length===1?json(pinned):json({ok:true});};
 try{const c=new ReleaseClient(base);await c.connect();await c.fetch('search','search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));await c.fetch('graph','directions',undefined,{locations:[{lon:77,lat:12}]});assert.equal(rows[1].url,context().services.search+'search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));assert.equal(rows[2].init.method,'POST');assert.deepEqual(JSON.parse(rows[2].init.body),{locations:[{lon:77,lat:12}]});await c.fetch('postal','123456?release_id=owned');assert.equal(rows[3].url,pinned.services.postal+'123456?release_id=owned');for(const r of rows){assert.equal(r.init.credentials,'omit');assert.equal(r.init.redirect,'error');assert.equal(r.init.cache,'no-store');assert.equal(r.init.referrerPolicy,'no-referrer');}assert.equal(rows[1].init.method,'GET');assert.equal(rows[1].init.headers.Accept,'application/json');assert.equal(rows[2].init.headers['Content-Type'],'application/json');for(const p of ['../query','%2e%2e/query','/query','query#x','https://other/query','','query\\next','query/./next'])assert.throws(()=>c.url('graph',p));for(const p of [base+'v1/sets/'+'b'.repeat(64)+'/tiles/style.json','https://other/style.json',c.pin.services.tiles+'x?secret=1'])assert.throws(()=>c.resource(p));assert.equal(c.resource(c.pin.services.tiles+'glyphs/{fontstack}/{range}.pbf'),c.pin.services.tiles+'glyphs/%7Bfontstack%7D/%7Brange%7D.pbf');}finally{globalThis.fetch=original;}
});
test('expiry, mismatch and unavailable fail without fetching a new context; domain errors retain status',async()=>{
 const original=globalThis.fetch;let response=json(context()),count=0;globalThis.fetch=async()=>{count++;return response;};
 try{const c=new ReleaseClient(base);await c.connect();assert.throws(()=>c.url('postal','123456'),/RELEASE_CAPABILITY_UNAVAILABLE/);for(const [status,release,code] of [[409,'a','RELEASE_RELOAD_REQUIRED'],[426,'a','RELEASE_RELOAD_REQUIRED'],[429,'a','RELEASE_BUSY'],[503,'a','RELEASE_UNAVAILABLE'],[200,'b','RELEASE_CONTEXT_MISMATCH']]){response=json({},status,release.repeat(64));await assert.rejects(c.fetch('graph','query'),new RegExp(code));assert.equal(c.pin.release,'a'.repeat(64));}response=json({error:{code:'NO_ROUTE'}},422);assert.equal((await c.fetch('graph','query')).status,422);await assert.rejects(c.request('graph','query'),/RELEASE_UNAVAILABLE/);assert.equal(count,8);for(const h of [{headers:new Headers({'X-Maps-Contract':'1'})},{headers:new Headers({'X-Maps-Release':'a'.repeat(64)})},{headers:new Headers({'X-Maps-Release':'a'.repeat(64),'X-Maps-Contract':'2'})}]){response=new Response('{}',{status:200,...h});await assert.rejects(c.fetch('graph','query'),/RELEASE_CONTEXT_MISMATCH/);assert.equal(c.pin.release,'a'.repeat(64));}assert.equal(count,11);const p=context();p.expires_at_utc=new Date(Date.now()-1000).toISOString();response=json(p);await assert.rejects(new ReleaseClient(base).connect(),/INVALID_RELEASE_CONTEXT/);for(const mutate of [p=>p.services.postal='https://other/',p=>p.services.postal=base+'v1/sets/'+'b'.repeat(64)+'/postal/',p=>p.services.postal=12,p=>p.services.search='https://other/',p=>p.services=null,p=>p.contract=2,p=>p.release=['a'.repeat(64)],p=>p.expires_at_utc=[p.expires_at_utc]]){const p=context();mutate(p);response=json(p);await assert.rejects(new ReleaseClient(base).connect());}}finally{globalThis.fetch=original;}
});
test('a busy answer is not an outage: it reports no failure and no recovery, and the pin stays',async()=>{
 const original=globalThis.fetch,seen=[];let response=json(context());globalThis.fetch=async()=>response;
 try{const c=new ReleaseClient(base);await c.connect();c.onFailure=code=>seen.push(code);c.onRecovery=()=>seen.push('recovered');
  // The gateway refuses without the headers of a release, and says when to come back.
  const busy=()=>response=new Response('{"code":"ADMISSION_EXCEEDED"}',{status:429,headers:{'Retry-After':'2'}});
  busy();await assert.rejects(c.fetch('graph','directions'),e=>e.code==='RELEASE_BUSY'&&e.after===2);
  response=json({});await c.fetch('graph','query');assert.deepEqual(seen,[]);
  response=json({},503);await assert.rejects(c.fetch('graph','query'),/RELEASE_UNAVAILABLE/);
  busy();await assert.rejects(c.fetch('graph','query'),/RELEASE_BUSY/);assert.deepEqual(seen,['RELEASE_UNAVAILABLE']);
  response=json({});await c.fetch('graph','query');assert.deepEqual(seen,['RELEASE_UNAVAILABLE','recovered']);assert.equal(c.pin.release,'a'.repeat(64));
 }finally{globalThis.fetch=original;}
});
test('context decoding is bounded independently of declared length',async()=>{
 await assert.rejects(publicJSON(new Response('x'.repeat(65537))),/INVALID_RELEASE_CONTEXT/);await assert.rejects(publicJSON(new Response(new Uint8Array([255]))),/INVALID_RELEASE_CONTEXT/);assert.deepEqual(await publicJSON(json({ok:true})),{ok:true});
 const maxBody='"'+'x'.repeat(65534)+'"';assert.equal(new TextEncoder().encode(maxBody).length,65536);assert.equal(await publicJSON(new Response(maxBody)),'x'.repeat(65534));
 const splitStream=new ReadableStream({start(controller){controller.enqueue(new Uint8Array([0x22,0x63,0x61,0x66,0xc3]));controller.enqueue(new Uint8Array([0xa9,0x22]));controller.close();}});assert.equal(await publicJSON(new Response(splitStream)),'café');
 await assert.rejects(publicJSON(new Response(null)),/INVALID_RELEASE_CONTEXT/);await assert.rejects(publicJSON(new Response('{')),/INVALID_RELEASE_CONTEXT/);
});

test('cancelled context cannot leave a pin; transport logs contain safe categories only',async()=>{
 const original=globalThis.fetch,log=console.info,rows=[];console.info=s=>rows.push(JSON.parse(s));
 try{const abort=new AbortController();globalThis.fetch=async()=>{abort.abort();return json(context());};const c=new ReleaseClient(base);await assert.rejects(c.connect(abort.signal));assert.equal(c.pin,undefined);
 globalThis.fetch=async()=>{throw Error('private raw canary');};await assert.rejects(c.connect(),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).stage,'context_transport');assert.equal(rows.at(-1).operation,'public_release');assert.equal(typeof rows.at(-1).elapsed_ms,'number');assert.ok(!JSON.stringify(rows).includes('private raw canary'));
 const badIdentity=context();badIdentity.services.search='https://private-source-canary.example/';
 for(const [body,stage,code] of [['{private-source-canary','context_decode','INVALID_RELEASE_CONTEXT'],[new Uint8Array([255]),'context_decode','INVALID_RELEASE_CONTEXT'],['"'+'x'.repeat(65535)+'"','context_decode','INVALID_RELEASE_CONTEXT'],[JSON.stringify({...context(),contract:2}),'context_identity','INVALID_RELEASE_CONTEXT'],[JSON.stringify(badIdentity),'context_identity','RELEASE_CONTEXT_MISMATCH']]){
  const bad=new ReleaseClient(base),callbacks=[];bad.onFailure=code=>callbacks.push(code);
  globalThis.fetch=async()=>new Response(body,{headers:{'X-Request-ID':'decode-42'}});const before=rows.length;
  await assert.rejects(bad.connect(),new RegExp(code));assert.equal(bad.pin,undefined);assert.deepEqual(callbacks,[]);assert.equal(rows.length,before+1);
  const entry=rows.at(-1);assert.deepEqual(Object.keys(entry).sort(),['cause','elapsed_ms','operation','request_id','stage']);assert.equal(entry.operation,'public_release');assert.equal(entry.stage,stage);assert.equal(entry.cause,code);assert.equal(entry.request_id,'decode-42');assert.ok(Number.isFinite(entry.elapsed_ms)&&entry.elapsed_ms>=0);
 }
 assert.ok(!JSON.stringify(rows).includes('private-source-canary'));
  globalThis.fetch=async()=>json(context());await c.connect();
 globalThis.fetch=async()=>new Response('{}',{status:503,headers:{'X-Request-ID':'owned-42'}});await assert.rejects(c.fetch('graph','query'),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).request_id,'owned-42');
  globalThis.fetch=async()=>new Response('{}',{status:503,headers:{'X-Request-ID':'bad id'}});await assert.rejects(c.fetch('graph','query'),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).request_id,null);
  const cbClient=new ReleaseClient(base);const cbCodes=[];cbClient.onFailure=code=>cbCodes.push(code);globalThis.fetch=async()=>json(context());await cbClient.connect();globalThis.fetch=async()=>json({},503);await assert.rejects(cbClient.fetch('graph','query'),/RELEASE_UNAVAILABLE/);assert.deepEqual(cbCodes,['RELEASE_UNAVAILABLE']);assert.equal(cbClient.pin.release,'a'.repeat(64));
 assert.ok(!JSON.stringify(rows).includes('private raw canary'));
 }finally{globalThis.fetch=original;console.info=log;}
});

test('recovery clears only after every failed public service returns a successful pinned response',async()=>{
 const original=globalThis.fetch;let response=json(context()),recovered=0;globalThis.fetch=async()=>response;
 try{const c=new ReleaseClient(base);await c.connect();c.onRecovery=()=>recovered++;response=json({},503);await assert.rejects(c.fetch('graph','capabilities'));await assert.rejects(c.fetch('search','search?q=test'));response=json({});await c.fetch('tiles','map.json');assert.equal(recovered,0);await c.fetch('graph','capabilities');assert.equal(recovered,0);response=json({error:{code:'OUT_OF_COVERAGE'}},422);await c.fetch('search','search?q=test');assert.equal(recovered,0);response=json({});await c.fetch('search','search?q=test');assert.equal(recovered,1);await c.fetch('graph','capabilities');assert.equal(recovered,1);
 }finally{globalThis.fetch=original;}
});
test('the deploy checks still load the browser\'s own checkers',async()=>{
 const {spawnSync}=await import('node:child_process'),{fileURLToPath}=await import('node:url');
 for(const [name,input,answer] of [['web_search_check',{pages:[{}]},'refused page 0'],['web_directions_check',{request:{},response:{}},'refused']]){
  const run=spawnSync(process.execPath,[fileURLToPath(new URL('../../scripts/deploy/'+name+'.mjs',import.meta.url))],{input:JSON.stringify(input),encoding:'utf8'});
  assert.equal(run.stderr,'',name);assert.match(run.stdout,new RegExp('^'+answer),name);
 }
});
