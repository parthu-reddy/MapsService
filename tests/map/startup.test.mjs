import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {startup,releaseStartup}=await import('../../apps/web/src/map/startup.ts');
const {ReleaseClient}=await import('../../apps/web/src/map/release.ts');
const origin='https://maps.example',release='a'.repeat(64);
globalThis.location={href:origin+'/'};

function full(base='/api/v1/release/'){
 const set=base+'v1/sets/'+release+'/';
 const feature=available=>({available,reason:available?'RELEASE_ACTIVE':'DATA_RELEASE_UNAVAILABLE'});
 return {version:1,base,
  context:{contract:1,release,synthetic:false,expires_at_utc:new Date(Date.now()+60000).toISOString(),services:{graph:set+'graph/',tiles:set+'tiles/',search:set+'search/',postal:set+'postal/'}},
  route_capabilities:{scope:'country_development',alternatives_supported:true,graph_release:'sha256:'+release,coverage_snapshot:'sha256:'+release,profile_gate:'sha256:'+release,production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:true,modes:[{profile:'car',available:true,reason:'READY'}]},
  search_options:{version:1,scope:'country_development',production_admitted:false,postal_boundaries:'selected_original_source_development'},
  attribution:{version:1,notices:[{services:['graph','search'],text:'© OpenStreetMap contributors, ODbL 1.0',source_sha256:release},{services:['postal'],text:'PIN boundaries, CC0 1.0 licence',source_sha256:release}]},
  assets:{version:1,revision:release,asset_url:origin+'/assets/'+release,tilejson:origin+'/public/'+release+'/basemap.json',files:{},synthetic:false,production_admitted:true},
  features:{map:feature(true),postal:feature(true),routing:feature(true),editing:feature(false),search:feature(true),terrain:feature(false)},
  suggest:feature(true)};
}
const reply=(body,init={})=>new Response(typeof body==='string'?body:JSON.stringify(body),{headers:{'content-type':'application/json','X-Request-ID':'owned-7'},...init});
/** Run one startup against a fixed answer, keeping what was requested and logged. */
async function run(answer,{base='/',signal=new AbortController().signal,at=startup}={}){
 const original=globalThis.fetch,log=console.info,requests=[],logs=[];
 globalThis.fetch=async(url,init)=>{requests.push({url:String(url),init});return answer();};
 console.info=line=>logs.push(JSON.parse(line));
 try{return {result:await at(base,signal),requests,logs};}finally{globalThis.fetch=original;console.info=log;}
}
function refused(out,stage,cause,requestID='owned-7'){
 assert.equal(out.result,null);assert.equal(out.requests.length,1);assert.equal(out.logs.length,1);
 const [entry]=out.logs;
 assert.deepEqual(Object.keys(entry).sort(),['elapsed_ms','error_kind','operation','request_id','run_id','stage','step']);
 assert.deepEqual([entry.operation,entry.stage,entry.step,entry.error_kind,entry.request_id],['startup','startup',stage,cause,requestID]);
 assert.match(entry.run_id,/^[a-f0-9-]{36}$/);
 assert.ok(Number.isFinite(entry.elapsed_ms)&&entry.elapsed_ms>=0);
}

test('one credential-free revalidating request gives every field at either base',async()=>{
 for(const prefix of ['/','/maps-service/']){
  const document=full(prefix+'api/v1/release/'),out=await run(()=>reply(document),{base:prefix});
  assert.equal(out.requests.length,1);
  assert.deepEqual(out.logs.map(l=>[l.operation,l.stage,l.error_kind,l.request_id]),[['startup','startup',null,'owned-7']]);
  const [{url,init}]=out.requests;
  assert.equal(url,document.base+'bootstrap');
  assert.deepEqual([init.credentials,init.redirect,init.referrerPolicy,init.cache],['omit','error','no-referrer','no-cache']);
  const {client,...rest}=out.result;
  assert.deepEqual(rest,{base:document.base,routes:document.route_capabilities,routing:true,search:true,notices:document.attribution.notices.map(n=>n.text),assets:document.assets,searchAvailable:true,suggest:true});
  assert.ok(client instanceof ReleaseClient);
  assert.equal(client.pin.release,release);assert.equal(client.pin.services.postal,origin+document.base+'v1/sets/'+release+'/postal/');
  assert.ok(Object.isFrozen(client.pin.services));
 }
});
test('a release base other than the app base is read the same way',async()=>{
 const out=await run(()=>reply(full('/inspector/')),{base:origin+'/inspector/',at:releaseStartup});
 assert.equal(out.requests[0].url,origin+'/inspector/bootstrap');assert.equal(out.result.base,origin+'/inspector/');assert.equal(out.result.client.pin.release,release);
});
test('absent optional sections and regional scopes are reported as such',async()=>{
 const document=full();document.search_options=null;document.attribution=null;document.assets=null;
 document.route_capabilities={...document.route_capabilities,scope:'regional_development',alternatives_supported:false};
 document.features.search={available:false,reason:'DATA_RELEASE_UNAVAILABLE'};
 document.suggest={available:false,reason:'DATA_RELEASE_UNAVAILABLE'};
 const {result}=await run(()=>reply(document));
 assert.deepEqual([result.search,result.notices,result.assets,result.routing,result.searchAvailable,result.suggest],[false,[],null,false,false,false]);
 for(const boundaries of ['regional_development','selected_original_source_development']){
  const regional=full();regional.search_options={version:1,scope:'regional_development',production_admitted:false,postal_boundaries:boundaries};
  assert.equal((await run(()=>reply(regional))).result.search,false);
 }
});
test('each broken section refuses the whole document with one safe line',async()=>{
 const notice='© OpenStreetMap contributors, ODbL 1.0';
 const cases=[
  ['document',[d=>d.version=2,d=>delete d.version,d=>d.base='https://other.example/api/v1/release/',d=>d.base='/other/api/v1/release/']],
  ['context_identity',[d=>d.context=null,d=>d.context.contract=2,d=>d.context.release=['a'.repeat(64)],d=>d.context.expires_at_utc=new Date(Date.now()-1000).toISOString()],'INVALID_RELEASE_CONTEXT'],
  ['context_identity',[d=>d.context.services=null,d=>d.context.services.search='https://private-source-canary.example/',d=>d.context.services.postal=d.base+'v1/sets/'+'b'.repeat(64)+'/postal/'],'RELEASE_CONTEXT_MISMATCH'],
  ['route_capabilities',[d=>delete d.route_capabilities,d=>d.route_capabilities.production_admitted=true,d=>d.route_capabilities.scope='admitted']],
  ['search_options',[d=>delete d.search_options,d=>d.search_options.postal_boundaries='admitted',d=>d.search_options.production_admitted=true,d=>d.search_options.scope='private-source-canary']],
  ['attribution',[d=>delete d.attribution,d=>d.attribution.version=2,d=>d.attribution.notices=[],d=>d.attribution.notices=[{text:'short'}],d=>d.attribution.notices=[{text:notice+'\nInjected'}],d=>d.attribution.notices=[{text:'x'.repeat(1025)}],d=>d.attribution.notices=Array(9).fill({text:notice}),d=>d.attribution.notices=[{text:7}]]],
  ['assets',[d=>delete d.assets,d=>d.assets=7,d=>d.assets=[]]],
  ['features',[d=>delete d.features,d=>delete d.features.terrain,d=>d.features.search={available:true,reason:'DATA_RELEASE_UNAVAILABLE'}]],
  ['suggest',[d=>delete d.suggest,d=>d.suggest=null,d=>d.suggest=true,d=>d.suggest={available:'yes',reason:'RELEASE_ACTIVE'},d=>d.suggest={available:true,reason:'DATA_RELEASE_UNAVAILABLE'}]]
 ];
 for(const [stage,mutations,cause='invalid'] of cases)for(const mutate of mutations){
  const document=full();mutate(document);
  const out=await run(()=>reply(document));
  refused(out,stage,cause);
  assert.ok(!JSON.stringify(out.logs).includes('private-source-canary'));
 }
});
test('404 is silent; transport, status, type, encoding and size failures are one safe line',async()=>{
 const missing=await run(()=>new Response('{}',{status:404}));assert.equal(missing.result,null);assert.deepEqual(missing.logs,[]);
 refused(await run(()=>{throw Error('private raw canary');}),'transport','unavailable',null);
 refused(await run(()=>reply({},{status:503})),'transport','unavailable');
 refused(await run(()=>reply(full(),{headers:{'content-type':'text/html','X-Request-ID':'owned-7'}})),'decode','invalid');
 refused(await run(()=>new Response('{',{headers:{'content-type':'application/json','X-Request-ID':'bad id'}})),'decode','invalid',null);
 for(const body of ['{','x'.repeat(16385)])refused(await run(()=>reply(body)),'decode','invalid');
 for(const body of ['{}','null','7'])refused(await run(()=>reply(body)),'document','invalid');
});
test('exactly 16384 bytes are accepted and one more is refused',async()=>{
 const text=JSON.stringify(full()),padded=size=>text+' '.repeat(size-Buffer.byteLength(text));
 assert.equal(Buffer.byteLength(padded(16384)),16384);
 assert.equal((await run(()=>reply(padded(16384)))).result.client.pin.release,release);
 refused(await run(()=>reply(padded(16385))),'decode','invalid');
});
test('a cancelled startup is logged as cancelled and pins nothing',async()=>{
 const abort=new AbortController();
 refused(await run(()=>{abort.abort();return reply(full());},{signal:abort.signal}),'decode','request_cancelled');
});
