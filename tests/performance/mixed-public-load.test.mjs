import {test} from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import {createHash} from 'node:crypto';
import {setTimeout as delay} from 'node:timers/promises';
import {mixedLoad,PROFILES} from '../../scripts/performance/mixed-public-load.mjs';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';

const body=Buffer.from('owned canonical immutable tile'),hash=createHash('sha256').update(body).digest('hex'),release='a'.repeat(64),base=`/api/v1/release/v1/sets/${release}/`;
// P13-T011's frozen shape: 29 tiles with their captured hashes, one route equal to its readiness answer.
const p13Cases=tilePrefix=>({map:Array.from({length:29},(_,i)=>({endpoint:'map',method:'GET',path:tilePrefix+`${i}/0.mvt`,check:{type:'sha256',sha256:hash},xyz:[14,i,0]})),
 route:[{endpoint:'route',method:'POST',path:base+'graph/directions',body:{profile:'car'},check:{type:'route_equal',expected:{routes:[{legs:[{coordinates:[[77,12],[77.1,12]]}]}]}}}]});

test('actual CLI configuration failure emits a safe correlated diagnostic without raw paths',async()=>{
 let failure;
 try{await promisify(execFile)(process.execPath,[fileURLToPath(new URL('../../scripts/performance/mixed-public-load.mjs',import.meta.url)),'/PRIVATE-missing-config','/PRIVATE-output','/PRIVATE-rows','/PRIVATE-progress']);}
 catch(error){failure=error;}
 assert.equal(failure?.code,2);assert.equal(failure.stdout,'');
 const row=JSON.parse(failure.stderr.trim());assert.equal(row.operation,'public_load');assert.equal(row.stage,'configuration');assert.equal(row.error_kind,'configuration_unavailable');assert.equal(row.run_id,null);assert.ok(row.duration_seconds>=0);assert.ok(!/PRIVATE|ENOENT|Error:/.test(failure.stderr));assert.deepEqual(Object.keys(row).sort(),['duration_seconds','error_kind','operation','run_id','stage']);
});
async function fixture(action){
 const received=[];const server=http.createServer(async(req,res)=>{received.push({path:req.url,method:req.method,cookie:req.headers.cookie,authorization:req.headers.authorization});await action(req,res);});server.listen(0,'127.0.0.1');await new Promise(resolve=>server.once('listening',resolve));
 const config={profile:'p13-t011',origin:`http://127.0.0.1:${server.address().port}`,stage:'owned-test',runId:'owned-test',seconds:1,rps:205,actors:25,maxInFlight:64,timeoutMs:2000,maxLagMs:250,cycle:['route',...Array(40).fill('map')],cases:p13Cases(base+'tiles/'),release};
 return {config,received,close:async()=>{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}};
}
function answer(req,res,{corrupt=false}={}){res.setHeader('X-Maps-Release',release);res.setHeader('X-Request-ID','PRIVATE-untrusted-response-id');if(req.method==='POST'){res.end(JSON.stringify({routes:[{computed_at_utc:new Date().toISOString(),legs:[{coordinates:[[77,12],[77.1,12]]}]}],save_selection:'owned-random-selection'}));}else res.end(corrupt?'incorrect tile':body);}

test('mixed public offers verify actual tile hashes routes all actors and credential omission',async()=>{
 const f=await fixture((req,res)=>answer(req,res));const rows=[];
 try{const r=await mixedLoad(f.config,{onRow:async row=>rows.push(row)});assert.equal(r.status,'passed');assert.equal(r.offered,205);assert.equal(r.completed,205);assert.equal(r.unsent,0);assert.equal(r.logical_tiles,200);assert.equal(r.native_routes,5);assert.equal(r.logical_actors,25);assert.ok(r.elapsed_seconds>=1);assert.equal(f.received.length,205);assert.ok(rows.every(r=>r.correct&&r.body_sha256&&r.offered_elapsed_ms>=r.elapsed_ms));assert.deepEqual([...new Set(f.received.filter(r=>r.method==='GET').map(r=>r.path))].sort(),f.config.cases.map.map(t=>t.path).sort());assert.ok(f.received.every(r=>r.cookie===undefined&&r.authorization===undefined));
 assert.equal(r.first_failure,null);assert.ok(Number.isFinite(Date.parse(r.started_at_utc)));assert.equal(r.diagnostics.writer.rows,205);assert.equal(r.diagnostics.writer.failures,0);assert.ok(r.diagnostics.event_loop.samples>0&&r.diagnostics.event_loop.max_ms>=0&&r.diagnostics.event_loop.utilization>=0&&r.diagnostics.event_loop.utilization<=1);assert.ok(r.diagnostics.cpu_user_us>0&&r.diagnostics.cpu_system_us>=0);assert.ok(rows.every(row=>row.request_id===null&&row.headers_ms>=0&&row.body_ms>=0&&row.verification_ms>=0&&row.headers_ms+row.body_ms+row.verification_ms<=row.elapsed_ms));
 assert.ok(!JSON.stringify(r.diagnostics).includes('PRIVATE'));}
 finally{await f.close();}
});

test('mixed public keeps HTTP200 corruption and bounded unsent work as failures',async()=>{
 const f=await fixture(async(req,res)=>{await delay(700);answer(req,res,{corrupt:true});});const rows=[];
 try{const r=await mixedLoad(f.config,{durationMs:500,onRow:async row=>rows.push(row)});assert.equal(r.status,'failed');assert.equal(r.offered,103);assert.equal(rows.length,103);assert.equal(r.completed+r.unsent,103);assert.ok(r.unsent>0);assert.equal(r.max_in_flight,64);assert.equal(f.received.length,r.completed);assert.ok(rows.some(r=>r.status===200&&!r.correct&&r.error_kind==='response_contract'));assert.ok(rows.filter(r=>r.unsent).every(r=>r.elapsed_ms===undefined&&r.status===undefined&&r.error_kind==='unsent_capacity'));assert.equal(r.capacity_rated,false);}
 finally{await f.close();}
 const fast=await fixture((req,res)=>answer(req,res,{corrupt:true}));const stoppedRows=[];
 try{fast.config.stopOnFailure=true;const r=await mixedLoad(fast.config,{onRow:async row=>stoppedRows.push(row)});assert.equal(r.status,'failed');assert.equal(r.stopped_after_observed_failure,true);assert.ok(r.offered<205);assert.ok(r.unoffered_after_cancellation>0);assert.equal(r.completed+r.unsent,205);assert.equal(stoppedRows.length,r.offered);assert.ok(stoppedRows.some(row=>row.status===200&&!row.correct&&row.error_kind==='response_contract'));assert.ok(r.max_in_flight<=64);assert.equal(r.capacity_rated,false);assert.equal(r.first_failure.error_kind,'response_contract');assert.equal(r.first_failure.request_id,null);assert.ok(stoppedRows.some(row=>row.sequence===r.first_failure.sequence&&row.error_kind==='response_contract'));assert.ok(!/PRIVATE|coordinates|http:|save_selection/.test(JSON.stringify(r.first_failure)));}
 finally{await fast.close();}
});

// Distinct fault diagnosis: stalled recorder/event loop and failed evidence
// output must stay distinguishable from HTTP errors. No live product involved.
test('diagnostics retain first scheduling stall and refuse failed evidence writers safely',async()=>{
 const f=await fixture((req,res)=>answer(req,res));let stalled=false;
 try{f.config.stopOnFailure=true;const r=await mixedLoad(f.config,{onRow:async()=>{if(!stalled){stalled=true;await delay(30);const until=performance.now()+350;while(performance.now()<until){/* owned event-loop stall */}}}});assert.equal(r.status,'failed');assert.equal(r.first_failure.error_kind,'unsent_generator_late');assert.ok(r.first_failure.dispatch_lag_ms>250);assert.ok(r.diagnostics.event_loop.max_ms>=250);assert.ok(r.diagnostics.writer.max_ms>=350);assert.ok(r.diagnostics.cpu_user_us+r.diagnostics.cpu_system_us>100000);assert.equal(r.completed+r.unsent,205);assert.equal(r.capacity_rated,false);}
 finally{await f.close();}
 const bad=await fixture((req,res)=>answer(req,res));
 try{const r=await mixedLoad(bad.config,{onRow:async()=>{throw Error('PRIVATE-disk-path-and-credential');}});assert.equal(r.status,'failed');assert.equal(r.error_kind,'evidence_writer_failed');assert.equal(r.first_failure.error_kind,'evidence_writer_failed');assert.ok(r.diagnostics.writer.failures>0);assert.ok(r.unoffered_after_cancellation>0);assert.equal(r.completed+r.unsent,205);assert.ok(!/PRIVATE|http:|coordinates/.test(JSON.stringify(r.first_failure)));}
 finally{await bad.close();}
});

// Distinct measurement contract: a bounded generator must allow requests to use
// their existing deadline. This does not enforce or relax any endpoint SLO.
test('deadline-sized generator retains sub-deadline stalls without invented unsent work',async()=>{
 const f=await fixture(async(req,res)=>{const until=performance.now()+400;while(performance.now()<until)await delay(Math.ceil(until-performance.now()));answer(req,res);});const rows=[];
 try{f.config.maxInFlight=512;const r=await mixedLoad(f.config,{onRow:async row=>rows.push(row)});assert.equal(r.status,'passed');assert.equal(r.offered,205);assert.equal(r.completed,205);assert.equal(r.unsent,0);assert.equal(r.failed,0);assert.ok(r.max_in_flight>64&&r.max_in_flight<=512);assert.ok(rows.every(row=>row.correct&&row.elapsed_ms>=400&&row.elapsed_ms<2000));assert.equal(f.received.length,205);}
 finally{await f.close();}
});

// Distinct transport: Oracle staging is reached over HTTPS on loopback with the public host name, trusting exactly the
// installed origin certificate. Tiles carry the asset service's own release header.
async function staging(t,{certificateFor='maps.example.test'}={}){
 // A pause of the host is not what these tests judge: the offers it held back are still sent (the stall test above keeps 250 ms).
 const profile=PROFILES['p13-t011'],live=profile.maxLagMs;profile.maxLagMs=5000;t.after(()=>{profile.maxLagMs=live;});
 const {mkdtemp,readFile}=await import('node:fs/promises'),os=await import('node:os'),path=await import('node:path'),https=await import('node:https');
 const dir=await mkdtemp(path.join(os.tmpdir(),'maps-load-tls-'));
 await promisify(execFile)('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN='+certificateFor,'-addext','subjectAltName=DNS:'+certificateFor,'-keyout',path.join(dir,'key.pem'),'-out',path.join(dir,'cert.pem')]);
 const cert=await readFile(path.join(dir,'cert.pem'),'utf8'),key=await readFile(path.join(dir,'key.pem'),'utf8'),seen=[];
 const tileRelease='b'.repeat(64),server=https.createServer({cert,key},(req,res)=>{seen.push({host:req.headers.host,sni:req.socket.servername,path:req.url});
  if(req.method==='POST'){res.setHeader('X-Maps-Release',release);res.end(JSON.stringify({routes:[{computed_at_utc:'x',legs:[{coordinates:[[77,12],[77.1,12]]}]}]}));}
  else{res.setHeader('X-Maps-Release',tileRelease);res.end(body);}});
 server.listen(0,'127.0.0.1');await new Promise(resolve=>server.once('listening',resolve));
 t.after(async()=>{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));});
 const pub=`/public/${'c'.repeat(64)}/tiles/`;
 const config={profile:'p13-t011',origin:'https://maps.example.test/',connect:{address:'127.0.0.1',port:server.address().port,ca:cert},tileRelease,stage:'owned-test',runId:'owned-test',seconds:1,rps:205,actors:25,maxInFlight:512,timeoutMs:2000,maxLagMs:5000,cycle:['route',...Array(40).fill('map')],cases:p13Cases(pub+'14/'),release};
 return {config,seen};
}
test('staging mode reaches HTTPS loopback with the public name and checks each kind of release header',async t=>{
 const f=await staging(t);
 const r=await mixedLoad(f.config,{});
 assert.equal(r.status,'passed');assert.equal(r.completed,205);assert.equal(r.native_routes,5);
 assert.ok(f.seen.every(s=>s.host==='maps.example.test'&&s.sni==='maps.example.test'));
 assert.ok(f.seen.some(s=>s.path.startsWith('/public/')));
 // A container network service name (as Caddy's is on the stack network) is accepted and still checks the host name.
 const named=await mixedLoad({...f.config,connect:{...f.config.connect,address:'localhost'}},{durationMs:200});
 assert.equal(named.status,'passed');assert.ok(named.completed>0);
 // Five shards from one start instant offer exactly the single generator's schedule: the same offers at the same times with
 // the same kind, tile and actor, so routes stay 200 ms apart across shards instead of at each shard's own random phase.
 const single=[];await mixedLoad(f.config,{onRow:r=>single.push(r)});
 const at=Date.now()+400,rows=[];
 const shards=await Promise.all([0,1,2,3,4].map(index=>mixedLoad({...f.config,shard:{index,count:5,startAtEpochMs:at}},{onRow:r=>rows.push(r)})));
 assert.ok(shards.every(s=>s.status==='passed'&&s.completed===41&&s.native_routes===1&&s.logical_actors===5));
 const key=r=>JSON.stringify([r.scheduled_ms,r.kind,r.tile_xyz??null,r.logical_actor]);
 assert.deepEqual(rows.map(key).sort(),single.map(key).sort());
 assert.deepEqual(rows.filter(r=>r.kind==='route').map(r=>Math.round(r.scheduled_ms)).sort((a,b)=>a-b),[0,200,400,600,800]);
 assert.equal(new Set(shards.map(s=>s.started_at_utc.slice(0,19))).size,1,'every shard starts at the shared instant');
 for(const bad of [{shard:{index:5,count:5,startAtEpochMs:at}},{shard:{index:0,count:2,startAtEpochMs:at}},{rps:41,shard:{index:0,count:5,startAtEpochMs:at}},{actors:5,shard:{index:0,count:5,startAtEpochMs:at}},{shard:{index:0,count:5}}])
  await assert.rejects(mixedLoad({...f.config,...bad},{durationMs:200}),/invalid/);
 await assert.rejects(mixedLoad({...f.config,origin:'http://127.0.0.1:1/',connect:undefined,shard:{index:0,count:5,startAtEpochMs:at}},{durationMs:200}),/invalid_shard/);
 await assert.rejects(mixedLoad({...f.config,shard:{index:0,count:5,startAtEpochMs:Date.now()-1}},{durationMs:200}),/shard_start_missed/);
 const wrong=await mixedLoad({...f.config,tileRelease:'d'.repeat(64)},{durationMs:200});
 assert.equal(wrong.status,'failed');
});
test('staging mode refuses a certificate for another name and invalid staging configuration',async t=>{
 const f=await staging(t,{certificateFor:'other.example.test'});
 const r=await mixedLoad(f.config,{durationMs:200});
 assert.equal(r.status,'failed');assert.equal(r.first_failure.error_kind,'transport_or_response_limit');
 for(const bad of [{connect:undefined},{connect:{...f.config.connect,address:'10.0.0.1'}},{connect:{...f.config.connect,address:'proxy.example.com'}},{connect:{...f.config.connect,address:'Proxy'}},{connect:{...f.config.connect,ca:'none'}},{tileRelease:undefined},{origin:'https://maps.example.test:8443/'},{cases:{...f.config.cases,map:f.config.cases.map.map(x=>({...x,path:x.path.replace('/public/','/other/')}))}},{profile:'p14-t005'},{profile:undefined},{cycle:['route',...Array(39).fill('map')]}])
  await assert.rejects(mixedLoad({...f.config,...bad},{durationMs:200}),/invalid/);
});
