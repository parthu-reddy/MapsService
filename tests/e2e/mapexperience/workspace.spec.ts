import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
const url=process.env.MAPS_ASSET_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!;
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
async function point(p:Page,lon:string,lat:string){await p.getByLabel('Longitude',{exact:true}).fill(lon);await p.getByLabel('Latitude',{exact:true}).fill(lat);await p.getByRole('button',{name:'Show coordinate',exact:true}).click();await expect(p.getByRole('button',{name:'Show coordinate',exact:true})).toBeEnabled();}
async function ids(p:Page){await p.getByRole('button',{name:'Browse visible features'}).click();return (await p.getByRole('list',{name:'Visible public features'}).getByRole('button').all()).length?await p.getByRole('list',{name:'Visible public features'}).getByRole('button').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('aria-label')!.replace('Inspect ',''))):[];}
test('public map renders and exact presentation filters agree with visible fixture references',async({page,audit})=>{
 await open(page);await point(page,'77.6','12.976');
 await expect.poll(()=>ids(page)).toContain('osm:way:1');
 expect(await ids(page)).toContain('osm:way:9007199254740993');
 await page.getByText('Highway classes',{exact:true}).click();await page.getByLabel('primary',{exact:true}).uncheck();
 await expect.poll(()=>ids(page)).not.toContain('osm:way:1');expect(await ids(page)).toContain('osm:way:9007199254740993');
 await page.getByLabel('Roads',{exact:true}).uncheck();await expect.poll(()=>ids(page)).not.toContain('osm:way:9007199254740993');
 await page.getByLabel('Places of interest',{exact:true}).uncheck();await expect.poll(()=>ids(page)).not.toContain('osm:node:2');
 await page.getByRole('button',{name:'Dark',exact:true}).click();await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
 expect(await ids(page)).not.toContain('osm:way:1');await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();
 expect(audit.requests.some(r=>r.url.includes('/tiles/14/')&&r.status===200)).toBe(true);
 await expect(page.getByLabel('State',{exact:true})).toBeDisabled();await expect(page.getByText('Private overlays are not connected yet')).toBeVisible();
});
test('inspector preserves type-qualified IDs, exact release and unknown fields; map clicks select',async({page})=>{
 await open(page);await point(page,'77.616','12.977');await expect.poll(()=>ids(page)).toContain('osm:node:4');
 await page.getByRole('button',{name:'Inspect osm:node:4',exact:true}).click();const inspector=page.getByRole('region',{name:'Feature inspector'});
 await expect(inspector.getByRole('heading')).toHaveText('Unknown name');await expect(inspector.locator('dd').filter({hasText:/^Unknown$/})).toHaveCount(1);
 await expect(inspector.locator('dd').filter({hasText:/^[a-f0-9]{64}$/})).toHaveCount(1);
 await point(page,'77.6','12.975');await expect(inspector).not.toContainText('osm:node:4');
 const canvas=page.locator('.map-canvas canvas');await canvas.click({position:{x:(await canvas.boundingBox())!.width/2,y:(await canvas.boundingBox())!.height/2}});
 await expect(inspector).toContainText('osm:way:1');
 await point(page,'77.588','12.976');await expect.poll(()=>ids(page)).toContain('osm:relation:1');await page.getByRole('button',{name:'Inspect osm:relation:1',exact:true}).click();await expect(inspector).toContainText('osm:relation:1');
});
test('coordinate precision, rejection, picking, z0 and z22 overzoom, scale and compass',async({page})=>{
 await open(page,'?bearing=40');await point(page,'77.596123456789','12.974987654321');
 await expect(page.getByLabel('Longitude',{exact:true})).toHaveValue('77.596123456789');await expect(page.getByRole('status',{name:'Coordinate status'})).toContainText('without rounding');
 for(const bad of ['NaN','181','Infinity']){await point(page,bad,'12');await expect(page.getByRole('status',{name:'Coordinate status'})).toContainText(/finite|from/);}
 await page.getByRole('button',{name:'Pick on map',exact:true}).click();const canvas=page.locator('canvas');const box=await canvas.boundingBox();await canvas.click({position:{x:box!.width/2,y:box!.height/2}});await expect(page.getByRole('status',{name:'Coordinate status'})).toContainText('Picked');const pixelDegrees=360/(512*2**14);expect(Math.abs(Number(await page.getByLabel('Longitude',{exact:true}).inputValue())-77.596123456789)).toBeLessThan(pixelDegrees);expect(Math.abs(Number(await page.getByLabel('Latitude',{exact:true}).inputValue())-12.974987654321)).toBeLessThan(pixelDegrees);
 await page.getByRole('button',{name:'Drag to rotate map, click to reset north'}).click();await expect(page.getByLabel('Map view')).toContainText('bearing 0.0');
 await page.goto(url+'?z=22');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByLabel('Map view')).toContainText('z22.00');await expect(page.locator('.maplibregl-ctrl-scale')).toBeVisible();
 await page.getByText('Map availability',{exact:true}).click();await expect(page.getByText('Native detail ends at z14',{exact:false})).toBeVisible();
 await page.goto(url+'?z=0');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});const before=await page.getByLabel('Map view').innerText();expect(Number(before.match(/z([\d.]+)/)![1])).toBeLessThan(2);await page.getByRole('button',{name:'Zoom in',exact:true}).click();await expect(page.getByLabel('Map view')).not.toHaveText(before);
 // Same zoom, known equatorial/60-degree centres: scale metres must shrink
 // with latitude. This oracle uses input geography, not application map state.
 const scaleMetres=async()=>{const label=(await page.locator('.maplibregl-ctrl-scale').innerText()).trim();expect(label).toMatch(/^[0-9.,]+\s*(m|km)$/);return Number(label.replace(/[^0-9.]/g,''))*(label.endsWith('km')?1000:1);};
 await page.goto(url+'?lon=77.6&lat=0&z=14');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});const equator=await scaleMetres();
 await page.goto(url+'?lon=77.6&lat=60&z=14');await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});const north=await scaleMetres();expect(north/equator).toBeGreaterThan(.2);expect(north/equator).toBeLessThan(.9);
 await page.getByRole('button',{name:'Dark',exact:true}).click();await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});expect(await scaleMetres()).toBe(north);await expect(page.getByLabel('Map view')).toContainText('60.000000');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('public view link restores allowed state and rejects forged role and private payload',async({page})=>{
 await open(page,'?role=admin&area=private');await expect(page.getByRole('alert')).toContainText('invalid');
 await page.getByRole('button',{name:'Create public view link',exact:true}).click();const link=await page.getByLabel('Public view link',{exact:true}).inputValue();expect(link).not.toMatch(/admin|area|private|token/);
 await page.goto(link);await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByRole('alert')).toHaveCount(0);
 await page.getByLabel('Roads',{exact:true}).uncheck();await page.getByRole('button',{name:'Create public view link',exact:true}).click();const filtered=await page.getByLabel('Public view link',{exact:true}).inputValue();await page.goto(filtered);await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();
});
// Distinct hostile-link contracts use isolated pages and the original per-case
// deadline; the normal link journey keeps its complete original assertions.
for(const [fault,query] of [['satellite','?style=satellite'],['hybrid','?style=hybrid'],['script','?style='+encodeURIComponent('<script>window.__viewLinkExecuted=1</script>')],['extreme','?z=99&lon=999&lat=-100'],['oversize','?lon='+'1'.repeat(2100)]])test('public view link rejects '+fault+' values with safe usable fallback',async({page,audit})=>{
 await open(page,query);await expect(page.getByRole('alert')).toContainText('invalid');await expect(page.getByLabel('Map view')).toContainText('z14.00');expect(await page.evaluate(()=>(window as any).__viewLinkExecuted)).toBeUndefined();
 await page.getByText('Map availability',{exact:true}).click();await expect(page.getByText('Terrain, hillshade, satellite and hybrid are unavailable',{exact:false})).toBeVisible();await expect(page.getByRole('button',{name:'Satellite',exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Hybrid',exact:true})).toHaveCount(0);
 expect(audit.requests.every(r=>[new URL(url).origin,origin].includes(new URL(r.url).origin))).toBe(true);
});
test('location has no request before action, shows fresh granted mock and prevents location sharing',async({page,context,audit})=>{
 await context.clearPermissions();await context.setGeolocation({longitude:77.60123,latitude:12.97654});
 // Native browser permission and coordinates come from the isolated context.
 // The granted-fix fixture supplies its timestamp explicitly: pinned Firefox's
 // synthetic override can be ahead of the page clock. This does not certify
 // native device/sensor timestamps; freshness rejection has separate fault tests.
 await page.addInitScript(()=>{const actual=navigator.geolocation.getCurrentPosition.bind(navigator.geolocation);(window as any).geoCalls=0;navigator.geolocation.getCurrentPosition=(ok,err,options)=>{(window as any).geoCalls++;actual(position=>{const receipt=Date.now();console.log('OWNED-PLATFORM-FIX',JSON.stringify({timestamp:position.timestamp,receipt,accuracy:position.coords.accuracy}));ok({coords:position.coords,timestamp:receipt} as GeolocationPosition);},err,options);};});
 await open(page);expect(await page.evaluate(()=>(window as any).geoCalls)).toBe(0);
 await context.grantPermissions(['geolocation']);
 await page.getByRole('button',{name:'Locate me',exact:true}).click();await expect(page.getByRole('status',{name:'Location status'})).toContainText('Location shown');expect(await page.evaluate(()=>(window as any).geoCalls)).toBe(1);
 await expect(page.locator('.maplibregl-marker')).toHaveCount(1);await expect(page.getByRole('button',{name:'Create public view link'})).toBeDisabled();expect(page.url()).not.toContain('77.60123');expect(audit.requests.every(r=>!r.url.includes('77.60123'))).toBe(true);
});
for(const fault of ['denied','timeout','unavailable','silent','unsupported','insecure'])test('location '+fault+' leaves ordinary browsing usable',async({page})=>{
 // Explicit platform fault injection only; all interactions use rendered controls.
 await page.addInitScript(f=>{if(f==='insecure')Object.defineProperty(window,'isSecureContext',{value:false});else if(f==='unsupported')Object.defineProperty(navigator,'geolocation',{value:undefined});else if(f==='silent')navigator.geolocation.getCurrentPosition=()=>{};else navigator.geolocation.getCurrentPosition=(_ok,err)=>err?.({code:f==='denied'?1:f==='unavailable'?2:3,message:'Owned platform fixture',PERMISSION_DENIED:1,POSITION_UNAVAILABLE:2,TIMEOUT:3});},fault);
 await open(page);await page.getByRole('button',{name:'Locate me',exact:true}).click();await expect(page.getByRole('status',{name:'Location status'})).toContainText(fault==='denied'?'denied':['timeout','silent'].includes(fault)?'timed out':fault==='unavailable'?'unavailable':fault==='unsupported'?'unsupported':'secure connection',{timeout:15000});await expect(page.locator('.maplibregl-marker')).toHaveCount(0);await point(page,'77.6','12.975');await expect(page.getByLabel('Map view')).toContainText('77.600000');
});
test('superseded resource request cannot restore the old style; Retry recovers resource failure',async({page,context})=>{
 let held!:()=>void;const barrier=new Promise<void>(r=>held=r);let delay=true;
 await context.route('**/release.json',async route=>{if(delay){delay=false;await barrier;}await route.continue().catch(()=>{});});
 await page.goto(url);await expect(status(page)).toContainText('Checking');await page.getByRole('button',{name:'Dark',exact:true}).click();await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});held();await expect(status(page)).toHaveText('Dark map ready.');
 await context.route('**/glyphs/0-255.pbf',route=>route.fulfill({status:404,body:'Owned fault'}));await page.getByRole('button',{name:'Retry map',exact:true}).click();await expect(status(page)).toContainText('Map asset unavailable',{timeout:20000});await context.unroute('**/glyphs/0-255.pbf');await page.getByRole('button',{name:'Retry map',exact:true}).click();await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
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
  await page.getByRole('button',{name:'Dark',exact:true}).click();
  await page.getByLabel('Roads',{exact:true}).uncheck();
  await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
  const before=await ids(page);expect(before).not.toContain('osm:way:1');expect(before).not.toContain('osm:way:9007199254740993');
  release();await settled;
  await expect(status(page)).toHaveText('Dark map ready.');
  await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();
  expect(await ids(page)).toEqual(before);
  await expect(page.getByRole('region',{name:'Feature inspector'})).not.toContainText('osm:way:1');
 }finally{release();}
});
