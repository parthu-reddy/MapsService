import {test,expect,type Page,type BrowserContext} from '@playwright/test';
import {readFile,stat,appendFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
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
  return {public_ids:decoded,private_ids:JSON.parse(await page.getByLabel('Rendered private feature IDs',{exact:true}).innerText()),topology:before,actual_rendered:true};
 }finally{await page.close();}
}
async function archive(context:BrowserContext,id:string){
 const current=await context.request.get(origin+'/api/v1/areas/'+id);if(current.status()!==200)throw Error('Owned area cleanup read refused with status '+current.status());const value=await current.json();if(value.lifecycle==='archived')return;
 const me=await session(context);const response=await context.request.post(origin+'/api/v1/areas/'+id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':me.csrf,'If-Match':value.etag,'Idempotency-Key':crypto.randomUUID()}});if(response.status()!==200)throw Error('Owned area cleanup refused with status '+response.status());
}

test('original P06-T018 compares public filters and private access to the fixture oracle',async({page,context,browser},info)=>{
 test.setTimeout(180000);
 await fixtureOwner();
 const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/private-overlay-procedures.json'),'utf8'));
 const basemap=JSON.parse(await readFile(path.join(root,'tests/fixtures/basemap/oracle.json'),'utf8'));
 // These attributes and PIN relationships come from the authored source fixtures.
 const state='osm:way:501', primary='osm:way:1', cafe='osm:node:2';
 const expectedPINs=['123456','234567'];
 const second='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');
 const other=await browser.newContext({ignoreHTTPSErrors:false,viewport:{width:1280,height:1000}});
 const comparison=await other.newPage();
 const steps:unknown[]=[];
 const failures:string[]=[];
 const optionalResponses:{actor:string;stage:string;status:number}[]=[];
 let firstFailure:unknown;
 let id:string|undefined, stage='sign-in';
 const ownAreas=page.getByRole('checkbox',{name:/My areas/});
 const otherAreas=comparison.getByRole('checkbox',{name:/My areas/});
 for(const [actor,tab] of [['owner',page],['ungranted',comparison]] as const){
  tab.on('pageerror',()=>failures.push(actor+':uncaught_page_error'));
  tab.on('response',response=>{
   const url=new URL(response.url());
   if(url.origin!==origin||response.status()<500)return;
   if(url.pathname.startsWith('/terrain/')||url.pathname.startsWith('/api/v1/terrain/')){
    optionalResponses.push({actor,stage,status:response.status()});
    return;
   }
   const operation=url.pathname.startsWith('/api/v1/maps-session/')?'session':
    url.pathname.includes('/areas/overlay/')?'overlay':url.pathname.includes('/postal-codes/')?'postal':'map';
   failures.push([actor,stage,operation,response.status()].join(':'));
  });
 }
 async function visible(){
  await page.getByRole('button',{name:'Browse visible features',exact:true}).click();
  const labels=await page.getByRole('list',{name:'Visible public features',exact:true}).getByRole('button').evaluateAll(
   buttons=>buttons.map(button=>button.getAttribute('aria-label')!.slice('Inspect '.length)).sort());
  return labels;
 }
 async function privateAccess(){
  const allowed=(await overlay(context)).features.map((feature:{id:string})=>feature.id);
  const denied=(await overlay(other)).features.map((feature:{id:string})=>feature.id);
  expect(allowed).toEqual([id]);
  expect(denied).toEqual([]);
  expect(await pink(comparison)).toBe(0);
  return {owner:allowed,ungranted:denied};
 }
 try{
  const xyz=basemap.point.tile.join('/');
  const requested=page.waitForResponse(response=>response.status()===200&&new URL(response.url()).pathname.endsWith('/tiles/'+xyz+'.mvt'));
  const requestedStyle=page.waitForResponse(response=>response.status()===200&&new URL(response.url()).pathname.endsWith('/styles/streets.json'));
  await page.goto(origin+'/');
  await mapReady(page);
  const tileResponse=await requested;
  const style=await requestedStyle;
  const raw=await tileResponse.body();
  const tile=new VectorTile(new PbfReader(raw));
  const decoded=Object.fromEntries(Object.entries(tile.layers).map(([name,layer])=>[
   name,[...new Set(Array.from({length:layer.length},(_,i)=>layer.feature(i).properties.feature_ref))].sort(),
  ]));
  const expected=Object.fromEntries(Object.entries(basemap.z14_references as Record<string,string[]>).map(([layer,ids])=>[layer,[...ids].sort()]));
  // The oracle lists the whole z14 archive. The authored bench at 77.616 E
  // is east of this tile's 77.607421875 E seam and outside its tile buffer.
  expected.pois=expected.pois.filter(feature=>feature!=='osm:node:4');
  expect(decoded).toEqual(expected);
  const boundary=tile.layers.boundaries.feature(0).properties;
  expect(boundary).toMatchObject({feature_ref:state,class:'administrative',admin_level:'4',osm_id:'501',osm_type:'way'});
  steps.push({stage:'pinned_tile',xyz,path:new URL(tileResponse.url()).pathname,sha256:sha(raw),
   style:{path:new URL(style.url()).pathname,sha256:sha(await style.body())},expected,observed:decoded});

  await signIn(page);
  const actorA=(await session(context)).subject;
  await comparison.goto(origin+'/');
  await mapReady(comparison);
  await signIn(comparison,second);
  const actorB=(await session(other)).subject;
  expect(actorA).toMatch(uuid);expect(actorB).toMatch(uuid);expect(actorA).not.toBe(actorB);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);
  stage='private_fixture';
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:fixture.area_name,geometry:fixture.geometry,attributes:{}}}));
  await page.getByRole('button',{name:'Preview import',exact:true}).click();
  await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
  const saved=page.waitForResponse(response=>response.request().method()==='POST'&&new URL(response.url()).pathname==='/api/v1/areas',{timeout:25000});
  await page.getByRole('button',{name:'Save area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  const receipt=await saved;
  expect(receipt.ok()).toBe(true);
  const created=await receipt.json();
  expect(created.id).toMatch(uuid);
  id=String(created.id);
  await expect(page.getByLabel('Saved area',{exact:true})).toHaveValue(id);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await mapReady(page);
  await ownAreas.check();
  await otherAreas.check();
  await expect(choice(page,id)).toBeVisible();
  await expect(comparison.getByRole('status',{name:'Private areas status'})).toHaveText('No permitted private areas in this view.');
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);

  stage='public_filters';
  await expect.poll(visible).toEqual(expect.arrayContaining([primary,cafe,state]));
  const baseline=await visible();
  const filters=[
   {name:'POI',control:page.getByRole('checkbox',{name:'Places of interest',exact:true}),removed:['osm:node:2']},
   {name:'highway class',control:page.getByRole('checkbox',{name:'primary',exact:true}),removed:[primary]},
   {name:'roads',control:page.getByRole('checkbox',{name:'Roads',exact:true}),removed:expected.roads},
  ];
  await page.getByText('Highway classes',{exact:true}).click();
  for(const filter of filters){
   await filter.control.uncheck();
   const expectedIDs=baseline.filter(feature=>!filter.removed.includes(feature));
   await expect.poll(visible).toEqual(expectedIDs);
   steps.push({filter:filter.name,expected:expectedIDs,observed:await visible(),private:await privateAccess()});
   await filter.control.check();
   await expect.poll(visible).toEqual(baseline);
  }
  const stateSelect=page.getByLabel('State',{exact:true});
  await stateSelect.selectOption('hidden');
  const withoutState=baseline.filter(feature=>feature!==state);
  await expect.poll(visible).toEqual(withoutState);
  steps.push({filter:'state hidden',expected:withoutState,observed:await visible(),private:await privateAccess()});
  await stateSelect.selectOption(state);
  await expect.poll(visible).toEqual(baseline);
  await page.getByRole('button',{name:'Inspect '+state,exact:true}).click();
  const inspector=page.getByRole('region',{name:'Feature inspector'});
  await expect(inspector.getByText(state,{exact:true}).last()).toBeVisible();
  steps.push({filter:'state selected',expected:state,observed:await stateSelect.inputValue()});

  stage='private_filter';
  await ownAreas.uncheck();
  await expect(list(page)).toHaveCount(0);
  await expect.poll(()=>pink(page)).toBe(0);
  steps.push({filter:'private areas hidden',rendered_owner_pixels:await pink(page),private:await privateAccess()});
  await ownAreas.check();
  await expect(choice(page,id)).toBeVisible();
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  const badQuery=await other.request.get(origin+'/api/v1/areas/overlay/0/0/0?role=ADMIN&filter=private');
  expect(badQuery.status()).toBe(400);
  const spoof=await other.request.get(origin+'/api/v1/areas/overlay/0/0/0',{headers:{'X-User-Id':actorA,'X-User-Roles':'ADMIN'}});
  expect(spoof.status()).toBe(200);
  expect((await spoof.json()).features).toEqual([]);
  steps.push({filter:'private areas shown',rendered_owner_pixels:await pink(page),private:await privateAccess(),bypass_status:[badQuery.status(),spoof.status()]});

  stage='independent_client';
  const publicOracle={roads:[primary],pois:[cafe],boundaries:[state]};
  steps.push({stage,owner:await independent(context,[id],publicOracle),ungranted:await independent(other,[],publicOracle)});

  stage='postal_filter';
  const postal=page.getByRole('region',{name:'Postal explorer',exact:true});
  for(const pin of expectedPINs){
   await postal.getByLabel('Indian PIN',{exact:true}).fill(pin);
   const geometry=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/'+pin+'/geometry'));
   const adjacency=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/'+pin+'/neighbors'));
   await postal.getByRole('button',{name:'Search PIN',exact:true}).click();
   const result=await geometry;
   expect(result.status()).toBe(200);
   const body=await result.json();
   expect(body.properties.postal_code).toBe(pin);
   const selected=postal.getByRole('heading',{name:'PIN '+pin,exact:true});
   await expect(selected).toBeVisible();
   const neighbour=expectedPINs.find(code=>code!==pin)!;
   const adjacencyResponse=await adjacency;
   expect(adjacencyResponse.status()).toBe(200);
   const adjacent=(await adjacencyResponse.json()).features.map((feature:{properties:{postal_code:string;relation:string}})=>({
    pin:feature.properties.postal_code,relation:feature.properties.relation,
   }));
   expect(adjacent).toEqual([{pin:neighbour,relation:'EDGE_NEIGHBOUR'}]);
   const neighbours=postal.getByRole('list',{name:'Postal neighbours',exact:true});
   await expect(neighbours.getByRole('listitem')).toHaveCount(1);
   await expect(neighbours.getByRole('button',{name:'Select PIN '+neighbour,exact:true})).toBeVisible();
   steps.push({filter:'PIN',expected:{pin,neighbour},observed:{pin:body.properties.postal_code,adjacent,selection:await selected.innerText(),neighbours:await neighbours.innerText()},private:await privateAccess()});
  }
  expect(failures).toEqual([]);
  stage='complete';
 }catch(error){firstFailure=error;}
 finally{
  await Promise.all([page.close(),comparison.close()]);
  try{if(id)await archive(context,id);}
  catch{failures.push('area_cleanup_failed');}
  finally{
   await Promise.allSettled([logout(context),logout(other)]).then(results=>{
    if(results.some(result=>result.status==='rejected'))failures.push('session_cleanup_failed');
   });
   await other.close();
   await info.attach('filter-content-observations',{body:Buffer.from(JSON.stringify({scenario:'P06-T018',stage,steps,failures,optionalResponses})),contentType:'application/json'});
  }
 }
 if(firstFailure)throw firstFailure;
 expect(failures).toEqual([]);
});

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

test('original P12-T003 layer state and public filters survive complete workflows with real identities and edit return',async({page,context,browser},info)=>{
 test.setTimeout(240000);
 page.setDefaultTimeout(25000);
 await fixtureOwner();
 const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/private-overlay-procedures.json'),'utf8'));
 const basemap=JSON.parse(await readFile(path.join(root,'tests/fixtures/basemap/oracle.json'),'utf8'));
 const state='osm:way:501', primary='osm:way:1', cafe='osm:node:2';
 const expectedPINs=['123456','234567'];
 const second='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');
 const other=await browser.newContext({ignoreHTTPSErrors:false,viewport:{width:1280,height:1000}});
 const comparison=await other.newPage();
 comparison.setDefaultTimeout(25000);
 const steps:unknown[]=[];
 const failures:string[]=[];
 const optionalResponses:{actor:string;stage:string;status:number}[]=[];
 let firstFailure:unknown;
 let id:string|undefined, stage='sign-in';
 const ownAreas=page.getByRole('checkbox',{name:/My areas/});
 const otherAreas=comparison.getByRole('checkbox',{name:/My areas/});

 for(const [actor,tab] of [['owner',page],['ungranted',comparison]] as const){
  tab.on('pageerror',()=>failures.push(actor+':uncaught_page_error'));
  tab.on('response',response=>{
   const url=new URL(response.url());
   if(url.origin!==origin||response.status()<500)return;
   if(url.pathname.startsWith('/terrain/')||url.pathname.startsWith('/api/v1/terrain/')){
    optionalResponses.push({actor,stage,status:response.status()});
    return;
   }
   const operation=url.pathname.startsWith('/api/v1/maps-session/')?'session':
    url.pathname.includes('/areas/overlay/')?'overlay':url.pathname.includes('/postal-codes/')?'postal':'map';
   failures.push([actor,stage,operation,response.status()].join(':'));
  });
 }

 async function visible(){
  await page.getByRole('button',{name:'Browse visible features',exact:true}).click();
  const labels=await page.getByRole('list',{name:'Visible public features',exact:true}).getByRole('button').evaluateAll(
   buttons=>buttons.map(button=>button.getAttribute('aria-label')!.slice('Inspect '.length)).sort()
  );
  return labels;
 }

 async function privateAccess(){
  const allowed=(await overlay(context)).features.map((feature:{id:string})=>feature.id);
  const denied=(await overlay(other)).features.map((feature:{id:string})=>feature.id);
  expect(allowed).toEqual([id]);
  expect(denied).toEqual([]);
  expect(await pink(comparison)).toBe(0);
  return {owner:allowed,ungranted:denied};
 }

 try{
  // 1. Decode pinned basemap tile
  const xyz=basemap.point.tile.join('/');
  const requested=page.waitForResponse(response=>response.status()===200&&new URL(response.url()).pathname.endsWith('/tiles/'+xyz+'.mvt'),{timeout:25000});
  const requestedStyle=page.waitForResponse(response=>response.status()===200&&new URL(response.url()).pathname.endsWith('/styles/streets.json'),{timeout:25000});
  await page.goto(origin+'/');
  await mapReady(page);
  const tileResponse=await requested;
  const style=await requestedStyle;
  const raw=await tileResponse.body();
  const tile=new VectorTile(new PbfReader(raw));
  const decoded=Object.fromEntries(Object.entries(tile.layers).map(([name,layer])=>[
   name,[...new Set(Array.from({length:layer.length},(_,i)=>layer.feature(i).properties.feature_ref))].sort(),
  ]));
  const expected=Object.fromEntries(Object.entries(basemap.z14_references as Record<string,string[]>).map(([layer,ids])=>[layer,[...ids].sort()]));
  expected.pois=expected.pois.filter(feature=>feature!=='osm:node:4');
  expect(decoded).toEqual(expected);
  const boundary=tile.layers.boundaries.feature(0).properties;
  expect(boundary).toMatchObject({feature_ref:state,class:'administrative',admin_level:'4',osm_id:'501',osm_type:'way'});
  steps.push({stage:'pinned_tile',xyz,path:new URL(tileResponse.url()).pathname,sha256:sha(raw),
   style:{path:new URL(style.url()).pathname,sha256:sha(await style.body())},expected,observed:decoded});

  // 2. Real local identities
  await signIn(page);
  const actorA=(await session(context)).subject;
  await comparison.goto(origin+'/');
  await mapReady(comparison);
  await signIn(comparison,second);
  const actorB=(await session(other)).subject;
  expect(actorA).toMatch(uuid);expect(actorB).toMatch(uuid);expect(actorA).not.toBe(actorB);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);

  // 3. Create synthetic private area
  stage='private_fixture';
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:fixture.area_name,geometry:fixture.geometry,attributes:{canary:'workflow-canary-003'}}}));
  await page.getByRole('button',{name:'Preview import',exact:true}).click();
  await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
  const saved=page.waitForResponse(response=>response.request().method()==='POST'&&new URL(response.url()).pathname==='/api/v1/areas',{timeout:25000});
  await page.getByRole('button',{name:'Save area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  const receipt=await saved;
  expect(receipt.ok()).toBe(true);
  const created=await receipt.json();
  expect(created.id).toMatch(uuid);
  id=String(created.id);
  await expect(page.getByLabel('Saved area',{exact:true})).toHaveValue(id);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await mapReady(page);

  // Baseline private check
  await ownAreas.check();
  await otherAreas.check();
  await expect(choice(page,id)).toBeVisible();
  await expect(comparison.getByRole('status',{name:'Private areas status'})).toHaveText('No permitted private areas in this view.');
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  expect(await pink(comparison)).toBe(0);

  const baseline=await visible();
  expect(baseline).toEqual(expect.arrayContaining([primary,cafe,state]));

  const stateSelect=page.getByLabel('State',{exact:true});
  const highwayDetails=page.getByText('Highway classes',{exact:true});
  const highwayPrimary=page.getByRole('checkbox',{name:'primary',exact:true});
  const poiCheckbox=page.getByRole('checkbox',{name:'Places of interest',exact:true});
  const roadsCheckbox=page.getByRole('checkbox',{name:'Roads',exact:true});
  const postal=page.getByRole('region',{name:'Postal explorer',exact:true});

  // Filter Sequence 1: POI uncheck -> highway primary uncheck -> State hidden -> presentation toggle of My areas -> POI recheck (assert highway & state still excluded) -> restore
  stage='filter_sequence_1';
  await poiCheckbox.uncheck();
  const withoutPOI=baseline.filter(f=>f!==cafe);
  await expect.poll(visible).toEqual(withoutPOI);

  await highwayDetails.click();
  await highwayPrimary.uncheck();
  const withoutPOIAndPrimary=withoutPOI.filter(f=>f!==primary);
  await expect.poll(visible).toEqual(withoutPOIAndPrimary);

  await stateSelect.selectOption('hidden');
  const withoutPOIPrimaryState=withoutPOIAndPrimary.filter(f=>f!==state);
  await expect.poll(visible).toEqual(withoutPOIPrimaryState);

  // Presentation filtering never substitutes for private-resource authorization:
  await ownAreas.uncheck();
  await expect.poll(()=>pink(page)).toBe(0);
  const accessWhileHidden=await privateAccess();
  expect(accessWhileHidden.owner).toEqual([id]);
  expect(accessWhileHidden.ungranted).toEqual([]);

  // Check interaction: Re-checking POI must NOT reset highway or state filters!
  await poiCheckbox.check();
  const poiRestoredHighwayStateStillExcluded=baseline.filter(f=>f!==primary&&f!==state);
  await expect.poll(visible).toEqual(poiRestoredHighwayStateStillExcluded);
  expect(await highwayPrimary.isChecked()).toBe(false);
  expect(await stateSelect.inputValue()).toBe('hidden');

  // Restore ownAreas, State, highway primary
  await ownAreas.check();
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  await stateSelect.selectOption(state);
  await expect.poll(visible).toEqual(baseline.filter(f=>f!==primary));
  await highwayPrimary.check();
  await expect.poll(visible).toEqual(baseline);
  steps.push({sequence:'sequence_1',observed:await visible(),private:await privateAccess()});

  // Filter Sequence 2: Roads uncheck -> State hidden -> POI uncheck -> POI recheck -> State select specific -> roads recheck
  stage='filter_sequence_2';
  await roadsCheckbox.uncheck();
  const withoutRoads=baseline.filter(f=>!expected.roads.includes(f));
  await expect.poll(visible).toEqual(withoutRoads);
  expect(await visible()).toEqual(expect.arrayContaining([cafe,state]));

  await stateSelect.selectOption('hidden');
  const withoutRoadsAndState=withoutRoads.filter(f=>f!==state);
  await expect.poll(visible).toEqual(withoutRoadsAndState);
  expect(await roadsCheckbox.isChecked()).toBe(false);

  await poiCheckbox.uncheck();
  const withoutRoadsStatePOI=withoutRoadsAndState.filter(f=>f!==cafe);
  await expect.poll(visible).toEqual(withoutRoadsStatePOI);

  // Re-check POI: verify roads still unchecked and state still hidden (no unwanted reset)
  await poiCheckbox.check();
  expect(await roadsCheckbox.isChecked()).toBe(false);
  expect(await stateSelect.inputValue()).toBe('hidden');
  await expect.poll(visible).toEqual(withoutRoadsAndState);

  // Re-select specific state: verify roads still unchecked and POI still checked (no unwanted reset)
  await stateSelect.selectOption(state);
  expect(await stateSelect.inputValue()).toBe(state);
  expect(await roadsCheckbox.isChecked()).toBe(false);
  expect(await poiCheckbox.isChecked()).toBe(true);
  await expect.poll(visible).toEqual(withoutRoads);

  // Re-check roads: verify back to full baseline
  await roadsCheckbox.check();
  await expect.poll(visible).toEqual(baseline);
  expect(await stateSelect.inputValue()).toBe(state);
  steps.push({sequence:'sequence_2',observed:await visible(),private:await privateAccess()});

  // 3. Selection Variant 1: POI selection across edit mode (Area Studio) enter and return
  stage='poi_edit_return';
  await page.getByRole('button',{name:'Inspect '+cafe,exact:true}).click();
  const inspector=page.getByRole('region',{name:'Feature inspector'});
  await expect(inspector.getByText(cafe,{exact:true}).last()).toBeVisible();
  const poiHeading=await inspector.getByRole('heading',{level:2}).innerText();

  // Enter edit mode
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  const areaDialog=page.getByRole('dialog',{name:'Area studio'});
  await expect(areaDialog).toBeVisible();
  await expect(areaDialog.getByRole('status',{name:'Persistence status'})).toBeVisible();

  // Return to map from edit mode
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await expect(areaDialog).not.toBeVisible();
  await mapReady(page);

  // Assertions after returning from edit mode:
  // - Selected feature persists in feature inspector
  await expect(inspector.getByText(cafe,{exact:true}).last()).toBeVisible();
  expect(await inspector.getByRole('heading',{level:2}).innerText()).toBe(poiHeading);
  // - UI filter state preserved
  expect(await poiCheckbox.isChecked()).toBe(true);
  expect(await roadsCheckbox.isChecked()).toBe(true);
  expect(await stateSelect.inputValue()).toBe(state);
  // - Visible features match baseline
  await expect.poll(visible).toEqual(baseline);
  // - Private access verified
  const accessAfterPOIEdit=await privateAccess();
  expect(accessAfterPOIEdit.owner).toEqual([id]);
  expect(accessAfterPOIEdit.ungranted).toEqual([]);
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  expect(await pink(comparison)).toBe(0);
  steps.push({selection:'poi',feature:cafe,post_edit_visible:await visible(),private:accessAfterPOIEdit});

  // 4. Selection Variant 2: PIN selection across edit mode enter and return
  stage='pin_edit_return';
  await postal.getByLabel('Indian PIN',{exact:true}).fill('123456');
  const pinGeom2=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/123456/geometry'),{timeout:25000});
  await postal.getByRole('button',{name:'Search PIN',exact:true}).click();
  const geomResp2=await pinGeom2;
  expect(geomResp2.status()).toBe(200);
  await expect(postal.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
  await expect(postal.getByRole('button',{name:'Select PIN 234567',exact:true})).toBeVisible();

  // Capture visible IDs with PIN 123456 selected before entering edit mode
  const pinVisible=await visible();
  expect(pinVisible).toEqual(expect.arrayContaining([state]));

  // Enter edit mode
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await expect(areaDialog).toBeVisible();

  // Return to map
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await expect(areaDialog).not.toBeVisible();
  await mapReady(page);

  // Assertions after returning:
  // - Selected PIN and neighbour remain displayed
  await expect(postal.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
  await expect(postal.getByRole('button',{name:'Select PIN 234567',exact:true})).toBeVisible();
  // - Filter values and administrative state preserved
  expect(await stateSelect.inputValue()).toBe(state);
  expect(await roadsCheckbox.isChecked()).toBe(true);
  expect(await poiCheckbox.isChecked()).toBe(true);
  // - Unrelated public features and visible IDs preserved
  await expect.poll(visible).toEqual(pinVisible);
  expect(await visible()).toEqual(expect.arrayContaining([state]));
  // - Private access verified
  const accessAfterPINEdit=await privateAccess();
  expect(accessAfterPINEdit.owner).toEqual([id]);
  expect(accessAfterPINEdit.ungranted).toEqual([]);
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  expect(await pink(comparison)).toBe(0);
  steps.push({selection:'pin',code:'123456',post_edit_visible:await visible(),private:accessAfterPINEdit});

  // 5. Verify independent client projections as in P06-T018
  stage='independent_client';
  const publicOracle={roads:[primary],pois:[cafe],boundaries:[state]};
  steps.push({stage,owner:await independent(context,[id],publicOracle),ungranted:await independent(other,[],publicOracle)});

  expect(failures).toEqual([]);
  stage='complete';
 }catch(error){
  firstFailure=error;
 }finally{
  await Promise.all([page.close(),comparison.close()]);
  try{if(id)await archive(context,id);}
  catch{failures.push('area_cleanup_failed');}
  finally{
   await Promise.allSettled([logout(context),logout(other)]).then(results=>{
    if(results.some(result=>result.status==='rejected'))failures.push('session_cleanup_failed');
   });
   await sql(`UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}';`);
   await other.close();
   await info.attach('workflow-filter-state-observations',{
    body:Buffer.from(JSON.stringify({scenario:'P12-T003',stage,steps,failures,optionalResponses})),
    contentType:'application/json',
   });
  }
 }
 if(firstFailure)throw firstFailure;
 expect(failures).toEqual([]);
});

test('original P12-T004 safe map view links contain approved view state only across anonymous and other editor destinations',async({page,context,browser},info)=>{
 test.setTimeout(240000);
 page.setDefaultTimeout(25000);
 await fixtureOwner();
 const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/private-overlay-procedures.json'),'utf8'));
 const basemap=JSON.parse(await readFile(path.join(root,'tests/fixtures/basemap/oracle.json'),'utf8'));
 const state='osm:way:501', primary='osm:way:1', cafe='osm:node:2';
 const road='71000000-0000-4000-8000-000000000001';
 const second='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');
 const other=await browser.newContext({ignoreHTTPSErrors:false,viewport:{width:1280,height:1000}});
 const comparison=await other.newPage();
 comparison.setDefaultTimeout(25000);
 const anonContext=await browser.newContext({ignoreHTTPSErrors:false,viewport:{width:1280,height:1000}});
 const anonPage=await anonContext.newPage();
 anonPage.setDefaultTimeout(25000);
 const steps:unknown[]=[];
 const failures:string[]=[];
 const optionalResponses:{actor:string;stage:string;status:number}[]=[];
 let firstFailure:unknown;
 let id:string|undefined, stage='sign-in';
 let actorA='', actorB='';
 const allowedParams=new Set(['lon','lat','z','bearing','pitch','style','roads','pois','highways','pin','postal_release','feature','search_release','index','tile','tile_release','corners','map_scope']);

 for(const [actor,tab] of [['owner',page],['ungranted',comparison],['anonymous',anonPage]] as const){
  tab.on('pageerror',()=>failures.push(actor+':uncaught_page_error'));
  tab.on('response',response=>{
   const url=new URL(response.url());
   if(url.origin!==origin||response.status()<500)return;
   if(url.pathname.startsWith('/terrain/')||url.pathname.startsWith('/api/v1/terrain/')){
    optionalResponses.push({actor,stage,status:response.status()});
    return;
   }
   const operation=url.pathname.startsWith('/api/v1/maps-session/')?'session':
    url.pathname.includes('/areas/overlay/')?'overlay':url.pathname.includes('/postal-codes/')?'postal':'map';
   failures.push([actor,stage,operation,response.status()].join(':'));
  });
 }

 async function copyLink(p:Page):Promise<string>{
  const input=p.getByLabel('Public view link',{exact:true});
  await expect(input).toBeVisible({timeout:25000});
  await input.focus();
  await p.keyboard.press('ControlOrMeta+KeyA');
  await p.keyboard.press('ControlOrMeta+KeyC');
  let copied='';
  try{
   copied=await p.evaluate(()=>navigator.clipboard.readText());
  }catch{}
  if(!copied)copied=await input.inputValue();
  expect(copied).toBe(await input.inputValue());
  return copied;
 }

 function verifyLinkPrivacy(link:string,canaries:string[]){
  const url=new URL(link);
  for(const param of url.searchParams.keys()){
   expect(allowedParams.has(param),`URL parameter ${param} must be approved in frozen URL schema`).toBe(true);
  }
  for(const canary of canaries){
   expect(link.includes(canary),`Link must not contain canary ${canary}`).toBe(false);
  }
  for(const sensitive of ['token','jwt','password','cookie','secret']){
   expect(link.toLowerCase().includes(sensitive),`Link must not contain ${sensitive}`).toBe(false);
  }
 }

 try{
  await context.grantPermissions(['clipboard-read','clipboard-write']);
  await other.grantPermissions(['clipboard-read','clipboard-write']);
  await anonContext.grantPermissions(['clipboard-read','clipboard-write']);

  // 1. Setup real local identities and authorities
  await page.goto(origin+'/');
  await mapReady(page);
  await signIn(page);
  actorA=(await session(context)).subject;
  await comparison.goto(origin+'/');
  await mapReady(comparison);
  await signIn(comparison,second);
  actorB=(await session(other)).subject;
  expect(actorA).toMatch(uuid);expect(actorB).toMatch(uuid);expect(actorA).not.toBe(actorB);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);
  await sql(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true) ON CONFLICT (issuer,subject) DO UPDATE SET role='editor',approved=true,active=true,epoch=routing.actor_authorities.epoch+1; INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${actorA}',ARRAY['read','edit']) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions;`);

  // 2. Create private area with distinct canaries
  stage='private_fixture';
  const privateAreaCanary='CANARY_PRIV_AREA_META_9988';
  const privateSearchCanary='CANARY_PRIV_SEARCH_HISTORY_4455';
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({
   format:'maps-area-v1',crs:'EPSG:4326',
   document:{name:'Canary-Private-Area-004',geometry:fixture.geometry,attributes:{secret_meta:privateAreaCanary,search_history:privateSearchCanary}}
  }));
  await page.getByRole('button',{name:'Preview import',exact:true}).click();
  await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
  const saved=page.waitForResponse(response=>response.request().method()==='POST'&&new URL(response.url()).pathname==='/api/v1/areas',{timeout:25000});
  await page.getByRole('button',{name:'Save area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  const receipt=await saved;
  expect(receipt.ok()).toBe(true);
  const created=await receipt.json();
  id=String(created.id);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await mapReady(page);

  // Positive control: Actor A can read the private area via protected API
  const positiveControl=await context.request.get(origin+'/api/v1/areas/'+id);
  expect(positiveControl.status()).toBe(200);
  const positiveBody=await positiveControl.json();
  expect(JSON.stringify(positiveBody)).toContain(privateAreaCanary);

  const canaries=[id,privateAreaCanary,privateSearchCanary,'Canary-Private-Area-004',road];

  // 3. Variant A: Baseline public view link (camera + style)
  stage='variant_baseline_link';
  await expect(page.getByRole('button',{name:'Create public view link',exact:true})).toBeEnabled();
  await page.getByRole('button',{name:'Create public view link',exact:true}).click();
  const baselineLink=await copyLink(page);
  verifyLinkPrivacy(baselineLink,canaries);
  const baselineParams=new URL(baselineLink).searchParams;
  expect(baselineParams.get('style')).toBe('streets');
  expect(Number(baselineParams.get('z'))).toBeGreaterThan(0);
  steps.push({variant:'baseline_view',link:baselineLink,sanitized_fields:[...baselineParams.keys()]});

  // Open baseline link in anonymous context
  await anonPage.goto(baselineLink);
  await mapReady(anonPage);
  expect(await pink(anonPage)).toBe(0);
  // Protected read in anonymous context must fail with 401
  expect((await anonContext.request.get(origin+'/api/v1/areas/'+id)).status()).toBe(401);
  expect((await anonContext.request.get(origin+'/api/v1/areas/overlay/0/0/0')).status()).toBe(401);

  // Open baseline link in ungranted editor context
  await comparison.goto(baselineLink);
  await mapReady(comparison);
  expect(await pink(comparison)).toBe(0);
  // Protected read in ungranted editor context must fail with 403 or 404
  expect([403,404]).toContain((await other.request.get(origin+'/api/v1/areas/'+id)).status());
  expect((await overlay(other)).features).toEqual([]);

  // 4. Variant B: Public PIN selection link with corner filter
  stage='variant_pin_link';
  const postal=page.getByRole('region',{name:'Postal explorer',exact:true});
  await postal.getByLabel('Indian PIN',{exact:true}).fill('123456');
  const pinGeom=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/123456/geometry'),{timeout:25000});
  await postal.getByRole('button',{name:'Search PIN',exact:true}).click();
  expect((await pinGeom).status()).toBe(200);
  await expect(postal.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
  const cornerBox=postal.getByLabel('Include corner contacts',{exact:true});
  if(await cornerBox.count()){
   const cornersResp=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/123456/neighbors'),{timeout:25000});
   await cornerBox.check();
   await cornersResp;
   await expect(postal.getByRole('status',{name:'Postal status'})).toContainText(/loaded|loaded\./);
  }

  await page.getByRole('button',{name:'Create public view link',exact:true}).click();
  const pinLink=await copyLink(page);
  verifyLinkPrivacy(pinLink,canaries);
  const pinParams=new URL(pinLink).searchParams;
  expect(pinParams.get('pin')).toBe('123456');
  expect(pinParams.get('postal_release')).toMatch(uuid);
  steps.push({variant:'pin_selection',link:pinLink,pin:pinParams.get('pin'),postal_release:pinParams.get('postal_release')});

  // Open PIN link in anonymous destination
  await anonPage.goto(pinLink);
  await mapReady(anonPage);
  const anonPostal=anonPage.getByRole('region',{name:'Postal explorer',exact:true});
  await expect(anonPostal.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
  expect(await pink(anonPage)).toBe(0);
  expect((await anonContext.request.get(origin+'/api/v1/areas/'+id)).status()).toBe(401);

  // Open PIN link in ungranted editor destination
  await comparison.goto(pinLink);
  await mapReady(comparison);
  const compPostal=comparison.getByRole('region',{name:'Postal explorer',exact:true});
  await expect(compPostal.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
  expect(await pink(comparison)).toBe(0);
  expect([403,404]).toContain((await other.request.get(origin+'/api/v1/areas/'+id)).status());

  // 5. Variant C: Tile feature selection link
  stage='variant_tile_link';
  await page.getByRole('button',{name:'Browse visible features',exact:true}).click();
  const pickFeature=page.getByRole('button',{name:'Inspect '+primary,exact:true});
  await expect(pickFeature).toBeVisible();
  await pickFeature.click();
  await expect(page.getByRole('region',{name:'Feature inspector'}).getByText(primary,{exact:true}).last()).toBeVisible();
  await expect(page.getByRole('region',{name:'Feature inspector'}).getByText('Display attributes from the pinned public tile release.')).toBeVisible();

  await page.getByRole('button',{name:'Create public view link',exact:true}).click();
  const tileLink=await copyLink(page);
  verifyLinkPrivacy(tileLink,canaries);
  const tileParams=new URL(tileLink).searchParams;
  expect(tileParams.get('tile')).toBe(primary);
  expect(tileParams.get('tile_release')).toMatch(/^[a-f0-9]{64}$/);
  steps.push({variant:'tile_selection',link:tileLink,tile:tileParams.get('tile'),tile_release:tileParams.get('tile_release')});

  // Open tile link in anonymous destination
  await anonPage.goto(tileLink);
  await mapReady(anonPage);
  await expect(anonPage.getByRole('region',{name:'Feature inspector'}).getByText(primary,{exact:true}).last()).toBeVisible();
  expect(await pink(anonPage)).toBe(0);
  expect((await anonContext.request.get(origin+'/api/v1/areas/'+id)).status()).toBe(401);

  // Open tile link in ungranted destination
  await comparison.goto(tileLink);
  await mapReady(comparison);
  await expect(comparison.getByRole('region',{name:'Feature inspector'}).getByText(primary,{exact:true}).last()).toBeVisible();
  expect(await pink(comparison)).toBe(0);
  expect([403,404]).toContain((await other.request.get(origin+'/api/v1/areas/'+id)).status());

  // 6. Private Selection Variant: Private road focus pauses link sharing
  stage='private_focus_link_guard';
  const roadsRegion=page.getByRole('region',{name:'Road sections',exact:true});
  await roadsRegion.getByRole('button',{name:'Open road selector',exact:true}).click();
  await roadsRegion.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roadsRegion.getByLabel('Road catalogue',{exact:true}).selectOption(road);
  await roadsRegion.getByRole('button',{name:'Load road',exact:true}).click();

  // Assert sharing is paused while focused on private selection
  await expect(page.getByText('Public links are paused while the map is focused on a private selection.')).toBeVisible();
  await expect(page.getByRole('button',{name:'Create public view link',exact:true})).toBeDisabled();
  await expect(page.getByLabel('Public view link',{exact:true})).toHaveCount(0);
  steps.push({stage:'private_focus_paused',sharing_paused:true,warning_shown:true});

  // Return to public view using normal product control
  await page.getByRole('button',{name:'Return to public map view',exact:true}).click();
  await mapReady(page);
  await expect(page.getByRole('button',{name:'Create public view link',exact:true})).toBeEnabled();

  // Create, copy, and open from the restored safe view
  await page.getByRole('button',{name:'Create public view link',exact:true}).click();
  const restoredSafeLink=await copyLink(page);
  verifyLinkPrivacy(restoredSafeLink,canaries);
  expect(restoredSafeLink.includes(road)).toBe(false);
  steps.push({stage:'private_focus_returned_safe',link:restoredSafeLink});

  // 7. Verify destination re-authorization on reload
  stage='destination_reauthorization';
  await comparison.reload();
  await mapReady(comparison);
  expect(await pink(comparison)).toBe(0);
  const reloadedRead=await other.request.get(origin+'/api/v1/areas/'+id);
  expect([403,404]).toContain(reloadedRead.status());
  steps.push({stage:'destination_reload_reauthorization',actor:'ungranted',status:reloadedRead.status()});

  expect(failures).toEqual([]);
  stage='complete';
 }catch(error){
  firstFailure=error;
 }finally{
  await Promise.all([page.close(),comparison.close(),anonPage.close()]);
  try{if(id)await archive(context,id);}
  catch{failures.push('area_cleanup_failed');}
  finally{
   await Promise.allSettled([logout(context),logout(other)]).then(results=>{
    if(results.some(result=>result.status==='rejected'))failures.push('session_cleanup_failed');
   });
   await sql(`DELETE FROM routing.resource_grants WHERE resource_id='${road}' AND issuer='${authority}'; UPDATE routing.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject='${actorA}'; UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');`);
   await other.close();
   await anonContext.close();
   await info.attach('view-link-privacy-observations',{
    body:Buffer.from(JSON.stringify({scenario:'P12-T004',stage,steps,failures,optionalResponses})),
    contentType:'application/json',
   });
  }
 }
 if(firstFailure)throw firstFailure;
 expect(failures).toEqual([]);
});
