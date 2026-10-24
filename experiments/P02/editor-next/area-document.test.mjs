import test from 'node:test';
import assert from 'node:assert/strict';
import {TerraDrawPolygonMode, TerraDrawExtend} from 'terra-draw';
import {AreaDocument,HISTORY_LIMIT} from './area-document.ts';

const rectangle=(x,y,w=4,h=4)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];
const outer=rectangle(76,10),hole=rectangle(77,11,1,1),second=rectangle(82,10,2,2);
const props={'ಕನ್ನಡ':{nullable:null,list:[true,2,'हिन्दी']},role:'descriptive'};
const feature=(coordinates=[outer,hole],type='Polygon')=>({type:'Feature',id:'area-stable',properties:structuredClone(props),geometry:{type,coordinates:structuredClone(coordinates)}});
const ring=coords=>({type:'Feature',id:crypto.randomUUID(),properties:{mode:'polygon',untrustedRole:'outer'},geometry:{type:'Polygon',coordinates:[structuredClone(coords)]}});
const first=d=>d.value.parts[0];

test('serialized revision retains feature, metadata, component/ring UUIDs and exact coordinates across new sessions',()=>{
  const d=AreaDocument.create(feature()),before=d.value;
  const restored=AreaDocument.restore(d.serialize());
  assert.deepEqual(restored.value,before);assert.deepEqual(restored.draft(),d.draft());
  assert.deepEqual(restored.value.feature,feature());assert.deepEqual(restored.history,{undo:0,redo:0});
  const leaked=d.value;leaked.parts[0].id='corrupt';leaked.feature.geometry.coordinates[0][0][0]=0;
  assert.deepEqual(d.value,before);
});

test('actual vendor validator/store accepts durable rings and output order/properties cannot change canonical roles',()=>{
  const d=AreaDocument.create(feature([[outer,hole],[second]],'MultiPolygon'));
  const store=new TerraDrawExtend.GeoJSONStore(),mode=new TerraDrawPolygonMode();
  mode.register({mode:'polygon',store,coordinatePrecision:9,project:(x,y)=>({x,y}),unproject:(x,y)=>({lng:x,lat:y}),setDoubleClickToZoom:()=>{},setCursor:()=>{},onChange:()=>{},onSelect:()=>{},onDeselect:()=>{},onFinish:()=>{}});
  const added=store.load(d.draft().editorFeatures,item=>mode.validateFeature(item));assert.equal(added.length,3);assert.ok(added.every(r=>r.valid));
  const out=store.copyAll().reverse();out.forEach(f=>f.properties={mode:'polygon',partId:'forged',ringRole:'outer'});
  assert.equal(d.replaceEditor(out),false);assert.deepEqual(d.value.feature,feature([[outer,hole],[second]],'MultiPolygon'));
});

test('add a hole to the selected component only, keep old IDs, and undo/redo restores the same new identity',()=>{
  const d=AreaDocument.create(feature([[outer,hole],[second]],'MultiPolygon')),before=d.value;
  const target=d.value.parts[1].id,newHole=rectangle(82.4,10.4,.5,.5);
  d.addHole(target,ring(newHole));const after=d.value,newId=after.parts[1].holeRingIds[0];
  assert.deepEqual(after.feature.geometry.coordinates,[[outer,hole],[second,newHole]]);
  assert.deepEqual(after.parts[0],before.parts[0]);assert.equal(after.parts[1].outerRingId,before.parts[1].outerRingId);
  assert.equal(d.undo(),true);assert.deepEqual(d.value.feature,before.feature);assert.deepEqual(d.value.parts,before.parts);
  assert.equal(d.redo(),true);assert.equal(d.value.parts[1].holeRingIds[0],newId);assert.deepEqual(d.value.feature,after.feature);
  assert.equal(d.value.revision,3);assert.deepEqual(AreaDocument.restore(d.serialize()).value,d.value);
});

test('add/remove an exterior is an explicit atomic part operation with stable surviving IDs and preserved hole',()=>{
  const d=AreaDocument.create(feature()),before=d.value;
  d.addPart(ring(second));const added=d.value;
  assert.deepEqual(added.feature.geometry,feature([[outer,hole],[second]],'MultiPolygon').geometry);
  assert.deepEqual(added.parts[0],before.parts[0]);
  d.removeRing(added.parts[0].outerRingId);
  assert.deepEqual(d.value.feature.geometry,{type:'MultiPolygon',coordinates:[[second]]});
  assert.deepEqual(d.value.parts,[added.parts[1]]);
  assert.throws(()=>d.removeRing(d.value.parts[0].outerRingId),/last part/);
  assert.equal(d.undo(),true);assert.deepEqual(d.value.parts,added.parts);assert.deepEqual(d.value.feature,added.feature);
  assert.equal(d.undo(),true);assert.deepEqual(d.value.feature,before.feature);assert.deepEqual(d.value.parts,before.parts);
});

test('remove a hole by ID without index-based identity drift; no silent Polygon/MultiPolygon conversion',()=>{
  const another=rectangle(78.2,11,.5,.5),d=AreaDocument.create(feature([outer,hole,another]));
  const ids=first(d);d.removeRing(ids.holeRingIds[0]);
  assert.deepEqual(d.value.feature.geometry,{type:'Polygon',coordinates:[outer,another]});
  assert.deepEqual(first(d).holeRingIds,[ids.holeRingIds[1]]);assert.equal(first(d).outerRingId,ids.outerRingId);
  d.undo();assert.deepEqual(first(d),ids);
  const multi=AreaDocument.create(feature([[outer]],'MultiPolygon'));assert.equal(multi.value.feature.geometry.type,'MultiPolygon');
});

test('stale edit/structural results reject and never add history or mutate canonical state',()=>{
  const d=AreaDocument.create(feature()),stale=d.value.revision,staleDraft=d.draft();d.addPart(ring(second));const before=d.serialize(),history=d.history;
  for(const act of [()=>d.replaceEditor(staleDraft.editorFeatures,stale),()=>d.addHole(first(d).id,ring(hole),stale),()=>d.addPart(ring(rectangle(85,10)),stale),()=>d.removeRing(first(d).outerRingId,stale)])assert.throws(act,/Stale/);
  assert.equal(d.serialize(),before);assert.deepEqual(d.history,history);
});

test('rejected structural changes preserve canonical data, old revision, undo and redo stacks',()=>{
  const d=AreaDocument.create(feature());d.addPart(ring(second));d.undo();const before=d.serialize(),history=d.history;
  for(const act of [()=>d.addHole('unknown',ring(hole)),()=>d.removeRing('unknown'),()=>d.addHole(first(d).id,ring(rectangle(85,10))),()=>d.addHole(first(d).id,ring(hole)),()=>d.addPart(ring(rectangle(78,11))),()=>d.addPart({...ring(second),geometry:{type:'MultiPolygon',coordinates:[[second]]}})])assert.throws(act);
  assert.equal(d.serialize(),before);assert.deepEqual(d.history,history);assert.equal(d.redo(),true);
});

test('edit a single ring through vendor output; reject missing, duplicate, extra, unknown or topologically invalid output',()=>{
  const d=AreaDocument.create(feature()),draft=d.draft(),ids=first(d);
  const edited=structuredClone(draft.editorFeatures);edited[1].geometry.coordinates[0][1]=[78.1,11];
  // The known hole extends rightwards while staying strictly in its exterior.
  d.replaceEditor(edited);assert.deepEqual(first(d),ids);assert.deepEqual(d.value.feature.properties,props);
  assert.deepEqual(d.value.feature.geometry.coordinates[0],outer);
  const good=d.draft().editorFeatures,before=d.serialize();
  for(const out of [good.slice(1),[good[0],good[0]], [...good,ring(second)],good.map((f,i)=>i?{...f,id:crypto.randomUUID()}:f),good.map((f,i)=>i?{...f,geometry:{type:'Polygon',coordinates:[rectangle(90,10)]}}:f)])assert.throws(()=>d.replaceEditor(out));
  assert.equal(d.serialize(),before);
});

test('branch after undo clears redo only on a valid change; no-op output preserves history',()=>{
  const d=AreaDocument.create(feature());d.addPart(ring(second));d.undo();const history=d.history;
  assert.equal(d.replaceEditor(d.draft().editorFeatures),false);assert.deepEqual(d.history,history);
  d.addPart(ring(rectangle(86,10)));assert.equal(d.redo(),false);assert.deepEqual(d.history,{undo:1,redo:0});
});

test('bounded history retains exactly the latest 100 edits with monotonic revisions',()=>{
  const d=AreaDocument.create(feature([outer]));
  for(let i=0;i<HISTORY_LIMIT+1;i++){
    const out=d.draft().editorFeatures;out[0].geometry.coordinates[0][1][0]=80+(i+1)/1000;d.replaceEditor(out);
  }
  assert.equal(d.history.undo,HISTORY_LIMIT);
  for(let i=0;i<HISTORY_LIMIT;i++)assert.equal(d.undo(),true);
  assert.equal(d.undo(),false);assert.equal(d.value.revision,201);assert.equal(d.history.redo,HISTORY_LIMIT);
  assert.equal(d.value.feature.geometry.coordinates[0][1][0],80.001);
  for(let i=0;i<HISTORY_LIMIT;i++)assert.equal(d.redo(),true);
  assert.equal(d.redo(),false);assert.equal(d.value.revision,301);
});

test('restore rejects corrupt identities, unsupported schema, mismatched counts, unsafe revisions and malformed JSON',()=>{
  const good=AreaDocument.create(feature()).value;
  for(const mutate of [v=>v.schemaVersion=2,v=>v.revision=-1,v=>v.revision=2**53,v=>v.parts=[],v=>v.parts[0].id='bad',v=>v.parts[0].holeRingIds=[],v=>v.parts[0].holeRingIds[0]=v.parts[0].outerRingId,v=>v.feature.id=undefined]){
    const bad=structuredClone(good);mutate(bad);assert.throws(()=>AreaDocument.restore(JSON.stringify(bad)));
  }
  for(const s of ['null','[]','{}','{'])assert.throws(()=>AreaDocument.restore(s));
  const exhausted=structuredClone(good);exhausted.revision=Number.MAX_SAFE_INTEGER;
  const d=AreaDocument.restore(JSON.stringify(exhausted)),before=d.serialize();assert.throws(()=>d.addPart(ring(second)),/Revision limit/);assert.equal(d.serialize(),before);
});

test('preview topology rejects self crossing, repeated points, collinear reversal, holes outside/touching/nested and overlapping parts',()=>{
  const invalid=[
    feature([[[0,0],[2,2],[0,2],[2,0],[0,0]]]),
    feature([[[0,0],[2,0],[1,0],[2,2],[0,2],[0,0]]]),
    feature([[[0,0],[2,0],[2,2],[2,0],[0,0]]]),
    feature([outer,rectangle(79.5,11,1,1)]),feature([outer,rectangle(76,11,1,1)]),
    feature([outer,hole,rectangle(77.2,11.2,.2,.2)]),feature([outer,hole,rectangle(77.5,11.5,1,1)]),
    feature([[outer],[rectangle(79,11)]],'MultiPolygon'),
    feature([[[179,0],[-179,0],[-179,1],[179,1],[179,0]]]),feature([rectangle(0,85)])
  ];
  for(const bad of invalid)assert.throws(()=>AreaDocument.create(bad));
});

test('valid reversed winding, extra collinear vertex and island in a hole are retained without repair',()=>{
  const withPoint=[[76,10],[78,10],[80,10],[80,14],[76,14],[76,10]];
  const island=rectangle(77.2,11.2,.3,.3);
  for(const f of [feature([withPoint,[...hole].reverse()]),feature([[outer,hole],[island]],'MultiPolygon')])assert.deepEqual(AreaDocument.create(f).value.feature,f);
});

test('non-JSON metadata rejects explicitly and finite arbitrary JSON round trips unchanged',()=>{
  for(const bad of [NaN,Infinity,BigInt(1),undefined,()=>{},new Date()]){
    const f=feature();f.properties.bad=bad;assert.throws(()=>AreaDocument.create(f));
  }
  const f=feature();f.properties.circular=f.properties;assert.throws(()=>AreaDocument.create(f));
  assert.deepEqual(AreaDocument.restore(AreaDocument.create(feature()).serialize()).value.feature.properties,props);
});

function nativeDrawing(coords,cancel=false){
  const store=new TerraDrawExtend.GeoJSONStore(),mode=new TerraDrawPolygonMode(),finished=[];
  mode.register({mode:'polygon',store,coordinatePrecision:9,
    project:(lng,lat)=>({x:lng*1000,y:lat*1000}),unproject:(x,y)=>({lng:x/1000,lat:y/1000}),
    setDoubleClickToZoom:()=>{},setCursor:()=>{},onChange:()=>{},onSelect:()=>{},onDeselect:()=>{},
    onFinish:(id,context)=>finished.push({feature:store.copyAll().find(f=>f.id===id),context})});
  mode.start();
  for(const [lng,lat] of coords.slice(0,-1)){
    const event={lng,lat,containerX:lng*1000,containerY:lat*1000,button:'left',heldKeys:[],isContextMenu:false};
    mode.onMouseMove(event);mode.onClick(event);
  }
  mode.onKeyUp({key:cancel?'Escape':'Enter',heldKeys:[],preventDefault:()=>{}});
  mode.stop();return {finished,remaining:store.copyAll()};
}

test('actual native polygon mode completes new rings that become a targeted hole or disconnected part',()=>{
  const d=AreaDocument.create(feature([outer])),before=first(d),drawnHole=nativeDrawing(hole);
  assert.equal(drawnHole.finished.length,1);assert.equal(drawnHole.finished[0].context.action,'draw');
  assert.deepEqual(drawnHole.finished[0].feature.geometry.coordinates,[hole]);
  d.addHole(before.id,drawnHole.finished[0].feature);
  const drawnPart=nativeDrawing(second);assert.equal(drawnPart.finished.length,1);d.addPart(drawnPart.finished[0].feature);
  assert.deepEqual(d.value.feature.geometry,{type:'MultiPolygon',coordinates:[[outer,hole],[second]]});
  assert.equal(first(d).outerRingId,before.outerRingId);
});

test('native Escape leaves no completed ring and does not mutate canonical revision or history',()=>{
  const d=AreaDocument.create(feature()),before=d.serialize(),history=d.history;
  const result=nativeDrawing(second,true);assert.deepEqual(result.finished,[]);assert.deepEqual(result.remaining,[]);
  assert.equal(d.serialize(),before);assert.deepEqual(d.history,history);
});

test('preview ring, component and total-vertex budgets reject only above their inclusive boundaries',()=>{
  const circle=(cx,count)=>Array.from({length:count-1},(_,i)=>[cx+Math.cos(i*2*Math.PI/(count-1)),10+Math.sin(i*2*Math.PI/(count-1))]);
  const closedCircle=(cx,count)=>{const r=circle(cx,count);return [...r,r[0]];};
  for(const n of [499,500])assert.doesNotThrow(()=>AreaDocument.create(feature([closedCircle(0,n)])));
  assert.throws(()=>AreaDocument.create(feature([closedCircle(0,501)])),/ring vertex limit/);
  const parts=Array.from({length:16},(_,i)=>[rectangle(i*10,0,8,8),rectangle(i*10+1,1,1,1),rectangle(i*10+3,1,1,1),rectangle(i*10+5,1,1,1)]);
  assert.doesNotThrow(()=>AreaDocument.create(feature(parts,'MultiPolygon')));
  assert.throws(()=>AreaDocument.create(feature([...parts,[rectangle(165,0)]],'MultiPolygon')),/component limit/);
  const tooManyRings=structuredClone(parts);tooManyRings[0].push(rectangle(1,4,1,1));
  assert.throws(()=>AreaDocument.create(feature(tooManyRings,'MultiPolygon')),/component limit/);
  const total=Array.from({length:4},(_,i)=>[closedCircle(i*4,500)]);
  assert.doesNotThrow(()=>AreaDocument.create(feature(total,'MultiPolygon')));
  total.push([rectangle(20,10)]);
  assert.throws(()=>AreaDocument.create(feature(total,'MultiPolygon')),/total vertex limit/);
});
