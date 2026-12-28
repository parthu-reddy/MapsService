import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {createHash} from 'node:crypto';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/areas/')&&['./model','../net/read-bounded','./saved','./discovery','../auth-lifecycle'].includes(s)?s+'.ts':s,c);},load(url,c,next){const loaded=next(url,c);return (url.endsWith('/areas/saved.ts')||url.endsWith('/areas/discovery.ts')||url.endsWith('/auth-lifecycle.ts'))?{...loaded,source:loaded.source.toString().replaceAll('import.meta.env.BASE_URL',"'/'").replaceAll('import.meta.env.VITE_MAPS_AUTH_MODE',"'oidc-fixture'")}:loaded;}});
const {savedSnapshot,savedPage,publicSnapshot,savedAreaExport,areaRequest,AreaFailure}=await import('../../apps/web/src/areas/saved.ts');
const {areaDiscovery,areaSearchQuery,findSavedAreas,sameAreaDiscovery}=await import('../../apps/web/src/areas/discovery.ts');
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

test('saved export binds exact raw canonical bytes, strong revision and private attachment headers',async()=>{
 const beforeFetch=globalThis.fetch,beforeLocation=globalThis.location;globalThis.location={origin:'https://owned.test'};
 const area=await savedSnapshot(response()),raw=`{"format":"maps-area-v1","crs":"EPSG:4326","document":${area.document_json}}`,headers={'ETag':area.etag,'Content-Type':'application/json','Content-Disposition':`attachment; filename="area-${id}.json"`,'Cache-Control':'private, no-store'};
 try{globalThis.fetch=async(url,options)=>{assert.equal(url.pathname,'/api/v1/areas/'+id+'/export');assert.equal(options.cache,'no-store');assert.equal(options.credentials,'same-origin');return new Response(raw,{headers});};assert.equal(await savedAreaExport(area,new AbortController().signal),raw);assert(raw.includes('0.12345678901234567890123456789'));
 for(const changes of [{'ETag':`"area:${id}:1"`},{'Cache-Control':'public, no-store'},{'Cache-Control':'private, max-age=60'},{'Content-Type':'text/html'},{'Content-Disposition':'attachment; filename="other.json"'}]){globalThis.fetch=async()=>new Response(raw,{headers:{...headers,...changes}});await assert.rejects(savedAreaExport(area,new AbortController().signal),/identity/);}
 globalThis.fetch=async()=>new Response(raw.replace('0.12345678901234567890123456789','0.12345678901234568'),{headers});await assert.rejects(savedAreaExport(area,new AbortController().signal),/differs/);
 }finally{globalThis.fetch=beforeFetch;if(beforeLocation===undefined)delete globalThis.location;else globalThis.location=beforeLocation;}
});
test('saved area denied reads and exports classify status without parsing untrusted bodies',async()=>{
 const beforeFetch=globalThis.fetch,beforeLocation=globalThis.location;globalThis.location={origin:'https://owned.test'};try{for(const status of [401,403,404]){let cancelled=0;globalThis.fetch=async()=>({status,ok:false,body:{cancel:async()=>{cancelled++;}},text:async()=>{throw Error('refusal body must not be read');}});await assert.rejects(areaRequest('/'+id,new AbortController().signal),e=>e instanceof AreaFailure&&e.status===status);await assert.rejects(savedAreaExport(response(),new AbortController().signal),e=>e instanceof AreaFailure&&e.status===status);assert.equal(cancelled,2);}}finally{globalThis.fetch=beforeFetch;if(beforeLocation===undefined)delete globalThis.location;else globalThis.location=beforeLocation;}
});

test('area discovery pages bound display data and opaque cursors without document fields',()=>{
 const item={id,kind:'area',revision:2,label:'ಕ'.repeat(85)+'x'},items=n=>Array.from({length:n},(_,i)=>({...item,id:`00000000-0000-4000-8000-${String(i+1).padStart(12,'0')}`}));
 assert.equal(areaDiscovery({items:items(20),next_cursor:'owned_cursor'}).items.length,20);assert.equal(areaDiscovery({items:[]}).items.length,0);assert.equal(sameAreaDiscovery({items:[item],next_cursor:'old_nonce'},{items:[item],next_cursor:'new_nonce'}),true);assert.equal(sameAreaDiscovery({items:[item],next_cursor:'old_nonce'},{items:[item]}),false);assert.equal(sameAreaDiscovery({items:[item]},{items:[{...item,revision:3}]}),false);
 for(const value of [{items:items(21)},{items:[item,item]},{items:[{...item,kind:'metadata'}]},{items:[{...item,label:'x'.repeat(257)}]},{items:[{...item,revision:1.1}]},{items:[{...item,geometry:{}}]},{items:[{...item,label_truncated:'true'}]},{items:[],next_cursor:'cursor'},{items:[item],next_cursor:'https://other.test'},{items:[item],total_count:1}])assert.throws(()=>areaDiscovery(value),/invalid page/);
 const query='<script>&ಕನ್ನಡ',params=areaSearchQuery(query,undefined);assert.equal(params.get('q'),query);assert.equal(params.get('limit'),'20');assert.equal(areaSearchQuery('ಕ'.repeat(42)+'xx',undefined).get('q').length,44);
 for(const q of ['ಕ'.repeat(43),'a\u0000b','a\nb','\ud800'])assert.throws(()=>areaSearchQuery(q,undefined));assert.throws(()=>areaSearchQuery('ok','../cursor'));
});
test('area discovery transport requires fresh private JSON and never repeats a continuation',async()=>{
 const beforeFetch=globalThis.fetch,beforeLocation=globalThis.location;globalThis.location={origin:'https://owned.test'};const item={id,kind:'area',revision:2,label:'Exact label'},headers={'Content-Type':'application/json','Cache-Control':'private, no-store'};
 try{globalThis.fetch=async(url,options)=>{assert.equal(url.pathname,'/api/v1/search/resources');assert.equal(url.searchParams.get('q'),'Exact & label');assert.equal(options.cache,'no-store');assert.equal(options.credentials,'same-origin');return new Response(JSON.stringify({items:[item],next_cursor:'next_cursor'}),{headers});};assert.equal((await findSavedAreas('Exact & label',undefined,new AbortController().signal)).items[0].id,id);
 globalThis.fetch=async()=>new Response(JSON.stringify({items:[item],next_cursor:'same_cursor'}),{headers});await assert.rejects(findSavedAreas('Exact','same_cursor',new AbortController().signal),/repeated/);
 globalThis.fetch=async()=>new Response(JSON.stringify({items:[item]}),{headers:{...headers,'Cache-Control':'public, max-age=60'}});await assert.rejects(findSavedAreas('Exact',undefined,new AbortController().signal),/unavailable/);
 globalThis.fetch=async()=>new Response('not JSON',{status:403});await assert.rejects(findSavedAreas('Exact',undefined,new AbortController().signal),e=>e instanceof AreaFailure&&e.status===403);
 }finally{globalThis.fetch=beforeFetch;if(beforeLocation===undefined)delete globalThis.location;else globalThis.location=beforeLocation;}
});
