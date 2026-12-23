import {expect} from '@playwright/test';
import {bengaluruSummary} from './route-oracle';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {test,state,color,pins} from '../releasepool/workspace-fixture';
import {chooseStyle,openLevel} from '../shell';
const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,base=process.env.MAPS_POOL_UI_BASE!;
const qaURL=new URL('../../../evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-country-archive-qa.json',import.meta.url);
const qa=JSON.parse(readFileSync(qaURL,'utf8')),index=readFileSync(new URL(qaURL.href+'.tile-index.bin'));
expect(createHash('sha256').update(index).digest('hex')).toBe(qa.tile_index_sha256);
function expectedTile(z:number,x:number,y:number):string{
 const key=Buffer.alloc(12);key.writeUInt32BE(z);key.writeUInt32BE(x,4);key.writeUInt32BE(y,8);let lo=0,hi=index.length/44;
 while(lo<hi){const mid=Math.floor((lo+hi)/2),order=Buffer.compare(index.subarray(mid*44,mid*44+12),key);if(order<0)lo=mid+1;else hi=mid;}
 expect(index.subarray(lo*44,lo*44+12).equals(key)).toBe(true);return index.subarray(lo*44+12,lo*44+44).toString('hex');
}
test('India basemap lives in the feature workspace with separate regional service coverage',async({page,audit,settleAudit},info)=>{
 const tiles:{path:string;sha256:string}[]=[];
 await page.route('**/public/**',async route=>{
  const request=route.request(),url=new URL(request.url());expect(url.origin).toBe(origin);
  const match=new RegExp('^/public/'+qa.archive_sha256+'/(\\d+)/(\\d+)/(\\d+)\\.pbf$').exec(url.pathname);
  if(!match)return route.continue();
  const headers=await request.allHeaders();expect(headers.cookie).toBeUndefined();expect(headers.authorization).toBeUndefined();
  const response=await route.fetch({maxRedirects:0});const body=await response.body();expect(body.length).toBeLessThanOrEqual(8*1024*1024);
  if(response.status()===200){const sha=createHash('sha256').update(body).digest('hex');expect(sha).toBe(expectedTile(...match.slice(1).map(Number) as [number,number,number]));tiles.push({path:url.pathname,sha256:sha});}
  else expect([204,304]).toContain(response.status());
  await route.fulfill({response,body});
 });
 await page.goto(origin+base);
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:45000});
 await expect(page.getByLabel('Map coverage',{exact:true})).toHaveValue('india');
 await expect(page.getByLabel('India basemap scope',{exact:true})).toContainText('1,816');
 await expect(page.getByRole('status',{name:'Map version status',exact:true})).toContainText(process.env.MAPS_COUNTRY_ROUTING==='1'?'source-guarded development directions':'Bengaluru service region');
 await expect(page.locator('.maplibregl-ctrl-attrib')).toContainText('OpenStreetMap contributors');
 await page.screenshot({path:info.outputPath('india-feature-workspace.png'),animations:'disabled'});
 const lon=72.8777,lat=19.076,x=Math.floor((lon+180)/360*16384),y=Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*16384);
 const response=page.waitForResponse(r=>r.url().endsWith(`/14/${x}/${y}.pbf`)&&r.status()===200);
 await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill(String(lon));await page.getByLabel('Latitude',{exact:true}).fill(String(lat));await page.getByRole('button',{name:'Show coordinate',exact:true}).click();await response;
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:45000});
 await expect(page.getByLabel('Map view',{exact:true})).toContainText('72.877700, 19.076000');
 await page.getByRole('button',{name:'In this view',exact:true}).click();const first=page.getByLabel('Visible public features').getByRole('button').first();await expect(first).toBeVisible();await first.click();
 await expect(page.getByRole('region',{name:'Feature inspector',exact:true})).toContainText(qa.archive_sha256);
 await expect(page.getByRole('region',{name:'Feature inspector',exact:true})).toContainText('not yet indexed');await openLevel(page,'results');await expect(page.getByRole('button',{name:'Load source detail',exact:true})).toHaveCount(0);
 await openLevel(page,'home');await page.getByRole('button',{name:'Share',exact:true}).click();const link=await page.getByLabel('Public view link',{exact:true}).inputValue();expect(new URL(link).searchParams.get('map_scope')).toBe('india');
 await chooseStyle(page,'Dark');await expect(state(page)).toHaveText('Dark map ready.',{timeout:45000});
 await page.getByLabel('Map coverage',{exact:true}).selectOption('regional');await expect(state(page)).toHaveText('Dark map ready.',{timeout:45000});
 // A first calculation must not require a separate capability-check ritual.
 // Editing during that explicit check must also leave a usable Calculate action.
 const userStops=[['77.584228811907','12.975034506162'],['77.591809317604','12.977377374277']];
 for(let i=0;i<2;i++){await openLevel(page,'directions');await page.getByLabel('Stop '+(i+1)+' longitude',{exact:true}).fill(userStops[i][0]);await page.getByLabel('Stop '+(i+1)+' latitude',{exact:true}).fill(userStops[i][1]);}
 await expect(page.getByRole('button',{name:'Calculate directions',exact:true})).toBeEnabled();
 let releaseCapability!:()=>void,enteredCapability!:()=>void,finishedCapability!:()=>void;
 const capabilityHeld=new Promise<void>(r=>releaseCapability=r),capabilityEntered=new Promise<void>(r=>enteredCapability=r),capabilityFinished=new Promise<void>(r=>finishedCapability=r);
 await page.route('**/graph/capabilities',async r=>{enteredCapability();await capabilityHeld;try{await r.abort();}catch{}finally{finishedCapability();}});
 await page.getByRole('button',{name:'Check routing availability',exact:true}).click();await capabilityEntered;
 await page.getByLabel('Stop 1 longitude',{exact:true}).fill('77.5842');await page.getByLabel('Stop 1 longitude',{exact:true}).fill(userStops[0][0]);
 await expect(page.getByRole('button',{name:'Calculate directions',exact:true})).toBeEnabled();releaseCapability();await capabilityFinished;await page.unroute('**/graph/capabilities');
 await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.');
 await expect(page.getByLabel('Selected route summary')).toContainText(process.env.MAPS_COUNTRY_ROUTING==='1'?'905 m':'m');
 await expect.poll(()=>color(page,[104,69,192]),{timeout:10000}).toBeGreaterThan(25);
 await page.getByRole('button',{name:'Add stop',exact:true}).click();await expect(page.getByLabel('Stop 2 longitude',{exact:true})).toBeFocused();
 await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('New stop added.');await expect(page.getByLabel('Selected route summary')).toHaveCount(0);
 let blankStopRequests=0;const countRequest=(r:any)=>{if(r.url().endsWith('/graph/directions'))blankStopRequests++;};page.on('request',countRequest);
 await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Stop 2 needs a longitude and latitude.');expect(blankStopRequests).toBe(0);page.off('request',countRequest);
 await page.getByLabel('Stop 2 longitude',{exact:true}).fill('77.590013');await page.getByLabel('Stop 2 latitude',{exact:true}).fill('12.977338');
 await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.',{timeout:process.env.MAPS_COUNTRY_ROUTING==='1'?22000:8000});await expect(page.getByLabel('Selected route instructions')).toContainText('Leg 2');await settleAudit();
 const addedStopRoute=JSON.parse(audit.filter(r=>r.url.endsWith('/graph/directions')&&r.status===200).at(-1)!.body).routes[0];
 expect(addedStopRoute.requested_locations).toEqual([{lon:Number(userStops[0][0]),lat:Number(userStops[0][1])},{lon:77.590013,lat:12.977338},{lon:Number(userStops[1][0]),lat:Number(userStops[1][1])}]);expect(addedStopRoute.legs).toHaveLength(2);expect(addedStopRoute.distance_m).toBeGreaterThan(800);expect(addedStopRoute.distance_m).toBeLessThan(2500);
 await expect.poll(()=>color(page,[104,69,192]),{timeout:10000}).toBeGreaterThan(25);await page.screenshot({path:info.outputPath('user-added-stop-route.png'),animations:'disabled'});
 await page.getByRole('button',{name:'Remove stop 2',exact:true}).click();
 await openLevel(page,'results');await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Canara Bank Jayanagar');await page.getByRole('button',{name:'Search places',exact:true}).click();await page.getByRole('button',{name:'Select osm:node:307414664',exact:true}).click();await page.getByRole('button',{name:'Use as start',exact:true}).click();
 await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Shanti Hospital');await page.getByRole('button',{name:'Search places',exact:true}).click();await page.getByRole('button',{name:'Select osm:node:303924572',exact:true}).click();await page.getByRole('button',{name:'Use as destination',exact:true}).click();
 await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await bengaluruSummary(page,audit,settleAudit);
 await openLevel(page,'layers');await page.getByLabel('Map coverage',{exact:true}).selectOption('india');await expect(state(page)).toHaveText('Dark map ready.',{timeout:45000});await bengaluruSummary(page,audit,settleAudit);
 if(process.env.MAPS_COUNTRY_ROUTING==='1'){
  const corpus=JSON.parse(readFileSync(new URL('../../../evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples/native-id-filter-first/corpus.json',import.meta.url),'utf8'));
  const sample=corpus.cases.find((c:any)=>c.id==='mumbai_auto');
  for(let i=0;i<2;i++){await openLevel(page,'directions');await page.getByLabel('Stop '+(i+1)+' longitude',{exact:true}).fill(String(sample.locations[i].lon));await page.getByLabel('Stop '+(i+1)+' latitude',{exact:true}).fill(String(sample.locations[i].lat));}
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.');await expect(page.getByLabel('Selected route summary')).toContainText('39 m');
  await expect(page.getByLabel('India basemap scope',{exact:true})).toContainText('Directions use the India development graph');
  await chooseStyle(page,'Light');await expect(state(page)).toHaveText('Streets map ready.',{timeout:45000});await expect(page.getByLabel('Selected route summary')).toContainText('39 m');
  await chooseStyle(page,'Dark');await expect(state(page)).toHaveText('Dark map ready.',{timeout:45000});await expect(page.getByLabel('Selected route summary')).toContainText('39 m');
  const delhi=corpus.cases.find((c:any)=>c.id==='delhi_auto').locations[0];
  for(const [i,point] of [[0,delhi],[1,{lon:77.5857517,lat:12.9235041}]] as const){await openLevel(page,'directions');await page.getByLabel('Stop '+(i+1)+' longitude',{exact:true}).fill(String(point.lon));await page.getByLabel('Stop '+(i+1)+' latitude',{exact:true}).fill(String(point.lat));}
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.',{timeout:22000});await settleAudit();
  const interstate=JSON.parse(audit.filter(r=>r.url.endsWith('/graph/directions')&&r.status===200).at(-1)!.body).routes[0];expect(interstate.distance_m).toBeGreaterThan(1800000);expect(interstate.distance_m).toBeLessThan(3000000);expect(interstate.legs[0].coordinates.length).toBeGreaterThan(1000);expect(interstate.edge_walks[0].length).toBeGreaterThan(1000);await expect(page.getByLabel('Selected route summary')).toContainText((interstate.distance_m/1000).toFixed(2)+' km');
  await expect.poll(()=>color(page,[104,69,192]),{timeout:15000}).toBeGreaterThan(25);
  await page.screenshot({path:info.outputPath('delhi-bengaluru-directions.png'),animations:'disabled'});
  // The longer user-requested interstate route exercises the country display
  // budget through real controls, beyond the existing Delhi-Bengaluru case.
  const kanyakumari={lon:77.5385,lat:8.0883};
  await page.getByLabel('Stop 2 longitude',{exact:true}).fill(String(kanyakumari.lon));await page.getByLabel('Stop 2 latitude',{exact:true}).fill(String(kanyakumari.lat));
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.',{timeout:22000});await settleAudit();
  const longRoute=JSON.parse(audit.filter(r=>r.url.endsWith('/graph/directions')&&r.status===200).at(-1)!.body).routes[0];
  expect(longRoute.requested_locations).toEqual([delhi,kanyakumari]);expect(longRoute.distance_m).toBeGreaterThan(2400000);expect(longRoute.distance_m).toBeLessThan(3500000);expect(longRoute.coverage_validated).toBe(true);expect(longRoute.legs[0].coordinates.length).toBeGreaterThan(20000);expect(longRoute.legs[0].coordinates.length).toBeLessThanOrEqual(32000);
  await expect(page.getByLabel('Selected route summary')).toContainText((longRoute.distance_m/1000).toFixed(2)+' km');await expect.poll(()=>color(page,[104,69,192]),{timeout:15000}).toBeGreaterThan(25);
  await page.screenshot({path:info.outputPath('delhi-kanyakumari-directions.png'),animations:'disabled'});
  // User-reported Bengaluru stops: the destination's original OSM service
  // road is access=private/foot=private. Refuse it clearly, without changing the
  // requested stops, then allow the user's explicit nearby public-road choice.
  for(const [i,point] of [[0,{lon:77.58762972945192,lat:12.978697747611108}],[1,{lon:77.59269100063199,lat:12.969166009813875}]] as const){await page.getByLabel('Stop '+(i+1)+' longitude',{exact:true}).fill(String(point.lon));await page.getByLabel('Stop '+(i+1)+' latitude',{exact:true}).fill(String(point.lat));}
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Mapped access restrictions block this route.');await expect(page.getByLabel('Selected route summary')).toHaveCount(0);await expect(page.getByLabel('Stop 2 longitude',{exact:true})).toHaveValue('77.59269100063199');await expect(page.getByLabel('Stop 2 latitude',{exact:true})).toHaveValue('12.969166009813875');
  // Exact reported origin: original ways1095879532/1313226339 are private.
  // Refuse the real car request and retain every coordinate for an explicit edit.
  const restrictedStops=[['77.57751899974647','12.979916367530365'],['79.0898756902265','13.756426448082706']];
  for(let i=0;i<2;i++){await page.getByLabel('Stop '+(i+1)+' longitude',{exact:true}).fill(restrictedStops[i][0]);await page.getByLabel('Stop '+(i+1)+' latitude',{exact:true}).fill(restrictedStops[i][1]);}
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Mapped access restrictions block this route.',{timeout:22000});await expect(page.getByLabel('Selected route summary')).toHaveCount(0);
  for(let i=0;i<2;i++){await expect(page.getByLabel('Stop '+(i+1)+' longitude',{exact:true})).toHaveValue(restrictedStops[i][0]);await expect(page.getByLabel('Stop '+(i+1)+' latitude',{exact:true})).toHaveValue(restrictedStops[i][1]);}
  await page.getByLabel('Stop 1 longitude',{exact:true}).fill('77.58762972945192');await page.getByLabel('Stop 1 latitude',{exact:true}).fill('12.978697747611108');
  await page.getByLabel('Stop 2 longitude',{exact:true}).fill('77.591891');await page.getByLabel('Stop 2 latitude',{exact:true}).fill('12.970340');await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.');await settleAudit();
  const publicRoad=JSON.parse(audit.filter(r=>r.url.endsWith('/graph/directions')&&r.status===200).at(-1)!.body).routes[0];expect(publicRoad.requested_locations).toEqual([{lon:77.58762972945192,lat:12.978697747611108},{lon:77.591891,lat:12.970340}]);expect(publicRoad.distance_m).toBeGreaterThan(2000);expect(publicRoad.distance_m).toBeLessThan(5000);await expect.poll(()=>color(page,[104,69,192]),{timeout:15000}).toBeGreaterThan(25);
  // HTTP fault injection verifies rendered presentation/retry only. Native
  // provider outage/restart acceptance is owned by the separate recovery suite.
  const failurePin=audit.filter(r=>r.url.endsWith('/graph/directions')&&r.status===200).at(-1)!.headers['x-maps-release'];
  await page.route('**/graph/directions',r=>r.fulfill({status:503,contentType:'application/json',headers:{'X-Maps-Release':failurePin,'X-Maps-Contract':'1'},body:JSON.stringify({error:{code:'RELEASE_UNAVAILABLE'}})}));
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toHaveText('Map services are temporarily unavailable. Wait a moment, then calculate again.');await expect(page.getByLabel('Selected route summary')).toHaveCount(0);
  await expect(page.getByLabel('Stop 1 longitude',{exact:true})).toHaveValue('77.58762972945192');await expect(page.getByLabel('Stop 2 longitude',{exact:true})).toHaveValue('77.591891');
  await page.unroute('**/graph/directions');await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.');await expect(page.getByLabel('Selected route summary')).toContainText((publicRoad.distance_m/1000).toFixed(2)+' km');await expect.poll(()=>color(page,[104,69,192]),{timeout:15000}).toBeGreaterThan(25);
  await page.getByLabel('Stop 2 longitude',{exact:true}).fill('120');await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('leaves supported coverage');
 }else{
 await page.getByLabel('Stop 2 longitude',{exact:true}).fill('72.8777');await page.getByLabel('Stop 2 latitude',{exact:true}).fill('19.076');await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('leaves supported coverage');
 }

 expect(tiles.length).toBeGreaterThan(5);await info.attach('country-native-tile-identities',{body:JSON.stringify({archive:qa.archive_sha256,tiles}),contentType:'application/json'});
 const contexts=pins(audit);expect(contexts).toHaveLength(1);const pin=contexts[0];for(const row of audit.filter(r=>r.url.includes('/v1/sets/')))expect(row.headers['x-maps-release']).toBe(pin.release);
 await page.screenshot({path:info.outputPath('india-workspace-dark.png'),animations:'disabled'});
});

// Distinct source/PIN contract, separate from the already bounded long-route journey.
if(process.env.MAPS_COMPACT_PLACES==='1')test('country settlement and selected PIN directory keep source points and missing boundaries explicit',async({page,audit,settleAudit},info)=>{
 const options=(await (await page.request.get(origin+base+'api/v1/release/bootstrap')).json()).search_options;
 expect(options.search_kind).toBe('named_settlement_points');
 await page.goto(origin+base);await expect(state(page)).toHaveText('Streets map ready.',{timeout:45000});
 const input=page.getByLabel('Place, address, PIN or coordinate',{exact:true});
 await input.fill('Mumbai');await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();
 await page.getByRole('button',{name:'Select osm:node:16173235',exact:true}).click();
 await expect(page.getByLabel('Selected search detail')).toContainText('Mumbai');
 await page.getByRole('button',{name:'Use as destination',exact:true}).click();
 await expect(page.getByLabel('Stop 2 longitude',{exact:true})).toHaveValue('72.8692035');
 await expect(page.getByLabel('Stop 2 latitude',{exact:true})).toHaveValue('19.054999');
 await settleAudit();const found=JSON.parse(audit.filter(r=>r.url.includes('/search/features/osm:node:16173235')&&r.status===200).at(-1)!.body);
 expect(found.features[0].geometry).toEqual({type:'Point',coordinates:[72.8692035,19.054999]});expect(found.release.source_sha256).toBe(qa.source_sha256);expect(found.interpretation.address_verified).toBe(false);expect(found.exhaustive).toBe(false);
 // Ordinary public links exercise real absent/stale source details. The absent
 // ID is not described as a known deletion; no API response is substituted.
 const sourceLink=new URL(origin+base);sourceLink.searchParams.set('feature','osm:node:9223372036854775807');sourceLink.searchParams.set('search_release',found.release.release_id);sourceLink.searchParams.set('index',found.release.index_release);
 await page.goto(sourceLink.href);await expect(state(page)).toHaveText('Streets map ready.',{timeout:45000});
 await expect(page.getByRole('status',{name:'Search status',exact:true})).toHaveText('This source feature is unavailable in this search index. Select another feature.');
 await expect(page.getByLabel('Selected search detail')).toHaveCount(0);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);
 await settleAudit();const missing=audit.filter(r=>r.url.includes('/search/features/osm:node:9223372036854775807')).at(-1)!;
 expect(missing.status).toBe(404);expect(JSON.parse(missing.body)).toEqual({error:{code:'FEATURE_UNAVAILABLE',message:'The regional request could not be completed.'}});
 sourceLink.searchParams.set('feature','osm:node:16173235');sourceLink.searchParams.set('index','sha256:'+'f'.repeat(64));
 await page.goto(sourceLink.href);await expect(state(page)).toHaveText('Streets map ready.',{timeout:45000});
 await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('release changed');await expect(page.getByLabel('Selected search detail')).toHaveCount(0);
 await input.fill('Mumbai');await page.getByRole('button',{name:'Search places',exact:true}).click();await page.getByRole('button',{name:'Select osm:node:16173235',exact:true}).click();
 await expect(page.getByLabel('Selected search detail')).toContainText('Mumbai');
 await input.fill('pin:110001');await page.getByRole('button',{name:'Search places',exact:true}).click();
 await expect(page.getByLabel('Search PIN result',{exact:true})).toContainText('IN:110001');
 if(process.env.MAPS_POSTAL_GEOMETRY==='1'){
  await page.getByRole('button',{name:'Explore PIN boundary',exact:true}).click();
  await expect(page.getByRole('heading',{name:'PIN 110001',exact:true})).toBeVisible();
  await openLevel(page,'pin-code');await expect(page.getByRole('status',{name:'Postal status',exact:true})).toContainText('coverage is incomplete');
  await settleAudit();const boundary=JSON.parse(audit.filter(r=>r.url.includes('/postal/110001/geometry?')&&r.status===200).at(-1)!.body);
  const oracle=JSON.parse(readFileSync(new URL('../../../evidence/P01/postal-inspection/20261019T085855.244526Z/0-index.json',import.meta.url),'utf8')).find((r:any)=>r.pin==='110001');
  expect(createHash('sha256').update(JSON.stringify({coordinates:boundary.geometry.coordinates,type:boundary.geometry.type})).digest('hex')).toBe(oracle.geometry_sha256);
  await expect.poll(()=>color(page,[35,71,160]),{timeout:12000}).toBeGreaterThan(25);
  await chooseStyle(page,'Dark');await expect(state(page)).toHaveText('Dark map ready.',{timeout:45000});
  await expect.poll(()=>color(page,[35,71,160]),{timeout:12000}).toBeGreaterThan(25);
  await expect(page.getByRole('list',{name:'Postal neighbours',exact:true})).toHaveCount(0);
  await page.screenshot({path:info.outputPath('original-delhi-pin-boundary.png'),animations:'disabled'});
 }else await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('boundary is unavailable');
 await expect(page.getByRole('list',{name:'PIN offices',exact:true})).toContainText('New Delhi GPO');
 await expect(page.getByLabel('PIN source',{exact:true})).toHaveText('Selected postal office directory · source review pending; coverage unverified.');
 if(process.env.MAPS_POSTAL_GEOMETRY!=='1')await expect(page.getByRole('button',{name:'Explore PIN boundary',exact:true})).toHaveCount(0);
 await input.fill('pin:000000');await openLevel(page,'results');await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('unknown');await expect(page.getByLabel('Search PIN result',{exact:true})).toHaveCount(0);
 await input.fill('pin:560001');await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('button',{name:'Explore PIN boundary',exact:true})).toBeVisible();
 await page.screenshot({path:info.outputPath('country-place-and-pin.png'),animations:'disabled'});
});
