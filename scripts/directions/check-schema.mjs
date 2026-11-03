import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(pathToFileURL(path.resolve(process.argv[3])));
const Ajv2020=require('ajv/dist/2020.js'),ajv=new Ajv2020({strict:false,allErrors:true,multipleOfPrecision:10});
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/routing-directions-candidate-v1.json',import.meta.url),'utf8'));
const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const profile=process.argv[4]==='--metadata-profile';
if(profile)assert.ok(rows.length===2&&rows.every(r=>r.status===200&&r.request.locations.length===16),'Exact two-calculation metadata profile missing');
else assert.ok(rows.length>=10,'Native first-party direction response inventory missing');
for(const row of rows){
 const schema=spec.paths['/api/v1/routes/directions'].post.responses[String(row.status)]?.content['application/json'].schema;assert.ok(schema);
 const validate=ajv.compile({...schema,components:spec.components});assert.ok(validate(row.body),JSON.stringify(validate.errors));
}
const success=profile?rows[0]:rows.find(r=>r.status===200&&r.body.routes.length>=2);assert.ok(success,'Real native alternatives missing');
const valid=ajv.compile({$ref:'#/components/schemas/DirectionSet',components:spec.components});
for(const change of [s=>delete s.profile_gate,s=>s.routes[0].coverage_validated=false,s=>s.routes[0].legs[0].coordinates[0]=[181,12],s=>s.routes[0].edge_walks[0][0].edge_id=9007199254740992,s=>s.routes=Array.from({length:4},()=>structuredClone(s.routes[0])),s=>s.routes[0].maneuver_modes[0][0].travel_mode='transit']){const bad=structuredClone(success.body);change(bad);assert.equal(valid(bad),false);}
console.log(JSON.stringify({passed:true,native_responses:rows.length,negative_controls:6,scope:'Actual first-party inactive native directions responses and separate candidate contract. TLS/browser observations are retained by the browser runner; no mounted production/source acceptance.'},null,2));
