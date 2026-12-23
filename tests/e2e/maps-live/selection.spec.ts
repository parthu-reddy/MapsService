import {test,expect,type Page,type BrowserContext,type Request} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {PNG} from 'pngjs';
import {root,origin,phone,authority,uuid,sql,fixtureOwner,signIn,session,logout,loopbackReview,nationalRelease,reloadWithRelease,productPath,jsonOf} from './fixtures';
import {observeResources,resourceCounts} from '../areas/resources';
import {chooseStyle,openLevel} from '../shell';

const sha=(v:Buffer|string)=>createHash('sha256').update(v).digest('hex');
async function mapReady(page:Page,theme='Streets'){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(theme+' map ready.',{timeout:25000});}
async function enableTerrain(page:Page){
 await expect(page.getByRole('status',{name:'Elevation status',exact:true})).toContainText('Elevation available',{timeout:25000});
 await page.getByRole('checkbox',{name:'Terrain',exact:true}).check();
 await expect(page.getByRole('status',{name:'Elevation display',exact:true})).toHaveText('Terrain shown.',{timeout:25000});
}

const secondPhone='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');

async function cleanupStep(failures:string[],name:string,action:()=>Promise<unknown>){
 try{await action();}catch{failures.push(name);}
}

async function createArea(page:Page,document:unknown){
 await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();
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

async function archiveArea(context:BrowserContext,id:string){
 const current=await context.request.get(origin+'/api/v1/areas/'+id);
 if(current.status()!==200)throw Error('Owned area cleanup read refused with status '+current.status());
 const value=await current.json();
 if(value.lifecycle==='archived')return;
 const me=await session(context);
 const response=await context.request.post(origin+'/api/v1/areas/'+id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':me.csrf,'If-Match':value.etag,'Idempotency-Key':crypto.randomUUID()}});
 if(response.status()!==200)throw Error('Owned area cleanup refused with status '+response.status());
}

test('original P12-T002 selection persists across style changes and reload', async ({page, context, browser}, info) => {
 test.setTimeout(260000);
 page.setDefaultTimeout(25000);
 await fixtureOwner();
 const fixture = JSON.parse(await readFile(path.join(root, 'tests/fixtures/local-stack/private-overlay-procedures.json'), 'utf8'));
 const road = '71000000-0000-4000-8000-000000000001';
 const steps: unknown[] = [];
 const failures: string[] = [];
 const optionalResponses: {actor: string; stage: string; status: number}[] = [];
 let firstFailure: unknown;
 let stage = 'sign-in', actorA = '', actorB = '', spatialActors = false, routingActors = false;
 let areaId: string | undefined, routeId: string | undefined, sectionId: string | undefined;
 let terrainPNG = 0, terrainCredentials = false;
 const terrainRequests:{request:Request;read:boolean;headers:Promise<void>}[]=[];

 function observe(actor: string, tab: Page) {
  tab.on('pageerror', () => failures.push(actor + ':' + stage + ':page_error'));
  tab.on('request', request => {
   if (!new URL(request.url()).pathname.startsWith('/terrain/'))return;
   const sent={request,read:false,headers:Promise.resolve()};
   sent.headers=request.allHeaders().then(headers=>{
    sent.read=true;if(headers.cookie||headers.authorization||headers['x-csrf-token'])terrainCredentials=true;
   }).catch(()=>{if(stage!=='complete')failures.push(actor+':'+stage+':terrain_headers_unavailable');}); // judged by then
   terrainRequests.push(sent);
  });
  tab.on('response', response => {
   const url = new URL(response.url());
   if (url.origin !== origin) return;
   if (url.pathname.startsWith('/terrain/') && url.pathname.includes('/dem/') && url.pathname.endsWith('.png') && response.status() === 200) terrainPNG++;
   if (response.status() < 500) return;
   if (url.pathname.startsWith('/terrain/') || url.pathname.startsWith('/api/v1/terrain/')) {
    optionalResponses.push({actor, stage, status: response.status()});
    return;
   }
   const op = productPath(response.url()).split('/').slice(3, 4).join('') || 'map';
   failures.push([actor, stage, op, response.status()].join(':'));
  });
 }

 type MapResources={role:string;sources:number;layers:number;listeners:number};
 async function getMapResources() {
  const snapshot = await page.evaluate(() => {
   const read=(window as Window & {__mapsResourceSnapshot?:()=>MapResources[]}).__mapsResourceSnapshot;
   return read?.();
  });
  expect(snapshot,'The owned build must expose real map resource measurements').toBeDefined();
  const workspace=snapshot!.filter(row=>row.role==='workspace');
  expect(workspace).toHaveLength(1);
  const current=workspace[0];
  expect(current.sources).toBeGreaterThan(0);
  expect(current.layers).toBeGreaterThan(0);
  expect(current.listeners).toBeGreaterThan(0);
  return current;
 }
 const measurements:unknown[]=[];
 let variantTerrainBefore=0;
 const overlayColors:Record<string,number[]>={custom_area:[18,90,85],road_metadata:[192,77,22],saved_route:[161,63,130]};
 async function overlayPixels(tab:Page,color:number[]){
  const image=PNG.sync.read(await tab.locator('.map-canvas canvas').screenshot({animations:'disabled'}));
  let count=0;
  for(let i=0;i<image.data.length;i+=4){
   if(color.every((channel,index)=>Math.abs(image.data[i+index]-channel)<4))count++;
  }
  return count;
 }
 async function measure(transition:string){
  const resources=await getMapResources();
  const color=overlayColors[stage];
  if(color)await expect.poll(()=>overlayPixels(page,color),{message:stage+' overlay at '+transition,timeout:12000}).toBeGreaterThan(20);
  measurements.push({variant:stage,transition,resources,...(color?{overlay_pixels:await overlayPixels(page,color)}:{}),...(transition==='terrain'?{tile_responses:terrainPNG-variantTerrainBefore}:{})});
 }
 async function streets(){
  await chooseStyle(page,'Light');
  await mapReady(page);
  variantTerrainBefore=terrainPNG;
  await measure('streets');
 }
 async function dark(){
  await chooseStyle(page,'Dark');
  await mapReady(page,'Dark');
  await measure('dark');
 }
 async function terrain(){
  await enableTerrain(page);
  await expect.poll(()=>terrainPNG).toBeGreaterThan(variantTerrainBefore);
  await measure('terrain');
 }
 function denied(response:{status:()=>number}){expect([403,404]).toContain(response.status());}

 const other = await browser.newContext({ignoreHTTPSErrors: loopbackReview, viewport: {width: 1280, height: 1000}});
 const comparison = await other.newPage();
 comparison.setDefaultTimeout(25000);
 observe('owner', page);
 observe('ungranted', comparison);

 try {
  await observeResources(page);
  await page.goto(origin + '/');
  await mapReady(page);
  await signIn(page);
  actorA = (await session(context)).subject;

  await comparison.goto(origin + '/');
  await mapReady(comparison);
  await signIn(comparison, secondPhone);
  actorB = (await session(other)).subject;
  expect(actorA).toMatch(uuid);
  expect(actorB).toMatch(uuid);
  expect(actorA).not.toBe(actorB);

  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true);`);
  spatialActors = true;
  await sql(`BEGIN;
   INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','editor',true);
   INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${actorA}',ARRAY['read','edit']);
   COMMIT;`);
  routingActors = true;

  await getMapResources();

  // 1. PIN Selection Journey
  stage = 'pin';
  const postal = page.getByRole('region', {name: 'Postal explorer', exact: true});
  await openLevel(postal.page(),'pin-code');await postal.getByLabel('Indian PIN', {exact: true}).fill('123456');
  const postalRead = page.waitForResponse(r => new URL(r.url()).pathname.endsWith('/postal-codes/123456') && r.status() === 200);
  await postal.getByRole('button', {name: 'Search PIN', exact: true}).click();
  const postalResponse = await postalRead;
  const pinData = await jsonOf(page, postalResponse);
  await expect(postal.getByRole('status', {name: 'Postal status'})).toContainText('loaded');
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();
  await postal.getByLabel('Include corner contacts', {exact: true}).check();
  await mapReady(page);

  await streets();
  await dark();
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();
  await expect(postal.getByLabel('Include corner contacts', {exact: true})).toBeChecked();

  // Terrain
  await terrain();
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();

  // Reload
  let restoredPinData: any;
  const restoredGeometryRead=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith('/postal-codes/123456/geometry')&&r.status()===200);
  const restorePINRead = page.waitForResponse(async r => {
   if (new URL(r.url()).pathname.endsWith('/postal-codes/123456') && r.status() === 200) {
    try { restoredPinData = await jsonOf(page, r); return true; } catch { return false; }
   }
   return false;
  });
  await page.reload();
  await mapReady(page, 'Dark');
  await restorePINRead;
  expect(restoredPinData.postal_code).toBe('123456');
  expect(restoredPinData.release.release_id).toMatch(uuid);
  expect(restoredPinData.release.boundary_release_id).toMatch(uuid);
  expect(restoredPinData.release.release_id).toBe(pinData.release.release_id);
  expect(restoredPinData.release.boundary_release_id).toBe(pinData.release.boundary_release_id);
  const geometry=await jsonOf(page, await restoredGeometryRead);
  expect(geometry.id).toBe('IN:123456');
  expect(geometry.properties.boundary_release_id).toBe(pinData.release.boundary_release_id);
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();
  await expect(postal.getByLabel('Include corner contacts', {exact: true})).toBeChecked();

  await measure('reload');
  await chooseStyle(page, 'Light');
  await mapReady(page, 'Streets');
  steps.push({variant:'pin',code:restoredPinData.postal_code,release:restoredPinData.release.release_id,boundary:restoredPinData.release.boundary_release_id,reload_status:(await restorePINRead).status()});

  // 2. POI Selection Journey
  stage = 'poi';
  await reloadWithRelease(page, true);
  const search = page.getByRole('region', {name: 'Location search', exact: true});
  await openLevel(search.page(),'results');await search.getByLabel('Place, address, PIN or coordinate', {exact: true}).fill('Meridian Test Cafe');
  const searchRead = page.waitForResponse(r => new URL(r.url()).pathname.endsWith('/search') && r.status() === 200);
  await search.getByRole('button', {name: 'Search places', exact: true}).click();
  const searchResp = await searchRead;
  const searchData = await jsonOf(page, searchResp);
  const poiId = 'osm:node:101';
  expect(searchData.features.map((feature:{id:string})=>feature.id)).toContain(poiId);
  await expect(search.getByRole('button', {name: 'Select ' + poiId, exact: true})).toBeVisible();
  await search.getByRole('button', {name: 'Select ' + poiId, exact: true}).click();
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');

  await streets();
  await dark();
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');

  await terrain();
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');

  // Reload
  let restoredPoiData: any;
  const restorePoiRead = page.waitForResponse(async r => {
   const path = new URL(r.url()).pathname;
   if (path.includes('/features/' + poiId) && r.status() === 200) {
    try { restoredPoiData = await jsonOf(page, r); return true; } catch { return false; }
   }
   return false;
  });
  await page.reload();
  await mapReady(page, 'Dark');
  await restorePoiRead;
  expect(restoredPoiData.release.release_id).toBe(searchData.release.release_id);
  expect(restoredPoiData.release.index_release).toBe(searchData.release.index_release);
  expect(restoredPoiData.features[0].id).toBe(poiId);
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');
  await expect(search.getByRole('status', {name: 'Search status', exact: true})).toContainText('Public selection restored from its current source response.');

  await measure('reload');
  await chooseStyle(page, 'Light');
  await mapReady(page, 'Streets');
  steps.push({variant:'poi',id:restoredPoiData.features[0].id,release:restoredPoiData.release.release_id,index:restoredPoiData.release.index_release,reload_status:(await restorePoiRead).status()});

  // 3. Custom Area Journey
  stage = 'custom_area';
  await reloadWithRelease(page, false);
  areaId = await createArea(page, {name: 'P12-T002 Owned Area', geometry: fixture.geometry, attributes: {note: 'area-note-T002'}});
  await expect(page.getByRole('status', {name: 'Persistence status', exact: true})).toContainText('Saved revision 1');
  await page.getByRole('button', {name: 'Close area studio', exact: true}).click();
  await mapReady(page);
  await openLevel(page,'studio');await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  await streets();
  await dark();
  await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  await terrain();
  await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  // Reload
  let restoredArea: any;
  const restoreAreaRead = page.waitForResponse(async r => {
   if (new URL(r.url()).pathname === '/api/v1/areas/' + areaId && r.status() === 200) {
    try { restoredArea = await jsonOf(page, r); return true; } catch { return false; }
   }
   return false;
  });
  await page.reload();
  await mapReady(page, 'Dark');
  await restoreAreaRead;
  expect(restoredArea?.id).toBe(areaId);
  expect(restoredArea?.revision).toBe(1);
  await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  // Open area studio and load selected area to verify complete persistence
  await page.getByRole('button', {name: 'Open area studio', exact: true}).click();
  await page.getByRole('button', {name: 'Refresh saved areas', exact: true}).click();
  await expect(page.getByRole('status', {name: 'Persistence status', exact: true})).toContainText('Choose an area');
  await page.getByLabel('Saved area', {exact: true}).selectOption(areaId);
  await page.getByRole('button', {name: 'Load selected area', exact: true}).click();
  await expect(page.getByLabel('Saved area revision', {exact: true})).toContainText('revision 1');
  await page.getByRole('button', {name: 'Export canonical area', exact: true}).click();
  expect((await page.getByLabel('Canonical export JSON', {exact: true}).inputValue()).includes('area-note-T002')).toBe(true);
  await page.getByRole('button', {name: 'Close area studio', exact: true}).click();

  // Ungranted actor authorization check
  const ungrantedAreaResp = await other.request.get(origin + '/api/v1/areas/' + areaId);
  denied(ungrantedAreaResp);
  await measure('reload');
  expect(await overlayPixels(comparison,overlayColors.custom_area)).toBe(0);

  // Reset to Streets
  await chooseStyle(page, 'Light');
  await mapReady(page, 'Streets');
  steps.push({variant:'custom_area',id:restoredArea.id,revision:restoredArea.revision,reload_status:(await restoreAreaRead).status(),ungranted_status:ungrantedAreaResp.status()});

  // 4. Road Metadata Journey
  stage = 'road_metadata';
  const roads = page.getByRole('region', {name: 'Road sections', exact: true});
  await openLevel(roads.page(),'studio');await roads.getByRole('button', {name: 'Open road selector', exact: true}).click();
  await roads.getByRole('button', {name: 'Refresh roads', exact: true}).click();
  await roads.getByLabel('Road catalogue', {exact: true}).selectOption(road);
  await roads.getByRole('button', {name: 'Load road', exact: true}).click();
  await roads.getByLabel('Road start percent', {exact: true}).fill('25.1234');
  await roads.getByLabel('Road end percent', {exact: true}).fill('74.8765');
  await roads.getByRole('button', {name: 'Add directed interval', exact: true}).click();
  await roads.getByRole('button', {name: 'Preview road selection', exact: true}).click();
  const saveSectionRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/roads/sections' && r.request().method() === 'POST' && r.status() === 200);
  await roads.getByRole('button', {name: 'Save road section', exact: true}).click();
  await saveSectionRead;
  await expect(roads.getByRole('status', {name: 'Road selection status', exact: true})).toContainText('Saved private road section');
  sectionId = await roads.getByLabel('Saved section reference', {exact: true}).inputValue();
  expect(sectionId).toMatch(uuid);
  const initialSection=await context.request.get(origin+'/api/v1/roads/sections/'+sectionId);
  expect(initialSection.status()).toBe(200);
  const section=(await initialSection.json()) as {id:string;revision:number;document_json:string};
  expect(section.id).toBe(sectionId);
  expect(section.revision).toBe(1);
  const binding=JSON.parse(section.document_json);
  expect(binding.graph_release).toMatch(/^sha256:[a-f0-9]{64}$/);
  expect(binding.selection.spans[0]).toMatchObject({from_ppm:251234,to_ppm:748765});

  const metadata = roads.getByRole('region', {name: 'Metadata editor', exact: true});
  await metadata.getByRole('button', {name: 'New metadata record', exact: true}).click();
  await metadata.getByLabel('Metadata attributes JSON', {exact: true}).fill('{"exact":0.98765432109876543210987654321,"note":"Owned road note"}');
  await metadata.getByRole('button', {name: 'Save metadata', exact: true}).click();
  await expect(metadata.getByRole('status', {name: 'Metadata status', exact: true})).toContainText('Saved metadata revision 1');

  const metadataId=await metadata.getByLabel('Metadata record',{exact:true}).inputValue();
  expect(metadataId).toMatch(uuid);
  const roadInspector = roads.getByRole('region', {name: 'Selected road metadata', exact: true});
  await roadInspector.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(roadInspector).toContainText('0.98765432109876543210987654321');
  await expect(roadInspector).toContainText('Owned road note');

  await streets();
  await dark();
  await expect(roads.getByLabel('Saved section reference', {exact: true})).toHaveValue(sectionId);
  await expect(roadInspector).toContainText('Owned road note');

  await terrain();
  await expect(roads.getByLabel('Saved section reference', {exact: true})).toHaveValue(sectionId);
  await expect(roadInspector).toContainText('Owned road note');

  // Reset to Streets before reload so public camera view is Streets
  await chooseStyle(page, 'Light');
  await mapReady(page, 'Streets');

  // Reload
  const restoreSectionRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/roads/sections/' + sectionId && r.request().method() === 'GET' && r.status() === 200);
  await page.reload();
  await mapReady(page, 'Streets');
  const restoredSection = await restoreSectionRead;
  expect(restoredSection.status()).toBe(200);
  const restoredSectionBody=await jsonOf(page, restoredSection);
  expect(restoredSectionBody.id).toBe(section.id);
  expect(restoredSectionBody.revision).toBe(section.revision);
  expect(restoredSectionBody.document_json).toBe(section.document_json);
  await openLevel(roads.page(),'studio');await expect(roads.getByRole('status', {name: 'Road selection status', exact: true})).toContainText('Saved section restored from reference.');
  await expect(roads.getByLabel('Saved section reference', {exact: true})).toHaveValue(sectionId);
  await roadInspector.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(roadInspector).toContainText('0.98765432109876543210987654321');
  await expect(roadInspector).toContainText('Owned road note');

  // Ungranted actor authorization check
  const ungrantedSectionResp = await other.request.get(origin + '/api/v1/roads/sections/' + sectionId);
  denied(ungrantedSectionResp);
  const ungrantedMetaResp = await other.request.get(origin + '/api/v1/inspection/road-sections/' + sectionId + '/1');
  denied(ungrantedMetaResp);
  await measure('reload');
  expect(await overlayPixels(comparison,overlayColors.road_metadata)).toBe(0);

  // Close road selector
  await roads.getByRole('button', {name: 'Close road selector', exact: true}).click();
  await expect.poll(()=>overlayPixels(page,overlayColors.road_metadata)).toBe(0);
  steps.push({variant:'road_metadata',id:restoredSectionBody.id,revision:restoredSectionBody.revision,graph:binding.graph_release,metadata_id:metadataId,reload_status:restoredSection.status(),ungranted_status:ungrantedSectionResp.status(),metadata_denial:ungrantedMetaResp.status(),cleared_pixels:await overlayPixels(page,overlayColors.road_metadata)});

  // 5. Saved Route Journey
  stage = 'saved_route';
  const directions = page.getByRole('region', {name: 'Directions', exact: true});
  await openLevel(directions.page(),'directions');await directions.getByRole('button', {name: 'Check routing availability', exact: true}).click();
  await expect(directions.getByRole('status', {name: 'Directions status', exact: true})).toContainText('Choose stops');
  for (const [i, lon] of [[1, '77.65'], [2, '77.655']] as const) {
   await directions.getByLabel('Stop ' + i + ' longitude', {exact: true}).fill(lon);
   await directions.getByLabel('Stop ' + i + ' latitude', {exact: true}).fill('12.95');
  }
  const routeCalculateRead = page.waitForResponse(r => new URL(r.url()).pathname.endsWith('/directions') && r.status() === 200);
  await directions.getByRole('button', {name: 'Calculate directions', exact: true}).click();
  const routeCalculated = await routeCalculateRead;
  expect(routeCalculated.status()).toBe(200);
  await expect(directions.getByLabel('Selected route summary', {exact: true})).toContainText('Route 1');

  const saveRegion = page.getByRole('region', {name: 'Save selected route', exact: true});
  await saveRegion.getByLabel('New saved route name', {exact: true}).fill('Owned native route');
  const saveRouteRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/saved-routes' && r.request().method() === 'POST' && r.status() === 200);
  await saveRegion.getByRole('button', {name: 'Save selected route', exact: true}).click();
  const saveRouteResp = await saveRouteRead;
  const saveRouteData = await saveRouteResp.json();
  routeId = saveRouteData.resource_id;
  expect(routeId).toMatch(uuid);

  const initialRoute = await (await context.request.get(origin + '/api/v1/saved-routes/' + routeId)).json();
  const savedPathSha = initialRoute.path_sha256;
  expect(savedPathSha).toMatch(/^[0-9a-f]{64}$/);

  const savedRoute = page.getByRole('region', {name: 'Saved routes', exact: true});
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText(routeId!);
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');

  // Add Annotation
  await savedRoute.getByLabel('Annotation fields (JSON)', {exact: true}).fill('{"exact":0.12345678901234567890123456789,"note":"Owned path note"}');
  const addAnnotationRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/saved-routes/' + routeId + '/annotations' && r.request().method() === 'POST' && r.status() === 200);
  await savedRoute.getByRole('button', {name: 'Add path annotation', exact: true}).click();
  await addAnnotationRead;
  await expect(savedRoute.getByRole('list', {name: 'Saved path annotations', exact: true})).toContainText('Owned path note');
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('revision 2');

  // Inspect matching metadata
  const routeNotes = savedRoute.getByRole('region', {name: 'Saved path notes', exact: true});
  await routeNotes.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(routeNotes).toContainText('0.12345678901234567890123456789');

  await streets();
  await dark();
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('revision 2');

  await terrain();
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');
  await expect(savedRoute.getByRole('list', {name: 'Saved path annotations', exact: true})).toContainText('Owned path note');

  // Reset to Streets before reload so public camera view is Streets
  await chooseStyle(page, 'Light');
  await mapReady(page, 'Streets');

  // Reload
  let recalculations=0;
  const watchCalculation=(request:import('@playwright/test').Request)=>{if(new URL(request.url()).pathname.endsWith('/directions'))recalculations++;};
  page.on('request',watchCalculation);
  const restoreRouteRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/saved-routes/' + routeId && r.request().method() === 'GET' && r.status() === 200);
  await page.reload();
  await mapReady(page, 'Streets');
  const restoredRouteResp = await restoreRouteRead;
  expect(restoredRouteResp.status()).toBe(200);
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('revision 2');
  await openLevel(savedRoute.page(),'directions');await expect(savedRoute.getByRole('list', {name: 'Saved path annotations', exact: true})).toContainText('Owned path note');
  const reloadedRoute = await jsonOf(page, restoredRouteResp);
  expect(reloadedRoute.id).toBe(routeId);
  expect(reloadedRoute.revision).toBe(2);
  expect(reloadedRoute.path_sha256).toBe(savedPathSha);
  expect(reloadedRoute.annotations).toHaveLength(1);
  await routeNotes.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(routeNotes).toContainText('0.12345678901234567890123456789');

  // Ungranted actor authorization check
  const ungrantedRouteResp = await other.request.get(origin + '/api/v1/saved-routes/' + routeId);
  denied(ungrantedRouteResp);
  await measure('reload');
  expect(await overlayPixels(comparison,overlayColors.saved_route)).toBe(0);
  page.off('request',watchCalculation);
  expect(recalculations).toBe(0);

  // Archive saved route
  if (await savedRoute.getByRole('button', {name: 'Archive saved route', exact: true}).isVisible()) {
   const archiveRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/saved-routes/' + routeId + '/archive' && r.request().method() === 'POST' && r.status() === 200);
   await savedRoute.getByRole('button', {name: 'Archive saved route', exact: true}).click();
   await archiveRead;
   await expect(savedRoute.getByRole('status', {name: 'Saved route status', exact: true})).toContainText('archived');
  }

  await expect.poll(()=>overlayPixels(page,overlayColors.saved_route)).toBe(0);
  steps.push({variant:'saved_route',id:reloadedRoute.id,revision:reloadedRoute.revision,path_sha256:reloadedRoute.path_sha256,reload_status:restoredRouteResp.status(),ungranted_status:ungrantedRouteResp.status(),recalculations,cleared_pixels:await overlayPixels(page,overlayColors.saved_route)});

  // 6. Resource Accumulation & Stale Sources Check
  stage = 'resource_check';
  const steady=await getMapResources();
  const cycles=[];
  for (let cycle = 0; cycle < 3; cycle++) {
   await chooseStyle(page,'Dark');
   await mapReady(page,'Dark');
   await chooseStyle(page,'Light');
   await mapReady(page);
   await expect.poll(getMapResources).toEqual(steady);
   cycles.push(await getMapResources());
  }
  const domCounts = await resourceCounts(page);
  expect(domCounts.webgl).toBeLessThanOrEqual(2);
  expect(domCounts.canvases).toBeLessThanOrEqual(2);
  steps.push({stage: 'resource_accumulation', baseline: steady, cycles, dom: domCounts});

  // Chromium announces a tile request and says nothing more about it when the page moves on first, so its sent headers never
  // come. Wait a bounded time; only a request that never started on the network may stay unread, and what the page asked it
  // to carry is still checked.
  await Promise.race([Promise.all(terrainRequests.map(sent=>sent.headers)),new Promise(done=>setTimeout(done,5000))]);
  const unread=terrainRequests.filter(sent=>!sent.read).map(sent=>sent.request);
  expect(unread.filter(request=>request.timing().startTime>0).map(request=>new URL(request.url()).pathname),'Terrain requests sent without readable headers').toEqual([]);
  for(const request of unread)for(const name of ['cookie','authorization','x-csrf-token'])expect(request.headers()).not.toHaveProperty(name);
  expect(terrainRequests.filter(sent=>sent.read&&sent.request.url().endsWith('.png')).length).toBeGreaterThan(0);
  steps.push({stage:'terrain_credentials',requests:terrainRequests.length,never_started:unread.length});
  expect(terrainCredentials).toBe(false);
  stage = 'complete';
 } catch (error) {
  firstFailure = error;
 } finally {
  await cleanupStep(failures, 'release_cleanup_failed', () => nationalRelease(false));
  await cleanupStep(failures, 'owner_page_cleanup_failed', () => page.close());
  await cleanupStep(failures, 'comparison_page_cleanup_failed', () => comparison.close());
  if (areaId) await cleanupStep(failures, 'area_cleanup_failed', () => archiveArea(context, areaId!));
  await cleanupStep(failures, 'owner_session_cleanup_failed', () => logout(context));
  await cleanupStep(failures, 'comparison_session_cleanup_failed', () => logout(other));
  if (routingActors) await cleanupStep(failures, 'routing_authority_cleanup_failed', () => sql(`BEGIN;
   DELETE FROM routing.resource_grants WHERE resource_id='${road}' AND issuer='${authority}' AND subject='${actorA}';
   UPDATE routing.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');
   COMMIT;`));
  if (spatialActors) await cleanupStep(failures, 'spatial_authority_cleanup_failed', () => sql(`UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');`));
  await cleanupStep(failures, 'comparison_context_cleanup_failed', () => other.close());
  await info.attach('selection-style-roundtrip-observations', {
   body: Buffer.from(JSON.stringify({scenario: 'P12-T002', stage, steps, measurements, failures, optionalResponses}, null, 2)),
   contentType: 'application/json'
  });
 }
 if (firstFailure) throw firstFailure;
 expect(failures).toEqual([]);
});
