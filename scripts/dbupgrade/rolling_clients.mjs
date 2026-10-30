/** Actual prior/current typed clients over the owned native HTTP byte bridge.
 * The bridge forwards HTTP responses unchanged; this is client/API integration,
 * not a rendered E2E or sign-in journey. */
import {readFileSync,writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {stripTypeScriptTypes} from 'node:module';
import assert from 'node:assert/strict';
const [container,priorSource,currentSource,proofDirectory]=process.argv.slice(2);
const ready=JSON.parse(readFileSync(proofDirectory+'/clients-ready.json'));
const clientModule=async path=>import('data:text/javascript;base64,'+Buffer.from(stripTypeScriptTypes(readFileSync(path,'utf8'),{mode:'strip'})).toString('base64'));
const prior=await clientModule(priorSource),current=await clientModule(currentSource);
const requests=[];
globalThis.fetch=async(url,init={})=>{
 const headers=Object.fromEntries(new Headers(init.headers).entries());
 const q={URL:String(url),Method:init.method??'GET',Body:init.body??'',Headers:headers};
 const child=spawnSync('docker',['exec','-i','--env','MAPS_ROLLING_HTTP_BRIDGE=owned','--env','MAPS_DATABASE_FIXTURE=owned-disposable',container,'/build/baseline-rolling.test','-test.run=^TestHTTPBridge$'],{input:JSON.stringify(q),encoding:'utf8',timeout:7000,maxBuffer:3<<20});
 if(child.status!==0)throw new Error('owned_http_bridge_failed');
 const raw=JSON.parse(child.stdout);requests.push({url:q.URL,method:q.Method,status:raw.status,credentials:init.credentials??null,redirect:init.redirect??null,cache:init.cache??null});
 return new Response([204,205,304].includes(raw.status)?null:Buffer.from(raw.body,'base64'),{status:raw.status,headers:raw.headers});
};
const rows=[];
try{
 // The matrix pins the initial set in every client before another live actual
 // app activates the update. Both protocol1 client builds remain supported.
 await fetch('http://127.0.0.1:8781/_fixture/switch?to=old&key=ts-old',{method:'POST'});
 const clients=[];
 for(const [clientName,module] of [['prior',prior],['current',current]])for(const port of ['8781','8782']){
  const c=new module.ReleaseClient(`http://127.0.0.1:${port}/api/v1/release/`);await c.connect();assert.equal(c.pin.release,ready.old);clients.push({clientName,port,c,module});
 }
 const v2=new current.ReleaseClient('http://127.0.0.1:8782/api/v1/release/',2);await v2.connect();assert.equal(v2.pin.release,ready.old);assert.equal(v2.pin.contract,2);clients.push({clientName:'current-v2',port:'8782',c:v2,module:current,contract:2});
 const update=await fetch('http://127.0.0.1:8782/_fixture/switch?key=ts-new',{method:'POST'});assert.equal(update.status,204);
 for(const {clientName,port,c,module,contract=1} of clients){
  for(const service of ['graph','tiles','search']){
   const response=await c.fetch(service,'units');assert.equal(response.status,200);const data=await response.json();assert.equal(data.release,ready.old);assert.equal(data.distance_m,100);assert.equal(data.duration_s,10);assert.equal(data.unknown,null);assert.equal(data.flag,false);assert.equal(data.zero,0);
  }
  const fresh=new module.ReleaseClient(`http://127.0.0.1:${port}/api/v1/release/`,contract);await fresh.connect();assert.equal(fresh.pin.release,ready.new);assert.equal(c.pin.release,ready.old);
  rows.push({client:clientName,api:port==='8781'?'prior':'expanded',old_pin_preserved:true,new_context_updated:true,field_units_unknown_semantics:true,contract});
 }
 for(const port of ['8781','8782']){
  const response=await fetch(`http://127.0.0.1:${port}/api/v1/release/v3/context`);assert.equal(response.status,426);assert.equal(response.headers.get('cache-control'),'no-store');assert.equal((await response.json()).code,'CLIENT_UPGRADE_REQUIRED');
 }
 // Feed the real unsupported-context bytes through the actual current client;
 // only the request path is changed by this deliberate unsupported test variant.
 await assert.rejects(new current.ReleaseClient('http://127.0.0.1:8781/api/v1/release/',2).connect(),/RELEASE_RELOAD_REQUIRED/);
 const bridge=globalThis.fetch;globalThis.fetch=(url,init)=>bridge(String(url).replace('/v1/context','/v3/context'),init);
 await assert.rejects(new current.ReleaseClient('http://127.0.0.1:8781/api/v1/release/').connect(),/RELEASE_RELOAD_REQUIRED/);globalThis.fetch=bridge;
 for(const r of requests.filter(r=>r.url.includes('/api/v1/release/v1/'))){assert.equal(r.credentials,'omit');assert.equal(r.redirect,'error');assert.equal(r.cache,'no-store');}
 writeFileSync(proofDirectory+'/clients-result.json',JSON.stringify({status:'passed',matrix:rows,unsupported_api_variants:3,current_client_upgrade_classification:true,requests,scope:'Actual prior/current TypeScript ReleaseClient and actual separately compiled Go coordinator over native HTTP. Synthetic dimensional backend payloads; no rendered or native engine/source proof.'},null,2)+'\n');
}catch(error){writeFileSync(proofDirectory+'/clients-result.json',JSON.stringify({status:'failed',error_kind:error.name,requests},null,2)+'\n');throw error;}
