import {test,expect,type Page,type BrowserContext} from '@playwright/test';
import {readFile,stat,appendFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {PNG} from 'pngjs';
import {root,origin,phone,authority,uuid,sql,fixtureOwner,signIn,session,logout} from './fixtures';

const sha=(v:Buffer|string)=>createHash('sha256').update(v).digest('hex');
const list=(page:Page)=>page.getByRole('list',{name:'Private areas',exact:true});
const choice=(page:Page,id:string)=>list(page).locator('[data-area-id="'+id+'"]');
async function archiveIdentity(){
 const result:Record<string,{sha256:string;bytes:number;mtime_ms:number;birth_ms:number}>={};
 for(const name of ['basemap.mbtiles','manifest.json']){
  const file=path.join(root,'.tools/local-identity/public-maps/snapshot',name),info=await stat(file);
  result[name]={sha256:sha(await readFile(file)),bytes:info.size,mtime_ms:info.mtimeMs,birth_ms:info.birthtimeMs};
 }
 return result;
}
async function pink(page:Page){const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({animations:'disabled'}));let count=0;for(let i=0;i<p.data.length;i+=4)if(p.data[i]>145&&p.data[i]<215&&p.data[i+1]<75&&p.data[i+2]>65&&p.data[i+2]<150)count++;return count;}
async function mapReady(page:Page,theme='Streets'){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(theme+' map ready.',{timeout:25000});}
async function overlay(context:BrowserContext){
 const response=await context.request.get(origin+'/api/v1/areas/overlay/0/0/0');expect(response.status()).toBe(200);
 expect(response.headers()['cache-control']).toBe('private, no-store');const vary=response.headers().vary?.split(',').map(s=>s.trim().toLowerCase());expect(vary).toEqual(expect.arrayContaining(['cookie','authorization']));
 const body=await response.json();expect(body.type).toBe('FeatureCollection');return body;
}
async function topology(page:Page){
 const cdp=await page.context().newCDPSession(page),scripts=new Map<string,string>(),owned:Record<string,number>={},all:Record<string,number>={},other:Record<string,number>={};
 cdp.on('Debugger.scriptParsed',entry=>scripts.set(entry.scriptId,entry.url));
 try{await cdp.send('Debugger.enable');for(const [name,expression] of Object.entries({window:'window',document:'document',canvas:"document.querySelector('.map-canvas canvas')",container:"document.querySelector('.map-canvas')"})){
  const object=await cdp.send('Runtime.evaluate',{expression,returnByValue:false});expect(object.result.objectId,'Actual map DOM object must exist').toBeTruthy();
  const observed=await cdp.send('DOMDebugger.getEventListeners',{objectId:object.result.objectId!});all[name]=observed.listeners.length;owned[name]=0;
  for(const listener of observed.listeners){const url=scripts.get(listener.scriptId)??'';if(url.startsWith(origin+'/assets/'))owned[name]++;else{const source=url===''?'anonymous':url.includes('playwright')?'browser-tool':'other';other[name+':'+source]=(other[name+':'+source]??0)+1;}}
  await cdp.send('Runtime.releaseObject',{objectId:object.result.objectId!});
 }}finally{await cdp.detach();}
 expect(owned.window,'Owned application window listener inventory must be nonempty').toBeGreaterThan(0);expect(owned.canvas).toBeGreaterThan(0);
 return {owned,all,other};
}
async function independent(context:BrowserContext,expected:string[],oracle:Record<string,string[]>){
 const page=await context.newPage();
 try{
  await page.goto(origin+'/owned-overlay-client/index.html');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
  await expect(page.getByLabel('Private overlay state',{exact:true})).toHaveText(JSON.stringify(expected));
  await expect.poll(async()=>JSON.parse(await page.getByLabel('Rendered private feature IDs',{exact:true}).innerText())).toEqual(expected);
  await page.getByText('Rendered public features',{exact:true}).click();const decoded=JSON.parse(await page.locator('#features').innerText());
  for(const [layer,ids] of Object.entries(oracle))for(const id of ids)expect(decoded[layer],'Hand-authored public fixture feature IDs').toContain(id);
  await expect.poll(async()=>JSON.parse(await page.getByLabel('Private overlay topology',{exact:true}).innerText()).sources).toBe(1);
  const before=JSON.parse(await page.getByLabel('Private overlay topology',{exact:true}).innerText());expect(before.sources).toBe(1);expect(before.layers).toBe(1);expect(before.idle_listeners).toBeGreaterThan(0);expect(before.style_listeners).toBeGreaterThan(0);
  for(const theme of ['dark','streets','dark']){
   await page.getByLabel('Style',{exact:true}).selectOption(theme);
   await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.');
   await expect(page.getByLabel('Private overlay state',{exact:true})).toHaveText(JSON.stringify(expected));
   await expect.poll(async()=>JSON.parse(await page.getByLabel('Private overlay topology',{exact:true}).innerText()).sources).toBe(1);
   await expect.poll(async()=>JSON.parse(await page.getByLabel('Rendered private feature IDs',{exact:true}).innerText())).toEqual(expected);
   expect(JSON.parse(await page.getByLabel('Private overlay topology',{exact:true}).innerText()),'Independent renderer must not accumulate sources/layers/listeners').toEqual(before);
  }
  return {public_ids:oracle,private_ids:expected,topology:before,actual_rendered:true};
 }finally{await page.close();}
}
async function archive(context:BrowserContext,id:string){
 const current=await context.request.get(origin+'/api/v1/areas/'+id);if(current.status()!==200)throw Error('Owned area cleanup read refused');const value=await current.json();if(value.lifecycle==='archived')return;
 const me=await session(context);const response=await context.request.post(origin+'/api/v1/areas/'+id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':me.csrf,'If-Match':value.etag,'Idempotency-Key':crypto.randomUUID()}});if(response.status()!==200)throw Error('Owned area cleanup refused with status '+response.status());
}

test('original P06-T027 T028 T029 use real actors for overlay isolation committed refresh and pending style recovery',async({page,context,browser},info)=>{
 test.setTimeout(180000);
 await fixtureOwner();const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/private-overlay-procedures.json'),'utf8'));
 const before=await archiveIdentity(),second='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');
 let b:BrowserContext|undefined,pageB:Page|undefined,actorA='',actorB='',id='',held=false,released=false,release:()=>void=()=>{},done:Promise<void>=Promise.resolve(),registered=false,cleanupError=false;
 const completed:Record<string,unknown>={},diagnostics={page_errors:0,console_errors:0};let primaryError:unknown,stage='sign-in';const cleanupErrors:string[]=[],httpFailures:{operation:string;status:number}[]=[];
 const progress=async(next:string)=>{stage=next;await appendFile(info.outputPath('procedure-progress.jsonl'),JSON.stringify({at:new Date().toISOString(),stage,completed:Object.keys(completed)})+'\n');};
 const topologySamples:Awaited<ReturnType<typeof topology>>[]=[];const consoleFailures:{source:string;status:number|null}[]=[];const watch=(p:Page)=>{p.on('response',r=>{const pathname=new URL(r.url()).pathname;if(r.status()>=400)httpFailures.push({operation:pathname.startsWith('/api/v1/maps-session/')?'session':pathname.includes('/areas/overlay/')?'overlay':pathname.startsWith('/api/v1/areas')?'area':pathname.includes('/postal-codes/')?'postal':'other',status:r.status()});});p.on('pageerror',()=>diagnostics.page_errors++);p.on('console',event=>{if(event.type()==='error'){const url=event.location().url,source=url.endsWith('/favicon.ico')?'favicon':url.includes('/assets/')?'app_asset':url.startsWith(origin)?'same_origin':'other',status=Number(event.text().match(/status of ([0-9]{3})/)?.[1])||null;consoleFailures.push({source,status});if(!(source==='favicon'&&status===404))diagnostics.console_errors++;}});};watch(page);
 try{
  await page.goto(origin+'/');await mapReady(page);await signIn(page);actorA=(await session(context)).subject;expect(actorA).toMatch(uuid);
  b=await browser.newContext({ignoreHTTPSErrors:false,acceptDownloads:true,viewport:{width:1280,height:1000}});pageB=await b.newPage();b.setDefaultTimeout(6000);b.setDefaultNavigationTimeout(15000);watch(pageB);
  await pageB.goto(origin+'/');await mapReady(pageB);await signIn(pageB,second);actorB=(await session(b)).subject;expect(actorB).toMatch(uuid);expect(actorA).not.toBe(actorB);
  // Operator-owned grant/approval setup is separate from both rendered sign-ins.
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);
  await progress('create');await page.bringToFront();await page.getByRole('button',{name:'Open area studio',exact:true}).click();await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:fixture.area_name,geometry:fixture.geometry,attributes:{canary:'owned-A-only'}}}));
  await page.getByRole('button',{name:'Preview import',exact:true}).click();await page.getByRole('button',{name:'Use imported draft',exact:true}).click();await page.getByRole('button',{name:'Save area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');id=await page.getByLabel('Saved area',{exact:true}).inputValue();expect(id).toMatch(uuid);
  const created=await context.request.get(origin+'/api/v1/areas/'+id);expect(created.status()).toBe(200);expect((await created.json()).id).toBe(id);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();await page.getByRole('checkbox',{name:/My areas/}).check();await expect(choice(page,id)).toContainText('revision 1');await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  for(let i=0;i<3;i++){
   const owner=await overlay(context);expect(owner.features.map((f:{id:string})=>f.id)).toEqual([id]);
   const other=await overlay(b);expect(other.features.map((f:{id:string})=>f.id),'P06-T027: ungranted B sees no A private canary at same XYZ').toEqual([]);
  }
  for(const query of ['?role=ADMIN','?actor='+actorA,'?filter=private&role=editor'])expect((await b.request.get(origin+'/api/v1/areas/overlay/0/0/0'+query)).status(),'Role/filter query shortcuts must be refused').toBe(400);
  const spoof=await b.request.get(origin+'/api/v1/areas/overlay/0/0/0',{headers:{'X-User-Id':actorA,'X-User-Roles':'ADMIN'}});expect(spoof.status()).toBe(200);expect((await spoof.json()).features).toEqual([]);
  await progress('independent-isolation');const clientA=await independent(context,[id],fixture.public_feature_ids),clientB=await independent(b,[],fixture.public_feature_ids);
  completed['P06-T027']={status:'passed',same_xyz:'0/0/0',alternations:3,private_cache:'private, no-store',vary:['Cookie','Authorization'],role_query_and_headers_refused:true,clientA,clientB};

  await progress('committed-refresh');await page.bringToFront();await page.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect(choice(page,id)).toContainText('revision 1');await choice(page,id).click();
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Loaded saved revision 1');await page.getByLabel('Area ring',{exact:true}).selectOption({label:'Part 1 · outer 0'});
  await page.getByLabel('Area longitude',{exact:true}).fill(String(fixture.edited_first_longitude));await page.getByRole('button',{name:'Apply area coordinate',exact:true}).click();
  const refreshed=page.waitForResponse(async response=>new URL(response.url()).pathname.includes('/areas/overlay/')&&response.status()===200&&(await response.json()).features.some((f:{id:string;properties:{revision:number}})=>f.id===id&&f.properties.revision===2));
  await page.getByRole('button',{name:'Save area',exact:true}).click();await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 2');const updated=await(await refreshed).json();
  const changed=updated.features.find((f:{id:string})=>f.id===id);expect(changed.geometry.coordinates.flat(Infinity)).toContain(fixture.edited_first_longitude);
  const committed=await context.request.get(origin+'/api/v1/areas/'+id);expect(committed.status()).toBe(200);const saved=await committed.json();expect(saved.revision).toBe(2);expect(JSON.parse(saved.document_json).geometry.coordinates.flat(Infinity)).toContain(fixture.edited_first_longitude);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();await expect(choice(page,id),'P06-T028: committed overlay revision refreshes in the live UI').toContainText('revision 2');await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  await page.reload();await mapReady(page);await page.getByRole('checkbox',{name:/My areas/}).check();await expect(choice(page,id)).toContainText('revision 2');const updatedClient=await independent(context,[id],fixture.public_feature_ids);expect(await archiveIdentity(),'P06-T028: editing must not rebuild or alter the immutable archive').toEqual(before);
  completed['P06-T028']={status:'passed',revision_before:1,revision_after:2,edited_longitude:fixture.edited_first_longitude,canonical_matches:true,overlay_matches:true,archive_unchanged:true,independent:updatedClient};

  await progress('grant-B');await sql(`INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('${id}','${authority}','${actorB}',ARRAY['read']) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions;`);
  await progress('viewer-overlay');await pageB.bringToFront();await pageB.getByRole('checkbox',{name:/My areas/}).check();await expect(choice(pageB,id)).toContainText('revision 2');await choice(pageB,id).click();
  await progress('postal-selection');await pageB.getByLabel('Indian PIN',{exact:true}).fill(fixture.postal_pin);await pageB.getByRole('button',{name:'Search PIN',exact:true}).click();await expect(pageB.getByRole('status',{name:'Postal status',exact:true})).toHaveText('Postal boundary and exact neighbours loaded.');
  await progress('style-reconstruction');await pageB.getByLabel('Roads',{exact:true}).uncheck();const listeners=await topology(pageB);topologySamples.push(listeners);
  for(const theme of ['Dark','Streets','Dark']){
   await pageB.getByRole('button',{name:theme,exact:true}).click();await mapReady(pageB,theme);
   await expect(choice(pageB,id)).toHaveAttribute('aria-pressed','true');await expect.poll(()=>pink(pageB!),{message:'P06-T029: style reconstruction restores the current private geometry'}).toBeGreaterThan(10);
   await expect(pageB.getByLabel('Roads',{exact:true})).not.toBeChecked();await expect(pageB.getByRole('heading',{name:'PIN '+fixture.postal_pin,exact:true})).toBeVisible();
   const observed=await topology(pageB);topologySamples.push(observed);expect(observed.owned,'P06-T029: style rebuild must not accumulate owned application DOM listeners').toEqual(listeners.owned);
  }
  await progress('held-revocation');let finish:()=>void=()=>{};done=new Promise<void>(resolve=>finish=resolve);const barrier=new Promise<void>(resolve=>release=resolve);let first=true;
  await pageB.route('**/api/v1/areas/overlay/**',async route=>{if(!first){await route.continue();return;}first=false;
   try{const actual=await route.fetch();expect((await actual.json()).features.some((f:{id:string})=>f.id===id)).toBe(true);held=true;await barrier;if(route.request().failure())return;try{await route.fulfill({response:actual});}catch(error){if(!released||!String(error).includes('Route is already handled'))throw error;}}
   finally{finish();}
  });registered=true;
  await pageB.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect.poll(()=>held).toBe(true);
  await sql(`DELETE FROM spatial.resource_grants WHERE resource_id='${id}' AND issuer='${authority}' AND subject='${actorB}';`);
  await pageB.getByRole('button',{name:'Streets',exact:true}).click();await mapReady(pageB);await pageB.getByRole('button',{name:'Dark',exact:true}).click();await mapReady(pageB,'Dark');
  released=true;release();await done;await pageB.unroute('**/api/v1/areas/overlay/**');registered=false;
  await expect(choice(pageB,id),'P06-T029: revoked held geometry must never return without a manual refresh').toHaveCount(0);await expect.poll(()=>pink(pageB!),{message:'P06-T029: revoked geometry must clear from actual map pixels'}).toBe(0);
  expect((await overlay(b)).features).toEqual([]);await expect(pageB.getByLabel('Roads',{exact:true})).not.toBeChecked();await expect(pageB.getByRole('heading',{name:'PIN '+fixture.postal_pin,exact:true})).toBeVisible();
  expect((await topology(pageB)).owned).toEqual(listeners.owned);expect(await archiveIdentity()).toEqual(before);expect(diagnostics).toEqual({page_errors:0,console_errors:0});
  completed['P06-T029']={status:'passed',styles:['Dark','Streets','Dark','Streets','Dark'],postal:fixture.postal_pin,filter_roads:false,held_actual_response:true,grant_revoked:true,no_stale_pixels:true,dom_listener_counts:listeners,archive_unchanged:true};
  await info.attach('private-map-pixels',{body:await pageB.locator('.map-canvas canvas').screenshot({animations:'disabled'}),contentType:'image/png'});
 }catch(error){primaryError=error;}finally{
  await progress('cleanup');
  released=true;release();if(registered&&pageB){if(held)await done.catch(()=>{});await pageB.unroute('**/api/v1/areas/overlay/**').catch(()=>{});}
  // Stop rendered observers before API logout so cleanup cannot create new UI reads.
  if(pageB)await pageB.close();await page.close();
  if(id&&uuid.test(id))try{await archive(context,id);}catch{cleanupError=true;cleanupErrors.push('archive');}
  for(const [index,ctx] of [context,b].entries())if(ctx)try{await logout(ctx);}catch{cleanupError=true;cleanupErrors.push('logout-'+index);}
  if(uuid.test(actorA)&&uuid.test(actorB))try{await sql(`DELETE FROM spatial.resource_grants WHERE resource_id='${id}' AND issuer='${authority}' AND subject='${actorB}'; UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');`);}catch{cleanupError=true;cleanupErrors.push('grants');}
  if(b)await b.close();
  await info.attach('original-overlay-procedures',{body:Buffer.from(JSON.stringify({scope:'Actual Java sessions and bounded owned synthetic archive; no production/source admission',completed,stage,httpFailures,consoleFailures,topologySamples,cleanupErrors,archive_before:before,diagnostics,cleanup_passed:!cleanupError,raw_authentication_retained:false},null,2)),contentType:'application/json'});
  if(primaryError)throw primaryError;
  expect(cleanupError,'Owned fixture cleanup must finish without leaking sessions/grants').toBe(false);
 }
});
