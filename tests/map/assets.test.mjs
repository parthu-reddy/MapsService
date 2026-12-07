import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {verifyAssets,REQUIRED_ASSETS} from '../../apps/web/src/map-assets/load.ts';

const revision='a'.repeat(64),base='https://maps.invalid/assets/'+revision,index=base+'/release.json';
const body=Buffer.from('independent verified asset bytes'),hash=createHash('sha256').update(body).digest('hex');
const release=()=>({version:1,revision,asset_url:base,tilejson:'https://maps.invalid/public/'+'b'.repeat(64)+'/basemap.json',files:Object.fromEntries(REQUIRED_ASSETS.map(name=>[name,{sha256:hash,content_type:'application/octet-stream'}]))});
const count=REQUIRED_ASSETS.length;
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve};};

test('asset verification has exactly two in-flight bodies and verifies every declared hash and MIME',async()=>{
 let active=0,maximum=0,finished=0;const pending=[],reads=[],gate=deferred();
 const read=async(url,signal)=>{
  reads.push(url);assert.equal(signal.aborted,false);
  if(url===index)return Response.json(release());
  active++;maximum=Math.max(maximum,active);if(active===2)gate.resolve();
  let close;
  const stream=new ReadableStream({start(c){close=()=>{c.enqueue(body);c.close();active--;finished++;};}});
  pending.push(close);return new Response(stream,{headers:{'content-type':'application/octet-stream'}});
 };
 const result=verifyAssets(index,new AbortController().signal,read);
 await gate.promise;assert.equal(pending.length,2);assert.equal(maximum,2);
 while(finished<count){
  const batch=pending.splice(0);for(const finish of batch)finish();
  await new Promise(resolve=>setImmediate(resolve));
 }
 assert.equal((await result).revision,revision);assert.equal(maximum,2);assert.equal(active,0);
 assert.equal(reads.length,count+1);assert.equal(new Set(reads).size,count+1);
});

test('asset failure aborts and settles peer requests before returning the original safe diagnosis',async()=>{
 const secondStarted=deferred();let peerSettled=false,reads=0;
 const oldInfo=console.info,logs=[];console.info=value=>logs.push(JSON.parse(value));
 const read=async(url,signal)=>{
  if(url===index)return Response.json(release());
  reads++;
  if(reads===1){await secondStarted.promise;return new Response('missing',{status:404});}
  return new Promise((resolve,reject)=>{signal.addEventListener('abort',()=>{peerSettled=true;reject(signal.reason);},{once:true});secondStarted.resolve();});
 };
 try{await assert.rejects(verifyAssets(index,new AbortController().signal,read),new RegExp('Map asset unavailable: '+REQUIRED_ASSETS[0]));}finally{console.info=oldInfo;}
 assert.equal(peerSettled,true);assert.equal(reads,2);
 assert.equal(logs.length,1);assert.deepEqual(Object.keys(logs[0]).sort(),['cause','elapsed_ms','operation','run_id','stage']);
 assert.equal(logs[0].operation,'map_asset_verification');assert.equal(logs[0].stage,'resource_transport');assert.equal(logs[0].cause,'resource_rejected');assert.ok(logs[0].elapsed_ms>=0);assert.match(logs[0].run_id,/^[a-f0-9-]{36}$/);
 assert.doesNotMatch(JSON.stringify(logs),/maps.invalid|styles|missing/);
});

test('asset scheduling retains complete-index name refusal, integrity MIME and expanded byte ceilings',async()=>{
 const last=REQUIRED_ASSETS.at(-1),entry={sha256:hash,content_type:'application/octet-stream'};
 const index_faults={late_path:r=>{delete r.files[last];r.files['../forbidden']=entry;},missing:r=>{delete r.files[last];},extra:r=>{r.files['glyphs/65536-65791.pbf']=entry;}};
 for(const fault of ['late_path','missing','extra','hash','mime','size','cancel']){
  const controller=new AbortController();let resourceReads=0,cancelled=false;
  const read=async(url,signal)=>{
   if(url===index){const r=release();index_faults[fault]?.(r);return Response.json(r);}
   resourceReads++;
   if(fault==='cancel'){controller.abort();throw signal.reason;}
   const bytes=fault==='size'?new Uint8Array(1048577):fault==='hash'?Buffer.from('tampered'):body;
   const stream=fault==='size'?new ReadableStream({start(c){c.enqueue(bytes);},cancel(){cancelled=true;}}):bytes;
   return new Response(stream,{headers:{'content-type':fault==='mime'?'text/plain':'application/octet-stream'}});
  };
  // Hash/MIME streams must terminate normally; oversize deliberately remains
  // open so cancellation is independently observed after the byte refusal.
  const expected={late_path:/Invalid map asset release/,missing:/Invalid map asset release/,extra:/Invalid map asset release/,hash:/integrity failed/,mime:/integrity failed/,size:/bounded release limit/,cancel:/abort/i}[fault];
  await assert.rejects(verifyAssets(index,controller.signal,read),expected);
  if(index_faults[fault])assert.equal(resourceReads,0);
  if(fault==='size')assert.equal(cancelled,true);
  assert.ok(resourceReads<=2);
 }
});
