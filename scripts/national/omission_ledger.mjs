// Legacy records exclude a whole feature. Version 2 permits only named layers.
import assert from 'node:assert/strict';
const layers=new Set(['boundaries','buildings','labels','land','pois','roads','water']);
export function parseOmissions(raw){
 assert.ok(Buffer.byteLength(raw)<=32*2**20,'omission byte limit');
 const result=new Map();
 for(const line of raw.split('\n').filter(x=>x.trim())){
  assert.ok(Buffer.byteLength(line)<=1024,'omission row limit');
  const row=JSON.parse(line),keys=Object.keys(row);
  // Values are restricted to source IDs, finite causes and arrays of layer
  // names below. Counting every JSON key token also rejects escaped duplicates.
  assert.equal((line.match(/"(?:[^"\\]|\\.)*"\s*:/g)??[]).length,keys.length,'duplicate omission key');
  assert.match(row.feature_ref,/^osm:(node|way|relation):[1-9][0-9]{0,18}$/);
  assert.ok(BigInt(row.feature_ref.split(':')[2])<=9223372036854775807n,'source ID overflow');
  assert.ok(!result.has(row.feature_ref)&&result.size<100000,'duplicate/count omission limit');
  if(!Object.hasOwn(row,'schema_version')){
   assert.deepEqual(keys.sort(),['cause','feature_ref']);
   assert.equal(row.cause,'UNSUPPORTED_POLYGON_GEOMETRY');
   result.set(row.feature_ref,{version:1,rejected:null,preserved:new Set()});
  }else{
   assert.equal(row.schema_version,2);assert.equal(row.cause,'UNSUPPORTED_DISPLAY_GEOMETRY');
   assert.deepEqual(keys.sort(),['cause','feature_ref','preserved_layers','rejected_layers','schema_version']);
   const seen=new Set();
   for(const [index,list]of [row.rejected_layers,row.preserved_layers].entries()){
    assert.ok(Array.isArray(list)&&list.length<=7&&(index!==0||list.length>0),'invalid omission layers');
    let previous='';
    for(const layer of list){
     assert.ok(typeof layer==='string'&&layers.has(layer)&&layer>previous&&!seen.has(layer),'ambiguous omission layer');
     assert.ok(index===1||!['roads','labels'].includes(layer),'unsupported rejected representation');
     previous=layer;seen.add(layer);
    }
   }
   result.set(row.feature_ref,{version:2,rejected:new Set(row.rejected_layers),preserved:new Set(row.preserved_layers)});
  }
 }
 return result;
}
export function permittedLayer(omissions,feature,layer){
 const row=omissions.get(feature);
 return !row||(row.version===2&&row.preserved.has(layer));
}
