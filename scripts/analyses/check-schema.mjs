import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire(process.argv[3]);
const Ajv=require('ajv/dist/2020');
const ajv=new Ajv({strict:false,allErrors:true});
const doc=JSON.parse(fs.readFileSync('contracts/openapi/routing-analysis-candidate-v1.json'));
const validate=(name,value)=>{const fn=ajv.compile({components:doc.components,$ref:'#/components/schemas/'+name});if(!fn(value))throw Error(name+': '+JSON.stringify(fn.errors).slice(0,1500));};
let count=0;
for(const line of fs.readFileSync(process.argv[2],'utf8').trim().split('\n')){const row=JSON.parse(line);const kind=row.path.split('/').at(-1);if(row.status===200&&kind!=='capabilities'&&kind!=='calculate'){validate(kind+'Request',row.request);validate(kind+'Response',row.response);count++;}else if(row.status>=400)validate('error',row.response);}
if(count<12)throw Error('Incomplete successful API schema inventory');
console.log(JSON.stringify({passed:true,successful_analysis_observations:count}));
