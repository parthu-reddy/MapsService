import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/metadata/')&&s==='../areas/response'?s+'.ts':s,c);}});
const {members,object,setField,document,snapshot,page}=await import('../../apps/web/src/metadata/client.ts');
const id='12345678-1234-4123-8123-123456789abc';
test('raw edits preserve decimal and Unicode lexemes with inert prototype keys',()=>{
 const raw='{"d":0.123456789012345678901,"é":false,"é":null,"__proto__":{"constructor":"<script>"}}';const edited=setField(raw,'added','0');assert.match(edited,/0\.123456789012345678901/);assert.equal(members(edited).get('é'),'false');assert.equal(members(edited).get('é'),'null');assert.equal({}.constructor,Object);assert.equal(members(setField(edited,'added',undefined)).has('added'),false);
 assert.throws(()=>members('{"a":1,"\\u0061":2}'),/DUPLICATE_KEY/);assert.throws(()=>members('[]'));const input=document({id,revision:1},raw,null,'','','[]');assert.match(input,/0\.123456789012345678901/);assert.equal(members(input).get('attributes'),raw);const road=document({id,revision:7,kind:'road_section'},raw,null,'','','[]');assert.equal(members(road).get('subject_kind'),'"road_section"');assert.equal(members(road).get('subject_revision'),'"7"');assert.equal(members(road).get('attributes'),raw);assert.equal(object(new Map([['__proto__','false']])),'{"__proto__":false}');
});
test('snapshot hash and page validation reject identity ambiguity',async()=>{
 const raw=document({id,revision:1},'{"n":null,"zero":0,"false":false}',null,'','','[]');const document_sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw))),x=>x.toString(16).padStart(2,'0')).join('');const value={id,revision:1,etag:`"metadata:${id}:1"`,lifecycle:'draft',document_json:raw,document_sha256};assert.equal((await snapshot(value)).document_json,raw);await assert.rejects(snapshot({...value,document_json:raw.replace('false','true')}),/identity mismatch/);assert.throws(()=>page({items:[{id,revision:1},{id,revision:1}]}));assert.throws(()=>page({items:[],next_after:'?role=admin'}));
});
