// P14-T017 profile of the one generator: the cache drill's stampede.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {mkdtemp,writeFile} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {mixedLoad,PROFILES,drillInstants} from '../../scripts/performance/mixed-public-load.mjs';
import {USERS,cycle,fixture} from './p14-fixture.mjs';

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
