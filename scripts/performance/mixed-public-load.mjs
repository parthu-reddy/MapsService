// Prescribed owned workload driven by a declared mix. No capacity rating or automatic retry.
// Two profiles share this one code path (there is no second generator):
//  - p13-t011: the frozen rated public workload (200 tiles/s + 5 routes/s, 25 actors), answers equal to readiness captures;
//  - p14-t005: the adopted small_pilot mix (config/operator/production-workload.v1.json): 200 tiles/s plus 20 dynamic/s
//    (postal 6, routes 5, search 4, area metadata reads 3, signed-in writes 1, spatial relations 1), 25 actors. Fixed reads
//    equal their readiness capture; dynamic answers pass the browser's own validators (web-validators.mjs, CP-095);
//    writes must return the committed revision.
import {performance,monitorEventLoopDelay} from 'node:perf_hooks';
import {setTimeout as delay} from 'node:timers/promises';
import {createHash,randomBytes} from 'node:crypto';
import {readFile,writeFile,stat} from 'node:fs/promises';
import {createWriteStream} from 'node:fs';
import {once} from 'node:events';
import {isDeepStrictEqual} from 'node:util';
import {pathToFileURL} from 'node:url';
import https from 'node:https';
import {gunzipSync} from 'node:zlib';
import {histogram} from './open-arrival.mjs';

const digest=b=>createHash('sha256').update(b).digest('hex');
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
// Frozen per profile; the controllers derive the same numbers from their policy files and a test compares them (CP-112).
// maxDurationMs: the rated length plus at most the controller's warm-up, which latency excludes (P13 D6, P14 D18).
export const PROFILES={
 'p13-t011':{mix:{map:200,route:5},actors:25,shards:5,timeoutMs:2000,maxBodyBytes:2**21,maxLagMs:250,maxDurationMs:1800000+60000,
  stages:['readiness','baseline','healthy','exhausted','recovery','owned-test'],users:0},
 'p14-t005':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:6,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:1800000+60000,
  stages:['bounded','rated','owned-test'],users:6},
};
// Signed-in kinds run as one load user each; that user's shard sends all of them (D19), so its writes see their own etags.
export const SIGNED=new Set(['area_read','write','relation']);
const PUBLIC_ENDPOINTS={map:['map'],route:['route_short','route_long','route'],postal:['postal_code','postal_neighbours','postal_point'],search:['search_text','search_reverse','search_poi']};
// map: P13 reads tiles uncompressed (sha256, frozen); P14 asks for gzip as a browser does and checks the decoded tile
// (gzip_sha256, D23).
const CHECKS={map:['sha256','gzip_sha256'],route:['route_equal'],route_short:['directions'],route_long:['directions'],postal_code:['postal_code'],postal_neighbours:['postal_page'],postal_point:['postal_point'],search_text:['search'],search_reverse:['search'],search_poi:['search']};
// Two measurement origins. Local fixtures: plain HTTP on the owned serving container's loopback. Oracle staging:
// HTTPS to Caddy on the VM's loopback with the public host name (SNI and Host), trusting exactly the installed Cloudflare
// Origin CA certificate (c.connect.ca, PEM text); the host name is still checked.
// c.connect.address is loopback or one container network service name (Caddy's, so each generator is its own client).
function originMode(c){
 const o=new URL(c.origin);
 if(o.username||o.password||o.pathname!=='/'||o.search||o.hash)return null;
 if(o.protocol==='http:'&&o.hostname==='127.0.0.1'&&c.connect===undefined)return 'loopback';
 if(o.protocol==='https:'&&/^(?:[a-z0-9-]+\.)+[a-z]{2,}$/.test(o.hostname)&&!o.port&&(c.connect?.address==='127.0.0.1'||/^[a-z][a-z0-9-]{0,62}$/.test(c.connect?.address??''))&&(c.connect.port===undefined||Number.isInteger(c.connect.port)&&c.connect.port>0&&c.connect.port<65536)&&typeof c.connect.ca==='string'&&c.connect.ca.includes('BEGIN CERTIFICATE'))return 'staging';
 return null;
}
// One response shape for both modes: status, header lookup and an async-iterable body.
function transport(c,mode){
 if(mode==='loopback')return async(url,init)=>{const r=await fetch(url,init);return {status:r.status,header:n=>r.headers.get(n),body:r.body??[]};};
 const host=new URL(c.origin).hostname;
 const agent=new https.Agent({keepAlive:true,maxSockets:c.maxInFlight,ca:c.connect.ca,allowPartialTrustChain:true,servername:host});
 return(url,init)=>new Promise((resolve,reject)=>{
  const request=https.request({host:c.connect.address,port:c.connect.port??443,servername:host,path:url.pathname+url.search,method:init.method,agent,signal:init.signal,
   headers:{Host:host,'User-Agent':'maps-'+c.profile+'-load/1',...(init.headers??{}),...(init.body?{'Content-Length':Buffer.byteLength(init.body)}:{})}},
   response=>resolve({status:response.statusCode,header:n=>{const v=response.headers[n.toLowerCase()];return v===undefined?null:String(v);},body:response}));
  request.on('error',reject);request.end(init.body);
 });
}
function normalized(b){const d=JSON.parse(b);delete d.save_selection;for(const r of d.routes??[])delete r.computed_at_utc;return d;}
function statusClass(row){
 if(row.unsent)return 'unsent';
 if(row.status===undefined)return row.error_kind==='timeout'?'timeout':row.error_kind==='cancelled'?'cancelled':'transport';
 return row.status===429?'429':row.status>=500?'5xx':row.status>=400?'4xx':row.status>=200&&row.status<300?'2xx':'other';
}
// The kind of offer g in the single schedule, its occurrence k among that kind's offers, and the shard that sends it:
// public offers go to g mod count (CP-112); a signed-in offer goes to its user's shard (user = k mod users).
export function assignment(cycle,users,count){
 const L=cycle.length,per={},rank=cycle.map(kind=>{per[kind]=(per[kind]??0)+1;return per[kind]-1;});
 return g=>{const p=g%L,kind=cycle[p],k=Math.floor(g/L)*per[kind]+rank[p];
  if(SIGNED.has(kind)){const u=k%users.length;return {kind,k,user:users[u],shard:u%count};}
  return {kind,k,shard:g%count};};
}
function validCase(kind,x,tilePrefix){
 if(!x||typeof x.path!=='string'||x.path.includes('?')&&kind==='map'||!(PUBLIC_ENDPOINTS[kind]??[]).includes(x.endpoint)||!(CHECKS[x.endpoint]??[]).includes(x.check?.type))return false;
 if(kind==='map')return x.path.startsWith(tilePrefix)&&x.path.endsWith('.mvt')&&/^[a-f0-9]{64}$/.test(x.check.sha256)&&x.method==='GET';
 if(!x.path.startsWith('/api/v1/release/v1/sets/'))return false;
 if(kind==='route')return x.method==='POST'&&x.path.endsWith('/directions')&&x.body&&typeof x.body==='object'&&(x.check.type==='route_equal'||Number.isFinite(x.check.distance_m));
 if(x.method!=='GET')return false;
 if(x.endpoint==='postal_code')return /^[a-f0-9]{64}$/.test(x.check.sha256)&&/^[0-9]{6}$/.test(x.check.code);
 if(x.endpoint==='postal_neighbours')return !!x.check.target;
 if(x.endpoint==='postal_point')return /^[0-9]{6}$/.test(x.check.pin);
 return x.check.expect_id===null||typeof x.check.expect_id==='string';
}
// Validate the configuration against the profile. Every number that defines the workload must be the frozen one.
function validate(c,mode,durationMs){
 const p=PROFILES[c.profile];
 if(!p)throw Error('invalid_mixed_workload');
 const shard=c.shard??{index:0,count:1};
 if(c.shard!==undefined&&(mode!=='staging'||shard.count!==p.shards||!Number.isInteger(shard.index)||shard.index<0||shard.index>=shard.count||!Number.isSafeInteger(shard.startAtEpochMs)||shard.startAtEpochMs<=0))throw Error('invalid_shard');
 const rate=Object.values(p.mix).reduce((a,b)=>a+b,0),counts={};for(const k of c.cycle??[])counts[k]=(counts[k]??0)+1;
 if(!mode||!p.stages.includes(c.stage)||typeof c.runId!=='string'||!/^[a-zA-Z0-9.-]{1,80}$/.test(c.runId)||
    c.rps!==rate||c.actors!==p.actors||!Number.isInteger(c.maxInFlight)||c.maxInFlight<1||c.maxInFlight>512||c.timeoutMs!==p.timeoutMs||c.maxLagMs!==p.maxLagMs||
    !Number.isInteger(durationMs)||durationMs<1||durationMs>p.maxDurationMs||!Array.isArray(c.cycle)||rate%c.cycle.length&&c.cycle.length%rate||
    Object.keys(counts).length!==Object.keys(p.mix).length||Object.entries(p.mix).some(([k,v])=>counts[k]*rate!==v*c.cycle.length))throw Error('invalid_mixed_workload');
 const tilePrefix=mode==='staging'?'/public/':'/api/v1/release/v1/sets/';
 for(const kind of Object.keys(p.mix).filter(k=>!SIGNED.has(k))){
  const cases=c.cases?.[kind];
  if(!Array.isArray(cases)||!cases.length||cases.some(x=>!validCase(kind,x,tilePrefix)))throw Error('invalid_owned_'+kind);
  if(c.profile==='p13-t011'&&(kind==='map'&&(cases.length!==29||cases.some(x=>x.check.type!=='sha256'))||kind==='route'&&cases.some(x=>x.check.type!=='route_equal')))throw Error('invalid_owned_'+kind);
  if(c.profile==='p14-t005'&&(kind==='map'?cases.some(x=>x.check.type!=='gzip_sha256'):cases.some(x=>['route_equal','sha256','gzip_sha256'].includes(x.check.type))))throw Error('invalid_owned_'+kind);
 }
 // Staging tiles come from the public asset service, which carries its own release header (or none): c.tileRelease.
 if(mode==='staging'&&!(c.tileRelease===null||typeof c.tileRelease==='string'))throw Error('invalid_tile_release');
 if(typeof c.release!=='string'||!c.release)throw Error('invalid_release');
 if(c.stopOnFailure!==undefined&&typeof c.stopOnFailure!=='boolean')throw Error('invalid_failure_stop');
 if(p.users){
  if(!Array.isArray(c.users)||c.users.length!==p.users||new Set(c.users).size!==p.users||c.users.some(u=>!Number.isInteger(u)||u<1||u>500)||typeof c.sessionsFile!=='string'||!c.sessionsFile.startsWith('/'))throw Error('invalid_load_users');
 }else if(c.users!==undefined)throw Error('invalid_load_users');
 return {p,shard,rate};
}
// One load user's resources, owned by its shard: A and B are the fixed relations pair (edge neighbours, never
// updated); the pool takes creates and updates; notes hang off A.
function square(lon,lat,size=0.002){const r=[[lon,lat],[lon+size,lat],[lon+size,lat+size],[lon,lat+size],[lon,lat]];return {type:'Polygon',coordinates:[r.map(([x,y])=>[Math.round(x*1e6)/1e6,Math.round(y*1e6)/1e6])]};}
export function areaPlace(userIndex,slot){
 const lon=77.50+0.01*userIndex,lat=12.95;
 if(slot==='a')return square(lon,lat);
 if(slot==='b')return square(lon+0.002,lat);
 return square(lon+0.0025*(slot%3),lat+0.004+0.0025*Math.floor(slot/3));
}
export async function mixedLoad(c,{durationMs=c.seconds*1000,signal:parentSignal,onRow=async()=>{}}={}){
 const failedStop=new AbortController(),signal=parentSignal?AbortSignal.any([parentSignal,failedStop.signal]):failedStop.signal;
 const origin=new URL(c.origin),mode=originMode(c);
 const {p,shard,rate}=validate(c,mode,durationMs);
 const V=p.users||c.profile==='p14-t005'?await import('./web-validators.mjs'):null;
 const request=transport(c,mode);
 const users=c.users??[],assign=assignment(c.cycle,users,shard.count),owned=users.filter((_,u)=>u%shard.count===shard.index);
 const state=new Map(owned.map(user=>[user,{index:users.indexOf(user),a:null,b:null,pool:[],notes:[],writes:0,reads:0}]));
 // Sessions come from the shard's keeper (p14_keeper.py) through c.sessionsFile, re-read whenever it changes.
 let sessions={},sessionsSeen=0,sessionsCheckedAt=-Infinity;
 async function session(user){
  if(performance.now()-sessionsCheckedAt>=250){sessionsCheckedAt=performance.now();try{const s=await stat(c.sessionsFile);if(s.mtimeMs!==sessionsSeen){sessions=JSON.parse(await readFile(c.sessionsFile,'utf8'));sessionsSeen=s.mtimeMs;}}catch{}}
  const s=sessions[String(user)];return s&&typeof s.csrf==='string'&&s.cookies&&typeof s.cookies==='object'?s:null;
 }
 const startedAt0=Date.now(),setup=[];
 // ---- one request: send, read, check. `check` gets (status, raw, response) and returns true/false or throws.
 async function exchange(row,{method,path,body,headers},check){
  const begin=performance.now(),deadline=AbortSignal.timeout(c.timeoutMs);
  const requestSignal=signal?AbortSignal.any([signal,deadline]):deadline;
  try{
   const response=await request(new URL(path,origin),{method,body:body===undefined?undefined:JSON.stringify(body),headers:{...(body!==undefined?{'Content-Type':'application/json'}:{}),...(headers??{})},signal:requestSignal,credentials:'omit',redirect:'error',cache:'no-store'});
   row.headers_ms=performance.now()-begin;
   row.status=response.status;row.release=response.header('x-maps-release');row.request_id=response.header('x-request-id')?.match(/^[a-f0-9]{32}$/)?.[0]??null;
   const bodyStart=performance.now(),chunks=[];let bytes=0;
   for await(const chunk of response.body){bytes+=chunk.byteLength;if(bytes>p.maxBodyBytes)throw Error('response_limit');chunks.push(chunk);}
   row.body_ms=performance.now()-bodyStart;const verifyStart=performance.now();
   const raw=Buffer.concat(chunks);row.body_sha256=digest(raw);row.bytes=bytes;
   if(row.status===429){const after=Number(response.header('retry-after'));row.retry_after_s=Number.isInteger(after)&&after>=0&&after<=60?after:null;}
   if(row.status>=400){try{const code=JSON.parse(raw)?.error?.code??JSON.parse(raw)?.code;row.refusal_code=typeof code==='string'&&/^[A-Z][A-Z0-9_]{0,63}$/.test(code)?code:null;}catch{row.refusal_code=null;}}
   try{row.correct=row.status===200&&await check(raw,response)===true;}catch{row.correct=false;}
   row.error_kind=row.correct?'none':'response_contract';
   row.verification_ms=performance.now()-verifyStart;
  }catch{row.correct=false;row.error_kind=signal?.aborted?'cancelled':deadline.aborted?'timeout':'transport_or_response_limit';}
  row.elapsed_ms=performance.now()-begin;row.status_class=statusClass(row);
 }
 const json=raw=>JSON.parse(raw.toString('utf8'));
 function releaseIs(response,kind){return response.header('x-maps-release')===(kind==='map'&&mode==='staging'?c.tileRelease:c.release);}
 // ---- public cases
 async function publicCheck(kind,x,raw,response,row){
  if(!releaseIs(response,kind))return false;
  const t=x.check;
  if(t.type==='sha256')return digest(raw)===t.sha256;
  // row.bytes stays the bytes on the wire; the decoded tile is bounded by the same body cap and must equal the capture.
  if(t.type==='gzip_sha256'){if(response.header('content-encoding')!=='gzip')return false;const tile=gunzipSync(raw,{maxOutputLength:p.maxBodyBytes});row.decoded_bytes=tile.length;return digest(tile)===t.sha256;}
  if(t.type==='route_equal')return isDeepStrictEqual(normalized(raw),t.expected);
  const v=json(raw);
  if(t.type==='directions'){V.checkDirections(v,x.body);return Math.abs(v.routes[0].distance_m-t.distance_m)<=1;}
  if(t.type==='postal_code'){V.checkCode(v,t.code);return digest(raw)===t.sha256;}
  if(t.type==='postal_page'){V.checkPage(v,t.target);return true;}
  if(t.type==='postal_point'){V.checkPostalPoint(v);return v.matches.some(m=>m.postal_code===t.pin);}
  if(t.type==='search'){const page=V.checkSearchPage(v);return t.expect_id===null||page.features.some(f=>f.id===t.expect_id);}
  return false;
 }
 // ---- signed-in operations for one owned user; each returns the request and its check.
 const write=(s,extra)=>({Cookie:Object.entries(s.cookies).sort().map(([k,v])=>k+'='+v).join('; '),Origin:origin.origin,'X-CSRF-Token':s.csrf,...(extra??{})});
 const read=s=>({Cookie:Object.entries(s.cookies).sort().map(([k,v])=>k+'='+v).join('; '),Accept:'application/json'});
 const key=()=>'p14-'+randomBytes(16).toString('hex');
 function createArea(u,s,slot,name){
  const k=key(),geometry=areaPlace(u.index,slot);
  return {endpoint:'area_create',spec:{method:'POST',path:'/api/v1/areas',headers:write(s,{'Idempotency-Key':k}),body:{name,attributes:{purpose:'p14-t005-load'},geometry}},
   check:async(raw,response)=>{const v=json(raw);await V.savedSnapshot(v);
    if(!(UUID.test(v.id)&&v.revision===1&&v.committed_revision===1&&v.operation_key===k&&v.lifecycle==='active'&&response.header('etag')===v.etag))return false;
    return {id:v.id,etag:v.etag,revision:1,busy:false};}};
 }
 function signedOp(row,u,s){
  if(row.kind==='relation')
   return {endpoint:'relation',spec:{method:'POST',path:'/api/v1/spatial/relations',headers:write(s),body:{crs:'EPSG:4326',private_selection:{target:{id:u.a.id,revision:1},candidates:[{id:u.b.id,revision:1}]},limit:16}},
    check:async raw=>{const v=json(raw);V.checkAnalysis(v,[u.b.id],null);return v.total_count===1&&v.results[0].id===u.b.id&&v.results[0].relation==='EDGE_NEIGHBOUR';}};
  if(row.kind==='area_read'){
   const r=u.reads++,op=r%3;
   if(op===1)return {endpoint:'area_list',spec:{method:'GET',path:'/api/v1/areas',headers:read(s)},check:async raw=>{const v=V.savedPage(json(raw));return v.items.length>0;}};
   if(op===2){const id=u.notes[r%u.notes.length];
    return {endpoint:'note_get',spec:{method:'GET',path:'/api/v1/metadata/records/'+id,headers:read(s)},
     check:async raw=>{const v=json(raw);await V.snapshot(v);const d=JSON.parse(v.document_json);return v.id===id&&v.revision===1&&d.subject_id===u.a.id&&d.subject_revision==='1';}};}
   const idle=[u.a,...u.pool.filter(x=>x&&!x.busy&&!x.stale)],target=idle[r%idle.length],revision=target.revision;target.reading=(target.reading??0)+1;
   return {endpoint:'area_get',release:()=>{target.reading--;},spec:{method:'GET',path:'/api/v1/areas/'+target.id,headers:read(s)},
    check:async(raw,response)=>{const v=json(raw);await V.savedSnapshot(v);return v.id===target.id&&v.revision===revision&&response.header('etag')===`"area:${target.id}:${revision}"`;}};
  }
  const w=u.writes++,op=w%3;
  if(op===1){const idle=u.pool.filter(x=>x&&!x.busy&&!x.stale&&!x.reading);
   if(idle.length){const target=idle[w%idle.length],k=key(),next=target.revision+1;target.busy=true;
    return {endpoint:'area_update',release:()=>{target.busy=false;},spec:{method:'PUT',path:'/api/v1/areas/'+target.id,headers:write(s,{'Idempotency-Key':k,'If-Match':target.etag}),
     body:{name:`P14 load ${u.index} pool r${next}`,attributes:{purpose:'p14-t005-load'},geometry:areaPlace(u.index,u.pool.indexOf(target))}},
     check:async(raw,response)=>{const v=json(raw);await V.savedSnapshot(v);
      const ok=v.id===target.id&&v.revision===next&&v.committed_revision===next&&v.etag===`"area:${target.id}:${next}"`&&response.header('etag')===v.etag;
      if(ok){target.revision=next;target.etag=v.etag;}else target.stale=true;return ok;}};}
  }
  if(op===2){const k=key();
   return {endpoint:'note_create',spec:{method:'POST',path:'/api/v1/metadata/records',headers:write(s,{'Idempotency-Key':k}),
    body:{schema_version:1,subject_kind:'custom_area',subject_id:u.a.id,subject_revision:'1',attributes:{note:'P14-T005 load'}}},
    check:async(raw,response)=>{const v=json(raw),id=v.resource_id;const ok=UUID.test(id??'')&&v.revision===1&&response.header('etag')===`"metadata:${id}:1"`;if(ok)u.notes.push(id);return ok;}};}
  const slot=u.pool.length;u.pool.push(null);
  const op2=createArea(u,s,slot,`P14 load ${u.index} pool ${slot}`);
  return {...op2,check:async(raw,response)=>{const made=await op2.check(raw,response);if(!made)return false;u.pool[slot]=made;return true;},release:()=>{if(u.pool[slot]===null)u.pool[slot]={stale:true};}};
 }
 // ---- setup: each owned user's fixed resources, before the shared start instant. Not part of the mix; reported apart.
 // A failed setup request names itself: endpoint, status, the finite refusal code and error kind (never a body or header).
 const setupRetries=[],retryable=(row,until)=>row.status===429&&row.retry_after_s!==null&&setupRetries.length<24&&Date.now()+row.retry_after_s*1000<until-2000;
 const retryRecord=row=>({endpoint:row.endpoint,user:row.user,status:row.status,refusal_code:row.refusal_code??null,retry_after_s:row.retry_after_s});
 const setupFailed=row=>Object.assign(Error('setup_failed'),{setup:{endpoint:row.endpoint,user:row.user,status:row.status??null,refusal_code:row.refusal_code??null,error_kind:row.error_kind??null,request_id:row.request_id??null}});
 if(owned.length){
  const until=shard.startAtEpochMs??Date.now()+60000;
  for(const user of owned){
   let s=null;while(!(s=await session(user))&&Date.now()<until-2000&&!signal.aborted)await delay(250);
   if(!s)throw Error('setup_no_session');
   const u=state.get(user);
   for(const slot of ['a','b',0]){
    let row,made=null;
    // The saved-area handler admits two requests at a time and answers 429 AREA_BUSY with Retry-After; setup is not
    // measured load, so it waits as told while the start instant allows. Each refused attempt is reported apart.
    for(;;){
     const op=createArea(u,s,slot,`P14 load ${u.index} ${slot}`);row={operation:'setup',user,endpoint:op.endpoint};
     await exchange(row,op.spec,async(raw,response)=>{made=await op.check(raw,response);return !!made;});
     if(made||!retryable(row,until))break;
     setupRetries.push(retryRecord(row));await delay(row.retry_after_s*1000+Math.random()*250);
    }
    setup.push(row);
    if(!made)throw setupFailed(row);
    if(slot==='a')u.a=made;else if(slot==='b')u.b=made;else u.pool.push(made);
   }
   let row;
   for(;;){
    row={operation:'setup',user,endpoint:'note_create'};u.writes=2;const op=signedOp({kind:'write'},u,s);
    await exchange(row,op.spec,op.check);
    if(row.correct||!retryable(row,until))break;
    setupRetries.push(retryRecord(row));await delay(row.retry_after_s*1000+Math.random()*250);
   }
   setup.push(row);if(!row.correct)throw setupFailed(row);
   u.writes=0;
  }
 }
 if(c.shard!==undefined){const wait=shard.startAtEpochMs-Date.now();if(wait<0)throw Error('shard_start_missed');await delay(wait,undefined,{signal}).catch(()=>{});while(Date.now()<shard.startAtEpochMs&&!signal?.aborted)await delay(1);}
 const startedAt=new Date().toISOString(),start=performance.now(),cpuStart=process.cpuUsage(),loopStart=performance.eventLoopUtilization(),loopDelay=monitorEventLoopDelay({resolution:10});loopDelay.enable();
 const count=Math.ceil(rate*durationMs/1000),pending=new Set(),latency={},kinds={},endpoints={},actors=new Set(),unsentBy={},writer={rows:0,total_ms:0,max_ms:0,failures:0};
 let offered=0,completed=0,failed=0,unsent=0,maxPending=0,lastProgress=start,stoppedAfterFailure=false,firstFailure=null,mine=0;
 for(let g=0;g<count;g++)if(assign(g).shard===shard.index)mine++;
 // Fixed-size numeric aggregates. ELU measures event-loop activity, not CPU;
 // neither a delayed timer nor a busy loop is itself a root-cause diagnosis.
 function diagnostics(){const cpu=process.cpuUsage(cpuStart),elu=performance.eventLoopUtilization(loopStart);return {elapsed_ms:performance.now()-start,event_loop:{samples:loopDelay.count,p95_ms:loopDelay.count?loopDelay.percentile(95)/1e6:0,p99_ms:loopDelay.count?loopDelay.percentile(99)/1e6:0,max_ms:loopDelay.count?loopDelay.max/1e6:0,active_ms:elu.active,idle_ms:elu.idle,utilization:elu.utilization},cpu_user_us:cpu.user,cpu_system_us:cpu.system,writer:{...writer}};}
 function recordFailure(row){if(firstFailure)return;firstFailure={operation:'public_load',stage:c.stage,run_id:c.runId,sequence:row.sequence,kind:row.kind,endpoint:row.endpoint??null,error_kind:row.error_kind,status:row.status??null,refusal_code:row.refusal_code??null,request_id:row.request_id??null,scheduled_ms:row.scheduled_ms,dispatch_lag_ms:row.dispatch_lag_ms,pending:pending.size,diagnostics:diagnostics()};}
 async function emit(row){const began=performance.now();try{await onRow(row);}catch{writer.failures++;recordFailure({...row,error_kind:'evidence_writer_failed'});stoppedAfterFailure=true;failedStop.abort();}finally{const ms=performance.now()-began;writer.rows++;writer.total_ms+=ms;writer.max_ms=Math.max(writer.max_ms,ms);}}
 function tally(row){
  const e=endpoints[row.endpoint]??={offered:0,completed:0,correct:0,failed:0,unsent:0,classes:{},refusals:{}};e.offered++;
  if(row.unsent)e.unsent++;else{e.completed++;row.correct?e.correct++:e.failed++;}
  e.classes[row.status_class]=(e.classes[row.status_class]??0)+1;if(row.refusal_code)e.refusals[row.refusal_code]=(e.refusals[row.refusal_code]??0)+1;
  kinds[row.kind]=(kinds[row.kind]??0)+1;
 }
 try{
 async function send(row,x){
  let op;
  if(SIGNED.has(row.kind)){const u=state.get(row.user),s=await session(row.user);
   if(!s){row.correct=false;row.unsent=true;row.endpoint=row.kind;row.error_kind='unsent_no_session';row.status_class='unsent';
    unsent++;unsentBy[row.error_kind]=(unsentBy[row.error_kind]??0)+1;tally(row);recordFailure(row);await emit(row);if(c.stopOnFailure){stoppedAfterFailure=true;failedStop.abort();}return;}
   else{op=signedOp(row,u,s);row.endpoint=op.endpoint;await exchange(row,op.spec,async(raw,response)=>await op.check(raw,response)!==false);op.release?.();}}
  else{row.endpoint=x.endpoint;if(x.xyz)row.tile_xyz=x.xyz;await exchange(row,x.check.type==='gzip_sha256'?{...x,headers:{'Accept-Encoding':'gzip'}}:x,(raw,response)=>publicCheck(row.kind,x,raw,response,row));}
  row.offered_elapsed_ms=performance.now()-start-row.scheduled_ms;
  (latency[row.kind]??=[]).push(row.offered_elapsed_ms);(latency['endpoint:'+row.endpoint]??=[]).push(row.offered_elapsed_ms);
  tally(row);actors.add(row.logical_actor);completed++;if(!row.correct){failed++;recordFailure(row);if(c.stopOnFailure){stoppedAfterFailure=true;failedStop.abort();}}
  await emit(row);
 }
 let id=0;
 for(let g=0;g<count;g++){
  const a=assign(g);if(a.shard!==shard.index)continue;
  if(signal?.aborted)break;
  const scheduled=g*1000/rate;
  while(start+scheduled>performance.now()&&!signal?.aborted){try{await delay(Math.ceil(start+scheduled-performance.now()),undefined,{signal});}catch{}}
  if(signal?.aborted)break;
  const row={operation:'build_serving_read',stage:c.stage,run_id:c.runId,sequence:id++,offer:g,kind:a.kind,logical_actor:g%c.actors,scheduled_ms:scheduled,dispatch_lag_ms:performance.now()-start-scheduled};offered++;
  if(a.user!==undefined)row.user=a.user;
  const x=SIGNED.has(a.kind)?null:c.cases[a.kind][a.k%c.cases[a.kind].length];
  if(row.dispatch_lag_ms>c.maxLagMs||pending.size>=c.maxInFlight){
   row.correct=false;row.unsent=true;row.endpoint=x?.endpoint??a.kind;row.error_kind=row.dispatch_lag_ms>c.maxLagMs?'unsent_generator_late':'unsent_capacity';row.status_class='unsent';
   unsent++;unsentBy[row.error_kind]=(unsentBy[row.error_kind]??0)+1;tally(row);recordFailure(row);await emit(row);if(c.stopOnFailure){stoppedAfterFailure=true;failedStop.abort();}}
  else{const task=send(row,x);pending.add(task);maxPending=Math.max(maxPending,pending.size);task.finally(()=>pending.delete(task));}
  if(performance.now()-lastProgress>=30000){await c.progress?.({operation:'build_serving_isolation',stage:c.stage,run_id:c.runId,elapsed_seconds:(performance.now()-start)/1000,offered,completed,pending:pending.size,failed,unsent,error_kind:failed||unsent?'offered_work_failed':'none',diagnostics:diagnostics()});lastProgress=performance.now();}
 }
 await Promise.all(pending);
 // All scheduled offers span [0,duration); finish the declared window itself.
 while(performance.now()-start<durationMs&&!signal?.aborted)await delay(Math.ceil(durationMs-(performance.now()-start)));
 const measurementElapsed=(performance.now()-start)/1000;
 // A failure can be observed in a microtask before the histogram's timer gets
 // to sample that same stall. Drain it after all measured requests, excluding
 // this bounded diagnostic flush from workload elapsed/response latencies.
 await delay(20);
 const pick=(prefix,field)=>Object.fromEntries(Object.entries(latency).filter(([k])=>prefix?k.startsWith(prefix):!k.includes(':')).map(([k,v])=>[prefix?k.slice(prefix.length):k,histogram(v)[field]]));
 for(const [name,e] of Object.entries(endpoints)){const h=histogram(latency['endpoint:'+name]??[]);Object.assign(e,{p50_ms:h.p50_ms,p95_ms:h.p95_ms,p99_ms:h.p99_ms,max_ms:h.max_ms});}
 const notOffered=mine-offered;
 return {profile:c.profile,stage:c.stage,started_at_utc:startedAt,setup_started_at_utc:new Date(startedAt0).toISOString(),stopped_after_observed_failure:stoppedAfterFailure,elapsed_seconds:measurementElapsed,offered,completed,failed,unsent:unsent+notOffered,unsent_by_reason:{...unsentBy,...(notOffered?{unoffered_after_cancellation:notOffered}:{})},unoffered_after_cancellation:notOffered,scheduled:mine,max_in_flight:maxPending,
  p95_ms:pick(null,'p95_ms'),p99_ms:pick(null,'p99_ms'),kinds,endpoints,setup:setup.map(r=>({user:r.user,endpoint:r.endpoint,status:r.status??null,correct:r.correct,elapsed_ms:r.elapsed_ms})),setup_retries:setupRetries,
  logical_tiles:kinds.map??0,native_routes:kinds.route??0,logical_actors:actors.size,
  status:failed||unsent||notOffered||writer.failures?'failed':'passed',error_kind:writer.failures?'evidence_writer_failed':failed||unsent?'offered_work_failed':'none',diagnostics:diagnostics(),first_failure:firstFailure,capacity_rated:false,production_ready:false};
 }finally{loopDelay.disable();}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const [configFile,outputFile,rowsFile,progressFile]=process.argv.slice(2),started=performance.now();let c={},stream,streamFailed=false,stage='configuration';
 try{
  c=JSON.parse(await readFile(configFile,'utf8'));
  const abort=new AbortController();for(const name of ['SIGINT','SIGTERM'])process.once(name,()=>abort.abort());
  stream=createWriteStream(rowsFile,{flags:'a',highWaterMark:65536});stream.on('error',()=>{streamFailed=true;});
  c.progress=row=>writeFile(progressFile,JSON.stringify(row)+'\n');
  stage='workload';const result=await mixedLoad(c,{signal:abort.signal,onRow:async row=>{if(streamFailed)throw Error('evidence_writer_failed');if(!stream.write(JSON.stringify(row)+'\n'))await once(stream,'drain');}});
  stage='evidence_flush';if(streamFailed)throw Error('evidence_writer_failed');stream.end();await once(stream,'finish');
  stage='resource_snapshot';const resource={cpu:process.cpuUsage(),process:process.resourceUsage(),memory:process.memoryUsage(),cgroup:{}};
  for(const name of ['cpu.stat','cpu.pressure','memory.peak','memory.events','memory.pressure']){try{resource.cgroup[name]=await readFile('/sys/fs/cgroup/'+name,'utf8');}catch{resource.cgroup[name]='unavailable';}}
  result.generator_resources=resource;
  stage='summary_output';await writeFile(outputFile,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({operation:'public_load',stage:c.stage,status:result.status,run_id:c.runId,offered:result.offered,completed:result.completed,failed:result.failed,unsent:result.unsent,error_kind:result.error_kind,first_failure:result.first_failure,diagnostics:result.diagnostics}));process.exitCode=result.status==='passed'?0:2;
 }catch(error){
  // Only a finite kind from this file's own Error names (invalid_*, setup_*, shard_start_missed) is printed, never a message from elsewhere.
  const kind=/^(invalid_[a-z_]+|setup_[a-z_]+|shard_start_missed)$/.test(error?.message??'')?error.message:null;
  console.error(JSON.stringify({operation:'public_load',stage,run_id:typeof c?.runId==='string'&&/^[a-zA-Z0-9.-]{1,80}$/.test(c.runId)?c.runId:null,duration_seconds:(performance.now()-started)/1000,error_kind:streamFailed?'evidence_writer_failed':stage==='configuration'?'configuration_unavailable':kind??'workload_or_evidence_unavailable',...(kind==='setup_failed'&&error.setup?{setup_failure:error.setup}:{})}));process.exitCode=2;
 }finally{stream?.destroy();}
}
