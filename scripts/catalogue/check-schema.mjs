import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(process.argv[3]);
const Ajv=require('ajv/dist/2020');
const ajv=new Ajv({strict:false,allErrors:true});
const schema=JSON.parse(fs.readFileSync('contracts/schemas/layer-bundle.schema.json'));
const validate=ajv.compile(schema);
const rows=fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse);
let bundles=0;
for (const row of rows){
 if(row.status===200&&row.body?.bundle){if(!validate(row.body.bundle))throw Error(JSON.stringify(validate.errors));bundles++;}
 if(row.status>=400&&row.status!==405&&(Object.keys(row.body).join()!=='code'||typeof row.body.code!=='string'))throw Error('Unsafe error envelope');
 if(!row.cache_control.includes('no-store'))throw Error('Cache leakage');
}
if(rows.length!==15||bundles!==2)throw Error('Missing real TLS observation inventory');
const good=rows.find(r=>r.status===200&&r.body?.bundle).body.bundle;
const bad=structuredClone(good);bad.layers[0].bounds.push(99);if(validate(bad))throw Error('Surplus bounds schema accepted');
console.log(JSON.stringify({passed:true,tls_observations:rows.length,bundle_observations:bundles,surplus_bounds_rejected:true}));
