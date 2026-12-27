// P14-T005 profile of the one generator (scripts/performance/mixed-public-load.mjs): every endpoint of the adopted mix is
// sent and judged, against a fake edge that replays answers recorded live from staging
// (tests/performance/fixtures/p14-live-answers.json, written by p14_oracle.py --record-answers). P13-T011's profile is
// covered by mixed-public-load.test.mjs; this file adds only what the declared mix, signed-in users and the browser's
// validators bring: endpoint coverage, wrong-but-plausible answers, session loss and unsent accounting.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {gzipSync} from 'node:zlib';
import {mixedLoad,PROFILES,assignment} from '../../scripts/performance/mixed-public-load.mjs';
import {sha,USERS,P14,LIVE_MAX_LAG,cycle,fixture} from './p14-fixture.mjs';

const SIGNED_ENDPOINTS=['area_get','area_list','note_get','area_create','area_update','note_create','relation'];

test('every live P14 profile refuses to send an offer more than 250 ms late',()=>{
 assert.deepEqual(LIVE_MAX_LAG.map(([,lag])=>lag),P14.map(()=>250));
});

// Writes are 1/s over six users with three write operations each, so every signed-in endpoint is first exercised in the
// 13th second (note_create for user 481); 14 s covers each endpoint at least once.
const ALL_MS=14000;

test('every endpoint of the adopted mix is sent and every recorded live answer is accepted',async t=>{
 const f=await fixture(t),rows=[];
 const r=await mixedLoad(f.config,{durationMs:ALL_MS,onRow:async row=>rows.push(row)});
 assert.equal(r.status,'passed',JSON.stringify(r.first_failure));
 assert.equal(r.offered,220*ALL_MS/1000);assert.equal(r.completed,r.offered);assert.equal(r.unsent,0);
 assert.deepEqual(Object.keys(r.endpoints).sort(),['map','postal_code','postal_neighbours','postal_point','route_short','search_places','search_reverse','search_text',...SIGNED_ENDPOINTS].sort());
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
