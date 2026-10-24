import fs from 'node:fs';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const validate=new Ajv2020({strict:false,allErrors:true}).compile(JSON.parse(fs.readFileSync(new URL('../../contracts/schemas/routing-control.schema.json',import.meta.url),'utf8')));
const common={schema_version:1,graph_release:'owned-g1',profile_release:'p1',profile:'car',valid_from:'2026-10-22T00:00:00Z',valid_until:'2026-10-23T00:00:00Z'};
let cases=0;
for(const rule of [{...common,kind:'polygon_exclusion',polygon:[[77,12],[78,12],[78,13],[77,12]]},{...common,profile:'truck',kind:'vehicle_constraints',height_metres:3},{...common,kind:'road_preference',section_id:'10000000-0000-4000-8000-000000000001',section_revision:1,factor:100}]){
 assert.equal(validate(rule),true,JSON.stringify(validate.errors));cases++;
 for(const extra of [{approved:true},{owner:'forged'},{kind:'run_code'},{factor:100.01},{height_metres:11}]){assert.equal(validate({...rule,...extra}),false);cases++;}
}
console.log(JSON.stringify({passed:true,cases,scope:'Schema structure only; exact decimal, JSON, timezone, geometry and authority checks use the Go domain.'}));
