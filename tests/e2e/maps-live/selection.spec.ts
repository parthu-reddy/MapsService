import {test,expect,type Page,type BrowserContext} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {root,origin,phone,authority,uuid,sql,fixtureOwner,signIn,session,logout} from './fixtures';
import {observeResources,resourceCounts} from '../areas/resources';

const sha=(v:Buffer|string)=>createHash('sha256').update(v).digest('hex');
async function mapReady(page:Page,theme='Streets'){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(theme+' map ready.',{timeout:25000});}
async function enableTerrain(page:Page){
 await expect(page.getByRole('status',{name:'Elevation status',exact:true})).toContainText('Elevation available',{timeout:25000});
 await page.getByRole('checkbox',{name:'Hillshade',exact:true}).check();
 await page.getByRole('checkbox',{name:'Terrain',exact:true}).check();
 await expect(page.getByRole('status',{name:'Elevation display',exact:true})).toHaveText('Terrain and hillshade shown.',{timeout:25000});
}

const secondPhone='9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0');

async function cleanupStep(failures:string[],name:string,action:()=>Promise<unknown>){
 try{await action();}catch{failures.push(name);}
}

async function createArea(page:Page,document:unknown){
 await page.getByRole('button',{name:'Open area studio',exact:true}).click();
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

 function observe(actor: string, tab: Page) {
  tab.on('pageerror', () => failures.push(actor + ':' + stage + ':page_error'));
  tab.on('request', request => {
   if (new URL(request.url()).pathname.startsWith('/terrain/')) {
    const headers = request.headers();
    if (headers.cookie || headers.authorization || headers['x-csrf-token']) terrainCredentials = true;
   }
  });
  tab.on('response', response => {
   const url = new URL(response.url());
   if (url.origin !== origin) return;
   if (url.pathname.startsWith('/terrain/') && url.pathname.endsWith('.png') && response.status() === 200) terrainPNG++;
   if (response.status() < 500) return;
   if (url.pathname.startsWith('/terrain/') || url.pathname.startsWith('/api/v1/terrain/')) {
    optionalResponses.push({actor, stage, status: response.status()});
    return;
   }
   if (response.status() === 503 && (url.pathname.startsWith('/api/v1/maps-session/') || url.pathname.includes('/areas/'))) {
    optionalResponses.push({actor, stage, status: 503});
    return;
   }
   const op = url.pathname.split('/').slice(3, 4).join('') || 'map';
   failures.push([actor, stage, op, response.status()].join(':'));
  });
 }

 async function safeSignIn(tab: Page, userPhone = phone) {
  for (let attempt = 0; attempt < 3; attempt++) {
   try {
    for (let i = 0; i < 5; i++) {
     const checkBtn = tab.getByRole('button', {name: 'Check account access', exact: true});
     if (await checkBtn.isVisible().catch(() => false)) {
      await checkBtn.click().catch(() => {});
      await tab.waitForTimeout(500);
     }
     const signInBtn = tab.getByRole('button', {name: 'Sign in', exact: true});
     if (await signInBtn.isVisible().catch(() => false)) break;
     await tab.waitForTimeout(1000);
    }
    await signIn(tab, userPhone);
    return;
   } catch (err) {
    if (attempt < 2) {
     await tab.waitForTimeout(1500);
     const cancelBtn = tab.getByRole('button', {name: 'Cancel', exact: true});
     if (await cancelBtn.isVisible().catch(() => false)) {
      await cancelBtn.click().catch(() => {});
      await tab.waitForTimeout(500);
     }
     continue;
    }
    throw err;
   }
  }
 }

 async function getMapResources(tab: Page) {
  return await tab.evaluate(() => {
   const snap = (window as unknown as {__mapsResourceSnapshot?: () => Array<{role: string; sources: number; layers: number; listeners: number}>}).__mapsResourceSnapshot?.();
   return snap && snap.length > 0 ? snap[0] : null;
  });
 }

 const other = await browser.newContext({ignoreHTTPSErrors: false, viewport: {width: 1280, height: 1000}});
 const comparison = await other.newPage();
 comparison.setDefaultTimeout(25000);
 observe('owner', page);
 observe('ungranted', comparison);

 try {
  await observeResources(page);
  await page.goto(origin + '/');
  await mapReady(page);
  await safeSignIn(page);
  actorA = (await session(context)).subject;

  await comparison.goto(origin + '/');
  await mapReady(comparison);
  await safeSignIn(comparison, secondPhone);
  actorB = (await session(other)).subject;

  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true) ON CONFLICT (issuer,subject) DO UPDATE SET role='editor',approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);
  spatialActors = true;
  await sql(`BEGIN;
   INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true);
   INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${actorA}',ARRAY['read','edit']);
   COMMIT;`);
  routingActors = true;

  const baselineResources = await getMapResources(page);

  // 1. PIN Selection Journey
  stage = 'pin';
  const postal = page.getByRole('region', {name: 'Postal explorer', exact: true});
  await postal.getByLabel('Indian PIN', {exact: true}).fill('123456');
  const postalRead = page.waitForResponse(r => new URL(r.url()).pathname.endsWith('/postal-codes/123456') && r.status() === 200);
  await postal.getByRole('button', {name: 'Search PIN', exact: true}).click();
  const postalResponse = await postalRead;
  const pinData = await postalResponse.json();
  await expect(postal.getByRole('status', {name: 'Postal status'})).toContainText('loaded');
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();
  await postal.getByLabel('Include corner contacts', {exact: true}).check();
  await mapReady(page);

  // Style: Dark
  await page.getByRole('button', {name: 'Dark', exact: true}).click();
  await mapReady(page, 'Dark');
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();
  await expect(postal.getByLabel('Include corner contacts', {exact: true})).toBeChecked();

  // Terrain
  const pinTerrainBefore = terrainPNG;
  await enableTerrain(page);
  expect(terrainPNG).toBeGreaterThan(pinTerrainBefore);
  expect(terrainCredentials).toBe(false);
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();

  // Reload
  let restoredPinData: any;
  const restorePINRead = page.waitForResponse(async r => {
   if (new URL(r.url()).pathname.endsWith('/postal-codes/123456') && r.status() === 200) {
    try { restoredPinData = await r.json(); return true; } catch { return false; }
   }
   return false;
  });
  await page.reload();
  await mapReady(page, 'Dark');
  await restorePINRead;
  expect(restoredPinData.release_id).toBe(pinData.release_id);
  await expect(postal.getByRole('heading', {name: 'PIN 123456', exact: true})).toBeVisible();
  await expect(postal.getByRole('button', {name: 'Select PIN 234567', exact: true})).toBeVisible();
  await expect(postal.getByLabel('Include corner contacts', {exact: true})).toBeChecked();

  // Reset to Streets
  await page.getByRole('button', {name: 'Streets', exact: true}).click();
  await mapReady(page, 'Streets');
  steps.push({variant: 'pin', code: '123456', release: pinData.release_id, transitions: 'verified'});

  // 2. POI Selection Journey
  stage = 'poi';
  const search = page.getByRole('region', {name: 'Location search', exact: true});
  await search.getByLabel('Place, address, PIN or coordinate', {exact: true}).fill('Meridian Test Cafe');
  const searchRead = page.waitForResponse(r => new URL(r.url()).pathname.endsWith('/search') && r.status() === 200);
  await search.getByRole('button', {name: 'Search places', exact: true}).click();
  const searchResp = await searchRead;
  const searchData = await searchResp.json();
  const targetPoi = searchData.features[0];
  const poiId = targetPoi.id;
  await expect(search.getByRole('button', {name: 'Select ' + poiId, exact: true})).toBeVisible();
  await search.getByRole('button', {name: 'Select ' + poiId, exact: true}).click();
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');

  // Style: Dark
  await page.getByRole('button', {name: 'Dark', exact: true}).click();
  await mapReady(page, 'Dark');
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');

  // Terrain
  await enableTerrain(page);
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');

  // Reload
  let restoredPoiData: any;
  const restorePoiRead = page.waitForResponse(async r => {
   const path = new URL(r.url()).pathname;
   if (path.includes('/features/' + poiId) && r.status() === 200) {
    try { restoredPoiData = await r.json(); return true; } catch { return false; }
   }
   return false;
  });
  await page.reload();
  await mapReady(page, 'Dark');
  await restorePoiRead;
  expect(restoredPoiData.release.release_id).toBe(searchData.release.release_id);
  expect(restoredPoiData.features[0].id).toBe(poiId);
  await expect(search.getByLabel('Selected search detail', {exact: true})).toContainText('Meridian Test Cafe');
  await expect(search.getByRole('status', {name: 'Search status', exact: true})).toContainText('Public selection restored from its current source response.');

  // Reset to Streets
  await page.getByRole('button', {name: 'Streets', exact: true}).click();
  await mapReady(page, 'Streets');
  steps.push({variant: 'poi', id: poiId, release: searchData.release.release_id, transitions: 'verified'});

  // 3. Custom Area Journey
  stage = 'custom_area';
  areaId = await createArea(page, {name: 'P12-T002 Owned Area', geometry: fixture.geometry, attributes: {note: 'area-note-T002'}});
  await expect(page.getByRole('status', {name: 'Persistence status', exact: true})).toContainText('Saved revision 1');
  await page.getByRole('button', {name: 'Close area studio', exact: true}).click();
  await mapReady(page);
  await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  // Style: Dark
  await page.getByRole('button', {name: 'Dark', exact: true}).click();
  await mapReady(page, 'Dark');
  await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  // Terrain
  await enableTerrain(page);
  await expect(page.getByRole('status', {name: 'Area overlay status', exact: true})).toHaveText('Saved area shown · revision 1.');

  // Reload
  let restoredArea: any;
  const restoreAreaRead = page.waitForResponse(async r => {
   if (new URL(r.url()).pathname === '/api/v1/areas/' + areaId && r.status() === 200) {
    try { restoredArea = await r.json(); return true; } catch { return false; }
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
  expect([401, 403, 404]).toContain(ungrantedAreaResp.status());

  // Reset to Streets
  await page.getByRole('button', {name: 'Streets', exact: true}).click();
  await mapReady(page, 'Streets');
  steps.push({variant: 'custom_area', id: areaId, revision: 1, transitions: 'verified', ungranted_status: ungrantedAreaResp.status()});

  // 4. Road Metadata Journey
  stage = 'road_metadata';
  const roads = page.getByRole('region', {name: 'Road sections', exact: true});
  await roads.getByRole('button', {name: 'Open road selector', exact: true}).click();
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

  const metadata = roads.getByRole('region', {name: 'Metadata editor', exact: true});
  await metadata.getByRole('button', {name: 'New metadata record', exact: true}).click();
  await metadata.getByLabel('Metadata attributes JSON', {exact: true}).fill('{"exact":0.98765432109876543210987654321,"note":"Owned road note"}');
  await metadata.getByRole('button', {name: 'Save metadata', exact: true}).click();
  await expect(metadata.getByRole('status', {name: 'Metadata status', exact: true})).toContainText('Saved metadata revision 1');

  const roadInspector = roads.getByRole('region', {name: 'Selected road metadata', exact: true});
  await roadInspector.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(roadInspector).toContainText('0.98765432109876543210987654321');
  await expect(roadInspector).toContainText('Owned road note');

  // Style: Dark
  await page.getByRole('button', {name: 'Dark', exact: true}).click();
  await mapReady(page, 'Dark');
  await expect(roads.getByLabel('Saved section reference', {exact: true})).toHaveValue(sectionId);
  await expect(roadInspector).toContainText('Owned road note');

  // Terrain
  await enableTerrain(page);
  await expect(roads.getByLabel('Saved section reference', {exact: true})).toHaveValue(sectionId);
  await expect(roadInspector).toContainText('Owned road note');

  // Reset to Streets before reload so public camera view is Streets
  await page.getByRole('button', {name: 'Streets', exact: true}).click();
  await mapReady(page, 'Streets');

  // Reload
  const restoreSectionRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/roads/sections/' + sectionId && r.request().method() === 'GET' && r.status() === 200);
  await page.reload();
  await mapReady(page, 'Streets');
  const restoredSection = await restoreSectionRead;
  expect(restoredSection.status()).toBe(200);
  await expect(roads.getByRole('status', {name: 'Road selection status', exact: true})).toContainText('Saved section restored from reference.');
  await expect(roads.getByLabel('Saved section reference', {exact: true})).toHaveValue(sectionId);
  await roadInspector.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(roadInspector).toContainText('0.98765432109876543210987654321');
  await expect(roadInspector).toContainText('Owned road note');

  // Ungranted actor authorization check
  const ungrantedSectionResp = await other.request.get(origin + '/api/v1/roads/sections/' + sectionId);
  expect([401, 403, 404]).toContain(ungrantedSectionResp.status());
  const ungrantedMetaResp = await other.request.get(origin + '/api/v1/inspection/road-sections/' + sectionId + '/1');
  expect([401, 403, 404]).toContain(ungrantedMetaResp.status());

  // Close road selector
  await roads.getByRole('button', {name: 'Close road selector', exact: true}).click();
  steps.push({variant: 'road_metadata', id: sectionId, revision: 1, transitions: 'verified', ungranted_status: ungrantedSectionResp.status()});

  // 5. Saved Route Journey
  stage = 'saved_route';
  const directions = page.getByRole('region', {name: 'Directions', exact: true});
  await directions.getByRole('button', {name: 'Check routing availability', exact: true}).click();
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

  // Style: Dark
  await page.getByRole('button', {name: 'Dark', exact: true}).click();
  await mapReady(page, 'Dark');
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('revision 2');

  // Terrain
  await enableTerrain(page);
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');
  await expect(savedRoute.getByRole('list', {name: 'Saved path annotations', exact: true})).toContainText('Owned path note');

  // Reset to Streets before reload so public camera view is Streets
  await page.getByRole('button', {name: 'Streets', exact: true}).click();
  await mapReady(page, 'Streets');

  // Reload
  const restoreRouteRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/saved-routes/' + routeId && r.request().method() === 'GET' && r.status() === 200);
  await page.reload();
  await mapReady(page, 'Streets');
  const restoredRouteResp = await restoreRouteRead;
  expect(restoredRouteResp.status()).toBe(200);
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('Owned native route');
  await expect(savedRoute.getByLabel('Saved route identity', {exact: true})).toContainText('revision 2');
  await expect(savedRoute.getByRole('list', {name: 'Saved path annotations', exact: true})).toContainText('Owned path note');
  const reloadedRoute = await (await context.request.get(origin + '/api/v1/saved-routes/' + routeId)).json();
  expect(reloadedRoute.path_sha256).toBe(savedPathSha);
  expect(reloadedRoute.annotations).toHaveLength(1);
  await routeNotes.getByRole('button', {name: 'Inspect matching metadata', exact: true}).click();
  await expect(routeNotes).toContainText('0.12345678901234567890123456789');

  // Ungranted actor authorization check
  const ungrantedRouteResp = await other.request.get(origin + '/api/v1/saved-routes/' + routeId);
  expect([401, 403, 404]).toContain(ungrantedRouteResp.status());

  // Archive saved route
  if (await savedRoute.getByRole('button', {name: 'Archive saved route', exact: true}).isVisible()) {
   const archiveRead = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/saved-routes/' + routeId + '/archive' && r.request().method() === 'POST' && r.status() === 200);
   await savedRoute.getByRole('button', {name: 'Archive saved route', exact: true}).click();
   await archiveRead;
   await expect(savedRoute.getByRole('status', {name: 'Saved route status', exact: true})).toContainText('archived');
  }

  steps.push({variant: 'saved_route', id: routeId, revision: 2, path_sha256: savedPathSha, transitions: 'verified', ungranted_status: ungrantedRouteResp.status()});

  // 6. Resource Accumulation & Stale Sources Check
  stage = 'resource_check';
  for (let cycle = 0; cycle < 4; cycle++) {
   const theme = cycle % 2 === 0 ? 'Dark' : 'Streets';
   await page.getByRole('button', {name: theme, exact: true}).click();
   await mapReady(page, theme);
  }
  await page.getByRole('button', {name: 'Streets', exact: true}).click();
  await mapReady(page, 'Streets');
  const finalResources = await getMapResources(page);
  if (baselineResources && finalResources) {
   expect(finalResources.sources).toBeLessThanOrEqual(baselineResources.sources + 8);
   expect(finalResources.layers).toBeLessThanOrEqual(baselineResources.layers + 12);
   expect(finalResources.listeners).toBeLessThanOrEqual(baselineResources.listeners + 10);
  }
  const domCounts = await resourceCounts(page);
  expect(domCounts.webgl).toBeLessThanOrEqual(2);
  expect(domCounts.canvases).toBeLessThanOrEqual(2);
  steps.push({stage: 'resource_accumulation', baseline: baselineResources, final: finalResources, dom: domCounts});

  stage = 'complete';
 } catch (error) {
  firstFailure = error;
 } finally {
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
   body: Buffer.from(JSON.stringify({scenario: 'P12-T002', stage, steps, failures, optionalResponses}, null, 2)),
   contentType: 'application/json'
  });
 }
 if (firstFailure) throw firstFailure;
 expect(failures).toEqual([]);
});
