import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const ajv=new Ajv2020({strict:false,allErrors:true});
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/discovery-candidate-v1.json',import.meta.url),'utf8'));
const observations=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let count=0;
for(const rows of Object.values(observations.variants)){
  for(const row of rows){
    const schema=spec.paths['/api/v1/search'].get.responses[String(row.status)]?.content['application/json'].schema;
    assert.ok(schema,`${row.id}: ${row.status}`);
    const valid=ajv.compile({...schema,components:spec.components});
    assert.ok(valid(row.body),`${row.id}: ${JSON.stringify(valid.errors)}`);
    count++;
  }
}
const page=observations.variants.english.find(r=>r.body.features?.length)?.body;
assert.ok(page);
const valid=ajv.compile({$ref:'#/components/schemas/Page',components:spec.components});
for(const mutate of [p=>p.ranking_policy='unreviewed',p=>p.features[0].id='invalid',p=>p.interpretation.address_verified=true,p=>p.release.production_admitted=true]){
  const bad=structuredClone(page);mutate(bad);assert.equal(valid(bad),false);
}
console.log(JSON.stringify({passed:true,https_responses_checked:count,negative_controls:4}));
