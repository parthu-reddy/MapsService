// P14-T006 profile of the one generator: the step stress and uncertain writes.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mixedLoad,PROFILES,assignment,aclOffsets,schedule,uncertainAfter,updatable,areaReadOk} from '../../scripts/performance/mixed-public-load.mjs';
import {SMOKE_USERS,IN_FLIGHT,cycle,fixture} from './p14-fixture.mjs';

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
 // One second into the 1.5x, 2x and 2.5x steps: the offers inside a step keep its own pace.
 assert.deepEqual([full.at(72600+330),full.at(112200+440),full.at(165000+550)],[331000,451000,571000],'pace inside a step');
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
