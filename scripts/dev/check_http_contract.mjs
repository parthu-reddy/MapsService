import fs from 'node:fs';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const ajv=new Ajv2020({strict:false,allErrors:true});
const spec=JSON.parse(fs.readFileSync(process.argv[3]||new URL('../../contracts/openapi/maps-v1.json',import.meta.url),'utf8'));
const rows=fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(line=>JSON.parse(line));
assert.ok(rows.length>=40,'Expected full first-party HTTP observation set');
for(const row of rows){
 const op=spec.paths[row.path]?.[row.method.toLowerCase()];
 const schema=op?.responses[String(row.status)]?.content['application/json'].schema??(row.status>=400?{$ref:'#/components/schemas/APIError'}:null);
 assert.ok(schema,`No declared success schema for ${row.method} ${row.path}`);
 const validate=ajv.compile({...schema,components:spec.components});
 assert.ok(validate(row.body),`${row.service} ${row.path} ${row.status}: ${JSON.stringify(validate.errors)}`);
 if(row.body.error)assert.equal(row.body.error.request_id,row.request_id);
}
// Independent adverse control: a success with missing country must not conform.
const first=rows.find(row=>row.path==='/api/v1/capabilities'&&row.status===200);assert.ok(first);
const validate=ajv.compile({$ref:'#/components/schemas/Capabilities',components:spec.components});
const broken=structuredClone(first.body);delete broken.country_iso;assert.equal(validate(broken),false);
console.log(JSON.stringify({passed:true,http_responses_checked:rows.length,services:[...new Set(rows.map(r=>r.service))],negative_contract_control:'missing required country rejected',scope:'Actual first-party scaffold HTTP responses checked against OpenAPI JSON Schema; no domain data or deployment acceptance'},null,2));
