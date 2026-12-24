import {expect} from '@playwright/test';
import {bengaluruSummary} from './route-oracle';
import {readFileSync} from 'node:fs';
const canaries=JSON.parse(readFileSync(new URL('../../../evidence/P04/actual-region-runs/20261025T184845.955377Z/oracle.json',import.meta.url),'utf8')).canaries;
import {test,state,color,pins} from '../releasepool/workspace-fixture';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {chooseStyle,openLevel,openPIN,searchFor,typeStop,zoomIn,rebuildMap} from '../shell';
const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,base=process.env.MAPS_POOL_UI_BASE!;
// The existing synthetic selection tests cover stale/detail/ACL faults. This
// distinct source-gated journey uses the user-reviewed actual source records.
if(process.env.MAPS_ACTUAL_SEARCH_REVIEW)test('approved actual local place and structured address selection preserves source geometry',async({page,audit,settleAudit},info)=>{
 const review=JSON.parse(readFileSync(process.env.MAPS_ACTUAL_SEARCH_REVIEW!,'utf8'));
 const records=JSON.parse(readFileSync(process.env.MAPS_ACTUAL_SEARCH_RECORDS!,'utf8')).records;
 expect(review.cases).toHaveLength(4);
 await page.goto(origin+base+'?map_scope=regional&lon=77.62&lat=12.94&z=14');
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill('78');await page.getByLabel('Latitude',{exact:true}).fill('12.94');
 await page.getByRole('button',{name:'Show coordinate',exact:true}).click();
 await expect.poll(async()=>Number((await page.getByLabel('Map view',{exact:true}).innerText()).split(',')[0])).toBeLessThanOrEqual(77.66);
 for(const row of review.cases){
  const source=records.find((r:any)=>r.id===row.expected_source_id);expect(source).toBeTruthy();
  await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill('77.56');await page.getByLabel('Latitude',{exact:true}).fill('12.93');
  await page.getByRole('button',{name:'Show coordinate',exact:true}).click();
  const response=page.waitForResponse(r=>r.url().includes('/search/search?')&&new URL(r.url()).searchParams.get('q')===row.query);
  await searchFor(page,row.query);
  expect((await response).status()).toBe(200);await settleAudit();
  const captured=audit.filter(r=>r.url.includes('/search/search?')&&new URL(r.url).searchParams.get('q')===row.query&&r.status===200).at(-1);
  expect(captured).toBeTruthy();const found=JSON.parse(captured.body);
  expect(found.release.source_sha256).toBe(review.source_sha256);expect(found.release.source_effective_at).toBe('2026-10-18T20:25:06Z');
  expect(found.release.production_admitted).toBe(false);expect(found.exhaustive).toBe(false);
  const expected=found.features.find((f:any)=>f.id===row.expected_source_id);expect(expected).toBeTruthy();
  expect(expected.geometry).toEqual(source.geometry);expect(expected.label.text).toBe(row.expected_label);
  await expect(page.getByLabel('Selected search detail')).toHaveCount(0);
  await page.getByRole('button',{name:'Select '+row.expected_source_id,exact:true}).click();
  await expect(page.getByLabel('Selected search detail')).toContainText(row.expected_source_id);
  await expect(page.getByLabel('Selected search detail')).toContainText(row.expected_label);
  await expect(page.getByRole('region',{name:'Location search',exact:true})).toContainText('Effective date: 2026-10-18T20:25:06Z');
  const points:number[][]=[];const walk=(v:any):void=>{if(typeof v[0]==='number')points.push(v);else v.forEach(walk);};walk(source.geometry.coordinates);
  const lon=(Math.min(...points.map(p=>p[0]))+Math.max(...points.map(p=>p[0])))/2;
  const minLat=Math.min(...points.map(p=>p[1])),maxLat=Math.max(...points.map(p=>p[1]));
  const mercator=(lat:number)=>Math.log(Math.tan(Math.PI/4+lat*Math.PI/360));
  const lat=(2*Math.atan(Math.exp((mercator(minLat)+mercator(maxLat))/2))-Math.PI/2)*180/Math.PI;
  await expect.poll(async()=>{const value=await page.getByLabel('Map view',{exact:true}).innerText();const coords=value.split('·')[0].split(',').map(Number);return Math.max(Math.abs(coords[0]-lon),Math.abs(coords[1]-lat));}).toBeLessThan(.00015);
  await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
  await expect(page.getByLabel('Selected search detail')).toContainText(row.expected_source_id);
  await page.screenshot({path:info.outputPath(row.case_id+'.png'),animations:'disabled'});
 }
 await settleAudit();expect(audit.some(r=>r.url.includes('/search/features/osm:way:72548230')&&r.status===200)).toBe(true);
});
test('real regional map search directions source and postal remain usable through recreation and retry',async({page,audit,settleAudit},info)=>{
 const secure=process.env.MAPS_PHONE_PREVIEW==='owned-development';const insecure:string[]=[];page.on('request',r=>{if(secure&&/^https?:/.test(r.url())&&new URL(r.url()).origin!==origin)insecure.push(r.url());});
 await page.goto(origin+base+'?map_scope=regional&lon=77.6285&lat=12.94&z=15');
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByLabel('Regional map scope')).toContainText(process.env.MAPS_COUNTRY_ROUTING==='1'?'India development directions':'Bengaluru');
 await expect.poll(()=>color(page,[185,175,161])).toBeGreaterThan(50);
 await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill('78');await page.getByLabel('Latitude',{exact:true}).fill('12.94');await page.getByRole('button',{name:'Show coordinate',exact:true}).click();await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect.poll(async()=>Number((await page.getByLabel('Map view',{exact:true}).textContent())!.split(',')[0])).toBeLessThanOrEqual(77.66);

 const directions=page.getByRole('status',{name:'Directions status',exact:true}),summaryOf=page.getByLabel(LABEL.selectedRouteSummary,{exact:true});
 async function select(q:string,id:string){await searchFor(page,q);await page.getByRole('button',{name:'Select '+id,exact:true}).click();await expect(page.getByLabel('Selected search detail')).toContainText(id);}
 await select('Canara Bank Jayanagar','osm:node:307414664');
 await page.getByRole('button',{name:'Directions from here',exact:true}).click();
 await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:307414664');
 await select('Shanti Hospital','osm:node:303924572');
 await page.getByRole('button',{name:'Directions to here',exact:true}).click();
 await expect(directions).toHaveText(LABEL.directionsReady,{timeout:20000});
 await bengaluruSummary(page,audit,settleAudit);
 const about=page.getByRole('region',{name:'Directions',exact:true});await about.getByText(LABEL.aboutTheseDirections,{exact:true}).click();
 await expect(about).toContainText(/no live traffic/i);
 await expect(about.getByText(/transit/i)).toHaveCount(0);
 const summary=await summaryOf.textContent();
 await chooseStyle(page,'Dark');await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await rebuildMap(page);await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await openLevel(page,'directions');await expect(summaryOf).toHaveText(summary!);
 // Actual tile properties retain source type and exact original OSM identity.
 await openLevel(page,'home');await page.getByRole('button',{name:'In this view',exact:true}).click();
 const source=canaries.find((c:any)=>c.osm_id===303924572),identity=`osm:${source.osm_type}:${source.osm_id}`;
 await page.getByLabel('Longitude',{exact:true}).fill(String(source.lon));await page.getByLabel('Latitude',{exact:true}).fill(String(source.lat));await page.getByRole('button',{name:'Show coordinate',exact:true}).click();
 const zoom=async()=>Number((await page.getByLabel('Map view',{exact:true}).innerText()).split('· z')[1].split(' ·')[0]);for(let i=0;i<8&&await zoom()<19;i++){const before=await zoom();await zoomIn(page);await expect.poll(zoom).toBeGreaterThan(before+.9);}expect(await zoom()).toBeGreaterThanOrEqual(19);await openLevel(page,'home');await page.getByRole('button',{name:'Show coordinate',exact:true}).click();
 await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await expect.poll(async()=>{await page.getByRole('button',{name:'In this view',exact:true}).click();return page.getByLabel('Visible public features').getByRole('button',{name:'Inspect '+identity,exact:true}).count();},{timeout:10000}).toBe(1);
 const feature=page.getByLabel('Visible public features').getByRole('button',{name:'Inspect '+identity,exact:true});await expect(feature).toBeVisible();await feature.click();
 const detailResponse=page.waitForResponse(r=>r.url().includes('/features/'+identity)&&r.status()===200);
 await page.getByRole('button',{name:'Load source detail',exact:true}).click();await detailResponse;await settleAudit();const detail=JSON.parse(audit.filter(r=>r.url.includes('/features/'+identity)&&r.status===200).at(-1)!.body);await expect(page.getByRole('status',{name:'Source feature status',exact:true})).toHaveText('Source detail loaded from this map version.');
 const record=detail.features[0];expect(record.id).toBe(identity);expect(record.osm_type).toBe(source.osm_type);expect(record.osm_id).toBe(String(source.osm_id));expect(record.geometry).toEqual({type:'Point',coordinates:[source.lon,source.lat]});expect(record.name).toBe(source.name);
 await expect(page.getByLabel('Canonical feature detail')).toContainText(detail.release.source_id);await expect(page.getByLabel('Canonical feature detail')).toContainText(detail.release.release_id);
 // Category discovery is a chip that looks around the middle of the map, which is still on this place.
 await openLevel(page,'results');const nearbyResponse=page.waitForResponse(r=>r.url().includes('/pois?')&&r.status()===200);await page.getByRole('button',{name:'Hospitals',exact:true}).click();await nearbyResponse;await settleAudit();const nearby=JSON.parse(audit.filter(r=>r.url.includes('/pois?')&&r.status===200).at(-1)!.body);
 expect(nearby.exhaustive).toBe(false);expect(nearby.features.length).toBeLessThanOrEqual(10);const discovered=nearby.features.find((f:any)=>f.id===identity);expect(discovered).toBeDefined();expect(discovered.geometry).toEqual(record.geometry);expect(discovered.osm_type).toBe(record.osm_type);expect(discovered.osm_id).toBe(record.osm_id);expect(nearby.release).toEqual(detail.release);
 await expect(page.getByRole('region',{name:'Location search',exact:true})).toContainText('incomplete');await expect(page.getByRole('button',{name:'Select '+identity,exact:true})).toBeVisible();
 await info.attach('tile-detail-discovery-oracle',{body:JSON.stringify({source,detail,nearby}),contentType:'application/json'});
 // The source-backed partial postal sample displays its boundary, never a
 // fabricated complete-empty neighbour list.
 await openPIN(page,'560001');await expect(page.getByRole('status',{name:'Postal status',exact:true})).toContainText(/incomplete|part of/i);
 await expect(page.getByRole('heading',{name:/560001/})).toBeVisible();await expect(page.getByLabel('Postal page count')).toHaveCount(0);
 // Changing a stop calculates again and takes the old result away.
 const near=[['77.6285803','12.9408286'],['77.6291682','12.9384931']] as const;
 for(const [i,p] of near.entries())await typeStop(page,i+1,p[0],p[1]);
 await expect(summaryOf).toContainText('269 m');
 await page.getByRole('button',{name:'Add stop',exact:true}).click();await expect(summaryOf).toHaveCount(0);
 await typeStop(page,2,'77.62885','12.93965');await typeStop(page,3,...near[1]);await expect(directions).toHaveText(LABEL.directionsReady,{timeout:20000});
 await page.getByRole('button',{name:LABEL.steps,exact:true}).click();await expect(page.getByLabel(LABEL.selectedRouteInstructions,{exact:true}).getByRole('heading')).toHaveCount(2);await page.getByRole('button',{name:LABEL.backToRoutes,exact:true}).click();
 await page.getByRole('button',{name:'Remove stop 2',exact:true}).click();await expect(summaryOf).toContainText('269 m');
 // Hold an actual browser request at the transport boundary, then cancel it
 // through the rendered control; no application state is injected.
 let unblock!:()=>void;let started!:()=>void;const waiting=new Promise<void>(r=>unblock=r),entered=new Promise<void>(r=>started=r);
 await page.route('**/graph/directions',async r=>{started();await waiting;try{await r.abort();}catch{}});
 await typeStop(page,2,'77.62885','12.93965');await entered;await page.getByRole('button',{name:'Cancel directions',exact:true}).click();await expect(directions).toHaveText(COPY.route.cancelled);unblock();await page.unroute('**/graph/directions');
 // Reproducible transport outage, followed by a real native retry.
 await page.route('**/graph/directions',r=>r.fulfill({status:503,contentType:'application/json',headers:{'x-maps-fixture-fault':'transport-outage'},body:'{}'}));await typeStop(page,2,...near[1]);await expect(directions).toHaveText(COPY.route.mapsDown);await page.unroute('**/graph/directions');
 await page.getByRole('button',{name:LABEL.tryAgain,exact:true}).click();await expect(summaryOf).toContainText('269 m');
 await expect(page.getByRole('status',{name:'Map version status',exact:true})).toHaveCount(0);
 await typeStop(page,2,process.env.MAPS_COUNTRY_ROUTING==='1'?'120':'78',near[1][1]);await expect(directions).toHaveText(COPY.route.outside);await expect(summaryOf).toHaveCount(0);
 await typeStop(page,2,...near[1]);await expect(summaryOf).toContainText('269 m');
 if(secure){expect(await page.evaluate(()=>window.isSecureContext)).toBe(true);expect(insecure).toEqual([]);if(info.project.name.includes('emulated')){const current=page.viewportSize()!;await page.setViewportSize({width:current.height,height:current.width});await expect(state(page)).toHaveText('Dark map ready.');await page.setViewportSize(current);await expect.poll(async()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),{timeout:5000}).toBe(true);await info.attach('emulated-layout',{body:JSON.stringify(await page.evaluate(()=>({viewport:innerWidth,documentWidth:document.documentElement.scrollWidth}))),contentType:'application/json'});}}
 if(secure)await settleAudit();
 const contexts=pins(audit);expect(contexts).toHaveLength(1);const pin=contexts[0];expect(pin.synthetic).toBe(false);
 const faults=audit.filter(r=>r.headers['x-maps-fixture-fault']==='transport-outage');if(secure){expect(faults).toHaveLength(1);expect(faults[0].status).toBe(503);expect(faults[0].body).toBe('{}');}
 const data=audit.filter(r=>r.url.includes('/v1/sets/')&&r.headers['x-maps-fixture-fault']!=='transport-outage');for(const r of data){expect(r.headers['x-maps-release']).toBe(pin.release);expect(r.headers['x-maps-contract']).toBe('1');}
 if(secure)for(const r of data.filter(r=>r.status===304)){expect(r.bytes).toBe(0);const initial=data.find(v=>v.url===r.url&&v.status===200&&v.bytes>0);expect(initial).toBeDefined();expect(r.headers.etag).toBe(initial.headers.etag);}
 expect(data.some(r=>/\/\d+\/\d+\/\d+\.pbf$/.test(r.url)&&r.status===200&&r.bytes>0)).toBe(true);
 const direction=JSON.parse(data.find(r=>r.url.endsWith('/graph/directions')&&r.status===200)!.body);expect(direction.alternatives_supported).toBe(false);expect(direction.routes[0].requested_locations).toEqual([{lon:77.5837775,lat:12.9309193},{lon:77.5857517,lat:12.9235041}]);expect(direction.routes[0].edge_walks.flat().length).toBeGreaterThan(1);
 await page.screenshot({path:info.outputPath('functional-regional-map.png'),animations:'disabled',scale:'css'});
});
