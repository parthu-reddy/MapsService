import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseOmissions,permittedLayer} from '../../scripts/national/omission_ledger.mjs';
const id='osm:way:9002',legacy={feature_ref:id,cause:'UNSUPPORTED_POLYGON_GEOMETRY'};
const partial={schema_version:2,feature_ref:id,cause:'UNSUPPORTED_DISPLAY_GEOMETRY',rejected_layers:['buildings'],preserved_layers:['boundaries']};
test('legacy exclusions stay global; partial omissions allow only explicit independent representations',()=>{
 const old=parseOmissions(JSON.stringify(legacy)+'\n'),rows=parseOmissions(JSON.stringify(partial)+'\n');
 for(const layer of ['boundaries','buildings','roads','pois','labels','land','water']){
  assert.equal(permittedLayer(old,id,layer),false);
  assert.equal(permittedLayer(rows,id,layer),layer==='boundaries');
 }
 assert.equal(permittedLayer(rows,'osm:way:1','roads'),true);
 assert.equal(parseOmissions('').size,0);
 assert.equal(parseOmissions(JSON.stringify({...partial,rejected_layers:['boundaries','buildings'],preserved_layers:[]})).size,1);
});
test('ambiguous identity layer and schema evidence is refused rather than weakening exclusions',()=>{
 for(const change of [d=>d.schema_version=3,d=>d.schema_version=null,d=>d.preserved_layers=null,
  d=>d.preserved_layers=['buildings'],d=>d.preserved_layers=['private'],d=>d.rejected_layers=[],
  d=>d.rejected_layers=['roads'],d=>d.rejected_layers=['water','buildings'],d=>d.rejected_layers=['buildings','buildings'],
  d=>d.feature_ref='osm:way:9223372036854775808',d=>d.cause='PRIVATE-error',d=>d.extra=true]){
  const row=structuredClone(partial);change(row);assert.throws(()=>parseOmissions(JSON.stringify(row)));
 }
 for(const raw of [JSON.stringify(partial)+'\n'+JSON.stringify(partial),JSON.stringify(partial).replace('"schema_version":2','"schema_version":2,"schema_version":2'),JSON.stringify(partial).replace('"schema_version":2','"schema_version":2,"schema_vers\\u0069on":2'),JSON.stringify({...legacy,schema_version:null}),'x'.repeat(1025)])assert.throws(()=>parseOmissions(raw));
});
