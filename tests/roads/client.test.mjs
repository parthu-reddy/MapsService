import {test} from 'node:test';import assert from 'node:assert/strict';import {registerHooks} from 'node:module';
import './response-capture.test.mjs';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/roads/')&&['../net/read-bounded','../earth'].includes(s)?s+'.ts':s,c);},load(url,c,next){const loaded=next(url,c);return url.endsWith('/roads/client.ts')?{...loaded,source:loaded.source.toString().replaceAll('import.meta.env.BASE_URL',"'/'")}:loaded;}});
const {fraction,clipped,selection,catalog,snapshot,roadPage,clickedFraction,request,Failure}=await import('../../apps/web/src/roads/client.ts');
const id='12345678-1234-4123-8123-123456789abc',e={edge_id:'18446744073709551615',segment_id:'a',road_id:id,forward:true,carriageway:'north',level:0,node_ids:['a','b'],geometry:[[0,0],[1,1]],shape:[[0,0],[0,1],[1,1]]},c={road_id:id,graph_release:'graph',profile_release:'profile',catalog_sha256:'a'.repeat(64),edges:[e]};
test('exact decimal percentages reject malformed and out of range tokens',()=>{for(const [input,want]of [['0',0],['0.0001',1],['12.3403',123403],['99.9999',999999],['100',1000000]])assert.equal(fraction(input),want);for(const value of ['-1','1e1','NaN','0.00001','100.0001','01',' 2'])assert.throws(()=>fraction(value));});
test('curved clipping retains its corner and reversed path order without enlarging point scope',()=>{catalog(c);const p=clipped(e,250000,750000);assert.equal(p.length,3);assert.deepEqual(p[1],[0,1]);assert.ok(p[0][1]>.49&&p[0][1]<.51);assert.ok(p[2][0]>.49&&p[2][0]<.51);assert.deepEqual(clipped(e,750000,250000),p.toReversed());assert.equal(clipped(e,500000,500000).length,1);const v=selection(c,[{edge_id:e.edge_id,from_ppm:123403,to_ppm:873543}],'interval','selected');assert.equal(v.spans[0].edge_id,'18446744073709551615');assert.throws(()=>selection(c,[{edge_id:e.edge_id,from_ppm:750000,to_ppm:250000}],'interval','selected'));assert.throws(()=>catalog({...c,edges:[{...e,edge_id:18446744073709551615}]}));});
test('road snapshots require exact hashes and safe saved identities',async()=>{const v={document_json:'{}',document_sha256:'a'.repeat(64)};await assert.rejects(snapshot(v),/identity mismatch/);assert.throws(()=>catalog({...c,edges:[e,e]}));});
test('road list pages validate item bounds, duplicate identity, cursors and UTF-8 label byte limits',()=>{
 const pageItems=n=>Array.from({length:n},(_,i)=>({id:`12345678-1234-4123-8123-${String(i+1).padStart(12,'0')}`,label:'Road'}));
 assert.equal(roadPage({items:pageItems(0)}).items.length,0);
 assert.equal(roadPage({items:pageItems(19)}).items.length,19);
 assert.equal(roadPage({items:pageItems(20)}).items.length,20);
 assert.throws(()=>roadPage({items:pageItems(21)}),/Road list is invalid/);
 assert.throws(()=>roadPage({items:[{id,label:'Road'},{id,label:'Road'}]}),/Road list is invalid/);
 assert.equal(roadPage({items:pageItems(1),next_after:id}).next_after,id);
 assert.throws(()=>roadPage({items:pageItems(1),next_after:'not-a-uuid'}),/Road list is invalid/);
 const enc=new TextEncoder(),validLabel='é'.repeat(128),invalidLabel=validLabel+'a';
 assert.equal(enc.encode(validLabel).length,256);
 assert.equal(enc.encode(invalidLabel).length,257);
 assert.equal(roadPage({items:[{id,label:validLabel}]}).items[0].label,validLabel);
 assert.throws(()=>roadPage({items:[{id,label:invalidLabel}]}),/Road list is invalid/);
});

test('closed physical edges preserve full/reverse traversal and distinct point seam identities',async()=>{
 const loop={...e,node_ids:['a','a'],geometry:[[0,0],[0,0]],shape:[[0,0],[0,1],[1,1],[0,0]]},lc={...c,edges:[loop]};
 catalog(lc);assert.deepEqual(clipped(loop,0,1000000),loop.shape);assert.deepEqual(clipped(loop,1000000,0),loop.shape.toReversed());
 const start=selection(lc,[{edge_id:loop.edge_id,from_ppm:0,to_ppm:0}],'point','selected'),end=selection(lc,[{edge_id:loop.edge_id,from_ppm:1000000,to_ppm:1000000}],'point','selected');
 assert.deepEqual(start.anchors,end.anchors);assert.notDeepEqual(start.spans,end.spans);
 const full=selection(lc,[{edge_id:loop.edge_id,from_ppm:0,to_ppm:1000000},{edge_id:loop.edge_id,from_ppm:0,to_ppm:1000000}],'section','selected');assert.equal(full.spans.length,2);
 const document_json=JSON.stringify({schema_version:1,graph_release:c.graph_release,profile_release:c.profile_release,catalog_sha256:c.catalog_sha256,state:'matched',selection:full,bindings:full.spans.map(s=>({...s,edge:loop}))}),digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(document_json)),document_sha256=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
 assert.equal((await snapshot({document_json,document_sha256})).binding.bindings.length,2);
 for(const bad of [{...loop,shape:undefined},{...loop,node_ids:['a','b']},{...e,node_ids:['a','a']},{...loop,shape:[[0,0],[0,1],[0,0]]},{...loop,shape:[[0,0],[0,1],[0,0],[0,1],[0,0]]},{...loop,shape:[[0,0],[0,0],[1,1],[0,0]]}])assert.throws(()=>catalog({...lc,edges:[bad]}));
});

// Distinct interaction contract: choose only a supplied directed graph shape,
// including its curved interior; a nearby road/level cannot be inferred here.
test('clicked graph points retain curve fractions and refuse far or malformed positions',()=>{
 const straight={...e,geometry:[[77.63,12.992],[77.636,12.992]],shape:[[77.63,12.992],[77.636,12.992]]};
 assert.equal(clickedFraction(straight,[77.634,12.992]),666667);
 assert.equal(clickedFraction({...straight,forward:false,level:1},[77.634,12.992]),666667);
 assert.equal(clickedFraction(straight,[77.63,12.992]),0);
 assert.equal(clickedFraction(straight,[77.636,12.992]),1000000);
 const curve={...e,geometry:[[77.63,12.99],[77.634,12.994]],shape:[[77.63,12.99],[77.634,12.99],[77.634,12.994]]};
 const n=clickedFraction(curve,[77.634,12.992]);assert.ok(n>746000&&n<748000);assert.equal(clipped(curve,n,n).length,1);assert.ok(Math.abs(clipped(curve,n,n)[0][1]-12.992)<1e-8);
 assert.throws(()=>clickedFraction(curve,[77.633,12.992]),/within 50 metres/);
 assert.throws(()=>clickedFraction(curve,[NaN,12.99]),/Invalid road point/);
 assert.throws(()=>clickedFraction({...curve,shape:[[77.63,12.99],[77.63,12.99]]},[77.63,12.99]),/Invalid road point/);
});

// Status authority is available before a malformed, oversized or stalled body.
test('road denied responses preserve typed status before reading an untrusted body',async()=>{
 const beforeFetch=globalThis.fetch,beforeLocation=globalThis.location;globalThis.location={origin:'https://owned.test'};
 try{for(const status of [401,403,404]){let read=false,cancelled=false;globalThis.fetch=async()=>({status,ok:false,body:{cancel:async()=>{cancelled=true;}},text:async()=>{read=true;throw Error('must not parse');}});await assert.rejects(request('sections/'+id,new AbortController().signal),e=>e instanceof Failure&&e.status===status&&e.message==='Road selection access is unavailable.');assert.equal(read,false);assert.equal(cancelled,true);}}finally{globalThis.fetch=beforeFetch;if(beforeLocation===undefined)delete globalThis.location;else globalThis.location=beforeLocation;}
});
