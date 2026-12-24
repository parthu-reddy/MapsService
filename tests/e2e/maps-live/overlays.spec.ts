import {test,expect,type Page,type BrowserContext} from '@playwright/test';
import {readFile,stat,appendFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {PNG} from 'pngjs';
import {root,origin,phone,authority,uuid,sql,fixtureOwner,signIn,session,logout,loopbackReview,bodyOf,jsonOf,panIntoView,panClientIntoView,openAreaStudio,openPINFromMap,keptPIN} from './fixtures';
import {MAP_ONLY,chooseStyle,openLevel} from '../shell';
import {LABEL} from '../../../apps/web/src/shell/copy';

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
async function pink(page:Page){const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}));let count=0;for(let i=0;i<p.data.length;i+=4)if(p.data[i]>145&&p.data[i]<215&&p.data[i+1]<75&&p.data[i+2]>65&&p.data[i+2]<150)count++;return count;}
async function mapReady(page:Page,theme='Streets'){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(theme+' map ready.',{timeout:25000});}
async function overlay(context:BrowserContext){
 const response=await context.request.get(origin+'/api/v1/areas/overlay/0/0/0');expect(response.status()).toBe(200);
 expect(response.headers()['cache-control']).toBe('private, no-store');const vary=response.headers().vary?.split(',').map(s=>s.trim().toLowerCase());expect(vary).toEqual(expect.arrayContaining(['cookie','authorization']));
 const body=await response.json();expect(body.type).toBe('FeatureCollection');return body;
}
async function inspectListeners(page:Page){
 const cdp=await page.context().newCDPSession(page),scripts=new Map<string,string>(),owned:Record<string,number>={},all:Record<string,number>={},other:Record<string,number>={};
 cdp.on('Debugger.scriptParsed',entry=>scripts.set(entry.scriptId,entry.url));
 try{await cdp.send('Debugger.enable');for(const [name,expression] of Object.entries({window:'window',document:'document',canvas:"document.querySelector('.map-canvas canvas')",container:"document.querySelector('.map-canvas')"})){
  const object=await cdp.send('Runtime.evaluate',{expression,returnByValue:false});expect(object.result.objectId,'Actual map DOM object must exist').toBeTruthy();
  const observed=await cdp.send('DOMDebugger.getEventListeners',{objectId:object.result.objectId!});all[name]=observed.listeners.length;owned[name]=0;
  for(const listener of observed.listeners){const url=scripts.get(listener.scriptId)??'';if(url.startsWith(origin+'/assets/'))owned[name]++;else{const source=url===''?'anonymous':url.includes('playwright')?'browser-tool':'other';other[name+':'+source]=(other[name+':'+source]??0)+1;}}
  await cdp.send('Runtime.releaseObject',{objectId:object.result.objectId!});
 }}finally{await cdp.detach();}
 return {owned,all,other};
}
// Net listeners the application registered on the window, document, map container and canvas, counted at the platform calls
// every engine shares. A listener is the application's when the script that added it came from /assets/ on this origin.
async function observeListeners(page:Page){
 await page.addInitScript((assets:string)=>{
  type Row={kind:string;key:string};
  const rows=new Map<EventTarget,Row[]>(),ids=new WeakMap<object,number>();let next=0;
  const add=EventTarget.prototype.addEventListener,remove=EventTarget.prototype.removeEventListener;
  const key=(type:string,listener:object,options:any)=>{let id=ids.get(listener);if(id===undefined){id=++next;ids.set(listener,id);}return type+':'+id+':'+(typeof options==='boolean'?options:!!options?.capture);};
  const drop=(target:EventTarget,name:string)=>{const kept=(rows.get(target)??[]).filter(row=>row.key!==name);if(kept.length)rows.set(target,kept);else rows.delete(target);};
  EventTarget.prototype.addEventListener=function(this:EventTarget,type:string,listener:any,options:any){
   const target=this??window;
   if(listener&&!options?.signal?.aborted&&(target===window||target===document||target instanceof HTMLElement)){
    const name=key(type,listener,options),found=rows.get(target)??[];
    if(!found.some(row=>row.key===name)){
     rows.set(target,[...found,{kind:(new Error().stack??'').includes(assets)?'owned':'other',key:name}]);
     if(options?.once)add.call(target,type,()=>drop(target,name),{once:true,capture:!!options.capture});
     options?.signal?.addEventListener('abort',()=>drop(target,name),{once:true});
    }
   }
   return add.call(target,type,listener,options);
  };
  EventTarget.prototype.removeEventListener=function(this:EventTarget,type:string,listener:any,options:any){
   const target=this??window;if(listener)drop(target,key(type,listener,options));
   return remove.call(target,type,listener,options);
  };
  (window as any).__ownedListeners=()=>Object.fromEntries(Object.entries({window,document,canvas:document.querySelector('.map-canvas canvas'),container:document.querySelector('.map-canvas')}).map(([name,target])=>[name,target?(rows.get(target)??[]).filter(row=>row.kind==='owned').length:-1]));
 },origin+'/assets/');
}
async function topology(page:Page){
 const owned=await page.evaluate(()=>(window as any).__ownedListeners()) as Record<string,number>;
 for(const count of Object.values(owned))expect(count,'Actual map DOM object must exist').toBeGreaterThanOrEqual(0);
 expect(owned.window,'Owned application window listener inventory must be nonempty').toBeGreaterThan(0);expect(owned.canvas).toBeGreaterThan(0);
 // Chromium can also list the listeners themselves. It must agree, which checks the count the other engines rely on.
 if(page.context().browser()!.browserType().name()!=='chromium')return {owned,all:{},other:{}};
 const inspected=await inspectListeners(page);expect(inspected.owned,'Inspector and platform-call listener inventories must agree').toEqual(owned);
 return inspected;
}
async function independent(context:BrowserContext,expected:string[],oracle:Record<string,string[]>){
 const page=await context.newPage();
 try{
  await page.goto(origin+'/owned-overlay-client/index.html');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
  await expect(page.getByLabel('Private overlay state',{exact:true})).toHaveText(JSON.stringify(expected));
  await expect.poll(async()=>JSON.parse(await page.getByLabel('Rendered private feature IDs',{exact:true}).innerText())).toEqual(expected);
  await panClientIntoView(page,oracle);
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

async function observeFilteredTiles(owner:BrowserContext, outsider:BrowserContext, tileURL:string, xyz:string, oracle:Record<string,string[]>){
 const path=new URL(tileURL).pathname.replace('/tiles/','/filtered/');
 const cases=[
  {actor:owner,query:'layers=roads,pois',layers:['pois','roads']},
  {actor:outsider,query:'layers=pois&layers=roads',layers:['pois','roads']},
  {actor:outsider,query:'layers=water',layers:['water']},
 ];
 const observations=await Promise.all(cases.map(async ({actor,query,layers})=>{
  const response=await actor.request.get(origin+path+'?'+query,{headers:{'Accept-Encoding':'identity'}});
  expect(response.status()).toBe(200);
  const headers=response.headers(),body=await response.body(),tile=new VectorTile(new PbfReader(body));
  const decoded=Object.fromEntries(Object.entries(tile.layers).map(([name,layer])=>[
   name,[...new Set(Array.from({length:layer.length},(_,i)=>layer.feature(i).properties.feature_ref))].sort(),
  ]));
  expect(decoded).toEqual(Object.fromEntries(layers.map(layer=>[layer,oracle[layer]])));
  const revision=path.split('/').at(2);
  const key=headers['x-maps-cache-key'];
  expect(key).toBe(revision+':'+xyz+':'+layers.join(','));
  expect(headers.etag).toMatch(/^"[0-9a-f]{64}"$/);
  expect(headers['access-control-allow-origin']).toBe('*');
  expect(headers['access-control-allow-credentials']).toBeUndefined();
  expect(headers.vary?.toLowerCase().split(/,\s*/)).toContain('accept-encoding');
  return {query,key,etag:headers.etag,vary:headers.vary,sha256:sha(body),decoded};
 }));
 const [first,equivalent,different]=observations;
 expect(equivalent).toMatchObject({key:first.key,etag:first.etag,sha256:first.sha256,decoded:first.decoded});
 expect(different.key).not.toBe(first.key);
 expect(different.etag).not.toBe(first.etag);
 expect(different.sha256).not.toBe(first.sha256);
 const conditional=await outsider.request.get(origin+path+'?'+equivalent.query,{headers:{'Accept-Encoding':'identity','If-None-Match':first.etag}});
 expect(conditional.status()).toBe(304);
 return {path,observations,conditional:conditional.status()};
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
 const other=await browser.newContext({ignoreHTTPSErrors:loopbackReview,viewport:{width:1280,height:1000}});
 const comparison=await other.newPage();
 const steps:unknown[]=[];
 const failures:string[]=[];
 const failedResponses:{actor:string;stage:string;operation:string;status:number;at:string;request_id?:string}[]=[];
 const optionalResponses:{actor:string;stage:string;status:number}[]=[];
 let firstFailure:unknown;
 let id:string|undefined, stage='sign-in';
 const ownAreas=page.getByRole('switch',{name:/My areas/});
 const otherAreas=comparison.getByRole('switch',{name:/My areas/});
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
   const id=response.headers()['x-request-id'];
   failedResponses.push({actor,stage,operation,status:response.status(),at:new Date().toISOString(),
    request_id:/^[a-f0-9-]{32,36}$/.test(id??'')?id:undefined});
   failures.push([actor,stage,operation,response.status()].join(':'));
  });
 }
 async function visible(){
  await openLevel(page,'home');await page.getByRole('button',{name:'In this view',exact:true}).click();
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
  const requested=page.waitForResponse(response=>response.status()===200&&new URL(response.url()).pathname.endsWith('/tiles/'+xyz+'.mvt'),{timeout:30000});
  const requestedStyle=page.waitForResponse(response=>response.status()===200&&new URL(response.url()).pathname.endsWith('/styles/streets.json'),{timeout:30000});
  const [tileResponse,style]=await Promise.all([requested,requestedStyle,page.goto(origin+'/'),mapReady(page)]);
  const raw=await bodyOf(page,tileResponse);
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
   style:{path:new URL(style.url()).pathname,sha256:sha(await bodyOf(page,style))},expected,observed:decoded});

  await signIn(page);
  const actorA=(await session(context)).subject;
  await comparison.goto(origin+'/');
  await mapReady(comparison);
  await signIn(comparison,second);
  const actorB=(await session(other)).subject;
  expect(actorA).toMatch(uuid);expect(actorB).toMatch(uuid);expect(actorA).not.toBe(actorB);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);
  stage='private_fixture';
  await openAreaStudio(page);
  await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:fixture.area_name,geometry:fixture.geometry,attributes:{}}}));
  await page.getByRole('button',{name:'Preview import',exact:true}).click();
  await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
  const saved=page.waitForResponse(response=>response.request().method()==='POST'&&new URL(response.url()).pathname==='/api/v1/areas');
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
  await openLevel(page,'layers');await ownAreas.check();
  await openLevel(comparison,'layers');await otherAreas.check();
  await expect(choice(page,id)).toBeVisible();
  await expect(comparison.getByRole('status',{name:'Private areas status'})).toHaveText('No permitted private areas in this view.');
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);

  stage='public_filters';
  await panIntoView(page,visible,state);
  await expect.poll(visible).toEqual(expect.arrayContaining([primary,cafe,state]));
  const baseline=await visible();
  // The map fills the window, so it also shows the bench east of the pinned tile. Every oracle place goes, except one
  // that another layer still draws.
  const references=basemap.z14_references as Record<string,string[]>;
  const others=new Set(Object.entries(references).flatMap(([layer,ids])=>layer==='pois'?[]:ids));
  const onlyPOIs=references.pois.filter(feature=>!others.has(feature));
  const filters=[
   {name:'POI',control:page.getByLabel('Places of interest',{exact:true}),removed:onlyPOIs},
   {name:'highway class',control:page.getByLabel('primary',{exact:true}),removed:[primary]},
   {name:'roads',control:page.getByLabel('Roads',{exact:true}),removed:expected.roads},
  ];
  await openLevel(page,'layers');await page.getByText('Highway classes',{exact:true}).click();
  for(const filter of filters){
   await openLevel(page,'layers');await filter.control.uncheck();
   const expectedIDs=baseline.filter(feature=>!filter.removed.includes(feature));
   await expect.poll(visible).toEqual(expectedIDs);
   steps.push({filter:filter.name,expected:expectedIDs,observed:await visible(),private:await privateAccess()});
   await openLevel(page,'layers');await filter.control.check();
   await expect.poll(visible).toEqual(baseline);
  }
  const stateSelect=page.getByLabel('State',{exact:true});
  await openLevel(page,'layers');await stateSelect.selectOption('hidden');
  const withoutState=baseline.filter(feature=>feature!==state);
  await expect.poll(visible).toEqual(withoutState);
  steps.push({filter:'state hidden',expected:withoutState,observed:await visible(),private:await privateAccess()});
  await openLevel(page,'layers');await stateSelect.selectOption(state);
  await expect.poll(visible).toEqual(baseline);
  await page.getByRole('button',{name:'Inspect '+state,exact:true}).click();
  const inspector=page.getByRole('region',{name:'Feature inspector'});
  await inspector.getByText(LABEL.aboutThisData,{exact:true}).click();
  await expect(inspector.getByText(state,{exact:true}).last()).toBeVisible();
  steps.push({filter:'state selected',expected:state,observed:await stateSelect.inputValue()});

  stage='private_filter';
  await openLevel(page,'layers');await ownAreas.uncheck();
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

  stage='private_cors';
  const hostileOrigin='https://untrusted.example.test';
  const overlayURL=origin+'/api/v1/areas/overlay/0/0/0';
  const preflight=await context.request.fetch(overlayURL,{method:'OPTIONS',headers:{Origin:hostileOrigin,'Access-Control-Request-Method':'GET'}});
  const hostile=await context.request.get(overlayURL,{headers:{Origin:hostileOrigin}});
  const trusted=await context.request.get(overlayURL,{headers:{Origin:origin}});
  const sharedPublic=await other.request.get(tileResponse.url(),{headers:{Origin:hostileOrigin}});
  const publicTile=await other.request.get(tileResponse.url());
  const refusedPublicAPI=await other.request.get(origin+'/api/v1/capabilities',{headers:{Origin:hostileOrigin}});
  expect(preflight.status()).toBe(405);
  expect(hostile.status()).toBe(403);
  for(const response of [preflight,hostile]){
   expect(response.headers()['access-control-allow-origin']).toBeUndefined();
   expect(response.headers()['access-control-allow-credentials']).toBeUndefined();
  }
  expect(await hostile.text()).toBe('');
  expect(trusted.status()).toBe(200);
  expect(trusted.headers()['cache-control']).toBe('private, no-store');
  expect((await trusted.json()).features.map((feature:{id:string})=>feature.id)).toEqual([id]);
  // The gateway shares map data (tiles, styles, glyphs) with any origin, never with credentials, so an independent client
  // elsewhere can draw it (ApiGateway MapsCorsFilter). Every other public address still refuses a foreign origin.
  expect(sharedPublic.status()).toBe(200);
  expect(sharedPublic.headers()['access-control-allow-origin']).toBe('*');
  expect(sharedPublic.headers()['access-control-allow-credentials']).toBeUndefined();
  expect(refusedPublicAPI.status()).toBe(403);
  expect(refusedPublicAPI.headers()['access-control-allow-origin']).toBeUndefined();
  expect(publicTile.status()).toBe(200);
  expect(publicTile.headers()['access-control-allow-origin']).toBe('*');
  expect(publicTile.headers()['access-control-allow-credentials']).toBeUndefined();
  expect(sha(await publicTile.body())).toBe(sha(raw));
  steps.push({stage:'private_cors',preflight:preflight.status(),hostile:hostile.status(),trusted:trusted.status(),
   foreign_public:sharedPublic.status(),public_tile:publicTile.status(),
   public_cors:publicTile.headers()['access-control-allow-origin'],private:await privateAccess()});

  stage='independent_client';
  const publicOracle={roads:[primary],pois:[cafe],boundaries:[state]};
  steps.push({stage,owner:await independent(context,[id],publicOracle),ungranted:await independent(other,[],publicOracle)});
  if(process.env.MAPS_REVIEW_FILTER_IDENTITY==='1'){
   stage='filtered_tile_identity';
   const result=await observeFilteredTiles(context,other,tileResponse.url(),xyz,expected);
   const rendered=steps.find(row=>typeof row==='object'&&row!==null&&'stage' in row&&row.stage==='independent_client');
   await info.attach('p06-t020-filter-cache-report',{body:Buffer.from(JSON.stringify({archive:await archiveIdentity(),xyz,oracle:expected,rendered,...result},null,2)),contentType:'application/json'});
   stage='export_job_ingress';
   const jobsURL=origin+'/api/v1/resource-jobs';
   expect((await page.request.get(jobsURL,{headers:{Origin:origin}})).status()).toBe(200);
   const me=await session(context);
   const queued=await context.request.post(origin+'/api/v1/resources/'+id+'/export-jobs',{headers:{Origin:origin,'X-CSRF-Token':me.csrf}});
   expect(queued.status()).toBe(202);
   const job=await queued.json();
   expect(job.id).toMatch(uuid);
   const ownerJobs=await context.request.get(jobsURL);
   const outsiderJobs=await other.request.get(jobsURL);
   for(const response of [ownerJobs,outsiderJobs]){
    expect(response.status()).toBe(200);
    expect(response.headers()['cache-control']).toBe('private, no-store');
   }
   expect(await ownerJobs.json()).toContainEqual({id:job.id,resource_id:id,state:'queued'});
   expect(await outsiderJobs.json()).toEqual([]);
   await info.attach('resource-job-list-ingress',{body:Buffer.from(JSON.stringify({queue:queued.status(),owner:ownerJobs.status(),outsider:outsiderJobs.status(),owned_job_visible:true,unrelated_actor_empty:true})),contentType:'application/json'});
  }

  stage='postal_filter';
  const postal=page.getByRole('region',{name:'Postal explorer',exact:true});
  for(const pin of expectedPINs){
    const geometry=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/'+pin+'/geometry'));
   const adjacency=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/'+pin+'/neighbors'));
   const [geometryRequest,adjacencyRequest]=await Promise.all([
    geometry,adjacency,openPINFromMap(page,pin),
   ]);
   expect(geometryRequest.status()).toBe(200);
   expect(adjacencyRequest.status()).toBe(200);
   // Chromium can discard the inspector bodies. Check the browser requests
   // above and read the exact same URLs from the live backend.
   const [result,adjacencyResponse]=await Promise.all([
    context.request.get(geometryRequest.url()),context.request.get(adjacencyRequest.url()),
   ]);
   expect(result.status()).toBe(200);
   expect(adjacencyResponse.status()).toBe(200);
   const body=await result.json();
   expect(body.properties.postal_code).toBe(pin);
   const selected=postal.getByRole('heading',{name:'PIN '+pin,exact:true});
   await expect(selected).toBeVisible();
   const neighbour=expectedPINs.find(code=>code!==pin)!;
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
   await info.attach('filter-content-observations',{body:Buffer.from(JSON.stringify({scenario:'P06-T018',stage,steps,failures,failedResponses,optionalResponses})),contentType:'application/json'});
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
 const topologySamples:Awaited<ReturnType<typeof topology>>[]=[];const consoleFailures:{source:string;status:number|null}[]=[];const watch=(p:Page)=>{p.on('response',r=>{const pathname=new URL(r.url()).pathname;if(r.status()>=400)httpFailures.push({operation:pathname.startsWith('/api/v1/maps-session/')?'session':pathname.includes('/areas/overlay/')?'overlay':pathname.startsWith('/api/v1/areas')?'area':pathname.includes('/postal-codes/')?'postal':'other',status:r.status()});});p.on('pageerror',()=>diagnostics.page_errors++);p.on('console',event=>{if(event.type()==='error'){const url=event.location().url,source=url.endsWith('/favicon.ico')?'favicon':url===origin+'/api/v1/release/bootstrap'?'release_bootstrap':url.includes('/assets/')?'app_asset':url.startsWith(origin)?'same_origin':'other',status=Number(event.text().match(/status of ([0-9]{3})/)?.[1])||null;consoleFailures.push({source,status});if(!(['favicon','release_bootstrap'].includes(source)&&status===404))diagnostics.console_errors++;}});};watch(page);
 try{
  await page.goto(origin+'/');await mapReady(page);await signIn(page);actorA=(await session(context)).subject;expect(actorA).toMatch(uuid);
  b=await browser.newContext({ignoreHTTPSErrors:loopbackReview,acceptDownloads:true,viewport:{width:1280,height:1000}});pageB=await b.newPage();await observeListeners(pageB);b.setDefaultTimeout(6000);b.setDefaultNavigationTimeout(15000);watch(pageB);
  await pageB.goto(origin+'/');await mapReady(pageB);await signIn(pageB,second);actorB=(await session(b)).subject;expect(actorB).toMatch(uuid);expect(actorA).not.toBe(actorB);
  // Operator-owned grant/approval setup is separate from both rendered sign-ins.
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role,approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);
  await progress('create');await page.bringToFront();await openAreaStudio(page);await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:fixture.area_name,geometry:fixture.geometry,attributes:{canary:'owned-A-only'}}}));
  await page.getByRole('button',{name:'Preview import',exact:true}).click();await page.getByRole('button',{name:'Use imported draft',exact:true}).click();await page.getByRole('button',{name:'Save area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');id=await page.getByLabel('Saved area',{exact:true}).inputValue();expect(id).toMatch(uuid);
  const created=await context.request.get(origin+'/api/v1/areas/'+id);expect(created.status()).toBe(200);expect((await created.json()).id).toBe(id);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();await openLevel(page,'layers');await page.getByRole('switch',{name:/My areas/}).check();await expect(choice(page,id)).toContainText('revision 1');await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  for(let i=0;i<3;i++){
   const owner=await overlay(context);expect(owner.features.map((f:{id:string})=>f.id)).toEqual([id]);
   const other=await overlay(b);expect(other.features.map((f:{id:string})=>f.id),'P06-T027: ungranted B sees no A private canary at same XYZ').toEqual([]);
  }
  for(const query of ['?role=ADMIN','?actor='+actorA,'?filter=private&role=editor'])expect((await b.request.get(origin+'/api/v1/areas/overlay/0/0/0'+query)).status(),'Role/filter query shortcuts must be refused').toBe(400);
  const spoof=await b.request.get(origin+'/api/v1/areas/overlay/0/0/0',{headers:{'X-User-Id':actorA,'X-User-Roles':'ADMIN'}});expect(spoof.status()).toBe(200);expect((await spoof.json()).features).toEqual([]);
  await progress('independent-isolation');const clientA=await independent(context,[id],fixture.public_feature_ids),clientB=await independent(b,[],fixture.public_feature_ids);
  completed['P06-T027']={status:'passed',same_xyz:'0/0/0',alternations:3,private_cache:'private, no-store',vary:['Cookie','Authorization'],role_query_and_headers_refused:true,clientA,clientB};

  await progress('committed-refresh');await page.bringToFront();await openLevel(page,'layers');await page.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect(choice(page,id)).toContainText('revision 1');await choice(page,id).click();
  await openAreaStudio(page);await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Loaded saved revision 1');await page.getByLabel('Area ring',{exact:true}).selectOption({label:'Part 1 · outer 0'});
  await page.getByLabel('Area longitude',{exact:true}).fill(String(fixture.edited_first_longitude));await page.getByRole('button',{name:'Apply area coordinate',exact:true}).click();
  const refreshed=page.waitForResponse(async response=>new URL(response.url()).pathname.includes('/areas/overlay/')&&response.status()===200&&(await jsonOf(page,response)).features.some((f:{id:string;properties:{revision:number}})=>f.id===id&&f.properties.revision===2));
  await page.getByRole('button',{name:'Save area',exact:true}).click();await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 2');const updated=await jsonOf(page,await refreshed);
  const changed=updated.features.find((f:{id:string})=>f.id===id);expect(changed.geometry.coordinates.flat(Infinity)).toContain(fixture.edited_first_longitude);
  const committed=await context.request.get(origin+'/api/v1/areas/'+id);expect(committed.status()).toBe(200);const saved=await committed.json();expect(saved.revision).toBe(2);expect(JSON.parse(saved.document_json).geometry.coordinates.flat(Infinity)).toContain(fixture.edited_first_longitude);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();await openLevel(page,'layers');await expect(choice(page,id),'P06-T028: committed overlay revision refreshes in the live UI').toContainText('revision 2');await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  await page.reload();await mapReady(page);await openLevel(page,'layers');await page.getByRole('switch',{name:/My areas/}).check();await expect(choice(page,id)).toContainText('revision 2');const updatedClient=await independent(context,[id],fixture.public_feature_ids);expect(await archiveIdentity(),'P06-T028: editing must not rebuild or alter the immutable archive').toEqual(before);
  completed['P06-T028']={status:'passed',revision_before:1,revision_after:2,edited_longitude:fixture.edited_first_longitude,canonical_matches:true,overlay_matches:true,archive_unchanged:true,independent:updatedClient};

  await progress('grant-B');await sql(`INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('${id}','${authority}','${actorB}',ARRAY['read']) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions;`);
  await progress('viewer-overlay');await pageB.bringToFront();await openLevel(pageB,'layers');await pageB.getByRole('switch',{name:/My areas/}).check();await expect(choice(pageB,id)).toContainText('revision 2');await choice(pageB,id).click();
  await progress('postal-selection');await openPINFromMap(pageB,fixture.postal_pin);await expect(pageB.getByRole('status',{name:'Postal status',exact:true})).toHaveText('Postal boundary and exact neighbours loaded.');
  await progress('style-reconstruction');await openLevel(pageB,'layers');await pageB.getByLabel('Roads',{exact:true}).uncheck();const listeners=await topology(pageB);topologySamples.push(listeners);
  for(const theme of ['Dark','Streets','Dark']){
   await chooseStyle(pageB,theme==='Dark'?'Dark':'Light');await mapReady(pageB,theme);
   await expect(choice(pageB,id)).toHaveAttribute('aria-pressed','true');await expect.poll(()=>pink(pageB!),{message:'P06-T029: style reconstruction restores the current private geometry'}).toBeGreaterThan(10);
   await expect(pageB.getByLabel('Roads',{exact:true})).not.toBeChecked();await keptPIN(pageB,fixture.postal_pin);
   const observed=await topology(pageB);topologySamples.push(observed);expect(observed.owned,'P06-T029: style rebuild must not accumulate owned application DOM listeners').toEqual(listeners.owned);
  }
  await progress('held-revocation');let finish:()=>void=()=>{};done=new Promise<void>(resolve=>finish=resolve);const barrier=new Promise<void>(resolve=>release=resolve);let first=true;
  await pageB.route('**/api/v1/areas/overlay/**',async route=>{if(!first){await route.continue();return;}first=false;
   try{const actual=await route.fetch();expect((await actual.json()).features.some((f:{id:string})=>f.id===id)).toBe(true);held=true;await barrier;if(route.request().failure())return;try{await route.fulfill({response:actual});}catch(error){if(!released||!String(error).includes('Route is already handled'))throw error;}}
   finally{finish();}
  });registered=true;
  await openLevel(pageB,'layers');await pageB.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect.poll(()=>held).toBe(true);
  await sql(`DELETE FROM spatial.resource_grants WHERE resource_id='${id}' AND issuer='${authority}' AND subject='${actorB}';`);
  await chooseStyle(pageB,'Light');await mapReady(pageB);await chooseStyle(pageB,'Dark');await mapReady(pageB,'Dark');
  released=true;release();await done;await pageB.unroute('**/api/v1/areas/overlay/**');registered=false;
  await expect(choice(pageB,id),'P06-T029: revoked held geometry must never return without a manual refresh').toHaveCount(0);await expect.poll(()=>pink(pageB!),{message:'P06-T029: revoked geometry must clear from actual map pixels'}).toBe(0);
  expect((await overlay(b)).features).toEqual([]);await expect(pageB.getByLabel('Roads',{exact:true})).not.toBeChecked();await keptPIN(pageB,fixture.postal_pin);
  expect((await topology(pageB)).owned).toEqual(listeners.owned);expect(await archiveIdentity()).toEqual(before);expect(diagnostics).toEqual({page_errors:0,console_errors:0});
  completed['P06-T029']={status:'passed',styles:['Dark','Streets','Dark','Streets','Dark'],postal:fixture.postal_pin,filter_roads:false,held_actual_response:true,grant_revoked:true,no_stale_pixels:true,dom_listener_counts:listeners,archive_unchanged:true};
  await info.attach('private-map-pixels',{body:await pageB.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}),contentType:'image/png'});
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
