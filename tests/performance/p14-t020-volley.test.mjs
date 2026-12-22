// P14-T020 profile of the one generator: replica loss, the volley of writes.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {mkdtemp,writeFile} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {mixedLoad,PROFILES,assignment,volleyOffsets} from '../../scripts/performance/mixed-public-load.mjs';
import {USERS,cycle,fixture} from './p14-fixture.mjs';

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
