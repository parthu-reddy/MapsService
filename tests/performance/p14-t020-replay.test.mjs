// P14-T020 profile of the one generator: replica loss, lost answers replayed with their key.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {mkdtemp,writeFile} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {mixedLoad} from '../../scripts/performance/mixed-public-load.mjs';
import {USERS,cycle,fixture} from './p14-fixture.mjs';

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
