import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/areas/')&&['./composition','./resources','../net/read-bounded','../earth'].includes(s)?s+'.ts':s,c);}});
const {approximateAreaM2}=await import('../../apps/web/src/areas/preview.ts');
const {AreaDocument}=await import('../../apps/web/src/areas/document.ts');
const {editRingVertex}=await import('../../apps/web/src/areas/vertices.ts');
const {StudioResources,repairHistory,RETAINED_BYTES}=await import('../../apps/web/src/areas/resources.ts');
const {boundedBytes,boundedResponse}=await import('../../apps/web/src/net/read-bounded.ts');
const outer=[[77.6,12.97],[77.61,12.97],[77.61,12.98],[77.6,12.98],[77.6,12.97]],hole=[[77.602,12.972],[77.602,12.974],[77.604,12.974],[77.604,12.972],[77.602,12.972]],other=[[77.62,12.97],[77.63,12.97],[77.63,12.98],[77.62,12.97]];
const feature=()=>({type:'Feature',id:'owned',properties:{},geometry:{type:'MultiPolygon',coordinates:[[outer,hole],[other]]}});
const shape=d=>{const v=d.value;delete v.revision;return v;};
test('draft edits keep untouched rings exact, identity survives reordered native output and undo redo',()=>{
 const d=AreaDocument.create(feature()),original=shape(d),rings=d.draft().editorFeatures;
 rings[2].geometry=editRingVertex(rings[2].geometry,0,{type:'move',position:[77.62000000000002,12.97000000000003]});d.replaceEditor(rings.reverse());assert.deepEqual(d.value.feature.geometry.coordinates[0],[outer,hole]);assert.deepEqual(d.value.parts,original.parts);const edited=shape(d);d.undo();assert.deepEqual(shape(d),original);d.redo();assert.deepEqual(shape(d),edited);assert.throws(()=>d.replaceEditor([],0),/Stale/);
});
test('repair derivative keeps prior exact intended geometry recoverable and new component IDs explicit',()=>{
 const d=AreaDocument.create(feature()),original=shape(d);d.replaceShape({...feature(),geometry:{type:'Polygon',coordinates:[outer]}});assert.equal(d.value.parts.length,1);assert.notEqual(d.value.parts[0].id,original.parts[0].id);d.undo();assert.deepEqual(shape(d),original);d.redo();assert.equal(d.value.parts.length,1);
});
test('invalid topology stays editable without closure fabrication or nonfinite coordinates',()=>{
 const f=feature();f.geometry={type:'Polygon',coordinates:[[[77.6,12.97],[77.61,12.98],[77.6,12.98],[77.61,12.97],[77.6,12.97]]]};const d=AreaDocument.create(f);assert.deepEqual(d.value.feature.geometry,f.geometry);
 for(const bad of [[],[[[77,12],[78,12],[78,13],[NaN,12]]],[[[77,12],[78,12],[78,13],[77.1,12]]]])assert.throws(()=>AreaDocument.create({...f,geometry:{type:'Polygon',coordinates:bad}}));
});
test('native precision never replaces unchanged authoritative positions; bounded document history',()=>{
 const d=AreaDocument.create(feature());for(let i=0;i<105;i++){const rings=d.draft().editorFeatures;rings[1].geometry=editRingVertex(rings[1].geometry,0,{type:'move',position:[77.602+i/1e6,12.972]});d.replaceEditor(rings);}assert.equal(d.history.undo,100);assert.deepEqual(d.value.feature.geometry.coordinates[1],[other]);
});
test('large draft and repair histories evict old bytes through undo redo and new edits',()=>{
 const f=feature();f.properties.large='x'.repeat(600000);const d=AreaDocument.create(f);
 for(let i=0;i<24;i++){const rings=d.draft().editorFeatures;rings[0].geometry=editRingVertex(rings[0].geometry,0,{type:'move',position:[77.6+i/1e6,12.97]});d.replaceEditor(rings);assert.ok(d.historyBytes<=RETAINED_BYTES);}
 assert.ok(d.history.undo<24);for(let i=0;i<12;i++){d.undo();assert.ok(d.historyBytes<=RETAINED_BYTES);}for(let i=0;i<12;i++){d.redo();assert.ok(d.historyBytes<=RETAINED_BYTES);}
 let history=[];for(let i=0;i<30;i++)history=repairHistory(history,{before:'x'.repeat(300000),after:'y'.repeat(300000),reason:String(i)});
 assert.ok(new TextEncoder().encode(JSON.stringify(history)).byteLength<=RETAINED_BYTES);assert.ok(history.length<30);assert.equal(history.at(-1).reason,'29');
});
test('studio closes superseded requests and downloads immediately and disposal is repeatable',t=>{
 t.mock.timers.enable({apis:['setTimeout']});const live=new Set();let revoked=0;
 t.mock.method(URL,'createObjectURL',()=>{const u='blob:owned-'+live.size;live.add(u);return u;});t.mock.method(URL,'revokeObjectURL',u=>{assert.ok(live.delete(u));revoked++;});
 const owner=new StudioResources(),first=owner.request(),second=owner.request();assert.ok(first.signal.aborted);first.finish();assert.equal(second.signal.aborted,false);t.mock.timers.tick(4999);assert.equal(second.signal.aborted,false);t.mock.timers.tick(1);assert.ok(second.signal.aborted);
 owner.objectURL(new Blob(['owned']));owner.dispose();owner.dispose();assert.equal(live.size,0);assert.equal(revoked,1);t.mock.timers.tick(10000);assert.equal(revoked,1);
 const next=owner.request();next.finish();t.mock.timers.tick(5000);assert.equal(next.signal.aborted,false);owner.objectURL(new Blob(['second']));t.mock.timers.tick(1000);assert.equal(live.size,0);assert.equal(revoked,2);
});
test('response bytes are bounded while streaming, bad UTF8 is refused and readers release on every exit',async()=>{
 for(const declared of [false,true]){let cancelled=0,reads=0;const stream=new ReadableStream({pull(c){reads++;c.enqueue(new Uint8Array(8));},cancel(){cancelled++;}}),response=new Response(stream,{headers:declared?{'Content-Length':'100'}:{}});await assert.rejects(boundedResponse(response,new AbortController().signal,10),/byte budget/);assert.equal(cancelled,1);assert.equal(stream.locked,false);assert.ok(reads<=3);}
 let cancelled=0;const broken=new ReadableStream({start(c){c.enqueue(new Uint8Array([255]));},cancel(){cancelled++;}});await assert.rejects(boundedResponse(new Response(broken),new AbortController().signal,10));assert.equal(cancelled,1);assert.equal(broken.locked,false);
 assert.equal(await boundedResponse(new Response('ಕನ್ನಡ'),new AbortController().signal,100),'ಕನ್ನಡ');
});
test('cancelling an outstanding stream read releases the reader and its source',async()=>{
 let cancelled=0;const stream=new ReadableStream({cancel(){cancelled++;}}),controller=new AbortController(),result=boundedResponse(new Response(stream),controller.signal,100);controller.abort();await assert.rejects(result,{name:'AbortError'});assert.equal(cancelled,1);assert.equal(stream.locked,false);
});

test('bytes are joined in order, refused by the caller’s own error, and a time limit is not told as a cancel',async()=>{
 const stream=()=>new ReadableStream({start(c){c.enqueue(new Uint8Array([1,2]));c.enqueue(new Uint8Array([3]));c.close();}}),refused=why=>Error('refused '+why);
 assert.deepEqual(await boundedBytes(new Response(stream()),3,refused),new Uint8Array([1,2,3]));
 await assert.rejects(boundedBytes(new Response(stream()),2,refused),/refused long/);
 await assert.rejects(boundedBytes(new Response(null),2,refused),/refused empty/);
 const failed=new ReadableStream({start(c){c.error(Error('line lost'));}});await assert.rejects(boundedBytes(new Response(failed),2,refused),/line lost/);assert.equal(failed.locked,false);
 const cut=new AbortController(),open=new ReadableStream({start(c){c.enqueue(new Uint8Array([1]));}}),result=boundedBytes(new Response(open),3,refused,cut.signal);
 cut.abort(new DOMException('late','TimeoutError'));await assert.rejects(result,{name:'TimeoutError'});assert.equal(open.locked,false);
});

test('approximate draft area follows independent spherical rectangles holes parts and bounds without mutation',()=>{
 const radius=6371008.8,radians=Math.PI/180;
 const rectangle=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];
 // Analytic latitude-strip area is independent of the polygon edge summation.
 const analytic=(y,w,h)=>radius**2*w*radians*(Math.sin((y+h)*radians)-Math.sin(y*radians));
 for(const latitude of [12.2,28.2]){
  const shell=rectangle(77.2,latitude,.02,.02),inner=rectangle(77.205,latitude+.005,.005,.005);
  const geometry={type:'Polygon',coordinates:[shell,inner]},before=JSON.stringify(geometry),want=analytic(latitude,.02,.02)-analytic(latitude+.005,.005,.005);
  assert.ok(Math.abs(approximateAreaM2(geometry)-want)<.001);assert.equal(JSON.stringify(geometry),before);
  const reversed={type:'Polygon',coordinates:geometry.coordinates.map(r=>r.toReversed())};assert.ok(Math.abs(approximateAreaM2(reversed)-want)<.001);
  assert.ok(Math.abs(approximateAreaM2({type:'MultiPolygon',coordinates:[geometry.coordinates,[rectangle(78,latitude,.01,.01)]]})-(want+analytic(latitude,.01,.01)))<.001);
 }
 for(const coordinates of [[],[[]],[[[0,0],[1,0],[1,1],[0,.1]]],[[[181,0],[182,0],[182,1],[181,0]]],[[[0,0],[1,0],[1,NaN],[0,0]]]])assert.equal(approximateAreaM2({type:'Polygon',coordinates}),null);
 assert.equal(approximateAreaM2({type:'Polygon',coordinates:[Array.from({length:25001},(_,i)=>[i===25000?0:i/25000,0])]}),null);
});
