import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {createHash} from 'node:crypto';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/areas/')&&['./model','./response'].includes(s)?s+'.ts':s,c);}});
const {savedSnapshot,savedPage,publicSnapshot}=await import('../../apps/web/src/areas/saved.ts');
const id='12345678-1234-4123-8123-123456789abc';
function response(){const raw='{"attributes":{"decimal":0.12345678901234567890123456789,"false":false,"null":null},"geometry":{"type":"Polygon","coordinates":[[[77,12],[78,12],[78,13],[77,12]]]},"name":"ಕನ್ನಡ é"}';return {id,revision:2,lifecycle:'active',etag:`"area:${id}:2"`,document_json:raw,document_sha256:createHash('sha256').update(raw).digest('hex'),metadata_json:'{"attributes":{"decimal":0.12345678901234567890123456789,"false":false,"null":null}}',summary:{shape_sha256:'sha256:'+'a'.repeat(64),coverage_snapshot:'sha256:'+'b'.repeat(64),area_m2:10,perimeter_m:20,parts:1,holes:0,vertices:4}};}
test('canonical snapshot identity detects tampering and retains raw decimal metadata',async()=>{
 const original=response(),value=await savedSnapshot(original);assert.match(value.metadata_json,/0.12345678901234567890123456789/);assert.equal(value.document.name,'ಕನ್ನಡ é');await assert.rejects(savedSnapshot({...original,document_json:original.document_json.replace('ಕನ್ನಡ','changed')}),/identity mismatch/);
 for(const change of [{etag:'W/'+original.etag},{id:'../../other'},{revision:2.2},{committed_revision:3},{lifecycle:'draft'},{publication:'private'}])await assert.rejects(savedSnapshot({...original,...change}));
});
test('bounded summary pages reject ambiguous identifiers and malformed continuations',()=>{
 assert.deepEqual(savedPage({items:[{id,revision:1}]}).items,[{id,revision:1}]);for(const bad of [{items:Array.from({length:21},()=>({id,revision:1}))},{items:[{id,revision:1},{id,revision:2}]},{items:[],next_after:'?role=admin'},{items:[{id,revision:NaN}]}])assert.throws(()=>savedPage(bad));
});

test('repair provenance is bound to its immutable saved revision and exact typed hashes',async()=>{
 const original=response(),repair={revision:2,input_sha256:'a'.repeat(64),preview_sha256:'b'.repeat(64),algorithm:'postgis_makevalid_v1',reason:'Topology repair accepted from the displayed preview.'};
 assert.deepEqual((await savedSnapshot({...original,repair})).repair,repair);
 for(const bad of [null,{...repair,revision:1},{...repair,input_sha256:'private body'},{...repair,algorithm:'guessed'},{...repair,reason:'<script>untrusted</script>'},{...repair,owner:'other'}])await assert.rejects(savedSnapshot({...original,repair:bad}),/repair provenance/);
 assert.equal((await savedSnapshot(original)).repair,undefined);
});

test('public snapshots bind exact saved identity and explicit publication state',async()=>{
 const area={...response(),publication:'published'},value={area,content_revision:1,metadata:{items:[{id,document_json:'{"approved":true}'}]}};
 assert.equal((await publicSnapshot(value,id,2)).area.publication,'published');
 for(const bad of [{...value,area:{...area,publication:'draft'}},{...value,content_revision:2},{...value,metadata:{items:[{id:'../other',document_json:'{}'}]}}])await assert.rejects(publicSnapshot(bad,id,2));
 await assert.rejects(publicSnapshot(value,id,3));
});
