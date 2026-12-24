import {test,expect,type Page,type BrowserContext} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {PNG} from 'pngjs';
import {root,origin,phone,authority,uuid,sql,fixtureOwner,signIn,session,logout,loopbackReview,nationalRelease,reloadWithRelease,productPath,clipboardPad,bodyOf,jsonOf,panIntoView,panClientIntoView,openAreaStudio,openRoadSelector,calculateRoute,saveRoute,openPINFromMap,keptPIN,backTo} from './fixtures';
import {MAP_ONLY,openLevel,searchFor} from '../shell';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';

const sha=(v:Buffer|string)=>createHash('sha256').update(v).digest('hex');
const list=(page:Page)=>page.getByRole('list',{name:'Private areas',exact:true});
const choice=(page:Page,id:string)=>list(page).locator('[data-area-id="'+id+'"]');
async function pink(page:Page){const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}));let count=0;for(let i=0;i<p.data.length;i+=4)if(p.data[i]>145&&p.data[i]<215&&p.data[i+1]<75&&p.data[i+2]>65&&p.data[i+2]<150)count++;return count;}
async function mapReady(page:Page,theme='Streets'){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(theme+' map ready.',{timeout:25000});}
async function overlay(context:BrowserContext){
 const response=await context.request.get(origin+'/api/v1/areas/overlay/0/0/0');expect(response.status()).toBe(200);
 expect(response.headers()['cache-control']).toBe('private, no-store');const vary=response.headers().vary?.split(',').map(s=>s.trim().toLowerCase());expect(vary).toEqual(expect.arrayContaining(['cookie','authorization']));
 const body=await response.json();expect(body.type).toBe('FeatureCollection');return body;
}
async function archive(context:BrowserContext,id:string){
 const current=await context.request.get(origin+'/api/v1/areas/'+id);if(current.status()!==200)throw Error('Owned area cleanup read refused with status '+current.status());const value=await current.json();if(value.lifecycle==='archived')return;
 const me=await session(context);const response=await context.request.post(origin+'/api/v1/areas/'+id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':me.csrf,'If-Match':value.etag,'Idempotency-Key':crypto.randomUUID()}});if(response.status()!==200)throw Error('Owned area cleanup refused with status '+response.status());
}

const secondPhone='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');
const areaPath=(id:string)=>'/api/v1/areas/'+id;

async function addSpatialActors(owner:string,recipient:string,role:'viewer'|'editor'){
 expect(owner).toMatch(uuid);
 expect(recipient).toMatch(uuid);
 expect(owner).not.toBe(recipient);
 await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved)
  VALUES('${authority}','${owner}','editor',true),('${authority}','${recipient}','${role}',true);`);
}

async function deactivateSpatialActors(owner:string,recipient:string){
 await sql(`UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1
  WHERE issuer='${authority}' AND subject IN('${owner}','${recipient}');`);
}

async function cleanupStep(failures:string[],name:string,action:()=>Promise<unknown>){
 try{await action();}catch{failures.push(name);}
}

async function createArea(page:Page,document:unknown){
 await openAreaStudio(page);
 await page.getByText('Import area',{exact:true}).click();
 await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document}));
 await page.getByRole('button',{name:'Preview import',exact:true}).click();
 await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
 const saved=page.waitForResponse(response=>response.request().method()==='POST'&&new URL(response.url()).pathname==='/api/v1/areas',{timeout:25000});
 await page.getByRole('button',{name:'Save area',exact:true}).click();
 const receipt=await saved;
 expect(receipt.status()).toBe(200);
 const created=await receipt.json();
 expect(created.id).toMatch(uuid);
 return String(created.id);
}

async function independent(context:BrowserContext,privateIDs:string[],oracle:Record<string,string[]>){
 const page=await context.newPage();
 try{
  await page.goto(origin+'/owned-overlay-client/index.html');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.');
  const readPrivate=async()=>JSON.parse(await page.getByLabel('Rendered private feature IDs',{exact:true}).innerText());
  await expect.poll(readPrivate).toEqual(privateIDs);
  await panClientIntoView(page,oracle);
  const publicIDs=JSON.parse(await page.locator('#features').textContent()??'{}');
  for(const [layer,ids] of Object.entries(oracle))expect(publicIDs[layer]).toEqual(expect.arrayContaining(ids));
  return {publicIDs,privateIDs:await readPrivate()};
 }finally{await page.close();}
}

test('original P12-T003 layer state and public filters survive complete workflows with real identities and edit return',async({page,context,browser},info)=>{
 test.setTimeout(240000);
 page.setDefaultTimeout(25000);
 await fixtureOwner();
 const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/private-overlay-procedures.json'),'utf8'));
 const basemap=JSON.parse(await readFile(path.join(root,'tests/fixtures/basemap/oracle.json'),'utf8'));
 const state='osm:way:501', primary='osm:way:1', cafe='osm:node:2';
 const other=await browser.newContext({ignoreHTTPSErrors:loopbackReview,viewport:{width:1280,height:1000}});
 const comparison=await other.newPage();
 comparison.setDefaultTimeout(25000);
 const steps:unknown[]=[];
 const failures:string[]=[];
 const optionalResponses:{actor:string;stage:string;status:number}[]=[];
 let firstFailure:unknown;
 let id:string|undefined, stage='sign-in', actorA='', actorB='', spatialActors=false;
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
   failures.push([actor,stage,operation,response.status()].join(':'));
  });
 }

 async function visible(){
  await openLevel(page,'home');await page.getByRole('button',{name:'In this view',exact:true}).click();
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
  const raw=await bodyOf(page,tileResponse);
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
   style:{path:new URL(style.url()).pathname,sha256:sha(await bodyOf(page,style))},expected,observed:decoded});

  // 2. Real local identities
  await signIn(page);
  actorA=(await session(context)).subject;
  await comparison.goto(origin+'/');
  await mapReady(comparison);
  await signIn(comparison,secondPhone);
  actorB=(await session(other)).subject;
  await addSpatialActors(actorA,actorB,'viewer');
  spatialActors=true;

  // 3. Create synthetic private area
  stage='private_fixture';
  id=await createArea(page,{name:fixture.area_name,geometry:fixture.geometry,attributes:{canary:'workflow-canary-003'}});
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  await expect(page.getByLabel('Saved area',{exact:true})).toHaveValue(id);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await mapReady(page);

  // Baseline private check
  await openLevel(page,'layers');await ownAreas.check();
  await openLevel(comparison,'layers');await otherAreas.check();
  await expect(choice(page,id)).toBeVisible();
  await expect(comparison.getByRole('status',{name:'Private areas status'})).toHaveText('No permitted private areas in this view.');
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  expect(await pink(comparison)).toBe(0);

  await panIntoView(page,visible,state);
  const baseline=await visible();
  expect(baseline).toEqual(expect.arrayContaining([primary,cafe,state]));

  const stateSelect=page.getByLabel('State',{exact:true});
  const highwayDetails=page.getByText('Highway classes',{exact:true});
  const highwayPrimary=page.getByLabel('primary',{exact:true});
  const poiCheckbox=page.getByLabel('Places of interest',{exact:true});
  const roadsCheckbox=page.getByLabel('Roads',{exact:true});
  const postal=page.getByRole('region',{name:'Postal explorer',exact:true});

  // Filter Sequence 1: POI uncheck -> highway primary uncheck -> State hidden -> presentation toggle of My areas -> POI recheck (assert highway & state still excluded) -> restore
  stage='filter_sequence_1';
  await openLevel(page,'layers');await poiCheckbox.uncheck();
  // The map fills the window, so it also shows the bench east of the pinned tile. Every oracle place goes, except one
  // that another layer still draws.
  const references=basemap.z14_references as Record<string,string[]>;
  const others=new Set(Object.entries(references).flatMap(([layer,ids])=>layer==='pois'?[]:ids));
  const onlyPOIs=references.pois.filter(feature=>!others.has(feature));
  const withoutPOI=baseline.filter(f=>!onlyPOIs.includes(f));
  await expect.poll(visible).toEqual(withoutPOI);

  await openLevel(page,'layers');await highwayDetails.click();
  await openLevel(page,'layers');await highwayPrimary.uncheck();
  const withoutPOIAndPrimary=withoutPOI.filter(f=>f!==primary);
  await expect.poll(visible).toEqual(withoutPOIAndPrimary);

  await openLevel(page,'layers');await stateSelect.selectOption('hidden');
  const withoutPOIPrimaryState=withoutPOIAndPrimary.filter(f=>f!==state);
  await expect.poll(visible).toEqual(withoutPOIPrimaryState);

  // Presentation filtering never substitutes for private-resource authorization:
  await openLevel(page,'layers');await ownAreas.uncheck();
  await expect.poll(()=>pink(page)).toBe(0);
  const accessWhileHidden=await privateAccess();
  expect(accessWhileHidden.owner).toEqual([id]);
  expect(accessWhileHidden.ungranted).toEqual([]);

  // Check interaction: Re-checking POI must NOT reset highway or state filters!
  await openLevel(page,'layers');await poiCheckbox.check();
  const poiRestoredHighwayStateStillExcluded=baseline.filter(f=>f!==primary&&f!==state);
  await expect.poll(visible).toEqual(poiRestoredHighwayStateStillExcluded);
  expect(await highwayPrimary.isChecked()).toBe(false);
  expect(await stateSelect.inputValue()).toBe('hidden');

  // Restore ownAreas, State, highway primary
  await openLevel(page,'layers');await ownAreas.check();
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  await openLevel(page,'layers');await stateSelect.selectOption(state);
  await expect.poll(visible).toEqual(baseline.filter(f=>f!==primary));
  await openLevel(page,'layers');await highwayPrimary.check();
  await expect.poll(visible).toEqual(baseline);
  steps.push({sequence:'sequence_1',observed:await visible(),private:await privateAccess()});

  // Filter Sequence 2: Roads uncheck -> State hidden -> POI uncheck -> POI recheck -> State select specific -> roads recheck
  stage='filter_sequence_2';
  await openLevel(page,'layers');await roadsCheckbox.uncheck();
  const withoutRoads=baseline.filter(f=>!expected.roads.includes(f));
  await expect.poll(visible).toEqual(withoutRoads);
  expect(await visible()).toEqual(expect.arrayContaining([cafe,state]));

  await openLevel(page,'layers');await stateSelect.selectOption('hidden');
  const withoutRoadsAndState=withoutRoads.filter(f=>f!==state);
  await expect.poll(visible).toEqual(withoutRoadsAndState);
  expect(await roadsCheckbox.isChecked()).toBe(false);

  await openLevel(page,'layers');await poiCheckbox.uncheck();
  const withoutRoadsStatePOI=withoutRoadsAndState.filter(f=>!onlyPOIs.includes(f));
  await expect.poll(visible).toEqual(withoutRoadsStatePOI);

  // Re-check POI: verify roads still unchecked and state still hidden (no unwanted reset)
  await openLevel(page,'layers');await poiCheckbox.check();
  expect(await roadsCheckbox.isChecked()).toBe(false);
  expect(await stateSelect.inputValue()).toBe('hidden');
  await expect.poll(visible).toEqual(withoutRoadsAndState);

  // Re-select specific state: verify roads still unchecked and POI still checked (no unwanted reset)
  await openLevel(page,'layers');await stateSelect.selectOption(state);
  expect(await stateSelect.inputValue()).toBe(state);
  expect(await roadsCheckbox.isChecked()).toBe(false);
  expect(await poiCheckbox.isChecked()).toBe(true);
  await expect.poll(visible).toEqual(withoutRoads);

  // Re-check roads: verify back to full baseline
  await openLevel(page,'layers');await roadsCheckbox.check();
  await expect.poll(visible).toEqual(baseline);
  expect(await stateSelect.inputValue()).toBe(state);
  steps.push({sequence:'sequence_2',observed:await visible(),private:await privateAccess()});

  // 3. Selection Variant 1: POI selection across edit mode (Area Studio) enter and return
  stage='poi_edit_return';
  await openLevel(page,'layers');await highwayPrimary.uncheck();
  const poiExpected=baseline.filter(ref=>ref!==primary);
  await expect.poll(visible).toEqual(poiExpected);
  await page.getByRole('button',{name:'Inspect '+cafe,exact:true}).click();
  const inspector=page.getByLabel('Feature inspector');
  await inspector.getByText(LABEL.aboutThisData,{exact:true}).click();
  await expect(inspector.getByText(cafe,{exact:true}).last()).toBeVisible();
  const poiHeading=await inspector.locator(':scope > h3').textContent();

  // Enter edit mode
  await openAreaStudio(page);
  const areaDialog=page.getByRole('dialog',{name:'Area studio'});
  await expect(areaDialog).toBeVisible();
  await expect(areaDialog.getByRole('status',{name:'Persistence status'})).toBeVisible();

  // Return to map from edit mode
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await expect(areaDialog).not.toBeVisible();
  await mapReady(page);

  // Assertions after returning from edit mode:
  // - Selected feature persists in feature inspector
  await backTo(page,LABEL.placeDetails);
  await expect(inspector.getByText(cafe,{exact:true}).last()).toBeVisible();
  expect(await inspector.locator(':scope > h3').textContent()).toBe(poiHeading);
  // - UI filter state preserved
  expect(await poiCheckbox.isChecked()).toBe(true);
  expect(await roadsCheckbox.isChecked()).toBe(true);
  await expect(highwayPrimary).not.toBeChecked();
  await openLevel(page,'layers');await expect(ownAreas).toBeChecked();
  expect(await stateSelect.inputValue()).toBe(state);
  // - Visible features match baseline
  await expect.poll(visible).toEqual(poiExpected);
  // - Private access verified
  const accessAfterPOIEdit=await privateAccess();
  expect(accessAfterPOIEdit.owner).toEqual([id]);
  expect(accessAfterPOIEdit.ungranted).toEqual([]);
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  expect(await pink(comparison)).toBe(0);
  steps.push({selection:'poi',feature:cafe,state:await stateSelect.inputValue(),primary_visible:await highwayPrimary.isChecked(),expected:poiExpected,post_edit_visible:await visible(),private:accessAfterPOIEdit});

  // 4. Selection Variant 2: PIN selection across edit mode enter and return
  stage='pin_edit_return';
  const pinGeom2=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/123456/geometry'),{timeout:25000});
  await openPINFromMap(page,'123456');
  const geomResp2=await pinGeom2;
  expect(geomResp2.status()).toBe(200);
  const postalFeature=await jsonOf(page,geomResp2);
  expect(postalFeature.properties.postal_code).toBe('123456');
  await expect(postal.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
  await expect(postal.getByRole('button',{name:'Select PIN 234567',exact:true})).toBeVisible();

  // Capture visible IDs with PIN 123456 selected before entering edit mode
  // The PIN moved the map and a filter redraws it: read it once drawn, then expect exactly the filtered road to join.
  await mapReady(page);
  await expect.poll(visible).toContain(state);
  const pinVisible=await visible();
  await openLevel(page,'layers');await highwayPrimary.check();
  const pinBaseline=[...pinVisible,primary].sort();
  await expect.poll(visible).toEqual(pinBaseline);
  await openLevel(page,'layers');await roadsCheckbox.uncheck();
  const pinExpected=pinBaseline.filter(ref=>!expected.roads.includes(ref));
  await expect.poll(visible).toEqual(pinExpected);

  // Enter edit mode
  await openAreaStudio(page);
  await expect(areaDialog).toBeVisible();

  // Return to map
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await expect(areaDialog).not.toBeVisible();
  await mapReady(page);

  // Assertions after returning:
  // - Selected PIN and neighbour remain displayed
  await keptPIN(page,'123456','234567');
  // - Filter values and administrative state preserved
  expect(await stateSelect.inputValue()).toBe(state);
  await expect(roadsCheckbox).not.toBeChecked();
  await openLevel(page,'layers');await expect(ownAreas).toBeChecked();
  expect(await poiCheckbox.isChecked()).toBe(true);
  // - Unrelated public features and visible IDs preserved
  await expect.poll(visible).toEqual(pinExpected);
  expect(await visible()).toEqual(expect.arrayContaining([state]));
  // - Private access verified
  const accessAfterPINEdit=await privateAccess();
  expect(accessAfterPINEdit.owner).toEqual([id]);
  expect(accessAfterPINEdit.ungranted).toEqual([]);
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  expect(await pink(comparison)).toBe(0);
  steps.push({selection:'pin',code:postalFeature.properties.postal_code,state:await stateSelect.inputValue(),roads_visible:await roadsCheckbox.isChecked(),expected:pinExpected,post_edit_visible:await visible(),private:accessAfterPINEdit});

  // 5. Verify independent client projections as in P06-T018
  stage='independent_client';
  const publicOracle={roads:[primary],pois:[cafe],boundaries:[state]};
  steps.push({stage,owner:await independent(context,[id],publicOracle),ungranted:await independent(other,[],publicOracle)});

  expect(failures).toEqual([]);
  stage='complete';
 }catch(error){firstFailure=error;}
 finally{
  await cleanupStep(failures,'owner_page_cleanup_failed',()=>page.close());
  await cleanupStep(failures,'recipient_page_cleanup_failed',()=>comparison.close());
  if(id)await cleanupStep(failures,'area_cleanup_failed',()=>archive(context,id!));
  await cleanupStep(failures,'owner_session_cleanup_failed',()=>logout(context));
  await cleanupStep(failures,'recipient_session_cleanup_failed',()=>logout(other));
  if(spatialActors)await cleanupStep(failures,'spatial_authority_cleanup_failed',()=>deactivateSpatialActors(actorA,actorB));
  await cleanupStep(failures,'recipient_context_cleanup_failed',()=>other.close());
  await info.attach('workflow-filter-state-observations',{
   body:Buffer.from(JSON.stringify({scenario:'P12-T003',stage,steps,failures,optionalResponses})),
   contentType:'application/json',
  });
 }
 if(firstFailure)throw firstFailure;
 expect(failures).toEqual([]);
});

const baseFields=['lon','lat','z','bearing','pitch','style','roads','pois','highways'];
const cameraFields=['lon','lat','z','bearing','pitch','style'];
const publicView=(page:Page)=>page.getByLabel('Map view',{exact:true});
const shareButton=(page:Page)=>page.getByRole('button',{name:'Share',exact:true});
const linkField=(page:Page)=>page.getByLabel('Public view link',{exact:true});

test('original P12-T004 copies safe view links and checks current destination authority',async({page,context,browser},info)=>{
 test.setTimeout(220000);
 page.setDefaultTimeout(12000);
 await fixtureOwner();
 const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/private-overlay-procedures.json'),'utf8'));
 const road='71000000-0000-4000-8000-000000000001';
 const other=await browser.newContext({ignoreHTTPSErrors:loopbackReview,viewport:{width:1280,height:1000}});
 const anonymous=await browser.newContext({ignoreHTTPSErrors:loopbackReview,viewport:{width:1280,height:1000}});
 const editorPage=await other.newPage();
 const recipients=[{context:anonymous,role:'anonymous'},{context:other,role:'editor'}] as const;
 const steps:unknown[]=[];
 const failures:string[]=[];
 const canaries=['Owned area link canary','area-note-T004','Owned native link route','route-note-T004','road-note-T004','Meridian Test Cafe',road];
 const geometryPairs:number[][]=[];
 let stage='sign-in',actorA='',actorB='',spatialActors=false,routingActors=false,area='',route='',section='';
 let firstFailure:unknown;
 const positive=new Set<string>();
 const pad=await clipboardPad(context);
 function observe(actor:string,tab:Page){
  tab.on('pageerror',()=>failures.push(actor+':'+stage+':page_error'));
  tab.on('response',response=>{
   const {origin:responseOrigin,pathname}=new URL(response.url());
   if(responseOrigin!==origin||response.status()<500||pathname.startsWith('/terrain/')||pathname.startsWith('/api/v1/terrain/'))return;
   const operation=productPath(response.url()).split('/').slice(3,4).join('')||'map';
   failures.push([actor,stage,operation,response.status()].join(':'));
  });
 }
 observe('owner',page);
 observe('editor',editorPage);
 async function copy():Promise<URL>{
  await pad.arm('maps-p12-copy-sentinel');
  await page.bringToFront();
  // The home level and every place card offer the link; the other levels do not.
  if(!await shareButton(page).isVisible())await openLevel(page,'home');
  await shareButton(page).click();
  const input=linkField(page);
  await expect(input).toBeVisible();
  const displayed=await input.inputValue();
  await input.focus();
  await input.press('ControlOrMeta+A');
  await input.press('ControlOrMeta+C');
  await expect.poll(pad.paste,{message:'Clipboard must contain the generated public link'}).toBe(displayed);
  const copied=await pad.paste();
  expect(copied).toBe(displayed);
  await page.bringToFront();
  return new URL(copied);
 }
 function verifyLink(link:URL,fields:string[]){
  expect(link.origin).toBe(origin);
  expect(link.pathname).toBe('/');
  expect(link.hash).toBe('');
  expect(link.username+link.password).toBe('');
  expect([...link.searchParams.keys()].sort()).toEqual([...baseFields,...fields].sort());
  for(const value of link.searchParams.values()){
   for(const canary of canaries)expect(value.toLowerCase().includes(canary.toLowerCase()),'Private canary in shared URL').toBe(false);
   expect(/(?:eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.|geometry|session_token|search_history)/i.test(value),'Private URL value').toBe(false);
  }
  const camera=[Number(link.searchParams.get('lon')),Number(link.searchParams.get('lat'))];
  for(const pair of geometryPairs)expect(camera).not.toEqual(pair);
 }
 async function openForRecipients(variant:string,link:URL,privatePaths:string[],checkSelection:(page:Page)=>Promise<void>=async()=>{},reloadEditor=false){
  const ownerView=await publicView(page).innerText();
  const outcomes=[];
  for(const target of recipients){
   const tab=await target.context.newPage();
   observe(target.role,tab);
   const deniedStatuses=target.role==='anonymous'?[401]:[403,404];
   try{
    await tab.goto(link.href);
    await mapReady(tab,link.searchParams.get('style')==='dark'?'Dark':'Streets');
    await expect(publicView(tab)).toHaveText(ownerView);
    await checkSelection(tab);
    await expect(tab.getByLabel('Saved route identity',{exact:true})).toHaveCount(0);
    await expect(tab.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);
    expect(await pink(tab)).toBe(0);
    const denials=[];
    for(const endpoint of privatePaths){
     const response=await target.context.request.get(origin+endpoint);
     expect(deniedStatuses).toContain(response.status());
     denials.push({operation:endpoint.split('/').at(3),status:response.status()});
    }
    const reloadDenials=[];
    if(reloadEditor&&target.role==='editor'){
     await tab.reload();
     await mapReady(tab);
     await checkSelection(tab);
     for(const endpoint of privatePaths){
      const response=await target.context.request.get(origin+endpoint);
      expect(deniedStatuses).toContain(response.status());
      reloadDenials.push({operation:endpoint.split('/').at(3),status:response.status()});
     }
    }
    outcomes.push({role:target.role,camera:await publicView(tab).innerText(),denials,reloadDenials});
   }finally{await tab.close();}
  }
  steps.push({variant,clipboard:'verified',publicFields:Object.fromEntries(link.searchParams),outcomes});
 }
 async function ownerCanRead(endpoint:string,canary?:string){
  const response=await context.request.get(origin+endpoint);
  expect(response.status()).toBe(200);
  if(canary)expect(await response.text()).toContain(canary);
  positive.add(endpoint.split('/').at(3)!);
 }
 async function returnFromPrivate(label:string,previous:URL,endpoint:string,fields:string[],checkSelection:(page:Page)=>Promise<void>){
  await expect(page.locator('.workspace').getByRole('status').filter({hasText:COPY.map.privateView})).toBeVisible();
  await expect(linkField(page)).toHaveCount(0);
  // Studio offers no link at all, and leaving it already returns to the public view.
  if(label==='road_metadata')await expect(shareButton(page)).toHaveCount(0);
  else{await openLevel(page,'home');await expect(shareButton(page)).toBeDisabled();}
  await page.getByRole('button',{name:'Return to public map view',exact:true}).click();
  await mapReady(page);
  const restored=await copy();
  verifyLink(restored,fields);
  // The same view: a restored camera is computed again, so its numbers may differ in the last digits (a phone gave 77.59599999999773
  // for 77.596). A billionth of a degree is a tenth of a millimetre on the ground.
  expect(restored.searchParams.get('style')).toBe(previous.searchParams.get('style'));
  for(const key of cameraFields.slice(0,-1)){
   const [now,then]=[restored,previous].map(link=>link.searchParams.get(key));
   expect(now,key).not.toBeNull();expect(then,key).not.toBeNull();
   expect(Math.abs(Number(now)-Number(then)),key).toBeLessThan(1e-9);
  }
  await ownerCanRead(endpoint);
  await openForRecipients(label,restored,[areaPath(area),endpoint],checkSelection,true);
 }
 try{
  await page.goto(origin+'/');
  await mapReady(page);
  await signIn(page);
  actorA=(await session(context)).subject;
  await editorPage.goto(origin+'/');
  await mapReady(editorPage);
  await signIn(editorPage,secondPhone);
  actorB=(await session(other)).subject;
  await addSpatialActors(actorA,actorB,'editor');
  spatialActors=true;
  await editorPage.close();
  await sql(`BEGIN;
   INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','editor',true);
   INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${actorA}',ARRAY['read','edit']);
   COMMIT;`);
  routingActors=true;

  stage='private_area';
  area=await createArea(page,{name:canaries[0],geometry:fixture.geometry,attributes:{note:canaries[1]}});
  canaries.push(area);
  geometryPairs.push(...fixture.geometry.coordinates.flat());
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await mapReady(page);
  const areas=page.getByRole('switch',{name:/My areas/});
  await openLevel(page,'layers');await areas.check();
  await choice(page,area).click();
  await expect(choice(page,area)).toHaveAttribute('aria-pressed','true');
  await expect.poll(()=>pink(page)).toBeGreaterThan(10);
  const selectedAreaLink=await copy();
  verifyLink(selectedAreaLink,[]);
  await ownerCanRead(areaPath(area),canaries[1]);
  await openForRecipients('private_area_selected',selectedAreaLink,[areaPath(area)]);
  await openLevel(page,'layers');await areas.uncheck();
  const baseline=await copy();
  verifyLink(baseline,[]);
  await openForRecipients('public_camera',baseline,[areaPath(area)]);

  stage='public_tile';
  const tileID='osm:way:1';
  await openLevel(page,'home');await page.getByRole('button',{name:'In this view',exact:true}).click();
  await page.getByRole('button',{name:'Inspect '+tileID,exact:true}).click();
  const tileLink=await copy();
  verifyLink(tileLink,['tile','tile_release']);
  expect(tileLink.searchParams.get('tile')).toBe(tileID);
  const snapshot=await readFile(path.join(root,'.tools/local-identity/public-maps/snapshot/manifest.json'));
  expect(tileLink.searchParams.get('tile_release')).toBe(sha(snapshot));
  await openForRecipients('public_tile',tileLink,[areaPath(area)],async tab=>{
   const inspector=tab.getByRole('region',{name:'Feature inspector'});
   await inspector.getByText(LABEL.aboutThisData,{exact:true}).click();
   await expect(inspector.getByText(tileID,{exact:true}).last()).toBeVisible();
  });

  stage='public_search';
  await reloadWithRelease(page,true);
  const search=page.getByRole('region',{name:'Location search'});
  await searchFor(page,'Meridian Test Cafe');
  const publicFeature='osm:node:101';
  const featureRead=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/features/'+publicFeature)||decodeURIComponent(new URL(response.url()).pathname).endsWith('/features/'+publicFeature));
  await search.getByRole('button',{name:'Select '+publicFeature,exact:true}).click();
  const featureResponse=await featureRead;
  expect(featureResponse.status()).toBe(200);
  const feature=await jsonOf(page,featureResponse);
  await mapReady(page);
  const searchLink=await copy();
  verifyLink(searchLink,['feature','search_release','index']);
  expect(searchLink.searchParams.get('feature')).toBe(publicFeature);
  expect(searchLink.searchParams.get('search_release')).toBe(feature.release.release_id);
  expect(searchLink.searchParams.get('index')).toBe(feature.release.index_release);
  await openForRecipients('public_search',searchLink,[areaPath(area)],async tab=>{
   await expect(tab.getByLabel('Selected search detail',{exact:true})).toContainText(publicFeature);
   await expect(tab.getByRole('combobox',{name:LABEL.searchPlacesAddressesPin,exact:true,includeHidden:true})).toHaveValue('');
  });
  await openLevel(page,'results');await search.getByRole('button',{name:'Clear search',exact:true}).click();
  await reloadWithRelease(page,false);

  stage='public_pin';
  const postal=page.getByRole('region',{name:'Postal explorer'});
  const postalRead=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/postal-codes/123456'));
  await openPINFromMap(page,'123456');
  const postalResponse=await postalRead;
  expect(postalResponse.status()).toBe(200);
  const pin=await jsonOf(page,postalResponse);
  await expect(postal.getByRole('status',{name:'Postal status'})).toContainText('loaded');
  await postal.getByLabel('Include corner contacts',{exact:true}).check();
  await expect(postal.getByRole('status',{name:'Postal status'})).toContainText('loaded');
  await mapReady(page);
  const pinFields=['pin','postal_release','corners'];
  const pinLink=await copy();
  verifyLink(pinLink,pinFields);
  expect(pinLink.searchParams.get('pin')).toBe('123456');
  expect(pinLink.searchParams.get('postal_release')).toBe(pin.release.release_id);
  expect(pinLink.searchParams.get('corners')).toBe('1');
  const checkPIN=async(tab:Page)=>{
   await expect(tab.getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
   await expect(tab.getByRole('button',{name:'Select PIN 234567',exact:true})).toBeVisible();
   await expect(tab.getByLabel('Include corner contacts',{exact:true})).toBeChecked();
  };
  await openForRecipients('public_pin',pinLink,[areaPath(area)],checkPIN);

  stage='saved_route';
  await calculateRoute(page);
  await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill('77.596');
  await page.getByLabel('Latitude',{exact:true}).fill('12.974');
  await page.getByRole('button',{name:'Show coordinate',exact:true}).click();
  await expect(publicView(page)).toContainText('77.596000, 12.974000');
  await mapReady(page);
  const beforeRoute=await copy();
  await saveRoute(page,'Owned native link route');
  route=await page.getByLabel('Saved route reference',{exact:true}).inputValue();
  expect(route).toMatch(uuid);
  canaries.push(route);
  const routePath='/api/v1/saved-routes/'+route;
  await page.getByLabel('Annotation fields (JSON)',{exact:true}).fill('{"note":"route-note-T004"}');
  await page.getByRole('button',{name:'Add path annotation',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 2');
  await ownerCanRead(routePath,'route-note-T004');
  await returnFromPrivate('saved_route',beforeRoute,routePath,pinFields,checkPIN);

  stage='road_metadata';
  const beforeRoad=await copy();
  const roads=page.getByRole('region',{name:'Road sections',exact:true});
  await openRoadSelector(roads.page());
  await roads.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roads.getByLabel('Road catalogue',{exact:true}).selectOption(road);
  await roads.getByRole('button',{name:'Load road',exact:true}).click();
  await roads.getByLabel('Road start percent',{exact:true}).fill('25.1234');
  await roads.getByLabel('Road end percent',{exact:true}).fill('74.8765');
  await roads.getByRole('button',{name:'Add directed interval',exact:true}).click();
  await roads.getByRole('button',{name:'Preview road selection',exact:true}).click();
  await roads.getByRole('button',{name:'Save road section',exact:true}).click();
  await expect(roads.getByRole('status',{name:'Road selection status',exact:true})).toContainText('Saved private road section');
  section=await roads.getByLabel('Saved section reference',{exact:true}).inputValue();
  expect(section).toMatch(uuid);
  canaries.push(section);
  const metadata=roads.getByRole('region',{name:'Metadata editor',exact:true});
  await metadata.getByRole('button',{name:'New metadata record',exact:true}).click();
  await metadata.getByLabel('Metadata attributes JSON',{exact:true}).fill('{"note":"road-note-T004"}');
  await metadata.getByRole('button',{name:'Save metadata',exact:true}).click();
  await expect(metadata.getByRole('status',{name:'Metadata status',exact:true})).toContainText('Saved metadata revision 1');
  const inspector=roads.getByRole('region',{name:'Selected road metadata',exact:true});
  await inspector.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();
  await expect(inspector).toContainText('road-note-T004');
  await returnFromPrivate('road_metadata',beforeRoad,'/api/v1/roads/sections/'+section,pinFields,checkPIN);
  await openLevel(page,'account');await page.getByRole('button',{name:'Archive saved route',exact:true}).click();
  await expect(page.getByRole('status',{name:'Saved route status',exact:true})).toContainText('archived');
  stage='complete';
 }catch(error){firstFailure=error;}
 finally{
  await cleanupStep(failures,'release_cleanup_failed',()=>nationalRelease(false));
  await cleanupStep(failures,'clipboard_pad_cleanup_failed',()=>pad.close());
  await cleanupStep(failures,'owner_page_cleanup_failed',()=>page.close());
  await cleanupStep(failures,'editor_page_cleanup_failed',()=>editorPage.close());
  await cleanupStep(failures,'anonymous_context_cleanup_failed',()=>anonymous.close());
  if(area)await cleanupStep(failures,'area_cleanup_failed',()=>archive(context,area));
  await cleanupStep(failures,'owner_session_cleanup_failed',()=>logout(context));
  await cleanupStep(failures,'editor_session_cleanup_failed',()=>logout(other));
  if(routingActors)await cleanupStep(failures,'routing_authority_cleanup_failed',()=>sql(`BEGIN;
   DELETE FROM routing.resource_grants WHERE resource_id='${road}' AND issuer='${authority}' AND subject='${actorA}';
   UPDATE routing.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');
   COMMIT;`));
  if(spatialActors)await cleanupStep(failures,'spatial_authority_cleanup_failed',()=>deactivateSpatialActors(actorA,actorB));
  await cleanupStep(failures,'editor_context_cleanup_failed',()=>other.close());
  await info.attach('view-link-privacy-observations',{
   body:Buffer.from(JSON.stringify({scenario:'P12-T004',stage,steps,positive:[...positive],failures})),contentType:'application/json',
  });
 }
 if(firstFailure)throw firstFailure;
 expect(failures).toEqual([]);
});
