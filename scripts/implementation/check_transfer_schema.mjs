import fs from 'node:fs';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv2020=require('ajv/dist/2020.js');
const ajv=new Ajv2020({strict:false,allErrors:true});
ajv.addSchema(JSON.parse(fs.readFileSync(new URL('../../contracts/schemas/metadata-record.schema.json',import.meta.url),'utf8')));
const validate=ajv.compile(JSON.parse(fs.readFileSync(new URL('../../contracts/schemas/metadata-transfer.schema.json',import.meta.url),'utf8')));
let cases=0;
for(const kind of ['custom_area','road_section','saved_route']){
  const value={schema_version:1,source_key:'owned-source',record:{schema_version:1,subject_kind:kind,subject_id:'owned-subject',subject_revision:'1',attributes:{text:'<script>inert</script>',unknown:null}},context:{}};
  assert.equal(validate(value),true,JSON.stringify(validate.errors));cases++;
  for(const bad of [{...value,owner:'victim'},{...value,approved:true},{...value,schema_version:2},{...value,source_key:'x'.repeat(129)},{...value,record:{...value.record,publication:'published'}}]){
    assert.equal(validate(bad),false);cases++;
  }
}
console.log(JSON.stringify({passed:true,cases,scope:'Transfer JSON Schema structure only; exact numeric/byte/duplicate/context/authority checks run in Go.'}));
