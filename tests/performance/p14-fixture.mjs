// What the P14 profile tests of the one generator (scripts/performance/mixed-public-load.mjs) share: the fake edge,
// which replays answers recorded live from staging (tests/performance/fixtures/p14-live-answers.json, written by
// p14_oracle.py --record-answers), a generator configuration against it, the cycle and the lag setting. Not a test file.
import https from 'node:https';
import {createHash,randomUUID} from 'node:crypto';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import os from 'node:os';
import {gzipSync} from 'node:zlib';
import path from 'node:path';
import {PROFILES} from '../../scripts/performance/mixed-public-load.mjs';

const recorded=JSON.parse(await readFile(new URL('./fixtures/p14-live-answers.json',import.meta.url),'utf8'));
// The route was recorded on 14 December 2026, before answers carried maneuver details, and staging can only be recorded
// again after they are deployed (p14_oracle.py --record-answers). Until then these neutral values stand in for them here;
// the file keeps what staging sent. Delete this loop with the next recording.
for(const r of recorded.public.route.body.routes){r.summary={via:[]};for(const l of r.legs)for(const m of l.maneuvers){m.type='continue';m.street_names=[];}}
export const sha=b=>createHash('sha256').update(b).digest('hex');
export const USERS=[481,482,483,484,485,486],SMOKE_USERS=[481,482,483,484,485,486,487,488,489,490],ORIGIN='https://maps.example.test';
const tileBody=Buffer.from('owned tile'),tileRelease='b'.repeat(64),pub=`/public/${'c'.repeat(64)}/tiles/`;

// The P14 cycle as the controller builds it (oracle_load.cycle of the workload file's mix); test_p14_oracle.py checks
// that the controller's own cycle has these proportions and that this generator accepts it.
// The live profiles drop an offer dispatched over 250 ms late. These tests run in real time on shared machines, where the
// host itself pauses for longer (foundation-checks run 50298497494), so here an offer is sent however late it is and none
// is refused for being sent together with the ones the pause held back. Lateness has its own test, with a forced stall,
// in mixed-public-load.test.mjs.
export const P14=Object.entries(PROFILES).filter(([name])=>name.startsWith('p14-'));
export const LIVE_MAX_LAG=P14.map(([name,p])=>[name,p.maxLagMs]),HOST_PAUSE_MS=5000,IN_FLIGHT=512;
for(const [,p] of P14)p.maxLagMs=HOST_PAUSE_MS;
export function cycle(profile='p14-t005'){const mix=PROFILES[profile].mix,n=Object.values(mix).reduce((a,b)=>a+b,0),slots=Array(n).fill(null),others=Object.entries(mix).filter(([k])=>k!=='map').sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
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
export async function fixture(t,{corrupt=false,refuse=false,busy=0,tile=tileBody,tileEncoding=null,smoke=null,receipts=null}={}){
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
