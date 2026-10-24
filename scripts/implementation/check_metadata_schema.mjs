import fs from 'node:fs';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const ajv=new Ajv2020({strict:false,allErrors:true});
const schemas=Object.fromEntries(['record','template'].map(kind=>[kind,ajv.compile(JSON.parse(fs.readFileSync(new URL(`../../contracts/schemas/metadata-${kind}.schema.json`,import.meta.url),'utf8')))]));
const rows=fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse);
assert.equal(rows.length,10,'complete contract observation inventory');
for(const row of rows){const validate=schemas[row.kind];assert.ok(validate,'known contract');assert.equal(validate(row.document),row.valid,JSON.stringify(validate.errors));}
console.log(JSON.stringify({passed:true,observations:rows.length,scope:'Actual Go-decoded shared records/templates and independent adverse envelopes checked against JSON Schema. No HTTP/browser or domain-authority claim.'},null,2));
