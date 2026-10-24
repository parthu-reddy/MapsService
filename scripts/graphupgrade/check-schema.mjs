import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(process.argv[3]);
const Ajv=require('ajv/dist/2020');
const validate=new Ajv({strict:false,allErrors:true}).compile(JSON.parse(fs.readFileSync('contracts/schemas/graph-upgrade-job.schema.json')));
const good=JSON.parse(fs.readFileSync(process.argv[2]));
if(!validate(good))throw Error(JSON.stringify(validate.errors));
let rejected=0;
for(const key of ['source','target','catalog_sha256','items','generation']){const bad=structuredClone(good);delete bad[key];if(validate(bad))throw Error('missing '+key);rejected++;}
for(const n of [0,9]){const bad=structuredClone(good);bad.generation=n;if(validate(bad))throw Error('generation limit');rejected++;}
for(const n of [0,129]){const bad=structuredClone(good);bad.items=Array.from({length:n},()=>good.items[0]);if(validate(bad))throw Error('item limit');rejected++;}
const bad=structuredClone(good);bad.items[0].approval='inherited';if(validate(bad))throw Error('unknown field');rejected++;
console.log(JSON.stringify({passed:true,native_job:true,invalid_cases_rejected:rejected}));
