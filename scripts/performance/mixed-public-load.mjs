// Prescribed owned public workload. No capacity rating or automatic retry.
import {performance,monitorEventLoopDelay} from 'node:perf_hooks';
import {setTimeout as delay} from 'node:timers/promises';
import {createHash} from 'node:crypto';
import {readFile,writeFile} from 'node:fs/promises';
import {createWriteStream} from 'node:fs';
import {once} from 'node:events';
import {isDeepStrictEqual} from 'node:util';
import {pathToFileURL} from 'node:url';
import https from 'node:https';
import {histogram} from './open-arrival.mjs';

const digest=b=>createHash('sha256').update(b).digest('hex');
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
 if(mode==='loopback')return async(url,init)=>{const r=await fetch(url,init);return {status:r.status,header:n=>r.headers.get(n),body:r.body};};
 const host=new URL(c.origin).hostname;
 const agent=new https.Agent({keepAlive:true,maxSockets:c.maxInFlight,ca:c.connect.ca,allowPartialTrustChain:true,servername:host});
 return(url,init)=>new Promise((resolve,reject)=>{
  const request=https.request({host:c.connect.address,port:c.connect.port??443,servername:host,path:url.pathname,method:init.method,agent,signal:init.signal,
   headers:{Host:host,'User-Agent':'maps-p13-t011-load/1',...(init.headers??{}),...(init.body?{'Content-Length':Buffer.byteLength(init.body)}:{})}},
   response=>resolve({status:response.statusCode,header:n=>{const v=response.headers[n.toLowerCase()];return v===undefined?null:String(v);},body:response}));
  request.on('error',reject);request.end(init.body);
 });
}
function normalized(b){const d=JSON.parse(b);delete d.save_selection;for(const r of d.routes??[])delete r.computed_at_utc;return d;}
export async function mixedLoad(c,{durationMs=c.seconds*1000,signal:parentSignal,onRow=async()=>{}}={}){
 const failedStop=new AbortController(),signal=parentSignal?AbortSignal.any([parentSignal,failedStop.signal]):failedStop.signal;
 const origin=new URL(c.origin),mode=originMode(c),tilePrefix=mode==='staging'?'/public/':'/api/v1/release/v1/sets/';
 // One of c.shard.count clients that together offer exactly the single generator's schedule (staging only: the gateway
 // budgets each client separately). Shard k sends global offers g = k, k+count, k+2*count, ... at g/205 s from one shared
 // start instant (startAtEpochMs, the same host clock for every shard); kind, tile and actor follow g as the single
 // generator's would, so routes stay evenly spaced 200 ms apart across the shards. Independent shard clocks instead put
 // the shards' routes at random phases fixed for a whole stage (run 20261213T091106Z: colliding routes queued for the
 // engine slots, moving route p95 between stages by up to 50% with no candidate present).
 const shard=c.shard??{index:0,count:1};
 if(c.shard!==undefined&&(mode!=='staging'||!Number.isInteger(shard.count)||shard.count!==5||!Number.isInteger(shard.index)||shard.index<0||shard.index>=shard.count||!Number.isSafeInteger(shard.startAtEpochMs)||shard.startAtEpochMs<=0))throw Error('invalid_shard');
 if(!mode||
    !['readiness','baseline','healthy','exhausted','recovery','owned-test'].includes(c.stage)||typeof c.runId!=='string'||!/^[a-zA-Z0-9.-]{1,80}$/.test(c.runId)||
    c.rps!==205/shard.count||c.actors!==25/shard.count||(!Number.isInteger(c.maxInFlight)||c.maxInFlight<1||c.maxInFlight>512)||c.timeoutMs!==2000||c.maxLagMs!==250||!Number.isInteger(durationMs)||durationMs<1||durationMs>1800000+60000||
    c.cycle.length!==41||c.cycle[0]!=='route'||c.cycle.slice(1).some(x=>x!=='map')||c.tiles.length!==29)throw Error('invalid_mixed_workload');
 // The cap is the frozen 1800 s baseline plus at most 60 s of the controller's warm-up (P13 D6), which latency excludes.
 for(const t of c.tiles){if(!t.path.startsWith(tilePrefix)||!t.path.endsWith('.mvt')||!/^[a-f0-9]{64}$/.test(t.sha256)||t.path.includes('?'))throw Error('invalid_owned_tile');}
 if(!c.routePath.startsWith('/api/v1/release/v1/sets/')||!c.routePath.endsWith('/directions'))throw Error('invalid_owned_route');
 // Staging tiles come from the public asset service, which carries its own release header (or none): c.tileRelease.
 if(mode==='staging'&&!(c.tileRelease===null||typeof c.tileRelease==='string'))throw Error('invalid_tile_release');
 if(c.stopOnFailure!==undefined&&typeof c.stopOnFailure!=='boolean')throw Error('invalid_failure_stop');
 const request=transport(c,mode);
 if(c.shard!==undefined){const wait=shard.startAtEpochMs-Date.now();if(wait<0)throw Error('shard_start_missed');await delay(wait,undefined,{signal}).catch(()=>{});while(Date.now()<shard.startAtEpochMs&&!signal?.aborted)await delay(1);}
 const startedAt=new Date().toISOString(),start=performance.now(),cpuStart=process.cpuUsage(),loopStart=performance.eventLoopUtilization(),loopDelay=monitorEventLoopDelay({resolution:10});loopDelay.enable();
 const count=Math.ceil(c.rps*durationMs/1000),pending=new Set(),latency={map:[],route:[]},counts={map:0,route:0},actors=new Set(),writer={rows:0,total_ms:0,max_ms:0,failures:0};let offered=0,completed=0,failed=0,unsent=0,maxPending=0,lastProgress=start,stoppedAfterFailure=false,firstFailure=null;
 // Fixed-size numeric aggregates. ELU measures event-loop activity, not CPU;
 // neither a delayed timer nor a busy loop is itself a root-cause diagnosis.
 function diagnostics(){const cpu=process.cpuUsage(cpuStart),elu=performance.eventLoopUtilization(loopStart);return {elapsed_ms:performance.now()-start,event_loop:{samples:loopDelay.count,p95_ms:loopDelay.count?loopDelay.percentile(95)/1e6:0,p99_ms:loopDelay.count?loopDelay.percentile(99)/1e6:0,max_ms:loopDelay.count?loopDelay.max/1e6:0,active_ms:elu.active,idle_ms:elu.idle,utilization:elu.utilization},cpu_user_us:cpu.user,cpu_system_us:cpu.system,writer:{...writer}};}
 function recordFailure(row){if(firstFailure)return;firstFailure={operation:'public_load',stage:c.stage,run_id:c.runId,sequence:row.sequence,kind:row.kind,error_kind:row.error_kind,request_id:row.request_id??null,scheduled_ms:row.scheduled_ms,dispatch_lag_ms:row.dispatch_lag_ms,pending:pending.size,diagnostics:diagnostics()};}
 async function emit(row){const began=performance.now();try{await onRow(row);}catch{writer.failures++;recordFailure({...row,error_kind:'evidence_writer_failed'});stoppedAfterFailure=true;failedStop.abort();}finally{const ms=performance.now()-began;writer.rows++;writer.total_ms+=ms;writer.max_ms=Math.max(writer.max_ms,ms);}}
 try{
 async function send(row,tile){
  const begin=performance.now(),deadline=AbortSignal.timeout(c.timeoutMs);
  const requestSignal=signal?AbortSignal.any([signal,deadline]):deadline;row.dispatch_lag_ms=begin-start-row.scheduled_ms;
  try{
   const response=await request(new URL(tile?.path??c.routePath,origin),{method:row.kind==='route'?'POST':'GET',body:row.kind==='route'?JSON.stringify(c.routeBody):undefined,headers:row.kind==='route'?{'Content-Type':'application/json'}:undefined,signal:requestSignal,credentials:'omit',redirect:'error',cache:'no-store'});
   row.headers_ms=performance.now()-begin;
   row.status=response.status;row.release=response.header('x-maps-release');row.request_id=response.header('x-request-id')?.match(/^[a-f0-9]{32}$/)?.[0]??null;
   const bodyStart=performance.now();
   const chunks=[];let bytes=0;
   for await(const chunk of response.body){bytes+=chunk.byteLength;if(bytes>2**21)throw Error('response_limit');chunks.push(chunk);}
   row.body_ms=performance.now()-bodyStart;const verifyStart=performance.now();
   const raw=Buffer.concat(chunks);row.body_sha256=digest(raw);row.bytes=bytes;
   row.correct=row.status===200&&row.release===(row.kind==='map'&&mode==='staging'?c.tileRelease:c.release)&&(row.kind==='map'?row.body_sha256===tile.sha256:isDeepStrictEqual(normalized(raw),c.expectedRoute));
   row.error_kind=row.correct?'none':'response_contract';
   row.verification_ms=performance.now()-verifyStart;
  }catch{row.correct=false;row.error_kind=signal?.aborted?'cancelled':deadline.aborted?'timeout':'transport_or_response_limit';}
  row.elapsed_ms=performance.now()-begin;row.offered_elapsed_ms=performance.now()-start-row.scheduled_ms;
  latency[row.kind].push(row.offered_elapsed_ms);counts[row.kind]++;actors.add(row.logical_actor);completed++;if(!row.correct){failed++;recordFailure(row);if(c.stopOnFailure){stoppedAfterFailure=true;failedStop.abort();}}
  await emit(row);
 }
 for(let id=0;id<count;id++){
  if(signal?.aborted)break;
  const offer=shard.index+id*shard.count,scheduled=offer*1000/(c.rps*shard.count);
  while(start+scheduled>performance.now()&&!signal?.aborted){try{await delay(Math.ceil(start+scheduled-performance.now()),undefined,{signal});}catch{}}
  if(signal?.aborted)break;
  const row={operation:'build_serving_read',stage:c.stage,run_id:c.runId,sequence:id,kind:c.cycle[offer%c.cycle.length],logical_actor:offer%(c.actors*shard.count),scheduled_ms:scheduled,dispatch_lag_ms:performance.now()-start-scheduled};offered++;
  if(row.dispatch_lag_ms>c.maxLagMs||pending.size>=c.maxInFlight){row.correct=false;row.unsent=true;row.error_kind=row.dispatch_lag_ms>c.maxLagMs?'unsent_generator_late':'unsent_capacity';unsent++;recordFailure(row);await emit(row);if(c.stopOnFailure){stoppedAfterFailure=true;failedStop.abort();}}
  else{const tile=row.kind==='map'?c.tiles[offer%c.tiles.length]:null;if(tile)row.tile_xyz=tile.xyz;const task=send(row,tile);pending.add(task);maxPending=Math.max(maxPending,pending.size);task.finally(()=>pending.delete(task));}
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
 const distribution=Object.fromEntries(Object.entries(latency).map(([k,v])=>[k,histogram(v)]));
 return {stage:c.stage,started_at_utc:startedAt,stopped_after_observed_failure:stoppedAfterFailure,elapsed_seconds:measurementElapsed,offered,completed,failed,unsent:unsent+(count-offered),unoffered_after_cancellation:count-offered,max_in_flight:maxPending,p95_ms:Object.fromEntries(Object.entries(distribution).map(([k,v])=>[k,v.p95_ms])),p99_ms:Object.fromEntries(Object.entries(distribution).map(([k,v])=>[k,v.p99_ms])),logical_tiles:counts.map,native_routes:counts.route,logical_actors:actors.size,status:failed||unsent||writer.failures||offered!==count?'failed':'passed',error_kind:writer.failures?'evidence_writer_failed':failed||unsent?'offered_work_failed':'none',diagnostics:diagnostics(),first_failure:firstFailure,capacity_rated:false,production_ready:false};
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
 }catch{
  console.error(JSON.stringify({operation:'public_load',stage,run_id:typeof c?.runId==='string'&&/^[a-zA-Z0-9.-]{1,80}$/.test(c.runId)?c.runId:null,duration_seconds:(performance.now()-started)/1000,error_kind:streamFailed?'evidence_writer_failed':stage==='configuration'?'configuration_unavailable':'workload_or_evidence_unavailable'}));process.exitCode=2;
 }finally{stream?.destroy();}
}
