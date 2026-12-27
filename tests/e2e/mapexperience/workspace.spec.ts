import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {chooseStyle,goHome,openHelp,openLevel,rest,searchField,title,zoomIn,rebuildMap} from '../shell';
const url=process.env.MAPS_ASSET_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!,inspectorFixture=process.env.MAPS_INSPECTOR_FIXTURE==='owned-disposable';
const test=base.extend<{audit:{requests:{url:string;status?:number}[];errors:string[]}}>({audit:[async({page,context,browser},use,info)=>{
 const audit={requests:[] as {url:string;status?:number}[],errors:[] as string[],console:[] as unknown[],unexpected:[] as string[]};
 const allowed=new Set([new URL(url).origin,origin]);
 await context.route('**/*',async route=>{if(!allowed.has(new URL(route.request().url()).origin)){audit.unexpected.push(route.request().url());await route.abort();}else await route.continue();});
 page.on('pageerror',e=>audit.errors.push(e.message));page.on('console',m=>audit.console.push({type:m.type(),text:m.text()}));page.on('response',r=>audit.requests.push({url:r.url(),status:r.status()}));page.on('requestfailed',r=>audit.console.push({request:r.url(),failure:r.failure()}));
 await use(audit);await fs.mkdir(info.outputDir,{recursive:true});const path=info.outputPath('diagnostics.json');await fs.writeFile(path,JSON.stringify({project:info.project.name,browser:browser.version(),...audit},null,2));await info.attach('diagnostics',{path,contentType:'application/json'});
 if(!page.isClosed())await page.screenshot({path:info.outputPath('final.png'),fullPage:true,timeout:30000});
 expect(audit.errors).toEqual([]);expect(audit.unexpected).toEqual([]);
 },{auto:true}]});
const status=(p:Page)=>p.getByRole('status',{name:'Map status'});
async function open(p:Page,query=''){await p.goto(url+query);await expect(status(p)).toHaveText('Streets map ready.',{timeout:25000});}
/** This fixture has no search service, so a visitor's way to an exact point is a link to it. */
async function point(p:Page,lon:string,lat:string){await open(p,`?lon=${lon}&lat=${lat}`);}
/** Where a linked centre is drawn while only the map and the search bar are there: the middle of what they leave free. */
async function linkCentre(p:Page){await rest(p);const size=p.viewportSize()!;return {x:size.width/2,y:size.width>=768?size.height/2:(84+size.height)/2};}
async function inView(p:Page){const help=await openHelp(p);await help.getByRole('button',{name:'In this view',exact:true}).click();return help;}
async function inspect(p:Page,ref:string){const help=await inView(p);await help.getByRole('button',{name:'Inspect '+ref,exact:true}).click();await expect(help).toHaveCount(0);}
async function ids(p:Page){const help=await inView(p),list=help.getByRole('list',{name:'Visible public features'});const found=await list.getByRole('button').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('aria-label')!.replace('Inspect ','')));await p.keyboard.press('Escape');await expect(help).toHaveCount(0);return found;}
/** The link to the view shown, from the account level. */
async function viewShare(p:Page){await openLevel(p,'account');return p.getByRole('region',{name:'Share this view'});}
test('public map renders and exact presentation filters agree with visible fixture references',async({page,audit})=>{
 await open(page);await point(page,'77.6','12.976');
 await expect.poll(()=>ids(page)).toContain('osm:way:1');
 expect(await ids(page)).toContain('osm:way:9007199254740993');
 await openLevel(page,'layers');await page.getByText('Highway classes',{exact:true}).click();await page.getByLabel('primary',{exact:true}).uncheck();
 await expect.poll(()=>ids(page)).not.toContain('osm:way:1');expect(await ids(page)).toContain('osm:way:9007199254740993');
 await openLevel(page,'layers');await page.getByLabel('Roads',{exact:true}).uncheck();await expect.poll(()=>ids(page)).not.toContain('osm:way:9007199254740993');
 await chooseStyle(page,'Dark');await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
 expect(await ids(page)).not.toContain('osm:way:1');await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();
 expect(audit.requests.some(r=>r.url.includes('/tiles/14/')&&r.status===200)).toBe(true);
 await expect(page.getByLabel('State',{exact:true})).toBeEnabled();await openLevel(page,'layers');await expect(page.getByRole('switch',{name:/My areas/})).toBeDisabled();
});
test('inspector preserves type-qualified IDs, exact release and unknown fields; map clicks select',async({page})=>{
 await open(page);await point(page,'77.616','12.977');await expect.poll(()=>ids(page)).toContain('osm:node:4');
 await inspect(page,'osm:node:4');const inspector=page.getByRole('region',{name:'Feature inspector'});
 // What the source does not name stays unknown, and no address line is made up.
 await expect(title(page)).toHaveText('Unknown name');await expect(inspector.locator('.place-address')).toHaveCount(0);
 await expect(inspector.locator('dd').filter({hasText:/^[a-f0-9]{64}$/})).toHaveCount(1);
 await goHome(page);await expect(inspector).toHaveCount(0);
 await point(page,'77.6','12.975');const at=await linkCentre(page);await page.mouse.click(at.x,at.y);
 await expect(inspector).toContainText('osm:way:1');
 await point(page,'77.588','12.976');await expect.poll(()=>ids(page)).toContain('osm:relation:1');await inspect(page,'osm:relation:1');await expect(inspector).toContainText('osm:relation:1');
});
test('coordinate precision, rejection, picking, z0 and z22 overzoom, scale and compass',async({page})=>{
 await open(page,'?bearing=40&lon=77.596123456789&lat=12.974987654321');
 // A typed coordinate is offered with every digit it was given, and one off the globe is not offered as a point.
 const offered=page.getByRole('option',{name:/longitude, latitude/});
 await openLevel(page,'search');await searchField(page).fill('lonlat:77.596123456789,12.974987654321');await expect(offered).toContainText('77.596123456789, 12.974987654321');
 for(const bad of ['NaN','181','Infinity']){await searchField(page).fill(`lonlat:${bad},12`);await expect(offered).toHaveCount(0);}
 await goHome(page);const at=await linkCentre(page);await page.mouse.click(at.x,at.y,{button:'right'});const card=page.getByRole('region',{name:'Coordinates'});await expect(card).toBeVisible();const [pickedLon,pickedLat]=(await card.locator('dd span').first().innerText()).split(',').map(Number);const pixelDegrees=360/(512*2**14);expect(Math.abs(pickedLon-77.596123456789)).toBeLessThan(pixelDegrees);expect(Math.abs(pickedLat-12.974987654321)).toBeLessThan(pixelDegrees);
 await page.getByRole('button',{name:'Reset north',exact:true}).click();await expect(page.getByLabel('Map view')).toContainText('bearing 0.0');
 await page.goto(url+'?z=22');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByLabel('Map view')).toContainText('z22.00');// A phone shows the scale only for a moment after a zoom (LiquidGlassMapsUX phase 4).
 if(page.viewportSize()!.width<768){await expect(page.locator('.maplibregl-ctrl-scale')).toBeHidden();await page.locator('.map-canvas canvas').focus();await page.keyboard.press('-');}await expect(page.locator('.maplibregl-ctrl-scale')).toBeVisible();
 await openLevel(page,'layers');await page.getByText('Map availability',{exact:true}).click();await expect(page.getByText('Native detail ends at z14',{exact:false})).toBeVisible();
 await page.goto(url+'?z=0');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});const before=await page.getByLabel('Map view').innerText();expect(Number(before.match(/z([\d.]+)/)![1])).toBeLessThan(2);await zoomIn(page);await expect(page.getByLabel('Map view')).not.toHaveText(before);
 // Same zoom, known equatorial/60-degree centres: scale metres must shrink
 // with latitude. This oracle uses input geography, not application map state.
 const scaleMetres=async()=>{const label=(await page.locator('.maplibregl-ctrl-scale').textContent())!.trim();expect(label).toMatch(/^[0-9.,]+\s*(m|km)$/);return Number(label.replace(/[^0-9.]/g,''))*(label.endsWith('km')?1000:1);};
 await page.goto(url+'?lon=77.6&lat=0&z=14');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});const equator=await scaleMetres();
 await page.goto(url+'?lon=77.6&lat=60&z=14');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});const north=await scaleMetres();expect(north/equator).toBeGreaterThan(.2);expect(north/equator).toBeLessThan(.9);
 // The style changes under the same camera. The centre is that of the free part of the map, which a phone's open sheet
 // makes smaller, so it is read with the Layers sheet already open.
 await expect(page.getByLabel('Map view')).toContainText('60.000000');await openLevel(page,'layers');const kept=await page.getByLabel('Map view').innerText();if(page.viewportSize()!.width>=768)expect(kept).toContain('60.000000');
 await chooseStyle(page,'Dark');await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});expect(await scaleMetres()).toBe(north);await expect(page.getByLabel('Map view')).toHaveText(kept);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('public view link restores allowed state and rejects forged role and private payload',async({page})=>{
 await open(page,'?role=admin&area=private');await expect(page.getByRole('alert')).toHaveText(COPY.map.badLink);
 await (await viewShare(page)).getByRole('button',{name:'Share',exact:true}).click();const publicLink=page.getByLabel('Public view link',{exact:true});const link=await publicLink.inputValue();expect(link).not.toMatch(/admin|area|private|token/);
 // Ordinary focus/scroll and a repeated creation retain the same view. This
 // catches a late identical-camera idle erasing the just-created link.
 await publicLink.focus();await page.getByRole('button',{name:'Share',exact:true}).click();await expect(publicLink).toHaveValue(link);
 await page.goto(link);await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByRole('alert')).toHaveCount(0);
 await openLevel(page,'layers');await page.getByLabel('Roads',{exact:true}).uncheck();await (await viewShare(page)).getByRole('button',{name:'Share',exact:true}).click();const filtered=await page.getByLabel('Public view link',{exact:true}).inputValue();await page.goto(filtered);await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await openLevel(page,'layers');await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();
});
// Distinct hostile-link contracts use isolated pages and the original per-case
// deadline; the normal link journey keeps its complete original assertions.
for(const [fault,query] of [['satellite','?style=satellite'],['hybrid','?style=hybrid'],['script','?style='+encodeURIComponent('<script>window.__viewLinkExecuted=1</script>')],['extreme','?z=99&lon=999&lat=-100'],['oversize','?lon='+'1'.repeat(2100)],['filter_sql','?highways='+encodeURIComponent("primary');DROP TABLE maps;--")],['filter_highway','?highways=unknown'],['filter_state','?state=unknown']])test('public view link rejects '+fault+' values with safe usable fallback',async({page,audit})=>{
 await open(page,query);await expect(page.getByRole('alert')).toHaveText(COPY.map.badLink);await expect(page.getByLabel('Map view')).toContainText('z14.00');expect(await page.evaluate(()=>(window as any).__viewLinkExecuted)).toBeUndefined();
 await openLevel(page,'layers');await page.getByText('Map availability',{exact:true}).click();await expect(page.getByText('Terrain, hillshade, satellite and hybrid are unavailable',{exact:false})).toBeVisible();await expect(page.getByRole('button',{name:'Satellite',exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Hybrid',exact:true})).toHaveCount(0);
 expect(audit.requests.every(r=>[new URL(url).origin,origin].includes(new URL(r.url).origin))).toBe(true);
});
test('location has no request before action, shows fresh granted mock and prevents location sharing',async({page,context,audit})=>{
 await context.clearPermissions();await context.setGeolocation({longitude:77.60123,latitude:12.97654});
 // Native browser permission and coordinates come from the isolated context.
 // The granted-fix fixture supplies its timestamp explicitly: pinned Firefox's
 // synthetic override can be ahead of the page clock. This does not certify
 // native device/sensor timestamps; freshness rejection has separate fault tests.
 await page.addInitScript(()=>{const actual=navigator.geolocation.watchPosition.bind(navigator.geolocation);(window as any).geoCalls=0;navigator.geolocation.watchPosition=(ok,err,options)=>{(window as any).geoCalls++;return actual(position=>{const receipt=Date.now();console.log('OWNED-PLATFORM-FIX',JSON.stringify({timestamp:position.timestamp,receipt,accuracy:position.coords.accuracy}));ok({coords:position.coords,timestamp:receipt} as GeolocationPosition);},err,options);};});
 await open(page);expect(await page.evaluate(()=>(window as any).geoCalls)).toBe(0);
 await context.grantPermissions(['geolocation']);
 await page.getByRole('button',{name:'Locate me',exact:true}).click();await expect(page.getByRole('status',{name:'Location status'})).toContainText('Location shown');expect(await page.evaluate(()=>(window as any).geoCalls)).toBe(1);
 await expect(page.locator('.maplibregl-marker')).toHaveCount(1);await expect((await viewShare(page)).getByRole('button',{name:'Share',exact:true})).toBeDisabled();expect(page.url()).not.toContain('77.60123');expect(audit.requests.every(r=>!r.url.includes('77.60123'))).toBe(true);
});
for(const [name,fault] of [['denied','denied'],['timeout','timedOut'],['unavailable','unavailable'],['silent','silent'],['unsupported','unsupported'],['insecure','insecure']] as const)test('location '+name+' leaves ordinary browsing usable',async({page})=>{
 // Explicit platform fault injection only; all interactions use rendered controls.
 await page.addInitScript(f=>{if(f==='insecure')Object.defineProperty(window,'isSecureContext',{value:false});else if(f==='unsupported')Object.defineProperty(navigator,'geolocation',{value:undefined});else if(f==='silent')navigator.geolocation.watchPosition=()=>0;else navigator.geolocation.watchPosition=(_ok,err)=>{err?.({code:f==='denied'?1:f==='unavailable'?2:3,message:'Owned platform fixture',PERMISSION_DENIED:1,POSITION_UNAVAILABLE:2,TIMEOUT:3});return 0;};},fault);
 await open(page);await page.getByRole('button',{name:'Locate me',exact:true}).click();await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location[fault==='silent'?'timedOut':fault],{timeout:15000});await expect(page.locator('.maplibregl-marker')).toHaveCount(0);
 const view=page.getByLabel('Map view'),before=await view.textContent();await page.locator('.map-canvas canvas').focus();await page.keyboard.press('ArrowRight');await expect(view).not.toHaveText(before!);
});
test('superseded resource request cannot restore the old style; Retry recovers resource failure',async({page,context})=>{
 let held!:()=>void;const barrier=new Promise<void>(r=>held=r);let delay=true;
 await context.route('**/release.json',async route=>{if(delay){delay=false;await barrier;}await route.continue().catch(()=>{});});
 await page.goto(url);await expect(status(page)).toHaveText(COPY.map.loading);await chooseStyle(page,'Dark');await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});held();await expect(status(page)).toHaveText('Dark map ready.');
 await context.route('**/glyphs/0-255.pbf',route=>route.fulfill({status:404,body:'Owned fault'}));await rebuildMap(page);await expect(status(page)).toHaveText(COPY.map.failed,{timeout:20000});await context.unroute('**/glyphs/0-255.pbf');await page.getByRole('button',{name:'Retry map',exact:true}).click();await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
});
test('late tile response cannot restore old style filter or selection',async({page,context})=>{
 let release!:()=>void,entered!:()=>void,completed!:()=>void,first=true;
 const barrier=new Promise<void>(r=>release=r),requested=new Promise<void>(r=>entered=r),settled=new Promise<void>(r=>completed=r);
 await context.route('**/tiles/**/*.mvt',async route=>{
  if(!first){await route.fallback();return;}
  first=false;entered();await barrier;
  try{await route.fallback();}catch{/* The removed map can cancel its old transport. */}finally{completed();}
 });
 try{
  await page.goto(url);await requested;
  await chooseStyle(page,'Dark');
  await page.getByLabel('Roads',{exact:true}).uncheck();
  await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
  const before=await ids(page);expect(before).not.toContain('osm:way:1');expect(before).not.toContain('osm:way:9007199254740993');
  release();await settled;
  await expect(status(page)).toHaveText('Dark map ready.');
  await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();
  expect(await ids(page)).toEqual(before);
  await expect(page.getByLabel('Feature inspector')).not.toContainText('osm:way:1');
 }finally{release();}
});

// Distinct canonical faults reuse the same real native map and normal inspector
// controls. Only upstream HTTP fault responses are injected; app state is never set.
if(inspectorFixture){
 for(const fault of ['missing','wrong-id','malformed-name'])test('canonical inspector clears previous detail on '+fault,async({page,context})=>{
  const failures:Record<string,unknown>[]=[];page.on('console',message=>{try{const event=JSON.parse(message.text());if(event.operation==='canonical_feature')failures.push(event);}catch{/* Other browser console messages are captured by the shared audit. */}});
  await open(page,'?lon=77.616&lat=12.977');await expect.poll(()=>ids(page)).toContain('osm:node:4');await inspect(page,'osm:node:4');
  const detail=page.getByLabel('Canonical feature detail'),load=page.getByRole('button',{name:'Load source detail',exact:true});await load.click();await expect(detail.getByRole('status')).toHaveText('Source detail loaded from this map version.');
  await context.route('**/search/features/osm:node:4?*',async route=>{
   const response=await route.fetch();
   if(fault==='missing'){await route.fulfill({response,status:404,json:{error:{code:'FEATURE_NOT_FOUND',detail:'PRIVATE-INSPECTOR-CANARY'}}});return;}
   const body=await response.json();if(fault==='wrong-id'){body.features[0].id='osm:way:4';body.features[0].osm_type='way';}else body.features[0].name={secret:'PRIVATE-INSPECTOR-CANARY'};await route.fulfill({response,json:body});
  });
  await load.click();await expect(detail.getByRole('status')).toHaveText(fault==='missing'?COPY.search.gone:fault==='wrong-id'?LABEL.sourceDetailDoesNot:COPY.search.inconsistent);await expect(detail.locator('dl')).toHaveCount(0);await expect(page.locator('body')).not.toContainText('PRIVATE-INSPECTOR-CANARY');
  await expect.poll(()=>failures.length).toBe(1);const failure=failures[0];expect(Object.keys(failure).sort()).toEqual(['cause','elapsed_ms','operation','run_id','stage']);expect(failure.run_id).toMatch(/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);expect(failure.stage).toBe(fault==='missing'?'request':fault==='wrong-id'?'selection_validation':'source_validation');expect(failure.cause).toBe(fault==='missing'?'request_failed':fault==='wrong-id'?'feature_mismatch':'source_invalid');expect(Number(failure.elapsed_ms)).toBeGreaterThanOrEqual(0);expect(JSON.stringify(failures)).not.toMatch(/CANARY|osm:|coordinates|token|secret/);
  await context.unroute('**/search/features/osm:node:4?*');await load.click();await expect(detail.getByRole('status')).toHaveText('Source detail loaded from this map version.');await expect(detail).toContainText('Unknown name');
 });
 test('canonical inspector ignores late details after a new typed selection',async({page,context})=>{
  await open(page,'?lon=77.606&lat=12.976');await expect.poll(()=>ids(page)).toContain('osm:node:4');await inspect(page,'osm:node:4');
  let release!:()=>void,entered!:()=>void,finished!:()=>void;const barrier=new Promise<void>(r=>release=r),held=new Promise<void>(r=>entered=r),done=new Promise<void>(r=>finished=r);
  await context.route('**/search/features/osm:node:4?*',async route=>{const response=await route.fetch();entered();await barrier;try{await route.fulfill({response});}catch{/* Selecting another source cancels the old transport. */}finally{finished();}});
  try{await page.getByRole('button',{name:'Load source detail',exact:true}).click();await held;await inspect(page,'osm:way:1');await page.getByRole('button',{name:'Load source detail',exact:true}).click();const detail=page.getByLabel('Canonical feature detail');await expect(detail.getByRole('status')).toHaveText('Source detail loaded from this map version.');release();await done;await expect(detail).toContainText('osm:way:1');await expect(detail).not.toContainText('osm:node:4');}finally{release();}
 });
 test('canonical inspector keeps missing source name and address unknown',async({page})=>{
  await open(page,'?lon=77.616&lat=12.977');await expect.poll(()=>ids(page)).toContain('osm:node:4');await inspect(page,'osm:node:4');await page.getByRole('button',{name:'Load source detail',exact:true}).click();const detail=page.getByLabel('Canonical feature detail');
  await expect(detail.getByRole('status')).toHaveText('Source detail loaded from this map version.');await expect(detail.locator('dt').filter({hasText:/^Source name$/}).locator('xpath=following-sibling::dd[1]')).toHaveText('Unknown name');await expect(detail.locator('dt').filter({hasText:/^Source address$/}).locator('xpath=following-sibling::dd[1]')).toHaveText('Unknown');await expect(detail).not.toContainText('[object Object]');
 });
 test('canonical inspector distinguishes same-number node and way on one source release',async({page})=>{
  await open(page,'?lon=77.596&lat=12.974');await expect.poll(()=>ids(page)).toContain('osm:node:1');const detail=page.getByLabel('Canonical feature detail');let sourceRelease:string|undefined;
  for(const [id,name,type,geometry] of [['osm:node:1','Synthetic City','node','Point'],['osm:way:1','Synthetic Seam Road','way','LineString']]){
   await inspect(page,id);await page.getByRole('button',{name:'Load source detail',exact:true}).click();await expect(detail.getByRole('status')).toHaveText('Source detail loaded from this map version.');await expect(detail).toContainText(id);await expect(detail).toContainText(name);await expect(detail.locator('dt').filter({hasText:/^Source type$/}).locator('xpath=following-sibling::dd[1]')).toHaveText(type);
   const actual=await detail.locator('dt').filter({hasText:/^Source release$/}).locator('xpath=following-sibling::dd[1]').innerText();if(sourceRelease)expect(actual).toBe(sourceRelease);else sourceRelease=actual;
   const details=detail.locator('details');if(!await details.evaluate(d=>(d as HTMLDetailsElement).open))await detail.getByText('Source geometry and attributes',{exact:true}).click();const f=JSON.parse(await detail.locator('pre').innerText());expect(f.id).toBe(id);expect(f.geometry.type).toBe(geometry);expect(f.geometry.coordinates).toEqual(type==='node'?[77.596,12.974]:[[77.58,12.975],[77.62,12.975]]);
  }
 });
 for(const fault of ['deleted','stale'])test('canonical inspector gives explicit '+fault+' tile-reference state',async({page,context},info)=>{
  const query=new URLSearchParams({tile:fault==='deleted'?'osm:node:6':'osm:way:1',tile_release:fault==='deleted'?process.env.MAPS_INSPECTOR_TILE_REVISION!:'f'.repeat(64)});await open(page,'?'+query);await expect(page.getByRole('status',{name:'Selection status'})).toHaveText(COPY.map.selectionGone);await expect(page.getByLabel('Canonical feature detail')).toHaveCount(0);
  if(fault==='deleted'){
   const pin=await (await context.request.get(new URL(url).origin+'/inspector/v1/context')).json();const response=await context.request.get(new URL(url).origin+'/inspector/v1/sets/'+pin.release+'/search/features/osm:node:6?lang=en');expect(response.status()).toBe(404);expect((await response.json()).error.code).toBe('FEATURE_NOT_FOUND');await info.attach('deleted-source-refusal',{body:Buffer.from(JSON.stringify({release:pin.release,id:'osm:node:6',status:response.status(),headers:response.headers(),body:await response.json()})),contentType:'application/json'});
  }
 });
}
