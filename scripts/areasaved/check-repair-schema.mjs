import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv=require('ajv/dist/2020.js'),ajv=new Ajv({strict:false,allErrors:true});
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/area-repair-candidate-v1.json',import.meta.url),'utf8'));
const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
assert.ok(rows.length>=17,'Require actual positive and distinct negative command observations');
const statuses=new Set(rows.map(r=>r.status));
for(const status of [200,400,401,404,405,409,412,413,428,503])assert.ok(statuses.has(status),'Missing actual command outcome '+status);
for(const row of rows){
 const path=row.path.replace(/\/areas\/[0-9a-f-]{36}\/repair$/,'/areas/{id}/repair');
 const schema=spec.paths[path]?.[row.method.toLowerCase()]?.responses[String(row.status)]?.content['application/json'].schema??(row.status>=400?{$ref:'#/components/schemas/APIError'}:null);
 assert.ok(schema,'No success contract for '+row.method+' '+row.path);
 const validate=ajv.compile({...schema,components:spec.components});assert.ok(validate(row.body),JSON.stringify({path,status:row.status,errors:validate.errors}));
 if(row.body.error)assert.equal(row.body.error.request_id,row.request_id);
}
const validate=ajv.compile(spec.components.schemas.Receipt),first=rows.find(r=>r.status===200);assert.ok(first);
const broken=structuredClone(first.body);delete broken.revision;assert.equal(validate(broken),false);
const validateError=ajv.compile(spec.components.schemas.APIError),error=structuredClone(rows.find(r=>r.body.error).body);error.error.request_id='private payload';assert.equal(validateError(error),false);
console.log(JSON.stringify({status:'passed',observations:rows.length,statuses:[...statuses].sort(),negative_controls:2,scope:'Actual unmounted repair command responses; no Java/source/production acceptance.'}));
