import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(process.argv[3]);
const Ajv=require('ajv/dist/2020');
const ajv=new Ajv({strict:false,allErrors:true,validateFormats:false});
const official=JSON.parse(fs.readFileSync(process.argv[2]));
// This gate checks the document envelope. Bind the official schema-object
// dynamic reference to its declared default target; payload schemas are checked
// independently by check-schema.mjs. No OpenAPI document constraint is removed.
let bindings=0;
const bindDefault=(value)=>{
 if(!value||typeof value!=='object')return;
 if(Object.hasOwn(value,'$dynamicRef')){
  if(value.$dynamicRef!=='#meta')throw Error('Unexpected official dynamic reference');
  delete value.$dynamicRef;value.$ref='#/$defs/schema';bindings++;
 }
 for(const child of Object.values(value))bindDefault(child);
};
bindDefault(official);
const doc=JSON.parse(fs.readFileSync(process.argv[4]||'contracts/openapi/routing-analysis-candidate-v1.json'));
const validate=ajv.compile(official);
const passed=validate(doc);
console.log(JSON.stringify({passed,scope:'Official OpenAPI 3.1 document structure with default schema-object anchor binding; optional string format annotations not checked',schema_object_default_bindings:bindings,errors:validate.errors},null,2));
process.exitCode=passed?0:1;
