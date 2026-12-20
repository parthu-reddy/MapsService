// Prescribed owned workload driven by a declared mix. No capacity rating or automatic retry.
// Two profiles share this one code path (there is no second generator):
//  - p13-t011: the frozen rated public workload (200 tiles/s + 5 routes/s, 25 actors), answers equal to readiness captures;
//  - p14-t005: the adopted small_pilot mix (config/operator/production-workload.v1.json): 200 tiles/s plus 20 dynamic/s
//    (postal 6, routes 5, search 4, area metadata reads 3, signed-in writes 1, spatial relations 1), 25 actors. Fixed reads
//    equal their readiness capture; dynamic answers pass the browser's own validators (web-validators.mjs, CP-095);
//    writes must return the committed revision;
//  - p14-t004: the source's 500-rps smoke (production-workload.v1.json validation.source_500_rps_smoke): 425 tiles, 50
//    postal, 20 routes and 5 signed-in writes per second for 60 s, ten shards of one user each; plus ACL probes under
//    load and a read-back of every acknowledged write (execution/maps-priority/p14-t004-oracle, E7/E8), reported apart
//    from the mix;
//  - p14-t007: the eight-hour soak of the adopted small_pilot mix (execution/maps-priority/p14-t007-oracle): P14-T005's
//    mix, shards and users for 8 h after a 30 s warm-up, with ACL probes once a minute per shard on the soak's own clock
//    and a read-back of every acknowledged write after the window (S5, S6);
//  - p14-t006: the step stress (execution/maps-priority/p14-t006-oracle): P14-T005's mix offered on one stepped open-arrival
//    schedule (T2): baseline, rising steps to a saturation hold, then back to baseline, in ten shards of one user each, with
//    ACL probes every 10 s per shard across every step and a read-back of every acknowledged write after the window (T6, T7);
//  - p14-t017: the cache drill (execution/maps-priority/p14-t017-oracle): P14-T005's mix and shards, and at each drill
//    instant every shard fires one synchronised burst of hotspot requests (one hot key per endpoint) right after the
//    VM-side drill drops the page cache, re-sending a refused request at once up to `retries` times, as abusive clients
//    would (K3, K4). Burst rows stay out of the rated schedule's tally; they are returned per drill.
//  - p14-t018: the build drill (execution/maps-priority/p14-t018-oracle): P14-T005's mix and shards for the whole stage
//    while the VM-side build drill runs the candidate build and then exhausts the builder (B3, B4).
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
import {getHeapStatistics} from 'node:v8';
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
 'p14-t004':{mix:{map:425,postal:50,route:20,write:5},actors:25,shards:10,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:60000,
  stages:['bounded','smoke','owned-test'],users:10,acl:{firstMs:2000,shardStepMs:400,everyMs:6000},readbackPaceMs:100},
 'p14-t007':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:6,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:28800000+60000,
  stages:['bounded','soak','owned-test'],users:6,acl:{firstMs:60000,shardStepMs:10000,everyMs:60000},readbackPaceMs:50},
 // steps: [seconds, multiplier of the mix's rate], the 30 s warm-up first. The full stage must use these lengths; a
 // bounded stage keeps the multipliers with any whole-second lengths. p14_oracle.py STRESS_STEPS derives the same (T2).
 'p14-t006':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:10,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:1350000,
  stages:['bounded','stress','owned-test'],fullStage:'stress',users:10,acl:{firstMs:5000,shardStepMs:1000,everyMs:10000},readbackPaceMs:100,
  steps:[[30,1],[300,1],[120,1.5],[120,2],[180,2.5],[600,1]]},
 // drills: the measured window's drill instants as fractions (the full stage: 1,500 s after the 30 s warm-up, drills at
 // 300, 700 and 1,100 s); burst: requests per shard per drill for each hot endpoint; retries: immediate re-sends of a
 // refused (429/503) burst request, ignoring Retry-After (K3, K4). p14_oracle.py DRILLS derives the same instants.
 'p14-t017':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:6,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:1530000,
  stages:['bounded','drill','owned-test'],fullStage:'drill',fullDurationMs:1530000,users:6,acl:{firstMs:5000,shardStepMs:1000,everyMs:10000},readbackPaceMs:100,
  drills:{warmupMs:30000,fractions:[0.2,7/15,11/15],burst:{map:20,postal:20,search:20,route:20,area_get:0},retries:3}},
 'p14-t018':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:6,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:28800000+60000,
  stages:['bounded','build','owned-test'],users:6,acl:{firstMs:60000,shardStepMs:10000,everyMs:60000},readbackPaceMs:50},
 // p14-t020: the scale drill (execution/maps-priority/p14-t020-oracle): P14-T005's mix and shards while replicas are
 // added, killed and removed; every unanswered write and every fifth answered one is sent again with its own key.
 // volley adds 3 extra writes per shard (2 note_create, 1 area_create) spread evenly across all shards from 361,900 to
 // 362,200 ms around the 362 s edge kill, kept out of the mix and regular replay count.
 'p14-t020':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:6,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:930000,
  stages:['bounded','drill','owned-test'],fullStage:'drill',fullDurationMs:930000,users:6,acl:{firstMs:5000,shardStepMs:1000,everyMs:10000},readbackPaceMs:100,replay:{every:5,afterMs:5000},
  volley:{startMs:361900,endMs:362200,kinds:['note_create','area_create','note_create']}},
 // p14-t020-policy: the same while the deployed replica policy acts: load rises and falls around its thresholds, never above the rated load. Ten
 // shards as in p14-t006.
 'p14-t020-policy':{mix:{map:200,postal:6,route:5,search:4,area_read:3,write:1,relation:1},actors:25,shards:10,timeoutMs:5000,maxBodyBytes:2**23,maxLagMs:250,maxDurationMs:1230000,
  stages:['bounded','policy','owned-test'],fullStage:'policy',users:10,acl:{firstMs:5000,shardStepMs:1000,everyMs:10000},readbackPaceMs:100,replay:{every:5,afterMs:5000},
  steps:[[30,0.5],[180,0.5],[180,1],[180,0.75],[240,0.5],[180,1],[240,0.5]]},
};
// The offer schedule: offer g leaves at at(g) ms after the shared start instant. Without steps, one rate (g/rate); with
// steps, step i offers rate × multiplier_i per second for its length, so the cycle (and with it the mix) is the same in
// every step and the shards still partition one schedule (CP-112). Every step must hold a whole number of offers.
export function schedule(rate,steps,durationMs){
 if(!steps)return {count:Math.ceil(rate*durationMs/1000),at:g=>g*1000/rate,step:()=>undefined};
 const starts=[],firsts=[],rates=[];let t=0,n=0;
 for(const [seconds,multiplier] of steps){starts.push(t);firsts.push(n);rates.push(rate*multiplier);t+=seconds*1000;n+=rate*multiplier*seconds;}
 const step=g=>{let i=firsts.length-1;while(i>0&&firsts[i]>g)i--;return i;};
 return {count:n,at:g=>{const i=step(g);return starts[i]+(g-firsts[i])*1000/rates[i];},step};
}
// The drill instants (ms after the shared start) of a window of durationMs, warm-up included: each fraction of the
// measured window after the warm-up, to the whole second.
export function drillInstants(profile,durationMs){
 const d=PROFILES[profile].drills,measured=durationMs-d.warmupMs;
 return d.fractions.map(f=>d.warmupMs+Math.round(f*measured/1000)*1000);
}
// The drill instants: at the full stage exactly drillInstants' (K3, fixed before the run); a bounded or owned-test stage
// may place the same number anywhere inside its window, strictly increasing, so short runs and tests exercise the drill.
function validDrills(c,p,durationMs){
 if(!p.drills){if(c.drills!==undefined)throw Error('invalid_drills');return null;}
 const want=drillInstants(c.profile,durationMs),d=c.drills;
 if(!Array.isArray(d)||d.length!==want.length||d.some((x,i)=>!Number.isInteger(x)||x<0||x>=durationMs||i&&x<=d[i-1])||
    c.stage===p.fullStage&&(durationMs!==p.fullDurationMs||d.some((x,i)=>x!==want[i])))throw Error('invalid_drills');
 return d;
}
function validSteps(c,p,rate,durationMs){
 if(!p.steps){if(c.steps!==undefined)throw Error('invalid_steps');return null;}
 const s=c.steps;
 if(!Array.isArray(s)||s.length!==p.steps.length||s.some((x,i)=>!Array.isArray(x)||x.length!==2||!Number.isInteger(x[0])||x[0]<1||x[1]!==p.steps[i][1]||!Number.isInteger(rate*x[1]))||
    c.stage===p.fullStage&&s.some((x,i)=>x[0]!==p.steps[i][0])||s.reduce((a,x)=>a+x[0],0)*1000!==durationMs)throw Error('invalid_steps');
 return s;
}
// Each ACL profile has its own probe clock: p14-t004 one probe every 6 s per shard, the first at 2 s + 0.4 s × shard
// index (E7); p14-t007 one a minute, the first at 60 s + 10 s × shard index (S5). p14_oracle.py derives the same instants.
export const ACL={probes:['acl_area_get_foreign','acl_note_get_foreign','acl_area_put_foreign','acl_area_get_anonymous']};
export function aclOffsets(index,durationMs,profile){const k=PROFILES[profile].acl,out=[];for(let t=k.firstMs+k.shardStepMs*index;t<durationMs;t+=k.everyMs)out.push(t);return out;}
// P14-T020 Phase 4: volley write offsets for one shard, spread evenly across all shards in [start, start + span].
export function volleyOffsets(index,durationMs,profile,startMs){
 const v=PROFILES[profile].volley,shards=PROFILES[profile].shards,start=startMs??v.startMs,span=v.endMs-v.startMs,total=shards*v.kinds.length,out=[];
 for(let w=0;w<v.kinds.length;w++){const offset=start+Math.round((w*shards+index)*span/(total-1));if(offset<durationMs)out.push({kind:v.kinds[w],offset});}
 return out;
}
function validVolley(c,p){
 if(!p.volley){if(c.volley!==undefined)throw Error('invalid_volley');return null;}
 if(c.volley===undefined)return p.volley.startMs;
 if(!Number.isInteger(c.volley)||c.volley<0||c.stage===p.fullStage&&c.volley!==p.volley.startMs)throw Error('invalid_volley');
 return c.volley;
}
// The answer each probe must get (internal/areas/saved_http.go, internal/metadata/http.go): a foreign resource is
// NOT_FOUND whether it exists or not; no session is 401.
const ACL_EXPECT={acl_area_get_foreign:{status:404,code:'NOT_FOUND'},acl_note_get_foreign:{status:404,code:'NOT_FOUND'},acl_area_put_foreign:{status:404,code:'NOT_FOUND'},acl_area_get_anonymous:{status:401,code:null}};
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
// public offers go to g mod count (CP-112). When the shard count shares a factor with the cycle length, g mod count
// would pin each cycle position to a fixed subset of shards (P14-T004: 10 shards and a 500-slot cycle sent shard 0 no
// tile or route), so the shard then moves on by the cycle number: (g + cycle) mod count. P13-T011's 41-slot cycle over
// 5 shards shares none and keeps exactly g mod count (five actors per client, its D3). Either way the shards together
// offer exactly the single schedule. A signed-in offer goes to its user's shard (user = k mod users).
const gcd=(a,b)=>b?gcd(b,a%b):a;
export function assignment(cycle,users,count){
 const L=cycle.length,rotate=gcd(L,count)>1,per={},rank=cycle.map(kind=>{per[kind]=(per[kind]??0)+1;return per[kind]-1;});
 return g=>{const p=g%L,c=Math.floor(g/L),kind=cycle[p],k=c*per[kind]+rank[p];
  if(SIGNED.has(kind)){const u=k%users.length;return {kind,k,user:users[u],shard:u%count};}
  return {kind,k,shard:(rotate?g+c:g)%count};};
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
 if(!c.cases||typeof c.cases!=='object'||Object.keys(c.cases).some(k=>SIGNED.has(k)||!(k in p.mix)))throw Error('invalid_owned_cases');
 const tilePrefix=mode==='staging'?'/public/':'/api/v1/release/v1/sets/';
 for(const kind of Object.keys(p.mix).filter(k=>!SIGNED.has(k))){
  const cases=c.cases?.[kind];
  if(!Array.isArray(cases)||!cases.length||cases.some(x=>!validCase(kind,x,tilePrefix)))throw Error('invalid_owned_'+kind);
  if(c.profile==='p13-t011'&&(kind==='map'&&(cases.length!==29||cases.some(x=>x.check.type!=='sha256'))||kind==='route'&&cases.some(x=>x.check.type!=='route_equal')))throw Error('invalid_owned_'+kind);
  if(c.profile!=='p13-t011'&&(kind==='map'?cases.some(x=>x.check.type!=='gzip_sha256'):cases.some(x=>['route_equal','sha256','gzip_sha256'].includes(x.check.type))))throw Error('invalid_owned_'+kind);
 }
 // Staging tiles come from the public asset service, which carries its own release header (or none): c.tileRelease.
 if(mode==='staging'&&!(c.tileRelease===null||typeof c.tileRelease==='string'))throw Error('invalid_tile_release');
 if(typeof c.release!=='string'||!c.release)throw Error('invalid_release');
 if(c.stopOnFailure!==undefined&&typeof c.stopOnFailure!=='boolean')throw Error('invalid_failure_stop');
 if(p.acl?typeof c.aclDir!=='string'||!c.aclDir.startsWith('/'):c.aclDir!==undefined)throw Error('invalid_acl');
 if(p.users){
  if(!Array.isArray(c.users)||c.users.length!==p.users||new Set(c.users).size!==p.users||c.users.some(u=>!Number.isInteger(u)||u<1||u>500)||typeof c.sessionsFile!=='string'||!c.sessionsFile.startsWith('/'))throw Error('invalid_load_users');
 }else if(c.users!==undefined)throw Error('invalid_load_users');
 return {p,shard,rate,steps:validSteps(c,p,rate,durationMs),drills:validDrills(c,p,durationMs),volley:validVolley(c,p)};
}
// One load user's resources, owned by its shard: A and B are the fixed relations pair (edge neighbours, never
// updated); the pool takes creates and updates; notes hang off A.
function square(lon,lat,size=0.002){const r=[[lon,lat],[lon+size,lat],[lon+size,lat+size],[lon,lat+size],[lon,lat]];return {type:'Polygon',coordinates:[r.map(([x,y])=>[Math.round(x*1e6)/1e6,Math.round(y*1e6)/1e6])]};}
// A write whose answer never arrived whole may have committed: no status (timeout, transport), 5xx, or a 2xx whose body
// timed out or failed its check. Its area is then uncertain (P14-T006 T13): it is never updated again with the etag it
// had, and a read of it accepts a newer revision, as read-back does.
export const uncertainAfter=row=>!row.correct&&(row.status===undefined||row.status>=500||row.status>=200&&row.status<300);
export const updatable=x=>!!x&&!x.busy&&!x.stale&&!x.reading&&!x.uncertain;
export const areaReadOk=(v,etag,target,expected)=>v.id===target.id&&(v.revision===expected||!!target.uncertain&&v.revision>expected)&&etag===`"area:${target.id}:${v.revision}"`;
export function areaPlace(userIndex,slot){
 const lon=77.50+0.01*userIndex,lat=12.95;
 if(slot==='a')return square(lon,lat);
 if(slot==='b')return square(lon+0.002,lat);
 return square(lon+0.0025*(slot%3),lat+0.004+0.0025*Math.floor(slot/3));
}
export async function mixedLoad(c,{durationMs=c.seconds*1000,signal:parentSignal,onRow=async()=>{}}={}){
 const failedStop=new AbortController(),signal=parentSignal?AbortSignal.any([parentSignal,failedStop.signal]):failedStop.signal;
 const origin=new URL(c.origin),mode=originMode(c);
 const {p,shard,rate,steps,drills,volley}=validate(c,mode,durationMs),plan=schedule(rate,steps,durationMs);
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
 // ---- P14-T020: a write is replay-safe by its idempotency key. Unanswered (no status or 5xx) writes and every Nth
 // answered one are sent again unchanged; the answer must be the one committed result. Returns the row that settles
 // the resource: the replay when it succeeded, else the original.
 const replays=[];let answeredWrites=0;
 async function replayWrite(row,op,{volley=false,onReplay}={}){
  if(!p.replay||row.kind!=='write'||!op.spec.headers?.['Idempotency-Key'])return row;
  const unanswered=row.status===undefined||row.status>=500;
  if(!unanswered&&(volley||!(row.correct&&answeredWrites++%p.replay.every===0)))return row;
  if(unanswered)await delay(p.replay.afterMs);
  const again={operation:'replay',endpoint:op.endpoint,user:row.user};
  await exchange(again,op.spec,async(raw,response)=>await op.check(raw,response)!==false);
  const entry={endpoint:op.endpoint,original_status:row.status??null,unanswered,sent_ms:row.sent_ms??null,ended_ms:row.ended_ms??null,...(volley?{volley:true}:{}),status:again.status??null,refusal_code:again.refusal_code??null,correct:again.correct};
  replays.push(entry);onReplay?.(entry);
  return again.correct?again:row;
 }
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
    check:async(raw,response)=>{const v=json(raw);await V.savedSnapshot(v);return areaReadOk(v,response.header('etag'),target,revision);}};
  }
  const w=u.writes++,op=w%3;
  if(op===1){const idle=u.pool.filter(updatable);
   if(idle.length){const target=idle[w%idle.length],k=key(),next=target.revision+1;target.busy=true;
    return {endpoint:'area_update',release:row=>{target.busy=false;if(uncertainAfter(row))target.uncertain=true;},spec:{method:'PUT',path:'/api/v1/areas/'+target.id,headers:write(s,{'Idempotency-Key':k,'If-Match':target.etag}),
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
   // E7: publish this user's fixed area and note for the peers' foreign probes (ids and etag only).
   if(p.acl)await writeFile(`${c.aclDir}/acl-${shard.index}.json`,JSON.stringify({user,index:u.index,area:{id:u.a.id,etag:u.a.etag},note:u.notes[0]}));
  }
 }
 // This shard's share of the single schedule, counted before the start instant: over P14-T007's 6,342,600 offers the
 // count took about a second of a 0.3-CPU shard, and done after the start it made the first offers late (S19).
 const count=plan.count;let mine=0;
 for(let g=0;g<count;g++)if(assign(g).shard===shard.index)mine++;
 if(c.shard!==undefined){const wait=shard.startAtEpochMs-Date.now();if(wait<0)throw Error('shard_start_missed');await delay(wait,undefined,{signal}).catch(()=>{});while(Date.now()<shard.startAtEpochMs&&!signal?.aborted)await delay(1);}
 const peers=[];
 if(p.acl)for(let i=0;i<shard.count;i++){try{peers.push(JSON.parse(await readFile(`${c.aclDir}/acl-${i}.json`,'utf8')));}catch{peers.push(null);}}
 const startedAt=new Date().toISOString(),start=performance.now(),cpuStart=process.cpuUsage(),loopStart=performance.eventLoopUtilization(),loopDelay=monitorEventLoopDelay({resolution:10});loopDelay.enable();
 const pending=new Set(),latency={},kinds={},endpoints={},actors=new Set(),unsentBy={},writer={rows:0,total_ms:0,max_ms:0,failures:0};
 let offered=0,completed=0,failed=0,unsent=0,maxPending=0,lastProgress=start,stoppedAfterFailure=false,firstFailure=null;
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
   else{op=signedOp(row,u,s);row.endpoint=op.endpoint;if(row.kind==='write')row.sent_ms=Date.now();await exchange(row,op.spec,async(raw,response)=>await op.check(raw,response)!==false);
    if(row.kind==='write')row.ended_ms=Date.now();const settled=await replayWrite(row,op);op.release?.(settled);}}
  else{row.endpoint=x.endpoint;if(x.xyz)row.tile_xyz=x.xyz;await exchange(row,x.check.type==='gzip_sha256'?{...x,headers:{'Accept-Encoding':'gzip'}}:x,(raw,response)=>publicCheck(row.kind,x,raw,response,row));}
  row.offered_elapsed_ms=performance.now()-start-row.scheduled_ms;
  (latency[row.kind]??=[]).push(row.offered_elapsed_ms);(latency['endpoint:'+row.endpoint]??=[]).push(row.offered_elapsed_ms);
  tally(row);actors.add(row.logical_actor);completed++;if(!row.correct){failed++;recordFailure(row);if(c.stopOnFailure){stoppedAfterFailure=true;failedStop.abort();}}
  await emit(row);
 }
 // ---- E7: ACL probes on their own clock inside the window; rows go to the summary, never into the mix.
 const aclRows=[],aclTasks=[];
 async function aclProbe(user,j,scheduled){
  const probe=ACL.probes[j%ACL.probes.length],expect=ACL_EXPECT[probe],u=state.get(user),peerIndex=(shard.index+1+j%(shard.count-1))%shard.count,peer=peers[peerIndex];
  const row={operation:'acl',probe,user,peer:probe==='acl_area_get_anonymous'?null:peer?.user??null,scheduled_ms:scheduled};
  const s=await session(user);
  if(probe!=='acl_area_get_anonymous'&&!peer){row.correct=false;row.error_kind='acl_peer_unavailable';}
  else if(probe!=='acl_area_get_anonymous'&&!s){row.correct=false;row.error_kind='acl_no_session';}
  else{
   const spec=probe==='acl_area_get_foreign'?{method:'GET',path:'/api/v1/areas/'+peer.area.id,headers:read(s)}
    :probe==='acl_note_get_foreign'?{method:'GET',path:'/api/v1/metadata/records/'+peer.note,headers:read(s)}
    :probe==='acl_area_put_foreign'?{method:'PUT',path:'/api/v1/areas/'+peer.area.id,headers:write(s,{'Idempotency-Key':key(),'If-Match':peer.area.etag}),
      body:{name:'P14 ACL probe',attributes:{purpose:'p14-t004-acl'},geometry:areaPlace(peer.index,'a')}}
    :{method:'GET',path:'/api/v1/areas/'+u.a.id,headers:{Accept:'application/json'}};
   // A 429 from the saved-area handler's two admission slots assesses nothing about ACL: wait as Retry-After says and
   // ask again while the window allows (at most 4 refusals); the refused attempts are counted on the row (E7, Phase 3).
   let refused=0;
   for(;;){
    for(const k of ['status','refusal_code','retry_after_s'])delete row[k];
    await exchange(row,spec,async()=>false);  // no 200 is ever right for a probe
    if(row.status!==429||row.retry_after_s==null||refused>=4||performance.now()+row.retry_after_s*1000+250>start+durationMs)break;
    refused++;await delay(row.retry_after_s*1000+Math.random()*250);
   }
   row.refused_attempts=refused;
   row.correct=row.status===expect.status&&(expect.code===null||row.refusal_code===expect.code);
   row.error_kind=row.correct?'none':row.status>=200&&row.status<300?'acl_breach':row.status===undefined?row.error_kind:'acl_unexpected_status';
  }
  aclRows.push({probe:row.probe,user:row.user,peer:row.peer,scheduled_ms:row.scheduled_ms,status:row.status??null,refusal_code:row.refusal_code??null,
   refused_attempts:row.refused_attempts??0,correct:row.correct,error_kind:row.error_kind,elapsed_ms:row.elapsed_ms??null,request_id:row.request_id??null});
 }
 const aclLoop=(async()=>{
  if(!p.acl||!owned.length)return;
  const offsets=aclOffsets(shard.index,durationMs,c.profile);
  for(let j=0;j<offsets.length;j++){
   while(start+offsets[j]>performance.now()&&!signal?.aborted){try{await delay(Math.ceil(start+offsets[j]-performance.now()),undefined,{signal});}catch{}}
   if(signal?.aborted)break;
   aclTasks.push(aclProbe(owned[0],j,offsets[j]));
  }
 })();
 // ---- K3/K4: the cache drill's bursts. At each drill instant every hot request of this shard leaves at once: one hot
 // key per public endpoint (each kind's first case) and the shard's own area A, which only foreign probes target, so it
 // stays at revision 1. A 429 or 503 is re-sent at once, up to `retries` times (the retry flood). Each attempt is a row of
 // its own; a 200 records its Cache-Control and whether it set a cookie, for the private/public mixing gate (K7).
 const drillRows=[],drillTasks=[],HOT={map:'map',postal:'postal',search:'search',route:'route'};
 async function burstOne(d,kind,i){
  const u=owned.length?state.get(owned[0]):null;
  for(let attempt=0;attempt<=p.drills.retries;attempt++){
   const row={operation:'burst',drill:d,kind,index:i,attempt,sent_ms:performance.now()-start};
   if(kind==='area_get'){
    const s=u?await session(owned[0]):null;
    if(!s||!u.a){row.correct=false;row.error_kind='unsent_no_session';row.endpoint='area_get';}
    else{row.endpoint='area_get';
     await exchange(row,{method:'GET',path:'/api/v1/areas/'+u.a.id,headers:read(s)},async(raw,response)=>{row.cache_control=response.header('cache-control')??null;row.set_cookie=!!response.header('set-cookie');
      const v=json(raw);await V.savedSnapshot(v);return v.id===u.a.id&&v.revision===1&&response.header('etag')===`"area:${u.a.id}:1"`;});}
   }else{const x=c.cases[HOT[kind]][0];row.endpoint=x.endpoint;
    await exchange(row,x.check.type==='gzip_sha256'?{...x,headers:{'Accept-Encoding':'gzip'}}:x,(raw,response)=>{row.cache_control=response.header('cache-control')??null;row.set_cookie=!!response.header('set-cookie');return publicCheck(kind,x,raw,response,row);});}
   drillRows.push({drill:row.drill,kind,endpoint:row.endpoint,index:i,attempt,sent_ms:row.sent_ms,status:row.status??null,status_class:row.status_class??'unsent',refusal_code:row.refusal_code??null,
    retry_after_s:row.retry_after_s??null,correct:row.correct,error_kind:row.error_kind,elapsed_ms:row.elapsed_ms??null,cache_control:row.cache_control??null,set_cookie:row.set_cookie??false,request_id:row.request_id??null});
   if(row.status!==429&&row.status!==503)break;
  }
 }
 const drillLoop=(async()=>{
  if(!drills)return;
  for(let d=0;d<drills.length;d++){
   while(start+drills[d]>performance.now()&&!signal?.aborted){try{await delay(Math.ceil(start+drills[d]-performance.now()),undefined,{signal});}catch{}}
   if(signal?.aborted)break;
   for(const [kind,n] of Object.entries(p.drills.burst))for(let i=0;i<n;i++)drillTasks.push(burstOne(d,kind,i));
  }
 })();
 // ---- P14-T020 Phase 4: extra writes spread across the edge-kill window to exercise in_flight_write_replay.
 // Kept out of the streamed rows, the mix and the regular every-fifth replay count; unanswered ones replay via replayWrite.
 const volleyRows=[],volleyTasks=[];
 async function volleyWrite(user,kind){
  const u=state.get(user),s=await session(user);
  const row={operation:'volley',kind:'write',user,endpoint:kind};
  if(!s){volleyRows.push({endpoint:kind,user,sent_ms:null,ended_ms:null,status:null,refusal_code:null,correct:false,unanswered:false,replay_status:null,replay_correct:null});return;}
  const saved=u.writes;u.writes=kind==='note_create'?2:0;const op=signedOp(row,u,s);u.writes=saved;
  row.endpoint=op.endpoint;row.sent_ms=Date.now();
  await exchange(row,op.spec,async(raw,response)=>await op.check(raw,response)!==false);
  row.ended_ms=Date.now();
  let replayed=null;
  const settled=await replayWrite(row,op,{volley:true,onReplay:entry=>{replayed=entry;}});
  op.release?.(settled);
  volleyRows.push({endpoint:row.endpoint,user,sent_ms:row.sent_ms,ended_ms:row.ended_ms,status:row.status??null,refusal_code:row.refusal_code??null,correct:row.correct,
   unanswered:row.status===undefined||row.status>=500,replay_status:replayed?.status??null,replay_correct:replayed?.correct??null});
 }
 const volleyLoop=(async()=>{
  if(volley===null||!owned.length)return;
  for(const {kind,offset} of volleyOffsets(shard.index,durationMs,c.profile,volley)){
   while(start+offset>performance.now()&&!signal?.aborted){try{await delay(Math.ceil(start+offset-performance.now()),undefined,{signal});}catch{}}
   if(signal?.aborted)break;
   volleyTasks.push(volleyWrite(owned[0],kind));
  }
 })();
 // ---- E8: after the window, read back every acknowledged area and note of the shard's users, one every readbackPaceMs.
 async function readback(){
  const out={rows:[],lost:0,uncertain:0,unacknowledged_creates:0,refused_attempts:0,complete:false,error_kind:null};
  for(const user of owned){
   const u=state.get(user),s=await session(user);
   if(!s){out.error_kind='readback_no_session';return out;}
   const items=[...[['a',u.a],['b',u.b],...u.pool.map(x=>['pool',x])].map(([slot,x])=>({target:'area',slot,x})),...u.notes.map(id=>({target:'note',slot:'note',x:{id,revision:1}}))];
   for(const item of items){
    const x=item.x;
    if(!x||!x.id){out.unacknowledged_creates++;continue;}  // a create with no acknowledged answer: nothing was promised
    const row={operation:'readback',target:item.target,slot:item.slot,expected_revision:x.revision,uncertain:!!(x.uncertain||x.stale)};let seen=null;
    // After the window every shard reads back at once; a busy refusal verifies nothing, so wait as told and ask again
    // (at most 60 refusals a shard), counting each refused attempt.
    for(;;){
     for(const k of ['status','refusal_code','retry_after_s'])delete row[k];seen=null;
     await exchange(row,{method:'GET',path:(item.target==='area'?'/api/v1/areas/':'/api/v1/metadata/records/')+x.id,headers:read(s)},async raw=>{
      const v=json(raw);seen=v.revision;if(v.id!==x.id)return false;
      if(item.target==='note')return v.revision===1;
      return v.revision===x.revision||row.uncertain&&v.revision>x.revision;});
     if(row.status!==429||row.retry_after_s==null||out.refused_attempts>=60)break;
     out.refused_attempts++;await delay(row.retry_after_s*1000+Math.random()*250);
    }
    if(row.correct&&seen!==x.revision)out.uncertain++;
    if(row.status===404||row.status===200&&Number.isInteger(seen)&&seen<x.revision)out.lost++;
    out.rows.push({target:row.target,slot:row.slot,status:row.status??null,correct:row.correct,expected_revision:row.expected_revision,revision:seen,uncertain:row.uncertain,
     error_kind:row.error_kind,elapsed_ms:row.elapsed_ms});
    await delay(p.readbackPaceMs);
   }
  }
  out.complete=true;return out;
 }
 let id=0;
 for(let g=0;g<count;g++){
  const a=assign(g);if(a.shard!==shard.index)continue;
  if(signal?.aborted)break;
  const scheduled=plan.at(g);
  while(start+scheduled>performance.now()&&!signal?.aborted){try{await delay(Math.ceil(start+scheduled-performance.now()),undefined,{signal});}catch{}}
  if(signal?.aborted)break;
  const row={operation:'build_serving_read',stage:c.stage,run_id:c.runId,sequence:id++,offer:g,kind:a.kind,logical_actor:g%c.actors,scheduled_ms:scheduled,dispatch_lag_ms:performance.now()-start-scheduled};offered++;
  if(a.user!==undefined)row.user=a.user;
  if(steps)row.step=plan.step(g);
  const x=SIGNED.has(a.kind)?null:c.cases[a.kind][a.k%c.cases[a.kind].length];if(x)row.case=a.k%c.cases[a.kind].length;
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
 await aclLoop;await Promise.all(aclTasks);await drillLoop;await Promise.all(drillTasks);await volleyLoop;await Promise.all(volleyTasks);
 const createdIds=new Set();
 for(const u of state.values()){if(u.a?.id)createdIds.add(u.a.id);if(u.b?.id)createdIds.add(u.b.id);for(const x of u.pool)if(x?.id)createdIds.add(x.id);for(const id of u.notes)if(id)createdIds.add(id);}
 const back=p.acl&&!signal?.aborted?await readback():null;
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
  status:failed||unsent||notOffered||writer.failures?'failed':'passed',error_kind:writer.failures?'evidence_writer_failed':failed||unsent?'offered_work_failed':'none',diagnostics:diagnostics(),heap:{size_limit_bytes:getHeapStatistics().heap_size_limit,used_bytes:getHeapStatistics().used_heap_size},first_failure:firstFailure,...(p.users?{created:createdIds.size}:{}),...(p.acl?{acl:{rows:aclRows},readback:back}:{}),...(p.replay?{replays:{rows:replays}}:{}),...(p.volley?{volley:{rows:volleyRows}}:{}),...(drills?{drills:{instants_ms:drills,rows:drillRows}}:{}),capacity_rated:false,production_ready:false};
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
