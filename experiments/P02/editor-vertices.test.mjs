import test from 'node:test';
import assert from 'node:assert/strict';
import {editRingVertex} from './editor-vertices.ts';
import {splitForEditor,composeAfterEdit} from './ring-composition.ts';
import {TerraDrawPolygonMode,TerraDrawExtend} from 'terra-draw';

const square={type:'Polygon',coordinates:[[[0,0],[2,0],[2,2],[0,2],[0,0]]]};

test('move/insert/remove use independent coordinates, preserve closure, and never mutate inputs',()=>{
  const before=structuredClone(square);
  assert.deepEqual(editRingVertex(square,0,{type:'move',position:[-1,0]}).coordinates[0],[[-1,0],[2,0],[2,2],[0,2],[-1,0]]);
  assert.deepEqual(editRingVertex(square,3,{type:'insert-midpoint'}).coordinates[0],[[0,0],[2,0],[2,2],[0,2],[0,1],[0,0]]);
  assert.deepEqual(editRingVertex(square,0,{type:'remove'}).coordinates[0],[[2,0],[2,2],[0,2],[2,0]]);
  assert.deepEqual(square,before);
});

test('triangle minimum, invalid indices, bad positions, unsupported operations and malformed rings reject atomically',()=>{
  const triangle=editRingVertex(square,0,{type:'remove'}),before=structuredClone(triangle);
  assert.throws(()=>editRingVertex(triangle,0,{type:'remove'}),/three vertices/);
  for(const index of [-1,4,0.5,NaN,Infinity])assert.throws(()=>editRingVertex(square,index,{type:'remove'}),/existing vertex/);
  for(const position of [[181,0],[0,91],[NaN,0],[0,Infinity],[1,2,3],[]])assert.throws(()=>editRingVertex(square,0,{type:'move',position}));
  assert.throws(()=>editRingVertex(square,0,{type:'unknown'}),/Unsupported/);
  for(const coordinates of [[],[[]],[[[0,0],[1,0],[1,1]]],[[[0,0],[1,0],[1,1],[2,2]]],[[[0,0,1],[1,0],[1,1],[0,0,1]]]]){
    assert.throws(()=>editRingVertex({type:'Polygon',coordinates},0,{type:'remove'}));
  }
  assert.deepEqual(triangle,before);
});

test('insertion followed by removal restores exact geometry; deleting the last vertex recloses correctly',()=>{
  const inserted=editRingVertex(square,1,{type:'insert-midpoint'});
  assert.deepEqual(inserted.coordinates[0],[[0,0],[2,0],[2,1],[2,2],[0,2],[0,0]]);
  assert.deepEqual(editRingVertex(inserted,2,{type:'remove'}),square);
  assert.deepEqual(editRingVertex(square,3,{type:'remove'}).coordinates[0],[[0,0],[2,0],[2,2],[0,0]]);
});

test('midpoint insertion refuses an unresolved antimeridian edge rather than cutting across the map',()=>{
  const geometry={type:'Polygon',coordinates:[[[179,1],[-179,1],[-179,2],[179,2],[179,1]]]};
  assert.throws(()=>editRingVertex(geometry,0,{type:'insert-midpoint'}),/antimeridian/);
});

test('generated midpoint passes actual candidate precision checks and unrepresentable tiny splits reject',()=>{
  const store=new TerraDrawExtend.GeoJSONStore(),mode=new TerraDrawPolygonMode();
  mode.register({mode:'polygon',store,coordinatePrecision:9,project:()=>({x:0,y:0}),unproject:()=>({lng:0,lat:0}),
    setDoubleClickToZoom:()=>{},setCursor:()=>{},onChange:()=>{},onSelect:()=>{},onDeselect:()=>{},onFinish:()=>{}});
  const geometry={type:'Polygon',coordinates:[[[77.61,12.97],[77.62,12.97],[77.62,12.98],[77.61,12.98],[77.61,12.97]]]};
  const edited=editRingVertex(geometry,0,{type:'insert-midpoint'});
  assert.deepEqual(edited.coordinates[0][1],[77.615,12.97]);
  assert.equal(mode.validateFeature({type:'Feature',id:crypto.randomUUID(),properties:{mode:'polygon'},geometry:edited}).valid,true);
  const tiny={type:'Polygon',coordinates:[[[0,0],[0.000000001,0],[1,1],[0,1],[0,0]]]};
  assert.throws(()=>editRingVertex(tiny,0,{type:'insert-midpoint'}),/too short/);
});

test('hole-only vertex operations preserve canonical outer, other component, role, metadata and all inputs',()=>{
  const feature={type:'Feature',id:'area',properties:{freeform:{'ಕನ್ನಡ':'हिन्दी',nil:null}},geometry:{type:'MultiPolygon',coordinates:[
    [[[0,0],[4,0],[4,4],[0,4],[0,0]],[[1,1],[1,2],[2,2],[2,1],[1,1]]],
    [[[6,0],[7,0],[7,1],[6,1],[6,0]]]]}};
  const before=structuredClone(feature),draft=splitForEditor(feature),rings=structuredClone(draft.editorFeatures);
  rings[1].geometry=editRingVertex(rings[1].geometry,0,{type:'insert-midpoint'});
  rings[1].geometry=editRingVertex(rings[1].geometry,1,{type:'move',position:[1.1,1.5]});
  rings[1].geometry=editRingVertex(rings[1].geometry,1,{type:'remove'});
  assert.deepEqual(composeAfterEdit(draft,rings),before);
  assert.deepEqual(feature,before);
});
