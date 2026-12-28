import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {chooseStyle,dropPinAt,freeCentre,markedPixels,openLevel,pinned,rebuildMap,searchField as input,searchFor,stopField,title,typeStop} from '../shell';
const url=process.env.MAPS_ASSET_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!;
const test=base.extend<{audit:{rows:any[];pending:Promise<unknown>[]}}>({audit:[async({page,context,browser},use,info)=>{
 const rows:any[]=[],pending:Promise<unknown>[]=[],errors:string[]=[],consoleLog:any[]=[],network:any[]=[];
 await context.addCookies([{name:'search_private_canary',value:'owned',url,secure:true,httpOnly:true}]);
 await context.route('**/*',async route=>{
  if(![new URL(url).origin,origin].includes(new URL(route.request().url()).origin)){errors.push('External request');await route.abort();return;}
  // Chromium can discard the DevTools body after the application consumes its
  // stream, even when capture starts at response headers. Observe the actual
  // forwarded native directions bytes before delivery, preserving this request,
  // response and all endpoint/cookie assertions. No fixture body is substituted.
  if(new URL(route.request().url()).pathname.endsWith('/graph/directions')){
   const headers=await route.request().allHeaders();if(headers.cookie?.includes('search_private_canary'))errors.push('Public API sent cookie');
   const response=await route.fetch();rows.push({url:route.request().url(),status:response.status(),body:await response.json(),capture:'forwarded_native_response'});await route.fulfill({response});return;
  }
  await route.continue();
 });
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>consoleLog.push({type:m.type(),text:m.text()}));page.on('requestfailed',r=>network.push({url:r.url(),failure:r.failure()}));
 // Start body capture at response headers, as in the directions inventory.
 // A delivered fetch can lack a later requestfinished event in Chromium.
 // Retain parse/capture failures and the same cookie and response assertions.
 page.on('response',r=>{network.push({url:r.url(),status:r.status()});if(!/\/sets\/[a-f0-9]{64}\/(search|graph)\//.test(r.url())||new URL(r.url()).pathname.endsWith('/graph/directions'))return;const task=(async()=>{const headers=await r.request().allHeaders();if(headers.cookie?.includes('search_private_canary'))errors.push('Public API sent cookie');try{rows.push({url:r.url(),status:r.status(),body:await r.json()});}catch(e){network.push({url:r.url(),capture_failure:String(e)});}})();pending.push(task);});
 await use({rows,pending});await Promise.all(pending);await fs.mkdir(info.outputDir,{recursive:true});await fs.writeFile(info.outputPath('diagnostics.json'),JSON.stringify({browser:browser.version(),rows,errors,network,console:consoleLog},null,2));if(!page.isClosed())await page.screenshot({path:info.outputPath('final.png'),fullPage:true,animations:'disabled',timeout:30000});expect(errors).toEqual([]);
 },{auto:true}]});
const status=(p:Page)=>p.getByRole('status',{name:'Search status'});
const results=(p:Page)=>p.getByRole('list',{name:'Search results'});
async function open(p:Page){await p.goto(url);await expect(p.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});}
async function search(p:Page,q:string){await searchFor(p,q);await expect(status(p)).not.toHaveText('Searching…');}
async function choose(p:Page,id:string){await p.getByRole('button',{name:'Select '+id,exact:true}).click();await expect(p.getByLabel('Selected search detail')).toContainText(id);}
/** The message on the map and the search are both in the window, one beside or below the other. */
const clear=(p:Page)=>expect.poll(()=>p.evaluate(()=>{const [a,b]=['.map-toast','.search-bar'].map(name=>document.querySelector(name)!.getBoundingClientRect());return a.height>0&&a.top>=0&&a.bottom<=innerHeight&&(a.top>=b.bottom||b.top>=a.bottom||a.left>=b.right||b.left>=a.right);})).toBe(true);
const button=(p:Page,name:string)=>p.getByRole('button',{name,exact:true});
/** A place found by a search offers the way to it; swapping the stops starts the route there instead. */
async function startFrom(p:Page){await button(p,LABEL.directionsToHere).click();await button(p,LABEL.swapStartAndDestination).click();}
/** The link to the view shown: on the account level, or on Layers where the page has no account. */
async function share(p:Page){await openLevel(p,'home');await openLevel(p,await p.getByRole('button',{name:/^Account/}).count()?'account':'layers');await p.getByRole('button',{name:'Share',exact:true}).click();return p.getByLabel('Public view link',{exact:true}).inputValue();}
/** Directions calculate as soon as both ends are known. */
const ready=(p:Page)=>expect(p.getByRole('status',{name:'Directions status'})).toHaveText('Directions ready.');

test('same-name state context and one-edit typo require explicit selection',async({page,audit},info)=>{
 await open(page);
 for(const [query,ids,states] of [
  ['Shared Fixture Locality',['801','802'],['Southern Fixture State','Northern Fixture State']],
  ['Shared Fixture Localty',['801','802'],['Southern Fixture State','Northern Fixture State']],
  ['Shared Fixture Locality, Northern Fixture State',['802'],['Northern Fixture State']],
  ['Shared Fixture Locality, Southern Fixture State',['801'],['Southern Fixture State']],
 ] as const){
  await search(page,query);await expect(results(page).getByRole('button')).toHaveCount(ids.length);
  for(let i=0;i<ids.length;i++){const row=results(page).getByRole('button').nth(i);await expect(row).toHaveAttribute('aria-label','Select osm:node:'+ids[i]);await expect(row).toContainText(states[i]);}
  await expect(page.getByLabel('Selected search detail')).toHaveCount(0);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);
  await page.getByText(LABEL.aboutTheseResults,{exact:true}).click();await expect(page.getByText(LABEL.confidenceUnassessedAmbiguityUnresolved,{exact:true})).toBeVisible();
  await expect(page.getByRole('region',{name:'Location search'})).toContainText('not admitted for production');
 }
 await search(page,'Shared Fixture Localty');await choose(page,'osm:node:802');await expect(page.getByLabel('Selected search detail')).toContainText('Northern Fixture State');
 await Promise.all(audit.pending);const observations=audit.rows.filter(r=>r.url.includes('/search?'));
 expect(observations.length).toBeGreaterThanOrEqual(5);
 for(const row of observations){expect(row.body.ranking_policy).toBe('english-source-one-edit-v1');expect(row.body.interpretation.ambiguity).toBe('not_resolved');expect(row.body.interpretation.confidence).toBe('unassessed');}
 await fs.writeFile(info.outputPath('same-name-browser.json'),JSON.stringify(observations,null,2));
});
test('submit suggestions choose the second same-name point and route preserves its identity',async({page,audit})=>{
 await open(page);await openLevel(page,'search');await input(page).fill('Twin Stop');await expect(results(page)).toHaveCount(0);await input(page).press('Enter');await expect(results(page).getByRole('button')).toHaveCount(2);await choose(page,'osm:node:9102');await expect(page.getByLabel('Selected search detail')).toContainText('Latitude, longitude: 12.97, 77.602');await startFrom(page);await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('Twin Stop · osm:node:9102');
 await search(page,'lonlat:77.608,12.97');await button(page,'Directions to here').click();await ready(page);await expect.poll(async()=>{await Promise.all([...audit.pending]);return audit.rows.filter(r=>r.body.routes).length;}).toBe(1);const r=audit.rows.filter(r=>r.body.routes).at(-1).body.routes[0];expect(r.requested_locations).toEqual([{lon:77.602,lat:12.97},{lon:77.608,lat:12.97}]);await expect(page.getByLabel('Route endpoint snapping')).toContainText('requested 77.602, 12.97');
 await search(page,'Meridian Test Cafe');await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:9102');await openLevel(page,'directions');await button(page,LABEL.swapStartAndDestination).click();await expect(page.getByLabel('Stop 2 source',{exact:true})).toContainText('osm:node:9102');await typeStop(page,2,'77.603','12.97');await expect(page.getByLabel('Stop 2 source',{exact:true})).toContainText('· coordinate');await expect(page.getByLabel('Stop 2 source',{exact:true})).not.toContainText('9102');expect(page.url()).toBe(url);const safe=await share(page);expect(safe).not.toMatch(/Twin|9102|query|endpoint/);await page.goto(safe);await openLevel(page,'search');await expect(input(page)).toHaveValue('');await openLevel(page,'directions');for(const n of [1,2]){await expect(stopField(page,n)).toHaveValue('');await expect(page.getByLabel('Stop '+n+' source',{exact:true})).toHaveCount(0);}
});
test('stale success failure query edits and cancellation cannot replace the current results',async({page,context})=>{
 await open(page);let release!:()=>void,held=false;const barrier=new Promise<void>(r=>release=r);let first=true;
 await context.route('**/search/search?*',async route=>{if(!first){await route.continue();return;}first=false;const response=await route.fetch();held=true;await barrier;await route.fulfill({response}).catch(()=>{});});
 await openLevel(page,'search');await input(page).fill('Twin Stop');await input(page).press('Enter');await expect.poll(()=>held).toBe(true);await search(page,'Meridian Test Library');await expect(button(page,'Select osm:node:102')).toBeVisible();await choose(page,'osm:node:102');await startFrom(page);release();await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:102');await openLevel(page,'search');await expect(results(page)).not.toContainText('Twin Stop');await context.unroute('**/search/search?*');
 let fail!:()=>void,pending=false;const wait=new Promise<void>(r=>fail=r);first=true;await context.route('**/search/search?*',async route=>{if(!first){await route.continue();return;}first=false;pending=true;await wait;await route.fulfill({status:503,headers:pinned(route),json:{error:{code:'SEARCH_UNAVAILABLE'}}}).catch(()=>{});});await input(page).fill('Twin Stop');await input(page).press('Enter');await expect.poll(()=>pending).toBe(true);await search(page,'Meridian Test Library');fail();await expect(button(page,'Select osm:node:102')).toBeVisible();await input(page).fill('new query');await expect(results(page)).toHaveCount(0);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);
});
test('cancel reaches the owned HTTP boundary and subsequent native search recovers',async({page,context},info)=>{
 await open(page);await openLevel(page,'search');let once=true;const fixture=new URL('api/v1/search-fixture-status',url).href;const before=await (await context.request.get(fixture)).json();await context.route('**/search/search?*',async route=>{if(once){once=false;await route.continue({headers:{...route.request().headers(),'X-Owned-Delay':'cancel'}});}else await route.continue();});await input(page).fill('Twin Stop');await input(page).press('Enter');await expect.poll(async()=>{return (await (await context.request.get(fixture)).json()).holding;}).toBe(1);const cancelledAt=Date.now();await page.getByRole('button',{name:'Cancel search',exact:true}).click();await expect(status(page)).toHaveText(COPY.search.cancelled);await expect.poll(async()=>{return (await (await context.request.get(fixture)).json()).cancelled;}).toBeGreaterThan(before.cancelled);const elapsed=Date.now()-cancelledAt;expect(elapsed).toBeLessThan(5000);await search(page,'Twin Stop');await expect(results(page).getByRole('button')).toHaveCount(2);await fs.writeFile(info.outputPath('search-cancellation-budget.json'),JSON.stringify({elapsed_ms:elapsed,budget_ms:5000,before,after:await(await context.request.get(fixture)).json()},null,2));
});
test('PIN and coordinate states remain exact while advanced autocomplete stays unavailable',async({page,context})=>{
 await open(page);await search(page,'012345');await expect(page.getByLabel('Search PIN result')).toContainText('IN:012345');await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);await search(page,'012346');await expect(status(page)).toHaveText(COPY.search.pinNoBoundary);await search(page,'999999');await expect(status(page)).toHaveText(COPY.postal.unknown);await search(page,'1,2');await expect(status(page)).toHaveText(COPY.search.twoWays);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);await search(page,'lonlat:0,0');await expect(status(page)).toHaveText(COPY.search.coordinateOutside);await search(page,'latlon:12.98,77.6');await expect(page.getByLabel('Search route endpoint')).toContainText('77.6, 12.98');const res=await context.request.get(new URL('api/v1/autocomplete?q=Tw',url).href);expect(res.status()).toBe(404);
});
test('reverse and category queries keep uncertainty source details and manual location usable',async({page,context})=>{
 await open(page);await page.getByRole('button',{name:'Locate me',exact:true}).click();await expect(page.getByRole('status',{name:'Location status'})).not.toContainText('Waiting',{timeout:12000});
 // A reverse lookup is a dropped pin: its card names the nearest source places.
 await dropPinAt(page,'77.6','12.98');const address=page.getByRole('region',{name:'Address',exact:true});await expect(address.getByRole('button',{name:/^Select /})).toHaveCount(1);await expect(address).toContainText('address unverified');await search(page,'Meridian Test Cafe');await expect(button(page,'Select osm:node:101')).toBeVisible();await expect(page.getByRole('region',{name:'Location search'})).toContainText('not admitted for production');await choose(page,'osm:node:101');await expect(page.getByLabel('Selected search detail')).toContainText('Meridian Test Road');await expect.poll(()=>markedPixels(page)).toBeGreaterThan(15);await chooseStyle(page,'Dark');await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.',{timeout:25000});await expect.poll(()=>markedPixels(page)).toBeGreaterThan(15);await rebuildMap(page);await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.',{timeout:25000});await expect.poll(()=>markedPixels(page)).toBeGreaterThan(15);expect(page.url()).toBe(url);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('each location failure leaves nearby search reverse lookup and search to the keyboard with a centre typed by hand',async({page,context})=>{
 test.setTimeout(120000);
 // Only the browser's sensor is played; every request and answer is the page's own. Following a position would throw.
 await page.addInitScript(()=>{let calls=0;(window as any).sensorCalls=()=>calls;Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition:(_ok:PositionCallback,fail?:PositionErrorCallback)=>{calls++;fail?.({code:(window as any).sensorFailure,message:'owned sensor failure',PERMISSION_DENIED:1,POSITION_UNAVAILABLE:2,TIMEOUT:3});return calls;},clearWatch:()=>{}}});});
 const tracked:string[]=[];page.on('pageerror',e=>tracked.push(e.message));await open(page);expect(await page.evaluate(()=>(window as any).sensorCalls())).toBe(0);
 for(const [i,[code,message]] of ([[1,COPY.location.denied],[3,COPY.location.timedOut],[2,COPY.location.unavailable]] as const).entries()){
  await page.evaluate(code=>{(window as any).sensorFailure=code;},code);
  await expect(button(page,'Locate me')).toBeEnabled();await button(page,'Locate me').press('Enter');await expect.poll(()=>page.evaluate(()=>(window as any).sensorCalls())).toBe(i+1);await expect(page.getByRole('status',{name:'Location status'})).toHaveText(message,{timeout:15000});await expect(page.locator('.location-dot')).toHaveCount(0);expect(await page.evaluate(()=>(window as any).sensorCalls())).toBe(i+1);
  // The message stays readable and covers nothing of the search, while typing and once it is answered.
  await openLevel(page,'search');await input(page).fill('Mer');await clear(page);
  await searchFor(page,'lonlat:77.6,12.98');await expect(page.getByLabel('Map view')).toContainText('77.600000, 12.980000');
  await search(page,'Meridian Test Cafe');await expect(button(page,'Select osm:node:101')).toBeVisible();await clear(page);
  await button(page,'Select osm:node:101').press('Enter');await expect(page.getByLabel('Selected search detail')).toContainText('osm:node:101');
  await dropPinAt(page,'77.6','12.98');await expect(page.getByRole('region',{name:'Address',exact:true}).getByRole('button',{name:/^Select /})).toHaveCount(1);
  await search(page,'Twin Stop');await button(page,'Select osm:node:9102').press('Enter');await expect(page.getByLabel('Selected search detail')).toContainText('osm:node:9102');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 }
 expect(tracked).toEqual([]);
});
test('stale missing or malformed details never substitute another point or enable routing',async({page,context})=>{
 await open(page);await search(page,'Twin Stop');await context.route('**/features/osm:node:9102?*',async route=>{const response=await route.fetch();const body=await response.json();body.release.index_release='sha256:'+'f'.repeat(64);await route.fulfill({response,json:body});});await page.getByRole('button',{name:'Select osm:node:9102',exact:true}).click();await expect.poll(async()=>([COPY.search.inconsistent,COPY.search.resultChanged,COPY.search.releaseChanged] as (string|null)[]).includes(await status(page).textContent())).toBe(true);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);await context.unroute('**/features/osm:node:9102?*');
 await search(page,'Twin Stop');await context.route('**/features/osm:node:9102?*',route=>route.fulfill({status:404,headers:pinned(route),json:{error:{code:'FEATURE_NOT_FOUND'}}}));await page.getByRole('button',{name:'Select osm:node:9102',exact:true}).click();await expect(status(page)).toHaveText(COPY.search.gone);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);await context.unroute('**/features/osm:node:9102?*');
 await context.route('**/search/search?*',route=>route.fulfill({status:200,headers:pinned(route),json:{features:[null]}}));await search(page,'Twin Stop');await expect(status(page)).toHaveText(COPY.search.inconsistent);await expect(page.getByLabel('Search route endpoint')).toHaveCount(0);
});
test('outage empty hostile text and keyboard recovery do not retain old matches',async({page,context})=>{
 await open(page);await search(page,'Twin Stop');await context.route('**/search/search?*',async route=>{if(new URL(route.request().url()).searchParams.get('q')==='Twin Stop')await route.fulfill({status:503,headers:pinned(route),json:{error:{code:'SEARCH_UNAVAILABLE'}}});else await route.continue();});await input(page).press('Enter');await expect(status(page)).toHaveText(COPY.search.localUnavailable);await expect(results(page)).toHaveCount(0);await search(page,'012345');await expect(page.getByLabel('Search PIN result')).toContainText('012345');await context.unroute('**/search/search?*');await input(page).fill('Unlisted impossible place');await input(page).press('Enter');await expect(status(page)).toHaveText(COPY.search.none);await search(page,'<script>alert(1)</script>');await expect(status(page)).toHaveText(COPY.search.none);await input(page).fill('é'.repeat(65));await input(page).press('Enter');await expect(status(page)).toHaveText(COPY.search.tooLong);await search(page,'Twin Stop');await results(page).getByRole('button').nth(1).focus();await page.keyboard.press('Enter');await expect(page.getByLabel('Selected search detail')).toContainText('osm:node:9102');
});
test('map reverse picking clear and a share-safe reload keep query data out of URLs and storage',async({page})=>{
 await open(page);const at=await freeCentre(page);await page.mouse.click(at.x,at.y,{button:'right'});await expect(title(page)).toHaveText("What's here");await expect(page.getByRole('status',{name:'Address lookup status'})).not.toContainText('Looking up');await search(page,'Twin Stop');await choose(page,'osm:node:9102');await startFrom(page);await openLevel(page,'search');await button(page,'Clear search').click();await expect(results(page)).toHaveCount(0);await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:9102');// Recent searches stay on this device, in their one place (LiquidGlassMapsUX README, decision 6).
 expect(await page.evaluate(()=>JSON.stringify([Object.entries({...localStorage}).filter(([key])=>key!=='maps.recent-searches.v1'),{...sessionStorage}]))).not.toMatch(/Twin|9102/);await expect(page.getByRole('status',{name:'Map status'})).toContainText('map ready.');const link=await share(page);expect(link).not.toMatch(/Twin|9102|query|endpoint/);await page.goto(link);await openLevel(page,'search');await expect(input(page)).toHaveValue('');await openLevel(page,'directions');for(const n of [1,2]){await expect(stopField(page,n)).toHaveValue('');await expect(page.getByLabel('Stop '+n+' source',{exact:true})).toHaveCount(0);}expect(page.url()).toBe(link);
});

test('country membership cannot admit an outside result as a route endpoint',async({page,audit})=>{
 await open(page);await search(page,'Outside Test Cafe');await expect(results(page).getByRole('button')).toHaveCount(0);await expect(status(page)).toHaveText(COPY.search.none);
 // The public product does not expose a country override; country-scoped native
 // proof is retained by the same real Nominatim fixture before browser serving.
 const outside=await page.request.get(new URL('api/v1/features/osm:node:110',url).href);expect(outside.status()).toBe(422);expect((await outside.json()).error.code).toBe('OUT_OF_COVERAGE');
 await search(page,'Twin Stop');await choose(page,'osm:node:9102');await startFrom(page);await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:9102');
 await search(page,'lonlat:77.608,12.97');await button(page,'Directions to here').click();await ready(page);
 await expect.poll(async()=>{await Promise.all(audit.pending);return audit.rows.filter(r=>r.body.routes).length;}).toBe(1);
 const route=audit.rows.filter(r=>r.body.routes).at(-1).body.routes[0];expect(route.requested_locations).toEqual([{lon:77.602,lat:12.97},{lon:77.608,lat:12.97}]);
});
