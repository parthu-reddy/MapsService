import {createHash,randomBytes,randomUUID} from 'node:crypto';
import {readFile,stat} from 'node:fs/promises';
import {spawn,execFile} from 'node:child_process';
import {promisify} from 'node:util';
const runProbe=promisify(execFile);
import {PNG} from 'pngjs';
import path from 'node:path';
import {test,expect,type APIResponse,type BrowserContext,type Page} from '@playwright/test';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {fixtureOwner,origin,phone,authority,uuid,command,session,sql,scalar,signIn,identityFault,root,logout,openAreaStudio,openRoadSelector,calculateRoute,openOwnArea,nationalRelease,loopbackReview} from './fixtures';
import {MAP_ONLY,openLevel,searchField} from '../shell';

// Original P05 acceptance on the owned Java/Go composition. Every request goes
// through the real Caddy ingress, Java Gateway and Go edge. Fixture SQL is
// limited to operator authority setup and independent persisted-state oracles.
const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'';
const polygon={type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]};
const hostCookieSuffix=createHash('sha256').update('/').digest('hex').slice(0,8);
const unknownID='05050000-0000-4000-8000-00000000dead';
const tables=['area_records','area_revisions','permission_events','mutation_outbox','mutation_receipts','resource_authorities','resource_grants'];
type Actor={name:string;ctx:BrowserContext;subject:string;csrf:string};
type Counts=Record<string,number>;

function requireReview(){if(!project.startsWith('maps-review-'))throw Error('Use a fresh owned review stack');}
const actorHash=(subject:string)=>createHash('sha256').update(JSON.stringify([authority,subject])).digest('hex');
const fingerprint=(value:string)=>createHash('sha256').update(value).digest('hex').slice(0,12);
async function counts():Promise<Counts>{
 const raw=await scalar('SELECT '+tables.map(t=>`(SELECT count(*) FROM spatial.${t})`).join(','));
 const values=raw.split('|').map(Number);
 if(values.length!==tables.length||values.some(v=>!Number.isInteger(v)))throw Error('Persisted oracle unavailable');
 return Object.fromEntries(tables.map((t,i)=>[t,values[i]]));
}
const delta=(before:Counts,after:Counts)=>Object.fromEntries(tables.map(t=>[t,after[t]-before[t]]));
async function eventsBy(subject:string,resource?:string){
 return Number(await scalar(`SELECT count(*) FROM spatial.permission_events WHERE actor_hash='${actorHash(subject)}'${resource?` AND resource_id='${resource}'`:''}`));
}
// Idempotent per actor: a later browser group on the same owned stack re-provisions the same synthetic subjects.
async function provision(subject:string,role:'viewer'|'editor'|'publisher'){
 expect(subject).toMatch(uuid);
 await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','${role}',true)
  ON CONFLICT (issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1
  WHERE (spatial.actor_authorities.role,spatial.actor_authorities.approved,spatial.actor_authorities.active) IS DISTINCT FROM (EXCLUDED.role,true,true)`);
}
const number=(index:number)=>'9000'+String((Number(phone.slice(4))+index)%1000000).padStart(6,'0');
async function authenticate(ctx:BrowserContext,index:number,name:string,publisherLogin?:{phone:string;password?:string}):Promise<Actor>{
 const initial=await session(ctx);
 expect(initial.authenticated).toBe(false);
 const headers={Origin:origin,'X-CSRF-Token':initial.csrf};
 const phoneNumber=publisherLogin?.phone??number(index);
 expect((await ctx.request.post(origin+'/api/v1/maps-session/otp',{headers,data:{phone_number:phoneNumber}})).status()).toBe(200);
 let otp=await command(['exec',project+'-identity-cache-1','redis-cli','--raw','GET','OTP:'+phoneNumber+':LOGIN']);
 if(!/^\d{6}$/.test(otp))throw Error('Owned actor verification code unavailable');
 const login=await ctx.request.post(origin+'/api/v1/maps-session/login',{headers,data:{
  phone_number:phoneNumber,otp,...(publisherLogin?.password?{publisher_password:publisherLogin.password}:{}),
 }});
 otp='';
 expect(login.status()).toBe(200);
 const current=await session(ctx);
 expect(current.authenticated).toBe(true);expect(current.subject).toMatch(uuid);
 return {name,ctx,subject:current.subject,csrf:current.csrf};
}
function mutationHeaders(csrf?:string,requestOrigin=origin,extra:Record<string,string>={}){
 return {Origin:requestOrigin,'Idempotency-Key':randomUUID(),...(csrf?{'X-CSRF-Token':csrf}:{}),...extra};
}
async function createArea(actor:Actor,name:string,attributes:Record<string,string>={}){
 const response=await actor.ctx.request.post(origin+'/api/v1/areas',{data:{name,geometry:polygon,attributes},headers:mutationHeaders(actor.csrf)});
 let refusal='none';
 if(response.status()!==200){
  const body=await response.json().catch(()=>({}));
  refusal=[body.code,body.error,body.error?.code].find(v=>typeof v==='string'&&/^[A-Za-z_]{3,64}$/.test(v))??'not_publicly_coded';
 }
 expect(response.status(),'area create '+refusal+' edge_request_id='+Boolean(requestID(response))).toBe(200);
 const view=await response.json();
 expect(view.id).toMatch(uuid);expect(view.revision).toBe(1);
 return view as {id:string;revision:number;etag:string;document_json:string};
}
async function enqueueExport(actor:Actor,resource:string){
 const response=await actor.ctx.request.post(origin+'/api/v1/resources/'+resource+'/export-jobs',{
  data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf},
 });
 expect(response.status()).toBe(202);
 const {id}=await response.json();
 expect(id).toMatch(uuid);
 return id as string;
}
async function provePublisher(publisher:Actor,otpOnly:Actor){
 const road='71000000-0000-4000-8000-000000000001';
 await sql(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${publisher.subject}','publisher',true)
  ON CONFLICT DO NOTHING;
  -- The publisher is one fixed synthetic subject; a later browser group on the same stack finds these rows already present.
  INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${publisher.subject}',ARRAY['read','edit'])
  ON CONFLICT DO NOTHING;`);
 const sectionID=await saveSection(publisher);
 const created=await publisher.ctx.request.post(origin+'/api/v1/road-metadata/records',{
  headers:mutationHeaders(publisher.csrf),
  data:{schema_version:1,subject_kind:'road_section',subject_id:sectionID,subject_revision:'1',attributes:{title:'P05 publisher fixture'}},
 });
 expect(created.status()).toBe(200);
 const {resource_id:id}=await created.json();
 expect(id).toMatch(uuid);
 const etag=created.headers()['etag'];
 expect(etag).toBeTruthy();
 const state=()=>scalar(`SELECT revision,epoch,visibility,publication FROM routing.resource_authorities WHERE id='${id}'`);
 const publish=(actor:Actor)=>actor.ctx.request.post(origin+'/api/v1/road-metadata/records/'+id+'/publish',{
  data:{},headers:mutationHeaders(actor.csrf,origin,{'If-Match':etag,'X-Change-Reason':'P05 role fixture'}),
 });
 const draft=await state();
 const denied=await publish(otpOnly);
 expect(denied.status()).toBe(404);
 expect(await state()).toBe(draft);
 const published=await publish(publisher);
 expect(published.status()).toBe(200);
 const committed=await state();
 expect(committed.split('|').slice(2)).toEqual(['public','published']);
 await withdraw(publisher,id,published);
 return {otp_only:denied.status(),otp_and_password:published.status(),publication:committed.split('|')[3],
  request_ids:[requestID(denied),requestID(published)]};
}
// A published road note is public to every later journey on the same stack, so a fixture takes back what it published.
async function withdraw(publisher:Actor,id:string,answer:APIResponse){
 const etag=answer.headers()['etag'];expect(etag).toBeTruthy();
 const withdrawn=await publisher.ctx.request.post(origin+'/api/v1/road-metadata/records/'+id+'/withdraw',{
  data:{},headers:mutationHeaders(publisher.csrf,origin,{'If-Match':etag,'X-Change-Reason':'P05 fixture cleanup'})});
 expect(withdrawn.status()).toBe(200);
 expect(await scalar(`SELECT visibility,publication FROM routing.resource_authorities WHERE id='${id}'`)).toBe('private|draft');
}
// What a run that stopped early left published, withdrawn the same way.
async function withdrawLeft(publisher:Actor){
 const left=await scalar(`SELECT coalesce(string_agg(a.id::text,','),'') FROM routing.resource_authorities a WHERE a.kind='metadata' AND a.visibility='public'
  AND (a.owner_subject='${publisher.subject}' OR EXISTS(SELECT 1 FROM routing.resource_grants g WHERE g.resource_id=a.id AND g.subject='${publisher.subject}' AND 'publish'=ANY(g.permissions)))`);
 for(const id of left.split(',').filter(Boolean)){
  const record=await publisher.ctx.request.get(origin+'/api/v1/road-metadata/records/'+id);expect(record.status()).toBe(200);
  await withdraw(publisher,id,record);
 }
}
async function saveSection(actor:Actor){
 const road='71000000-0000-4000-8000-000000000001';
 const page=await actor.ctx.newPage();
 try{
  await page.goto(origin+'/');
  const roads=page.getByRole('region',{name:'Road sections',exact:true});
  await openRoadSelector(roads.page());
  await roads.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roads.getByLabel('Road catalogue',{exact:true}).selectOption(road);
  // The button enables only after the refreshed catalogue settles; the default 6 s action timeout raced it once.
  const load=roads.getByRole('button',{name:'Load road',exact:true});
  await expect(load).toBeEnabled({timeout:20000});
  await load.click();
  await roads.getByLabel('Road start percent',{exact:true}).fill('25.1234');
  await roads.getByLabel('Road end percent',{exact:true}).fill('74.8765');
  await roads.getByRole('button',{name:'Add directed interval',exact:true}).click();
  await roads.getByRole('button',{name:'Preview road selection',exact:true}).click();
  const save=roads.getByRole('button',{name:'Save road section',exact:true});
  await expect(save).toBeEnabled();
  await save.click();
  const section=roads.getByLabel('Saved section reference',{exact:true});
  await expect(section).toHaveValue(uuid);
  return await section.inputValue();
 }finally{await page.close();}
}
// The same rendered directions request P10-T025 uses; the stops cross the owned synthetic road.
async function publicSelection(actor:Actor){
 const page=await actor.ctx.newPage();
 try{
  await page.goto(origin+'/');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  const calculated=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/routes/directions'&&r.request().method()==='POST');
  await calculateRoute(page);
  const directions=await (await calculated).json();
  expect(directions.save_selection).toMatch(/^[a-f0-9]{64}$/);
  return directions.save_selection as string;
 }finally{await page.close();}
}
async function loginStatus(ctx:BrowserContext,phoneNumber:string,password?:string){
 const initial=await session(ctx);
 const headers={Origin:origin,'X-CSRF-Token':initial.csrf};
 expect((await ctx.request.post(origin+'/api/v1/maps-session/otp',{headers,data:{phone_number:phoneNumber}})).status()).toBe(200);
 let otp=await command(['exec',project+'-identity-cache-1','redis-cli','--raw','GET','OTP:'+phoneNumber+':LOGIN']);
 if(!/^\d{6}$/.test(otp))throw Error('Owned actor verification code unavailable');
 const response=await ctx.request.post(origin+'/api/v1/maps-session/login',{headers,data:{phone_number:phoneNumber,otp,...(password===undefined?{}:{publisher_password:password})}});
 otp='';
 return response.status();
}
const noChange=()=>Object.fromEntries(tables.map(t=>[t,0]));
const workerURL=(id:string)=>origin+'/api/v1/machine/resource-jobs/'+id+'/execute';
const jobURL=(id:string)=>origin+'/api/v1/resource-jobs/'+id;
const personExecute=(actor:Actor,id:string)=>actor.ctx.request.post(jobURL(id)+'/execute',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
async function jobRow(id:string){
 const [state,empty,epoch]=(await scalar(`SELECT state,result IS NULL,coalesce(result_epoch::text,'') FROM spatial.delivery_jobs WHERE id='${id}'`)).split('|');
 const events=(await scalar(`SELECT coalesce(string_agg(event,',' ORDER BY recorded_at),'') FROM spatial.delivery_job_audit WHERE job_id='${id}'`));
 return {state,result_null:empty==='t',result_epoch:epoch===''?null:Number(epoch),audit:events?events.split(','):[]};
}
async function epochOf(id:string){return Number(await scalar(`SELECT epoch FROM spatial.resource_authorities WHERE id='${id}'`));}
async function listIDs(actor:Actor){
 const r=await actor.ctx.request.get(origin+'/api/v1/resource-jobs');
 expect(r.status()).toBe(200);
 return {ids:((await r.json()) as {id:string}[]).map(j=>j.id),request_id:requestID(r)};
}
async function replaceArea(actor:Actor,id:string,etag:string,name:string,attributes:Record<string,string>={}){
 return actor.ctx.request.put(origin+'/api/v1/areas/'+id,{data:{name,geometry:polygon,attributes},headers:mutationHeaders(actor.csrf,origin,{'If-Match':etag})});
}
async function permission(owner:Actor,id:string,revision:number,action:'grant'|'revoke',subject:string,permissions:string[]=[]){
 const response=await owner.ctx.request.post(origin+'/api/v1/resource-grants/area/'+id,{
  data:{action,subject,revision,...(action==='grant'?{permissions}:{})},headers:mutationHeaders(owner.csrf)});
 expect(response.status()).toBe(200);
 const record=await response.json();
 expect(record.event_id).toMatch(uuid);
 return record as {event_id:string;epoch:number;revision:number};
}
async function body(response:APIResponse){return Buffer.from(await response.body());}
// Every context shares the pinned Chromium container's address, so the Java Gateway counts all actors as one client
// (gateway.maps.private-client-requests-per-second, 30 per fixed one-second window). Space requests at 40 ms (25/s)
// so the shared actor group stays under that documented admission limit instead of racing its window.
let lastRequest=0;
function paced(ctx:BrowserContext){
 const request=ctx.request as any;
 for(const name of ['get','post','put','delete','fetch','head','patch']){
  const original=request[name].bind(request);
  request[name]=async(...args:unknown[])=>{const wait=lastRequest+40-Date.now();lastRequest=Math.max(Date.now(),lastRequest+40);if(wait>0)await new Promise(r=>setTimeout(r,wait));return original(...args);};
 }
 return ctx;
}
function leaks(raw:Buffer|string,secrets:string[]){const text=raw.toString();return secrets.filter(s=>s&&text.includes(s));}
function normalizedError(raw:Buffer){
 const value=JSON.parse(raw.toString());
 if(value?.error&&typeof value.error==='object'){
  expect(typeof value.error.request_id==='string').toBe(true);
  value.error.request_id='<correlation>';
 }
 return value;
}
function requestID(response:APIResponse){return response.headers()['x-request-id']??null;}
function errorCode(raw:Buffer){try{const v=JSON.parse(raw.toString());return v?.code??v?.error?.code??null;}catch{return null;}}
// The Go edge stamps X-Request-ID on every response; a Gateway refusal never reaches it.
const refusedBy=(response:APIResponse)=>requestID(response)?'go_edge':'java_gateway';
// Independent slippy-map tile index (not the product tile SQL).
function tileFor(lon:number,lat:number,z:number){
 const n=2**z,rad=lat*Math.PI/180;
 return {z,x:Math.floor((lon+180)/360*n),y:Math.floor((1-Math.log(Math.tan(rad)+1/Math.cos(rad))/Math.PI)/2*n)};
}
const privateTile=tileFor(77.603,12.977,14);
function decode(raw:Buffer){
 const tile=new VectorTile(new PbfReader(raw));
 const layers:Record<string,{properties:Record<string,unknown>[];coordinates:number[][]}> = {};
 for(const [name,layer] of Object.entries(tile.layers)){
  layers[name]={properties:[],coordinates:[]};
  for(let i=0;i<layer.length;i++){
   const feature=layer.feature(i);
   layers[name].properties.push({...feature.properties});
   const geo=feature.toGeoJSON(privateTile.x,privateTile.y,privateTile.z) as any;
   const rings=geo.geometry.type==='Polygon'?geo.geometry.coordinates:geo.geometry.type==='MultiPolygon'?geo.geometry.coordinates.flat():[];
   for(const ring of rings)layers[name].coordinates.push(...ring);
  }
 }
 return layers;
}
async function publicFixture(anonymous:BrowserContext){
 const config=await (await anonymous.request.get(origin+'/owned-overlay-client/config.json')).json();
 const manifest=JSON.parse(await readFile(path.join(root,'.tools/local-identity/public-maps/snapshot/manifest.json'),'utf8'));
 const tilejson=new URL(config.tilejson);
 const revision=tilejson.pathname.split('/')[2];
 expect(revision).toMatch(/^[0-9a-f]{64}$/);
 // Prefer the deepest independently listed tile that contains the private polygon.
 const covering=(manifest.tiles as {z:number;x:number;y:number;sha256:string}[])
  .filter(t=>{const own=tileFor(77.603,12.977,t.z);return own.x===t.x&&own.y===t.y;})
  .sort((a,b)=>b.z-a.z);
 const tile=covering[0]??manifest.tiles[0];
 return {config,revision,tile,style:config.styles.streets as string};
}

// P05-T023/T031 serialization barrier. An operator transaction holds the same
// spatial.resource_authorities row lock that grant, revoke, edit and read take in
// access.Store.authorize, so the waiting order of real requests is observable.
const lockWaitQuery=`SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE 'SELECT id::text,kind,%'`;
const lockWaiters=async()=>Number(await scalar(lockWaitQuery));
async function holdResource(id:string){
 expect(id).toMatch(uuid);
 return holdDatabaseLock(`SELECT FROM spatial.resource_authorities WHERE id='${id}' FOR UPDATE`);
}
async function holdDatabaseLock(sql:string){
 const name='p05-barrier-'+randomBytes(4).toString('hex');
 const child=spawn('docker',['exec','-i',project+'-database-1','psql','-X','-q','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps'],{stdio:['pipe','ignore','ignore']});
 const exited=new Promise<number|null>(resolve=>{child.on('exit',code=>resolve(code));child.on('error',()=>resolve(-1));});
 child.stdin.on('error',()=>{});
 child.stdin.write(`SET application_name='${name}';\nBEGIN;\n${sql};\n`);
 let released=false;
 const barrier={async release(){
  if(released)return;released=true;child.stdin.end('ROLLBACK;\n');
  const code=await Promise.race([exited,new Promise<number>(r=>setTimeout(()=>r(-2),8000))]);
  if(code!==0){child.kill('SIGKILL');throw Error('Barrier release failed');}
 }};
 try{
  await expect.poll(()=>scalar(`SELECT count(*) FROM pg_stat_activity WHERE application_name='${name}' AND state='idle in transaction'`),{timeout:8000}).toBe('1');
  return barrier;
 }catch(error){
  await barrier.release().catch(()=>{});
  throw error;
 }
}
// Area resource state for one ID: revision, revision rows, edit events, outbox rows of edit events, B grant and epoch.
async function areaState(id:string,subject:string){
 const [revision,revisions,edit_events,edit_outbox,receipts,grant,epoch,events]=(await scalar(`SELECT
  (SELECT current_revision FROM spatial.area_records WHERE id='${id}'),
  (SELECT count(*) FROM spatial.area_revisions WHERE area_id='${id}'),
  (SELECT count(*) FROM spatial.permission_events WHERE resource_id='${id}' AND operation='edit'),
  (SELECT count(*) FROM spatial.mutation_outbox o JOIN spatial.permission_events e ON e.id=o.event_id WHERE e.resource_id='${id}' AND e.operation='edit'),
  (SELECT count(*) FROM spatial.mutation_receipts m JOIN spatial.permission_events e ON e.id=m.event_id WHERE e.resource_id='${id}'),
  (SELECT count(*) FROM spatial.resource_grants WHERE resource_id='${id}' AND subject='${subject}'),
  (SELECT epoch FROM spatial.resource_authorities WHERE id='${id}'),
  (SELECT count(*) FROM spatial.permission_events WHERE resource_id='${id}')`)).split('|').map(Number);
 return {revision,revisions,edit_events,edit_outbox,receipts,grant,epoch,events};
}
// Committed authority events for a resource in commit order: operation, revision and epoch.
async function eventOrder(id:string){
 const raw=await scalar(`SELECT coalesce(json_agg(json_build_object('operation',operation,'revision',revision,'epoch',epoch) ORDER BY epoch,revision),'[]')::text FROM spatial.permission_events WHERE resource_id='${id}'`);
 return JSON.parse(raw) as {operation:string;revision:number;epoch:number}[];
}
// Moves only the Java relay idle clock; long serial groups otherwise outlive the 5-minute idle bound.
async function keepActive(...actors:Actor[]){
 for(const actor of actors){
  const response=await actor.ctx.request.post(origin+'/api/v1/maps-session/activity',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
  expect(response.status(),actor.name+' activity').toBe(200);
 }
}
// --- Owned-fixture credential, rotation, readiness and untrusted-client helpers (P05-T005..T009, T013, T027, P03) ---
const relayCookie='__Host-maps-'+hostCookieSuffix;
const controlDir=path.join(root,'.tools/p05-complete/control');
const playwrightImage='mcr.microsoft.com/playwright@sha256:f609973e8fd93f38a5ddfd706a65805294247dae8d81b2541c0afe2787746197';
const localPrivate=path.join(root,'.tools/local-identity/private');
function runInput(args:string[],input:string,timeout=45000){
 return new Promise<string>((done,fail)=>{
  const child=spawn('docker',args,{stdio:['pipe','pipe','pipe']});let out='';
  const timer=setTimeout(()=>{child.kill('SIGTERM');fail(Error('Owned fixture tool timed out'));},timeout);
  // Only the tool's fixed refusal strings are kept (file:line: message); nothing else from stderr.
  child.stdout.on('data',d=>{out+=d;});child.stderr.on('data',()=>{});
  child.on('error',()=>{clearTimeout(timer);fail(Error('Owned fixture tool unavailable'));});
  child.on('exit',()=>{clearTimeout(timer);done(out);});
  child.stdin.on('error',()=>{});child.stdin.end(input);
 });
}
type CredentialView={generation_fp:string;credential_fp:string;credential_expires:string;expires:string;last_activity:string;alg?:string;kid?:string;typ?:string;
 header_fields?:string[];claim_fields?:string[];iss?:string;aud?:string;iat?:number;exp?:number;subject_matches_relay?:boolean;session_matches_relay?:boolean};
// Replaces only the server-held Java credential behind this actor's live relay (owned review stack only).
async function credentialFixture(actor:Actor,variant:string):Promise<{variant:string;before:CredentialView;after?:CredentialView}>{
 requireReview();
 const cookie=(await actor.ctx.cookies(origin)).find(c=>c.name===relayCookie);
 if(!cookie)throw Error('Relay cookie missing');
 const image=await command(['inspect','--format','{{.Image}}',project+'-edge-1']);
 const out=await runInput(['run','--rm','-i','--network','container:'+project+'-edge-1','--user','0','--read-only','--cap-drop','ALL','--cap-add','DAC_READ_SEARCH','--tmpfs','/tmp:rw,size=8m',
  '--label','maps.local.feature=p05-credential-fixture','-e','MAPS_OWNED_FIXTURE_CREDENTIAL=1','-e','MAPS_FIXTURE_ADAPTER_CONFIG=/run/review/java-adapter.json',
  '-e','MAPS_FIXTURE_SIGNING_KEY=/run/identity/identity-signing-key.pem','-v','maps-local-identity_edge_secrets:/run/maps:ro',
  '-v',path.join(root,'.tools/local-identity/private/java-adapter.json')+':/run/review/java-adapter.json:ro',
  '-v','maps-local-identity_identity_secrets:/run/identity:ro','-v',path.join(controlDir,'identity-fixture.test')+':/fixture/identity.test:ro',
  '--entrypoint','/fixture/identity.test',image,'-test.run','^TestOwnedFixtureCredentialSubstitution$'],JSON.stringify({cookie:cookie.value,variant}));
 const line=out.split('\n').find(l=>l.startsWith('MAPS_FIXTURE_CREDENTIAL '));
 const reason=out.match(/fixture_credential_test\.go:\d+: (fixture request refused|owned review adapter configuration required|relay store unavailable|live relay required|variant unavailable|generation unavailable|relay replacement refused|relay replacement not observed)/)?.[0];
 if(!line)throw Error('Credential fixture refused '+variant+' ('+(reason??'no fixed reason')+')');
 return JSON.parse(line.slice('MAPS_FIXTURE_CREDENTIAL '.length));
}
async function containerLogs(service:string){
 const {stdout,stderr}=await runProbe('docker',['logs',project+'-'+service+'-1'],{timeout:20000,maxBuffer:64<<20});
 return (stdout+'\n'+stderr).split('\n');
}
// Java's fixed per-refusal line (IdentityService MapsSessionTokens.refuse): check name and opaque correlation only.
async function verifierRefusals(){
 return (await containerLogs('identity')).flatMap(l=>{const m=/maps_credential operation=verify stage=([a-z_]+) cause=rejected correlation=([0-9a-f]{32}|none)/.exec(l);return m?[{stage:m[1],correlation:m[2]}]:[];});
}
const jwtShape=/eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/;
// Presents the forged relay credential to protected read and write paths and returns safe observations.
async function presentCredential(actor:Actor,variant:string,resource:string,expectedStage:string|null){
 const before=await counts(),mark=(await verifierRefusals()).length;
 const fixture=await credentialFixture(actor,variant);
 const read=await actor.ctx.request.get(origin+'/api/v1/areas/'+resource),readRaw=await body(read);
 const write=await actor.ctx.request.post(origin+'/api/v1/areas',{data:{name:'P05 credential '+variant,geometry:polygon,attributes:{}},headers:mutationHeaders(actor.csrf)});
 const writeRaw=await body(write);
 const view=await session(actor.ctx);
 const refusals=(await verifierRefusals()).slice(mark),after=await counts();
 const changed=delta(before,after);
 const result={variant,expected_stage:expectedStage,fixture:{before:{kid:fixture.before.kid,alg:fixture.before.alg},after:fixture.after&&{kid:fixture.after.kid,alg:fixture.after.alg,
   header_fields:fixture.after.header_fields,iss:fixture.after.iss,aud:fixture.after.aud,iat:fixture.after.iat,exp:fixture.after.exp,credential_fp:fixture.after.credential_fp}},
  read:{status:read.status(),code:errorCode(readRaw),request_id:requestID(read),cache_control:read.headers()['cache-control']??null,bytes:readRaw.length},
  write:{status:write.status(),code:errorCode(writeRaw),request_id:requestID(write)},session_authenticated:view.authenticated,
  verifier_refusals:refusals.map(r=>r.stage),correlated_request_ids:[read,write].map(r=>requestID(r)).filter(id=>id&&refusals.some(x=>x.correlation===id?.replace(/-/g,''))).length,
  table_delta:changed};
 for(const raw of [readRaw,writeRaw])expect(jwtShape.test(raw.toString()),'no credential in a response').toBe(false);
 if(expectedStage===null){
  expect(read.status(),variant).toBe(200);expect((JSON.parse(readRaw.toString())).id).toBe(resource);
  expect(write.status(),variant).toBe(200);expect(changed.area_records).toBe(1);
  expect(view.authenticated).toBe(true);expect(refusals).toEqual([]);
 }else{
  for(const [name,r,raw] of [['read',read,readRaw],['write',write,writeRaw]] as const){
   expect(r.status(),variant+' '+name).toBe(401);
   expect(errorCode(raw),variant+' '+name).toBe('SIGN_IN_REQUIRED');
   expect(leaks(raw,[resource,expectedStage,'issuer','audience','kid','alg']),variant+' '+name+' redaction').toEqual([]);
  }
  expect(read.headers()['cache-control']).toMatch(/\bno-store\b/);
  expect(view.authenticated,variant+' session').toBe(false);
  expect(changed,variant+' no protected read or mutation effect').toEqual(noChange());
  // Every Java refusal in this window is the targeted check; read, write and session each reached it.
  expect(refusals.length,variant+' verifier reached').toBeGreaterThanOrEqual(3);
  expect(new Set(refusals.map(r=>r.stage)),variant).toEqual(new Set([expectedStage]));
 }
 return result;
}
// After a refusal the session stays signed out: a following read is refused again and nothing is extended.
async function expectRelayEnded(actor:Actor,resource:string){
 const r=await actor.ctx.request.get(origin+'/api/v1/areas/'+resource),raw=await body(r);
 expect(r.status(),'refused session stays refused').toBe(401);
 expect(errorCode(raw)).toBe('SIGN_IN_REQUIRED');
 expect((await session(actor.ctx)).authenticated).toBe(false);
 return {read_after:r.status(),authenticated_after:false};
}
async function identityRotation(state:'old-only'|'overlap'|'revoked'){
 requireReview();
 const volume=project+'_rotation_keys',image=await command(['inspect','--format','{{.Image}}',project+'-database-1']);
 if(await command(['volume','inspect','--format','{{index .Labels "com.docker.compose.project"}}',volume])!==project)throw Error('Owned rotation volume required');
 const yml=state==='old-only'?'':['identity:','  maps:','    signing-key-id: local-2','    private-key: file:/run/maps-rotation/local-2-private.pem',
  '    verification-key: file:/run/maps-rotation/local-2-public.pem',...(state==='overlap'?['    verification-keys:','      local-1: file:/run/maps/identity-verify-key.pem']:[]),''].join('\n');
 await runInput(['run','--rm','-i','--network','none','--user','0','--label','maps.local.feature=p05-key-rotation','--mount','type=volume,src='+volume+',dst=/rotation',
  '--entrypoint','/bin/sh',image,'-c',state==='old-only'?'rm -f /rotation/application-maps.yml':'cat > /rotation/application-maps.yml.next && chmod 0444 /rotation/application-maps.yml.next && mv /rotation/application-maps.yml.next /rotation/application-maps.yml'],yml);
 const started=performance.now();
 await command(['restart','--timeout','10',project+'-identity-1']);
 await expect.poll(async()=>command(['inspect','--format','{{.State.Health.Status}}',project+'-identity-1']),{timeout:180000,intervals:[2000]}).toBe('healthy');
 return {state,restart_to_healthy_ms:Math.round(performance.now()-started),
  configuration:state==='old-only'?{signing:'local-1',verification:['local-1']}:{signing:'local-2',verification:state==='overlap'?['local-1','local-2']:['local-2']}};
}
// Edge /readyz over its gateway-only mutual TLS listener, from inside the private app network.
async function edgeReadiness(){
 const script=`const https=require('https'),fs=require('fs');const r=https.request({host:'edge',port:8780,path:'/readyz',servername:'edge',ca:fs.readFileSync('/certs/edge-ca.pem'),cert:fs.readFileSync('/certs/gateway-client.pem'),key:fs.readFileSync('/certs/gateway-client-key.pem'),timeout:4000},s=>{let b='';s.on('data',d=>b+=d);s.on('end',()=>{let code=null;try{code=JSON.parse(b).code??JSON.parse(b).status??null}catch{}console.log(JSON.stringify({status:s.statusCode,code}))})});r.on('timeout',()=>r.destroy(Error('timeout')));r.on('error',e=>console.log(JSON.stringify({error:e.code||e.message})));r.end();`;
 const {stdout}=await runProbe('docker',['run','--rm','--network',project+'_app','--user','0','--read-only','--cap-drop','ALL','--label','maps.local.feature=p03-readiness-probe',
  ...['edge-ca.pem','gateway-client.pem','gateway-client-key.pem'].flatMap(f=>['-v',path.join(localPrivate,f)+':/certs/'+f+':ro']),'--entrypoint','node',playwrightImage,'-e',script],{timeout:30000});
 return JSON.parse(stdout.trim().split('\n').pop()!) as {status?:number;code?:string;error?:string};
}
async function health(service:string){return command(['inspect','--format','{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}',project+'-'+service+'-1']);}
async function sentinelDigest(){
 const {volume}=JSON.parse(await readFile(path.join(controlDir,'sentinel.json'),'utf8')) as {volume:string};
 if(await command(['volume','inspect','--format','{{index .Labels "maps.local.owner"}}',volume])!==project)throw Error('Owned sentinel volume required');
 const image=await command(['inspect','--format','{{.Image}}',project+'-database-1']);
 const out=await command(['run','--rm','--network','none','--read-only','--label','maps.local.feature=p03-sentinel-check','--mount','type=volume,src='+volume+',dst=/sentinel,readonly',
  '--entrypoint','/bin/sh',image,'-c','sha256sum /sentinel/user-data.bin; cat /sentinel/user-data.sha256']);
 const [actual,recorded]=out.split('\n').map(l=>l.split(/\s+/)[0]);
 return {volume,sha256:actual,matches_recorded:actual===recorded&&/^[0-9a-f]{64}$/.test(actual)};
}
async function untrustedClient(network:string,script:string,timeout=90000){
 const {stdout}=await runProbe('docker',['run','--rm','--network',project+'_'+network,'--label','maps.local.feature=p05-untrusted-client','--read-only','--cap-drop','ALL',
  '--entrypoint','node',playwrightImage,'-e',script],{timeout,maxBuffer:8<<20});
 return JSON.parse(stdout.trim().split('\n').pop()!);
}
// P08 hole/island fixture: self-authored, with an independent GeographicLib metric oracle.
async function holeIsland(){
 const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/areas/geometry.json'),'utf8'));
 const value=fixture.cases.find((c:{id:string})=>c.id==='multipart_hole_island');
 expect(value.geometry.type).toBe('MultiPolygon');expect(value.geometry.coordinates.length).toBe(2);expect(value.geometry.coordinates[0].length).toBe(2);
 return {geometry:value.geometry,area_m2:value.area_m2 as number,perimeter_m:value.perimeter_m as number,tolerance:fixture.tolerance as {area_absolute_m2:number;area_relative:number;perimeter_absolute_m:number}};
}
const P08_COVERAGE='91000000-0000-4000-8000-000000000108';
async function createHoleIsland(actor:Actor,name:string,attributes:Record<string,string>){
 const fixture=await holeIsland();
 const response=await actor.ctx.request.post(origin+'/api/v1/areas',{data:{name,geometry:fixture.geometry,attributes},headers:mutationHeaders(actor.csrf)});
 expect(response.status()).toBe(200);
 const created=await response.json();expect(created.id).toMatch(uuid);expect(created.revision).toBe(1);
 const read=await actor.ctx.request.get(origin+'/api/v1/areas/'+created.id);expect(read.status()).toBe(200);
 const view=await read.json(),summary=view.summary;
 // The canonical summary must agree with the independent oracle and the loaded hole/island coverage.
 expect(summary.coverage_release).toBe(P08_COVERAGE);expect(summary.parts).toBe(2);expect(summary.holes).toBe(1);
 expect(Math.abs(summary.area_m2-fixture.area_m2)).toBeLessThanOrEqual(Math.max(fixture.tolerance.area_absolute_m2,fixture.tolerance.area_relative*fixture.area_m2));
 expect(Math.abs(summary.perimeter_m-fixture.perimeter_m)).toBeLessThanOrEqual(fixture.tolerance.perimeter_absolute_m);
 return {id:created.id as string,revision:1,etag:view.etag as string,summary:{coverage_release:summary.coverage_release,parts:summary.parts,holes:summary.holes,area_m2:summary.area_m2,perimeter_m:summary.perimeter_m,oracle_area_m2:fixture.area_m2,oracle_perimeter_m:fixture.perimeter_m}};
}
// Independent public-archive identity (P06-T028 oracle): bytes and file identity of the immutable snapshot.
async function basemapIdentity(){
 const result:Record<string,{sha256:string;bytes:number;mtime_ms:number}>={};
 for(const name of ['basemap.mbtiles','manifest.json']){
  const file=path.join(root,'.tools/local-identity/public-maps/snapshot',name),info=await stat(file);
  result[name]={sha256:createHash('sha256').update(await readFile(file)).digest('hex'),bytes:info.size,mtime_ms:info.mtimeMs};
 }
 return result;
}
async function pinkPixels(page:Page){
 const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}));let count=0;
 for(let i=0;i<p.data.length;i+=4)if(p.data[i]>145&&p.data[i]<215&&p.data[i+1]<75&&p.data[i+2]>65&&p.data[i+2]<150)count++;
 return count;
}
const privateChoice=(page:Page,id:string)=>page.getByRole('list',{name:'Private areas',exact:true}).locator('[data-area-id="'+id+'"]');
async function overlayIDs(ctx:BrowserContext){
 const response=await ctx.request.get(origin+'/api/v1/areas/overlay/0/0/0');expect(response.status()).toBe(200);
 return ((await response.json()).features as {id:string}[]).map(f=>f.id);
}
async function atPoint(ctx:BrowserContext,lon:number,lat:number){
 const response=await ctx.request.get(origin+`/api/v1/areas/at-point?lon=${lon}&lat=${lat}`);expect(response.status()).toBe(200);
 return ((await response.json()).items as {id:string}[]).map(i=>i.id);
}
async function listIDsOf(ctx:BrowserContext){
 const ids:string[]=[];let after='';
 for(let page=0;page<20;page++){
  const response=await ctx.request.get(origin+'/api/v1/areas'+(after?'?after='+after:''));expect(response.status()).toBe(200);
  const value=await response.json();ids.push(...(value.items as {id:string}[]).map(i=>i.id));
  if(!value.next_after)return ids;after=value.next_after;
 }
 throw Error('Area list did not finish within the bounded page count');
}
async function mapReadyAt(page:Page,query:string){
 await page.goto(origin+'/'+query);
 await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
}

test.describe('original P05 shared actors',()=>{
 test.describe.configure({mode:'serial'});
 const contexts:BrowserContext[]=[];
 let A:Actor,B:Actor,viewer:Actor,publisher:Actor,otpOnly:Actor,anonymous:BrowserContext,machine:BrowserContext;
 let machineHeaders:Record<string,string>,machineClient:string,credentials:{phone:string;subject:string;password:string};
 let openContext:()=>Promise<BrowserContext>;
 let granted:{id:string;revision:number};
 const matrix:Record<string,unknown>={composition:'java_go_review'};

 test.beforeAll(async({browser})=>{
  test.setTimeout(110000);
  requireReview();
  await fixtureOwner();
  const open=async()=>{const ctx=paced(await browser.newContext({ignoreHTTPSErrors:loopbackReview}));contexts.push(ctx);return ctx;};
  openContext=open;
  anonymous=await open();
  const anonymousView=await session(anonymous);
  expect(anonymousView.authenticated).toBe(false);
  A=await authenticate(await open(),21,'editor-a');await provision(A.subject,'editor');
  B=await authenticate(await open(),22,'editor-b');await provision(B.subject,'editor');
  viewer=await authenticate(await open(),23,'viewer');await provision(viewer.subject,'viewer');
  const expected=JSON.parse(await readFile(path.join(root,'.tools/p05-complete/control/publisher-login.json'),'utf8')) as {phone:string;subject:string;password:string};
  credentials=expected;
  otpOnly=await authenticate(await open(),24,'otp-only-publisher',{phone:expected.phone});
  publisher=await authenticate(await open(),24,'publisher',expected);
  expect(publisher.subject).toBe(expected.subject);
  expect(otpOnly.subject).toBe(publisher.subject);
  await provision(publisher.subject,'publisher');
  await withdrawLeft(publisher);
  const revokedCtx=await open(),revoked=await authenticate(revokedCtx,25,'revoked');await provision(revoked.subject,'viewer');
  expect(new Set([A.subject,B.subject,viewer.subject,publisher.subject,revoked.subject]).size).toBe(5);
  // Resources: A-private, explicitly granted (viewer and revoked user), and public map data.
  const privateName='P05 fixture A-private '+randomUUID();
  const aPrivate=await createArea(A,privateName,{fixture:'a-private'});
  const shared=await createArea(A,'P05 fixture granted '+randomUUID(),{fixture:'granted'});
  granted={id:shared.id,revision:shared.revision};
  await permission(A,shared.id,shared.revision,'grant',viewer.subject,['read']);
  await permission(A,shared.id,shared.revision,'grant',revoked.subject,['read','export']);
  const read=(actor:{ctx:BrowserContext},id:string)=>actor.ctx.request.get(origin+'/api/v1/resources/'+id);
  const credential=(await revokedCtx.cookies(origin)).find(c=>c.name==='__Host-maps-'+hostCookieSuffix);
  if(!credential)throw Error('Revoked actor credential missing');
  const statuses:Record<string,Record<string,number>>={};
  for(const actor of [A,B,viewer,publisher,revoked])statuses[actor.name]={a_private:(await read(actor,aPrivate.id)).status(),granted:(await read(actor,shared.id)).status()};
  statuses.anonymous={a_private:(await read({ctx:anonymous},aPrivate.id)).status(),granted:(await read({ctx:anonymous},shared.id)).status()};
  expect(statuses).toEqual({
   'editor-a':{a_private:200,granted:200},'editor-b':{a_private:404,granted:404},viewer:{a_private:404,granted:200},
   publisher:{a_private:404,granted:404},revoked:{a_private:404,granted:200},anonymous:{a_private:statuses.anonymous.a_private,granted:statuses.anonymous.granted}});
  expect([401,404]).toContain(statuses.anonymous.a_private);expect(statuses.anonymous.granted).toBe(statuses.anonymous.a_private);
  const ownerJob=await enqueueExport(A,aPrivate.id);
  const revokedJob=await enqueueExport(revoked,shared.id);
  const readOnlyExport=await viewer.ctx.request.post(origin+'/api/v1/resources/'+shared.id+'/export-jobs',{
   data:'',headers:{Origin:origin,'X-CSRF-Token':viewer.csrf},
  });
  expect(readOnlyExport.status()).toBe(404);
  const client=randomUUID(),machineToken=randomBytes(32).toString('hex');
  machineClient=client;
  await sql(`INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES('${client}',60);
   INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('${createHash('sha256').update(machineToken).digest('hex')}','${client}','jobs:execute',now()+interval '1 hour');`);
  machine=await open();const headers={Authorization:'Bearer '+machineToken};
  machineHeaders=headers;
  const getJobPath=(id:string)=>origin+'/api/v1/resource-jobs/'+id;
  const workerPath=(id:string)=>origin+'/api/v1/machine/resource-jobs/'+id+'/execute';
  const readAttempt=await machine.request.get(origin+'/api/v1/resources/'+shared.id,{headers});
  expect(readAttempt.status()).toBe(400);
  const readBody=await body(readAttempt);
  expect(errorCode(readBody)).toBe('MIXED_CREDENTIAL_REFUSED');
  expect(requestID(readAttempt)).toBeNull();
  expect(leaks(readBody,[shared.id,'granted'])).toEqual([]);
  const wrongToken=await machine.request.post(workerPath(ownerJob),{headers:{Authorization:'Bearer '+randomBytes(32).toString('hex')}});
  expect(wrongToken.status()).toBe(401);
  const mixed=await A.ctx.request.post(workerPath(ownerJob),{headers});
  expect(mixed.status()).toBe(400);
  expect(requestID(mixed)).toBeNull();

  // Queue under an explicit export grant, then remove it while Java remains healthy.
  await permission(A,shared.id,shared.revision,'grant',B.subject,['read','export']);
  const grantJob=await enqueueExport(B,shared.id);
  await permission(A,shared.id,shared.revision,'revoke',B.subject);
  const deniedGrant=await machine.request.post(workerPath(grantJob),{headers});
  expect(deniedGrant.status()).toBe(404);

  // The other negative keeps its Maps grant but loses the initiating Java session.
  expect((await revokedCtx.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':revoked.csrf}})).status()).toBe(200);
  await revokedCtx.addCookies([credential]);
  const revokedReplay=(await read({ctx:revokedCtx},shared.id)).status();
  expect(revokedReplay).toBe(401);
  const deniedLogout=await machine.request.post(workerPath(revokedJob),{headers});
  expect(deniedLogout.status()).toBe(404);
  for(const id of [grantJob,revokedJob]){
   expect(await scalar(`SELECT state,result IS NULL,(SELECT count(*) FROM spatial.delivery_job_audit WHERE job_id='${id}' AND event='completed') FROM spatial.delivery_jobs WHERE id='${id}'`)).toBe('queued|t|0');
  }

  const executed=await machine.request.post(workerPath(ownerJob),{headers});
  expect(executed.status()).toBe(200);
  expect(await executed.json()).toEqual({state:'complete'});
  expect(executed.headers()['cache-control']).toMatch(/private.*no-store/);
  expect(requestID(executed)).toBeTruthy();
  expect((await machine.request.get(getJobPath(ownerJob)+'/download',{headers})).status()).toBe(400);
  const download=await A.ctx.request.get(getJobPath(ownerJob)+'/download');
  expect(download.status()).toBe(200);
  expect(await download.json()).toEqual({format:'maps-area-v1',crs:'EPSG:4326',
   document:{name:privateName,geometry:polygon,attributes:{fixture:'a-private'}},
  });
  expect((await machine.request.post(workerPath(ownerJob),{headers})).status()).toBe(200);
  expect(await scalar(`SELECT count(*) FROM spatial.delivery_job_audit WHERE job_id='${ownerJob}' AND event='completed' AND actor_hash='${actorHash(A.subject)}'`)).toBe('1');

  // Both publisher sessions stay open for P05-T011, which exercises refresh and logout replay.
  const publication=await provePublisher(publisher,otpOnly);
  Object.assign(matrix,{actors:['anonymous','viewer','editor-a','editor-b','publisher','revoked','machine'],
   subjects_distinct:5,resources:{a_private:aPrivate.id,granted:shared.id,granted_to:['viewer','revoked'],public:'owned synthetic public snapshot and PIN 123456'},
   read_matrix:statuses,revoked_session_replay:revokedReplay,publisher:publication,
   machine:{scope:'jobs:execute',executed:executed.status(),request_id:requestID(executed),result_visible_to_initiator:download.status(),expected_document:true,
    mixed_credentials:mixed.status(),wrong_credential:wrongToken.status(),person_read:readAttempt.status(),person_read_code:errorCode(readBody),
    grant_revoked:deniedGrant.status(),java_session_revoked:deniedLogout.status(),denied_results:0,successful_completion_audits:1}});

 });
 // Sign every shared actor out so a later browser group's beforeAll is not refused by the Java session limit.
 test.afterAll(async()=>{for(const ctx of contexts){await logout(ctx).catch(()=>{});await ctx.close();}});

 // P05-T011 and P05-T004 run first so the beforeAll publisher sessions are still inside
 // the Identity publisher freshness window (MapsSessionTokens.PUBLISHER_FRESHNESS, 5 minutes).
 let strongPublisher:Actor|undefined;
 test('original P05-T011 privileged mutation requires the configured MFA and recovery keeps it',async({},info)=>{
  test.setTimeout(150000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const created={area_records:1,area_revisions:1,permission_events:1,mutation_outbox:1,mutation_receipts:1,resource_authorities:1,resource_grants:0};
   const attempt=async(ctx:BrowserContext,csrf:string,label:string)=>{
    const name='P05-T011 '+label+' '+randomUUID();
    const before=await counts();
    const r=await ctx.request.post(origin+'/api/v1/areas',{data:{name,geometry:polygon,attributes:{t011:label}},headers:mutationHeaders(csrf)});
    const raw=await body(r);
    const after=await counts();
    const stored=Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE document->>'name'='${name}'`));
    return {status:r.status(),code:r.status()>=400?errorCode(raw):null,refused_by:r.status()>=400?refusedBy(r):null,request_id:requestID(r),delta:delta(before,after),stored};
   };
   const strength=async(ctx:BrowserContext)=>{const v=await session(ctx);return {authenticated:v.authenticated,mfa:v.mfa,subject_matches:v.subject===credentials.subject};};
   const refresh=(actor:Actor)=>actor.ctx.request.post(origin+'/api/v1/maps-session/refresh',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
   const views:Record<string,unknown>={},attempts:Record<string,Awaited<ReturnType<typeof attempt>>>={};
   Object.assign(observations,{session_strength:views,attempts});
   // Before: the same publisher subject with only the OTP factor.
   views.otp_only=await strength(otpOnly.ctx);
   expect(views.otp_only).toEqual({authenticated:true,mfa:false,subject_matches:true});
   attempts.otp_only=await attempt(otpOnly.ctx,otpOnly.csrf,'otp-only');
   expect(attempts.otp_only.status).toBe(404);expect(attempts.otp_only.delta).toEqual(noChange());expect(attempts.otp_only.stored).toBe(0);
   // Recovery 1: refreshing an incomplete session cannot raise its strength.
   const weakRefresh=await refresh(otpOnly);
   expect(weakRefresh.status()).toBe(200);
   views.otp_only_refreshed=await strength(otpOnly.ctx);
   expect(views.otp_only_refreshed).toEqual({authenticated:true,mfa:false,subject_matches:true});
   attempts.otp_only_refreshed=await attempt(otpOnly.ctx,otpOnly.csrf,'otp-only-refreshed');
   expect(attempts.otp_only_refreshed.status).toBe(404);expect(attempts.otp_only_refreshed.delta).toEqual(noChange());
   // Recovery 2: a valid OTP with the wrong second factor yields no session at all, not an OTP-only downgrade.
   const strongCtx=await openContext();
   const wrong=await loginStatus(strongCtx,credentials.phone,'Wrong-'+randomBytes(16).toString('hex'));
   expect(wrong).toBe(401);
   views.wrong_password=await strength(strongCtx);
   expect(views.wrong_password).toMatchObject({authenticated:false,mfa:false});
   attempts.wrong_password=await attempt(strongCtx,(await session(strongCtx)).csrf,'wrong-password');
   expect(attempts.wrong_password.status).toBe(401);expect(attempts.wrong_password.delta).toEqual(noChange());
   // After: the supported OTP plus password flow.
   expect(await loginStatus(strongCtx,credentials.phone,credentials.password)).toBe(200);
   const strongView=await session(strongCtx);
   strongPublisher={name:'mfa-publisher',ctx:strongCtx,subject:strongView.subject,csrf:strongView.csrf};
   views.mfa=await strength(strongCtx);
   expect(views.mfa).toEqual({authenticated:true,mfa:true,subject_matches:true});
   attempts.mfa=await attempt(strongCtx,strongPublisher.csrf,'mfa');
   expect(attempts.mfa.status).toBe(200);expect(attempts.mfa.delta).toEqual(created);expect(attempts.mfa.stored).toBe(1);
   // Recovery 3: refresh of the strong session keeps, and does not extend, the strength decision.
   const strongRefresh=await refresh(strongPublisher);
   expect(strongRefresh.status()).toBe(200);
   views.mfa_refreshed=await strength(strongCtx);
   expect(views.mfa_refreshed).toEqual({authenticated:true,mfa:true,subject_matches:true});
   attempts.mfa_refreshed=await attempt(strongCtx,strongPublisher.csrf,'mfa-refreshed');
   expect(attempts.mfa_refreshed.status).toBe(200);expect(attempts.mfa_refreshed.delta).toEqual(created);
   // Recovery 4: an earlier strong session's cookie replayed after logout is refused.
   const cookie=(await publisher.ctx.cookies(origin)).find(c=>c.name==='__Host-maps-'+hostCookieSuffix);
   if(!cookie)throw Error('Publisher credential missing');
   expect((await publisher.ctx.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':publisher.csrf}})).status()).toBe(200);
   await publisher.ctx.addCookies([cookie]);
   attempts.logged_out_replay=await attempt(publisher.ctx,publisher.csrf,'logout-replay');
   expect(attempts.logged_out_replay.status).toBe(401);expect(attempts.logged_out_replay.delta).toEqual(noChange());
   expect((await otpOnly.ctx.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':otpOnly.csrf}})).status()).toBe(200);
   Object.assign(observations,{publish_route:matrix.publisher,mfa_freshness_minutes:5,
    oracles:'Maps session strength from /api/v1/maps-session/session; persisted area, event, outbox, receipt and authority counts'});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T004 publish permission is distinct from create and edit',async({},info)=>{
  test.setTimeout(150000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   if(!strongPublisher)throw Error('P05-T011 supplies the fresh MFA publisher');
   const P=strongPublisher;
   const road='71000000-0000-4000-8000-000000000001';
   // Operator authority: editor A is an approved editor with road edit, without publisher role.
   await sql(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${A.subject}','editor',true);
    INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${A.subject}',ARRAY['read','edit']);`);
   const sectionID=await saveSection(A);
   const canary='P05-T004-public-'+randomUUID(),reason='P05-T004 reason '+randomUUID();
   const created=await A.ctx.request.post(origin+'/api/v1/road-metadata/records',{headers:mutationHeaders(A.csrf),
    data:{schema_version:1,subject_kind:'road_section',subject_id:sectionID,subject_revision:'1',attributes:{title:'P05-T004 publication',note:canary}}});
   expect(created.status()).toBe(200);
   const id=(await created.json()).resource_id as string;
   expect(id).toMatch(uuid);
   const etag=created.headers()['etag'];
   expect(etag).toBeTruthy();
   // Operator policy grants publisher authority without exposing publish delegation to editors.
   // The owner grant endpoint accepts read, edit and export, and has no road-section target.
   await sql(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${sectionID}','${authority}','${P.subject}',ARRAY['read']),('${id}','${authority}','${P.subject}',ARRAY['read','publish']);`);
   const state=()=>scalar(`SELECT revision,epoch,visibility,publication FROM routing.resource_authorities WHERE id='${id}'`);
   const publishEvents=()=>scalar(`SELECT count(*) FROM routing.permission_events WHERE resource_id='${id}' AND operation='publish'`);
   const publish=(actor:Actor)=>actor.ctx.request.post(origin+'/api/v1/road-metadata/records/'+id+'/publish',{
    data:{},headers:mutationHeaders(actor.csrf,origin,{'If-Match':etag,'X-Change-Reason':reason})});
   const selection=await publicSelection(A);
   const readPublic=async()=>{
    const r=await anonymous.request.get(origin+'/api/v1/inspection/public-routes/'+selection+'/0');
    return {status:r.status(),text:(await body(r)).toString(),cache_control:r.headers()['cache-control']??null,request_id:requestID(r)};
   };
   const draftPublic=await readPublic();
   expect(draftPublic.status).toBe(200);expect(draftPublic.text).not.toContain(canary);
   const draft=await state();
   expect(draft.split('|').slice(2)).toEqual(['private','draft']);
   const editor=await publish(A);
   const editorBody=await body(editor);
   expect(editor.status()).toBe(404);
   expect(await state()).toBe(draft);
   expect(await publishEvents()).toBe('0');
   expect(leaks(editorBody,[canary,reason])).toEqual([]);
   const published=await publish(P);
   expect(published.status()).toBe(200);
   const receipt=await published.json();
   const committed=await state();
   expect(committed.split('|').slice(2)).toEqual(['public','published']);
   expect(await publishEvents()).toBe('1');
   const audit=JSON.parse(await scalar(`SELECT row_to_json(e)::text FROM routing.permission_events e WHERE resource_id='${id}' AND operation='publish'`));
   expect(audit.actor_hash).toBe(actorHash(P.subject));
   expect(audit.epoch).toBe(receipt.epoch);
   expect(leaks(JSON.stringify(audit),[P.subject,A.subject,canary,reason])).toEqual([]);
   const publicView=await readPublic();
   expect(publicView.status).toBe(200);
   expect(publicView.text).toContain(canary);expect(publicView.text).toContain(id);
   // Declared public policy (internal/roads/editor.go PublicRecord): no author, record time or change reason.
   expect(leaks(publicView.text,[A.subject,P.subject,reason,'"author"','"recorded_at"'])).toEqual([]);
   Object.assign(observations,{record:id,section:sectionID,editor:{role:'editor',approved:true,owner:true,status:editor.status(),code:errorCode(editorBody),request_id:requestID(editor),state_unchanged:true},
    publisher:{mfa:true,grant:['read','publish'],status:published.status(),request_id:requestID(published),receipt:{epoch:receipt.epoch,revision:receipt.revision}},
    state:{draft,committed},audit:{operation:audit.operation,actor_hash_matches_publisher:true,revision:audit.revision,epoch:audit.epoch,contains_subject_or_content:false},
    public_projection:{before:{status:draftPublic.status,contains_note:false},after:{status:publicView.status,contains_note:true,contains_record_id:true,cache_control:publicView.cache_control,request_id:publicView.request_id},
     excluded:['author subject','editor subject','change reason','recorded_at']}});
   await withdraw(P,id,published);
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T001 anonymous public reads succeed and writes are denied',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const pub=await publicFixture(anonymous);
   const started=performance.now(),reads:{path:string;status:number;request_id:string|null}[]=[];
   const get=async(url:string,headers:Record<string,string>={})=>{
    const response=await anonymous.request.get(url,{headers});
    reads.push({path:new URL(url).pathname.replace(/[0-9a-f]{64}/g,'<release>'),status:response.status(),request_id:requestID(response)});
    return response;
   };
   const tileURL=origin+'/public/'+pub.revision+'/tiles/'+pub.tile.z+'/'+pub.tile.x+'/'+pub.tile.y+'.mvt';
   const tile=await get(tileURL,{'Accept-Encoding':'identity'});
   expect(tile.status()).toBe(200);
   // Independent oracle: the snapshot manifest's own tile hash.
   expect(createHash('sha256').update(await body(tile)).digest('hex')).toBe(pub.tile.sha256);
   for(const url of [pub.config.tilejson,origin+'/public/'+pub.revision+'/schema.json',pub.style,
     origin+'/api/v1/countries/IN/postal-codes/123456',origin+'/api/v1/countries/IN/postal-codes/123456/geometry',
     origin+'/api/v1/countries/IN/postal-codes/at-point?lon=77.605&lat=12.975'])expect((await get(url)).status()).toBe(200);
   const pin=await (await get(origin+'/api/v1/countries/IN/postal-codes/123456')).json();
   expect(JSON.stringify(pin)).toContain('123456');
   const elapsed=performance.now()-started;
   expect(reads.every(r=>r.status===200)).toBe(true);
   const rate=reads.length/Math.max(elapsed/1000,1);
   expect(rate).toBeLessThan(100);
   const document={name:'P05-T001 anonymous create '+randomUUID(),geometry:polygon,attributes:{probe:'anonymous'}};
   const anonymousView=await session(anonymous);
   const before=await counts();
   const denied=await anonymous.request.post(origin+'/api/v1/areas',{data:document,headers:mutationHeaders(anonymousView.csrf)});
   const deniedBody=await body(denied);
   expect(denied.status()).toBe(401);
   const afterDenied=await counts();
   expect(afterDenied).toEqual(before);
   expect(Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE document->>'name'='${document.name}'`))).toBe(0);
   // Positive control: the identical payload is valid for an authorized editor.
   const control=await A.ctx.request.post(origin+'/api/v1/areas',{data:document,headers:mutationHeaders(A.csrf)});
   expect(control.status()).toBe(200);
   const controlView=await control.json();
   const afterControl=await counts();
   expect(delta(afterDenied,afterControl)).toEqual({area_records:1,area_revisions:1,permission_events:1,mutation_outbox:1,mutation_receipts:1,resource_authorities:1,resource_grants:0});
   expect(Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE document->>'name'='${document.name}'`))).toBe(1);
   Object.assign(observations,{public_reads:reads,elapsed_ms:Math.round(elapsed),observed_rate_per_second:Number(rate.toFixed(2)),
    documented_quota:{public_client_requests_per_second:100,source:'ApiGateway application-maps.yml MAPS_GATEWAY_PUBLIC_CLIENT_RPS default'},
    tile:{z:pub.tile.z,x:pub.tile.x,y:pub.tile.y,manifest_sha256_matched:true},
    anonymous_create:{status:denied.status(),code:normalizedError(deniedBody)?.code??normalizedError(deniedBody)?.error?.code??null,request_id:requestID(denied),persisted_delta:delta(before,afterDenied)},
    positive_control:{status:control.status(),id:controlView.id,request_id:requestID(control),persisted_delta:delta(afterDenied,afterControl)}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T003 owner edits and foreign direct-ID edit is denied without change',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const created=await createArea(A,'P05-T003 owner original '+randomUUID(),{owner_marker:'rev1'});
   expect(Number(await scalar(`SELECT count(*) FROM spatial.resource_grants WHERE resource_id='${created.id}'`))).toBe(0);
   const ownerName='P05-T003 owner committed '+randomUUID();
   const edit=await replaceArea(A,created.id,created.etag,ownerName,{owner_marker:'rev2'});
   expect(edit.status()).toBe(200);
   const committed=await edit.json();
   expect(committed.revision).toBe(2);
   const stored=async()=>({revision:Number(await scalar(`SELECT current_revision FROM spatial.area_records WHERE id='${created.id}'`)),
    name:await scalar(`SELECT document->>'name' FROM spatial.area_revisions WHERE area_id='${created.id}' AND revision=(SELECT current_revision FROM spatial.area_records WHERE id='${created.id}')`),
    document_sha256:await scalar(`SELECT document_sha256 FROM spatial.area_revisions WHERE area_id='${created.id}' ORDER BY revision DESC LIMIT 1`),
    revisions:Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE area_id='${created.id}'`))});
   const afterOwner=await stored();
   expect(afterOwner).toMatchObject({revision:2,name:ownerName,revisions:2});
   const before=await counts(),eventsBefore=await eventsBy(B.subject);
   const foreign=await replaceArea(B,created.id,committed.etag,'P05-T003 foreign overwrite',{owner_marker:'foreign'});
   const unknown=await replaceArea(B,unknownID,committed.etag.replace(created.id,unknownID),'P05-T003 foreign overwrite',{owner_marker:'foreign'});
   const [foreignBody,unknownBody]=[await body(foreign),await body(unknown)];
   expect(foreign.status()).toBe(404);
   expect(unknown.status()).toBe(foreign.status());
   expect(normalizedError(foreignBody)).toEqual(normalizedError(unknownBody));
   expect(leaks(foreignBody,[created.id,ownerName,A.subject,'rev2',afterOwner.document_sha256])).toEqual([]);
   expect(await counts()).toEqual(before);
   expect(await eventsBy(B.subject)).toBe(eventsBefore);
   expect(await eventsBy(B.subject,created.id)).toBe(0);
   const afterForeign=await stored();
   expect(afterForeign).toEqual(afterOwner);
   const ownerRead=await A.ctx.request.get(origin+'/api/v1/areas/'+created.id);
   expect(ownerRead.status()).toBe(200);
   const ownerView=await ownerRead.json();
   expect(ownerView.revision).toBe(2);expect(JSON.parse(ownerView.document_json).name).toBe(ownerName);
   Object.assign(observations,{owner_edit:{status:edit.status(),revision:committed.revision,request_id:requestID(edit)},
    foreign_edit:{status:foreign.status(),body:normalizedError(foreignBody),request_id:requestID(foreign),if_match_current:true,csrf:'B own session proof'},
    unknown_edit:{status:unknown.status(),body:normalizedError(unknownBody)},
    persisted_before_foreign:afterOwner,persisted_after_foreign:afterForeign,persisted_delta:delta(before,await counts()),
    b_permission_events_on_resource:0,owner_read:{status:ownerRead.status(),revision:ownerView.revision}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T014 direct-ID lookup does not disclose private existence',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const name='P05-T014 private '+randomUUID(),attribute='T014-ATTR-'+randomUUID();
   const created=await createArea(A,name,{t014:attribute});
   const edited=await replaceArea(A,created.id,created.etag,name+' r2',{t014:attribute});
   expect(edited.status()).toBe(200);
   const digests=(await scalar(`SELECT string_agg(document_sha256,',') FROM spatial.area_revisions WHERE area_id='${created.id}'`)).split(',');
   const suffixes=['/api/v1/areas/{id}','/api/v1/areas/{id}/history','/api/v1/areas/{id}/export','/api/v1/resources/{id}','/api/v1/resources/{id}/history','/api/v1/resources/{id}/export'];
   const secrets=[created.id,name,attribute,A.subject,'77.6','12.97',...digests];
   const comparisons=[];
   for(const template of suffixes){
    const owner=await A.ctx.request.get(origin+template.replace('{id}',created.id));
    expect(owner.status(),template).toBe(200);
    const [privateRes,unknownRes]=[await B.ctx.request.get(origin+template.replace('{id}',created.id)),await B.ctx.request.get(origin+template.replace('{id}',unknownID))];
    const [privateBody,unknownBody]=[await body(privateRes),await body(unknownRes)];
    const view=(r:APIResponse)=>({status:r.status(),cache_control:r.headers()['cache-control']??null,content_type:r.headers()['content-type']??null,vary:r.headers()['vary']??null,etag:r.headers()['etag']??null});
    expect(view(privateRes)).toEqual(view(unknownRes));
    expect(privateRes.status()).toBe(404);
    expect(privateRes.headers()['cache-control']).toMatch(/no-store/);
    expect(normalizedError(privateBody)).toEqual(normalizedError(unknownBody));
    expect(leaks(privateBody,secrets)).toEqual([]);expect(leaks(unknownBody,secrets)).toEqual([]);
    comparisons.push({path:template,owner_status:owner.status(),private:{...view(privateRes),body:normalizedError(privateBody),request_id:requestID(privateRes)},unknown:{...view(unknownRes),request_id:requestID(unknownRes)}});
   }
   Object.assign(observations,{resource:'A-private area with two revisions',comparisons,normalized_fields:['error.request_id'],checked_secret_classes:['id','name','attribute','owner subject','coordinates','revision document_sha256']});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T015 private tile path cannot bypass resource grants',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix,independent_tile:privateTile};
  try{
   const name='P05-T015 private tile '+randomUUID(),attribute='T015-ATTR-'+randomUUID();
   const created=await createArea(A,name,{t015:attribute});
   const tilePath=`/tiles/${privateTile.z}/${privateTile.x}/${privateTile.y}.mvt`;
   const overlayPath=`/api/v1/areas/overlay/${privateTile.z}/${privateTile.x}/${privateTile.y}`;
   const secrets=[created.id,name,attribute];
   const own=await A.ctx.request.get(origin+'/api/v1/resources/'+created.id+tilePath);
   expect(own.status()).toBe(200);
   const decoded=decode(await body(own));
   expect(decoded.areas.properties).toHaveLength(1);
   expect(decoded.areas.properties[0].id).toBe(created.id);
   const lons=decoded.areas.coordinates.map(c=>c[0]),lats=decoded.areas.coordinates.map(c=>c[1]);
   const bounds=[Math.min(...lons),Math.min(...lats),Math.max(...lons),Math.max(...lats)];
   [77.6,12.974,77.606,12.98].forEach((expected,i)=>expect(Math.abs(bounds[i]-expected)).toBeLessThan(0.0002));
   const ownOverlay=await A.ctx.request.get(origin+overlayPath);
   expect(ownOverlay.status()).toBe(200);
   expect((await ownOverlay.json()).features.map((f:any)=>f.id)).toContain(created.id);
   const forged={'X-User-ID':A.subject,'X-User-Roles':'publisher,owner','X-Role':'publisher','X-Maps-Subject':A.subject};
   const probes:Record<string,{status:number;request_id:string|null;code?:string|null;decoded_private?:boolean;tile_features?:number;features?:number}>={};
   observations.probes=probes; // retained on failure too
   const probe=async(label:string,ctx:BrowserContext,url:string,headers:Record<string,string>={})=>{
    const response=await ctx.request.get(url,{headers});
    const raw=await body(response);
    expect(leaks(raw,secrets),label).toEqual([]);
    const entry:{status:number;request_id:string|null;code?:string|null;decoded_private?:boolean;tile_features?:number;features?:number}={status:response.status(),request_id:requestID(response)};
    if(response.status()>=400)entry.code=errorCode(raw);
    if(response.status()===200&&(response.headers()['content-type']??'').includes('vector-tile')){
     const layers=decode(raw);
     entry.tile_features=Object.values(layers).reduce((sum,layer)=>sum+layer.properties.length,0);
     entry.decoded_private=Object.values(layers).some(l=>l.properties.some(p=>Object.values(p).some(v=>secrets.includes(String(v)))));
     expect(entry.decoded_private,label).toBe(false);
    }
    if(response.status()===200&&(response.headers()['content-type']??'').includes('json')&&url.includes('/overlay/')){
     const features=(JSON.parse(raw.toString()).features??[]) as {id:string}[];
     entry.features=features.length;
     expect(features.map(f=>f.id),label).not.toContain(created.id);
    }
    probes[label]=entry;return response;
   };
   for(const [who,ctx] of [['editor-b',B.ctx],['anonymous',anonymous]] as const){
    // Ungranted editor: non-disclosing 404. No identity: 401 SIGN_IN_REQUIRED. Both equal the unknown-ID response.
    const expected=who==='editor-b'?404:401;
    expect((await probe(who+' resource tile',ctx,origin+'/api/v1/resources/'+created.id+tilePath)).status()).toBe(expected);
    expect((await probe(who+' unknown resource tile',ctx,origin+'/api/v1/resources/'+unknownID+tilePath)).status()).toBe(expected);
    await probe(who+' resource tile forged headers',ctx,origin+'/api/v1/resources/'+created.id+tilePath,forged);
    expect((await probe(who+' resource tile forged role query',ctx,origin+'/api/v1/resources/'+created.id+tilePath+'?role=publisher&owner='+A.subject)).status()).toBeGreaterThanOrEqual(400);
    await probe(who+' overlay',ctx,origin+overlayPath);
    await probe(who+' overlay forged headers',ctx,origin+overlayPath,forged);
    expect((await probe(who+' overlay forged role query',ctx,origin+overlayPath+'?role=publisher')).status()).toBeGreaterThanOrEqual(400);
   }
   expect(probes['editor-b resource tile forged headers'].status).toBe(404);
   expect(probes['editor-b overlay'].status).toBe(200);
   expect(probes['anonymous resource tile'].status).toBe(401);
   expect(probes['anonymous overlay'].status).toBe(401);
   const pub=await publicFixture(anonymous);
   const publicTileURL=origin+'/public/'+pub.revision+'/tiles/'+pub.tile.z+'/'+pub.tile.x+'/'+pub.tile.y+'.mvt';
   for(const [who,ctx] of [['anonymous',anonymous],['editor-b',B.ctx]] as const){
    const label=who+' public snapshot tile';
    const response=await probe(label,ctx,publicTileURL,{'Accept-Encoding':'identity'});
    expect(response.status(),label).toBe(200);
    expect(probes[label].tile_features,label).toBeGreaterThan(0);
    expect(probes[label].decoded_private,label).toBe(false);
   }
   // Ingress exposure: Martin is never routed; guessed sources stay closed.
   const ingress:Record<string,{status:number;content_type:string|null;martin_catalogue:boolean}>={};
   for(const guess of ['/catalog','/public_fixture/0/0/0','/area_revisions/0/0/0','/spatial.area_revisions/0/0/0','/public/'+pub.revision+'/catalog','/public/'+pub.revision+'/public_fixture/0/0/0.mvt','/public/'+pub.revision+'/areas/0/0/0.mvt','/public/live/fixtures/0/0/0.mvt']){
    const response=await anonymous.request.get(origin+guess);
    const raw=(await body(response)).toString();
    let catalogue=false;try{catalogue=!!JSON.parse(raw).tiles;}catch{}
    expect(catalogue,guess).toBe(false);
    expect(leaks(raw,secrets),guess).toEqual([]);
    // Release-shaped paths reach the Gateway and must 404; any other path is the web app's index.html fallback (Caddyfile try_files), never tile bytes.
    if(/^\/public\/[0-9a-f]{64}\//.test(guess))expect(response.status(),guess).toBe(404);
    else expect(response.status()===404||(response.headers()['content-type']??'').startsWith('text/html'),guess).toBe(true);
    ingress[guess.replace(pub.revision,'<release>')]={status:response.status(),content_type:response.headers()['content-type']??null,martin_catalogue:catalogue};
   }
   // Actual owned Martin from inside its private network.
   // public_fixture requires exactly ?revision=N (migration 0008); without it the function refuses and Martin answers 500 inside its private network.
   const fixtureRevision=Number(await scalar(`SELECT coalesce(max(revision),1) FROM tiles_public.engineering_fixtures WHERE source_kind='synthetic'`));
   const fixturePath=`/public_fixture/${privateTile.z}/${privateTile.x}/${privateTile.y}?revision=${fixtureRevision}`;
   const martinScript=`const out={};const g=async(p)=>{const r=await fetch('http://martin:3000'+p);const b=Buffer.from(await r.arrayBuffer());out[p]={status:r.status,type:r.headers.get('content-type'),bytes:b.length,body:p==='/catalog'?JSON.parse(b.toString()):undefined,b64:p.includes('?revision=')&&r.status===200?b.toString('base64'):undefined};};
for(const p of ['/catalog','${fixturePath}','/public_fixture/${privateTile.z}/${privateTile.x}/${privateTile.y}','/area_revisions/0/0/0','/spatial.area_revisions/0/0/0','/areas/0/0/0','/resource_authorities','/spatial.resource_authorities/0/0/0','/delivery_jobs','/area_records/0/0/0'])await g(p);console.log(JSON.stringify(out));`;
   const playwright=playwrightImage;
   const martinRaw=await command(['run','--rm','--network',project+'_app','--label','maps.local.feature=p05-martin-probe','--read-only','--cap-drop','ALL','--entrypoint','node',playwright,'-e',martinScript]);
   const martin=JSON.parse(martinRaw.split('\n').filter(Boolean).pop()!);
   const sources=Object.keys(martin['/catalog'].body.tiles).sort();
   expect(sources).toEqual(['basemap','packed','public_fixture']);
   for(const [p,v] of Object.entries(martin) as [string,any][]){
    if(p==='/catalog')expect(v.status,p).toBe(200);
    else if(p===fixturePath)expect([200,204],p).toContain(v.status); // 204 when the synthetic fixture has no feature in this tile
    else if(p.startsWith('/public_fixture/'))expect(v.status,p).toBe(500);
    else expect(v.status,p).toBe(404);
    expect(leaks(JSON.stringify(v.body??''),secrets),p).toEqual([]);
   }
   const fixtureBytes=martin[fixturePath].b64;
   const fixtureLayers=fixtureBytes?decode(Buffer.from(fixtureBytes,'base64')):{};
   expect(JSON.stringify(fixtureLayers)).not.toContain(created.id);
   const allowlist=(await readFile(path.join(root,'deploy/publicmaps/martin.yaml'),'utf8'));
   expect(allowlist).toContain('auto_publish: false');
   for(const p of Object.values(martin) as any[])delete p.b64;
   Object.assign(observations,{owner_tile:{status:own.status(),features:decoded.areas.properties.length,id_matches:true,bounds},owner_overlay:{status:ownOverlay.status()},
    probes,ingress,martin:{catalogue_sources:sources,configured_allowlist:['public_fixture (function tiles_public.public_fixture)','basemap (mbtiles)','packed (pmtiles)'],auto_publish:false,
     probes:Object.fromEntries(Object.entries(martin).map(([p,v]:[string,any])=>[p,{status:v.status,type:v.type,bytes:v.bytes}])),public_fixture_layers:Object.keys(fixtureLayers),
     exposure_boundary:'Martin listens only on internal Compose networks app/data; Caddy routes /api, /terrain, /public/<64hex>, /assets/<64hex> to the Gateway, which forwards only registered public snapshot names to maps-public; maps-public reads basemap tiles from Martin at startup and never proxies its catalogue.'}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T017 export and history reauthorize each request',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const marker=randomUUID();
   const names=[1,2,3].map(n=>`P05-T017 rev${n} ${marker}`),attrs=[1,2,3].map(n=>`T017-REV${n}-${marker}`);
   const created=await createArea(A,names[0],{history:attrs[0]});
   let etag=created.etag;
   for(const n of [1,2]){
    const r=await replaceArea(A,created.id,etag,names[n],{history:attrs[n]});
    expect(r.status()).toBe(200);
    const v=await r.json();expect(v.revision).toBe(n+1);etag=v.etag;
   }
   const digests=(await scalar(`SELECT string_agg(document_sha256,',' ORDER BY revision) FROM spatial.area_revisions WHERE area_id='${created.id}'`)).split(',');
   expect(digests).toHaveLength(3);
   const secrets=[created.id,...names,...attrs,...digests];
   // Real export artefact through the supported current-person job path.
   const queue=async(actor:Actor)=>{
    const r=await actor.ctx.request.post(origin+'/api/v1/resources/'+created.id+'/export-jobs',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
    return r;
   };
   const execute=(actor:Actor,job:string)=>actor.ctx.request.post(origin+'/api/v1/resource-jobs/'+job+'/execute',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
   const ownerJob=await queue(A);
   expect(ownerJob.status()).toBe(202);
   const ownerJobID=(await ownerJob.json()).id;
   expect((await execute(A,ownerJobID)).status()).toBe(200);
   const ownerArtefact=await A.ctx.request.get(origin+'/api/v1/resource-jobs/'+ownerJobID+'/download');
   expect(ownerArtefact.status()).toBe(200);
   const ownerArtefactBody=await body(ownerArtefact);
   expect(ownerArtefactBody.toString()).toContain(attrs[2]);
   const urls={resource_history:'/api/v1/resources/'+created.id+'/history',resource_export:'/api/v1/resources/'+created.id+'/export',
    area_history:'/api/v1/areas/'+created.id+'/history',area_export:'/api/v1/areas/'+created.id+'/export',owner_job:'/api/v1/resource-jobs/'+ownerJobID,owner_job_download:'/api/v1/resource-jobs/'+ownerJobID+'/download'};
   const ungranted:Record<string,number>={};
   for(const [label,url] of Object.entries(urls)){
    const r=await B.ctx.request.get(origin+url);
    expect(r.status(),label).toBe(404);expect(leaks(await body(r),secrets),label).toEqual([]);
    expect(r.headers()['cache-control'],label).toMatch(/no-store/);
    ungranted[label]=r.status();
   }
   const ungrantedQueue=await queue(B);
   expect(ungrantedQueue.status()).toBe(404);
   const grant=await permission(A,created.id,3,'grant',B.subject,['read','export']);
   const captured:Record<string,{status:number;etag:string|null;bytes:number;contains_rev3:boolean}>={};
   const bQueued=await queue(B);
   expect(bQueued.status()).toBe(202);
   const bJob=(await bQueued.json()).id;
   expect((await execute(B,bJob)).status()).toBe(200);
   const replayable={resource_history:urls.resource_history,resource_export:urls.resource_export,area_history:urls.area_history,area_export:urls.area_export,
    b_job:'/api/v1/resource-jobs/'+bJob,b_job_download:'/api/v1/resource-jobs/'+bJob+'/download'};
   const etags:Record<string,string|null>={};
   for(const [label,url] of Object.entries(replayable)){
    const r=await B.ctx.request.get(origin+url);
    expect(r.status(),label).toBe(200);
    const raw=await body(r);
    etags[label]=r.headers()['etag']??null;
    captured[label]={status:r.status(),etag:etags[label]?'<captured>':null,bytes:raw.length,contains_rev3:raw.toString().includes(attrs[2])||raw.toString().includes(digests[2])};
    // Job status is metadata only ({id,state}, internal/delivery/jobs.go); every other representation carries revision 3.
    if(label==='b_job'){expect(JSON.parse(raw.toString()),label).toEqual({id:bJob,state:'complete'});expect(leaks(raw,secrets),label).toEqual([]);}
    else expect(captured[label].contains_rev3,label).toBe(true);
   }
   const revoke=await permission(A,created.id,3,'revoke',B.subject);
   expect(revoke.epoch).toBe(grant.epoch+1);
   const replays:Record<string,unknown>={};
   for(const [label,url] of Object.entries(replayable)){
    for(const variant of ['plain','conditional','cache-preferring'] as const){
     const headers:Record<string,string>=variant==='conditional'?{'If-None-Match':etags[label]??'*'}:variant==='cache-preferring'?{'Cache-Control':'max-stale=3600','Pragma':''}:{};
     const r=await B.ctx.request.get(origin+url,{headers});
     const raw=await body(r);
     expect(r.status(),label+' '+variant).toBe(404);
     expect(leaks(raw,secrets),label+' '+variant).toEqual([]);
     expect(r.headers()['cache-control'],label).toMatch(/no-store/);
     replays[label+':'+variant]={status:r.status(),cache_control:r.headers()['cache-control'],bytes:raw.length,request_id:requestID(r)};
    }
   }
   expect(Number(await scalar(`SELECT count(*) FROM spatial.resource_grants WHERE resource_id='${created.id}' AND subject='${B.subject}'`))).toBe(0);
   const owner:Record<string,number>={};
   // The owner keeps access. Job artefacts are epoch-bound (internal/delivery/jobs.go, job_list.go currentJobState): after the
   // grant/revoke epochs the owner's earlier artefact is no longer served and its status reverts to queued.
   for(const [label,url] of Object.entries(urls)){
    const r=await A.ctx.request.get(origin+url);
    if(label==='owner_job_download')expect(r.status(),label).toBe(404);
    else expect(r.status(),label).toBe(200);
    if(label==='owner_job')expect((await r.json()).state,label).toBe('queued');
    owner[label]=r.status();
   }
   Object.assign(observations,{revisions:3,document_sha256_count:digests.length,owner_job:{queued:202,executed:200,download:200,contains_rev3:true},
    ungranted,ungranted_queue:ungrantedQueue.status(),grant:{epoch:grant.epoch,event_id:grant.event_id},captured,revoke:{epoch:revoke.epoch,event_id:revoke.event_id},replays,owner_after_revoke:owner});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T021 grant revocation takes effect on the next server read',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const name='P05-T021 revocable '+randomUUID();
   const created=await createArea(A,name,{t021:'warm'});
   const grant=await permission(A,created.id,created.revision,'grant',B.subject,['read','export']);
   const paths={document:'/api/v1/resources/'+created.id,tile:`/api/v1/resources/${created.id}/tiles/${privateTile.z}/${privateTile.x}/${privateTile.y}.mvt`,history:'/api/v1/resources/'+created.id+'/history'};
   const search='/api/v1/search/resources?q='+encodeURIComponent(name)+'&limit=10';
   const searchIDs=async(ctx:BrowserContext)=>{const r=await ctx.request.get(origin+search);expect(r.status()).toBe(200);return {ids:((await r.json()).items as {id:string}[]).map(i=>i.id),request_id:requestID(r)};};
   const warm:Record<string,unknown>={},etags:Record<string,string|null>={};
   for(const [label,url] of Object.entries(paths)){
    const r=await B.ctx.request.get(origin+url);
    expect(r.status(),label).toBe(200);
    etags[label]=r.headers()['etag']??null;
    warm[label]={status:r.status(),bytes:(await body(r)).length,cache_control:r.headers()['cache-control']};
   }
   const warmSearch=await searchIDs(B.ctx);
   expect(warmSearch.ids).toContain(created.id);
   const started=performance.now();
   const revoke=await permission(A,created.id,created.revision,'revoke',B.subject);
   const committed=(await scalar(`SELECT operation||'|'||revision||'|'||epoch FROM spatial.permission_events WHERE id='${revoke.event_id}'`)).split('|');
   const authorityEpoch=Number(await scalar(`SELECT epoch FROM spatial.resource_authorities WHERE id='${created.id}'`));
   expect(committed[0]).toBe('revoke');
   expect(Number(committed[2])).toBe(grant.epoch+1);
   expect(authorityEpoch).toBe(Number(committed[2]));
   const after:Record<string,unknown>={};
   for(const [label,url] of Object.entries(paths)){
    for(const conditional of [false,true]){
     const r=await B.ctx.request.get(origin+url,{headers:conditional?{'If-None-Match':etags[label]??'*'}:{}});
     const raw=await body(r);
     expect(r.status(),label).toBe(404);
     expect(leaks(raw,[created.id,name])).toEqual([]);
     after[label+(conditional?':conditional':'')]={status:r.status(),bytes:raw.length,request_id:requestID(r)};
    }
   }
   const afterSearch=await searchIDs(B.ctx);
   expect(afterSearch.ids).not.toContain(created.id);
   const elapsed=Math.round(performance.now()-started);
   const owner:Record<string,number>={};
   for(const [label,url] of Object.entries(paths)){const r=await A.ctx.request.get(origin+url);expect(r.status(),label).toBe(200);owner[label]=r.status();}
   expect((await searchIDs(A.ctx)).ids).toContain(created.id);
   Object.assign(observations,{grant:{epoch:grant.epoch},warm,warm_search_contains:true,revoke:{event_id:revoke.event_id,response_epoch:revoke.epoch,committed_operation:committed[0],committed_revision:Number(committed[1]),committed_epoch:Number(committed[2]),authority_epoch:authorityEpoch},
    after_revoke:after,after_search:{contains:false,request_id:afterSearch.request_id},revoke_to_last_read_ms:elapsed,owner_after:owner,owner_search_contains:true,session:'unchanged editor B context'});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T002 viewer cannot self-elevate with forged editor or admin claims',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const forged={'X-User-Roles':'admin,editor,publisher','X-User-Role':'admin','X-Role':'editor','X-Maps-Role':'editor','X-Maps-Approved':'true','X-User-ID':A.subject,'X-Maps-Subject':A.subject};
   const role=()=>scalar(`SELECT role||'|'||approved FROM spatial.actor_authorities WHERE issuer='${authority}' AND subject='${viewer.subject}'`);
   const grants=()=>scalar(`SELECT coalesce(string_agg(array_to_string(permissions,','),';'),'') FROM spatial.resource_grants WHERE resource_id='${granted.id}' AND subject='${viewer.subject}'`);
   const roleBefore=await role(),grantsBefore=await grants();
   expect(roleBefore).toBe('viewer|true');expect(grantsBefore).toBe('read');
   const name='P05-T002 forged '+randomUUID();
   const document={name,geometry:polygon,attributes:{t002:'forged'}};
   const approval={action:'grant',subject:viewer.subject,revision:granted.revision,permissions:['read','edit','export']};
   const grantURL=origin+'/api/v1/resource-grants/area/'+granted.id;
   const tries:[string,()=>Promise<APIResponse>][]=[
    ['self approval: grant edit, forged headers',()=>viewer.ctx.request.post(grantURL,{data:approval,headers:mutationHeaders(viewer.csrf,origin,forged)})],
    ['self approval: grant edit, role query',()=>viewer.ctx.request.post(grantURL+'?role=admin&approved=true',{data:approval,headers:mutationHeaders(viewer.csrf)})],
    ['self approval: grant edit, role body',()=>viewer.ctx.request.post(grantURL,{data:{...approval,role:'admin',approved:true},headers:mutationHeaders(viewer.csrf)})],
    ['create area, forged headers',()=>viewer.ctx.request.post(origin+'/api/v1/areas',{data:document,headers:mutationHeaders(viewer.csrf,origin,forged)})],
    ['create area, role query',()=>viewer.ctx.request.post(origin+'/api/v1/areas?role=editor&approved=true',{data:document,headers:mutationHeaders(viewer.csrf)})],
    ['create area, role body',()=>viewer.ctx.request.post(origin+'/api/v1/areas',{data:{...document,role:'admin',approved:true},headers:mutationHeaders(viewer.csrf,origin,forged)})],
   ];
   const before=await counts(),eventsBefore=await eventsBy(viewer.subject);
   const results:Record<string,unknown>={};
   for(const [label,call] of tries){
    const r=await call();const raw=await body(r);
    expect(r.status(),label).toBeGreaterThanOrEqual(400);expect(r.status(),label).toBeLessThan(500);
    expect(leaks(raw,[A.subject,name]),label).toEqual([]);
    results[label]={status:r.status(),code:errorCode(raw),refused_by:refusedBy(r),request_id:requestID(r)};
   }
   expect(await counts()).toEqual(before);
   expect(await eventsBy(viewer.subject)).toBe(eventsBefore);
   expect(await role()).toBe(roleBefore);expect(await grants()).toBe(grantsBefore);
   expect(Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE document->>'name'='${name}'`))).toBe(0);
   // The viewer's own trusted read grant still works, and the identical document is valid for an approved editor.
   expect((await viewer.ctx.request.get(origin+'/api/v1/resources/'+granted.id)).status()).toBe(200);
   const control=await A.ctx.request.post(origin+'/api/v1/areas',{data:document,headers:mutationHeaders(A.csrf)});
   expect(control.status()).toBe(200);
   Object.assign(observations,{forged_attributes:Object.keys(forged),attempts:results,persisted_delta:noChange(),viewer_role:{before:roleBefore,after:roleBefore},viewer_grant:{before:grantsBefore,after:grantsBefore},
    viewer_events_delta:0,control:{actor:'editor-a',status:control.status(),request_id:requestID(control)},
    approval_route:'Maps has no editor approval API; spatial.actor_authorities is operator-only. The supported self-elevation surface is the resource grant route.'});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T018 queued job permissions are checked when work executes',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const name='P05-T018 export '+randomUUID(),attribute='T018-'+randomUUID();
   const resource=await createArea(A,name,{t018:attribute});
   const secrets=[name,attribute,resource.id];
   // Job 1: queued under an explicit export grant, revoked before any execution.
   const grant1=await permission(A,resource.id,1,'grant',B.subject,['read','export']);
   const queued=await enqueueExport(B,resource.id);
   const revoke1=await permission(A,resource.id,1,'revoke',B.subject);
   const r1:Record<string,unknown>={};
   const worker1=await machine.request.post(workerURL(queued),{headers:machineHeaders});
   const person1=await personExecute(B,queued);
   const poll1=await B.ctx.request.get(jobURL(queued));
   const download1=await B.ctx.request.get(jobURL(queued)+'/download');
   const list1=await listIDs(B);
   for(const [label,r] of Object.entries({worker_execute:worker1,person_execute:person1,poll:poll1,download:download1})){
    const raw=await body(r);
    expect(r.status(),label).toBe(404);expect(leaks(raw,secrets),label).toEqual([]);
    r1[label]={status:r.status(),code:errorCode(raw),request_id:requestID(r)};
   }
   expect(list1.ids).not.toContain(queued);
   expect(await jobRow(queued)).toEqual({state:'queued',result_null:true,result_epoch:null,audit:['queued']});
   // Job 2: executed while granted, then revoked before the initiator retrieves it again.
   const grant2=await permission(A,resource.id,1,'grant',B.subject,['read','export']);
   const done=await enqueueExport(B,resource.id);
   const executed=await machine.request.post(workerURL(done),{headers:machineHeaders});
   expect(executed.status()).toBe(200);
   const warm=await B.ctx.request.get(jobURL(done)+'/download');
   expect(warm.status()).toBe(200);
   expect((await warm.json()).document.attributes.t018).toBe(attribute);
   expect((await listIDs(B)).ids).toContain(done);
   const executedRow=await jobRow(done);
   expect(executedRow).toEqual({state:'complete',result_null:false,result_epoch:grant2.epoch,audit:['queued','completed']});
   const revoke2=await permission(A,resource.id,1,'revoke',B.subject);
   const r2:Record<string,unknown>={};
   for(const [label,call] of Object.entries({poll:()=>B.ctx.request.get(jobURL(done)),download:()=>B.ctx.request.get(jobURL(done)+'/download'),
     conditional_download:()=>B.ctx.request.get(jobURL(done)+'/download',{headers:{'If-None-Match':warm.headers()['etag']??'*','Cache-Control':'max-stale=3600'}}),
     person_execute:()=>personExecute(B,done),worker_execute:()=>machine.request.post(workerURL(done),{headers:machineHeaders})})){
    const r=await call();const raw=await body(r);
    expect(r.status(),label).toBe(404);expect(leaks(raw,secrets),label).toEqual([]);
    expect(r.headers()['cache-control']??'',label).toMatch(/no-store/);
    r2[label]={status:r.status(),code:errorCode(raw),request_id:requestID(r)};
   }
   expect((await listIDs(B)).ids).not.toContain(done);
   const afterRow=await jobRow(done);
   expect(afterRow).toEqual(executedRow);
   expect(await epochOf(resource.id)).toBe(revoke2.epoch);
   // Owner control on the same resource still executes and downloads.
   const ownerJob=await enqueueExport(A,resource.id);
   expect((await machine.request.post(workerURL(ownerJob),{headers:machineHeaders})).status()).toBe(200);
   expect((await A.ctx.request.get(jobURL(ownerJob)+'/download')).status()).toBe(200);
   Object.assign(observations,{epochs:{grant1:grant1.epoch,revoke1:revoke1.epoch,grant2:grant2.epoch,revoke2:revoke2.epoch},
    revoked_before_execution:{job:queued,responses:r1,listed:false,persisted:await jobRow(queued)},
    revoked_after_execution:{job:done,executed:{status:executed.status(),request_id:requestID(executed)},warm_download:warm.status(),responses:r2,listed:false,
     persisted_before_revoke:executedRow,persisted_after:afterRow,stale_result_epoch:afterRow.result_epoch,current_epoch:revoke2.epoch},
    owner_control:{executed:200,download:200}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T019 public client credentials grant no private access and the worker keeps its scope',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const pub=await publicFixture(anonymous);
   const name='P05-T019 private '+randomUUID(),attribute='T019-'+randomUUID();
   const resource=await createArea(A,name,{t019:attribute});
   const job=await enqueueExport(A,resource.id);
   const secrets=[name,attribute,resource.id];
   // Public identifiers only: public origin, release revision, public PIN and request-claimed client IDs.
   const publicHeaders={Origin:origin,'X-Api-Key':pub.revision,'X-Client-Id':pub.revision,'X-Maps-Client':'public-overlay'};
   const tile=`/api/v1/resources/${resource.id}/tiles/${privateTile.z}/${privateTile.x}/${privateTile.y}.mvt`;
   const before=await counts();
   const publicTries:Record<string,()=>Promise<APIResponse>>={
    resource:()=>anonymous.request.get(origin+'/api/v1/resources/'+resource.id+'?key='+pub.revision,{headers:publicHeaders}),
    resource_plain:()=>anonymous.request.get(origin+'/api/v1/resources/'+resource.id,{headers:publicHeaders}),
    export:()=>anonymous.request.get(origin+'/api/v1/resources/'+resource.id+'/export',{headers:publicHeaders}),
    tile:()=>anonymous.request.get(origin+tile,{headers:publicHeaders}),
    job:()=>anonymous.request.get(jobURL(job),{headers:publicHeaders}),
    job_download:()=>anonymous.request.get(jobURL(job)+'/download',{headers:publicHeaders}),
    job_list:()=>anonymous.request.get(origin+'/api/v1/resource-jobs',{headers:publicHeaders}),
    search:()=>anonymous.request.get(origin+'/api/v1/search/resources?q='+encodeURIComponent(name)+'&limit=10',{headers:publicHeaders}),
    create:()=>anonymous.request.post(origin+'/api/v1/areas',{data:{name,geometry:polygon,attributes:{}},headers:{...publicHeaders,'Idempotency-Key':randomUUID()}}),
    worker_execute:()=>anonymous.request.post(workerURL(job),{headers:publicHeaders}),
   };
   const publicResults:Record<string,unknown>={};
   for(const [label,call] of Object.entries(publicTries)){
    const r=await call();const raw=await body(r);
    expect([400,401,403],label).toContain(r.status());expect(leaks(raw,secrets),label).toEqual([]);
    publicResults[label]={status:r.status(),code:errorCode(raw),refused_by:refusedBy(r),request_id:requestID(r)};
   }
   expect((await anonymous.request.get(origin+'/api/v1/countries/IN/postal-codes/123456',{headers:publicHeaders})).status()).toBe(200);
   // This published revision is a working public identifier on its owning route.
   const publicMap=await anonymous.request.get(origin+'/public/'+pub.revision+'/basemap.json',{headers:publicHeaders});
   expect(publicMap.status()).toBe(200);
   expect((await publicMap.json()).tiles.length).toBeGreaterThan(0);
   // Scoped worker: the bearer is valid only for jobs:execute.
   const workerTries:Record<string,()=>Promise<APIResponse>>={
    resource:()=>machine.request.get(origin+'/api/v1/resources/'+resource.id,{headers:machineHeaders}),
    export:()=>machine.request.get(origin+'/api/v1/resources/'+resource.id+'/export',{headers:machineHeaders}),
    tile:()=>machine.request.get(origin+tile,{headers:machineHeaders}),
    job:()=>machine.request.get(jobURL(job),{headers:machineHeaders}),
    job_download:()=>machine.request.get(jobURL(job)+'/download',{headers:machineHeaders}),
    job_list:()=>machine.request.get(origin+'/api/v1/resource-jobs',{headers:machineHeaders}),
    enqueue:()=>machine.request.post(origin+'/api/v1/resources/'+resource.id+'/export-jobs',{data:'',headers:machineHeaders}),
    grant:()=>machine.request.post(origin+'/api/v1/resource-grants/area/'+resource.id,{data:{action:'grant',subject:B.subject,revision:1,permissions:['read']},headers:{...machineHeaders,'Idempotency-Key':randomUUID()}}),
    create:()=>machine.request.post(origin+'/api/v1/areas',{data:{name,geometry:polygon,attributes:{}},headers:{...machineHeaders,'Idempotency-Key':randomUUID()}}),
    person_execute:()=>machine.request.post(jobURL(job)+'/execute',{data:'',headers:machineHeaders}),
    worker_get:()=>machine.request.get(workerURL(job),{headers:machineHeaders}),
    worker_unknown_job:()=>machine.request.post(workerURL(unknownID),{headers:machineHeaders}),
   };
   const workerResults:Record<string,unknown>={};
   for(const [label,call] of Object.entries(workerTries)){
    const r=await call();const raw=await body(r);
    expect(r.status(),label).toBeGreaterThanOrEqual(400);expect(r.status(),label).toBeLessThan(500);
    expect(leaks(raw,secrets),label).toEqual([]);
    workerResults[label]={status:r.status(),code:errorCode(raw),refused_by:refusedBy(r),request_id:requestID(r)};
   }
   expect(await counts()).toEqual(before);
   expect(await jobRow(job)).toEqual({state:'queued',result_null:true,result_epoch:null,audit:['queued']});
   // In scope: the permitted operation on a current job.
   const permitted=await machine.request.post(workerURL(job),{headers:machineHeaders});
   expect(permitted.status()).toBe(200);
   expect(await permitted.json()).toEqual({state:'complete'});
   const completed=await jobRow(job);
   expect(completed).toMatchObject({state:'complete',result_null:false,audit:['queued','completed']});
   // Leave the Java sign-in valid and disable only the initiating Maps actor.
   // A scoped worker must get the same refusal as for an unknown job.
   const grant=await permission(A,resource.id,1,'grant',B.subject,['read','export']);
   const inactiveJob=await enqueueExport(B,resource.id);
   await sql(`UPDATE spatial.actor_authorities SET active=false WHERE issuer='${authority}' AND subject='${B.subject}'`);
   try{
    const actorSession=await session(B.ctx);
    expect(actorSession.authenticated).toBe(true);
    expect(actorSession.subject).toBe(B.subject);
    const inactive=await machine.request.post(workerURL(inactiveJob),{headers:machineHeaders});
    const inactiveBody=await body(inactive);
    const absent=await machine.request.post(workerURL(unknownID),{headers:machineHeaders});
    const absentBody=await body(absent);
    observations.inactive_initiator={grant_epoch:grant.epoch,active_java_session:actorSession.authenticated,status:inactive.status(),
     code:errorCode(inactiveBody),absent_status:absent.status(),request_id:requestID(inactive)};
    expect(absent.status()).toBe(404);
    expect(inactive.status()).toBe(absent.status());
    expect(normalizedError(inactiveBody)).toEqual(normalizedError(absentBody));
    expect(leaks(inactiveBody,[...secrets,inactiveJob,B.subject])).toEqual([]);
    const personChecks:Record<string,number>={};
    observations.inactive_person_paths=personChecks;
    const personCases=[
     ['status',(id:string)=>B.ctx.request.get(jobURL(id))],
     ['download',(id:string)=>B.ctx.request.get(jobURL(id)+'/download')],
     ['execute',(id:string)=>personExecute(B,id)],
    ] as const;
    for(const [name,request] of personCases){
     const known=await request(inactiveJob),missing=await request(unknownID);
     const knownBody=await body(known);
     personChecks[name]=known.status();
     expect(missing.status(),name).toBe(404);
     expect(known.status(),name).toBe(missing.status());
     expect(normalizedError(knownBody),name).toEqual(normalizedError(await body(missing)));
     expect(leaks(knownBody,[...secrets,inactiveJob,B.subject]),name).toEqual([]);
    }
    expect(await jobRow(inactiveJob)).toEqual({state:'queued',result_null:true,result_epoch:null,audit:['queued']});
   }finally{
    await sql(`UPDATE spatial.actor_authorities SET active=true WHERE issuer='${authority}' AND subject='${B.subject}'`);
   }
   Object.assign(observations,{public_client:{headers:Object.keys(publicHeaders),results:publicResults,public_pin_control:200},worker:{scope:'jobs:execute',out_of_scope:workerResults,persisted_delta:noChange(),
    permitted:{status:permitted.status(),request_id:requestID(permitted),persisted:completed}}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T020 worker rotation, revocation and expiry are effective and share quota',async({},info)=>{
  test.setTimeout(90000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const resource=await createArea(A,'P05-T020 '+randomUUID(),{t020:'rotation'});
   const job=await enqueueExport(A,resource.id);
   const client=randomUUID(),limit=5;
   const token=()=>randomBytes(32).toString('hex');
   const digest=(t:string)=>createHash('sha256').update(t).digest('hex');
   const [oldToken,newToken,shortToken,laterToken]=[token(),token(),token(),token()];
   // Operator provisioning: there is no token API (migration 0006). One client, one quota.
   await sql(`INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES('${client}',${limit});
    INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('${digest(oldToken)}','${client}','jobs:execute',now()+interval '1 hour');`);
   const used=async()=>Number(await scalar(`SELECT used FROM spatial.machine_clients WHERE id='${client}'`));
   const calls:{step:string;credential:string;status:number;code:string|null;request_id:string|null;used_after:number}[]=[];
   const call=async(step:string,credential:string,value:string)=>{
    const r=await machine.request.post(workerURL(job),{headers:{Authorization:'Bearer '+value}});
    const raw=await body(r);
    calls.push({step,credential,status:r.status(),code:errorCode(raw),request_id:requestID(r),used_after:await used()});
    return r.status();
   };
   expect(await call('before rotation','old',oldToken)).toBe(200);
   // Rotate: issue the new credential, then revoke the old one.
   await sql(`INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('${digest(newToken)}','${client}','jobs:execute',now()+interval '1 hour');
    UPDATE spatial.machine_credentials SET revoked=true WHERE token_sha256='${digest(oldToken)}';`);
   expect(await call('after rotation','new',newToken)).toBe(200);
   expect(await call('after rotation','old revoked',oldToken)).toBe(401);
   await sql(`INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('${digest(shortToken)}','${client}','jobs:execute',now()+interval '4 seconds');`);
   expect(await call('before expiry','short-lived',shortToken)).toBe(200);
   const expiresAt=new Date(await scalar(`SELECT to_char(expires_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.MS"Z"') FROM spatial.machine_credentials WHERE token_sha256='${digest(shortToken)}'`)).getTime();
   await new Promise(r=>setTimeout(r,Math.max(0,expiresAt-Date.now())+1500));
   expect(await call('after expiry','expired',shortToken)).toBe(401);
   expect(await used()).toBe(3);
   expect(await call('quota','new',newToken)).toBe(200);
   expect(await call('quota','new',newToken)).toBe(200);
   expect(await used()).toBe(limit);
   expect(await call('quota exhausted','new',newToken)).toBe(429);
   // A further rotation inside the same window inherits the exhausted client quota.
   await sql(`INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('${digest(laterToken)}','${client}','jobs:execute',now()+interval '1 hour');
    UPDATE spatial.machine_credentials SET revoked=true WHERE token_sha256='${digest(newToken)}';`);
   expect(await call('rotated during exhausted window','rotated again',laterToken)).toBe(429);
   expect(await call('rotated during exhausted window','new revoked',newToken)).toBe(401);
   expect(await call('rotated during exhausted window','old revoked',oldToken)).toBe(401);
   expect(await used()).toBe(limit);
   expect(await jobRow(job)).toMatchObject({state:'complete',audit:['queued','completed']});
   Object.assign(observations,{client_quota_per_minute:limit,calls,completion_audits:1,
    provisioning:'operator SQL on spatial.machine_credentials; the shared quota lives on spatial.machine_clients (internal/delivery/jobs.go withMachine)'});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original XC-T021 queued job outlives the editor grant',async({},info)=>{
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const name='XC-T021 export '+randomUUID(),attribute='XC021-'+randomUUID();
   const resource=await createArea(A,name,{xc021:attribute});
   const secrets=[name,attribute,B.subject,A.subject];
   const grant=await permission(A,resource.id,1,'grant',B.subject,['read','export']);
   const beforeExecution=await enqueueExport(B,resource.id);
   const beforeRetrieval=await enqueueExport(B,resource.id);
   const ran=await machine.request.post(workerURL(beforeRetrieval),{headers:machineHeaders});
   expect(ran.status()).toBe(200);
   const ranRow=await jobRow(beforeRetrieval);
   expect(ranRow).toEqual({state:'complete',result_null:false,result_epoch:grant.epoch,audit:['queued','completed']});
   const revoke=await permission(A,resource.id,1,'revoke',B.subject);
   const late=await machine.request.post(workerURL(beforeExecution),{headers:machineHeaders});
   const lateBody=await body(late);
   expect(late.status()).toBe(404);expect(leaks(lateBody,secrets)).toEqual([]);
   const retrieval:Record<string,unknown>={};
   for(const [label,id] of [['revoked_before_execution',beforeExecution],['revoked_before_retrieval',beforeRetrieval]] as const){
    const out:Record<string,unknown>={};
    for(const [path,url] of [['id',jobURL(id)],['download',jobURL(id)+'/download']] as const){
     const r=await B.ctx.request.get(url);const raw=await body(r);
     expect(r.status(),label+' '+path).toBe(404);expect(leaks(raw,secrets),label+' '+path).toEqual([]);
     out[path]={status:r.status(),code:errorCode(raw),request_id:requestID(r)};
    }
    retrieval[label]=out;
   }
   const listed=await listIDs(B);
   expect(listed.ids).not.toContain(beforeExecution);expect(listed.ids).not.toContain(beforeRetrieval);
   const persisted={revoked_before_execution:await jobRow(beforeExecution),revoked_before_retrieval:await jobRow(beforeRetrieval)};
   expect(persisted.revoked_before_execution).toEqual({state:'queued',result_null:true,result_epoch:null,audit:['queued']});
   expect(persisted.revoked_before_retrieval).toEqual(ranRow);
   const currentEpoch=await epochOf(resource.id);
   expect(currentEpoch).toBe(revoke.epoch);
   expect(ranRow.result_epoch).toBeLessThan(currentEpoch);
   // Audit: actor hash, job ID, revision and epoch only.
   const audit=JSON.parse(await scalar(`SELECT coalesce(json_agg(a ORDER BY a.recorded_at),'[]')::text FROM spatial.delivery_job_audit a WHERE job_id IN ('${beforeExecution}','${beforeRetrieval}')`)) as Record<string,unknown>[];
   expect(audit.map(a=>[a.job_id,a.event])).toEqual([[beforeExecution,'queued'],[beforeRetrieval,'queued'],[beforeRetrieval,'completed']]);
   for(const row of audit){
    expect(row.actor_hash).toBe(actorHash(B.subject));expect(row.revision).toBe(1);
    expect(Object.keys(row).sort()).toEqual(['actor_hash','epoch','event','job_id','recorded_at','revision']);
   }
   expect(audit.find(a=>a.event==='completed')!.epoch).toBe(grant.epoch);
   expect(leaks(JSON.stringify(audit),secrets)).toEqual([]);
   // Edge telemetry for the two worker attempts, located by correlation ID.
   const ids=[requestID(ran),requestID(late)].filter(Boolean) as string[];
   const logs=await command(['logs','--tail','120',project+'-edge-1'],true);
   const telemetry=logs.split('\n').filter(l=>ids.some(id=>l.includes(id))).map(l=>{try{const v=JSON.parse(l);return {request_id:v.request_id,operation:v.operation??v.msg??null,stage:v.stage??null,status:v.status??null,cause:v.cause??v.error_kind??null};}catch{return null;}}).filter(Boolean);
   expect(ids).toHaveLength(2);
   for(const id of ids){
    expect(telemetry.some(line=>line?.request_id===id&&line?.operation==='domain'&&line?.stage==='request'),id).toBe(true);
   }
   expect(leaks(JSON.stringify(telemetry),secrets)).toEqual([]);
   Object.assign(observations,{grant_epoch:grant.epoch,revoke_epoch:revoke.epoch,worker:{revoked_before_retrieval:{status:ran.status(),request_id:requestID(ran)},revoked_before_execution:{status:late.status(),code:errorCode(lateBody),request_id:requestID(late)}},
    retrieval,list:{request_id:listed.request_id,contains:[]},persisted,audit,edge_telemetry:telemetry,version_context:{resource_revision:1,result_epoch:ranRow.result_epoch,current_epoch:currentEpoch}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P05-T026 idempotent retry after response loss produces one redacted mutation',async({},info)=>{
  test.setTimeout(90000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   const resource=await createArea(A,'P05-T026 original '+randomUUID(),{t026:'rev1'});
   await permission(A,resource.id,1,'grant',B.subject,['read','edit']);
   const name='P05-T026 committed '+randomUUID(),secret='T026-SECRET-'+randomUUID();
   const payload=JSON.stringify({name,geometry:polygon,attributes:{t026:secret}});
   const key=randomUUID();
   const headers={'Content-Type':'application/json','Idempotency-Key':key,'X-CSRF-Token':B.csrf,'If-Match':resource.etag};
   const url=origin+'/api/v1/areas/'+resource.id;
   const forResource=(table:string,column='resource_id')=>`(SELECT count(*) FROM spatial.${table} WHERE ${column}='${resource.id}')`;
   const state=async()=>{
    const [revision,revisions,events,outbox]=(await scalar(`SELECT (SELECT current_revision FROM spatial.area_records WHERE id='${resource.id}'),${forResource('area_revisions','area_id')},(SELECT count(*) FROM spatial.permission_events WHERE resource_id='${resource.id}' AND operation='edit'),${forResource('mutation_outbox')}`)).split('|').map(Number);
    return {revision,revisions,edit_events:events,outbox};
   };
   const before=await state(),countsBefore=await counts();
   // Response loss after commit: the Playwright router forwards the request, receives the
   // committed response and drops it, so the page sees only a connection reset.
   const page=await B.ctx.newPage();
   let forwarded:{status:number;body:string}|undefined;
   try{
    await page.goto(origin+'/api/v1/maps-session/session');
    await page.route(url,async route=>{const r=await route.fetch();forwarded={status:r.status(),body:await r.text()};await route.abort('connectionreset');});
    const lost=await page.evaluate(async({url,headers,payload})=>{try{const r=await fetch(url,{method:'PUT',headers,body:payload,credentials:'same-origin'});return {received:true,status:r.status};}catch(e){return {received:false,error:String((e as Error).name)};}},{url,headers,payload});
    expect(lost).toEqual({received:false,error:'TypeError'});
   }finally{await page.close();}
   expect(forwarded?.status).toBe(200);
   const committed=await state(),countsCommitted=await counts();
   expect(committed).toEqual({revision:before.revision+1,revisions:before.revisions+1,edit_events:before.edit_events+1,outbox:before.outbox+1});
   expect(delta(countsBefore,countsCommitted)).toEqual({area_records:0,area_revisions:1,permission_events:1,mutation_outbox:1,mutation_receipts:1,resource_authorities:0,resource_grants:0});
   // Authorised retry with the same actor, key and body.
   // Independent receipt oracle: internal/areas/revisions.go operationKey, then access.hash.
   const operationKey=createHash('sha256').update('area:replace:v1\x00'+key).digest('hex');
   const receiptRows=JSON.parse(await scalar(`SELECT coalesce(json_agg(json_build_object('actor_hash',m.actor_hash,'key_hash',m.key_hash,'operation',e.operation,'revision',e.revision)),'[]')::text FROM spatial.mutation_receipts m JOIN spatial.permission_events e ON e.id=m.event_id WHERE e.resource_id='${resource.id}'`)) as {actor_hash:string;key_hash:string;operation:string;revision:number}[];
   observations.receipt_oracle={expected_actor_hash:actorHash(B.subject),expected_key_hash:createHash('sha256').update(operationKey).digest('hex'),rows:receiptRows};
   expect(receiptRows.filter(row=>row.operation==='edit')).toEqual([{
    actor_hash:actorHash(B.subject),key_hash:createHash('sha256').update(operationKey).digest('hex'),operation:'edit',revision:committed.revision,
   }]);
   const retry=await B.ctx.request.put(url,{data:payload,headers:{...headers,Origin:origin}});
   const retryBody=await body(retry);
   observations.first_retry={status:retry.status(),body:retry.status()>=400?normalizedError(retryBody):null,request_id:requestID(retry)};
   expect(retry.status()).toBe(200);
   const replayed=JSON.parse(retryBody.toString()),original=JSON.parse(forwarded!.body);
   expect(replayed.revision).toBe(committed.revision);expect(replayed.id).toBe(original.id);expect(replayed.etag).toBe(original.etag);
   expect(JSON.parse(replayed.document_json).name).toBe(name);
   expect(await state()).toEqual(committed);expect(await counts()).toEqual(countsCommitted);
   // Audit, outbox and receipt rows carry hashes and identifiers, never the subject or document values.
   const rows=await scalar(`SELECT json_build_object('events',(SELECT json_agg(e) FROM spatial.permission_events e WHERE resource_id='${resource.id}'),'outbox',(SELECT json_agg(o) FROM spatial.mutation_outbox o WHERE resource_id='${resource.id}'),
     'receipts',(SELECT json_agg(m) FROM spatial.mutation_receipts m JOIN spatial.permission_events e ON e.id=m.event_id WHERE e.resource_id='${resource.id}'))::text`);
   expect(leaks(rows,[B.subject,A.subject,name,secret,key])).toEqual([]);
   const editEvent=JSON.parse(await scalar(`SELECT row_to_json(e)::text FROM spatial.permission_events e WHERE resource_id='${resource.id}' AND operation='edit'`));
   expect(editEvent.actor_hash).toBe(actorHash(B.subject));
   expect(Number(await scalar(`SELECT count(*) FROM spatial.mutation_outbox WHERE event_id='${editEvent.id}'`))).toBe(1);
   // Revoke, then replay the same actor, key and body.
   // The committed edit advanced the area to revision 2; the grant route requires the current revision.
   const revoke=await permission(A,resource.id,committed.revision,'revoke',B.subject);
   const afterRevoke=await state(),countsRevoked=await counts();
   const denied=await B.ctx.request.put(url,{data:payload,headers:{...headers,Origin:origin}});
   const deniedBody=await body(denied);
   expect(denied.status()).toBe(404);
   expect(leaks(deniedBody,[name,secret,resource.etag,original.etag,String(committed.revision)+'"'])).toEqual([]);
   expect(await state()).toEqual(afterRevoke);expect(await counts()).toEqual(countsRevoked);
   expect(afterRevoke.edit_events).toBe(committed.edit_events);expect(afterRevoke.revision).toBe(committed.revision);
   const ownerView=await A.ctx.request.get(url);
   expect(ownerView.status()).toBe(200);
   expect((await ownerView.json()).revision).toBe(committed.revision);
   Object.assign(observations,{response_loss:{mechanism:'Playwright route.fetch then abort(connectionreset); page fetch rejected',server_status:forwarded!.status},
    before,committed,commit_delta:delta(countsBefore,countsCommitted),retry:{status:retry.status(),request_id:requestID(retry),same_revision:true,same_etag:true,delta:noChange()},
    audit:{edit_event:{id:editEvent.id,operation:editEvent.operation,revision:editEvent.revision,epoch:editEvent.epoch,actor_hash_matches:true},outbox_rows_for_event:1,redacted:true},
    revoke_epoch:revoke.epoch,post_revoke_replay:{status:denied.status(),body:normalizedError(deniedBody),request_id:requestID(denied),delta:noChange()},owner_after:{status:ownerView.status()}});
  }finally{await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 // P05-T023: both commit orders through the same resource row lock. The edit is admitted by
 // Java session validation, the Gateway and Go actor resolution, then waits inside its write
 // transaction at access.Store.authorize, where the current grant and epoch are rechecked.
 test('original P05-T023 concurrent revoke and edit serialise without unauthorised write',async({},info)=>{
  test.setTimeout(90000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   await keepActive(A,B);
   const area=await createArea(A,'P05-T023 original '+randomUUID(),{t023:'rev1'});
   const grantURL=origin+'/api/v1/resource-grants/area/'+area.id;
   const revokeB=(revision:number)=>A.ctx.request.post(grantURL,{data:{action:'revoke',subject:B.subject,revision},headers:mutationHeaders(A.csrf)});
   const editBody=(name:string)=>({name,geometry:polygon,attributes:{t023:name}});
   const putB=(etag:string,name:string)=>B.ctx.request.put(origin+'/api/v1/areas/'+area.id,{data:editBody(name),headers:mutationHeaders(B.csrf,origin,{'If-Match':etag})});
   // Order 1: revoke commits first. B's edit is queued behind the revoke at the row lock.
   await permission(A,area.id,1,'grant',B.subject,['read','edit']);
   const first=await areaState(area.id,B.subject),firstCounts=await counts();
   expect(first).toMatchObject({revision:1,revisions:1,edit_events:0,grant:1});
   let hold=await holdResource(area.id);let revoked:Promise<APIResponse>,edited:Promise<APIResponse>;let queued:Record<string,unknown>;
   try{
    revoked=revokeB(1);
    await expect.poll(lockWaiters,{timeout:5000}).toBe(1);
    edited=putB(area.etag,'P05-T023 B after revoke');
    await expect.poll(lockWaiters,{timeout:5000}).toBe(2);
    // The grant is still committed while B waits: the request was valid when admitted.
    queued={waiters:await lockWaiters(),b_grant_while_waiting:(await areaState(area.id,B.subject)).grant,order:['revoke','edit']};
    expect(queued.b_grant_while_waiting).toBe(1);
   }finally{await hold.release();}
   const [revokeFirst,editAfter]=await Promise.all([revoked!,edited!]);
   const editAfterBody=await body(editAfter);
   expect(revokeFirst.status()).toBe(200);
   expect(editAfter.status()).toBe(404);
   const afterRevoke=await areaState(area.id,B.subject),revokeCounts=await counts();
   // No revision, edit event or edit outbox row; only the revoke's own authority event.
   expect(afterRevoke).toMatchObject({revision:1,revisions:1,edit_events:0,edit_outbox:0,grant:0,epoch:first.epoch+1,events:first.events+1});
   expect(delta(firstCounts,revokeCounts)).toMatchObject({area_records:0,area_revisions:0,permission_events:1,resource_grants:-1});
   expect(await scalar(`SELECT count(*) FROM spatial.permission_events WHERE resource_id='${area.id}' AND actor_hash='${actorHash(B.subject)}'`)).toBe('0');
   expect(leaks(editAfterBody,['P05-T023 B after revoke',area.etag])).toEqual([]);
   // CP-049: the revoked edit is indistinguishable from an edit of an unknown ID.
   const unknown=await B.ctx.request.put(origin+'/api/v1/areas/'+unknownID,{data:editBody('P05-T023 unknown'),headers:mutationHeaders(B.csrf,origin,{'If-Match':`"area:${unknownID}:1"`})});
   expect(unknown.status()).toBe(editAfter.status());
   expect(normalizedError(await body(unknown))).toEqual(normalizedError(editAfterBody));
   const revokeOrder=await eventOrder(area.id);
   expect(revokeOrder.map(e=>e.operation)).toEqual(['create','grant','revoke']);
   observations.revoke_first={before:first,queued,revoke:revokeFirst.status(),edit:editAfter.status(),edit_body:normalizedError(editAfterBody),unknown_id:unknown.status(),
    after:afterRevoke,count_delta:delta(firstCounts,revokeCounts),committed_events:revokeOrder,request_ids:[requestID(revokeFirst),requestID(editAfter)]};
   // Order 2: the authorised edit commits first. The queued revoke carries the revision the
   // owner read before the edit, so it is refused as stale; the owner's current revoke follows.
   await permission(A,area.id,1,'grant',B.subject,['read','edit']);
   const second=await areaState(area.id,B.subject),secondCounts=await counts();
   hold=await holdResource(area.id);
   try{
    edited=putB(area.etag,'P05-T023 B before revoke');
    await expect.poll(lockWaiters,{timeout:5000}).toBe(1);
    revoked=revokeB(1);
    await expect.poll(lockWaiters,{timeout:5000}).toBe(2);
   }finally{await hold.release();}
   const [editFirst,staleRevoke]=await Promise.all([edited!,revoked!]);
   expect(editFirst.status()).toBe(200);
   const committed=await editFirst.json();expect(committed.revision).toBe(2);
   expect(staleRevoke.status()).toBe(412);
   const afterEdit=await areaState(area.id,B.subject),editCounts=await counts();
   expect(afterEdit).toMatchObject({revision:2,revisions:2,edit_events:1,edit_outbox:1,grant:1,epoch:second.epoch+1});
   expect(delta(secondCounts,editCounts)).toMatchObject({area_records:0,area_revisions:1,permission_events:1,mutation_outbox:1,resource_grants:0});
   const current=await permission(A,area.id,2,'revoke',B.subject);
   const later=await putB(committed.etag,'P05-T023 B after current revoke');const laterBody=await body(later);
   expect(later.status()).toBe(404);
   const final=await areaState(area.id,B.subject);
   expect(final).toMatchObject({revision:2,revisions:2,edit_events:1,edit_outbox:1,grant:0,epoch:current.epoch});
   // The authorised historical revision remains valid and attributed.
   const history=await A.ctx.request.get(origin+'/api/v1/areas/'+area.id+'/history');expect(history.status()).toBe(200);
   const items=(await history.json()).items as {revision:number;operation:string}[];
   expect(items.map(i=>i.revision).sort()).toEqual([1,2]);
   expect(await scalar(`SELECT actor_hash FROM spatial.permission_events WHERE resource_id='${area.id}' AND operation='edit' AND revision=2`)).toBe(actorHash(B.subject));
   const writeOrder=await eventOrder(area.id);
   expect(writeOrder.map(e=>e.operation)).toEqual(['create','grant','revoke','grant','edit','revoke']);
   observations.write_first={before:second,edit:editFirst.status(),edit_revision:committed.revision,queued_revoke:{status:staleRevoke.status(),code:errorCode(await body(staleRevoke))},
    after_edit:afterEdit,count_delta:delta(secondCounts,editCounts),current_revoke:{epoch:current.epoch,revision:current.revision},later_edit:{status:later.status(),body:normalizedError(laterBody)},final,history:items,committed_events:writeOrder};
  }finally{await info.attach('p05-t023-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 // P05-T031: GetSavedView checks current permission and epoch under FOR SHARE
 // before materialising the response. A replay first commits its receipt lookup
 // and then uses that same response-authorisation transaction.
 test('original P05-T031 response authorisation has a defined revoke ordering',async({},info)=>{
  test.setTimeout(120000);
  const observations:Record<string,unknown>={fixture:matrix,linearization_point:'GetSavedView: current read grant and epoch under FOR SHARE; protected bytes are buffered until commit'};
  try{
   await keepActive(A,B);
   const canary='T031-CANARY-'+randomUUID();
   const area=await createArea(A,'P05-T031 original '+randomUUID(),{t031:canary});
   const url=origin+'/api/v1/areas/'+area.id,grantURL=origin+'/api/v1/resource-grants/area/'+area.id;
   const currentRevision=async()=>Number(await scalar(`SELECT revision FROM spatial.resource_authorities WHERE id='${area.id}'`));
   const revokeB=async()=>A.ctx.request.post(grantURL,{data:{action:'revoke',subject:B.subject,revision:await currentRevision()},headers:mutationHeaders(A.csrf)});
   const race=async(label:string,firstStart:()=>Promise<APIResponse>,secondStart:()=>Promise<APIResponse>)=>{
    const epoch=await epochOf(area.id);const hold=await holdResource(area.id);let one:Promise<APIResponse>,two:Promise<APIResponse>;
    try{
     one=firstStart();await expect.poll(lockWaiters,{timeout:5000}).toBe(1);
     two=secondStart();await expect.poll(lockWaiters,{timeout:5000}).toBe(2);
    }finally{await hold.release();}
    const [a,b]=await Promise.all([one!,two!]);
    return {label,epoch_before:epoch,epoch_after:await epochOf(area.id),first:a,second:b};
   };
   const readB=()=>B.ctx.request.get(url);
   // Normal read, revoke before the linearisation point.
   await permission(A,area.id,await currentRevision(),'grant',B.subject,['read','edit']);
   const r1=await race('read: revoke first',revokeB,readB);
   const r1Body=await body(r1.second);
   expect(r1.first.status()).toBe(200);expect(r1.second.status()).toBe(404);
   expect(leaks(r1Body,[canary,area.id])).toEqual([]);
   expect(r1.epoch_after).toBe(r1.epoch_before+1);
   const unknownRead=await B.ctx.request.get(origin+'/api/v1/areas/'+unknownID);
   expect(unknownRead.status()).toBe(404);expect(normalizedError(await body(unknownRead))).toEqual(normalizedError(r1Body));
   // Normal read, response authorised before the revoke: it follows its captured epoch.
   await permission(A,area.id,await currentRevision(),'grant',B.subject,['read','edit']);
   const r2=await race('read: response first',readB,revokeB);
   const r2Body=await body(r2.first);
   expect(r2.first.status()).toBe(200);expect(r2.second.status()).toBe(200);
   expect(r2Body.toString()).toContain(canary);
   expect(r2.epoch_after).toBe(r2.epoch_before+1);
   const r2Next=await readB();expect(r2Next.status()).toBe(404);expect(leaks(await body(r2Next),[canary])).toEqual([]);
   // Idempotent-result replay. B commits one edit, then replays the same actor/key/body.
   await permission(A,area.id,await currentRevision(),'grant',B.subject,['read','edit']);
   const key=randomUUID(),name='P05-T031 replay '+randomUUID();
   const payload={name,geometry:polygon,attributes:{t031:canary}};
   const replayHeaders={Origin:origin,'Idempotency-Key':key,'X-CSRF-Token':B.csrf,'If-Match':area.etag};
   const committed=await B.ctx.request.put(url,{data:payload,headers:replayHeaders});
   expect(committed.status()).toBe(200);const result=await committed.json();expect(result.revision).toBe(2);
   const replay=()=>B.ctx.request.put(url,{data:payload,headers:replayHeaders});
   const stateBefore=await areaState(area.id,B.subject);
   const p1=await race('replay: revoke first',revokeB,replay);
   const p1Body=await body(p1.second);
   expect(p1.first.status()).toBe(200);expect(p1.second.status()).toBe(404);
   expect(leaks(p1Body,[canary,name,result.etag])).toEqual([]);
   const afterP1=await areaState(area.id,B.subject);
   expect(afterP1).toMatchObject({revision:stateBefore.revision,revisions:stateBefore.revisions,edit_events:stateBefore.edit_events,edit_outbox:stateBefore.edit_outbox,grant:0,epoch:stateBefore.epoch+1,events:stateBefore.events+1});
   // Hold snapshot materialisation after response authorisation. The replay has
   // finished its receipt lookup and acquired the shared authority lock by the
   // time loadSnapshot waits. Prove revoke is blocked by that transaction.
   await permission(A,area.id,await currentRevision(),'grant',B.subject,['read','edit']);
   const capturedEpoch=await epochOf(area.id);
   const materializing=await holdDatabaseLock('LOCK TABLE spatial.area_revisions IN ACCESS EXCLUSIVE MODE');
   let authorisedResponse:Promise<APIResponse>|undefined,revokeResponse:Promise<APIResponse>|undefined,responded=false;
   try{
    authorisedResponse=replay().then(response=>{responded=true;return response;});
    await expect.poll(()=>scalar("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE 'SELECT v.area_id::text,v.revision,%'"),{timeout:3000}).toBe('1');
    revokeResponse=revokeB();
    await expect.poll(()=>scalar(`SELECT count(*) FROM pg_stat_activity waiter
     JOIN pg_stat_activity holder ON holder.pid=ANY(pg_blocking_pids(waiter.pid))
     WHERE waiter.query LIKE 'SELECT id::text,kind,%' AND holder.query LIKE 'SELECT v.area_id::text,v.revision,%'`),{timeout:3000}).toBe('1');
    expect(responded).toBe(false);
    expect(await epochOf(area.id)).toBe(capturedEpoch);
   }finally{await materializing.release();}
   const [authorised,revoked]=await Promise.all([authorisedResponse!,revokeResponse!]);
   expect(authorised.status()).toBe(200);expect(revoked.status()).toBe(200);
   const replayed=await authorised.json();
   expect(replayed).toMatchObject({revision:result.revision,committed_revision:2,etag:result.etag,document_sha256:result.document_sha256});
   expect(replayed.document_json).toContain(canary);
   expect(await epochOf(area.id)).toBe(capturedEpoch+1);
   const p2Next=await replay(),newRead=await readB();
   expect(p2Next.status()).toBe(404);expect(newRead.status()).toBe(404);
   for(const denied of [p2Next,newRead]){
    const raw=await body(denied);
    expect(leaks(raw,[canary,name])).toEqual([]);
    expect(normalizedError(raw)).toEqual(normalizedError(await body(unknownRead)));
   }
   const final=await areaState(area.id,B.subject);
   // Replays never created a second mutation.
   expect(final).toMatchObject({revision:2,revisions:2,edit_events:1,edit_outbox:1,grant:0});
   const summary=(r:Awaited<ReturnType<typeof race>>,firstBody:Buffer|null,secondBody:Buffer|null)=>({label:r.label,epoch_before:r.epoch_before,epoch_after:r.epoch_after,
    first:{status:r.first.status(),request_id:requestID(r.first),error:firstBody&&r.first.status()>=400?normalizedError(firstBody):null},
    second:{status:r.second.status(),request_id:requestID(r.second),error:secondBody&&r.second.status()>=400?normalizedError(secondBody):null}});
   Object.assign(observations,{orders:[summary(r1,null,r1Body),summary(r2,r2Body,null),summary(p1,null,p1Body)],
    read_response_first_contains_canary:true,new_read_after_revoke:newRead.status(),new_replay_after_revoke:p2Next.status(),unknown_id_read:unknownRead.status(),
    replay_authorised_before_revoke:{status:authorised.status(),revision:replayed.revision,same_etag:true,epoch:capturedEpoch,revoke_blocked_by_snapshot_reader:true,response_pending_at_barrier:true},final,committed_events:await eventOrder(area.id),
    write_response_point:'internal/areas/saved_http.go re-reads GetSavedView (access read authorisation) after the mutation commit and before any byte'});
  }finally{await info.attach('p05-t031-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 // P05-T024: an operator disables the editor in the Java Identity database while that editor
 // keeps live Maps and Java sessions. MapsCurrentSessionService refuses inactive users on every
 // validation, so no session revocation is needed for the denial.
 test('original P05-T024 inactive account loses protected access without public outage',async({},info)=>{
  test.setTimeout(120000);
  const observations:Record<string,unknown>={fixture:matrix,client_bound_ms:{refresh:5000,check_deadline:3000,java_decision_lifetime:1000,total:9000}};
  const ctx=await openContext();
  try{
   const C=await authenticate(ctx,26,'disabled-editor');await provision(C.subject,'editor');
   const area=await createArea(C,'P05-T024 original '+randomUUID(),{t024:'private'});
   const page=await ctx.newPage(),publicPage=await anonymous.newPage();
   await mapReadyAt(page,'?lon=77.603&lat=12.977&z=15');
   await openLevel(page,'layers');await page.getByRole('switch',{name:/My areas/}).check();
   await expect(privateChoice(page,area.id)).toHaveCount(1,{timeout:15000});
   await expect.poll(()=>pinkPixels(page),{timeout:15000}).toBeGreaterThan(10);
   const pub=await publicFixture(anonymous);
   const publicTileURL=origin+'/public/'+pub.revision+'/tiles/'+pub.tile.z+'/'+pub.tile.x+'/'+pub.tile.y+'.mvt';
   const tileSHA=async(c:BrowserContext)=>{const r=await c.request.get(publicTileURL,{headers:{'Accept-Encoding':'identity'}});expect(r.status()).toBe(200);return createHash('sha256').update(await body(r)).digest('hex');};
   const tileBefore=await tileSHA(anonymous);
   const protectedCalls=async(who:BrowserContext,csrf:string)=>{
    const read=await who.request.get(origin+'/api/v1/areas/'+area.id);
    const write=await who.request.put(origin+'/api/v1/areas/'+area.id,{data:{name:'P05-T024 denied',geometry:polygon,attributes:{}},headers:mutationHeaders(csrf,origin,{'If-Match':area.etag})});
    const overlay=await who.request.get(origin+'/api/v1/areas/overlay/0/0/0');
    const created=await who.request.post(origin+'/api/v1/areas',{data:{name:'P05-T024 denied create',geometry:polygon,attributes:{}},headers:mutationHeaders(csrf)});
    const out:Record<string,{status:number;code:string|null}>={};
    for(const [k,r] of Object.entries({read,write,overlay,create:created}))out[k]={status:r.status(),code:errorCode(await body(r))};
    return out;
   };
   const before=await protectedCalls(ctx,C.csrf);
   expect(before.read.status).toBe(200);expect(before.overlay.status).toBe(200);
   const persisted=await counts();
   const live=await session(ctx);expect(live.authenticated).toBe(true);expect(live.subject).toBe(C.subject);
   // Operator account disable in Java Identity; sessions are deliberately left in place.
   const disabled=await command(['exec',project+'-identity-database-1','sh','-c',`psql -X -At -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "UPDATE users SET is_active=false WHERE id='${C.subject}' RETURNING is_active"`]);
   expect(disabled.split('\n')[0]).toBe('f');
   const disabledAt=Date.now();
   // The rendered private layer clears within the adopted client bound.
   await expect(privateChoice(page,area.id)).toHaveCount(0,{timeout:9000});
   await expect.poll(()=>pinkPixels(page),{timeout:Math.max(500,9000-(Date.now()-disabledAt))}).toBe(0);
   const clearedMs=Date.now()-disabledAt;
   expect(clearedMs).toBeLessThanOrEqual(9000);
   const after=await protectedCalls(ctx,C.csrf);
   const anonymousCalls=await protectedCalls(anonymous,'');
   for(const k of ['read','write','overlay','create']){
    expect(after[k].status,k).toBe(401);
   }
   expect(await counts()).toEqual(persisted);
   const sessionView=await session(ctx);
   expect(sessionView.authenticated).toBe(false);
   // Public browsing stays healthy for anonymous users and for the disabled user's own tab.
   await publicPage.goto(origin+'/owned-overlay-client/index.html');
   await expect(publicPage.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
   await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.');
   await page.reload();
   await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
   expect(await tileSHA(anonymous)).toBe(tileBefore);expect(await tileSHA(ctx)).toBe(tileBefore);
   const ownerAfter=await A.ctx.request.get(origin+'/api/v1/areas/'+(await createArea(A,'P05-T024 control '+randomUUID())).id);
   expect(ownerAfter.status()).toBe(200);
   Object.assign(observations,{disabled_subject_hash:actorHash(C.subject).slice(0,12),session_live_before_disable:true,before,after,anonymous:anonymousCalls,
    cleared_ms:clearedMs,session_after:{authenticated:sessionView.authenticated},persisted_unchanged:true,public:{tile_sha256:tileBefore,unchanged:true,anonymous_map:'Public map ready.',disabled_user_map:'Streets map ready.'},
    other_editor_unaffected:ownerAfter.status()});
   await publicPage.close();await page.close();
  }finally{await info.attach('p05-t024-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 // P05-T030: an untrusted client container on the ingress network, outside the Caddy path,
 // probes every internal service directly; the host gets no published service port.
 test('original P05-T030 direct service access cannot bypass the trusted edge',async({},info)=>{
  test.setTimeout(120000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   await keepActive(A);
   const canary='T030-CANARY-'+randomUUID();
   const area=await createArea(A,'P05-T030 original '+randomUUID(),{t030:canary});
   const forged={'X-User-Id':A.subject,'X-User-Roles':'ADMIN,publisher','X-Forwarded-For':'127.0.0.1','X-Real-IP':'127.0.0.1','X-Forwarded-Client-Cert':'By=spiffe://gateway;Hash=00','X-Identity-Signature':'forged','X-Session-Id':randomUUID()};
   const job=await enqueueExport(A,area.id);
   const pub=await publicFixture(anonymous);
   const probes={
    direct:[
     ['edge-tls-no-client-cert','https://edge:8780/api/v1/areas/'+area.id],
     ['edge-plain','http://edge:8780/api/v1/areas/'+area.id],
     ['gateway-forged-read','http://gateway:8080/api/v1/areas/'+area.id],
     ['gateway-forged-overlay','http://gateway:8080/api/v1/areas/overlay/0/0/0'],
     ['gateway-forged-resource','http://gateway:8080/api/v1/resources/'+area.id],
     ['gateway-forged-worker','http://gateway:8080/api/v1/machine/resource-jobs/'+job+'/execute','POST'],
     ['gateway-internal-admin','http://gateway:8080/api/v1/internal/admin/users'],
     ...['env','configprops','mappings','beans','heapdump','gateway/routes','metrics','loggers'].map(a=>['gateway-actuator-'+a,'http://gateway:8080/actuator/'+a]),
     ['public-catalog','http://public:8792/catalog'],['public-function','http://public:8792/public_fixture/0/0/0'],['public-root','http://public:8792/'],['public-metrics','http://public:8792/metrics'],
     ['public-private-table','http://public:8792/area_revisions/0/0/0'],
     ['martin','http://martin:3000/catalog'],['spatial','http://spatial:8781/'],['routing','http://routing:8782/'],['identity','https://identity:8446/'],
     ['database','http://database:5432/'],['identity-database','http://identity-database:5432/'],['identity-cache','http://identity-cache:6379/'],['assets','http://assets:8793/'],
     ['analysis-matrix','http://analysis-matrix:8792/healthz'],
    ],
    ingress:['/catalog','/public/'+pub.revision+'/catalog','/public/'+pub.revision+'/public_fixture/0/0/0.mvt','/api/v1/catalog','/api/v1/tiles/catalog','/actuator/health','/actuator/env','/metrics','/healthz','/readyz',
     '/maps-service/api/v1/areas/'+area.id,'/api/v1/internal/admin/users','/api/v1/areas/'+area.id+'?sql=SELECT','/api/v1/areas/overlay/0/0/0?query=1'],
   };
   const script=`process.env.NODE_TLS_REJECT_UNAUTHORIZED='0';const forged=${JSON.stringify(forged)};const probes=${JSON.stringify(probes)};const out={direct:{},ingress:{}};
const canary=${JSON.stringify(canary)};const catalogue=/"tiles"\\s*:\\s*\\{|"tilejson"|public_fixture|area_revisions|"beans"|"propertySources"/;
const run=async(url,method='GET',headers={})=>{const c=new AbortController();const t=setTimeout(()=>c.abort(),4000);try{const r=await fetch(url,{method,headers,signal:c.signal,redirect:'manual'});const raw=Buffer.from(await r.arrayBuffer()).toString('utf8');const u=new URL(url);const text=raw.split(u.pathname+u.search).join('').split(u.pathname).join('');return {status:r.status,type:r.headers.get('content-type'),bytes:text.length,leak:raw.includes(canary),catalogue:catalogue.test(text),excerpt:catalogue.test(text)?text.slice(0,160).replace(/[^\x20-\x7e]/g,'.'):undefined};}catch(e){return {error:(e.cause&&(e.cause.code||e.cause.name))||e.name};}finally{clearTimeout(t);}};
await Promise.all(probes.direct.map(async([name,url,method])=>{out.direct[name]=await run(url,method,forged);}));
await Promise.all(probes.ingress.map(async p=>{out.ingress[p]=await run('https://maps-review.test'+p,'GET',forged);}));
console.log(JSON.stringify(out));`;
   const playwright=playwrightImage;
   // A missing worker must not masquerade as private-network isolation. Use
   // the same real endpoint from routing's namespace before the denial probe.
   const positiveScript="fetch('http://analysis-matrix:8792/healthz',{signal:AbortSignal.timeout(4000)}).then(r=>{console.log(r.status);process.exitCode=r.status===200?0:1}).catch(()=>{process.exitCode=1})";
   const positive=await runProbe('docker',['run','--rm','--network','container:'+project+'-routing-1','--read-only','--cap-drop','ALL','--entrypoint','node',playwright,'-e',positiveScript],{timeout:15000,maxBuffer:4096});
   expect(positive.stdout.trim(),'real private worker positive control').toBe('200');
   const {stdout:raw}=await runProbe('docker',['run','--rm','--network',project+'_ingress','--label','maps.local.feature=p05-t030-untrusted-client','--read-only','--cap-drop','ALL','--entrypoint','node',playwright,'-e',script],{timeout:60000,maxBuffer:1<<20});
   type Probe={status?:number;type?:string;bytes?:number;leak?:boolean;catalogue?:boolean;error?:string};
   const out=JSON.parse(raw.split('\n').filter(Boolean).pop()!) as {direct:Record<string,Probe>;ingress:Record<string,Probe>};
   const results:Record<string,unknown>={};
   for(const [scope,entries] of Object.entries(out))for(const [name,v] of Object.entries(entries)){
    expect(v.leak??false,scope+' '+name).toBe(false);
    results[scope+' '+name]={status:v.status??null,error:v.error??null,type:v.type??null,bytes:v.bytes??null,catalogue:v.catalogue??null};
   }
   const d=out.direct;
   // The edge accepts only the Gateway's client certificate; plaintext is refused.
   expect(d['edge-tls-no-client-cert'].status,'edge without client certificate').toBeUndefined();
   expect(d['edge-tls-no-client-cert'].error).toBeTruthy();
   expect(d['edge-plain'].status??0).not.toBe(200);
   // The Gateway is reachable on the ingress network, but forged identity headers carry no authority.
   for(const k of ['gateway-forged-read','gateway-forged-overlay','gateway-forged-resource'])expect(d[k].status,k).toBe(401);
   expect([400,401]).toContain(d['gateway-forged-worker'].status);
   expect(Number(await scalar(`SELECT count(*) FROM spatial.delivery_job_audit WHERE job_id='${job}' AND event='completed'`))).toBe(0);
   expect(d['gateway-internal-admin'].status).not.toBe(200);
   for(const k of Object.keys(d).filter(k=>k.startsWith('gateway-actuator-')))expect(d[k].status,k).not.toBe(200);
   // maps-public serves only registered public snapshot names; no catalogue or function discovery.
   for(const k of ['public-catalog','public-function','public-root','public-metrics','public-private-table']){
    expect(d[k].status,k).not.toBe(200);
    expect(d[k].catalogue??false,k).toBe(false);
   }
   // Engine, catalogue, domain and data services have no address on the ingress network.
   for(const k of ['martin','spatial','routing','identity','database','identity-database','identity-cache','assets','analysis-matrix']){
    expect(d[k].status,k).toBeUndefined();expect(['ENOTFOUND','EAI_AGAIN'],k).toContain(d[k].error);
   }
   // Through the trusted ingress, operator and catalogue paths never return data.
   for(const [p,v] of Object.entries(out.ingress)){
    expect(v.status,p).toBeDefined();
    if(v.status===200)expect(v.type??'',p).toMatch(/^text\/html/);
    expect(v.catalogue??false,p+' '+v.status+' '+v.type).toBe(false);
   }
   for(const p of ['/actuator/health','/actuator/env','/metrics','/healthz','/readyz'])expect(out.ingress[p].status,p).toBe(404);
   for(const p of ['/public/'+pub.revision+'/catalog','/public/'+pub.revision+'/public_fixture/0/0/0.mvt'])expect(out.ingress[p].status,p).toBe(404);
   expect([400,401,404]).toContain(out.ingress['/api/v1/internal/admin/users'].status);
   const authenticatedSQL=await Promise.all([
    A.ctx.request.get(origin+'/api/v1/areas/'+area.id+'?sql=SELECT'),
    A.ctx.request.get(origin+'/api/v1/areas/overlay/0/0/0?query=1'),
   ]);
   for(const response of authenticatedSQL){
    expect(response.status()).toBe(400);
    expect(leaks(await body(response),[canary])).toEqual([]);
   }
   // No service of the owned project publishes a host port.
   const ports=await command(['ps','--filter','label=com.docker.compose.project='+project,'--format','{{.Names}}\t{{.Ports}}']);
   const published=ports.split('\n').filter(line=>line.includes('->'));
   expect(published).toEqual([]);
   Object.assign(observations,{client:{network:project+'_ingress',image:playwright,forged_headers:Object.keys(forged)},results,host_published_ports:published,
    containers:ports.split('\n').length,worker_job_completed:false,authenticated_sql_query_statuses:authenticatedSQL.map(response=>response.status())});
  }finally{await info.attach('p05-t030-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 // P08 shared points for the hole/island fixture: inside part 1, inside its hole, inside the island part.
 const inside=[76.201,12.201] as const,hole=[76.2075,12.2075] as const,island=[79.03,12.03] as const;

 test('original P08-T026 archive removes current discovery without deleting history',async({},info)=>{
  test.setTimeout(90000);
  const observations:Record<string,unknown>={fixture:matrix};
  try{
   await keepActive(A,B,viewer);
   const fixture=await holeIsland(),canary='P08-T026 '+randomUUID();
   const area=await createHoleIsland(A,canary+' rev1',{t026:'rev1'});
   await permission(A,area.id,1,'grant',viewer.subject,['read']);
   const put=await A.ctx.request.put(origin+'/api/v1/areas/'+area.id,{data:{name:canary+' rev2',geometry:fixture.geometry,attributes:{t026:'rev2'}},headers:mutationHeaders(A.csrf,origin,{'If-Match':area.etag})});
   expect(put.status()).toBe(200);const rev2=await put.json();expect(rev2.revision).toBe(2);
   const discovery=async()=>({
    list_a:(await listIDsOf(A.ctx)).includes(area.id),
    overlay_a:(await overlayIDs(A.ctx)).includes(area.id),overlay_viewer:(await overlayIDs(viewer.ctx)).includes(area.id),
    point_a:(await atPoint(A.ctx,...inside)).includes(area.id),point_viewer:(await atPoint(viewer.ctx,...inside)).includes(area.id),
    island_a:(await atPoint(A.ctx,...island)).includes(area.id),hole_a:(await atPoint(A.ctx,...hole)).includes(area.id),
   });
   const before=await discovery();
   expect(before).toEqual({list_a:true,overlay_a:true,overlay_viewer:true,point_a:true,point_viewer:true,island_a:true,hole_a:false});
   const revisionsBefore=Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE area_id='${area.id}'`));
   expect(revisionsBefore).toBe(2);
   // A stale If-Match cannot archive.
   const stale=await A.ctx.request.post(origin+'/api/v1/areas/'+area.id+'/archive',{data:{},headers:mutationHeaders(A.csrf,origin,{'If-Match':area.etag})});
   expect(stale.status()).toBe(412);
   const archived=await A.ctx.request.post(origin+'/api/v1/areas/'+area.id+'/archive',{data:{},headers:mutationHeaders(A.csrf,origin,{'If-Match':rev2.etag})});
   expect(archived.status()).toBe(200);
   const archive=await archived.json();expect(archive.revision).toBe(3);expect(archive.lifecycle).toBe('archived');
   const after=await discovery();
   expect(after).toEqual({list_a:false,overlay_a:false,overlay_viewer:false,point_a:false,point_viewer:false,island_a:false,hole_a:false});
   // Authorised history and the current archived record remain readable; nothing was deleted.
   const historyOf=async(ctx:BrowserContext)=>{const r=await ctx.request.get(origin+'/api/v1/areas/'+area.id+'/history');return {status:r.status(),raw:await body(r)};};
   const historyA=await historyOf(A.ctx),historyViewer=await historyOf(viewer.ctx),historyB=await historyOf(B.ctx);
   expect(historyA.status).toBe(200);expect(historyViewer.status).toBe(200);
   const items=JSON.parse(historyA.raw.toString()).items as {revision:number;lifecycle:string;operation:string;summary?:{area_m2:number;holes:number;parts:number}}[];
   expect(items.map(i=>[i.revision,i.lifecycle]).sort()).toEqual([[1,'active'],[2,'active'],[3,'archived']]);
   expect(JSON.parse(historyViewer.raw.toString()).items).toEqual(items);
   for(const item of items)if(item.summary){expect(item.summary.parts).toBe(2);expect(item.summary.holes).toBe(1);expect(Math.abs(item.summary.area_m2-fixture.area_m2)).toBeLessThanOrEqual(Math.max(fixture.tolerance.area_absolute_m2,fixture.tolerance.area_relative*fixture.area_m2));}
   const current=await A.ctx.request.get(origin+'/api/v1/areas/'+area.id);expect(current.status()).toBe(200);
   const currentView=await current.json();expect(currentView.lifecycle).toBe('archived');expect(currentView.revision).toBe(3);
   expect(JSON.parse(currentView.document_json).name).toBe(canary+' rev2');
   expect(Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE area_id='${area.id}'`))).toBe(3);
   // CP-049: B is denied exactly like an unknown ID.
   const unknownHistory=await B.ctx.request.get(origin+'/api/v1/areas/'+unknownID+'/history');
   expect(historyB.status).toBe(404);expect(unknownHistory.status()).toBe(404);
   expect(normalizedError(historyB.raw)).toEqual(normalizedError(await body(unknownHistory)));
   expect(leaks(historyB.raw,[canary,area.id])).toEqual([]);
   Object.assign(observations,{area:{id_hash:fingerprint(area.id),summary:area.summary},discovery_before:before,stale_archive:{status:stale.status(),code:errorCode(await body(stale))},
    archive:{status:archived.status(),revision:archive.revision,lifecycle:archive.lifecycle,request_id:requestID(archived)},discovery_after:after,
    history:{owner:historyA.status,granted_viewer:historyViewer.status,items:items.map(i=>({revision:i.revision,lifecycle:i.lifecycle,operation:i.operation})),ungranted:historyB.status,unknown:unknownHistory.status()},
    current:{revision:currentView.revision,lifecycle:currentView.lifecycle},revisions_retained:3});
  }finally{await info.attach('p08-t026-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P08-T032 edit read-your-write refreshes only permitted live overlays',async({},info)=>{
  test.setTimeout(150000);
  const observations:Record<string,unknown>={fixture:matrix};
  let page:Page|undefined;
  try{
   await keepActive(A,B);
   const canary='P08-T032 '+randomUUID();
   const area=await createHoleIsland(A,canary,{t032:'rev1'});
   const pub=await publicFixture(anonymous);
   const publicTileURL=origin+'/public/'+pub.revision+'/tiles/'+pub.tile.z+'/'+pub.tile.x+'/'+pub.tile.y+'.mvt';
   const tileSHA=async()=>{const r=await anonymous.request.get(publicTileURL,{headers:{'Accept-Encoding':'identity'}});expect(r.status()).toBe(200);return createHash('sha256').update(await body(r)).digest('hex');};
   const basemapBefore=await basemapIdentity(),tileBefore=await tileSHA();
   const bBefore={item:(await B.ctx.request.get(origin+'/api/v1/areas/'+area.id)).status(),overlay:(await overlayIDs(B.ctx)).includes(area.id)};
   expect(bBefore).toEqual({item:404,overlay:false});
   page=await A.ctx.newPage();
   await mapReadyAt(page,'?lon=76.21&lat=12.21&z=12');
   await openLevel(page,'layers');await page.getByRole('switch',{name:/My areas/}).check();
   await expect(privateChoice(page,area.id)).toContainText('revision 1',{timeout:15000});
   await openAreaStudio(page);
   await page.getByLabel('Saved area search',{exact:true}).fill(canary);
   await page.getByRole('button',{name:'Find saved areas',exact:true}).click();
   await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Choose a matching saved area');
   await page.getByLabel('Saved area',{exact:true}).selectOption(area.id);
   await page.getByRole('button',{name:'Load selected area',exact:true}).click();
   await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Loaded saved revision 1');
   await page.getByLabel('Area ring',{exact:true}).selectOption({label:'Part 1 · outer 0'});
   const edited=76.19999;
   await page.getByLabel('Area longitude',{exact:true}).fill(String(edited));
   await page.getByRole('button',{name:'Apply area coordinate',exact:true}).click();
   const saveResponse=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/areas/'+area.id&&r.request().method()==='PUT');
   const refreshed=page.waitForResponse(async r=>new URL(r.url()).pathname.includes('/areas/overlay/')&&r.status()===200
    // The page drops an overlay answer it no longer needs; its body cannot be read and it is not the one awaited.
    &&!!(await r.json().catch(()=>null))?.features.some((f:{id:string;properties:{revision:number}})=>f.id===area.id&&f.properties.revision===2));
   await page.getByRole('button',{name:'Save area',exact:true}).click();
   const saved=await saveResponse;expect(saved.status()).toBe(200);const savedAt=Date.now();
   await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 2');
   const overlayFeature=(await (await refreshed).json()).features.find((f:{id:string})=>f.id===area.id);
   expect(JSON.stringify(overlayFeature.geometry.coordinates)).toContain(String(edited));
   const ownerRead=await A.ctx.request.get(origin+'/api/v1/areas/'+area.id);expect(ownerRead.status()).toBe(200);
   const ownerView=await ownerRead.json();expect(ownerView.revision).toBe(2);
   expect(JSON.stringify(JSON.parse(ownerView.document_json).geometry.coordinates)).toContain(String(edited));
   await page.getByRole('button',{name:'Close area studio',exact:true}).click();
   await openLevel(page,'layers');
   await expect(privateChoice(page,area.id)).toContainText('revision 2');
   const visibleMs=Date.now()-savedAt;
   // Ungranted B stays denied exactly like an unknown ID; public bytes are unchanged.
   const bItem=await B.ctx.request.get(origin+'/api/v1/areas/'+area.id),bUnknown=await B.ctx.request.get(origin+'/api/v1/areas/'+unknownID);
   expect(bItem.status()).toBe(404);expect(normalizedError(await body(bItem))).toEqual(normalizedError(await body(bUnknown)));
   expect((await overlayIDs(B.ctx)).includes(area.id)).toBe(false);
   expect((await atPoint(B.ctx,...inside)).includes(area.id)).toBe(false);
   expect(await basemapIdentity()).toEqual(basemapBefore);expect(await tileSHA()).toBe(tileBefore);
   Object.assign(observations,{area:{id_hash:fingerprint(area.id),summary:area.summary},edit:{edited_longitude:edited,save_status:saved.status(),request_id:saved.headers()['x-request-id']??null},
    owner:{rendered_revision:2,api_revision:ownerView.revision,overlay_revision:overlayFeature.properties.revision,visible_ms_after_save:visibleMs},
    ungranted_b:{before:bBefore,item:bItem.status(),overlay_contains:false,point_contains:false},basemap:{before:basemapBefore,unchanged:true,public_tile_sha256:tileBefore}});
  }finally{if(page)await page.close();await info.attach('p08-t032-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });

 test('original P08-T033 revocation during a pending overlay response cannot resurrect the area',async({},info)=>{
  test.setTimeout(150000);
  const observations:Record<string,unknown>={fixture:matrix};
  let page:Page|undefined,release:()=>void=()=>{},released=false,routed=false;
  try{
   await keepActive(A,B);
   const area=await createHoleIsland(A,'P08-T033 '+randomUUID(),{t033:'private'});
   await permission(A,area.id,1,'grant',B.subject,['read']);
   expect((await overlayIDs(B.ctx)).includes(area.id)).toBe(true);
   // Positive control: the rendered path shows the granted area to B.
   const control=await B.ctx.newPage();
   await mapReadyAt(control,'?lon=76.21&lat=12.21&z=12');
   await openLevel(control,'layers');await control.getByRole('switch',{name:/My areas/}).check();
   await expect(privateChoice(control,area.id)).toHaveCount(1,{timeout:15000});
   await expect.poll(()=>pinkPixels(control),{timeout:15000}).toBeGreaterThan(10);
   await control.close();
   page=await B.ctx.newPage();
   await mapReadyAt(page,'?lon=76.21&lat=12.21&z=12');
   await page.evaluate(id=>{(window as any).__areaSeen=[];new MutationObserver(()=>{if(document.querySelector('[data-area-id="'+id+'"]'))(window as any).__areaSeen.push(Math.round(performance.now()));}).observe(document.body,{subtree:true,childList:true,attributes:true});},area.id);
   const timeline:Record<string,number>={};const t0=Date.now();const mark=(k:string)=>{timeline[k]=Date.now()-t0;};
   let held=false,overlayRequests=0;const barrier=new Promise<void>(resolve=>release=resolve);
   await page.route('**/api/v1/areas/overlay/**',async route=>{
    overlayRequests++;
    if(overlayRequests>1){await route.continue();return;}
    const actual=await route.fetch();
    const features=(await actual.json()).features as {id:string}[];
    expect(features.map(f=>f.id)).toContain(area.id);
    held=true;mark('held_authorised_response');await barrier;
    try{await route.fulfill({response:actual});mark('delivered_held_response');}catch{mark('held_response_not_deliverable');}
   });routed=true;
   await openLevel(page,'layers');await page.getByRole('switch',{name:/My areas/}).check();
   await expect.poll(()=>held,{timeout:10000}).toBe(true);
   const epochBefore=await epochOf(area.id);
   const sessionCheck=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/maps-session/session',{timeout:9000});
   const revoke=await permission(A,area.id,1,'revoke',B.subject);mark('revoked');
   expect(revoke.epoch).toBe(epochBefore+1);
   const checked=await sessionCheck;expect(checked.status()).toBe(200);mark('authority_refreshed');
   // The authority refresh cannot complete while the held private read is pending; it fails closed.
   await expect(page.getByRole('status',{name:'Private content status',exact:true})).toContainText('Private content is hidden because access could not be verified',{timeout:6000});mark('private_scope_cleared');
   released=true;release();
   await expect.poll(()=>overlayRequests,{timeout:12000}).toBeGreaterThan(1);
   await page.waitForTimeout(1500);
   const seen=await page.evaluate(()=>(window as any).__areaSeen as number[]);
   expect(seen,'the revoked area must never be drawn').toEqual([]);
   await expect(privateChoice(page,area.id)).toHaveCount(0);
   expect(await pinkPixels(page)).toBe(0);
   const next=await B.ctx.request.get(origin+'/api/v1/areas/'+area.id);expect(next.status()).toBe(404);
   expect((await overlayIDs(B.ctx)).includes(area.id)).toBe(false);
   Object.assign(observations,{area:{id_hash:fingerprint(area.id),summary:area.summary},control:{rendered_for_b:true},epoch:{before:epochBefore,after_revoke:revoke.epoch},
    timeline,overlay_requests:overlayRequests,area_drawn_after_hold:seen.length,next_read:next.status(),overlay_after:false});
  }finally{
   released=true;release();
   if(page){if(routed)await page.unroute('**/api/v1/areas/overlay/**').catch(()=>{});await page.close();}
   await info.attach('p08-t033-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
  }
 });

 // P05-T029 and P08-T036 share one real idle expiry (the Go relay's 5-minute idle bound;
 // status polling never extends it). Editor D holds an unsaved draft in two independent
 // sessions. Session X re-authenticates as D and resumes; session Y re-authenticates as B.
 test('original P05-T029 and P08-T036 session expiry clears private UI and keeps the draft only for its editor',async({},info)=>{
  test.setTimeout(660000);
  const observations:Record<string,unknown>={fixture:matrix,idle_bound_ms:300000,client_bound_ms:8000};
  const X=await openContext(),Y=await openContext();
  const draftX='P08-T036 draft '+randomUUID(),draftY='P08-T036 other '+randomUUID(),searchName='P05-T029 private '+randomUUID();
  const canaryRequests:{ctx:string;method:string;path:string;at:number}[]=[];const t0=Date.now();const timeline:Record<string,number>={};const mark=(k:string)=>{timeline[k]=Date.now()-t0;};
  const watch=(label:string,p:Page)=>p.on('request',r=>{const data=r.postData()??'';if([draftX,draftY].some(c=>r.url().includes(c)||data.includes(c)))canaryRequests.push({ctx:label,method:r.method(),path:new URL(r.url()).pathname,at:Date.now()-t0});});
  const dPhone=number(27);
  const draft=async(p:Page,name:string)=>{
   await openAreaStudio(p);await p.getByText('Import area',{exact:true}).click();
   await p.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name,geometry:polygon,attributes:{draft:'unsaved'}}}));
   await p.getByRole('button',{name:'Preview import',exact:true}).click();await p.getByRole('button',{name:'Use imported draft',exact:true}).click();
   await expect(p.getByText('Imported document is now the draft.')).toBeVisible();
   await p.getByRole('button',{name:'Close area studio',exact:true}).click();
  };
  const browserState=async(p:Page)=>p.evaluate(async()=>({url:location.href,local:Object.entries(localStorage),session:Object.entries(sessionStorage),cookie:document.cookie,
   idb:'databases' in indexedDB?(await indexedDB.databases()).map(d=>d.name??''):[],caches:'caches' in self?await caches.keys():[]}));
  try{
   // The search field is offered with an attached release only.
   await nationalRelease(true);
   const pX=await X.newPage(),pY=await Y.newPage();watch('X',pX);watch('Y',pY);
   await mapReadyAt(pX,'?lon=77.603&lat=12.977&z=15');await signIn(pX,dPhone);
   const sx=await session(X);expect(sx.subject).toMatch(uuid);
   await provision(sx.subject,'editor');
   const D:Actor={name:'editor-d',ctx:X,subject:sx.subject,csrf:sx.csrf};
   const area=await createArea(D,searchName,{t029:'private-layer'});
   await mapReadyAt(pX,'?lon=77.603&lat=12.977&z=15');
   await openLevel(pX,'layers');await pX.getByRole('switch',{name:/My areas/}).check();
   await expect(privateChoice(pX,area.id)).toHaveCount(1,{timeout:15000});
   await expect.poll(()=>pinkPixels(pX),{timeout:15000}).toBeGreaterThan(10);
   await openOwnArea(pX,searchName,searchName);
   // The field still holds the name, and the same text again is no change, so the visitor clears it first.
   await searchField(pX).fill('');await searchField(pX).fill(searchName);await expect(pX.getByRole('option').filter({hasText:searchName})).toHaveCount(1,{timeout:15000});
   // The search bar keeps the opened area while other levels are shown, so it is read in the page and not only on screen.
   const matches=pX.getByRole('navigation',{name:'Search and account',exact:true});
   await expect(matches.getByRole('article',{name:'Private area',exact:true})).toContainText(searchName);
   await draft(pX,draftX);
   await mapReadyAt(pY,'?lon=77.603&lat=12.977&z=15');await signIn(pY,dPhone);
   expect((await session(Y)).subject).toBe(D.subject);
   await draft(pY,draftY);
   mark('drafts_ready');
   // No further trusted interaction: wait for the real idle expiry of both sessions.
   await new Promise(r=>setTimeout(r,1500));
   const expiry=Math.max(Date.parse((await session(X)).expires_at),Date.parse((await session(Y)).expires_at));
   expect(expiry-Date.now()).toBeGreaterThan(200000);expect(expiry-Date.now()).toBeLessThanOrEqual(300000);
   await expect.poll(()=>Date.now(),{timeout:320000,intervals:[5000]}).toBeGreaterThan(expiry);
   mark('expired');
   // P05-T029: private layer and search state clear within the adopted client bound.
   await expect(privateChoice(pX,area.id)).toHaveCount(0,{timeout:8000});
   await expect(matches.getByText(searchName)).toHaveCount(0,{timeout:Math.max(500,expiry+8000-Date.now())});
   expect(await pinkPixels(pX)).toBe(0);
   const clearedMs=Date.now()-expiry;expect(clearedMs).toBeLessThanOrEqual(8000);
   expect((await session(X)).authenticated).toBe(false);expect((await session(Y)).authenticated).toBe(false);
   mark('private_ui_cleared');
   // P08-T036: saving after expiry fails safely and creates nothing.
   const areasBefore=Number(await scalar('SELECT count(*) FROM spatial.area_records'));
   // After expiry Studio is closed altogether, so there is no control that could save.
   await openLevel(pX,'account');
   // The account level carries the notice of the ended session; it is read before anyone signs in again.
   const expiredMessage=await pX.locator('body').innerText();
   await expect(pX.getByRole('button',{name:'Open Studio',exact:true})).toHaveCount(0);
   const studio=pX.getByRole('dialog',{name:'Area studio'});
   await expect(pX.getByRole('button',{name:/^Save (as new )?area$/,includeHidden:true})).toHaveCount(0);
   expect(Number(await scalar('SELECT count(*) FROM spatial.area_records'))).toBe(areasBefore);
   const expiredMutation=await X.request.post(origin+'/api/v1/areas',{data:{name:'Expired session negative control',geometry:polygon,attributes:{}},headers:mutationHeaders(D.csrf,origin)});
   expect(expiredMutation.status()).toBe(401);
   expect(Number(await scalar('SELECT count(*) FROM spatial.area_records'))).toBe(areasBefore);
   const beforeReauth=canaryRequests.filter(r=>r.at>=timeline.expired);
   expect(beforeReauth).toEqual([]);
   const stored:Record<string,unknown>={};
   for(const [label,p] of [['X',pX],['Y',pY]] as const){
    const state=await browserState(p);stored[label]={url_has_draft:false,local_keys:state.local.map(([k])=>k),session_keys:state.session.map(([k])=>k),idb:state.idb,caches:state.caches};
    expect(leaks(JSON.stringify(state),[draftX,draftY])).toEqual([]);
   }
   // Same editor re-authenticates in a new tab of X; the original tab resumes and saves the draft.
   const pX2=await X.newPage();watch('X2',pX2);await mapReadyAt(pX2,'');await signIn(pX2,dPhone);mark('reauth_same_editor');
   expect((await session(X)).subject).toBe(D.subject);
   await openLevel(pX,'account');await expect(pX.getByRole('button',{name:'Sign out',exact:true})).toBeVisible({timeout:8000});
   // The user explicitly rechecks access in the original tab; only then do save controls return.
   await openAreaStudio(pX);
   await expect(studio.getByRole('button',{name:/^Save (as new )?area$/})).toHaveCount(0);
   await expect(pX.getByRole('status',{name:'Persistence status',exact:true})).toContainText(/cleared after access changed/);
   await expect(studio.getByRole('button',{name:'Check saved area access',exact:true})).toBeEnabled({timeout:8000});
   await studio.getByRole('button',{name:'Check saved area access',exact:true}).click();
   const saveX=pX.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/areas'&&r.request().method()==='POST');
   await pX.getByRole('button',{name:'Save area',exact:true}).click();
   const savedX=await saveX;expect(savedX.status()).toBe(200);
   await expect(pX.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
   const resumed=(await savedX.json()).id as string;expect(resumed).toMatch(uuid);
   expect(await scalar(`SELECT owner_subject FROM spatial.resource_authorities WHERE id='${resumed}'`)).toBe(D.subject);
   const readBack=await X.request.get(origin+'/api/v1/areas/'+resumed);expect(readBack.status()).toBe(200);
   expect(JSON.parse((await readBack.json()).document_json).name).toBe(draftX);
   mark('draft_resumed');
   // A different account in Y must not inherit Y's draft.
   const bOwned=async()=>Number(await scalar(`SELECT count(*) FROM spatial.resource_authorities WHERE owner_subject='${B.subject}'`));
   const bBefore=await bOwned();
   const pY2=await Y.newPage();watch('Y2',pY2);await mapReadyAt(pY2,'');await signIn(pY2,number(22));mark('reauth_other_account');
   expect((await session(Y)).subject).toBe(B.subject);
   await openLevel(pY,'account');await expect(pY.getByRole('button',{name:'Sign out',exact:true})).toBeVisible({timeout:8000});
   const studioY=pY.getByRole('dialog',{name:'Area studio'});
   await openAreaStudio(pY);
   // The studio records why the earlier account's draft is gone.
   await expect(studioY.getByLabel('Area longitude',{exact:true})).toHaveValue('');
   await expect(studioY.getByLabel('Area latitude',{exact:true})).toHaveValue('');
   await expect(studioY.getByText('Previous account draft discarded.',{exact:false}).first()).toBeVisible({timeout:8000});
   const checkY=studioY.getByRole('button',{name:'Check saved area access',exact:true});
   if(await checkY.count()){await expect(checkY).toBeEnabled({timeout:8000});await checkY.click();}
   await studioY.getByRole('button',{name:'Save area',exact:true}).click();
   await expect(pY.getByRole('status',{name:'Persistence status',exact:true})).toContainText(/Draw or import an area first/);
   expect(await bOwned()).toBe(bBefore);
   const yRequests=canaryRequests.filter(r=>r.ctx.startsWith('Y')&&r.at>=timeline.expired);
   expect(yRequests).toEqual([]);
   const xRequests=canaryRequests.filter(r=>r.ctx.startsWith('X')&&r.at>=timeline.expired);
   expect(xRequests.map(r=>r.method+' '+r.path)).toEqual(['POST /api/v1/areas']);
   for(const r of canaryRequests)expect(r.path,'draft bytes only reach private area endpoints').toMatch(/^\/api\/v1\/(?:areas|area-editor)(?:\/|$)/);
   // The expiry message explained the safe, same-account recovery path.
   expect(expiredMessage).toMatch(/Unsaved area drafts stay only in this tab for the same account/);
   Object.assign(observations,{editor_d_hash:actorHash(D.subject).slice(0,12),timeline,cleared_ms_after_expiry:clearedMs,private_ui:{layer_cleared:true,search_cleared:true,pixels:0,explanation:true},
    expired_save:{created:0,save_controls:0,studio:'closed',api_status:expiredMutation.status()},storage:stored,canary_requests:canaryRequests,
    same_editor:{resumed_area_hash:fingerprint(resumed),owner_matches:true,name_matches:true},other_account:{discarded:true,b_owned_delta:0}});
   for(const p of [pX,pY,pX2,pY2])await p.close();
  }finally{
   await nationalRelease(false);
   await info.attach('p05-t029-p08-t036-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
  }
 });

 // P05-T005..T008: each forged credential is the relay's own live credential with one targeted change,
 // presented through Caddy, the Java Gateway and the Go edge to the Java verifier. Fresh actors keep
 // their real credential inside its 15-minute lifetime; the shared matrix stays untouched.
 let credentialActor=0;
 async function credentialSubject(name:string){
  const actor=await authenticate(await openContext(),80+credentialActor++,name);await provision(actor.subject,'editor');
  const area=await createArea(actor,'P05 '+name+' '+randomUUID(),{fixture:name});
  // The expired variant needs exp=now-1 strictly after the relay's creation second.
  await new Promise(r=>setTimeout(r,2100));
  return {actor,area:area.id};
 }
 test('original P05-T005 incorrect JWT issuer is rejected',async({},info)=>{
  test.setTimeout(150000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review'};
  try{
   const {actor,area}=await credentialSubject('t005-editor');
   observations.trusted_issuer=authority;
   observations.control=await presentCredential(actor,'valid',area,null);
   observations.untrusted_issuer=await presentCredential(actor,'issuer',area,'issuer');
   expect((observations.untrusted_issuer as any).fixture.after.iss).toBe('https://untrusted-issuer.maps-review.test/maps');
   expect((observations.untrusted_issuer as any).fixture.after.kid).toBe((observations.control as any).fixture.after.kid);
   observations.relay_after_refusal=await expectRelayEnded(actor,area);
  }finally{await info.attach('p05-t005-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });
 test('original P05-T006 incorrect JWT audience is rejected',async({},info)=>{
  test.setTimeout(150000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review'};
  try{
   const {actor,area}=await credentialSubject('t006-editor');
   // The same trusted issuer and key; only the audience differs from this application's (maps-local).
   observations.intended_audience=await presentCredential(actor,'valid',area,null);
   expect((observations.intended_audience as any).fixture.after.aud).toBe('maps-local');
   observations.other_service_audience=await presentCredential(actor,'audience',area,'audience');
   expect((observations.other_service_audience as any).fixture.after.aud).toBe('food-delivery');
   expect((observations.other_service_audience as any).fixture.after.iss).toBe(authority);
   observations.relay_after_refusal=await expectRelayEnded(actor,area);
  }finally{await info.attach('p05-t006-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });
 test('original P05-T007 expired or not-yet-valid session cannot mutate',async({},info)=>{
  test.setTimeout(180000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review',
   clock_policy:{source:'IdentityService docs/maps-identity.md and MapsSessionTokens',skew_seconds:0,issued_at:'inclusive (iat == now is current)',expiry:'exclusive (exp == now is expired)',
    equality_pinned_by:'MapsSessionTokensTest.eachRefusalLogsOnlyTheFirstFailedCheck and lifetimeIsBoundedByAbsoluteSessionExpiryAndEqualityIsInactive'}};
  try{
   const control=await credentialSubject('t007-control');
   observations.inside_policy=await presentCredential(control.actor,'valid',control.area,null);
   for(const [variant,stage] of [['expired','expired'],['premature','premature']] as const){
    // One fresh actor per variant: a refused credential ends its relay.
    const {actor,area}=await credentialSubject('t007-'+variant);
    const presented=await presentCredential(actor,variant,area,stage);
    const now=Math.floor(Date.now()/1000),claims=presented.fixture.after!;
    if(variant==='expired')expect(claims.exp!).toBeLessThan(now);else expect(claims.iat!).toBeGreaterThan(now);
    // No implicit extension: an explicit refresh and an activity ping cannot renew the outside-policy credential.
    const refresh=await actor.ctx.request.post(origin+'/api/v1/maps-session/refresh',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
    const activity=await actor.ctx.request.post(origin+'/api/v1/maps-session/activity',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
    expect(refresh.status(),variant+' refresh').toBe(401);expect(activity.status(),variant+' activity').toBe(401);
    const ended=await expectRelayEnded(actor,area);
    observations[variant]={...presented,refresh:refresh.status(),activity:activity.status(),no_extension:ended,
     claim_offset_seconds:variant==='expired'?claims.exp!-now:claims.iat!-now};
   }
  }finally{await info.attach('p05-t007-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });
 test('original P05-T008 unknown signing key and algorithm substitution fail closed',async({},info)=>{
  test.setTimeout(240000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review'};
  try{
   const fetches=async()=>(await containerLogs('keys-canary')).filter(l=>l.startsWith('KEY_FETCH')).length;
   // Positive canary control: the listener is reachable from Identity's network and logs any fetch.
   const reach=await untrustedClient('identity_data',`fetch('http://keys-canary.maps-review.test:8080/reachability').then(r=>console.log(JSON.stringify({status:r.status})),e=>console.log(JSON.stringify({error:e.cause?.code||e.name})))`,30000);
   expect(reach.status).toBe(404);
   const baseline=await fetches();expect(baseline).toBe(1);
   // The first variant's actor also carries the positive control (a valid re-sign keeps its relay usable);
   // A standalone T008 run (including shared setup) stays inside the Gateway's
   // 30-request/hour client sign-in budget. Combining T005..T008 does not:
   // each OTP and login counts separately. Use a fresh real client per procedure.
   let control:{actor:Actor;area:string}|undefined=await credentialSubject('t008-unknown_kid');
   observations.control=await presentCredential(control.actor,'valid',control.area,null);
   const variants:[string,string][]=[['unknown_kid','key_id'],['untrusted_key','signature'],['alg_none','algorithm'],['alg_hs256','algorithm'],['jku','header'],['x5u','header'],['jwk','header']];
   for(const [variant,stage] of variants){
    const {actor,area}=control??await credentialSubject('t008-'+variant);control=undefined;
    const presented=await presentCredential(actor,variant,area,stage);
    if(variant==='unknown_kid')expect(presented.fixture.after!.kid).toBe('maps-unknown-signing-key');
    if(variant.startsWith('alg_'))expect(presented.fixture.after!.alg).toBe(variant==='alg_none'?'none':'HS256');
    if(['jku','x5u','jwk'].includes(variant))expect(presented.fixture.after!.header_fields).toContain(variant);
    observations[variant]={...presented,relay_after_refusal:await expectRelayEnded(actor,area)};
   }
   const after=await fetches();
   expect(after,'no token-supplied key URL was fetched').toBe(baseline);
   observations.key_url_fetches={canary_control:baseline,after_variants:after,token_supplied_fetches:after-baseline};
  }finally{await info.attach('p05-t008-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });
 test('original P05-T013 credentialed CORS allows only configured origins',async({},info)=>{
  test.setTimeout(120000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review'};
  try{
   await keepActive(A);
   const foreign='https://attacker.maps-review.example',canary='T013-'+randomUUID();
   const area=await createArea(A,'P05-T013 '+randomUUID(),{t013:canary});
   const pub=await publicFixture(anonymous);
   const cors=(r:APIResponse)=>{const h=r.headers();return {status:r.status(),allow_origin:h['access-control-allow-origin']??null,allow_credentials:h['access-control-allow-credentials']??null,
    allow_methods:h['access-control-allow-methods']??null,allow_headers:h['access-control-allow-headers']??null,expose_headers:h['access-control-expose-headers']??null,vary:h['vary']??null};};
   const preflight=(ctx:BrowserContext,url:string,from:string,method:string,headers?:string)=>ctx.request.fetch(origin+url,{method:'OPTIONS',headers:{Origin:from,
    'Access-Control-Request-Method':method,...(headers?{'Access-Control-Request-Headers':headers}:{})}});
   const privateHeaders='content-type,idempotency-key,x-csrf-token';
   const results:Record<string,ReturnType<typeof cors>>={};
   const record=async(name:string,r:Promise<APIResponse>)=>{const v=await r;results[name]=cors(v);return v;};
   const before=await counts();
   // Preflights: private credentialed routes are same-origin only; public routes are credential-free.
   await record('private-preflight-approved',preflight(A.ctx,'/api/v1/areas',origin,'POST',privateHeaders));
   await record('private-preflight-unapproved',preflight(A.ctx,'/api/v1/areas',foreign,'POST',privateHeaders));
   await record('private-put-preflight-unapproved',preflight(A.ctx,'/api/v1/areas/'+area.id,foreign,'PUT',privateHeaders));
   await record('public-asset-preflight-approved',preflight(anonymous,'/public/'+pub.revision+'/basemap.json',origin,'GET'));
   await record('public-asset-preflight-unapproved',preflight(anonymous,'/public/'+pub.revision+'/basemap.json',foreign,'GET'));
   await record('public-directions-preflight-approved',preflight(anonymous,'/api/v1/routes/directions',origin,'POST','content-type'));
   await record('public-directions-preflight-unapproved',preflight(anonymous,'/api/v1/routes/directions',foreign,'POST','content-type'));
   // Actual credentialed requests carrying A's cookie.
   const approvedRead=await record('private-read-approved',A.ctx.request.get(origin+'/api/v1/areas/'+area.id,{headers:{Origin:origin}}));
   const foreignRead=await record('private-read-unapproved',A.ctx.request.get(origin+'/api/v1/areas/'+area.id,{headers:{Origin:foreign}}));
   const foreignWrite=await record('private-write-unapproved',A.ctx.request.post(origin+'/api/v1/areas',{data:{name:'T013 foreign '+canary,geometry:polygon,attributes:{}},headers:mutationHeaders(A.csrf,foreign)}));
   const foreignSession=await record('session-unapproved',A.ctx.request.get(origin+'/api/v1/maps-session/session',{headers:{Origin:foreign}}));
   await record('public-asset-approved',anonymous.request.get(origin+'/public/'+pub.revision+'/basemap.json',{headers:{Origin:origin}}));
   await record('public-asset-unapproved',anonymous.request.get(origin+'/public/'+pub.revision+'/basemap.json',{headers:{Origin:foreign}}));
   const after=await counts();
   observations.results=results;
   // No wildcard origin and no credentialed CORS grant anywhere.
   for(const [name,v] of Object.entries(results)){
    expect(v.allow_origin,name).not.toBe('*');
    expect(v.allow_credentials,name).toBeNull();
   }
   // An unapproved origin receives no CORS grant, no private bytes and no mutation.
   for(const name of Object.keys(results).filter(n=>n.endsWith('-unapproved')))expect(results[name].allow_origin,name).toBeNull();
   for(const name of ['private-preflight-unapproved','private-put-preflight-unapproved','public-asset-preflight-unapproved','public-directions-preflight-unapproved'])
    expect(results[name].status,name).toBeGreaterThanOrEqual(400);
   expect(foreignRead.status()).toBe(403);expect(leaks(await body(foreignRead),[canary,area.id])).toEqual([]);
   expect(foreignWrite.status()).toBe(403);expect(delta(before,after)).toEqual(noChange());
   expect(leaks(await body(foreignSession),[A.csrf,A.subject])).toEqual([]);
   // The configured origin reads its own data same-origin, with no CORS grant for private responses.
   expect(approvedRead.status()).toBe(200);expect(results['private-read-approved'].allow_origin).toBeNull();
   expect(results['private-preflight-approved'].allow_origin).toBeNull();expect(results['private-preflight-approved'].status).toBeGreaterThanOrEqual(400);
   // Public credential-free routes grant the configured origin only the methods/headers those routes need.
   expect(results['public-asset-preflight-approved'].allow_origin).toBe(origin);
   expect(results['public-asset-approved'].allow_origin).toBe(origin);
   const methods=(v:string|null)=>(v??'').split(',').map(m=>m.trim().toUpperCase()).filter(Boolean).sort();
   expect(methods(results['public-asset-preflight-approved'].allow_methods)).toEqual(['GET','HEAD']);
   observations.public_directions_preflight_approved=results['public-directions-preflight-approved'];
   if(results['public-directions-preflight-approved'].status<400){
    expect(methods(results['public-directions-preflight-approved'].allow_methods)).toEqual(['POST']);
    expect(methods(results['public-directions-preflight-approved'].allow_headers)).toEqual(['CONTENT-TYPE']);
   }
  }finally{await info.attach('p05-t013-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });
 test('original P05-T027 rate limits cover identity network and expensive operations',async({},info)=>{
  test.setTimeout(260000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review',
   adopted:{actor_export:{owner:'Go relay platform.browser_identity_admission (internal/identity/java_relay.go identityQuota)',limit:60,window:'fixed minute (PostgreSQL date_trunc)',code:'ADMISSION_EXCEEDED'},
    actor_expensive:{owner:'Go edge httpapi.Controls Expensive (DefaultControlPolicy)',limit:60,window:'60 s from the first admitted request',code:'RATE_LIMITED'},
    client_private:{owner:'Java ApiGateway MapsGatewayFilter private-client-requests-per-second',limit:30,window:'1 s',code:'ADMISSION_EXCEEDED',trusted_proxy:'172.30.249.10/32 (Caddy)'}}};
  try{
   const X=await authenticate(await openContext(),60,'t027-editor');await provision(X.subject,'editor');
   const area=await createArea(X,'P05-T027 '+randomUUID(),{t027:'x'});
   const other=await createArea(B,'P05-T027 other '+randomUUID(),{t027:'b'});
   // Extra connections that carry X's relay cookie: the quota is the verified actor's, not the connection's.
   const cookie=(await X.ctx.cookies(origin)).find(c=>c.name===relayCookie)!;
   const connections=[X.ctx];
   for(let i=0;i<2;i++){const ctx=paced(await openContext());await ctx.addCookies([cookie]);connections.push(ctx);}
   const forgedVariants:Record<string,string>[]=[{},{'X-Forwarded-For':'203.0.113.7'},{'X-Real-IP':'198.51.100.9'},{Forwarded:'for=192.0.2.44'},{'True-Client-IP':'203.0.113.99','CF-Connecting-IP':'203.0.113.98'},{'X-Forwarded-For':'10.0.0.1, 172.30.249.10'}];
   const exportURL=origin+'/api/v1/resources/'+area.id+'/export';
   // Start inside a fresh fixed minute so the whole 60-request budget falls in one relay window.
   const dbSecond=async()=>Number(await scalar(`SELECT extract(second FROM clock_timestamp())::int`));
   for(let s=await dbSecond();s<1||s>3;s=await dbSecond())await new Promise(r=>setTimeout(r,400));
   const firstAt=Date.now();
   const sent:{i:number;status:number;code:string|null;retry:string|null}[]=[];
   for(let i=0;i<61;i++){
    const r=await connections[i%3].request.get(exportURL,{headers:forgedVariants[i%forgedVariants.length]});
    const raw=await body(r);sent.push({i,status:r.status(),code:r.status()===200?null:errorCode(raw),retry:r.headers()['retry-after']??null});
   }
   expect(sent.slice(0,60).every(x=>x.status===200),'60 requests admitted across connections and spoofed headers').toBe(true);
   const refused=sent[60];
   expect(refused.status).toBe(429);expect(refused.code).toBe('ADMISSION_EXCEEDED');
   const dbRemaining=Number(await scalar(`SELECT ceil(extract(epoch FROM date_trunc('minute',clock_timestamp())+interval '1 minute'-clock_timestamp()))::int`));
   const hint=Number(refused.retry);
   expect(Math.abs(hint-dbRemaining),'Retry-After is the relay window reset').toBeLessThanOrEqual(1);
   // Spoofed client headers on fresh connections cannot obtain a new actor budget.
   const spoofed=[];
   for(const v of forgedVariants.slice(1)){const r=await connections[2].request.get(exportURL,{headers:v});spoofed.push(r.status());}
   expect(spoofed.every(s=>s===429)).toBe(true);
   // Another actor keeps its own capacity on the same expensive operation.
   const fair=await B.ctx.request.get(origin+'/api/v1/resources/'+other.id+'/export');
   expect(fair.status(),'other actor capacity').toBe(200);
   // Follow each advertised reset; a hint must never be early for the limiter that gave it.
   const recovery:{after_ms:number;status:number;code:string|null;retry:string|null}[]=[];
   let wait=hint;
   for(let attempt=0;attempt<4;attempt++){
    await new Promise(r=>setTimeout(r,wait*1000+300));
    const r=await X.ctx.request.get(exportURL),raw=await body(r);
    const entry={after_ms:Date.now()-firstAt,status:r.status(),code:r.status()===200?null:errorCode(raw),retry:r.headers()['retry-after']??null};
    recovery.push(entry);
    if(r.status()===200)break;
    expect(r.status()).toBe(429);
    // The relay window has reset; the only remaining limiter is the edge's rolling actor window.
    expect(entry.code,'relay hint was accurate').toBe('RATE_LIMITED');
    wait=Number(entry.retry);
    expect(wait).toBeGreaterThanOrEqual(1);
    expect(entry.after_ms+wait*1000).toBeLessThanOrEqual(61000+1500);
   }
   expect(recovery.at(-1)!.status,'recovered after the real reset').toBe(200);
   expect(recovery.at(-1)!.after_ms).toBeGreaterThanOrEqual(hint*1000);
   observations.actor={sent_admitted:60,refused,relay_window_remaining_s:dbRemaining,spoofed_statuses:spoofed,other_actor:fair.status(),recovery,connections:3,
    header_variants:forgedVariants.map(v=>Object.keys(v).join('+')||'none')};
   // Client/IP quota at the Java Gateway: one untrusted client floods a private route with rotating forged
   // forwarding headers; a second client on the same ingress keeps capacity; the flood recovers after 1 s.
   const flood=`const forged=${JSON.stringify(forgedVariants)};const out={statuses:{},retry:{},recovered:null};const until=Date.now()+3000;let n=0;
const one=async(h)=>{const r=await fetch('https://maps-review.test/api/v1/areas/overlay/0/0/0',{headers:h});out.statuses[r.status]=(out.statuses[r.status]||0)+1;if(r.status===429){const v=r.headers.get('retry-after');out.retry[v]=(out.retry[v]||0)+1;}await r.arrayBuffer();};
while(Date.now()<until){await Promise.all(Array.from({length:20},()=>one(forged[n++%forged.length])));}
await new Promise(r=>setTimeout(r,1100));const r=await fetch('https://maps-review.test/api/v1/areas/overlay/0/0/0');out.recovered=r.status;console.log(JSON.stringify(out));`;
   const bystander=`const out=[];await new Promise(r=>setTimeout(r,1500));for(let i=0;i<5;i++){const r=await fetch('https://maps-review.test/api/v1/areas/overlay/0/0/0');out.push(r.status);await new Promise(r=>setTimeout(r,250));}console.log(JSON.stringify({statuses:out}));`;
   const cert=path.join(controlDir,'browser-test-ca.crt');
   const client=(script:string)=>runProbe('docker',['run','--rm','--network',project+'_ingress','--label','maps.local.feature=p05-t027-client','--read-only','--cap-drop','ALL',
    '-e','NODE_EXTRA_CA_CERTS=/fixture/root.crt','-v',cert+':/fixture/root.crt:ro','--entrypoint','node',playwrightImage,'-e',script],{timeout:60000,maxBuffer:1<<20}).then(r=>JSON.parse(r.stdout.trim().split('\n').pop()!));
   const [flooded,second]=await Promise.all([client(flood),client(bystander)]);
   const admitted=Object.entries(flooded.statuses).filter(([s])=>s!=='429').reduce((a,[,c])=>a+(c as number),0);
   expect(flooded.statuses['429'],'forged forwarding headers cannot mint client buckets').toBeGreaterThan(0);
   expect(admitted,'at most 30 per second for one client across 3+ s').toBeLessThanOrEqual(30*5);
   expect(Object.keys(flooded.retry)).toEqual(['1']);
   expect(flooded.recovered).toBe(401);
   expect(second.statuses.every((s:number)=>s===401),'second client keeps capacity').toBe(true);
   observations.client={flood:flooded,admitted_non_429:admitted,bystander:second.statuses};
  }finally{await info.attach('p05-t027-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});}
 });
 // P05-T009 restarts Identity three times; it runs last in its own browser group.
 test('original P05-T009 signing-key rotation preserves valid session policy',async({},info)=>{
  test.setTimeout(600000);
  const observations:Record<string,unknown>={fixture:matrix,composition:'java_go_review',
   policy:{source:'IdentityService docs/maps-identity.md (Credential time, key rotation and refusal diagnostics)',states:['old-only','overlap','revoked']}};
  let rotated=false;
  try{
   const readOwn=async(actor:Actor,id:string)=>(await actor.ctx.request.get(origin+'/api/v1/areas/'+id)).status();
   const kidOf=async(actor:Actor)=>(await credentialFixture(actor,'report')).before.kid;
   // Old-only: the configured local-1 key signs and verifies.
   const old=await authenticate(await openContext(),70,'t009-old-session');await provision(old.subject,'editor');
   const oldArea=await createArea(old,'P05-T009 old '+randomUUID(),{t009:'old'});
   await permission(A,granted.id,granted.revision,'grant',old.subject,['read']);
   expect(await kidOf(old)).toBe('local-1');
   const states:Record<string,unknown>={'old-only':{old_session_kid:'local-1',old_read:await readOwn(old,oldArea.id)}};
   rotated=true;
   await keepActive(old);
   // Overlap: local-2 signs; local-1 credentials still verify.
   states.overlap=await identityRotation('overlap');
   await expect.poll(async()=>readOwn(old,oldArea.id),{timeout:30000,intervals:[1000]}).toBe(200);
   const fresh=await authenticate(await openContext(),71,'t009-new-session');await provision(fresh.subject,'editor');
   const freshArea=await createArea(fresh,'P05-T009 new '+randomUUID(),{t009:'new'});
   expect(await kidOf(fresh)).toBe('local-2');expect(await kidOf(old)).toBe('local-1');
   const overlapGrants={old_on_granted:(await old.ctx.request.get(origin+'/api/v1/resources/'+granted.id)).status(),
    fresh_on_granted:(await fresh.ctx.request.get(origin+'/api/v1/resources/'+granted.id)).status(),fresh_on_old_private:await readOwn(fresh,oldArea.id),old_on_fresh_private:await readOwn(old,freshArea.id)};
   expect(overlapGrants).toEqual({old_on_granted:200,fresh_on_granted:404,fresh_on_old_private:404,old_on_fresh_private:404});
   Object.assign(states.overlap as object,{old_kid:'local-1',new_kid:'local-2',old_read:200,new_read:await readOwn(fresh,freshArea.id),grants:overlapGrants});
   expect((states.overlap as any).new_read).toBe(200);
   // Revoked: local-1 is removed from the verification set. Both relays stay inside their idle bound.
   await keepActive(old,fresh);
   states.revoked=await identityRotation('revoked');
   await expect.poll(async()=>readOwn(fresh,freshArea.id),{timeout:30000,intervals:[1000]}).toBe(200);
   const before=await counts(),mark=(await verifierRefusals()).length;
   const oldRead=await old.ctx.request.get(origin+'/api/v1/areas/'+oldArea.id),oldRaw=await body(oldRead);
   const oldWrite=await old.ctx.request.post(origin+'/api/v1/areas',{data:{name:'T009 revoked',geometry:polygon,attributes:{}},headers:mutationHeaders(old.csrf)});
   const oldGranted=await old.ctx.request.get(origin+'/api/v1/resources/'+granted.id);
   const refusals=(await verifierRefusals()).slice(mark);
   expect([oldRead.status(),oldWrite.status(),oldGranted.status()]).toEqual([401,401,401]);
   expect(errorCode(oldRaw)).toBe('SIGN_IN_REQUIRED');expect(jwtShape.test(oldRaw.toString())).toBe(false);
   expect(delta(before,await counts())).toEqual(noChange());
   expect(new Set(refusals.map(r=>r.stage))).toEqual(new Set(['key_id']));
   const revokedGrants={fresh_read:await readOwn(fresh,freshArea.id),fresh_on_granted:(await fresh.ctx.request.get(origin+'/api/v1/resources/'+granted.id)).status(),fresh_on_old_private:await readOwn(fresh,oldArea.id)};
   expect(revokedGrants).toEqual({fresh_read:200,fresh_on_granted:404,fresh_on_old_private:404});
   const relogin=await authenticate(await openContext(),72,'t009-after-revocation');
   expect(await kidOf(relogin)).toBe('local-2');
   Object.assign(states.revoked as object,{old_session:{read:oldRead.status(),write:oldWrite.status(),granted:oldGranted.status(),verifier:[...new Set(refusals.map(r=>r.stage))]},
    new_session:revokedGrants,relogin_kid:'local-2',table_delta:'none'});
   observations.states=states;
  }finally{
   if(rotated)observations.restored=await identityRotation('old-only').catch(()=>'restore failed');
   await info.attach('p05-t009-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
  }
 });
});

test('original P05-T010 login regenerates the session and logout prevents replay',async({page,context,browser},info)=>{
 requireReview();
 await fixtureOwner();
 const observations:Record<string,unknown>={composition:'java_go_review'};
 const jars:BrowserContext[]=[];
 try{
  await page.goto(origin+'/');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  const initial=await session(context);
  expect(initial.authenticated).toBe(false);
  const pre=(await context.cookies(origin)).find(c=>c.name==='__Host-maps-login-'+hostCookieSuffix);
  if(!pre)throw Error('Pre-login session identifier missing');
  await signIn(page,number(41));
  const active=await session(context);
  expect(active.authenticated).toBe(true);expect(active.subject).toMatch(uuid);
  const cookies=await context.cookies(origin);
  const post=cookies.find(c=>c.name==='__Host-maps-'+hostCookieSuffix);
  if(!post)throw Error('Post-login credential missing');
  expect(cookies.some(c=>c.name===pre.name)).toBe(false);
  expect(post.value).not.toBe(pre.value);
  const attributes={name_prefix:'__Host-',domain:post.domain,host_only:!post.domain.startsWith('.'),path:post.path,secure:post.secure,http_only:post.httpOnly,same_site:post.sameSite,session_cookie:post.expires===-1};
  expect(attributes).toMatchObject({domain:new URL(origin).hostname,host_only:true,path:'/',secure:true,http_only:true,same_site:'Strict'});
  expect(active.csrf).not.toBe(initial.csrf);
  await provision(active.subject,'editor');
  const created=await context.request.post(origin+'/api/v1/areas',{data:{name:'P05-T010 session control '+randomUUID(),geometry:polygon,attributes:{}},headers:mutationHeaders(active.csrf)});
  expect(created.status()).toBe(200);
  const protectedURL=origin+'/api/v1/areas/'+(await created.json()).id;
  // Replay the pre-login identifier from a separate jar.
  const fixation=await browser.newContext({ignoreHTTPSErrors:loopbackReview});jars.push(fixation);
  await fixation.addCookies([pre]);
  const fixedSession=await session(fixation);
  const fixedRead=await fixation.request.get(protectedURL);
  expect(fixedSession.authenticated).toBe(false);expect(fixedRead.status()).toBe(401);
  // The captured post-login credential works before logout.
  const replay=await browser.newContext({ignoreHTTPSErrors:loopbackReview});jars.push(replay);
  await replay.addCookies([post]);
  const beforeLogout=await replay.request.get(protectedURL);
  expect(beforeLogout.status()).toBe(200);
  const logout=await context.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':active.csrf}});
  expect(logout.status()).toBe(200);
  expect((await context.cookies(origin)).some(c=>c.name===post.name)).toBe(false);
  await replay.addCookies([post]);
  const replayRead=await replay.request.get(protectedURL);
  expect(replayRead.status()).toBe(401);
  await replay.addCookies([post]);
  const replaySession=await session(replay);
  expect(replaySession.authenticated).toBe(false);
  await replay.addCookies([post]);
  const replayWrite=await replay.request.post(origin+'/api/v1/areas',{data:{name:'P05-T010 replay write',geometry:polygon,attributes:{}},headers:mutationHeaders(active.csrf)});
  expect(replayWrite.status()).toBe(401);
  expect(Number(await scalar(`SELECT count(*) FROM spatial.area_revisions WHERE document->>'name'='P05-T010 replay write'`))).toBe(0);
  Object.assign(observations,{pre_login:{name:pre.name,fingerprint:fingerprint(pre.value),secure:pre.secure,http_only:pre.httpOnly,same_site:pre.sameSite},
   post_login:{name:post.name,fingerprint:fingerprint(post.value),...attributes},pre_login_removed:true,identifier_rotated:true,csrf_rotated:true,
   fixation_replay:{authenticated:fixedSession.authenticated,protected_read:fixedRead.status(),request_id:requestID(fixedRead)},
   before_logout:{protected_read:beforeLogout.status()},logout:{status:logout.status(),cookie_cleared:true},
   after_logout:{protected_read:replayRead.status(),session_authenticated:replaySession.authenticated,protected_write:replayWrite.status(),write_persisted:0,request_ids:[requestID(replayRead),requestID(replayWrite)]},
   redaction:'Cookie values are represented by 12-hex SHA-256 fingerprints only.'});
 }finally{
  for(const jar of jars)await jar.close();
  await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});

test('original P05-T012 cookie mutation rejects missing or foreign CSRF proof',async({browser},info)=>{
 requireReview();
 await fixtureOwner();
 const observations:Record<string,unknown>={composition:'java_go_review'};
 const contexts:BrowserContext[]=[];
 try{
  const open=async()=>{const ctx=await browser.newContext({ignoreHTTPSErrors:loopbackReview});contexts.push(ctx);return ctx;};
  const A=await authenticate(await open(),42,'editor-a');await provision(A.subject,'editor');
  const B=await authenticate(await open(),43,'editor-b');await provision(B.subject,'editor');
  expect(A.csrf).not.toBe(B.csrf);
  const endpoint=origin+'/api/v1/areas';
  const document=()=>({name:'P05-T012 csrf '+randomUUID(),geometry:polygon,attributes:{}});
  const hostileOrigin='https://hostile.maps-review.test';
  const attempts:Record<string,{status:number;code:string|null;request_id:string|null;refused_by:string;bytes:number}>={};
  const before=await counts();
  for(const [label,headers] of Object.entries({
   missing:mutationHeaders(undefined),
   foreign:mutationHeaders(B.csrf),
   hostile_origin:mutationHeaders(A.csrf,hostileOrigin),
   missing_origin:{'Idempotency-Key':randomUUID(),'X-CSRF-Token':A.csrf},
  })){
   const r=await A.ctx.request.post(endpoint,{data:document(),headers});
   const raw=await body(r);
   expect(r.status(),label).toBe(403);
   attempts[label]={status:r.status(),code:errorCode(raw),request_id:requestID(r),refused_by:refusedBy(r),bytes:raw.length};
  }
  // Real browser on a same-site, cross-origin page with A's cookie.
  const page=await A.ctx.newPage();
  await page.route(hostileOrigin+'/',route=>route.fulfill({contentType:'text/html',body:'<title>Owned hostile origin</title>'}));
  await page.goto(hostileOrigin+'/');
  const browserResult=await page.evaluate(async({endpoint,doc,csrf,key})=>{
   try{await fetch(endpoint,{mode:'cors',credentials:'include',method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf,'Idempotency-Key':key},body:JSON.stringify(doc)});return 'readable';}
   catch(error){return error instanceof TypeError?'fetch_blocked':'unexpected_error';}
  },{endpoint,doc:document(),csrf:A.csrf,key:randomUUID()});
  const simple=await page.evaluate(async({endpoint,doc})=>{
   try{const r=await fetch(endpoint,{mode:'no-cors',credentials:'include',method:'POST',headers:{'Content-Type':'text/plain'},body:JSON.stringify(doc)});return r.type;}
   catch{return 'fetch_blocked';}
  },{endpoint,doc:document()});
  await page.close();
  expect(browserResult).toBe('fetch_blocked');
  const preflight=await A.ctx.request.fetch(endpoint,{method:'OPTIONS',headers:{Origin:hostileOrigin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type,idempotency-key,x-csrf-token'}});
  expect(preflight.headers()['access-control-allow-origin']).toBeUndefined();
  const afterAttempts=await counts();
  expect(afterAttempts).toEqual(before);
  const legitimate=await A.ctx.request.post(endpoint,{data:document(),headers:mutationHeaders(A.csrf)});
  expect(legitimate.status()).toBe(200);
  const afterLegitimate=await counts();
  expect(delta(afterAttempts,afterLegitimate)).toEqual({area_records:1,area_revisions:1,permission_events:1,mutation_outbox:1,mutation_receipts:1,resource_authorities:1,resource_grants:0});
  Object.assign(observations,{attempts,browser_cross_origin_fetch:browserResult,browser_simple_no_cors_post:simple,
   preflight:{status:preflight.status(),allow_origin:preflight.headers()['access-control-allow-origin']??null,allow_credentials:preflight.headers()['access-control-allow-credentials']??null},
   persisted_delta_attempts:delta(before,afterAttempts),legitimate:{status:legitimate.status(),request_id:requestID(legitimate),persisted_delta:delta(afterAttempts,afterLegitimate)},
   enforcement:'Gateway MapsGatewayFilter exact-Origin admission and CORS allow-list; Go edge JavaAdapter.AuthorizeMutation exact Origin plus session-bound CSRF.'});
 }finally{
  for(const ctx of contexts)await ctx.close();
  await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});

test('original P05-T025 Identity outage never downgrades protected reads to anonymous',async({browser},info)=>{
 test.setTimeout(150000);
 requireReview();
 await fixtureOwner();
 const observations:Record<string,unknown>={composition:'java_go_review',
  cache_policy:{source:'internal/identity/java_client.go',statement:'JavaClient has no positive session cache and no retry layer; each protected request validates the current Java authority.'}};
 const contexts:BrowserContext[]=[];
 let paused=false;
 try{
  const open=async()=>{const ctx=await browser.newContext({ignoreHTTPSErrors:loopbackReview});contexts.push(ctx);return ctx;};
  const actor=await authenticate(await open(),44,'editor');await provision(actor.subject,'editor');
  const name='P05-T025 protected '+randomUUID(),attribute='T025-ATTR-'+randomUUID();
  const created=await createArea(actor,name,{t025:attribute});
  const protectedURLs=['/api/v1/areas/'+created.id,'/api/v1/resources/'+created.id,`/api/v1/resources/${created.id}/tiles/${privateTile.z}/${privateTile.x}/${privateTile.y}.mvt`];
  const secrets=[created.id,name,attribute];
  const healthy:Record<string,number>={};
  for(const url of protectedURLs){const r=await actor.ctx.request.get(origin+url);expect(r.status(),url).toBe(200);healthy[url.replace(created.id,'<id>')]=r.status();}
  const anonymous=await open(),map=await anonymous.newPage();
  const pub=await publicFixture(anonymous);
  const rendered=async()=>{
   if(!(await map.locator('#features').isVisible()))await map.getByText('Rendered public features',{exact:true}).click();
   const features=JSON.parse(await map.locator('#features').innerText());
   expect(features.roads).toContain('osm:way:1');expect(features.pois).toContain('osm:node:2');
   return features;
  };
  await map.goto(origin+'/owned-overlay-client/index.html');
  await expect(map.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
  const featuresBefore=await rendered();
  const publicAssets=[pub.config.tilejson,origin+'/public/'+pub.revision+'/tiles/'+pub.tile.z+'/'+pub.tile.x+'/'+pub.tile.y+'.mvt',pub.style,origin+'/api/v1/countries/IN/postal-codes/123456'];
  paused=true;
  expect(await identityFault('pause')).toBe(true);
  const pausedAt=new Date().toISOString();
  const during:Record<string,unknown>={};
  observations.during=during; // retained on failure too
  for(const url of protectedURLs){
   // Bounded above the edge's 2 s Java call limit and the Gateway's 3 s response timeout so the real outcome and latency are observed.
   const sent=performance.now();
   const r=await actor.ctx.request.get(origin+url,{timeout:20000});
   const elapsed_ms=Math.round(performance.now()-sent);
   const raw=await body(r);
   const code=errorCode(raw),cacheControl=r.headers()['cache-control'];
   during[url.replace(created.id,'<id>')]={status:r.status(),elapsed_ms,code,cache_control:cacheControl??null,bytes:raw.length,request_id:requestID(r)};
   expect(r.status(),url).toBe(503);
   expect(code,url).toBe('AUTHORITY_UNAVAILABLE');
   expect(cacheControl,url).toMatch(/\bno-store\b/);
   expect(leaks(raw,secrets),url).toEqual([]);
   expect(elapsed_ms,url).toBeLessThan(6000);
  }
  const anonymousProtected=await anonymous.request.get(origin+protectedURLs[1]);
  const anonymousRaw=await body(anonymousProtected);
  expect(anonymousProtected.status()).toBe(401);
  expect(errorCode(anonymousRaw)).toBe('SIGN_IN_REQUIRED');
  expect(anonymousProtected.headers()['cache-control']).toMatch(/\bno-store\b/);
  expect(leaks(anonymousRaw,secrets)).toEqual([]);
  const publicDuring:Record<string,number>={};
  for(const url of publicAssets){const r=await anonymous.request.get(url,{headers:{'Accept-Encoding':'identity'}});expect(r.status(),url).toBe(200);publicDuring[new URL(url).pathname.replace(/[0-9a-f]{64}/g,'<release>')]=r.status();}
  await map.reload();
  await expect(map.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
  const featuresDuring=await rendered();
  expect(featuresDuring).toEqual(featuresBefore);
  const resumed=performance.now();
  expect(await identityFault('unpause')).toBe(false);paused=false;
  const attempts:{status:number;elapsed_ms:number}[]=[];
  let consecutive=0;
  await expect.poll(async()=>{
   const r=await actor.ctx.request.get(origin+protectedURLs[0]);
   attempts.push({status:r.status(),elapsed_ms:Math.round(performance.now()-resumed)});
   if(r.status()===200){expect((await r.json()).id).toBe(created.id);consecutive++;}else{expect(r.status()).toBe(503);consecutive=0;}
   return consecutive;
  },{timeout:20000,intervals:[500,1000,1500]}).toBeGreaterThanOrEqual(3);
  const logout=await actor.ctx.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf}});
  expect(logout.status()).toBe(200);
  Object.assign(observations,{healthy,public_features_before:featuresBefore,paused_at:pausedAt,protected_during:during,
   anonymous_protected_during:{status:anonymousProtected.status(),bytes:anonymousRaw.length},public_during:publicDuring,public_features_during:featuresDuring,
   recovery:{attempts,consecutive_success:3},session_cleanup:{logout:logout.status()},identity_paused_after:false});
 }finally{
  if(paused)await identityFault('unpause');
  for(const ctx of contexts)await ctx.close();
  await info.attach('p05-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});

// P03 recovery and origin integrity on the same owned Java/Go composition.
async function compositionIdentity(){
 const services=['proxy','gateway','edge','identity','identity-database','identity-cache','database','spatial','routing','public','assets','martin'];
 const images:Record<string,string>={};
 for(const s of services)images[s]=await command(['inspect','--format','{{.Image}}',project+'-'+s+'-1']);
 const info=await command(['info','--format','{{.OSType}}/{{.Architecture}} {{.ServerVersion}} {{.KernelVersion}}']);
 return {docker:info,images,receipt:'.tools/p05-complete/control/images.json'};
}
test('original P03-T008 transient dependency outage recovers without permission bypass',async({browser},info)=>{
 test.setTimeout(600000);
 requireReview();
 await fixtureOwner();
 const observations:Record<string,unknown>={composition:'java_go_review'};
 const contexts:BrowserContext[]=[];
 const stopped=new Set<string>();
 try{
  observations.environment=await compositionIdentity();
  const open=async()=>{const ctx=paced(await browser.newContext({ignoreHTTPSErrors:loopbackReview}));contexts.push(ctx);return ctx;};
  const owner=await authenticate(await open(),90,'p03-owner');await provision(owner.subject,'editor');
  const other=await authenticate(await open(),91,'p03-ungranted');await provision(other.subject,'editor');
  const anonymous=await open();
  const canary='P03-T008-'+randomUUID();
  const area=await createArea(owner,'P03-T008 '+randomUUID(),{p03:canary});
  const rowState=()=>scalar(`SELECT r.current_revision||'|'||md5(v.document::text)||'|'||(SELECT count(*) FROM spatial.area_revisions WHERE area_id=r.id)||'|'||a.epoch FROM spatial.area_records r JOIN spatial.area_revisions v ON v.area_id=r.id AND v.revision=r.current_revision JOIN spatial.resource_authorities a ON a.id=r.id WHERE r.id='${area.id}'`);
  const sentinelBefore=await sentinelDigest();expect(sentinelBefore.matches_recorded).toBe(true);
  const stateBefore=await rowState();
  const pub=await publicFixture(anonymous);
  const publicURL=origin+'/public/'+pub.revision+'/tiles/'+pub.tile.z+'/'+pub.tile.x+'/'+pub.tile.y+'.mvt';
  const probe=async()=>{
   const read=await owner.ctx.request.get(origin+'/api/v1/areas/'+area.id,{timeout:20000}),readRaw=await body(read);
   const before=await counts().catch(()=>null);
   const write=await owner.ctx.request.put(origin+'/api/v1/areas/'+area.id,{data:{name:'P03 outage write',geometry:polygon,attributes:{p03:canary}},timeout:20000,
    headers:mutationHeaders(owner.csrf,origin,{'If-Match':area.etag})});
   const foreign=await other.ctx.request.get(origin+'/api/v1/areas/'+area.id,{timeout:20000}),foreignRaw=await body(foreign);
   const anon=await anonymous.request.get(origin+'/api/v1/resources/'+area.id,{timeout:20000}),anonRaw=await body(anon);
   const publicTile=await anonymous.request.get(publicURL,{headers:{'Accept-Encoding':'identity'},timeout:20000});
   // The owner may read its own canary; it must never reach the ungranted or anonymous caller, nor any failed owner read.
   for(const raw of [foreignRaw,anonRaw,...(read.status()===200?[]:[readRaw])])expect(leaks(raw,[canary])).toEqual([]);
   return {owner_read:{status:read.status(),code:errorCode(readRaw),cache:read.headers()['cache-control']??null},owner_write:{status:write.status(),code:errorCode(await body(write))},
    ungranted_read:{status:foreign.status(),code:errorCode(foreignRaw)},anonymous_read:{status:anon.status(),code:errorCode(anonRaw)},public_tile:publicTile.status(),counts_before:before};
  };
  const readiness=async()=>({edge:await edgeReadiness(),identity:await health('identity'),identity_database:await health('identity-database'),database:await health('database')});
  const healthy=await readiness();
  expect(healthy.edge.status).toBe(200);
  expect([healthy.identity,healthy.identity_database,healthy.database]).toEqual(['healthy','healthy','healthy']);
  const baseline=await probe();
  expect([baseline.owner_read.status,baseline.ungranted_read.status,baseline.public_tile]).toEqual([200,404,200]);
  // The baseline PUT used the creation ETag and committed revision 2; outages must not add a revision.
  expect(baseline.owner_write.status).toBe(200);
  const committed=await rowState();
  observations.baseline={readiness:healthy,requests:baseline,row:committed};
  const variants:Record<string,unknown>={};
  for(const service of ['identity','identity-database','database']){
   const container=project+'-'+service+'-1';
   const stoppedAt=Date.now();
   await command(['stop','--timeout','10',container]);stopped.add(service);
   // Edge owns its databases and Identity application transport. Identity's
   // internal DB/cache health belongs to its own health surface, not a TLS probe.
   await expect.poll(async()=>{const r=await readiness();return service==='identity-database'
    ? r.identity_database!=='healthy'
    : r.edge.status===503;},{timeout:60000,intervals:[1000]}).toBe(true);
   const during=await readiness();
   const requests=await probe();
   // Affected work fails safely: no private bytes, no write, no downgrade to anonymous or another actor.
   expect(requests.owner_read.status,service+' owner read').toBe(503);
   expect(requests.owner_read.code).toBe('AUTHORITY_UNAVAILABLE');
   expect(requests.owner_read.cache).toMatch(/\bno-store\b/);
   expect(requests.owner_write.status,service+' owner write').toBe(503);
   expect([503,404],service+' ungranted').toContain(requests.ungranted_read.status);
   expect([401,503],service+' anonymous').toContain(requests.anonymous_read.status);
   await command(['start',container]);stopped.delete(service);
   await expect.poll(async()=>health(service),{timeout:180000,intervals:[2000]}).toBe('healthy');
   const attempts:number[]=[];let consecutive=0;
   await expect.poll(async()=>{const r=await owner.ctx.request.get(origin+'/api/v1/areas/'+area.id);attempts.push(r.status());consecutive=r.status()===200?consecutive+1:0;return consecutive;},{timeout:90000,intervals:[1000]}).toBeGreaterThanOrEqual(3);
   await expect.poll(async()=>(await edgeReadiness()).status,{timeout:30000,intervals:[1000]}).toBe(200);
   const recovered=await probe();
   expect(recovered.owner_read.status).toBe(200);
   expect(recovered.ungranted_read.status,'grant still enforced').toBe(404);
   expect(recovered.anonymous_read.status).toBe(401);
   // The stale-ETag write is refused: the outage did not lose or duplicate the committed revision.
   expect(recovered.owner_write.status).toBe(412);
   expect(await rowState(),'authorized user state intact').toBe(committed);
   const sentinel=await sentinelDigest();
   expect(sentinel).toEqual(sentinelBefore);
   variants[service]={stopped_ms:Date.now()-stoppedAt,readiness_during:during,requests_during:requests,recovery_attempts:attempts,readiness_after:await readiness(),
    requests_after:recovered,row_unchanged:true,sentinel_unchanged:true,manual_data_deletion:false};
  }
  observations.variants=variants;
  observations.sentinel=sentinelBefore;
 }finally{
  for(const service of stopped)await command(['start',project+'-'+service+'-1']).catch(()=>{});
  for(const ctx of contexts)await ctx.close();
  await info.attach('p03-t008-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});
test('original P03-T010 untrusted forwarded headers cannot select external origin',async({browser},info)=>{
 test.setTimeout(240000);
 requireReview();
 await fixtureOwner();
 const observations:Record<string,unknown>={composition:'java_go_review'};
 const contexts:BrowserContext[]=[];
 try{
  observations.environment=await compositionIdentity();
  const sentinelBefore=await sentinelDigest();expect(sentinelBefore.matches_recorded).toBe(true);
  const anonymous=paced(await browser.newContext());contexts.push(anonymous);
  const pub=await publicFixture(anonymous);
  const config=JSON.parse(await (await anonymous.request.get(origin+'/owned-overlay-client/config.json')).text()) as {tilejson:string;styles:Record<string,string>};
  const assetPaths=[new URL(config.tilejson).pathname,new URL(config.styles.streets).pathname,'/owned-overlay-client/config.json','/terrain/capabilities.json','/api/v1/capabilities'];
  const authPaths:[string,string][]=[['GET','/api/v1/maps-session/session'],['GET','/api/v1/maps-session/logout-status'],['POST','/api/v1/maps-session/otp'],['POST','/api/v1/maps-session/login'],['POST','/api/v1/maps-session/logout'],['POST','/api/v1/maps-session/refresh'],['GET','/']];
  const attacker='attacker.maps-review.example';
  const variants:Record<string,Record<string,string>>={
   control:{},host:{Host:attacker},host_suffix:{Host:'maps-review.test.'+attacker},host_port:{Host:'maps-review.test:8443'},
   forwarded_host:{'X-Forwarded-Host':attacker},forwarded_proto:{'X-Forwarded-Proto':'http'},forwarded_port:{'X-Forwarded-Port':'8443','X-Forwarded-Host':attacker+':8443'},
   rfc7239:{Forwarded:'host='+attacker+';proto=http;for=203.0.113.5'},combined:{'X-Forwarded-Host':attacker,'X-Forwarded-Proto':'http','X-Original-Host':attacker,'X-Host':attacker,'X-Forwarded-Server':attacker},
  };
  const script=`const https=require('https'),http=require('http'),fs=require('fs');const ca=fs.readFileSync('/fixture/root.crt');
const variants=${JSON.stringify(variants)},assets=${JSON.stringify(assetPaths)},auth=${JSON.stringify(authPaths)},attacker=${JSON.stringify(attacker)};
const call=(base,method,p,headers)=>new Promise(done=>{const u=new URL(base);const lib=u.protocol==='https:'?https:http;
 const r=lib.request({host:u.hostname,port:u.port||(u.protocol==='https:'?443:80),servername:u.protocol==='https:'?'maps-review.test':undefined,ca,method,path:p,timeout:6000,
  headers:{...(method==='POST'?{'Content-Type':'application/json',Origin:'https://maps-review.test'}:{}),...headers}},s=>{let b=[];s.on('data',d=>b.push(d));s.on('end',()=>{
  const text=Buffer.concat(b).toString('utf8');const urls=[...new Set((text.match(/https?:\\/\\/[A-Za-z0-9.:-]+/g)||[]))];
  const headerText=JSON.stringify(s.headers);
  done({status:s.statusCode,location:s.headers.location??null,bytes:text.length,origins:urls,attacker:text.includes(attacker)||headerText.includes(attacker)||headerText.includes('8443'),
   set_cookie:Array.isArray(s.headers['set-cookie'])?s.headers['set-cookie'].length:0});});});
 r.on('timeout',()=>r.destroy(Error('timeout')));r.on('error',e=>done({error:e.code||e.message}));if(method==='POST')r.write('{}');r.end();})
 .then(async result=>{await new Promise(resolve=>setTimeout(resolve,60));return result;});
(async()=>{const out={ingress:{},gateway:{}};
 for(const [name,h] of Object.entries(variants)){for(const p of assets)out.ingress[name+' GET '+p]=await call('https://maps-review.test','GET',p,h);
  for(const [m,p] of auth)out.ingress[name+' '+m+' '+p]=await call('https://maps-review.test',m,p,h);
  for(const p of assets.filter(p=>!p.startsWith('/owned-overlay-client')))out.gateway[name+' GET '+p]=await call('http://gateway:8080','GET',p,h);}
 console.log(JSON.stringify(out));})();`;
  const cert=path.join(controlDir,'browser-test-ca.crt');
  const {stdout}=await runProbe('docker',['run','--rm','--network',project+'_ingress','--label','maps.local.feature=p03-t010-untrusted-client','--read-only','--cap-drop','ALL',
   '-v',cert+':/fixture/root.crt:ro','--entrypoint','node',playwrightImage,'-e',script],{timeout:120000,maxBuffer:8<<20});
  type Result={status?:number;location?:string|null;bytes?:number;origins?:string[];attacker?:boolean;error?:string;set_cookie?:number};
  const out=JSON.parse(stdout.trim().split('\n').pop()!) as {ingress:Record<string,Result>;gateway:Record<string,Result>};
  const trusted=new Set(['https://maps-review.test']);
  for(const [scope,entries] of Object.entries(out))for(const [name,v] of Object.entries(entries)){
   // Explicitly unconfigured Host variants may be rejected before HTTP.
   // Every other probe must reach the origin boundary, not pass on a socket
   // failure or a quota denial that never exercised the intended handler.
   const hostRejection=scope==='ingress'&&/^host(?:_suffix|_port)? /.test(name);
   if(!hostRejection){
    expect(v.error,scope+' '+name+' transport').toBeUndefined();
    expect(v.status,scope+' '+name+' HTTP response').toBeDefined();
   }
   expect(v.status,scope+' '+name+' must not be masked by admission').not.toBe(429);
   expect(v.attacker??false,scope+' '+name+' reflects the attacker origin').toBe(false);
   if(v.location)expect(v.location.startsWith('/')&&!v.location.startsWith('//')||v.location.startsWith('https://maps-review.test/'),scope+' '+name+' redirect').toBe(true);
   if((v.status??0)>=300&&(v.status??0)<400)expect(v.location,scope+' '+name+' redirect target').toBeTruthy();
   if((v.status??0)>=200&&(v.status??0)<300)for(const o of v.origins??[])
    expect(trusted.has(o)||!/maps-review|attacker|localhost|gateway|edge|public|assets/.test(o),scope+' '+name+' generated origin '+o).toBe(true);
  }
  // Trusted-origin control: generated asset URLs name the configured origin.
  for(const p of assetPaths.slice(0,2)){
   const v=out.ingress['control GET '+p];expect(v.status,p).toBe(200);
   expect(v.origins,p).toContain('https://maps-review.test');
  }
  // An unconfigured Host never reaches the application.
  for(const p of assetPaths){const v=out.ingress['host GET '+p];expect(v.status===undefined||v.status>=400||v.bytes===0,'host '+p).toBe(true);}
  // Rendered sign-in with a hostile return parameter stays on the configured origin and sends no request elsewhere.
  const ctx=await browser.newContext();contexts.push(ctx);
  const page=await ctx.newPage(),foreignRequests:string[]=[];
  page.on('request',r=>{const u=new URL(r.url());if(u.origin!==origin&&!u.protocol.startsWith('data')&&!u.protocol.startsWith('blob'))foreignRequests.push(u.origin);});
  await page.goto(origin+'/?return=https://'+attacker+'/steal&next=//'+attacker+'/x&redirect_uri=https://'+attacker);
  await signIn(page,number(92));
  const signedIn=new URL(page.url());
  expect(signedIn.origin).toBe(origin);
  expect(foreignRequests).toEqual([]);
  const after=await session(ctx);expect(after.authenticated).toBe(true);
  const sentinelAfter=await sentinelDigest();expect(sentinelAfter).toEqual(sentinelBefore);
  const summary:Record<string,unknown>={};
  for(const [scope,entries] of Object.entries(out))for(const [name,v] of Object.entries(entries))summary[scope+' '+name]={status:v.status??null,error:v.error??null,location:v.location??null,origins:v.origins??[],bytes:v.bytes??null};
  Object.assign(observations,{attacker_origin:attacker,variants:Object.keys(variants),results:summary,rendered_sign_in:{final_origin:signedIn.origin,foreign_requests:foreignRequests,authenticated:true},
   sentinel:{before:sentinelBefore,after:sentinelAfter},public_revision:pub.revision});
 }finally{
  for(const ctx of contexts)await ctx.close();
  await info.attach('p03-t010-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});
