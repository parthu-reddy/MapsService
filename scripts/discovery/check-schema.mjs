import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const ajv=new Ajv2020({strict:false,allErrors:true});
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/discovery-candidate-v1.json',import.meta.url),'utf8'));
const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
assert.ok(rows.length>=30);
for(const row of rows){
  const path=row.path.split('?')[0].replace(/\/features\/[^/]+$/,'/features/{id}');
  const schema=spec.paths[path]?.get.responses[String(row.status)]?.content['application/json'].schema;
  assert.ok(schema,`${path}: ${row.status}`);
  const valid=ajv.compile({...schema,components:spec.components});
  assert.ok(valid(row.body),`${row.path}: ${JSON.stringify(valid.errors)}`);
  assert.equal(row.cache_control,'private, no-store');
}
const valid=ajv.compile({$ref:'#/components/schemas/Page',components:spec.components});
const success=rows.find(r=>r.body.features?.some(f=>f.id==='osm:node:103'));
assert.ok(success);
for(const mutate of [x=>delete x.release.source_sha256,x=>x.release.production_admitted=true,x=>x.exhaustive=true,x=>x.features[0].id='osm:101',x=>x.features[0].distance_m=-1]){
  const bad=structuredClone(success.body);mutate(bad);assert.equal(valid(bad),false);
}
console.log(JSON.stringify({passed:true,https_responses_checked:rows.length,negative_controls:5,scope:'Actual inactive public candidate HTTPS responses only; no mounted product or original source/browser acceptance.'},null,2));
