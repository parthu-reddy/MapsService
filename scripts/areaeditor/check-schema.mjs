import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const Ajv=require('ajv/dist/2020.js'),ajv=new Ajv({strict:false,allErrors:true});
const spec=JSON.parse(fs.readFileSync(new URL('../../contracts/openapi/area-editor-candidate-v1.json',import.meta.url),'utf8'));
const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));assert.ok(rows.length>0);
for(const row of rows){
 const path=new URL(row.url).pathname.replace(/^\/maps-service/,'');
 const schema=spec.paths[path]?.post.responses[String(row.status)]?.content['application/json'].schema;assert.ok(schema,path+' '+row.status);
 const valid=ajv.compile(schema);assert.ok(valid(row.body),path+' '+JSON.stringify(valid.errors));
}
const valid=ajv.compile(spec.paths['/api/v1/area-editor/import'].post.requestBody.content['application/json'].schema);
const good=rows.find(r=>r.status===200&&r.body.document);assert.ok(good);
const envelope={format:'maps-area-v1',crs:'EPSG:4326',document:good.body.document};assert.ok(valid(envelope));
for(const bad of [{...envelope,crs:'EPSG:3857'},{...envelope,owner:'admin'},{...envelope,document:{...envelope.document,visibility:'public'}}])assert.equal(valid(bad),false);
console.log(JSON.stringify({passed:true,responses_checked:rows.length,negative_controls:3}));
