import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {parseTerrain,terrainPrefix,terrainSource,terrainIdentity,loadTerrain}=await import('../../apps/web/src/map/terrain.ts');

const origin='https://maps.example',url=origin+'/maps-service/api/v1/terrain/capabilities.json',release='sha256:'+'a'.repeat(64);
function capabilities(){const root=url.replace('capabilities.json','')+'a'.repeat(64)+'/';return {version:1,release,bounds:[77,12,78,14],minzoom:12,maxzoom:14,tile_size:256,encoding:'mapbox',encoding_step_m:.1,source_accuracy:'unverified',dem:root+'dem/{z}/{x}/{y}.png',hillshade:root+'hillshade/{z}/{x}/{y}.png',metadata:{dem_release:release,source:'Owned fixture',source_date:'2026-10-30',vertical_datum:'Owned reference',attribution:'Owned <fixture> & "source"',height_model:'synthetic',resolution_m:30,native_maxzoom:14,synthetic:true}};}

test('elevation binds exact release source footprint and native precision',()=>{
 const c=parseTerrain(capabilities(),url,origin),s=terrainSource(c);
 assert.equal(c.metadata.source,'Owned fixture');assert.equal(c.source_accuracy,'unverified');
 assert.deepEqual(s,{type:'raster-dem',tiles:[c.dem],tileSize:256,minzoom:12,maxzoom:14,bounds:[77,12,78,14],encoding:'mapbox',attribution:'Owned &lt;fixture&gt; &amp; &quot;source&quot;'});
 assert.equal(terrainPrefix(url,origin),origin+'/maps-service/api/v1/terrain/');
});
test('unchanged release labels cannot substitute changed coverage or provenance',()=>{
 const c=capabilities(),identity=terrainIdentity(c);
 for(const mutate of [v=>v.bounds[0]=77.1,v=>v.metadata.source_date='unknown',v=>v.metadata.attribution='Different source',v=>v.minzoom=13]){const d=structuredClone(c);mutate(d);assert.notEqual(terrainIdentity(d),identity);}
 const reordered=Object.fromEntries(Object.entries(c).reverse());reordered.metadata=Object.fromEntries(Object.entries(c.metadata).reverse());assert.equal(terrainIdentity(reordered),identity);
});
test('elevation refuses credentialed foreign and ambiguous configured resource paths',()=>{
 for(const candidate of ['https://other.example/terrain/capabilities.json','https://user:pass@maps.example/terrain/capabilities.json',url+'?token=x',url+'#x',origin+'/capabilities.json',origin+'/terrain/%63apabilities.json','http://maps.example/terrain/capabilities.json'])assert.throws(()=>terrainPrefix(candidate,origin));
});
test('untrusted capabilities cannot change source release geometry encoding or authority',()=>{
 // A streets palette is never an elevation product, even when named terrain.
 for(const palette of [{theme:'green'},{version:8,name:'Terrain',layers:[{type:'background',paint:{'background-color':'#71945a'}}]}])assert.throws(()=>parseTerrain(palette,url,origin));
 const changes=[c=>c.release='sha256:'+'b'.repeat(64),c=>c.metadata.dem_release='sha256:'+'b'.repeat(64),c=>c.dem='https://other.example/tile',c=>c.hillshade=c.dem,c=>c.bounds=[77,14,78,12],c=>c.maxzoom=22,c=>c.metadata.native_maxzoom=13,c=>c.encoding='terrarium',c=>c.encoding_step_m=.01,c=>c.source_accuracy='surveyed',c=>c.metadata.synthetic=false,c=>c.metadata.resolution_m=0,c=>c.metadata.source='bad\nsource',c=>c.grant='publisher',c=>c.metadata.access='public'];
 for(const change of changes){const c=capabilities();change(c);assert.throws(()=>parseTerrain(c,url,origin));}
});
test('elevation fetch omits credentials and rejects cacheable or malformed service success',async()=>{
 const original=globalThis.fetch,info=console.info,logs=[];console.info=message=>logs.push(JSON.parse(message));let request;
 try{
  globalThis.fetch=async(u,options)=>{request={url:String(u),...options};return new Response(JSON.stringify(capabilities()),{headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});};
  assert.equal((await loadTerrain(url,origin,new AbortController().signal)).release,release);
  assert.equal(request.credentials,'omit');assert.equal(request.cache,'no-store');assert.equal(request.redirect,'error');assert.equal(request.url,url);assert.ok(request.signal);
  for(const [body,headers,status]of [['{}',{'Content-Type':'application/json','Cache-Control':'no-store'},200],[JSON.stringify(capabilities()),{'Content-Type':'application/json','Cache-Control':'public'},200],['PNG',{'Content-Type':'image/png','Cache-Control':'no-store'},200],['{}',{'Content-Type':'application/json','Cache-Control':'no-store'},503]]){
   globalThis.fetch=async()=>new Response(body,{headers,status});await assert.rejects(loadTerrain(url,origin,new AbortController().signal));
  }
  globalThis.fetch=async()=>new Response(' '.repeat(16385),{headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
  await assert.rejects(loadTerrain(url,origin,new AbortController().signal));
  for(const log of logs){assert.equal(log.operation,'terrain');assert.ok(['capability_transport','capability_decode'].includes(log.stage));assert.ok(Number.isFinite(log.elapsed_ms));assert.ok(log.error_kind);assert.equal(log.request_id,null);assert.ok(!JSON.stringify(log).includes('maps.example'));}
  assert.equal(logs.length,5);
 }finally{globalThis.fetch=original;console.info=info;}
});
