import {randomUUID} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {test,expect,type APIResponse,type BrowserContext} from '@playwright/test';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {fixtureOwner,origin,phone,authority,uuid,command,signIn,session,sql,scalar,root} from './fixtures';
import {openLevel} from '../shell';

// Original P10-T025 on the owned Java/Go composition. Every request goes through
// Caddy, the Java Gateway and the Go edge with real ordinary-OTP sessions. Fixture
// SQL is limited to Maps role rows, the parent road/section read rows that have no
// product grant route, and independent persisted-state oracles.
const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'';
const road='71000000-0000-4000-8000-000000000001';
const polygon={type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]};
const tile={z:14,x:11723,y:7596};
type Actor={name:string;ctx:BrowserContext;subject:string;csrf:string};
type Row={phase:string;actor:string;name:string;url:string;status:number;cache_control:string|null;request_id:string|null;bytes:number;leaked:string[];elapsed_ms?:number};

const number=(index:number)=>'9000'+String((Number(phone.slice(4))+index)%1000000).padStart(6,'0');
// All contexts share one Chromium container address, so the Java Gateway admits
// them as one client (30 requests per second). Space every request at 40 ms.
let lastRequest=0;
function paced(ctx:BrowserContext){
 const request=ctx.request as any;
 for(const name of ['get','post','put','delete','fetch','head','patch']){
  const original=request[name].bind(request);
  request[name]=async(...args:unknown[])=>{const wait=lastRequest+40-Date.now();lastRequest=Math.max(Date.now(),lastRequest+40);if(wait>0)await new Promise(r=>setTimeout(r,wait));return original(...args);};
 }
 return ctx;
}
async function login(ctx:BrowserContext,phoneNumber:string,password?:string){
 const initial=await session(ctx);
 const headers={Origin:origin,'X-CSRF-Token':initial.csrf};
 expect((await ctx.request.post(origin+'/api/v1/maps-session/otp',{headers,data:{phone_number:phoneNumber}})).status()).toBe(200);
 let otp=await command(['exec',project+'-identity-cache-1','redis-cli','--raw','GET','OTP:'+phoneNumber+':LOGIN']);
 if(!/^\d{6}$/.test(otp))throw Error('Owned actor verification code unavailable');
 const response=await ctx.request.post(origin+'/api/v1/maps-session/login',{headers,data:{
  phone_number:phoneNumber,otp,...(password===undefined?{}:{publisher_password:password}),
 }});
 otp='';
 return response.status();
}
async function authenticate(ctx:BrowserContext,index:number,name:string):Promise<Actor>{
 expect(await login(ctx,number(index))).toBe(200);
 const current=await session(ctx);
 expect(current.authenticated).toBe(true);expect(current.subject).toMatch(uuid);
 return {name,ctx,subject:current.subject,csrf:current.csrf};
}
async function provision(subject:string,role:'viewer'|'editor'|'publisher',roadPermissions:string[]){
 expect(subject).toMatch(uuid);
 await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','${role}',true);
  INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','${role}',true);
  INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${subject}',ARRAY[${roadPermissions.map(p=>`'${p}'`).join(',')}]);`);
}
const headersFor=(actor:Actor,extra:Record<string,string>={})=>({Origin:origin,'Idempotency-Key':randomUUID(),'X-CSRF-Token':actor.csrf,...extra});
const leaks=(raw:string,secrets:string[])=>secrets.filter(s=>s&&raw.includes(s));

test('original P10-T025 revocation invalidates new route, map, export and history responses',async({page,context,browser},info)=>{
 test.setTimeout(300000);
 if(!project.startsWith('maps-review-'))throw Error('Use a fresh owned review stack');
 await fixtureOwner();
 const observations:Record<string,unknown>={};
 const rows:Row[]=[];
 observations.requests=rows;
 const contexts:BrowserContext[]=[];
 const open=async()=>{const ctx=paced(await browser.newContext({ignoreHTTPSErrors:false}));contexts.push(ctx);return ctx;};
 try{
  // Actors: owner signs in through the rendered client; recipient and a separately
  // signed-in ungranted editor use the same Java OTP transport; anonymous has no cookie.
  paced(context);
  await page.goto(origin+'/');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await signIn(page,number(61));
  const ownerView=await session(context);
  const owner:Actor={name:'owner',ctx:context,subject:ownerView.subject,csrf:ownerView.csrf};
  await provision(owner.subject,'editor',['read','edit']);
  const recipient=await authenticate(await open(),62,'recipient');await provision(recipient.subject,'viewer',['read']);
  const other=await authenticate(await open(),63,'ungranted_editor');await provision(other.subject,'editor',['read']);
  const anonymous:Actor={name:'anonymous',ctx:await open(),subject:'',csrf:''};
  expect(new Set([owner.subject,recipient.subject,other.subject]).size).toBe(3);
  observations.actors={owner:'ordinary_otp_rendered',recipient:'ordinary_otp',ungranted_editor:'ordinary_otp',anonymous:'no_cookie',
   mfa:(await session(recipient.ctx)).mfa??null};

  // (a) Private area with an attribute canary: map, export and history representations.
  const areaCanary='p10t025-area-'+randomUUID();
  const createdArea=await owner.ctx.request.post(origin+'/api/v1/areas',{data:{name:'P10-T025 private area',geometry:polygon,attributes:{canary:areaCanary}},headers:headersFor(owner)});
  expect(createdArea.status()).toBe(200);
  const area=await createdArea.json();expect(area.id).toMatch(uuid);expect(area.revision).toBe(1);

  // (b) Private saved route from a real calculation, with 21 path annotations so the
  // route inspection issues a sealed continuation cursor (page size 20).
  await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
  await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Choose stops');
  for(const [index,lon] of [[1,'77.65'],[2,'77.655']] as const){
   await page.getByLabel('Stop '+index+' longitude',{exact:true}).fill(lon);
   await page.getByLabel('Stop '+index+' latitude',{exact:true}).fill('12.95');
  }
  const calculated=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/routes/directions'&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();
  const directions=await (await calculated).json();
  expect(directions.save_selection).toMatch(/^[a-f0-9]{64}$/);
  await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');
  await page.getByLabel('New saved route name',{exact:true}).fill('P10-T025 private route');
  await page.getByRole('button',{name:'Save selected route',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('P10-T025 private route');
  const routeId=await page.getByLabel('Saved route reference',{exact:true}).inputValue();
  expect(routeId).toMatch(uuid);
  const routeCanary='p10t025-route-'+randomUUID();
  let saved=await (await owner.ctx.request.get(origin+'/api/v1/saved-routes/'+routeId)).json();
  const pathRevision=saved.path_revision;
  expect(Number.isSafeInteger(pathRevision)&&pathRevision>=1).toBe(true);
  for(let n=0;n<21;n++){
   const record=JSON.stringify({schema_version:1,subject_kind:'saved_route',subject_id:routeId,subject_revision:String(pathRevision),attributes:{note:routeCanary+'-'+n}});
   const added=await owner.ctx.request.post(origin+'/api/v1/saved-routes/'+routeId+'/annotations',{
    data:{id:'',path_revision:pathRevision,scope:{kind:'whole_route'},record_json:record},
    headers:headersFor(owner,{'If-Match':`"saved-route:${routeId}:${saved.revision}"`})});
   expect(added.status(),'annotation '+n).toBe(200);
   saved={...saved,revision:(await added.json()).revision};
  }
  saved=await (await owner.ctx.request.get(origin+'/api/v1/saved-routes/'+routeId)).json();
  expect(saved.annotations).toHaveLength(21);
  const graphPins=[...new Set(JSON.stringify(saved).match(/sha256:[0-9a-f]{64}/g)??[])];

  // (c) Private road note on a private road section (rendered road editor).
  const roads=page.getByRole('region',{name:'Road sections',exact:true});
  await openLevel(roads.page(),'studio');await roads.getByRole('button',{name:'Open road selector',exact:true}).click();
  await roads.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roads.getByLabel('Road catalogue',{exact:true}).selectOption(road);
  await roads.getByRole('button',{name:'Load road',exact:true}).click();
  await roads.getByLabel('Road start percent',{exact:true}).fill('25.1234');
  await roads.getByLabel('Road end percent',{exact:true}).fill('74.8765');
  await roads.getByRole('button',{name:'Add directed interval',exact:true}).click();
  await roads.getByRole('button',{name:'Preview road selection',exact:true}).click();
  await expect(roads.getByRole('button',{name:'Save road section',exact:true})).toBeEnabled();
  await roads.getByRole('button',{name:'Save road section',exact:true}).click();
  await expect(roads.getByRole('status',{name:'Road selection status',exact:true})).toContainText('Saved private road section');
  const sectionId=await roads.getByLabel('Saved section reference',{exact:true}).inputValue();
  expect(sectionId).toMatch(uuid);
  const sectionRevision=Number(await scalar(`SELECT current_revision FROM routing.road_sections WHERE id='${sectionId}'`));
  const noteCanary='p10t025-note-'+randomUUID();
  const metadata=roads.getByRole('region',{name:'Metadata editor',exact:true});
  await metadata.getByRole('button',{name:'New metadata record',exact:true}).click();
  await metadata.getByLabel('Metadata attributes JSON',{exact:true}).fill(JSON.stringify({title:'P10-T025 note',note:noteCanary}));
  const wrote=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/road-metadata/records'&&r.request().method()==='POST');
  await metadata.getByRole('button',{name:'Save metadata',exact:true}).click();
  await expect(metadata.getByRole('status',{name:'Metadata status',exact:true})).toContainText('Saved metadata revision 1');
  const noteResponse=await wrote;expect(noteResponse.status()).toBe(200);
  const noteDocument=await noteResponse.json();
  const noteId=noteDocument.id??noteDocument.resource_id??noteDocument.record_id;
  expect(noteId).toMatch(uuid);
  // Parent section read: delivery grants accept only area, saved_route and metadata,
  // so the section row is fixture setup for both non-owner editors alike.
  await sql(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES
   ('${sectionId}','${authority}','${recipient.subject}',ARRAY['read']),('${sectionId}','${authority}','${other.subject}',ARRAY['read']);`);

  const secrets=[areaCanary,routeCanary,noteCanary];
  const ids=[area.id,routeId,noteId];
  observations.resources={area:{id:area.id,revision:1},saved_route:{id:routeId,revision:saved.revision,path_revision:pathRevision,annotations:21},
   road_note:{id:noteId,section:sectionId,section_revision:sectionRevision},graph_pins:graphPins,selection_token_present:true};

  // Owner grants through the supported owner route.
  async function grant(kind:'area'|'saved_route'|'metadata',id:string,revision:number,action:'grant'|'revoke',permissions:string[]=[]){
   const response=await owner.ctx.request.post(origin+'/api/v1/resource-grants/'+kind+'/'+id,{
    data:{action,subject:recipient.subject,revision,...(action==='grant'?{permissions}:{})},headers:headersFor(owner)});
   expect(response.status(),kind+' '+action).toBe(200);
   const record=await response.json();
   expect(record.event_id).toMatch(uuid);
   return record as {event_id:string;epoch:number;revision:number};
  }
  const granted={area:await grant('area',area.id,1,'grant',['read','export']),
   saved_route:await grant('saved_route',routeId,saved.revision,'grant',['read']),
   metadata:await grant('metadata',noteId,1,'grant',['read'])};

  async function read(actor:Actor,phase:string,name:string,url:string,headers:Record<string,string>={}){
   const started=Date.now();
   const response=await actor.ctx.request.get(origin+url,{headers});
   const raw=Buffer.from(await response.body());
   const text=raw.toString('latin1');
   rows.push({phase,actor:actor.name,name,url:url.replace(/cursor=[^&]+/,'cursor=<sealed>'),status:response.status(),
    cache_control:response.headers()['cache-control']??null,request_id:response.headers()['x-request-id']??null,
    // Warm reads by the granted recipient and owner reads are expected to contain the private values.
    bytes:raw.length,leaked:leaks(text,phase.startsWith('warm')||actor.name==='owner'?[]:[...secrets,...ids]),elapsed_ms:Date.now()-started});
   return {response,raw,text};
  }
  const decodeTile=(raw:Buffer)=>{const layer=new VectorTile(new PbfReader(raw)).layers.areas;return layer?Array.from({length:layer.length},(_,i)=>String(layer.feature(i).properties.id)):[];};

  // Warm every applicable representation as the recipient; capture exact URLs and validators.
  const urls={
   area_document:'/api/v1/resources/'+area.id,area_history:'/api/v1/resources/'+area.id+'/history',area_export:'/api/v1/resources/'+area.id+'/export',
   area_tile:`/api/v1/resources/${area.id}/tiles/${tile.z}/${tile.x}/${tile.y}.mvt`,area_overlay:`/api/v1/areas/overlay/${tile.z}/${tile.x}/${tile.y}`,
   route_document:'/api/v1/saved-routes/'+routeId,route_revision:'/api/v1/saved-routes/'+routeId+'/revisions/'+saved.revision,
   route_inspection:'/api/v1/inspection/saved-routes/'+routeId+'/'+pathRevision,route_roads:'/api/v1/inspection/saved-route-roads/'+routeId+'/'+pathRevision,
   staged_route:'/api/v1/inspection/routes/'+directions.save_selection+'/0',
   note_record:'/api/v1/road-metadata/records/'+noteId,note_revision:'/api/v1/road-metadata/records/'+noteId+'/1',note_history:'/api/v1/road-metadata/records/'+noteId+'/history',
   section_records:'/api/v1/road-metadata/sections/'+sectionId,section_inspection:'/api/v1/inspection/road-sections/'+sectionId+'/'+sectionRevision,
  };
  const warm:Record<string,{status:number;text:string;etag?:string}>={};
  for(const [name,url] of Object.entries(urls)){
   const result=await read(recipient,'warm',name,url);
   warm[name]={status:result.response.status(),text:result.text,etag:result.response.headers()['etag']};
   expect(result.response.headers()['cache-control'],name).toMatch(/private.*no-store/);
  }
  for(const name of Object.keys(urls).filter(n=>n!=='staged_route'))expect(warm[name].status,name).toBe(200);
  expect(warm.area_document.text).toContain(areaCanary);expect(warm.area_export.text).toContain(areaCanary);
  expect(warm.area_history.text).toContain('"revision"');expect(warm.area_overlay.text).toContain(area.id);
  expect(decodeTile((await read(recipient,'warm_decode','area_tile',urls.area_tile)).raw)).toContain(area.id);
  expect(warm.route_document.text).toContain(routeCanary);expect(warm.route_revision.text).toContain(routeCanary);
  const firstPage=JSON.parse(warm.route_inspection.text);
  expect(firstPage.items).toHaveLength(20);expect(firstPage.truncated).toBe(true);expect(firstPage.next_after).toBeTruthy();
  expect(warm.route_inspection.text).toContain(routeCanary);
  const cursor=firstPage.next_after as string;
  const cursorUrl=urls.route_inspection+'?cursor='+encodeURIComponent(cursor);
  const secondPage=await read(recipient,'warm','route_inspection_cursor',cursorUrl);
  expect(secondPage.response.status()).toBe(200);
  expect(JSON.parse(secondPage.text).items).toHaveLength(1);expect(secondPage.text).toContain(routeCanary);
  expect(leaks(warm.route_roads.text,secrets)).toEqual([]);
  expect(leaks(warm.staged_route.text,secrets)).toEqual([]);
  expect(warm.note_record.text).toContain(noteCanary);expect(warm.note_revision.text).toContain(noteCanary);
  expect(warm.note_history.text).toContain('"revision"');expect(warm.section_records.text).toContain(noteId);
  expect(warm.section_inspection.text).toContain(noteCanary);
  const validators={note_record:warm.note_record.etag??null,route_document:warm.route_document.etag??null};
  observations.validators={...validators,cursor_present:true,selection_token_alternative:0};
  // Recipient export artefact through the supported current-person job path.
  const job=await recipient.ctx.request.post(origin+'/api/v1/resources/'+area.id+'/export-jobs',{data:'',headers:{Origin:origin,'X-CSRF-Token':recipient.csrf}});
  expect(job.status()).toBe(202);
  const jobId=(await job.json()).id;expect(jobId).toMatch(uuid);
  expect((await recipient.ctx.request.post(origin+'/api/v1/resource-jobs/'+jobId+'/execute',{data:'',headers:{Origin:origin,'X-CSRF-Token':recipient.csrf}})).status()).toBe(200);
  const jobUrls={job_status:'/api/v1/resource-jobs/'+jobId,job_download:'/api/v1/resource-jobs/'+jobId+'/download'};
  const artefact=await read(recipient,'warm','job_download',jobUrls.job_download);
  expect(artefact.response.status()).toBe(200);expect(artefact.text).toContain(areaCanary);

  // Cross-actor before revoke: the ungranted editor replays the recipient's exact
  // URLs, validators and sealed cursor while the recipient still holds the grants.
  const replayed={...urls,...jobUrls,route_inspection_cursor:cursorUrl};
  for(const [name,url] of Object.entries(replayed)){
   const result=await read(other,'cross_actor_before_revoke',name,url,name==='note_record'&&validators.note_record?{'If-None-Match':validators.note_record}:{});
   expect(leaks(result.text,[...secrets,...ids.filter(i=>!url.includes(i))]),name).toEqual([]);
   expect(leaks(result.text,secrets),name).toEqual([]);
   expect(result.response.status(),name).not.toBe(304);
  }

  // Revoke through the owner route; read the committed epoch independently.
  const revokeStarted=Date.now();
  const revoked={area:await grant('area',area.id,1,'revoke'),saved_route:await grant('saved_route',routeId,saved.revision,'revoke'),metadata:await grant('metadata',noteId,1,'revoke')};
  const revokeCommittedMs=Date.now()-revokeStarted;
  const epochs:Record<string,unknown>={};
  for(const [kind,schema,id] of [['area','spatial',area.id],['saved_route','routing',routeId],['metadata','routing',noteId]] as const){
   const before=granted[kind],after=revoked[kind];
   expect(after.epoch,kind).toBe(before.epoch+1);
   const stored=await scalar(`SELECT a.epoch||':'||e.operation||':'||e.epoch FROM ${schema}.resource_authorities a JOIN ${schema}.permission_events e ON e.resource_id=a.id WHERE a.id='${id}' AND e.id='${after.event_id}'`);
   expect(stored,kind).toBe(`${after.epoch}:revoke:${after.epoch}`);
   const remaining=await scalar(`SELECT count(*) FROM ${schema}.resource_grants WHERE resource_id='${id}' AND subject='${recipient.subject}'`);
   expect(remaining,kind).toBe('0');
   epochs[kind]={granted:before.epoch,revoked:after.epoch,stored_epoch:after.epoch,grant_rows_after:0};
  }
  observations.epochs=epochs;observations.revoke_commit_ms=revokeCommittedMs;

  // Immediate replays with the same session, validators, cursor, path revision and token.
  const firstReplayStarted=Date.now();
  const after:Record<string,{status:number;text:string}>={};
  for(const [name,url] of Object.entries(replayed)){
   const headers:Record<string,string>=name==='note_record'&&validators.note_record?{'If-None-Match':validators.note_record}:
    name==='route_document'&&validators.route_document?{'If-None-Match':validators.route_document}:{};
   const result=await read(recipient,'recipient_after_revoke',name,url,headers);
   after[name]={status:result.response.status(),text:result.text};
   expect(result.response.status(),name).not.toBe(304);
   expect(result.response.headers()['cache-control'],name).toMatch(/no-store/);
   expect(leaks(result.text,secrets),name).toEqual([]);
  }
  observations.first_replay_after_revoke_ms=Date.now()-firstReplayStarted;
  // Correlate each replay with the Go edge log while it is still within the fixture
  // helper's bounded log read (64 KiB), before further traffic.
  const logs=await command(['logs','--tail','120',project+'-edge-1'],true);
  const correlated=rows.filter(r=>r.phase==='recipient_after_revoke'&&r.request_id);
  expect(correlated.length).toBe(Object.keys(replayed).length);
  const found=correlated.filter(r=>logs.includes(r.request_id!)).length;
  observations.correlated_edge_logs={checked:correlated.length,found};
  expect(found).toBe(correlated.length);
  const denied=['area_document','area_history','area_export','area_tile','route_document','route_revision','route_inspection','route_roads',
   'route_inspection_cursor','note_record','note_revision','note_history','job_download'];
  for(const name of denied)expect(after[name].status,name).toBe(404);
  for(const name of ['area_document','note_record','route_document','route_inspection'])expect(leaks(after[name].text,ids),name).toEqual([]);
  // Representations whose parent remains readable omit the revoked record.
  expect(after.area_overlay.status).toBe(200);expect(after.area_overlay.text).not.toContain(area.id);
  expect(after.section_records.status).toBe(200);expect(after.section_records.text).not.toContain(noteId);
  expect(after.section_inspection.status).toBe(200);expect(after.section_inspection.text).not.toContain(noteId);
  expect(leaks(after.staged_route.text,[...secrets,noteId]),'staged route').toEqual([]);

  for(const actor of [other,anonymous])for(const [name,url] of Object.entries(replayed)){
   const result=await read(actor,actor.name+'_after_revoke',name,url);
   expect(leaks(result.text,secrets),actor.name+' '+name).toEqual([]);
   if(actor===anonymous)expect(result.response.status(),name).toBe(401);
  }
  // Owner controls: the same pinned URLs still serve the owner.
  for(const name of ['area_document','area_export','area_history','route_document','route_inspection','route_inspection_cursor','note_record','note_history','section_inspection']){
   const result=await read(owner,'owner_after_revoke',name,(replayed as Record<string,string>)[name]);
   expect(result.response.status(),name).toBe(200);
  }
  expect((await read(owner,'owner_after_revoke','section_inspection_has_note',urls.section_inspection)).text).toContain(noteCanary);
  expect((await read(owner,'owner_after_revoke','route_inspection_has_notes',urls.route_inspection)).text).toContain(routeCanary);

  // Every recorded response honoured private no-store and nothing leaked outside warm/owner rows.
  expect(rows.filter(r=>r.leaked.length)).toEqual([]);
  expect(rows.filter(r=>r.status<500&&!/no-store/.test(r.cache_control??''))).toEqual([]);
  observations.summary={requests:rows.length,
   recipient_after_revoke:Object.fromEntries(Object.entries(after).map(([k,v])=>[k,v.status])),
   denied_representations:denied.length};

  // The other original path withdraws a published record from fresh public
  // reads. Use a separate Java publisher and the real bound path used above.
  const credentials=JSON.parse(await readFile(path.join(root,'.tools/p10-review/control/publisher-login.json'),'utf8')) as {phone:string;subject:string;password:string};
  expect(credentials.subject).toMatch(uuid);
  const weak=await open(),strong=await open();
  const wrongPassword=await login(strong,credentials.phone,randomUUID());
  expect(wrongPassword).toBe(401);
  expect((await session(strong)).authenticated).toBe(false);
  expect(await login(weak,credentials.phone)).toBe(200);
  expect(await login(strong,credentials.phone,credentials.password)).toBe(200);
  const current=await session(strong),weakView=await session(weak);
  expect(current.subject).toBe(credentials.subject);
  expect(weakView.subject).toBe(current.subject);
  const publisher:Actor={name:'publisher',ctx:strong,subject:current.subject,csrf:current.csrf};
  const otpOnly:Actor={name:'otp_only_publisher',ctx:weak,subject:weakView.subject,csrf:weakView.csrf};
  await provision(publisher.subject,'publisher',['read','edit']);
  // The section and its durable road both require edit for note creation.
  // Fixture SQL grants those parents. Product routes own the record lifecycle.
  await sql(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES
    ('${sectionId}','${authority}','${publisher.subject}',ARRAY['read','edit']);`);
  const publicCanary='p10t025-published-'+randomUUID();
  const created=await strong.request.post(origin+'/api/v1/road-metadata/records',{
   headers:headersFor(publisher),
   data:{schema_version:1,subject_kind:'road_section',subject_id:sectionId,subject_revision:String(sectionRevision),
    attributes:{title:'Publication withdrawal test',note:publicCanary}},
  });
  expect(created.status()).toBe(200);
  const publishedID=(await created.json()).resource_id;
  expect(publishedID).toMatch(uuid);
  const recordURL=origin+'/api/v1/road-metadata/records/'+publishedID;
  const publicURL=origin+'/api/v1/inspection/public-routes/'+directions.save_selection+'/0';
  const change=(actor:Actor,action:'publish'|'withdraw',etag:string,extra:Record<string,string>={})=>
   actor.ctx.request.post(recordURL+'/'+action,{data:{},headers:headersFor(actor,{'If-Match':etag,'X-Change-Reason':'P10-T025 review',...extra})});
  const epochState=()=>scalar(`SELECT revision,epoch,visibility,publication FROM routing.resource_authorities WHERE id='${publishedID}'`);
  const readPublic=async(ctx:BrowserContext)=>{
   const response=await ctx.request.get(publicURL,{headers:{'If-None-Match':'*','Cache-Control':'max-stale=3600'}});
   const body=await response.text();
   expect(response.status()).toBe(200);
   expect(response.headers()['cache-control']).toMatch(/no-store/);
   return {body,request_id:response.headers()['x-request-id'],status:response.status(),cache_control:response.headers()['cache-control']};
  };
  expect((await readPublic(anonymous.ctx)).body).not.toContain(publicCanary);
  const draftETag=created.headers()['etag'];
  expect(draftETag).toBeTruthy();
  const draftState=await epochState();
  const weakPublish=await change(otpOnly,'publish',draftETag,{'X-User-Roles':'publisher','X-Maps-MFA':'true'});
  expect(weakPublish.status()).toBe(404);
  expect(await epochState()).toBe(draftState);
  const published=await change(publisher,'publish',draftETag);
  expect(published.status()).toBe(200);
  const publishReceipt=await published.json();
  const publishedState=await epochState();
  expect(publishedState.split('|').slice(2)).toEqual(['public','published']);
  const publicWarm=await readPublic(anonymous.ctx);
  expect(publicWarm.body).toContain(publicCanary);
  expect(publicWarm.body).toContain(publishedID);
  expect(publicWarm.body).not.toContain(noteCanary);
  const warmRecipient=await readPublic(recipient.ctx);
  expect(warmRecipient.body).toContain(publicCanary);
  const weakWithdraw=await change(otpOnly,'withdraw',published.headers()['etag']);
  expect(weakWithdraw.status()).toBe(404);
  expect(await epochState()).toBe(publishedState);
  const withdrawn=await change(publisher,'withdraw',published.headers()['etag']);
  expect(withdrawn.status()).toBe(200);
  const withdrawnReceipt=await withdrawn.json();
  expect(withdrawnReceipt.epoch).toBe(publishReceipt.epoch+1);
  const publicReplay=await readPublic(anonymous.ctx);
  const recipientReplay=await readPublic(recipient.ctx);
  for(const replay of [publicReplay,recipientReplay]){
   expect(replay.body).not.toContain(publicCanary);
   expect(replay.body).not.toContain(publishedID);
  }
  expect((await epochState()).split('|')).toEqual([String(withdrawnReceipt.revision),String(withdrawnReceipt.epoch),'private','draft']);
  const ownHistory=await strong.request.get(recordURL+'/history');
  expect(ownHistory.status()).toBe(200);
  expect((await recipient.ctx.request.get(recordURL+'/history')).status()).toBe(404);
  const abandonBody=({body: _body,...safe}:Awaited<ReturnType<typeof readPublic>>)=>safe;
  observations.publication_withdrawal={wrong_password:wrongPassword,otp_only_publish:weakPublish.status(),otp_only_withdraw:weakWithdraw.status(),
   publish_epoch:publishReceipt.epoch,withdraw_epoch:withdrawnReceipt.epoch,public_warm:abandonBody(publicWarm),
   recipient_warm:abandonBody(warmRecipient),public_replay:abandonBody(publicReplay),recipient_replay:abandonBody(recipientReplay),
   owner_history:ownHistory.status(),public_content_removed:true};

 }finally{
  for(const ctx of contexts)await ctx.close().catch(()=>{});
  await info.attach('p10-t025-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});
