// P14-T004 profile of the one generator: its share of the 500-rps mix, ACL probes and read-back.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {mixedLoad,PROFILES,assignment,schedule,aclOffsets,ACL} from '../../scripts/performance/mixed-public-load.mjs';
import {USERS,SMOKE_USERS,cycle,fixture} from './p14-fixture.mjs';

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

test('every load profile keeps each shard inside the gateway directions budget of one client',()=>{
 // ApiGateway MapsGatewayProperties.publicClientDirectionsPerMinute: 120 a minute for each client, 30 of them saved up.
 const perMinute=120,burst=30,most={};
 for(const [name,p] of Object.entries(PROFILES)){
  const cyc=cycle(name),rate=Object.values(p.mix).reduce((a,b)=>a+b,0),users=Array.from({length:p.users??1},(_,i)=>i+1);
  const assign=assignment(cyc,users,p.shards),plan=schedule(rate,p.steps,(p.steps?p.steps.reduce((a,[s])=>a+s,0):120)*1000);
  const spent=Array(p.shards).fill(0),last=Array(p.shards).fill(0);most[name]=0;
  for(let g=0;g<plan.count;g++){const a=assign(g);if(a.kind!=='route')continue;
   const at=plan.at(g);spent[a.shard]=Math.max(0,spent[a.shard]-(at-last[a.shard])*perMinute/60000)+1;last[a.shard]=at;
   most[name]=Math.max(most[name],spent[a.shard]);}
  assert.ok(most[name]>0,name+' sends directions');
  assert.ok(most[name]<=burst,`${name}: a shard would need ${most[name].toFixed(1)} saved up`);
 }
 assert.ok(most['p14-t004']>burst/4,'the 500-rps smoke, 2 a second for each shard, is the one that uses the burst');
});
