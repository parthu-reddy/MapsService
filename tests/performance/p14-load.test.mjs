// P14-T005 profile of the one generator (scripts/performance/mixed-public-load.mjs): every endpoint of the adopted mix is
// sent and judged, against a fake edge that replays answers recorded live from staging
// (tests/performance/fixtures/p14-live-answers.json, written by p14_oracle.py --record-answers). P13-T011's profile is
// covered by mixed-public-load.test.mjs; this file adds only what the declared mix, signed-in users and the browser's
// validators bring: endpoint coverage, wrong-but-plausible answers, session loss and unsent accounting.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import https from 'node:https';
import {createHash,randomUUID,randomBytes} from 'node:crypto';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import os from 'node:os';
import {gzipSync} from 'node:zlib';
import path from 'node:path';
import {mixedLoad,PROFILES,assignment,aclOffsets,ACL,schedule,uncertainAfter,updatable,areaReadOk,drillInstants,volleyOffsets} from '../../scripts/performance/mixed-public-load.mjs';

const recorded=JSON.parse(await readFile(new URL('./fixtures/p14-live-answers.json',import.meta.url),'utf8'));
const sha=b=>createHash('sha256').update(b).digest('hex');
const USERS=[481,482,483,484,485,486],SMOKE_USERS=[481,482,483,484,485,486,487,488,489,490],ORIGIN='https://maps.example.test';
const SIGNED_ENDPOINTS=['area_get','area_list','note_get','area_create','area_update','note_create','relation'];
const tileBody=Buffer.from('owned tile'),tileRelease='b'.repeat(64),pub=`/public/${'c'.repeat(64)}/tiles/`;
// The P14 cycle as the controller builds it (oracle_load.cycle of the workload file's mix); test_p14_oracle.py checks
// that the controller's own cycle has these proportions and that this generator accepts it.
// The live profiles drop an offer dispatched over 250 ms late. These tests run in real time on shared machines, where the
// host itself pauses for longer (foundation-checks run 50298497494), so here an offer is sent however late it is and none
// is refused for being sent together with the ones the pause held back. Lateness has its own test, with a forced stall,
// in mixed-public-load.test.mjs.
const P14=Object.entries(PROFILES).filter(([name])=>name.startsWith('p14-'));
const LIVE_MAX_LAG=P14.map(([name,p])=>[name,p.maxLagMs]),HOST_PAUSE_MS=5000,IN_FLIGHT=512;
for(const [,p] of P14)p.maxLagMs=HOST_PAUSE_MS;
test('every live P14 profile refuses to send an offer more than 250 ms late',()=>{
 assert.deepEqual(LIVE_MAX_LAG.map(([,lag])=>lag),P14.map(()=>250));
});
function cycle(profile='p14-t005'){const mix=PROFILES[profile].mix,n=Object.values(mix).reduce((a,b)=>a+b,0),slots=Array(n).fill(null),others=Object.entries(mix).filter(([k])=>k!=='map').sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
 const step=Math.floor(n/(others.length*Math.max(...others.map(([,v])=>v))));
 others.forEach(([kind,rate],i)=>{for(let j=0;j<rate;j++){let p=(Math.floor(j*n/rate)+i*step)%n;while(slots[p])p=(p+1)%n;slots[p]=kind;}});return slots.map(s=>s??'map');}

// ---- the fake edge: public answers replayed byte for byte, and a small area service shaped by the recorded answers.
// Tiles: gzip when the request accepts it, as the public tile service sends Martin's stored gzip; tileEncoding forces
// an uncompressed reply ('identity'), a reply labelled gzip that is not gzip ('mislabelled'), or the stored gzip with one
// byte changed ('flipped'), compressed at another level ('level'), without Content-Encoding ('bare') or under another
// release ('release').
// Areas and notes belong to the user who made them; another user's id answers 404 NOT_FOUND, as the handlers map
// access.ErrNotFound/ErrDenied (internal/areas/saved_http.go, internal/metadata/http.go). leak answers a foreign read
// or update as if the caller owned it; lose acknowledges the first area update without keeping it; commitThenFail
// keeps the first area update and answers it 503; commitThenStall keeps it and sends its 200 headers but never the body.
function edge(corrupt,refuse=false,busy=0,tile=tileBody,tileEncoding=null,{users=USERS,leak=false,lose=false,commitThenFail=false,commitThenStall=false,busyGets=[]}={}){
 const P=recorded.public,served={},state={areas:new Map(),notes:new Map(),owners:new Map(),signed:0,busy,tileAccept:new Set(),updates:0,areaGets:0,refuseGets:0,refuseTiles:0};
 for(const name of ['postal_code','postal_neighbours','postal_point','route','search_text','search_reverse','search_poi'])served[name]=Buffer.from(JSON.stringify(P[name].body));
 const release=P.postal_code.release;
 const byPath=new Map(Object.entries(P).map(([name,a])=>[a.path,name]));
 function json(res,status,value,headers={}){res.writeHead(status,{'Content-Type':'application/json',...headers});res.end(JSON.stringify(value));}
 function area(id,revision,extra){const t=recorded.signed.areas[revision===1?0:3];const {committed_revision,operation_key,...rest}=t;return {...rest,id,revision,etag:`"area:${id}:${revision}"`,...extra};}
 function handle(req,res,body){
  // answers turn wrong only after all 24 setup requests (the fixed resources) were answered correctly
  const url=req.url,wrong=corrupt&&state.signed>=4*users.length,bad=()=>wrong;
  // refuseTiles: up to n reads of a tile that arrive in a stampede (its 12th and later read within 50 ms: a drill sends
  // 20 at once, a host pause bunches about 6) are refused as the gateway's per-client limit refuses them (P14-T017)
  if(url.startsWith(pub)){const now=performance.now(),seen=(state.tileSeen??=new Map()),recent=(seen.get(url)??[]).filter(t=>now-t<50);recent.push(now);seen.set(url,recent);
   if(state.refuseTiles>0&&recent.length>=12){state.refuseTiles--;return json(res,429,{error:{code:'RATE_LIMITED'}},{'Retry-After':'1'});}}
  if(url.startsWith(pub)){const body=bad()?Buffer.from('another tile'):tile,accept=req.headers['accept-encoding']??'';state.tileAccept.add(accept);
   if(tileEncoding==='identity'||!tileEncoding&&accept!=='gzip'){res.writeHead(200,{'X-Maps-Release':tileRelease});res.end(body);return;}
   const stored=gzipSync(body,tileEncoding==='level'?{level:1}:{});if(tileEncoding==='flipped')stored[stored.length>>1]^=1;
   res.writeHead(200,{'X-Maps-Release':tileEncoding==='release'?'d'.repeat(64):tileRelease,...(tileEncoding==='bare'?{}:{'Content-Encoding':'gzip'})});
   res.end(tileEncoding==='mislabelled'?body:stored);return;}
  const name=byPath.get(url);
  if(name){
   let raw=served[name];
   if(bad()){const v=structuredClone(P[name].body);
    if(name==='postal_code')v.offices=[...v.offices,{...(v.offices[0]??{}),name:'Moved office'}];          // still a valid identity, not the captured one
    if(name==='postal_neighbours')v.total_count+=1;
    if(name==='postal_point')v.matches=[{...v.matches[0],postal_code:'110001'}];                             // a valid point answer for another PIN
    if(name==='route'){const r=v.routes[0],l=r.legs[0];r.distance_m+=25;l.distance_m+=25;l.maneuvers[0].distance_m+=25;} // a consistent route, 25 m longer than the captured one
    if(name==='search_text')v.features=v.features.slice(1);                                                   // the expected place is missing
    if(name==='search_reverse')v.release={...v.release,production_admitted:true};
    if(name==='search_poi')v.features=v.features.filter(f=>f.id!=='osm:way:38750705');
    raw=Buffer.from(JSON.stringify(v));}
   res.writeHead(200,{'Content-Type':'application/json','X-Maps-Release':release});res.end(raw);return;
  }
  // signed-in: the session cookie and, for writes, the exact Origin and the session CSRF.
  const cookie=req.headers.cookie??'',user=users.find(u=>cookie===`__Host-maps-load=c${u}`);
  if(!user)return json(res,401,{error:{code:'SIGN_IN_REQUIRED'}});
  if(req.method!=='GET'&&(req.headers.origin!==ORIGIN||req.headers['x-csrf-token']!==`csrf${user}`.padEnd(43,'X')))return json(res,403,{error:{code:'FORBIDDEN'}});
  if(refuse&&url==='/api/v1/areas'&&req.method==='POST')return json(res,503,{error:{code:'AREA_STORE_UNAVAILABLE'}});
  // the saved-area handler's two admission slots, full: 429 AREA_BUSY with Retry-After (internal/areas/saved_http.go)
  if(state.busy>0&&url==='/api/v1/areas'&&req.method==='POST'){state.busy--;return json(res,429,{error:{code:'AREA_BUSY'}},{'Retry-After':'1'});}
  // busyGets: the listed GETs of one area (counted from 0, any caller) find both slots full
  if(req.method==='GET'&&url.startsWith('/api/v1/areas/')&&busyGets.includes(state.areaGets++))return json(res,429,{error:{code:'AREA_BUSY'}},{'Retry-After':'1'});
  // refuseGets: the next n GETs of any area find both slots full (P14-T017's stampede, set while the test runs)
  if(req.method==='GET'&&url.startsWith('/api/v1/areas/')&&state.refuseGets>0){state.refuseGets--;return json(res,429,{error:{code:'AREA_BUSY'}},{'Retry-After':'1'});}
  state.signed++;
  const b=body.length?JSON.parse(body):null;
  const foreign=id=>!leak&&state.owners.has(id)&&state.owners.get(id)!==user;
  if(url==='/api/v1/areas'&&req.method==='POST'){const id=randomUUID();state.areas.set(id,1);state.owners.set(id,user);const v=area(id,1,{committed_revision:bad()?2:1,operation_key:req.headers['idempotency-key']});return json(res,200,v,{ETag:v.etag});}
  if(url==='/api/v1/areas')return json(res,200,{items:bad()?[]:[...state.areas].slice(0,20).map(([id,revision])=>({id,revision}))});
  if(url.startsWith('/api/v1/areas/')){const id=url.slice(14),revision=state.areas.get(id);
   if(foreign(id))return json(res,404,{error:{code:'NOT_FOUND'}});
   if(req.method==='PUT'){if(req.headers['if-match']!==`"area:${id}:${revision}"`)return json(res,412,{error:{code:'PRECONDITION_FAILED'}});
    const first=state.updates++===0;
    if(!(lose&&first))state.areas.set(id,revision+1);
    if(commitThenFail&&first)return json(res,503,{error:{code:'AREA_UNAVAILABLE'}});
    if(commitThenStall&&first){res.writeHead(200,{'Content-Type':'application/json'});res.write('{');return;}const v=area(id,revision+1,{committed_revision:bad()?revision:revision+1,operation_key:req.headers['idempotency-key']});return json(res,200,v,{ETag:v.etag});}
   const shown=bad()?revision+1:revision,v=area(id,shown);return json(res,200,v,{ETag:v.etag});}
  if(url==='/api/v1/metadata/records'){const id=randomUUID();state.notes.set(id,b);state.owners.set(id,user);return json(res,200,{event_id:randomUUID(),resource_id:id,revision:bad()?2:1,epoch:1},{ETag:`"metadata:${id}:${bad()?2:1}"`});}
  if(url.startsWith('/api/v1/metadata/records/')){const id=url.slice(25),note=state.notes.get(id),t=recorded.signed.metadata[0];
   if(foreign(id))return json(res,404,{error:{code:'NOT_FOUND'}});
   const document=JSON.stringify({...JSON.parse(t.document_json),subject_id:note.subject_id,subject_revision:bad()?'2':note.subject_revision});
   return json(res,200,{...t,id,etag:`"metadata:${id}:1"`,document_json:document,document_sha256:sha(document)});}
  if(url==='/api/v1/spatial/relations'){const t=recorded.signed.relations[0].value,candidate=b.private_selection.candidates[0].id;
   return json(res,200,{...t,results:[{...t.results[0],id:candidate,...(bad()?{relation:'POINT_CONTACT',shared_border_m:0}:{})}]});}
  json(res,404,{error:{code:'NOT_FOUND'}});
 }
 return {handle,state,served};
}
async function fixture(t,{corrupt=false,refuse=false,busy=0,tile=tileBody,tileEncoding=null,smoke=null,receipts=null}={}){
 const dir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-load-'));
 await promisify(execFile)('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=maps.example.test','-addext','subjectAltName=DNS:maps.example.test','-keyout',path.join(dir,'key.pem'),'-out',path.join(dir,'cert.pem')]);
 const cert=await readFile(path.join(dir,'cert.pem'),'utf8'),key=await readFile(path.join(dir,'key.pem'),'utf8'),fake=edge(corrupt,refuse,busy,tile,tileEncoding,smoke?{users:SMOKE_USERS,...smoke}:{});
 const server=https.createServer({cert,key},(req,res)=>{const chunks=[];req.on('data',c=>chunks.push(c));req.on('end',()=>(receipts??((h,...a)=>h(...a)))(fake.handle,req,res,Buffer.concat(chunks).toString()));});
 server.listen(0,'127.0.0.1');await new Promise(resolve=>server.once('listening',resolve));
 t.after(async()=>{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));});
 const sessionsFile=path.join(dir,'sessions.json');
 await writeFile(sessionsFile,JSON.stringify(Object.fromEntries(SMOKE_USERS.map(u=>[String(u),{user:u,cookies:{'__Host-maps-load':`c${u}`},csrf:`csrf${u}`.padEnd(43,'X'),subject:'s',expires_at:0}]))));
 const P=recorded.public,point=P.postal_point.body.matches[0].postal_code;
 const cases={map:[0,1,2].map(i=>({endpoint:'map',method:'GET',path:pub+`14/${i}/0.mvt`,xyz:[14,i,0],check:{type:'stored_sha256',sha256:sha(gzipSync(tile))}})),
  postal:[{endpoint:'postal_code',method:'GET',path:P.postal_code.path,check:{type:'postal_code',code:'560016',sha256:sha(fake.served.postal_code)}},
          {endpoint:'postal_neighbours',method:'GET',path:P.postal_neighbours.path,check:{type:'postal_page',target:P.postal_code.body}},
          {endpoint:'postal_point',method:'GET',path:P.postal_point.path,check:{type:'postal_point',pin:point}}],
  route:[{endpoint:'route_short',method:'POST',path:P.route.path,body:P.route.request,check:{type:'directions',distance_m:P.route.body.routes[0].distance_m}}],
  search:[{endpoint:'search_text',method:'GET',path:P.search_text.path,check:{type:'search',expect_id:P.search_text.body.features[0].id}},
          {endpoint:'search_reverse',method:'GET',path:P.search_reverse.path,check:{type:'search',expect_id:null}},
          {endpoint:'search_poi',method:'GET',path:P.search_poi.path,check:{type:'search',expect_id:'osm:way:38750705'}}]};
 const config={profile:'p14-t005',origin:ORIGIN+'/',connect:{address:'127.0.0.1',port:server.address().port,ca:cert},stage:'owned-test',runId:'owned-test',seconds:1,
  rps:220,actors:25,maxInFlight:IN_FLIGHT,timeoutMs:5000,maxLagMs:HOST_PAUSE_MS,cycle:cycle(),cases,release:P.postal_code.release,tileRelease,users:USERS,sessionsFile};
 if(smoke){
  // P14-T004: shard 0 alone, its nine peers published as the other shards' setup would publish them (E7)
  const aclDir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-acl-'));
  for(let i=1;i<10;i++){const user=SMOKE_USERS[i],area=randomUUID(),note=randomUUID();fake.state.areas.set(area,1);fake.state.owners.set(area,user);
   fake.state.notes.set(note,{subject_id:area,subject_revision:'1'});fake.state.owners.set(note,user);
   await writeFile(path.join(aclDir,`acl-${i}.json`),JSON.stringify({user,index:i,area:{id:area,etag:`"area:${area}:1"`},note}));}
  const {search,...rest}=cases;
  Object.assign(config,{profile:'p14-t004',rps:500,maxInFlight:IN_FLIGHT,cycle:cycle('p14-t004'),cases:rest,users:SMOKE_USERS,aclDir,stage:'owned-test',
   shard:{index:0,count:10,startAtEpochMs:Date.now()+2500}});
 }
 return {config,fake,sessionsFile};
}
// Writes are 1/s over six users with three write operations each, so every signed-in endpoint is first exercised in the
// 13th second (note_create for user 481); 14 s covers each endpoint at least once.
const ALL_MS=14000;

test('every endpoint of the adopted mix is sent and every recorded live answer is accepted',async t=>{
 const f=await fixture(t),rows=[];
 const r=await mixedLoad(f.config,{durationMs:ALL_MS,onRow:async row=>rows.push(row)});
 assert.equal(r.status,'passed',JSON.stringify(r.first_failure));
 assert.equal(r.offered,220*ALL_MS/1000);assert.equal(r.completed,r.offered);assert.equal(r.unsent,0);
 assert.deepEqual(Object.keys(r.endpoints).sort(),['map','postal_code','postal_neighbours','postal_point','route_short','search_poi','search_reverse','search_text',...SIGNED_ENDPOINTS].sort());
 for(const [name,e] of Object.entries(r.endpoints)){
  assert.ok(e.offered>0&&e.correct===e.offered&&e.classes['2xx']===e.offered,name);
  assert.ok([e.p50_ms,e.p95_ms,e.p99_ms,e.max_ms].every(Number.isFinite)&&e.p50_ms<=e.p95_ms&&e.p95_ms<=e.p99_ms&&e.p99_ms<=e.max_ms,name);
 }
 assert.deepEqual(r.kinds,{map:200*14,postal:6*14,route:5*14,search:4*14,area_read:3*14,write:14,relation:14});
 assert.equal(r.setup.length,4*USERS.length);assert.ok(r.setup.every(s=>s.correct));
 assert.equal(r.logical_actors,25);
 // each signed-in offer ran as the user the schedule names, and no public offer carried a credential
 assert.ok(rows.filter(row=>['area_read','write','relation'].includes(row.kind)).every(row=>USERS.includes(row.user)));
 assert.ok(rows.filter(row=>!['area_read','write','relation'].includes(row.kind)).every(row=>row.user===undefined));
});

test('a wrong but plausible answer fails its own endpoint, for every endpoint',async t=>{
 const f=await fixture(t,{corrupt:true});
 const r=await mixedLoad(f.config,{durationMs:ALL_MS});
 assert.equal(r.status,'failed');
 assert.equal(r.setup.length,4*USERS.length,'setup ran before the answers turned wrong');
 for(const [name,e] of Object.entries(r.endpoints)){
  assert.ok(e.offered>0,name);
  assert.equal(e.correct,0,`${name}: a wrong answer was counted as correct`);
  assert.equal(e.failed,e.completed,name);
 }
 assert.equal(Object.keys(r.endpoints).length,15);
});

test('a refused setup request names its endpoint, user, status and refusal code, and nothing secret',async t=>{
 const f=await fixture(t,{refuse:true});
 const error=await mixedLoad(f.config,{durationMs:1000}).then(()=>null,e=>e);
 assert.equal(error?.message,'setup_failed');
 assert.deepEqual(error.setup,{endpoint:'area_create',user:481,status:503,refusal_code:'AREA_STORE_UNAVAILABLE',error_kind:'response_contract',request_id:null});
 assert.doesNotMatch(JSON.stringify(error.setup),/csrf|__Host|cookie/i);
});

test('setup waits out AREA_BUSY as Retry-After says and reports each refused attempt; a tile over 2 MiB is still read whole',async t=>{
 // run 20261214T061432Z: six shards' setup creates met the two admission slots, and the largest z13 tiles passed 2 MiB
 const big=randomBytes(2**21+2**16),f=await fixture(t,{busy:3,tile:big});
 f.config.shard={index:0,count:6,startAtEpochMs:Date.now()+9000};
 const r=await mixedLoad(f.config,{durationMs:1000});
 assert.equal(r.setup_retries.length,3);
 assert.ok(r.setup_retries.every(x=>x.status===429&&x.refusal_code==='AREA_BUSY'&&x.retry_after_s===1&&x.endpoint==='area_create'));
 assert.ok(r.setup.length>0&&r.setup.every(x=>x.correct),'setup finished after waiting');
 assert.ok(r.endpoints.map.correct>0&&r.endpoints.map.correct===r.endpoints.map.offered,'tiles over 2 MiB accepted');
});

test('tiles are read in gzip as a browser reads them, correct only as the captured stored bytes',async t=>{
 // D23: the generator sent no Accept-Encoding, so every tile crossed TLS decoded (about 3x the bytes) and the tile
 // service decoded Martin's stored gzip just for it. A compressible tile shows the two byte counts apart.
 const tile=Buffer.alloc(200000,3),f=await fixture(t,{tile}),rows=[];
 const r=await mixedLoad(f.config,{durationMs:1000,onRow:async row=>rows.push(row)});
 const maps=rows.filter(row=>row.endpoint==='map');
 assert.ok(maps.length>0&&maps.every(row=>row.correct&&row.body_sha256===sha(gzipSync(tile))&&row.bytes===gzipSync(tile).length&&row.bytes<tile.length&&!('decoded_bytes' in row)),'the captured bytes, and no decoded size');
 assert.deepEqual([...f.fake.state.tileAccept],['gzip']);
 assert.equal(r.endpoints.map.correct,r.endpoints.map.offered);
 assert.notDeepEqual(gzipSync(tile,{level:1}),gzipSync(tile),'the other level gives other bytes');
 for(const tileEncoding of ['identity','mislabelled','flipped','level','bare','release']){
  const g=await fixture(t,{tile,tileEncoding}),out=await mixedLoad(g.config,{durationMs:1000});
  assert.ok(out.endpoints.map.offered>0&&out.endpoints.map.correct===0,tileEncoding+' tile counted as correct');
 }
});

test('lost sessions and cancelled offers are reported as unsent, never dropped',async t=>{
 const f=await fixture(t),rows=[],abort=new AbortController();
 setTimeout(()=>writeFile(f.sessionsFile,'{}'),1500);setTimeout(()=>abort.abort(),3000);
 const r=await mixedLoad(f.config,{durationMs:6000,signal:abort.signal,onRow:async row=>rows.push(row)});
 assert.equal(r.status,'failed');
 assert.ok(r.unsent_by_reason.unsent_no_session>0,'signed-in offers without a session');
 assert.ok(r.unsent_by_reason.unoffered_after_cancellation>0,'offers never sent after the stop');
 assert.equal(r.unsent,Object.values(r.unsent_by_reason).reduce((a,b)=>a+b,0));
 assert.equal(r.scheduled,220*6);
 assert.equal(r.offered+r.unoffered_after_cancellation,r.scheduled);
 assert.equal(rows.filter(row=>row.unsent).length,r.unsent_by_reason.unsent_no_session);
 assert.ok(rows.filter(row=>row.unsent).every(row=>row.status===undefined&&row.status_class==='unsent'&&['area_read','write','relation'].includes(row.kind)));
});

test('the P14 profile refuses a configuration that changes the mix, the users or a check',async t=>{
 const f=await fixture(t),c=f.config,drop=k=>c.cycle.map(x=>x===k?'map':x);
 for(const [label,bad] of [['dropped endpoint',{cycle:drop('relation')}],['dropped public endpoint',{cycle:drop('search')}],['rate',{rps:200}],['actors',{actors:24}],
   ['users',{users:USERS.slice(1)}],['duplicate user',{users:[481,481,483,484,485,486]}],['sessions path',{sessionsFile:'sessions.json'}],['timeout',{timeoutMs:2000}],
   ['route without its distance',{cases:{...c.cases,route:[{...c.cases.route[0],check:{type:'directions'}}]}}],
   ['postal identity without its capture',{cases:{...c.cases,postal:[{...c.cases.postal[0],check:{type:'postal_code',code:'560016'}}]}}],
   ['equality check instead of the browser validator',{cases:{...c.cases,route:[{...c.cases.route[0],check:{type:'route_equal',expected:{}}}]}}],
   ['missing search cases',{cases:{...c.cases,search:[]}}],['tiles read uncompressed',{cases:{...c.cases,map:c.cases.map.map(x=>({...x,check:{...x.check,type:'sha256'}}))}}],
   ['gzip check off the tile',{cases:{...c.cases,postal:[{...c.cases.postal[0],check:{type:'stored_sha256',sha256:'c'.repeat(64)}}]}}],['P13 profile with users',{profile:'p13-t011'}],['shard count',{shard:{index:0,count:5,startAtEpochMs:Date.now()+1000}}]])
  await assert.rejects(mixedLoad({...c,...bad},{durationMs:200}),/invalid/,label);
});

test('at the rated length the six shards partition the single schedule, and each user stays with its shard',()=>{
 const p=PROFILES['p14-t005'],cyc=cycle(),count=220*(1800+60),assign=assignment(cyc,USERS,p.shards);
 const perShard=Array(p.shards).fill(0),writes=new Map();
 for(let g=0;g<count;g++){const a=assign(g);perShard[a.shard]++;
  if(a.user!==undefined){assert.equal(a.shard,USERS.indexOf(a.user)%p.shards);if(a.kind!=='area_read')writes.set(a.user,(writes.get(a.user)??0)+1);}}
 assert.equal(perShard.reduce((a,b)=>a+b,0),count);
 assert.ok(perShard.every(n=>n/1860<100),'each shard inside the gateway per-client budget');
 assert.deepEqual([...writes.keys()].sort(),USERS);
 assert.ok([...writes.values()].every(n=>n/31<=40),'writes plus relations per user per minute (D4)');
});

// ---- P14-T004: the source smoke's profile (execution/maps-priority/p14-t004-oracle, E2-E9)
test('P14-T004: a shard sends its share of the 500-rps mix with case ids, its ACL probes get the expected refusals, and every acknowledged write reads back',async t=>{
 // shard 0 for 21 s: user 481's writes come every 2 s (create, update, note in turn) and its four probe kinds at 2, 8, 14 and 20 s
 const f=await fixture(t,{smoke:{}}),rows=[],durationMs=21000;
 const r=await mixedLoad(f.config,{durationMs,onRow:async row=>rows.push(row)});
 const assign=assignment(f.config.cycle,SMOKE_USERS,10),mine={};
 for(let g=0;g<500*21;g++){const a=assign(g);if(a.shard===0)mine[a.kind]=(mine[a.kind]??0)+1;}
 assert.deepEqual(r.kinds,mine);assert.equal(r.unsent,0);assert.equal(r.failed,0,JSON.stringify(r.first_failure));
 assert.deepEqual(Object.keys(r.endpoints).sort(),['area_create','area_update','map','note_create','postal_code','postal_neighbours','postal_point','route_short']);
 for(const row of rows.filter(x=>x.kind!=='write'))assert.equal(row.case,assign(row.offer).k%f.config.cases[row.kind].length,'each public row names its case');
 assert.ok(rows.filter(x=>x.kind==='write').every(x=>x.user===481&&x.case===undefined));
 assert.deepEqual(r.acl.rows.map(x=>[x.probe,x.status,x.refusal_code,x.correct]),
  [['acl_area_get_foreign',404,'NOT_FOUND',true],['acl_note_get_foreign',404,'NOT_FOUND',true],['acl_area_put_foreign',404,'NOT_FOUND',true],['acl_area_get_anonymous',401,'SIGN_IN_REQUIRED',true]]);
 assert.deepEqual(r.acl.rows.map(x=>x.scheduled_ms),aclOffsets(0,durationMs,'p14-t004'));
 assert.deepEqual(r.acl.rows.map(x=>x.peer),[482,483,484,null],'peer of probe j is user (index + 1 + j mod 9) mod 10, never itself');
 const peerA=JSON.parse(await readFile(path.join(f.config.aclDir,'acl-3.json'),'utf8')).area.id;
 assert.equal(f.fake.state.areas.get(peerA),1,'the foreign update changed nothing');
 const own=JSON.parse(await readFile(path.join(f.config.aclDir,'acl-0.json'),'utf8'));
 assert.equal(f.fake.state.owners.get(own.area.id),481,'the shard published its own area A');
 const b=r.readback,created=r.endpoints.area_create.correct,notes=r.endpoints.note_create.correct;
 assert.equal(b.complete,true);assert.equal(b.lost,0);assert.equal(b.uncertain,0);assert.equal(b.unacknowledged_creates,0);
 assert.equal(b.rows.length,3+created+1+notes,'areas a, b, the first pool area and each acknowledged create; the setup note and each acknowledged note');
 assert.ok(b.rows.every(x=>x.correct&&x.status===200));
 assert.ok(r.endpoints.area_update.correct>0&&b.rows.some(x=>x.slot==='pool'&&x.revision>1),'an updated area reads back at its new revision');
});

test('P14-T004: a foreign resource answered 200 is an ACL breach',async t=>{
 const f=await fixture(t,{smoke:{leak:true}});
 const r=await mixedLoad(f.config,{durationMs:3000});
 assert.deepEqual(r.acl.rows.map(x=>[x.probe,x.status,x.correct,x.error_kind]),[['acl_area_get_foreign',200,false,'acl_breach']]);
});

test('P14-T004: read-back finds a lost acknowledged update and accepts an unanswered one that committed',async t=>{
 // user 481's second write (about 2 s in) is the first area update
 const lost=await mixedLoad((await fixture(t,{smoke:{lose:true}})).config,{durationMs:5000});
 assert.equal(lost.endpoints.area_update.correct,1);
 assert.equal(lost.readback.lost,1);assert.equal(lost.readback.rows.filter(x=>!x.correct).length,1);
 const unanswered=await mixedLoad((await fixture(t,{smoke:{commitThenFail:true}})).config,{durationMs:5000});
 assert.equal(unanswered.endpoints.area_update.classes['5xx'],1);
 assert.equal(unanswered.readback.lost,0);assert.equal(unanswered.readback.uncertain,1);
 assert.ok(unanswered.readback.complete&&unanswered.readback.rows.every(x=>x.correct));
});

test('P14-T006: a write whose answer never arrived whole is uncertain, is not updated again with its old etag, and reads accept its newer revision',()=>{
 // T13 (calibration 20261218T002145Z): 3 area updates timed out with no status; the server had committed them, so later
 // reads of those areas expected the old revision (6 response_contract rows) and one update sent the old etag (412).
 for(const [row,want] of [[{status:undefined,correct:false,error_kind:'timeout'},true],[{status:503,correct:false},true],[{status:200,correct:false,error_kind:'timeout'},true],
   [{status:200,correct:false,error_kind:'response_contract'},true],[{status:200,correct:true},false],[{status:412,correct:false},false],[{status:429,correct:false},false]])
  assert.equal(uncertainAfter(row),want,JSON.stringify(row));
 assert.equal(updatable({revision:1}),true);
 for(const flag of ['busy','stale','reading','uncertain'])assert.equal(updatable({revision:1,[flag]:true}),false,flag);
 assert.equal(updatable(null),false);
 const id='a',etag=r=>`"area:a:${r}"`;
 assert.equal(areaReadOk({id,revision:1},etag(1),{id},1),true);
 assert.equal(areaReadOk({id,revision:2},etag(2),{id},1),false,'a certain area at a newer revision is a wrong answer');
 assert.equal(areaReadOk({id,revision:2},etag(2),{id,uncertain:true},1),true,'an uncertain area may have committed');
 assert.equal(areaReadOk({id,revision:2},etag(1),{id,uncertain:true},1),false,'the etag must name the revision returned');
 assert.equal(areaReadOk({id,revision:1},etag(1),{id,uncertain:true},2),false,'never an older revision');
 assert.equal(areaReadOk({id:'b',revision:1},etag(1),{id},1),false);
});

test('P14-T006: an update whose 200 body never arrives is uncertain: the next update avoids it and read-back accepts its commit',async t=>{
 // shard 0 of the smoke profile: user 481 writes every 2 s (create, update, note in turn); the first update (about 2 s)
 // targets pool area 1 and stalls until the 5 s timeout. The next (about 8 s) would pick the same area again by its
 // position unless an uncertain area is skipped, and its old etag would get 412.
 const f=await fixture(t,{smoke:{commitThenStall:true}}),rows=[];
 const r=await mixedLoad(f.config,{durationMs:10000,onRow:async row=>rows.push(row)});
 const updates=rows.filter(x=>x.endpoint==='area_update');
 assert.deepEqual(updates.map(x=>[x.status,x.error_kind]),[[200,'timeout'],[200,'none']]);
 assert.equal(r.readback.lost,0);assert.equal(r.readback.uncertain,1);
 assert.ok(r.readback.complete&&r.readback.rows.every(x=>x.correct),JSON.stringify(r.readback.rows));
});

test('P14-T004: an ACL probe and a read-back refused AREA_BUSY wait as Retry-After says, ask again and count the refusal',async t=>{
 // 4.5 s: the only probe (2 s) is area GET 0, refused; its retry about 1 s later is GET 1; read-back's first area GET is 2, refused
 const f=await fixture(t,{smoke:{busyGets:[0,2]}});
 const r=await mixedLoad(f.config,{durationMs:4500});
 assert.deepEqual(r.acl.rows.map(x=>[x.probe,x.status,x.refusal_code,x.refused_attempts,x.correct]),[['acl_area_get_foreign',404,'NOT_FOUND',1,true]]);
 assert.equal(r.readback.refused_attempts,1);
 assert.ok(r.readback.complete&&r.readback.lost===0&&r.readback.rows.every(x=>x.correct&&x.status===200));
});

test('P14-T004: the profile refuses a configuration without its ACL folder, and P14-T005 refuses one with it',async t=>{
 const f=await fixture(t,{smoke:{}}),g=await fixture(t);
 const {aclDir,...without}=f.config;
 await assert.rejects(mixedLoad(without,{durationMs:200}),/invalid_acl/);
 await assert.rejects(mixedLoad({...g.config,aclDir:'/results'},{durationMs:200}),/invalid_acl/);
 for(const [label,bad] of [['six users',{users:USERS}],['P14-T005 rate',{rps:220}],['search kind',{cases:{...f.config.cases,search:g.config.cases.search}}],['six shards',{shard:{...f.config.shard,count:6}}]])
  await assert.rejects(mixedLoad({...f.config,...bad},{durationMs:200}),/invalid/,label);
 assert.equal(PROFILES['p14-t004'].maxDurationMs,60000,'the smoke has no warm-up (E3)');
});

test('P14-T004: at 60 s the ten shards partition the single schedule, each well inside the gateway per-client window, each user under 40 writes a minute',()=>{
 const p=PROFILES['p14-t004'],cyc=cycle('p14-t004'),count=500*60,assign=assignment(cyc,SMOKE_USERS,p.shards);
 const perShard=Array(p.shards).fill(0),writes=new Map(),kinds={},shardKinds=Array.from({length:p.shards},()=>({}));
 for(let g=0;g<count;g++){const a=assign(g);perShard[a.shard]++;kinds[a.kind]=(kinds[a.kind]??0)+1;shardKinds[a.shard][a.kind]=(shardKinds[a.shard][a.kind]??0)+1;
  if(a.user!==undefined){assert.equal(a.shard,SMOKE_USERS.indexOf(a.user));writes.set(a.user,(writes.get(a.user)??0)+1);}}
 assert.deepEqual(kinds,{map:25500,postal:3000,route:1200,write:300});
 assert.ok(perShard.every(n=>n===3000),'50 offers/s per shard');
 // 10 shards divide the 500-slot cycle: without the rotation, shard 0 got no tile or route at all
 assert.ok(shardKinds.every(s=>s.map===2550&&s.postal===300&&s.route===120&&s.write===30),'every shard sends a tenth of each public kind');
 assert.ok([...writes.values()].every(n=>n===30),'30 writes a minute per user (E5)');
 assert.equal(aclOffsets(9,60000,'p14-t004').length,10);assert.ok(Array.from({length:10},(_,i)=>aclOffsets(i,60000,'p14-t004').length).every(n=>n===10));
 assert.deepEqual(ACL.probes,['acl_area_get_foreign','acl_note_get_foreign','acl_area_put_foreign','acl_area_get_anonymous']);
});

// ---- P14-T007: the eight-hour soak's profile (execution/maps-priority/p14-t007-oracle, S2, S5, S6). The ACL probe and
// read-back code is P14-T004's (tested above); this adds the soak's own clock, read-back pace and lengths.
test('P14-T007: the soak runs P14-T005\'s mix with its own ACL clock and reads back every acknowledged write at its pace',async t=>{
 const f=await fixture(t),aclDir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-soak-acl-'));
 for(let i=1;i<6;i++){const user=USERS[i],area=randomUUID(),note=randomUUID();f.fake.state.areas.set(area,1);f.fake.state.owners.set(area,user);
  f.fake.state.notes.set(note,{subject_id:area,subject_revision:'1'});f.fake.state.owners.set(note,user);
  await writeFile(path.join(aclDir,`acl-${i}.json`),JSON.stringify({user,index:i,area:{id:area,etag:`"area:${area}:1"`},note}));}
 const config={...f.config,profile:'p14-t007',cycle:cycle('p14-t007'),aclDir,shard:{index:0,count:6,startAtEpochMs:Date.now()+2500}};
 const durationMs=14000,began=performance.now(),r=await mixedLoad(config,{durationMs});
 assert.equal(r.failed,0,JSON.stringify(r.first_failure));assert.equal(r.unsent,0);
 assert.ok(r.heap.size_limit_bytes>0&&r.heap.used_bytes>0&&r.heap.used_bytes<r.heap.size_limit_bytes,'the shard reports V8\'s heap limit (S14)');
 assert.deepEqual(r.acl.rows,[],'the first soak probe is at 60 s (S5): none inside 14 s');
 assert.deepEqual(aclOffsets(0,28830000,'p14-t007').slice(0,3),[60000,120000,180000]);
 assert.deepEqual(aclOffsets(5,28830000,'p14-t007').slice(0,2),[110000,170000]);
 const b=r.readback,items=b.rows.length;
 assert.ok(b.complete&&b.lost===0&&items>=4&&b.rows.every(x=>x.correct&&x.status===200));
 assert.ok(performance.now()-began<durationMs+2500+items*100+3000,'read back at one per 50 ms, not P14-T004\'s 100 ms');
 assert.equal(PROFILES['p14-t007'].readbackPaceMs,50);assert.equal(PROFILES['p14-t004'].readbackPaceMs,100);
 assert.equal(PROFILES['p14-t007'].maxDurationMs,28800000+60000,'eight hours plus at most the warm-up');
 assert.deepEqual(PROFILES['p14-t007'].mix,PROFILES['p14-t005'].mix,'the adopted small_pilot mix (S2)');
 const {aclDir:_,...without}=config;
 await assert.rejects(mixedLoad(without,{durationMs:200}),/invalid_acl/);
 await assert.rejects(mixedLoad({...config,stage:'rated'},{durationMs:200}),/invalid_mixed_workload/,'only bounded, soak and owned-test');
});

// ---- P14-T007 S19: a soak shard counts its share of the schedule before the start instant. Counted after it, the
// eight-hour soak's first offers went out late (153 dropped in its first 1.74 s). Counted after the start, the full
// window's count delays the first offer by 160-210 ms on a Mac; counted before, the lag is timer jitter.
test('P14-T007: at the full eight-hour length the first offer leaves on time',async t=>{
 const f=await fixture(t),aclDir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-soak-start-'));
 for(let i=1;i<6;i++){const user=USERS[i],area=randomUUID(),note=randomUUID();f.fake.state.areas.set(area,1);f.fake.state.owners.set(area,user);
  f.fake.state.notes.set(note,{subject_id:area,subject_revision:'1'});f.fake.state.owners.set(note,user);
  await writeFile(path.join(aclDir,`acl-${i}.json`),JSON.stringify({user,index:i,area:{id:area,etag:`"area:${area}:1"`},note}));}
 const config={...f.config,profile:'p14-t007',cycle:cycle('p14-t007'),aclDir,shard:{index:0,count:6,startAtEpochMs:Date.now()+3000}};
 const abort=new AbortController(),rows=[];
 setTimeout(()=>abort.abort(),4500).unref();
 const r=await mixedLoad(config,{durationMs:28830000,signal:abort.signal,onRow:async row=>{if(row.offer!==undefined)rows.push(row);}});
 assert.equal(r.scheduled,1057100,'shard 0 owns its share of 220 offers/s for 28,830 s');
 const first=rows.filter(x=>x.scheduled_ms<1000);
 assert.ok(first.length>=10,'offers of the first second were sent');
 assert.ok(first.every(x=>!x.unsent),'none dropped as late');
 const lag=Math.max(...first.map(x=>x.dispatch_lag_ms));t.diagnostic(`first-second lag ${lag.toFixed(1)} ms`);
 assert.ok(lag<100,`first-second dispatch lag ${Math.round(Math.max(...first.map(x=>x.dispatch_lag_ms)))} ms`);
});

// ---- P14-T006: the step stress (execution/maps-priority/p14-t006-oracle, T2, T3, T7). One stepped schedule: step i
// offers the adopted rate times its multiplier, the 220-slot cycle unchanged, so the mix is the same in every step.
const STRESS=[[30,1],[300,1],[120,1.5],[120,2],[180,2.5],[600,1]];
async function stressConfig(t,steps){
 const f=await fixture(t,{smoke:{}}),g=await fixture(t);
 return {f,config:{...f.config,profile:'p14-t006',rps:220,maxInFlight:IN_FLIGHT,cycle:cycle('p14-t006'),cases:{...f.config.cases,search:g.config.cases.search},steps,
  shard:{...f.config.shard,startAtEpochMs:Date.now()+2500}}};
}
test('P14-T006: a shard offers each step at its own rate from the single schedule, names the step, probes and reads back',{timeout:120000},async t=>{
 const steps=[[1,1],[1,1],[2,1.5],[2,2],[2,2.5],[2,1]],durationMs=10000,{config}=await stressConfig(t,steps),rows=[];
 const r=await mixedLoad(config,{durationMs,onRow:async row=>{if(row.offer!==undefined)rows.push(row);}});
 assert.equal(r.failed,0,JSON.stringify(r.first_failure));assert.equal(r.unsent,0);
 const s=schedule(220,steps,durationMs),assign=assignment(config.cycle,SMOKE_USERS,10);
 assert.equal(s.count,220*(1+1+3+4+5+2));
 const want=steps.map(()=>0);for(let g=0;g<s.count;g++)if(assign(g).shard===0)want[s.step(g)]++;
 assert.equal(rows.length,want.reduce((a,b)=>a+b),'every offer of shard 0 once');
 for(const row of rows){assert.equal(row.scheduled_ms,s.at(row.offer),'offer instant');assert.equal(row.step,s.step(row.offer),'offer step');}
 const per=steps.map(()=>0);for(const row of rows)per[row.step]++;
 assert.deepEqual(per,want);
 assert.deepEqual(per.map((n,i)=>Math.abs(n/steps[i][0]-22*steps[i][1])<=2),steps.map(()=>true),'about a tenth of 220/s times each multiplier');
 assert.deepEqual(r.acl.rows.map(x=>x.scheduled_ms),aclOffsets(0,durationMs,'p14-t006'));
 assert.deepEqual(aclOffsets(0,durationMs,'p14-t006'),[5000],'the first probe at 5 s for shard 0 (T7)');
 assert.deepEqual(aclOffsets(9,1350000,'p14-t006').slice(0,2),[14000,24000]);
 assert.equal(Array.from({length:10},(_,i)=>aclOffsets(i,1350000,'p14-t006').length).reduce((a,b)=>a+b),1345);
 assert.ok(r.acl.rows.every(x=>x.correct));
 assert.ok(r.readback.complete&&r.readback.lost===0&&r.readback.rows.every(x=>x.correct&&x.status===200));
 const full=schedule(220,STRESS,1350000);
 assert.deepEqual([full.count,full.at(6599)<30000,full.at(6600),full.step(6600),full.at(264000),full.step(395999)],[396000,true,30000,1,750000,5]);
});

test('P14-T006: the profile refuses steps that change a multiplier, the run-of-record lengths or the window, and P14-T005 refuses steps',{timeout:120000},async t=>{
 const {config}=await stressConfig(t,STRESS),durationMs=1350000;
 const bad={
  'changed multiplier':STRESS.map(([n,m],i)=>[n,i===4?3:m]),
  'short stress hold':STRESS.map(([n,m],i)=>[i===4?120:i===5?660:n,m]),
  'one step missing':STRESS.slice(1),
  'fractional length':STRESS.map(([n,m],i)=>[i===0?29.5:n,m]),
  'no steps':undefined,
 };
 for(const [label,steps] of Object.entries(bad))await assert.rejects(mixedLoad({...config,stage:'stress',steps},{durationMs,signal:AbortSignal.timeout(2000)}),/invalid_steps/,label);
 await assert.rejects(mixedLoad({...config,stage:'bounded',steps:[[30,1],[60,1],[24,1.5],[24,2],[36,2.5],[119,1]]},{durationMs:294000,signal:AbortSignal.timeout(2000)}),/invalid_steps/,'lengths must sum to the window');
 await assert.rejects(mixedLoad({...config,rps:221,stage:'stress'},{durationMs,signal:AbortSignal.timeout(2000)}),/invalid/,'the adopted rate only');
 await assert.rejects(mixedLoad({...config,stage:'rated'},{durationMs:200,signal:AbortSignal.timeout(2000)}),/invalid_mixed_workload/,'only bounded, stress and owned-test');
 const g=await fixture(t);
 await assert.rejects(mixedLoad({...g.config,steps:STRESS},{durationMs:1000,signal:AbortSignal.timeout(2000)}),/invalid_steps/);
 assert.equal(PROFILES['p14-t006'].maxDurationMs,1350000);
});

// CP-119: the stepped schedule is counted before the start instant too, so the run of record's first offers leave on time.
test('P14-T006: at the full 1,350 s stress length the first offer leaves on time',{timeout:120000},async t=>{
 const {config}=await stressConfig(t,STRESS),abort=new AbortController(),rows=[];
 setTimeout(()=>abort.abort(),4500).unref();
 const r=await mixedLoad({...config,stage:'stress',shard:{...config.shard,startAtEpochMs:Date.now()+3000}},{durationMs:1350000,signal:abort.signal,onRow:async row=>{if(row.offer!==undefined)rows.push(row);}});
 const assign=assignment(config.cycle,SMOKE_USERS,10);let mine=0;for(let g=0;g<396000;g++)if(assign(g).shard===0)mine++;
 assert.equal(r.scheduled,mine,'shard 0 owns its share of the 396,000 stepped offers');
 const first=rows.filter(x=>x.scheduled_ms<1000);
 assert.ok(first.length>=10&&first.every(x=>!x.unsent),'offers of the first second were sent, none dropped as late');
 const lag=Math.max(...first.map(x=>x.dispatch_lag_ms));t.diagnostic(`first-second lag ${lag.toFixed(1)} ms`);
 assert.ok(lag<100,`first-second dispatch lag ${Math.round(lag)} ms`);
});

// ---- P14-T017: the cache drill's stampede (execution/maps-priority/p14-t017-oracle, K3, K4). At each drill instant every
// hot request of the shard leaves at once; a refused one is re-sent at once, up to three times; burst rows are evidence of
// their own and never enter the rated traffic's tallies.
async function drillConfig(t){
 const f=await fixture(t),aclDir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-drill-acl-'));
 for(let i=1;i<6;i++){const user=USERS[i],area=randomUUID(),note=randomUUID();f.fake.state.areas.set(area,1);f.fake.state.owners.set(area,user);
  f.fake.state.notes.set(note,{subject_id:area,subject_revision:'1'});f.fake.state.owners.set(note,user);
  await writeFile(path.join(aclDir,`acl-${i}.json`),JSON.stringify({user,index:i,area:{id:area,etag:`"area:${area}:1"`},note}));}
 return {f,config:{...f.config,profile:'p14-t017',cycle:cycle('p14-t017'),aclDir,shard:{index:0,count:6,startAtEpochMs:Date.now()+2500}}};
}
test('P14-T017: each drill fires every hot request at its instant, re-sends a refused one at once up to three times, and keeps burst rows apart',{timeout:60000},async t=>{
 const {f,config}=await drillConfig(t),drills=[3000,5000,7000],durationMs=9000,rows=[];
 f.fake.state.refuseTiles=30;
 const r=await mixedLoad({...config,drills},{durationMs,onRow:async row=>{if(row.offer!==undefined)rows.push(row);}});
 // A rated read of the hot tile can arrive among the burst's and be refused with them; nothing else may fail.
 const refused=rows.filter(x=>!x.correct);
 assert.ok(refused.every(x=>x.kind==='map'&&x.status===429&&x.refusal_code==='RATE_LIMITED'),JSON.stringify(r.first_failure));
 assert.equal(r.failed,refused.length);assert.equal(r.unsent,0);
 assert.deepEqual(r.drills.instants_ms,drills);
 const b=r.drills.rows,first=b.filter(x=>x.attempt===0);
 for(let d=0;d<3;d++)for(const [kind,n] of [['map',20],['postal',20],['search',20],['route',20],['area_get',0]])
  assert.equal(first.filter(x=>x.drill===d&&x.kind===kind).length,n,`${n} first attempts of ${kind} in drill ${d} (K10: no private burst)`);
 assert.ok(first.every(x=>x.sent_ms>=drills[x.drill]&&x.sent_ms<drills[x.drill]+500),'every first attempt leaves at its drill instant');
 const retried=b.filter(x=>x.attempt>0);
 assert.ok(retried.length>0&&retried.every(x=>x.kind==='map'),'the refused tile reads were re-sent');
 for(const x of retried){const before=b.find(y=>y.drill===x.drill&&y.kind===x.kind&&y.index===x.index&&y.attempt===x.attempt-1);
  assert.ok(before&&before.status===429&&before.refusal_code==='RATE_LIMITED'&&x.sent_ms-before.sent_ms<1000,'a re-send follows a refusal at once, ignoring Retry-After');}
 assert.ok(b.every(x=>x.attempt<=PROFILES['p14-t017'].drills.retries));
 const last=new Map();for(const x of b){const k=`${x.drill}/${x.kind}/${x.index}`;if(!last.has(k)||last.get(k).attempt<x.attempt)last.set(k,x);}
 assert.ok([...last.values()].every(x=>x.status===200&&x.correct||x.status===429&&x.refusal_code==='RATE_LIMITED'&&x.attempt===PROFILES['p14-t017'].drills.retries),
  'every burst request ends answered correctly, or still refused after its last retry');
 assert.ok(b.filter(x=>x.status===200).every(x=>x.request_id!==undefined&&'cache_control' in x&&'set_cookie' in x));
 assert.ok(rows.every(x=>x.operation!=='burst')&&rows.length===r.scheduled,'burst rows are not offers');
 assert.ok(r.acl.rows.every(x=>x.correct)&&r.readback.complete&&r.readback.lost===0);
});
test('P14-T017: the drill instants are fixed at the full stage, any increasing in-window instants elsewhere, and other profiles refuse drills',{timeout:60000},async t=>{
 const {config}=await drillConfig(t),full=1530000;
 assert.deepEqual(drillInstants('p14-t017',full),[330000,730000,1130000]);
 const bad={'moved':[330000,731000,1130000],'missing':[330000,730000],'none':undefined};
 for(const [label,drills] of Object.entries(bad))await assert.rejects(mixedLoad({...config,stage:'drill',drills},{durationMs:full,signal:AbortSignal.timeout(2000)}),/invalid_drills/,label);
 await assert.rejects(mixedLoad({...config,stage:'drill',drills:drillInstants('p14-t017',600000)},{durationMs:600000,signal:AbortSignal.timeout(2000)}),/invalid_drills/,'the full stage is 1,530 s');
 for(const drills of [[3000,2000,7000],[3000,5000,9000],[3000,5000,5000],[3000.5,5000,7000]])
  await assert.rejects(mixedLoad({...config,drills},{durationMs:9000,signal:AbortSignal.timeout(2000)}),/invalid_drills/,String(drills));
 const g=await fixture(t);
 await assert.rejects(mixedLoad({...g.config,drills:[1000,2000,3000]},{durationMs:5000,signal:AbortSignal.timeout(2000)}),/invalid_drills/);
});

// ---- P14-T020: replica loss. A committed write whose answer is lost is sent again with the same key and must return the
// one committed result; a server without receipts answers the replay otherwise, and the run says so.
async function replayRun(t,{keep}){
 const stored=new Map(),lost={updates:0};
 const receipts=(handle,req,res,body)=>{
  const key=req.headers['idempotency-key'];
  if(!key)return handle(req,res,body);
  if(keep&&stored.has(key)){const x=stored.get(key);res.writeHead(x.status,x.headers);return res.end(x.body);}
  const head=res.writeHead.bind(res),end=res.end.bind(res);let status,headers;
  res.writeHead=(s,h)=>{status=s;headers=h;return res;};
  res.end=chunk=>{const first=req.method==='PUT'&&status===200&&lost.updates++===0;
   if(status===200)stored.set(key,{status,headers,body:chunk});
   if(first){head(503,{'Content-Type':'application/json'});return end(JSON.stringify({error:{code:'AREA_UNAVAILABLE'}}));}
   head(status,headers);return end(chunk);};
  return handle(req,res,body);
 };
 const f=await fixture(t,{receipts}),aclDir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-replay-acl-'));
 for(let i=1;i<6;i++){const user=USERS[i],area=randomUUID(),note=randomUUID();f.fake.state.areas.set(area,1);f.fake.state.owners.set(area,user);
  f.fake.state.notes.set(note,{subject_id:area,subject_revision:'1'});f.fake.state.owners.set(note,user);
  await writeFile(path.join(aclDir,`acl-${i}.json`),JSON.stringify({user,index:i,area:{id:area,etag:`"area:${area}:1"`},note}));}
 const config={...f.config,profile:'p14-t020',cycle:cycle('p14-t020'),aclDir,shard:{index:0,count:6,startAtEpochMs:Date.now()+2500}};
 return mixedLoad(config,{durationMs:40000});
}
test('P14-T020: a lost answer is replayed with its key and settles on the one committed revision',{timeout:90000},async t=>{
 const r=await replayRun(t,{keep:true}),rows=r.replays.rows,lost=rows.filter(x=>x.unanswered);
 assert.equal(lost.length,1,JSON.stringify(rows));assert.ok(lost[0].correct&&lost[0].status===200&&lost[0].original_status===503);
 assert.ok(rows.some(x=>!x.unanswered&&x.correct),'answered writes are replayed too');
 assert.ok(rows.every(x=>x.correct),JSON.stringify(rows));
 assert.equal(r.readback.lost,0);assert.ok(r.readback.rows.every(x=>x.correct),JSON.stringify(r.readback.rows.filter(x=>!x.correct)));
});
test('P14-T020: a server without receipts fails the replay',{timeout:90000},async t=>{
 const r=await replayRun(t,{keep:false});
 assert.ok(r.replays.rows.some(x=>!x.correct),'a replay the server answered differently is recorded as incorrect');
});
test('P14-T020: volley offsets, isolation from the mix, volley replay with the same key, and distinct created count',{timeout:90000},async t=>{
 // Schedule check across all 6 shards for the full 930 s drill window.
 const all=Array.from({length:6},(_,i)=>volleyOffsets(i,930000,'p14-t020'));
 assert.equal(all.flat().length,18);
 assert.ok(all.every(s=>s.length===3&&s.filter(x=>x.kind==='note_create').length===2&&s.filter(x=>x.kind==='area_create').length===1));
 const times=all.flat().map(x=>x.offset).sort((a,b)=>a-b);
 assert.equal(times[0],361900);assert.equal(times.at(-1),362200);
 assert.ok(times.slice(1).every((v,i)=>v-times[i]>=17&&v-times[i]<=18),'evenly spread across 300 ms');
 assert.equal(PROFILES['p14-t005'].volley,undefined);

 // Short run where the window does not reach 361,900 ms: volley does not run.
 const stored=new Map(),keysSeen=[];let failedFirstNote=false;
 const receipts=(handle,req,res,body)=>{
  const key=req.headers['idempotency-key'];
  if(!key)return handle(req,res,body);
  keysSeen.push({path:req.url,method:req.method,key});
  if(stored.has(key)){const x=stored.get(key);res.writeHead(x.status,x.headers);return res.end(x.body);}
  const head=res.writeHead.bind(res),end=res.end.bind(res);let status,headers;
  res.writeHead=(s,h)=>{status=s;headers=h;return res;};
  res.end=chunk=>{
   const drop=!failedFirstNote&&req.url==='/api/v1/metadata/records'&&req.method==='POST'&&status===200&&stored.size>=4;
   if(status===200)stored.set(key,{status,headers,body:chunk});
   if(drop){failedFirstNote=true;head(503,{'Content-Type':'application/json'});return end(JSON.stringify({error:{code:'META_UNAVAILABLE'}}));}
   head(status,headers);return end(chunk);};
  return handle(req,res,body);
 };
 async function t020Config(extra={}){
  const f=await fixture(t,{receipts}),aclDir=await mkdtemp(path.join(os.tmpdir(),'maps-p14-volley-acl-'));
  for(let i=1;i<6;i++){const user=USERS[i],area=randomUUID(),note=randomUUID();f.fake.state.areas.set(area,1);f.fake.state.owners.set(area,user);
   f.fake.state.notes.set(note,{subject_id:area,subject_revision:'1'});f.fake.state.owners.set(note,user);
   await writeFile(path.join(aclDir,`acl-${i}.json`),JSON.stringify({user,index:i,area:{id:area,etag:`"area:${area}:1"`},note}));}
  return {f,config:{...f.config,profile:'p14-t020',cycle:cycle('p14-t020'),aclDir,shard:{index:0,count:6,startAtEpochMs:Date.now()+2500},...extra}};
 }

 // 1) Regular 32 s run without volley override: volley is empty; regular answered note_create replay (w=5, ~30 s)
 //    pushes its id into u.notes twice, so readback.rows.length > created while created matches exact distinct server resources.
 stored.clear();keysSeen.length=0;failedFirstNote=true;
 const noVolley=await t020Config();
 const r0=await mixedLoad(noVolley.config,{durationMs:32000});
 assert.deepEqual(r0.volley.rows,[]);
 const ownResources=s=>[...s.owners.values()].filter(u=>u===481).length;
 const noteReplays0=r0.replays.rows.filter(x=>x.endpoint==='note_create'&&!x.unanswered&&x.correct).length;
 assert.ok(noteReplays0>=1,'regular run replays an answered note_create');
 assert.equal(r0.created,ownResources(noVolley.f.fake.state));
 assert.equal(r0.readback.rows.length,r0.created+noteReplays0,'readback holds duplicate note id from replay while created deduplicates it');
 // Confirm replay rows carry epoch sent_ms/ended_ms and answered regular replays are not marked volley.
 assert.ok(r0.replays.rows.length>=1&&r0.replays.rows.every(x=>Number.isInteger(x.sent_ms)&&Number.isInteger(x.ended_ms)&&x.ended_ms>=x.sent_ms&&!x.volley));

 // 2) Answered volley writes are not replayed and do not advance the regular every-fifth replay count.
 //    Over 14 s shard 0 sends regular writes at ~0, ~6 and ~12 s: only w=0 replays (answeredWrites=0).
 //    If the 3 answered volley writes bumped answeredWrites, w=2 (~12 s) would hit 5 and replay too.
 stored.clear();keysSeen.length=0;failedFirstNote=true;
 const answered=await t020Config({volley:3000});
 const rowsA=[],rA=await mixedLoad(answered.config,{durationMs:14000,onRow:async row=>rowsA.push(row)});
 assert.equal(rA.volley.rows.length,3);
 assert.deepEqual(rA.volley.rows.map(x=>x.endpoint),['note_create','area_create','note_create']);
 assert.ok(rA.volley.rows.every(x=>x.user===481&&x.status===200&&x.correct&&!x.unanswered&&x.replay_status===null&&x.replay_correct===null&&Number.isInteger(x.sent_ms)&&x.ended_ms>=x.sent_ms));
 assert.ok(rowsA.every(x=>x.operation!=='volley')&&rowsA.length===rA.scheduled,'volley stays out of streamed rows');
 const assign=assignment(answered.config.cycle,USERS,6);let wantWrite=0;for(let g=0;g<220*14;g++)if(assign(g).shard===0&&assign(g).kind==='write')wantWrite++;
 assert.equal(rA.kinds.write,wantWrite,'volley stays out of mix');
 assert.equal(rA.replays.rows.filter(x=>x.volley).length,0,'answered volley writes are not replayed');
 assert.equal(rA.replays.rows.length,1,'volley writes did not advance the regular every-fifth replay count');
 assert.equal(rA.created,ownResources(answered.f.fake.state));

 // 3) Unanswered volley write is replayed after 5 s with the same key, marked volley: true, and counted once in created.
 stored.clear();keysSeen.length=0;failedFirstNote=false;
 const dropped=await t020Config({volley:3000});
 const rD=await mixedLoad(dropped.config,{durationMs:5000});
 const vDrop=rD.volley.rows.find(x=>x.unanswered);
 assert.ok(vDrop&&vDrop.endpoint==='note_create'&&vDrop.status===503&&!vDrop.correct&&vDrop.replay_status===200&&vDrop.replay_correct===true);
 const repDrop=rD.replays.rows.filter(x=>x.volley);
 assert.equal(repDrop.length,1);
 assert.deepEqual([repDrop[0].endpoint,repDrop[0].unanswered,repDrop[0].original_status,repDrop[0].status,repDrop[0].correct,repDrop[0].sent_ms,repDrop[0].ended_ms],
  ['note_create',true,503,200,true,vDrop.sent_ms,vDrop.ended_ms]);
 const noteKeys=keysSeen.filter(k=>k.path==='/api/v1/metadata/records').map(k=>k.key);
 assert.ok(noteKeys.length>=2&&noteKeys.length>new Set(noteKeys).size,'replayed with the same Idempotency-Key');
 assert.equal(rD.created,ownResources(dropped.f.fake.state),'distinct created count equals server resources');
 // Full drill rejects overriding volley; a profile without one rejects it.
 await assert.rejects(mixedLoad({...dropped.config,stage:'drill',volley:3000},{durationMs:930000,signal:AbortSignal.timeout(2000)}),/invalid_volley/);
 await assert.rejects(mixedLoad({...dropped.config,profile:'p14-t018',volley:3000},{durationMs:7000,signal:AbortSignal.timeout(2000)}),/invalid_volley/);
});
