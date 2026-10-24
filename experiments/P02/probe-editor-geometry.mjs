// Execute the actual candidate library's validator without a browser. The
// callbacks throw if the validation attempts to use a UI/projection operation.
// This establishes import capability only, never browser interaction support.
import {TerraDrawPolygonMode, TerraDrawExtend} from 'terra-draw';
import assert from 'node:assert/strict';

const unexpectedUI = () => {throw new Error('Unexpected UI operation in validator-only probe');};
const mode = new TerraDrawPolygonMode();
mode.register({mode: 'polygon', store: new TerraDrawExtend.GeoJSONStore(),
  setDoubleClickToZoom: unexpectedUI, setCursor: unexpectedUI,
  onChange: unexpectedUI, onSelect: unexpectedUI, onDeselect: unexpectedUI, onFinish: unexpectedUI,
  project: unexpectedUI, unproject: unexpectedUI, coordinatePrecision: 9});
const outer = [[76,10],[78,10],[78,12],[76,12],[76,10]];
const hole = [[76.5,10.5],[76.5,11.5],[77.5,11.5],[77.5,10.5],[76.5,10.5]];
const second = [[80,10],[81,10],[81,11],[80,11],[80,10]];
const cases = [
  {name: 'simple_polygon_positive_control', geometry: {type:'Polygon',coordinates:[outer]}, expected: {valid:true}},
  {name: 'polygon_with_hole_required', geometry: {type:'Polygon',coordinates:[outer,hole]}, expected: {valid:false,reason:'Feature has holes'}},
  {name: 'multipart_required', geometry: {type:'MultiPolygon',coordinates:[[outer],[second]]}, expected: {valid:false,reason:'Feature is not Point, LineString or Polygon'}},
];
const observations = cases.map(({name,geometry,expected}) => {
  const actual = mode.validateFeature({type:'Feature',id:'5ede6a2f-fbe7-48a0-9f53-f4e2f439dc84',properties:{mode:'polygon'},geometry});
  assert.equal(actual.valid, expected.valid);
  if (expected.reason) assert.equal(actual.reason, expected.reason);
  return {name, geometry, actual};
});
console.log(JSON.stringify({outcome:'candidate_gap_confirmed', candidate:'terra-draw@1.38.0 PolygonMode',
  observations, product_requirement_passed:false,
  required_followup:'Keep holes/multipart requirements. Test a ring/part composition adapter or another established editor; do not finalize this direct-import strategy.',
  scope:'Actual library validation only, with a positive control; browser editing/undo/touch untested'},null,2));
