import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
import { gunzipSync } from 'node:zlib';
const require=createRequire(new URL('../../experiments/P02/package.json', import.meta.url));
const {VectorTile}=require('@mapbox/vector-tile');
const {PbfReader}=require('pbf');
const bytes=readFileSync(process.argv[2]);
const tile=new VectorTile(new PbfReader(bytes[0]===31 && bytes[1]===139?gunzipSync(bytes):bytes));
const expected=process.argv[3]||'roads';const layer=tile.layers[expected];assert.ok(layer&&layer.length>0,'Expected actual-source layer absent');
const observed={};
for(const [name,layer] of Object.entries(tile.layers)){
  assert.equal(layer.version,2);let positions=0;const properties=[];
  for(let i=0;i<layer.length;i++){const f=layer.feature(i);assert.ok(f.loadGeometry().every(r=>r.length>0));positions+=f.loadGeometry().reduce((n,r)=>n+r.length,0);if(i<3)properties.push(f.properties);if(name===expected)assert.equal(f.type,expected==='roads'?2:3);}
  observed[name]={features:layer.length,coordinate_positions:positions,sample_properties:properties};
}
console.log(JSON.stringify({outcome:'passed_independent_tile_decode',layers:observed,scope:'One bounded actual-source HTTP tile; not complete basemap, canonical postal geometry, national coverage or production acceptance'},null,2));
