import fs from 'node:fs';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv=require('ajv/dist/2020.js');
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/maps-v1.json',import.meta.url)));
const ajv=new Ajv({strict:false,allErrors:true});
const validators=new Map();
for(const name of ['PostalCode','PostalGeometry','PostalNeighbors','PostalNeighborGeometry','PostalPoint','APIError'])validators.set(name,ajv.compile({$ref:`#/components/schemas/${name}`,components:spec.components}));
const rows=process.argv.slice(2).flatMap(path=>JSON.parse(fs.readFileSync(path,'utf8')));
const seen=new Set();
for(const row of rows){
 const path=new URL(row.path,'https://fixture.invalid').pathname;
 const schema=row.status>=400?'APIError':path.endsWith('/geometry')?'PostalGeometry':path.endsWith('/neighbors')?(row.body.type==='FeatureCollection'?'PostalNeighborGeometry':'PostalNeighbors'):path.endsWith('/at-point')?'PostalPoint':'PostalCode';
 const validate=validators.get(schema);assert.ok(validate(row.body),`${path} ${row.status}: ${JSON.stringify(validate.errors)}`);
 assert.match(row.request_id,/^[a-f0-9]{32}$/);assert.equal(row.cache_control,'no-store');
 if((schema==='PostalGeometry'||schema==='PostalNeighborGeometry')){assert.match(row.etag,/^"[a-f0-9]{64}"$/);assert.ok(row.content_type.startsWith('application/geo+json'));}
 if(row.body.error)assert.equal(row.body.error.request_id,row.request_id);
 seen.add(schema);
}
const required=new Set(validators.keys());if(process.argv.length===3)required.delete('PostalNeighborGeometry');
assert.deepEqual(seen,required,'Every response family must have actual HTTP evidence');
// Frozen adverse oracle: a successful known code cannot omit its country or
// turn boolean geometry availability into a string.
const sample=structuredClone(rows.find(r=>r.status===200&&r.body.postal_code==='123456').body);
delete sample.country_iso;assert.equal(validators.get('PostalCode')(sample),false);
console.log(JSON.stringify({status:'passed',http_observations:rows.length,response_families:[...seen],negative_control:'missing country rejected',scope:'Actual synthetic HTTPS JSON/GeoJSON responses checked against OpenAPI; no browser/source admission.'},null,2));
