import {test,expect} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {chooseStyle,freeCentre,MAP_ONLY,openLevel,zoomIn,goHome} from '../shell';

const url=process.env.MAPS_ASSET_CLIENT!,control=process.env.MAPS_TERRAIN_FIXTURE!,actualRaster=process.env.MAPS_TERRAIN_ACTUAL==='1';
test('elevation renders derived content restores after style and withdraws without breaking streets',async({page,context},info)=>{
 const requests:{url:string;status:number;cookie?:string;authorization?:string}[]=[],errors:string[]=[];
 const bodies:Promise<void>[]=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',response=>{
  if(!response.url().includes('/api/v1/terrain/')||response.url().includes('/fixture/'))return;
  bodies.push((async()=>{const headers=await response.request().allHeaders();requests.push({url:response.url(),status:response.status(),cookie:headers.cookie,authorization:headers.authorization});})());
 });
 const allowed=new Set([new URL(url).origin,process.env.MAPS_ASSET_ORIGIN!]);
 const unexpected:string[]=[];
 await context.route('**/*',async route=>{if(!allowed.has(new URL(route.request().url()).origin)){unexpected.push(route.request().url());await route.abort();}else await route.continue();});
 await context.addCookies([{name:'terrain_cookie_canary',value:'private-test-cookie',url}]);
 try{
  expect((await page.request.post(control+'?admitted=0')).status()).toBe(204);
  await page.goto(url);const map=page.getByRole('status',{name:'Map status'}),elevation=page.getByRole('status',{name:'Elevation status'});
  await expect(map).toHaveText('Streets map ready.',{timeout:25000});await openLevel(page,'layers');await expect(elevation).toContainText('unavailable');
  await expect(page.getByRole('switch',{name:'Terrain',exact:true})).toBeDisabled();await expect(page.getByRole('switch',{name:'Hillshade',exact:true})).toBeDisabled();
  const canvas=page.locator('.map-canvas canvas');await canvas.scrollIntoViewIfNeeded();const original=PNG.sync.read(await canvas.screenshot({animations:'disabled',style:MAP_ONLY}));
  expect((await page.request.post(control+'?admitted=1')).status()).toBe(204);await page.getByRole('button',{name:'Check elevation',exact:true}).click();
  await expect(page.getByRole('switch',{name:'Hillshade',exact:true})).toBeEnabled();await expect(page.getByLabel('Elevation source',{exact:true})).toContainText(actualRaster?'Copernicus DEM GLO30':'Owned synthetic elevation fixture');
  await expect(page.getByLabel('Elevation precision',{exact:true})).toContainText('source accuracy is unverified');
  await page.getByRole('switch',{name:'Hillshade',exact:true}).check();
  await expect.poll(()=>requests.filter(r=>/\/dem\/.*\.png$/.test(r.url)&&r.status===200).length,{timeout:20000}).toBeGreaterThan(0);
  const changed=async()=>{const next=PNG.sync.read(await canvas.screenshot({animations:'disabled',style:MAP_ONLY}));let n=0;for(let i=0;i<next.data.length;i+=4)if(Math.abs(next.data[i]-original.data[i])+Math.abs(next.data[i+1]-original.data[i+1])+Math.abs(next.data[i+2]-original.data[i+2])>12)n++;return n;};
  await expect.poll(changed,{timeout:20000}).toBeGreaterThan(500);
  await page.getByRole('switch',{name:'Terrain',exact:true}).check();await expect(page.getByRole('status',{name:'Elevation display'})).toHaveText('Terrain and hillshade shown.',{timeout:20000});
  const {x:cx,y:cy}=await freeCentre(page);await page.mouse.move(cx,cy);await page.mouse.down({button:'right'});await page.mouse.move(cx,cy+70,{steps:8});await page.mouse.up({button:'right'});
  await canvas.screenshot({path:info.outputPath('terrain-hillshade.png'),animations:'disabled',timeout:30000});
  await chooseStyle(page,'Dark');await expect(map).toHaveText('Dark map ready.',{timeout:25000});
  await expect(page.getByRole('switch',{name:'Terrain',exact:true})).toBeChecked();await expect(page.getByRole('switch',{name:'Hillshade',exact:true})).toBeChecked();
  await goHome(page);await openLevel(page,await page.getByRole('button',{name:/^Account(, needs attention)?$/}).count()?'account':'layers');await page.getByRole('button',{name:'Share',exact:true}).click();const link=await page.getByLabel('Public view link',{exact:true}).inputValue();await goHome(page);expect(link).not.toMatch(/token|credential|terrain_cookie|fixture\/admission/);
  // The ordinary map may overzoom, while the elevation source retains z14.
  const zoom=async()=>Number((await page.getByLabel('Map view',{exact:true}).innerText()).match(/z([0-9.]+)/)![1]);
  for(let n=0;n<10&&await zoom()<22;n++){const before=await zoom();await zoomIn(page,15000);await expect.poll(zoom,{timeout:10000}).toBeGreaterThan(before);}
  await expect(page.getByLabel('Map view',{exact:true})).toContainText('z22.00',{timeout:15000});
  expect((await page.request.post(control+'?admitted=0')).status()).toBe(204);await openLevel(page,'layers');
  // Observe automatic current-admission polling. A manual check is unnecessary
  // and can race the intentional removal of the provenance block beneath it.
  await expect(elevation).toContainText('unavailable',{timeout:8500});await expect(page.getByRole('switch',{name:'Terrain',exact:true})).not.toBeChecked();await expect(page.getByRole('switch',{name:'Hillshade',exact:true})).not.toBeChecked();
  await chooseStyle(page,'Light');await expect(map).toHaveText('Streets map ready.',{timeout:25000});
  await page.screenshot({path:info.outputPath('terrain-withdrawn-streets.png'),fullPage:true,timeout:30000});
  await Promise.all(bodies);for(const r of requests){expect(r.cookie).toBeUndefined();expect(r.authorization).toBeUndefined();const z=r.url.match(/\/dem\/(\d+)\//);if(z)expect(Number(z[1])).toBeLessThanOrEqual(14);}
  expect(errors).toEqual([]);expect(unexpected).toEqual([]);
 }finally{
  await Promise.all(bodies);await fs.writeFile(info.outputPath('terrain-network.json'),JSON.stringify({requests,errors,unexpected,scope:actualRaster?'Approved bounded local Copernicus DSM, actual native HTTP/MapLibre/control/pixel checks; no production, national, survey or Java identity claim':'Owned synthetic analytic elevation, actual HTTP/MapLibre/control/pixel checks; no real DEM admission or Java claim'},null,2));
 }
});

test('known DEM pixels adjoining tiles void refusal and native overzoom remain explicit',async({page},info)=>{
 await page.goto(url);const map=page.getByRole('status',{name:'Map status'});await expect(map).toHaveText('Streets map ready.',{timeout:25000});await openLevel(page,'layers');
 expect((await page.request.post(control+'?admitted=1')).status()).toBe(204);
 await page.getByRole('button',{name:'Check elevation',exact:true}).click();await expect(page.getByRole('switch',{name:'Hillshade',exact:true})).toBeEnabled();
 const root=control.replace('/fixture/admission','/'),caps=await (await page.request.get(root+'capabilities.json')).json();
 const reference=actualRaster?JSON.parse(await fs.readFile(process.env.MAPS_TERRAIN_REFERENCE!,'utf8')):null;
 if(actualRaster){expect(caps.metadata.synthetic).toBe(false);expect(caps.metadata.height_model).toBe('surface');expect(caps.metadata.attribution).toContain('produced using Copernicus WorldDEM-30');expect(caps.metadata.source_date).toContain('local epoch unverified');expect(caps.metadata.vertical_datum).toContain('EGM2008');}
 const observations:any[]=[];
 for(const x of [11723,11724]){
  const endpoint=caps.dem.replace('{z}','14').replace('{x}',String(x)).replace('{y}','7596');
  const response=await page.request.get(endpoint);expect(response.status()).toBe(200);const raw=await response.body(),image=PNG.sync.read(raw);expect(image.width).toBe(256);expect(image.height).toBe(256);
  let maximum=0,alphaFailures=0;for(let y=0;y<256;y++)for(let col=0;col<256;col++){
   const lon=(x*256+col+.5)/(256*16384)*360-180,lat=Math.atan(Math.sinh(Math.PI*(1-2*(7596*256+y+.5)/(256*16384))))*180/Math.PI;
   const expected=actualRaster?reference.tiles.find((t:any)=>t.xyz[1]===x).heights_m[y*256+col]:900+180*Math.sin((lon-77.596)*350)*Math.cos((lat-12.974)*350),at=(y*256+col)*4;
   const actual=-10000+(image.data[at]*65536+image.data[at+1]*256+image.data[at+2])/10;
   maximum=Math.max(maximum,Math.abs(expected-actual));if(image.data[at+3]!==255)alphaFailures++;
  }
  expect(alphaFailures).toBe(0);expect(maximum).toBeLessThanOrEqual(.050001);await fs.writeFile(info.outputPath('known-dem-'+x+'.png'),raw);observations.push({xyz:[14,x,7596],pixels:65536,maximum_error_m:maximum});
 }
 await page.getByRole('switch',{name:'Hillshade',exact:true}).check();await expect(page.getByRole('status',{name:'Elevation display'})).toContainText('Hillshade shown.');
 expect((await page.request.post(control.replace('/admission','/void')+'?enabled=1')).status()).toBe(204);
 const native=caps.dem.replace('{z}','14').replace('{x}','11723').replace('{y}','7596');const absent=await page.request.get(native);expect(absent.status()).toBe(503);expect(absent.headers()['content-type']).toContain('application/json');expect((await absent.json()).error.code).toBe('TERRAIN_UNAVAILABLE');
 const overzoom=await page.request.get(caps.dem.replace('{z}','15').replace('{x}','23446').replace('{y}','15192'));expect(overzoom.status()).toBe(404);
 await expect(page.getByLabel('Elevation precision',{exact:true})).toContainText('Native elevation detail ends at z14');
 expect((await page.request.post(control.replace('/admission','/void')+'?enabled=0')).status()).toBe(204);
 await chooseStyle(page,'Light');await expect(map).toHaveText('Streets map ready.',{timeout:25000});
 await fs.writeFile(info.outputPath('dem-independent-pixels.json'),JSON.stringify({observations,void_status:503,overzoom_status:404,native_maxzoom:caps.maxzoom,datum:caps.metadata,scope:actualRaster?'User-approved bounded local DSM; original TIFF independent references at every pixel, real native HTTP/rendered controls. No national/production/surveyed accuracy.':'Known analytic owned DEM heights at every pixel across adjacent tiles; real HTTP and rendered controls. No actual-source admission or surveyed accuracy.'},null,2));
});
