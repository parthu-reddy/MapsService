import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s==='./release'&&c.parentURL?.endsWith('/country.ts')?'./release.ts':s,c);}});
const {countryMap,countryOption,countrySearchOption,checkAttribution}=await import('../../apps/web/src/map/country.ts');
test('country discovery is optional and its independent archive remains local, bounded and credential free',async()=>{
 const oldFetch=globalThis.fetch,oldLocation=globalThis.location;
 globalThis.location={href:'http://127.0.0.1:8810/'};
 const expected={scope:'local_country_basemap_preview',production_ready:false,archive_sha256:'a'.repeat(64),source_sha256:'b'.repeat(64),asset_release:'http://127.0.0.1:8810/assets/'+'c'.repeat(64)+'/release.json',rejected_display_geometries:1816};
 try{
  globalThis.fetch=async(url,init)=>{assert.equal(init.credentials,'omit');assert.equal(init.redirect,'error');return Response.json(expected);};
  assert.deepEqual(await countryMap('http://127.0.0.1:8810/preview.json',new AbortController().signal),{assetRelease:expected.asset_release,archive:expected.archive_sha256,omissions:1816,bounds:[[67,5],[99,38]]});
  for(const patch of [{production_ready:true},{archive_sha256:'bad'},{asset_release:'https://third-party.example/assets/'+'c'.repeat(64)+'/release.json'},{rejected_display_geometries:-1}]){
   globalThis.fetch=async()=>Response.json({...expected,...patch});await assert.rejects(countryMap('http://127.0.0.1:8810/preview.json',new AbortController().signal));
  }
  for(const scope of ['regional_development','country_development']){globalThis.fetch=async(url,init)=>{assert.equal(init.credentials,'omit');return Response.json({version:1,scope,production_admitted:false,postal_boundaries:'regional_development'});};assert.equal(await countrySearchOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal),scope==='country_development');}
  for(const boundaries of ['selected_original_source_development']){globalThis.fetch=async()=>Response.json({version:1,scope:'country_development',production_admitted:false,postal_boundaries:boundaries});assert.equal(await countrySearchOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal),true);}
  globalThis.fetch=async()=>Response.json({version:1,scope:'country_development',production_admitted:false,postal_boundaries:'admitted'});await assert.rejects(countrySearchOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal));
  globalThis.fetch=async()=>Response.json({version:1,scope:'country_development',production_admitted:true,postal_boundaries:'regional_development'});await assert.rejects(countrySearchOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal));
  globalThis.fetch=async()=>Response.json({version:1,country_url:null});assert.equal(await countryOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal),undefined);
  globalThis.fetch=async()=>Response.json({version:1,country_url:'http://127.0.0.1:8810/preview.json'});assert.equal(await countryOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal),'http://127.0.0.1:8810/preview.json');
  globalThis.fetch=async()=>Response.json({version:1,country_url:'http://127.0.0.1:8830/preview.json'});await assert.rejects(countryOption('http://127.0.0.1:8810/api/v1/release/',new AbortController().signal));
  await assert.rejects(countryMap('http://127.0.0.1:8830/preview.json',new AbortController().signal));
 }finally{globalThis.fetch=oldFetch;if(oldLocation===undefined)delete globalThis.location;else globalThis.location=oldLocation;}
});
test('national data notices are exact bounded single-line texts from the attached set',()=>{
 const notice='© OpenStreetMap contributors, ODbL 1.0';
 assert.deepEqual(checkAttribution({version:1,notices:[{services:['graph','search'],text:notice},{services:['postal'],text:'PIN boundaries, CC0 1.0 licence'}]}),[notice,'PIN boundaries, CC0 1.0 licence']);
 for(const bad of [null,{version:2,notices:[{text:notice}]},{version:1,notices:[]},{version:1,notices:[{text:'short'}]},{version:1,notices:[{text:notice+'\nInjected'}]},{version:1,notices:[{text:'x'.repeat(1025)}]},{version:1,notices:Array(9).fill({text:notice})},{version:1,notices:[{text:7}]}])
  assert.throws(()=>checkAttribution(bad));
});
