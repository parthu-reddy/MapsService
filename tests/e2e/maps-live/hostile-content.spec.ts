import {createHash,randomUUID} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {test,expect,type BrowserContext,type Page} from '@playwright/test';
import {authority,command,fixtureOwner,origin,phone,root,scalar,session,sql,uuid} from './fixtures';
import {openLevel} from '../shell';

const canaryPath='/maps-XC022-fetch-canary';
const literal='XC022 ಕನ್ನಡ <img src='+canaryPath+' onerror=window.mapsXC022Executed=1>';
const fields=JSON.parse('{"__proto__":{"mapsXC022Polluted":"yes"},"constructor":{"prototype":{"mapsXC022Polluted":"yes"}},"zero":0,"false":false,"null":null}');
Object.assign(fields,{html:literal,url:'javascript:window.mapsXC022Executed=1',remote:origin+canaryPath,large:'9007199254740993',speed_override:999});
const geometry={type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]};
const ready=(page:Page)=>page.getByRole('status',{name:'Map status',exact:true});

test('original XC-T022 adversarial literals across current product representations',async({page,context,browser},info)=>{
 test.setTimeout(165000);
 await fixtureOwner();
 const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'';
 if(!/^maps-review-[a-z0-9]+$/.test(project))throw Error('Owned routing fixture required');
 const routing=project+'-routing-1',observer=project+'-valhalla-observer';
 const format='{{index .Config.Labels "com.docker.compose.project"}}';
 expect(await command(['inspect','--format',format,routing])).toBe(project);
 const image=await command(['inspect','--format','{{.Image}}',routing]);
 expect(image).toMatch(/^sha256:[a-f0-9]{64}$/);
 const observations:Record<string,unknown>={};
 const canaryRecipe=await readFile(root+'/tests/fixtures/local-stack/hostile-content-caddy.conf','utf8');
 expect(await readFile(root+'/.tools/local-identity/Caddyfile','utf8')).toContain(canaryRecipe.trimEnd());
 observations.fixture={
  observer_sha256:createHash('sha256').update(await readFile(root+'/scripts/e2e/observe_valhalla.py')).digest('hex'),
  canary_recipe_sha256:createHash('sha256').update(canaryRecipe).digest('hex'),
  routing_image:image
 };
 const requests:string[]=[];
 const canaryHits=async()=>{
  const output=await command(['logs','--tail','25',project+'-proxy-1'],true);
  return output.split('\n').filter(line=>{
   try{return new URL(JSON.parse(line)?.request?.uri,origin).pathname===canaryPath;}catch{return false;}
  }).length;
 };
 let observing=false;
 let anonymous:BrowserContext|undefined;
 async function authenticate(ctx:BrowserContext,number:string){
  const initial=await session(ctx);
  const headers={Origin:origin,'X-CSRF-Token':initial.csrf};
  const requested=await ctx.request.post(origin+'/api/v1/maps-session/otp',{headers,data:{phone_number:number}});
  expect(requested.status()).toBe(200);
  const otp=await command(['exec',project+'-identity-cache-1','redis-cli','--raw','GET','OTP:'+number+':LOGIN']);
  if(!/^\d{6}$/.test(otp))throw Error('Owned OTP unavailable');
  const login=await ctx.request.post(origin+'/api/v1/maps-session/login',{headers,data:{phone_number:number,otp}});
  expect(login.status()).toBe(200);
  const current=await session(ctx);
  expect(current.authenticated).toBe(true);
  return current;
 }
 const readNative=async()=> (await command(['logs','--tail','60',observer])).split('\n').map(line=>JSON.parse(line)).filter(item=>!item.ready);
 const watch=(tab:Page)=>tab.on('request',r=>{if(new URL(r.url()).pathname===canaryPath)requests.push('canary');});
 const safe=async(tab:Page)=>{
  expect(await tab.evaluate(()=>Reflect.has(window,'mapsXC022Executed')||Reflect.has(Object.prototype,'mapsXC022Polluted'))).toBe(false);
  expect(requests).toEqual([]);
 };
 try {
  expect((await context.request.get(origin+canaryPath)).status()).toBe(204);
  await expect.poll(canaryHits).toBe(1);
  const owner=await authenticate(context,phone);
  watch(page);
  await page.goto(origin+'/');
  await expect(ready(page)).toHaveText('Streets map ready.',{timeout:25000});
  await openLevel(page,'account');await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
  expect(owner.subject).toMatch(uuid);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${owner.subject}','editor',true);
  INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${owner.subject}','editor',true);`);
  const headers=()=>({Origin:origin,'X-CSRF-Token':owner.csrf,'Idempotency-Key':randomUUID()});
  const create=await context.request.post(origin+'/api/v1/areas',{headers:headers(),data:{name:literal,geometry,attributes:fields}});
  expect(create.status()).toBe(200);
  const {id,revision}=await create.json();
  expect(id).toMatch(uuid);expect(revision).toBe(1);
  const areaRead=await context.request.get(origin+'/api/v1/areas/'+id);
  expect(areaRead.status()).toBe(200);
  expect(areaRead.headers()['cache-control']).toBe('private, no-store');
  const areaRevision=await areaRead.json();
  expect(JSON.parse(areaRevision.document_json).attributes).toEqual(fields);
  const persisted=await scalar(`SELECT (document->'attributes')::text FROM spatial.area_revisions WHERE area_id='${id}' AND revision=1`);
  expect(JSON.parse(persisted)).toEqual(fields);
  await openLevel(page,'layers');await page.getByRole('switch',{name:/My areas/}).check();
  await page.getByRole('button',{name:/XC022 ಕನ್ನಡ/}).click();
  const popup=page.locator('.private-area-popup');
  await expect(popup).toContainText(literal);
  await expect(popup.locator('img,script,a')).toHaveCount(0);
  await safe(page);

  const templatePath=origin+'/api/v1/metadata/templates';
  const templateValue={schema_version:1,name:'Typed local URL policy',fields:{url:{type:'url'}},additional_fields:true};
  const template=await context.request.post(templatePath,{headers:headers(),data:templateValue});
  expect(template.status()).toBe(200);
  const templateId=(await template.json()).resource_id;
  expect(templateId).toMatch(uuid);
  const metadataPath=origin+'/api/v1/metadata/records';
  const record={schema_version:1,subject_kind:'custom_area',subject_id:id,subject_revision:'1',template:{id:templateId,revision:1}};
  const rejected=[];
  for(const url of [fields.url,'file:///XC022','data:text/html,XC022']){
   const response=await context.request.post(metadataPath,{headers:headers(),data:{...record,attributes:{...fields,url}}});
   expect(response.status()).toBe(422);
   expect((await response.json()).code).toBe('TEMPLATE_MISMATCH');
   rejected.push(response.status());
  }
  const stored=await context.request.post(metadataPath,{headers:headers(),data:{...record,attributes:{...fields,url:origin+canaryPath}}});
  expect(stored.status()).toBe(200);
  const recordID=(await stored.json()).resource_id;
  expect(recordID).toMatch(uuid);
  const storedRead=await context.request.get(metadataPath+'/'+recordID);
  expect(storedRead.status()).toBe(200);
  const canonical=await storedRead.json();
  expect(JSON.parse(canonical.document_json).attributes).toEqual({...fields,url:origin+canaryPath});
  observations.typed_url={rejected,accepted:stored.status(),revision:canonical.revision};

  const searchPanel=page.getByRole('region',{name:'Private content search',exact:true});
  await openLevel(searchPanel.page(),'results');await searchPanel.getByLabel('Private saved area name',{exact:true}).fill('XC022');
  await searchPanel.getByRole('button',{name:'Search my areas',exact:true}).click();
  await searchPanel.getByRole('button',{name:'Inspect saved area '+id,exact:true}).click();
  const searchDetail=searchPanel.getByLabel('Private search area details',{exact:true});
  await expect(searchDetail).toContainText(literal);
  await expect(searchDetail.locator('img,script,a')).toHaveCount(0);
  await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  const saved=page.getByRole('region',{name:'Saved areas',exact:true});
  await saved.getByLabel('Saved area search',{exact:true}).fill('XC022');
  await saved.getByRole('button',{name:'Find saved areas'}).click();
  await expect(saved.getByRole('option',{name:/XC022 ಕನ್ನಡ/})).toBeAttached();
  await saved.getByLabel('Saved area',{exact:true}).selectOption(id);
  await saved.getByRole('button',{name:'Load selected area'}).click();
  const exportPanel=saved.getByRole('region',{name:'Saved area export job'});
  const queued=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/export-jobs'));
  await exportPanel.getByRole('button',{name:'Create export request'}).click();
  const queuedResponse=await queued;
  expect(queuedResponse.status()).toBe(202);
  const job=(await queuedResponse.json()).id;
  expect(job).toMatch(uuid);
  await exportPanel.getByRole('button',{name:'Generate export'}).click();
  await exportPanel.getByRole('button',{name:'Read export result'}).click();
  const exported=JSON.parse(await exportPanel.getByLabel('Generated export JSON').inputValue());
  expect(exported.document.attributes).toEqual(fields);
  const events=await scalar(`SELECT string_agg(event||':'||revision||':'||epoch,',' ORDER BY recorded_at)
    FROM spatial.delivery_job_audit WHERE job_id='${job}'`);
  expect(events).toMatch(/^queued:1:([1-9][0-9]*),completed:1:\1$/);
  observations.export={events,mode:'current-person'};

  await page.getByRole('button',{name:'Close area studio',exact:true}).click();

  await command(['run','-d','--name',observer,'--label','com.docker.compose.project='+project,
   '--network','container:'+routing,'--user','0:0','--cap-drop','ALL','--cap-add','NET_RAW',
   '--pids-limit','32','--memory','64m','--read-only','--security-opt','no-new-privileges:true',
   '--mount','type=bind,src='+root+'/scripts/e2e/observe_valhalla.py,dst=/observe.py,readonly',
   '--entrypoint','python3',image,'-u','/observe.py']);
  observing=true;
  await expect.poll(()=>command(['logs',observer])).toContain('{"ready":true}');
  await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
  await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Choose stops');
  for(const [index,lon] of [[1,'77.65'],[2,'77.655']] as const){
   await page.getByLabel('Stop '+index+' longitude',{exact:true}).fill(lon);
   await page.getByLabel('Stop '+index+' latitude',{exact:true}).fill('12.95');
  }
  const calculating=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.includes('directions'));
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();
  const calculated=await calculating;
  expect(calculated.status()).toBe(200);
  await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');
  await expect.poll(async()=>(await readNative()).length).toBeGreaterThan(0);
  const transport=await readNative();
  const nativeSelection=calculated.request().postDataJSON();
  const hostile=await context.request.post(calculated.url(),{data:{...nativeSelection,speed_override:999,metadata:fields}});
  expect(hostile.status()).toBe(400);
  expect(await readNative()).toEqual(transport);
  observations.engine={requests:transport,refused_with_extra_fields:hostile.status()};
  const readiness='costing,costing_options,locations,units';
  const directions='alternates,costing,costing_options,language,locations,shape_format,units';
  expect(transport.some(request=>request.keys?.join(',')===directions)).toBe(true);
  for(const request of transport){
   expect(request.override_seen).toBe(false);
   expect(request.costing).toBe('auto');
   expect([readiness,directions]).toContain(request.keys.join(','));
   expect(request.body_sha256).toMatch(/^[a-f0-9]{64}$/);
  }

  await page.getByLabel('New saved route name',{exact:true}).fill(literal);
  await page.getByRole('button',{name:'Save selected route',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText(literal);
  const routeId=await page.getByLabel('Saved route reference',{exact:true}).inputValue();
  expect(routeId).toMatch(uuid);
  await page.getByLabel('Annotation fields (JSON)',{exact:true}).fill(JSON.stringify(fields));
  await page.getByRole('button',{name:'Add path annotation',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 2');
  const note=page.getByRole('list',{name:'Saved path annotations',exact:true}).locator('pre');
  await expect(note).toContainText('speed_override');
  expect(JSON.parse(await note.innerText())).toEqual(fields);
  await expect(note.locator('img,script,a')).toHaveCount(0);
  const route=await context.request.get(origin+'/api/v1/saved-routes/'+routeId);
  expect(route.status()).toBe(200);
  expect(route.headers()['cache-control']).toBe('private, no-store');
  const savedRoute=await route.json();
  expect(savedRoute.name).toBe(literal);
  expect(savedRoute.revision).toBe(2);
  expect(areaRevision.document_sha256).toMatch(/^[a-f0-9]{64}$/);
  expect(canonical.document_sha256).toMatch(/^[a-f0-9]{64}$/);
  expect(savedRoute.path_sha256).toMatch(/^[a-f0-9]{64}$/);
  expect(nativeSelection.graph_release).toMatch(/^sha256:[a-f0-9]{64}$/);
  observations.versions={area_revision:revision,area_sha256:areaRevision.document_sha256,
   metadata_sha256:canonical.document_sha256,route_revision:savedRoute.revision,path_sha256:savedRoute.path_sha256,
   graph_release:nativeSelection.graph_release,profile_gate:nativeSelection.profile_gate};

  anonymous=await browser.newContext({ignoreHTTPSErrors:false});
  const denied=await browser.newContext({ignoreHTTPSErrors:false});
  try{
   const peer=await authenticate(denied,'9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0'));
   expect(peer.subject).not.toBe(owner.subject);
   for(const [kind,path,ref] of [['area','areas/',id],['saved_route','saved-routes/',routeId]] as const){
    const query=origin+'/api/v1/search/resources?kind='+kind+'&q='+encodeURIComponent(literal);
    const positive=await context.request.get(query);
    expect(positive.status()).toBe(200);
    expect(positive.headers()['cache-control']).toBe('private, no-store');
    expect((await positive.json()).items.map((x:{id:string})=>x.id)).toEqual([ref]);
    expect((await denied.request.get(query)).status()).toBe(200);
    const negative=await denied.request.get(query,{headers:{'If-None-Match':'*'}});
    expect((await negative.json()).items).toEqual([]);
    const direct=await denied.request.get(origin+'/api/v1/'+path+ref,{headers:{'If-None-Match':'*'}});
    expect(direct.status()).toBe(404);
    expect(await direct.text()).not.toContain('XC022');
   }
   const injection=await context.request.get(origin+'/api/v1/search/resources?q='+encodeURIComponent("' OR '1'='1 --"));
   expect(injection.status()).toBe(200);expect((await injection.json()).items).toEqual([]);
   expect((await denied.request.get(origin+'/api/v1/resources/'+id+'/export')).status()).toBe(404);
  }finally{await denied.close();}

  async function independent(ctx:BrowserContext,expected:boolean){
   const client=await ctx.newPage();watch(client);
   await client.goto(origin+'/owned-overlay-client/index.html');
   await expect(ready(client)).toHaveText('Public map ready.',{timeout:25000});
   await client.getByRole('button',{name:'Refresh private overlay',exact:true}).click();
   if(expected){
    await expect(client.getByLabel('Rendered private feature IDs')).toContainText(id);
    expect(await client.locator('body').innerText()).not.toContain(literal);
   }else{
    await expect(client.getByLabel('Private overlay state')).toHaveText('Unavailable');
    await expect(client.getByLabel('Rendered private feature IDs')).toHaveText('[]');
   }
   await client.getByText('Rendered public features',{exact:true}).click();
   expect(JSON.parse(await client.locator('#features').innerText()).roads).toContain('osm:way:1');
   await safe(client);
   await client.close();
  }
  await independent(context,true);
  await independent(anonymous,false);
  await safe(page);
  expect(await canaryHits()).toBe(1);
  observations.projections={popup:'literal',route:'literal',search:'filtered',export:'lossless',independent:'filtered',
   ingress_canary_control:await canaryHits(),
   persisted_sha256:createHash('sha256').update(persisted).digest('hex'),outbound_canaries:requests.length};
 }finally{
  if(anonymous)await anonymous.close();
  if(observing&&await command(['inspect','--format',format,observer])===project)await command(['rm','-f',observer]);
  await info.attach('hostile-content-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});
