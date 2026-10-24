import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(process.argv[3]);
const Ajv=require('ajv/dist/2020');
const ajv=new Ajv({strict:false,allErrors:true});
const validate=ajv.compile(JSON.parse(fs.readFileSync('contracts/schemas/release-set.schema.json')));
const good=JSON.parse(fs.readFileSync(process.argv[2]));
if(!validate(good)||Object.keys(good.components).length!==21)throw Error('Invalid native manifest '+JSON.stringify(validate.errors));
let rejected=0;
for(const kind of ['postal','adjacency','tile_schema','glyphs','sprite_png','graph','profiles','bindings','controls','metadata','templates','search','poi']){
 const bad=structuredClone(good);delete bad.components[kind];if(validate(bad))throw Error('Missing required '+kind);rejected++;
}
for(const limit of [-1,604801]){const bad=structuredClone(good);bad.max_source_skew_seconds=limit;if(validate(bad))throw Error('Unbounded policy');rejected++;}
for(const limit of [0,604799,604800]){const valid=structuredClone(good);valid.max_source_skew_seconds=limit;if(!validate(valid))throw Error('Inclusive boundary');}
console.log(JSON.stringify({passed:true,native_manifest:true,components:21,invalid_cases_rejected:rejected}));
