import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/metadata/')&&['../net/read-bounded','../json-members'].includes(s)?s+'.ts':s,c);},load(url,c,next){const loaded=next(url,c);return url.endsWith('/metadata/client.ts')?{...loaded,source:loaded.source.toString().replaceAll('import.meta.env.BASE_URL',"'/'")}:loaded;}});
const {members,object}=await import('../../apps/web/src/json-members.ts');
const {setField,document,snapshot,page,request,Failure}=await import('../../apps/web/src/metadata/client.ts');
const id='12345678-1234-4123-8123-123456789abc';
test('raw edits preserve decimal and Unicode lexemes with inert prototype keys',()=>{
 const raw='{"d":0.123456789012345678901,"é":false,"é":null,"__proto__":{"constructor":"<script>"}}';const edited=setField(raw,'added','0');assert.match(edited,/0\.123456789012345678901/);assert.equal(members(edited).get('é'),'false');assert.equal(members(edited).get('é'),'null');assert.equal({}.constructor,Object);assert.equal(members(setField(edited,'added',undefined)).has('added'),false);
 assert.throws(()=>members('{"a":1,"\\u0061":2}'),/DUPLICATE_KEY/);assert.throws(()=>members('[]'));const input=document({id,revision:1},raw,null,'','','[]');assert.match(input,/0\.123456789012345678901/);assert.equal(members(input).get('attributes'),raw);const road=document({id,revision:7,kind:'road_section'},raw,null,'','','[]');assert.equal(members(road).get('subject_kind'),'"road_section"');assert.equal(members(road).get('subject_revision'),'"7"');assert.equal(members(road).get('attributes'),raw);assert.equal(object(new Map([['__proto__','false']])),'{"__proto__":false}');
});
test('snapshot hash and page validation reject identity ambiguity',async()=>{
 const raw=document({id,revision:1},'{"n":null,"zero":0,"false":false}',null,'','','[]');const document_sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw))),x=>x.toString(16).padStart(2,'0')).join('');const value={id,revision:1,etag:`"metadata:${id}:1"`,lifecycle:'draft',document_json:raw,document_sha256};assert.equal((await snapshot(value)).document_json,raw);await assert.rejects(snapshot({...value,document_json:raw.replace('false','true')}),/identity mismatch/);assert.throws(()=>page({items:[{id,revision:1},{id,revision:1}]}));assert.throws(()=>page({items:[],next_after:'?role=admin'}));
 const pageItems=n=>Array.from({length:n},(_,i)=>({id:`12345678-1234-4123-8123-${String(i+1).padStart(12,'0')}`,revision:1}));
 assert.equal(page({items:pageItems(0)}).items.length,0);
 assert.equal(page({items:pageItems(19)}).items.length,19);
 assert.equal(page({items:pageItems(20)}).items.length,20);
 assert.throws(()=>page({items:pageItems(21)}),/Invalid metadata page/);
 assert.equal(page({items:[{id,revision:1}]}).items[0].revision,1);
 assert.equal(page({items:[{id,revision:7}]}).items[0].revision,7);
 assert.throws(()=>page({items:[{id,revision:0}]}),/Invalid metadata page/);
 assert.throws(()=>page({items:[{id,revision:-1}]}),/Invalid metadata page/);
 assert.throws(()=>page({items:[{id,revision:1.5}]}),/Invalid metadata page/);
 assert.throws(()=>page({items:[{id,revision:9007199254740992}]}),/Invalid metadata page/);
 assert.throws(()=>page({items:[{id,revision:'1'}]}),/Invalid metadata page/);
});

test('metadata known denials classify status before consuming bodies in both namespaces',async()=>{
 const beforeFetch=globalThis.fetch,beforeLocation=globalThis.location;globalThis.location={origin:'https://owned.test'};try{for(const namespace of ['metadata','road-metadata'])for(const status of [401,403,404]){let cancelled=false;globalThis.fetch=async(url,options)=>{assert.equal(url.pathname,'/api/v1/'+namespace+'/records');assert.equal(options.credentials,'same-origin');assert.equal(options.headers['X-CSRF-Token'],'a'.repeat(43));return {status,ok:false,body:{cancel:async()=>{cancelled=true;}},text:async()=>{throw Error('must not read refusal');}};};await assert.rejects(request('records',new AbortController().signal,{method:'POST',key:'owned-key',body:'{}'},namespace,'a'.repeat(43)),e=>e instanceof Failure&&e.status===status&&e.message==='Metadata access is unavailable.');assert.equal(cancelled,true);}}finally{globalThis.fetch=beforeFetch;if(beforeLocation===undefined)delete globalThis.location;else globalThis.location=beforeLocation;}
});
