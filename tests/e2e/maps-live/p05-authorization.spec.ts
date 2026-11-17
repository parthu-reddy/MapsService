import {createHash,randomBytes,randomUUID} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {test,expect,type APIResponse,type BrowserContext} from '@playwright/test';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {fixtureOwner,origin,phone,authority,uuid,command,session,sql,scalar,signIn,identityFault,root} from './fixtures';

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
async function provision(subject:string,role:'viewer'|'editor'|'publisher'){
 expect(subject).toMatch(uuid);
 await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','${role}',true)`);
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
 expect(response.status()).toBe(200);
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
 await sql(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${publisher.subject}','publisher',true);
  INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${publisher.subject}',ARRAY['read','edit']);`);
 const page=await publisher.ctx.newPage();
 let sectionID:string;
 try{
  await page.goto(origin+'/');
  const roads=page.getByRole('region',{name:'Road sections',exact:true});
  await roads.getByRole('button',{name:'Open road selector',exact:true}).click();
  await roads.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roads.getByLabel('Road catalogue',{exact:true}).selectOption(road);
  await roads.getByRole('button',{name:'Load road',exact:true}).click();
  await roads.getByLabel('Road start percent',{exact:true}).fill('25.1234');
  await roads.getByLabel('Road end percent',{exact:true}).fill('74.8765');
  await roads.getByRole('button',{name:'Add directed interval',exact:true}).click();
  await roads.getByRole('button',{name:'Preview road selection',exact:true}).click();
  const save=roads.getByRole('button',{name:'Save road section',exact:true});
  await expect(save).toBeEnabled();
  await save.click();
  const section=roads.getByLabel('Saved section reference',{exact:true});
  await expect(section).toHaveValue(uuid);
  sectionID=await section.inputValue();
 }finally{await page.close();}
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
 return {otp_only:denied.status(),otp_and_password:published.status(),publication:committed.split('|')[3],
  request_ids:[requestID(denied),requestID(published)]};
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

test.describe('original P05 shared actors',()=>{
 test.describe.configure({mode:'serial'});
 const contexts:BrowserContext[]=[];
 let A:Actor,B:Actor,viewer:Actor,publisher:Actor,anonymous:BrowserContext;
 let granted:{id:string;revision:number};
 const matrix:Record<string,unknown>={composition:'java_go_review'};

 test.beforeAll(async({browser})=>{
  test.setTimeout(110000);
  requireReview();
  await fixtureOwner();
  const open=async()=>{const ctx=paced(await browser.newContext({ignoreHTTPSErrors:false}));contexts.push(ctx);return ctx;};
  anonymous=await open();
  const anonymousView=await session(anonymous);
  expect(anonymousView.authenticated).toBe(false);
  A=await authenticate(await open(),21,'editor-a');await provision(A.subject,'editor');
  B=await authenticate(await open(),22,'editor-b');await provision(B.subject,'editor');
  viewer=await authenticate(await open(),23,'viewer');await provision(viewer.subject,'viewer');
  const expected=JSON.parse(await readFile(path.join(root,'.tools/p05-complete/control/publisher-login.json'),'utf8')) as {phone:string;subject:string;password:string};
  const otpOnly=await authenticate(await open(),24,'otp-only-publisher',{phone:expected.phone});
  publisher=await authenticate(await open(),24,'publisher',expected);
  expect(publisher.subject).toBe(expected.subject);
  expect(otpOnly.subject).toBe(publisher.subject);
  await provision(publisher.subject,'publisher');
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
  await sql(`INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES('${client}',60);
   INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('${createHash('sha256').update(machineToken).digest('hex')}','${client}','jobs:execute',now()+interval '1 hour');`);
  const machine=await open(),headers={Authorization:'Bearer '+machineToken};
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

  const publication=await provePublisher(publisher,otpOnly);
  for(const actor of [publisher,otpOnly]){
   const logout=await actor.ctx.request.post(origin+'/api/v1/maps-session/logout',{
    data:'',headers:{Origin:origin,'X-CSRF-Token':actor.csrf},
   });
   expect(logout.status()).toBe(200);
  }
  Object.assign(matrix,{actors:['anonymous','viewer','editor-a','editor-b','publisher','revoked','machine'],
   subjects_distinct:5,resources:{a_private:aPrivate.id,granted:shared.id,granted_to:['viewer','revoked'],public:'owned synthetic public snapshot and PIN 123456'},
   read_matrix:statuses,revoked_session_replay:revokedReplay,publisher:publication,
   machine:{scope:'jobs:execute',executed:executed.status(),request_id:requestID(executed),result_visible_to_initiator:download.status(),expected_document:true,
    mixed_credentials:mixed.status(),wrong_credential:wrongToken.status(),person_read:readAttempt.status(),person_read_code:errorCode(readBody),
    grant_revoked:deniedGrant.status(),java_session_revoked:deniedLogout.status(),denied_results:0,successful_completion_audits:1}});

 });
 test.afterAll(async()=>{for(const ctx of contexts)await ctx.close();});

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
   const playwright='mcr.microsoft.com/playwright@sha256:f609973e8fd93f38a5ddfd706a65805294247dae8d81b2541c0afe2787746197';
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
  const fixation=await browser.newContext({ignoreHTTPSErrors:false});jars.push(fixation);
  await fixation.addCookies([pre]);
  const fixedSession=await session(fixation);
  const fixedRead=await fixation.request.get(protectedURL);
  expect(fixedSession.authenticated).toBe(false);expect(fixedRead.status()).toBe(401);
  // The captured post-login credential works before logout.
  const replay=await browser.newContext({ignoreHTTPSErrors:false});jars.push(replay);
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
  const open=async()=>{const ctx=await browser.newContext({ignoreHTTPSErrors:false});contexts.push(ctx);return ctx;};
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
  const open=async()=>{const ctx=await browser.newContext({ignoreHTTPSErrors:false});contexts.push(ctx);return ctx;};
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
