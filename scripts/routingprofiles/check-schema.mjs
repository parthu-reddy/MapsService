import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(process.argv[3]?pathToFileURL(path.resolve(process.argv[3])):new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const ajv=new Ajv2020({strict:false,allErrors:true});
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/routing-profile-candidate-v1.json',import.meta.url),'utf8'));
const rows=fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse);
assert.ok(rows.length>=110,'Expected actual candidate HTTPS response inventory');
for(const row of rows){
 const op=spec.paths[row.path]?.[row.method.toLowerCase()];
 const operation=op ?? (row.status===405 ? Object.values(spec.paths[row.path]??{})[0] : undefined);
 const schema=operation?.responses[String(row.status)]?.content['application/json'].schema;
 assert.ok(schema,`No schema for ${row.method} ${row.path} ${row.status}`);
 const validate=ajv.compile({...schema,components:spec.components});
 assert.ok(validate(row.body),`${row.path}: ${JSON.stringify(validate.errors)}`);
 if(row.body.error)assert.equal(row.body.error.request_id,row.request_id);
}
const success=rows.find(x=>x.path.endsWith('/calculate')&&x.status===200);assert.ok(success);
const valid=ajv.compile({$ref:'#/components/schemas/CandidateRoute',components:spec.components});
for(const mutate of [x=>delete x.graph_release,x=>x.coverage_validated=false,x=>x.legs[0].coordinates[0]=[181,12],x=>x.distance_m=-1]){
 const bad=structuredClone(success.body);mutate(bad);assert.equal(valid(bad),false);
}
console.log(JSON.stringify({passed:true,https_responses_checked:rows.length,negative_controls:4,scope:'Actual isolated candidate API responses against a separate candidate contract. Inactive synthetic coverage only; no mounted product or actual-source admission.'},null,2));
