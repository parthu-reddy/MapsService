import test from 'node:test';
import assert from 'node:assert/strict';
import {TerraDrawPolygonMode, TerraDrawExtend} from 'terra-draw';
import {splitForEditor, composeAfterEdit} from './ring-composition.ts';

const outer = [[76,10],[78,10],[78,12],[76,12],[76,10]];
const hole = [[76.5,10.5],[76.5,11.5],[77.5,11.5],[77.5,10.5],[76.5,10.5]];
const second = [[80,10],[81,10],[81,11],[80,11],[80,10]];
const feature = {type:'Feature',id:'area-a',properties:{freeform:{'ಕನ್ನಡ':'हिन्दी',nullable:null},role:'descriptive'},
  geometry:{type:'MultiPolygon',coordinates:[[outer,hole],[second]]}};

test('all three rings pass the actual registered candidate validator and store without losing hole/part identity', () => {
  const draft = splitForEditor(feature);
  const store = new TerraDrawExtend.GeoJSONStore();
  const mode = new TerraDrawPolygonMode();
  const unexpectedProjection = () => {throw new Error('No projection needed for validation');};
  mode.register({mode:'polygon',store,coordinatePrecision:9,project:unexpectedProjection,unproject:unexpectedProjection,
    setDoubleClickToZoom:()=>{},setCursor:()=>{},onChange:()=>{},onSelect:()=>{},onDeselect:()=>{},onFinish:()=>{}});
  const actual = store.load(draft.editorFeatures, item=>mode.validateFeature(item));
  assert.equal(actual.length,3);
  assert.ok(actual.every(item=>item.valid));
  assert.deepEqual(composeAfterEdit(draft,store.copyAll()),feature);
});

test('reordered editor output and edited role properties cannot turn a hole into an exterior', () => {
  const draft=splitForEditor(feature);
  const edited=structuredClone(draft.editorFeatures).reverse();
  for(const ring of edited) ring.properties={mode:'polygon',partId:'wrong',ringRole:'outer'};
  assert.deepEqual(composeAfterEdit(draft,edited),feature);
});

test('editing a hole coordinate preserves untouched outer, disconnected component and arbitrary properties', () => {
  const before=structuredClone(feature),draft=splitForEditor(feature);
  const edited=structuredClone(draft.editorFeatures);
  edited[1].geometry.coordinates[0][1]=[76.5,11.6];
  const expected=structuredClone(feature);expected.geometry.coordinates[0][1][1]=[76.5,11.6];
  assert.deepEqual(composeAfterEdit(draft,edited),expected);
  assert.deepEqual(feature,before);
  assert.deepEqual(draft.original,before);
});

test('Polygon remains Polygon and one-part MultiPolygon remains MultiPolygon', () => {
  for(const geometry of [{type:'Polygon',coordinates:[outer,hole]}, {type:'MultiPolygon',coordinates:[[outer,hole]]}]) {
    const value={...feature,geometry},draft=splitForEditor(value);
    assert.deepEqual(composeAfterEdit(draft,draft.editorFeatures),value);
  }
});

test('missing, extra, duplicate and unknown rings fail instead of dropping holes or fabricating components', () => {
  const draft=splitForEditor(feature);
  for(const edited of [draft.editorFeatures.slice(1),[...draft.editorFeatures,draft.editorFeatures[0]],
    [draft.editorFeatures[0],draft.editorFeatures[0],draft.editorFeatures[2]],
    draft.editorFeatures.map((f,i)=>i===1?{...f,id:crypto.randomUUID()}:f)]) {
    assert.throws(()=>composeAfterEdit(draft,edited));
  }
});

test('malformed/open/3D/nonfinite/out-of-range rings and empty components fail explicitly', () => {
  for(const coordinates of [[],[[]],[[[0,0],[1,0],[1,1]]],[[[0,0],[1,0],[1,1],[2,2]]],
    [[[0,0,1],[1,0],[1,1],[0,0,1]]],[[[0,0],[181,0],[1,1],[0,0]]],[[[0,0],[1,Infinity],[1,1],[0,0]]]]) {
    assert.throws(()=>splitForEditor({...feature,geometry:{type:'Polygon',coordinates}}));
  }
});
