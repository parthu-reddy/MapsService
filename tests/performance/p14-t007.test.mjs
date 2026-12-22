// P14-T007 profile of the one generator: the eight-hour soak.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {mkdtemp,writeFile} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {mixedLoad,PROFILES,aclOffsets} from '../../scripts/performance/mixed-public-load.mjs';
import {USERS,cycle,fixture} from './p14-fixture.mjs';

// ---- P14-T007: the eight-hour soak's profile (execution/maps-priority/p14-t007-oracle, S2, S5, S6). The ACL probe and
// read-back code is P14-T004's (tested in p14-t004.test.mjs); this adds the soak's own clock, read-back pace and lengths.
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
