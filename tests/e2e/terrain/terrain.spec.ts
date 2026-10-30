import {test,expect} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';

const url=process.env.MAPS_ASSET_CLIENT!,control=process.env.MAPS_TERRAIN_FIXTURE!;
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
  await expect(map).toHaveText('Streets map ready.',{timeout:25000});await expect(elevation).toContainText('unavailable');
  await expect(page.getByRole('checkbox',{name:'Terrain',exact:true})).toBeDisabled();await expect(page.getByRole('checkbox',{name:'Hillshade',exact:true})).toBeDisabled();
  const canvas=page.locator('.map-canvas canvas');await canvas.scrollIntoViewIfNeeded();const original=PNG.sync.read(await canvas.screenshot({animations:'disabled'}));
  expect((await page.request.post(control+'?admitted=1')).status()).toBe(204);await page.getByRole('button',{name:'Check elevation',exact:true}).click();
  await expect(page.getByRole('checkbox',{name:'Hillshade',exact:true})).toBeEnabled();await expect(page.getByLabel('Elevation source',{exact:true})).toContainText('Owned synthetic elevation fixture');
  await expect(page.getByLabel('Elevation precision',{exact:true})).toContainText('source accuracy is unverified');
  await page.getByRole('checkbox',{name:'Hillshade',exact:true}).check();
  await expect.poll(()=>requests.filter(r=>/\/dem\/.*\.png$/.test(r.url)&&r.status===200).length,{timeout:20000}).toBeGreaterThan(0);
  const changed=async()=>{const next=PNG.sync.read(await canvas.screenshot({animations:'disabled'}));let n=0;for(let i=0;i<next.data.length;i+=4)if(Math.abs(next.data[i]-original.data[i])+Math.abs(next.data[i+1]-original.data[i+1])+Math.abs(next.data[i+2]-original.data[i+2])>12)n++;return n;};
  await expect.poll(changed,{timeout:20000}).toBeGreaterThan(500);
  await page.getByRole('checkbox',{name:'Terrain',exact:true}).check();await expect(page.getByRole('status',{name:'Elevation display'})).toHaveText('Terrain and hillshade shown.',{timeout:20000});
  const box=(await canvas.boundingBox())!,cx=box.x+box.width/2,cy=box.y+box.height/2;await page.mouse.move(cx,cy);await page.mouse.down({button:'right'});await page.mouse.move(cx,cy+70,{steps:8});await page.mouse.up({button:'right'});
  await canvas.screenshot({path:info.outputPath('terrain-hillshade.png'),animations:'disabled',timeout:30000});
  await page.getByRole('button',{name:'Dark',exact:true}).click();await expect(map).toHaveText('Dark map ready.',{timeout:25000});
  await expect(page.getByRole('checkbox',{name:'Terrain',exact:true})).toBeChecked();await expect(page.getByRole('checkbox',{name:'Hillshade',exact:true})).toBeChecked();
  await page.getByRole('button',{name:'Create public view link',exact:true}).click();const link=await page.getByLabel('Public view link',{exact:true}).inputValue();expect(link).not.toMatch(/token|credential|terrain_cookie|fixture\/admission/);
  // The ordinary map may overzoom, while the elevation source retains z14.
  const zoom=async()=>Number((await page.getByLabel('Map view',{exact:true}).innerText()).match(/z([0-9.]+)/)![1]);
  for(let n=0;n<10&&await zoom()<22;n++){const before=await zoom();await page.getByRole('button',{name:'Zoom in',exact:true}).click({timeout:15000});await expect.poll(zoom,{timeout:10000}).toBeGreaterThan(before);}
  await expect(page.getByLabel('Map view',{exact:true})).toContainText('z22.00',{timeout:15000});
  expect((await page.request.post(control+'?admitted=0')).status()).toBe(204);
  // Observe automatic current-admission polling. A manual check is unnecessary
  // and can race the intentional removal of the provenance block beneath it.
  await expect(elevation).toContainText('unavailable',{timeout:8500});await expect(page.getByRole('checkbox',{name:'Terrain',exact:true})).not.toBeChecked();await expect(page.getByRole('checkbox',{name:'Hillshade',exact:true})).not.toBeChecked();
  await page.getByRole('button',{name:'Streets',exact:true}).click({timeout:15000});await expect(map).toHaveText('Streets map ready.',{timeout:25000});
  await page.screenshot({path:info.outputPath('terrain-withdrawn-streets.png'),fullPage:true,timeout:30000});
  await Promise.all(bodies);for(const r of requests){expect(r.cookie).toBeUndefined();expect(r.authorization).toBeUndefined();const z=r.url.match(/\/dem\/(\d+)\//);if(z)expect(Number(z[1])).toBeLessThanOrEqual(14);}
  expect(errors).toEqual([]);expect(unexpected).toEqual([]);
 }finally{
  await Promise.all(bodies);await fs.writeFile(info.outputPath('terrain-network.json'),JSON.stringify({requests,errors,unexpected,scope:'Owned synthetic analytic elevation, actual HTTP/MapLibre/control/pixel checks; no real DEM admission or Java claim'},null,2));
 }
});
