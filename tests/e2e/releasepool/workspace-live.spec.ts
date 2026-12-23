import {readFile,writeFile,rename} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {expect} from '@playwright/test';
import {test,state,open,color,route,pins} from './workspace-fixture';
import {chooseStyle,openLevel,rebuildMap} from '../shell';

const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,prefix=process.env.MAPS_POOL_BASE!;

test('live MVT search and native directions share the workspace pin through recreation and revocation',async({page,request,audit},info)=>{
 await request.post(origin+'/_fixture/admission?deny=0');
 if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'){
  // Labelled HTTP discovery fault; recovery uses the rendered Retry map
  // control and the real normally configured process, without a page reload.
  const bootstrap=origin+prefix+'bootstrap';
  await page.route(bootstrap,route=>route.fulfill({status:503,contentType:'application/json',body:'{}'}));
  await page.goto(origin+process.env.MAPS_POOL_UI_BASE+'?lon=77.6&lat=12.97&z=12');
  await openLevel(page,'results');await expect(page.getByLabel('Place, address, PIN or coordinate',{exact:true})).toHaveCount(0);
  await page.unroute(bootstrap);
  await page.getByRole('button',{name:'Retry map',exact:true}).click();
  await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 }else await open(page);
 if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'){
  const bootstrap=audit.find(r=>r.url.endsWith('/api/v1/release/bootstrap'));
  expect(bootstrap?.status).toBe(200);const document=JSON.parse(bootstrap.body);expect(document).toMatchObject({version:1,base:prefix});
  expect(Object.keys(document).sort()).toEqual(['assets','attribution','base','context','features','route_capabilities','search_options','suggest','version']);
 }
 // The independently authored native street style paints roads #b16b29.
 await expect.poll(()=>color(page,[177,107,41])).toBeGreaterThan(20);
 await openLevel(page,'results');await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Meridian Test Cafe');
 await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();
 await page.getByRole('button',{name:'Select osm:node:101',exact:true}).click();
 await expect(page.getByLabel('Selected search detail')).toContainText('Meridian Test Cafe');
 await page.getByRole('button',{name:'Load source detail',exact:true}).click();
 await expect(page.getByLabel('Canonical feature detail')).toContainText('Meridian Test Cafe');
 await expect(page.getByRole('status',{name:'Source feature status',exact:true})).toHaveText('Source detail loaded from this map version.');
 await page.getByRole('button',{name:'Use as start',exact:true}).click();
 await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:101');
 await route(page,[[1,['77.65','12.95']],[2,['77.655','12.95']]]);
 const summary=await page.getByLabel('Selected route summary').textContent();
 await chooseStyle(page,'Dark');
 await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await rebuildMap(page);
 await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await expect(page.getByLabel('Selected route summary')).toHaveText(summary!);

 // Exercise existing postal controls through the normally configured pin.
 await openLevel(page,'results');await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('pin:123456');
 await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();
 await page.getByRole('button',{name:'Explore PIN boundary',exact:true}).click();
 await expect(page.getByLabel('Indian PIN',{exact:true})).toHaveValue('123456');
 await page.getByRole('button',{name:'Search PIN',exact:true}).click();
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 1 of 1 edge neighbours.');
 await expect(page.getByLabel('Postal neighbours')).toContainText('234567');
 await page.getByLabel('Include corner contacts',{exact:true}).check();
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 2 of 2 edge and corner contacts.');
 await expect(page.getByLabel('Postal neighbours')).toContainText('Corner contact · 0.00 m');
 await chooseStyle(page,'Light','pin-code');
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 2 of 2 edge and corner contacts.');
 await rebuildMap(page);
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 2 of 2 edge and corner contacts.');
 const contexts=pins(audit);
 expect(contexts).toHaveLength(1);
 const pin=contexts[0].release;
 const data=audit.filter(r=>r.url.includes('/v1/sets/'));
 for(const row of data){expect(row.url).toContain(prefix+'v1/sets/'+pin+'/');expect(row.headers['x-maps-release']).toBe(pin);expect(row.headers['x-maps-contract']).toBe('1');}
 expect(data.some(r=>/\/\d+\/\d+\/\d+/.test(r.url)&&r.status===200&&r.bytes>0)).toBe(true);
 expect(data.some(r=>r.url.includes('/glyphs/')&&r.status===200&&r.bytes>0)).toBe(true);
 expect(data.some(r=>r.url.includes('/sprites/')&&r.status===200&&r.bytes>0)).toBe(true);
 expect(data.some(r=>r.url.includes('/features/osm:node:101')&&r.status===200)).toBe(true);
 const directions=JSON.parse(data.find(r=>r.url.endsWith('/graph/directions')&&r.status===200)!.body);
 expect(directions.routes.length).toBeGreaterThan(0);
 expect(directions.routes[0].requested_locations).toEqual([{lon:77.65,lat:12.95},{lon:77.655,lat:12.95}]);
 await page.screenshot({path:info.outputPath('live-workspace.png'),animations:'disabled',scale:'css'});

 await request.post(origin+'/_fixture/admission?deny=1');
 if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'){
  const readiness=await request.get(origin+'/readyz');expect(readiness.status()).toBe(503);expect(readiness.headers()['cache-control']).toBe('no-store');
 }
 await page.getByRole('button',{name:'Search PIN',exact:true}).click();
 await expect(page.getByRole('status',{name:'Postal status',exact:true})).toContainText('RELEASE_UNAVAILABLE');
 await expect(page.getByLabel('Postal page count')).toHaveCount(0);
 await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();
 await expect(page.getByRole('status',{name:'Search status',exact:true})).toHaveText('Local search is unavailable. Try again.');
 await expect.poll(()=>audit.some(row=>row.url.includes('/search/search?')&&row.status===503&&JSON.parse(row.body).code==='RELEASE_UNAVAILABLE'&&row.headers['cache-control']==='no-store')).toBe(true);
 await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
 await expect(page.getByRole('status',{name:'Directions status',exact:true})).toHaveText('Map services are temporarily unavailable. Wait a moment, then calculate again.');
 await expect.poll(()=>audit.some(row=>row.url.endsWith('/graph/capabilities')&&row.status===503&&JSON.parse(row.body).code==='RELEASE_UNAVAILABLE'&&row.headers['cache-control']==='no-store')).toBe(true);
 // Independent transport check: revoked native tiles cannot escape the same gate.
 const tile=data.find(r=>r.url.endsWith('/tiles/map.json'))!;
 const denied=await request.get(tile.url);expect(denied.status()).toBe(503);expect(denied.headers()['cache-control']).toBe('no-store');
 await request.post(origin+'/_fixture/admission?deny=0');
 await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
 await expect(page.getByRole('button',{name:'Calculate directions',exact:true})).toBeEnabled();
 expect(pins(audit)).toHaveLength(1);
});

// Fault injection is owned test infrastructure. All feature actions below use
// rendered controls and actual public HTTP/native dependencies.
if(process.env.MAPS_POOL_OUTAGE_DIRECTORY)test('actual graph and search stops preserve rendered map and PIN with probed recovery',async({page,request,audit},info)=>{
 test.setTimeout(180000);
 const dir=process.env.MAPS_POOL_OUTAGE_DIRECTORY!;
 let sequence=0;
 const fault=async(state:string)=>{
  const id=++sequence;
  await writeFile(`${dir}/request-${id}.tmp`,JSON.stringify({id,state}));
  await rename(`${dir}/request-${id}.tmp`,`${dir}/request-${id}.json`);
  await expect.poll(async()=>{try{return JSON.parse(await readFile(`${dir}/ack-${id}.json`,'utf8')).status;}catch{return 'waiting';}},{timeout:15000}).toBe('passed');
 };
 await request.post(origin+'/_fixture/admission?deny=0');
 await open(page);
 await expect.poll(()=>color(page,[177,107,41])).toBeGreaterThan(20);
 const contexts=pins(audit);
 expect(contexts).toHaveLength(1);
 const pin=contexts[0];
 const caps=await request.get(origin+pin.services.graph+'capabilities');expect(caps.status()).toBe(200);const dataCaps=await caps.json();
 const tile=audit.find(r=>/\/\d+\/\d+\/\d+/.test(r.url)&&r.status===200&&r.bytes>0)!;
 expect(tile).toBeDefined();
 const initialTile=await request.get(tile.url);expect(initialTile.status()).toBe(200);
 const tileHash=createHash('sha256').update(await initialTile.body()).digest('hex');
 const postalURL=origin+pin.services.postal+'123456/geometry';
 const initialPostal=await request.get(postalURL);expect(initialPostal.status()).toBe(200);
 const postalHash=createHash('sha256').update(await initialPostal.body()).digest('hex');
 const checks:any[]=[];
 try{
  for(const stateName of ['graph','search','both']){
   await fault(stateName);
   const at=audit.length;
   await openLevel(page,'results');await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Meridian Test Cafe');
   await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();
   if(stateName==='graph')await expect(page.getByRole('button',{name:'Select osm:node:101',exact:true})).toBeVisible();
   else await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('Local search is unavailable.',{timeout:12000});
   await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
   if(stateName==='search')await route(page,[[1,['77.65','12.95']],[2,['77.655','12.95']]]);
   else await expect(page.getByRole('status',{name:'Directions status',exact:true})).toHaveText('Map services are temporarily unavailable. Wait a moment, then calculate again.');
   if(stateName!=='search'){
    const capabilities=dataCaps;
    const attempt=await request.post(origin+pin.services.graph+'directions',{data:{profile:'car',locations:[{lon:77.65,lat:12.95},{lon:77.655,lat:12.95}],exclude_ferries:false,graph_release:capabilities.graph_release,coverage_snapshot:capabilities.coverage_snapshot,profile_gate:capabilities.profile_gate}});
    expect(attempt.status()).toBe(503);expect(attempt.headers()['cache-control']).toBe('no-store');
    const error=await attempt.json();expect(['RELEASE_UNAVAILABLE','GRAPH_UNAVAILABLE']).toContain(error.code??error.error?.code);
   }
   await openLevel(page,'pin-code');await page.getByLabel('Indian PIN',{exact:true}).fill('123456');
   await page.getByRole('button',{name:'Search PIN',exact:true}).click();
   await expect(page.getByLabel('Postal page count')).toHaveText('Showing 1 of 1 edge neighbours.');
   await expect(page.getByLabel('Postal neighbours')).toContainText('234567');
   // Actual bytes are refetched while each dependency is stopped, in addition
   // to the currently rendered road pixels and native postal control journey.
   const t=await request.get(tile.url),p=await request.get(postalURL);
   expect(t.status()).toBe(200);expect(p.status()).toBe(200);
   expect(createHash('sha256').update(await t.body()).digest('hex')).toBe(tileHash);
   expect(createHash('sha256').update(await p.body()).digest('hex')).toBe(postalHash);
   await expect.poll(()=>color(page,[177,107,41])).toBeGreaterThan(20);
   const failed=audit.slice(at).filter(r=>r.status===503);
   expect(failed.length).toBeGreaterThan(0);
   for(const row of failed){const v=JSON.parse(row.body);expect(['RELEASE_UNAVAILABLE','SEARCH_UNAVAILABLE']).toContain(v.code??v.error?.code);expect(row.headers['cache-control']).toBe('no-store');}
   await page.screenshot({path:info.outputPath(`outage-${stateName}.png`),animations:'disabled',scale:'css'});
   const notReady=await request.get(origin+'/readyz');expect(notReady.status()).toBe(503);
   checks.push({state:stateName,tileHash,postalHash,failed:failed.map(r=>({status:r.status,code:JSON.parse(r.body).code??JSON.parse(r.body).error?.code})),mapPixels:true});
   await fault('healthy');
   await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();
   await expect(page.getByRole('button',{name:'Select osm:node:101',exact:true})).toBeVisible();
   await route(page,[[1,['77.65','12.95']],[2,['77.655','12.95']]]);
   await expect.poll(async()=>(await request.get(origin+'/readyz')).status()).toBe(204);
  }
 }finally{await fault('healthy');}
 expect(pins(audit)).toHaveLength(1);
 await writeFile(info.outputPath('outage-assertions.json'),JSON.stringify({release:pin.release,checks},null,2));
});

test('search release skew preserves selected source across actual publication and refuses changed or deleted stale detail',async({page,request,audit},info)=>{
 test.skip(process.env.MAPS_SEARCH_SKEW!=='owned-disposable','explicit two-index native fixture only');
 const review=await (await request.get(origin+'/_fixture/skew-review')).json();
 expect(review.review.max_skew_seconds).toBe(86400);expect(review.review.changed.id).toBe('osm:node:2');expect(review.review.deleted.present_in_s2).toBe(false);
 const hashes=review.hashes as string[];
 const allowed=await request.post(origin+'/_fixture/skew?set=s1');
 expect(allowed.status()).toBe(200);
 const allowedBody=await allowed.json();
 expect(allowedBody).toMatchObject({release:hashes[0],revision:expect.any(Number),event:expect.stringMatching(/^[0-9a-f]{64}$/)});
 const activeURL=origin+prefix+'v1/context';
 const activeBefore=await request.get(activeURL);expect(activeBefore.status()).toBe(200);
 const active=await activeBefore.json();expect(active.release).toBe(hashes[0]);
 await open(page);await expect.poll(()=>color(page,[177,107,41])).toBeGreaterThan(20);
 const find=async(q:string)=>{await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill(q);await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('Choose a source result');};
 await find('Earlier Synthetic Cafe');
 await openLevel(page,'layers');await page.getByText('Map availability',{exact:true}).click();
 await expect(page.getByLabel('Basemap source date')).toHaveText('Basemap source date '+review.review.map_source_time);
 await expect(page.locator('.search-provenance')).toContainText('Search source date: '+review.review.s1_source_time);
 const sourceTimes={tiles:review.review.map_source_time,search:review.review.s1_source_time};
 const first=audit.find(r=>r.url.includes('/search/search?')&&r.status===200)!;const s1=JSON.parse(first.body).release;
 expect(s1.source_sha256).toBe(review.review.s1_source_sha256);expect(first.headers['x-maps-release']).toBe(hashes[0]);
 const tile=audit.find(r=>r.url.includes('/tiles/public/')&&r.url.endsWith('.mvt')&&r.status===200&&r.bytes>0);
 expect(tile).toBeDefined();
 const poiPath='pois?category=amenity:cafe&bbox=77.59,12.97,77.62,12.99&limit=50';
 const readLastGood=async()=>{
  const responses=await Promise.all([tile!.url,first.url,origin+active.services.search+poiPath].map(url=>request.get(url)));
  for(const response of responses){
   expect(response.status()).toBe(200);
   expect(response.headers()['x-maps-release']).toBe(hashes[0]);
  }
  const [tileBytes,search,poi]=await Promise.all([responses[0].body(),responses[1].json(),responses[2].json()]);
  expect(tileBytes.length).toBeGreaterThan(0);
  expect(search.release.source_sha256).toBe(review.review.s1_source_sha256);
  expect(poi.release.source_sha256).toBe(review.review.s1_source_sha256);
  expect(poi.features.map((feature:{id:string})=>feature.id)).toContain('osm:node:2');
  return {tile_sha256:createHash('sha256').update(tileBytes).digest('hex'),search,poi};
 };
 const lastGood=await readLastGood();
 const over=await request.post(origin+'/_fixture/skew?set=over-limit');expect(over.status()).toBe(409);
 const overBody=await over.json();
 expect(overBody).toMatchObject({reason:'source_skew_limit',observed_seconds:86400,limit_seconds:86399,active:hashes[0],revision:allowedBody.revision,events:expect.any(Number)});
 const activeAfter=await request.get(activeURL);expect(activeAfter.status()).toBe(200);
 expect(await activeAfter.json()).toMatchObject({release:active.release,services:active.services,source_times:sourceTimes});
 expect(await readLastGood()).toEqual(lastGood);
 // Hold delivery of the actual selected detail request, then publish the actual
 // successor. No result bytes or application state are injected.
 let entered!:()=>void,release!:()=>void;const arrived=new Promise<void>(r=>entered=r),resume=new Promise<void>(r=>release=r);
 const detailURL=origin+prefix+'v1/sets/'+hashes[0]+'/search/features/osm:node:2?lang=en';
 await page.route(detailURL,async route=>{entered();await resume;await route.fallback();},{times:1});
 const selection=page.getByRole('button',{name:'Select osm:node:2',exact:true}).click();await arrived;
 const changed=await request.post(origin+'/_fixture/skew?set=s2');
 expect(changed.status()).toBe(200);
 const switched=await changed.json();expect(switched).toMatchObject({release:hashes[1],revision:allowedBody.revision+1,event:expect.stringMatching(/^[0-9a-f]{64}$/)});
 release();await selection;
 await expect(page.getByLabel('Selected search detail')).toContainText('Earlier Synthetic Cafe');
 await expect(page.locator('.search-provenance')).toContainText(s1.index_release);
 await openLevel(page,'results');await page.getByRole('button',{name:'Load source detail',exact:true}).click();await expect(page.getByRole('status',{name:'Source feature status',exact:true})).toHaveText('Source detail loaded from this map version.');
 await expect(page.getByLabel('Canonical feature detail')).toContainText('Earlier Synthetic Cafe');
 await page.getByRole('button',{name:'Use as start',exact:true}).click();await expect(page.getByLabel('Stop 1 longitude',{exact:true})).toHaveValue('77.597');await expect(page.getByLabel('Stop 1 latitude',{exact:true})).toHaveValue('12.975');await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:2');
 const detail=audit.find(r=>r.url===detailURL&&r.status===200)!;expect(JSON.parse(detail.body).features[0].geometry.coordinates).toEqual([77.597,12.975]);expect(detail.headers['x-maps-release']).toBe(hashes[0]);
 await page.screenshot({path:info.outputPath('skew-retained-selection.png'),animations:'disabled',scale:'css'});
 const stale=(id:string)=>origin+(process.env.MAPS_POOL_UI_BASE??prefix)+'?lon=77.6&lat=12.97&z=12&feature='+encodeURIComponent(id)+'&search_release='+s1.release_id+'&index='+encodeURIComponent(s1.index_release);
 await page.goto(stale('osm:node:2'));await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByRole('status',{name:'Search status',exact:true})).toHaveText('The selected search release changed. Search again.');await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);await expect(page.getByLabel('Stop 1 source',{exact:true})).toHaveText('Manual coordinate');
 const currentDetail=audit.filter(r=>r.url.includes('/sets/'+hashes[1]+'/search/features/osm:node:2')&&r.status===200).at(-1)!;
 const s2=JSON.parse(currentDetail.body).release;expect(s2.index_release).not.toBe(s1.index_release);expect(s2.source_sha256).toBe(review.review.s2_source_sha256);expect(JSON.parse(currentDetail.body).features[0].name).toBe('Synthetic Cafe');expect(JSON.parse(currentDetail.body).features[0].geometry.coordinates).toEqual([77.5965,12.9745]);
 await page.goto(stale('osm:node:9102'));await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByRole('status',{name:'Search status',exact:true})).toHaveText('This source feature is no longer available. Submit again.');await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);
 expect(audit.some(r=>r.url.includes('/sets/'+hashes[1]+'/search/features/osm:node:9102')&&r.status===404)).toBe(true);
 // An explicit fresh search on S2 may choose the actual changed feature.
 await find('Synthetic Cafe');await page.getByRole('button',{name:'Select osm:node:2',exact:true}).click();await expect(page.getByLabel('Selected search detail')).toContainText('Synthetic Cafe');await page.getByRole('button',{name:'Use as destination',exact:true}).click();await expect(page.getByLabel('Stop 2 longitude',{exact:true})).toHaveValue('77.5965');await expect(page.getByLabel('Stop 2 latitude',{exact:true})).toHaveValue('12.9745');
 await expect(page.locator('.search-provenance')).toContainText(s2.index_release);
 for(const row of audit.filter(r=>r.url.includes('/v1/sets/'))){expect(row.headers['x-maps-release']).toBe(row.url.includes(hashes[0])?hashes[0]:hashes[1]);expect(row.headers['x-maps-contract']).toBe('1');}
 await writeFile(info.outputPath('search-skew-assertions.json'),JSON.stringify({review,s1,s2,source_times:sourceTimes,allowed:allowedBody,refused:overBody,switched,last_good:{release:active.release,tile_sha256:lastGood.tile_sha256,search_ids:lastGood.search.features.map((row:{id:string})=>row.id),poi_ids:lastGood.poi.features.map((row:{id:string})=>row.id)},retained_endpoint:[77.597,12.975],explicit_fresh_endpoint:[77.5965,12.9745],deleted_refused:true,source_substitution:false},null,2));
 await page.screenshot({path:info.outputPath('skew-new-explicit-selection.png'),animations:'disabled',scale:'css'});
});
