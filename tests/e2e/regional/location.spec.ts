import {test as base,expect,type Page} from '@playwright/test';
import {writeFile} from 'node:fs/promises';
import {COPY} from '../../../apps/web/src/shell/copy';
import {openLevel,dropPinAt,searchFor} from '../shell';

const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!;
// Location owns request privacy and rendering, rather than immutable asset-byte
// verification. Reuse the mapexperience metadata observer pattern; the ordinary
// regional journey separately retains its full byte/hash/pin recorder.
const test=base.extend<{audit:{url:string;status?:number}[]}>({audit:[async({page,context,browser},use,info)=>{
 const rows:{url:string;status?:number}[]=[],errors:string[]=[],consoleRows:{type:string;text:string}[]=[];
 await context.route('**/*',async route=>{if(new URL(route.request().url()).origin!==origin){errors.push('unexpected_request_origin');await route.abort();}else await route.continue();});
 page.on('request',r=>rows.push({url:r.url()}));page.on('response',r=>rows.push({url:r.url(),status:r.status()}));
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>consoleRows.push({type:m.type(),text:m.text()}));
 await use(rows);
 const path=info.outputPath('location-network.json');await writeFile(path,JSON.stringify({project:info.project.name,browser:browser.version(),rows,errors,consoleRows},null,2));await info.attach('location-network',{path,contentType:'application/json'});
 expect(errors).toEqual([]);
},{auto:true}]});
const state=(page:Page)=>page.getByRole('status',{name:'Map status',exact:true});
test('regional location is visible inside coverage and honestly unavailable outside it',async({page,context,audit},info)=>{
 // Owned browser permission/sensor fixture; never request the operator's location.
 await context.grantPermissions(['geolocation']);
 await context.setGeolocation({longitude:77.60123,latitude:12.97654,accuracy:25});
 await page.addInitScript(()=>{
  const geo=navigator.geolocation,watch=geo.watchPosition.bind(geo),clear=geo.clearWatch.bind(geo),open=new Set<number>();
  geo.watchPosition=(ok,error,options)=>{const id=watch(p=>ok({coords:p.coords,timestamp:Date.now()} as GeolocationPosition),error,options);open.add(id);return id;};
  geo.clearWatch=id=>{open.delete(id);clear(id);};Object.assign(window,{openWatches:()=>open.size});
 });
 await page.goto(origin+'/');
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 const locate=page.getByRole('button',{name:'Locate me',exact:true});
 const status=page.getByRole('status',{name:'Location status',exact:true});
 const marker=page.locator('.maplibregl-marker');
 // Exercise the ordinary keyboard controls; no forced click or app-state injection.
 await locate.press('Enter');await expect(status).toContainText('Location shown');
 await expect(page.getByRole('region',{name:'Public map',exact:true})).toBeFocused();
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect(marker).toHaveCount(1);await expect(marker).toBeInViewport();
 // One answer ends the listening: nothing follows the device without a second press.
 expect(await page.evaluate(()=>(window as unknown as {openWatches():number}).openWatches())).toBe(0);
 const box=(await marker.boundingBox())!,map=(await page.locator('.map-canvas').boundingBox())!;
 expect(box.x).toBeGreaterThanOrEqual(map.x);expect(box.y).toBeGreaterThanOrEqual(map.y);
 expect(box.x+box.width).toBeLessThanOrEqual(map.x+map.width);expect(box.y+box.height).toBeLessThanOrEqual(map.y+map.height);
 await page.screenshot({path:info.outputPath('location-inside.png'),animations:'disabled'});
 await openLevel(page,'home');await page.getByRole('button',{name:'Clear location',exact:true}).press('Enter');await expect(marker).toHaveCount(0);
 for(const [longitude,latitude] of [[77.72,12.97654],[77.50,12.97654],[77.60123,13.08],[77.60123,12.88]]){
  await openLevel(page,'home');await page.getByRole('button',{name:'Clear location',exact:true}).press('Enter');await expect(status).toHaveText(COPY.location.cleared);await context.setGeolocation({longitude,latitude,accuracy:25});await expect(locate).toBeEnabled();await locate.press('Enter');
  await expect(status).toContainText('outside this preview');await expect(status).not.toContainText('Location shown');
  await expect(marker).toHaveCount(0);await expect(state(page)).toHaveText('Streets map ready.');
  await openLevel(page,'home');await expect(page.getByRole('button',{name:'Share',exact:true})).toBeDisabled();
 }
 await page.getByLabel('Longitude',{exact:true}).fill('77.6');await page.getByLabel('Latitude',{exact:true}).fill('12.975');
 await page.getByRole('button',{name:'Show coordinate',exact:true}).press('Enter');
 await expect(page.getByLabel('Map view',{exact:true})).toContainText('77.600000');
 for(const coordinate of ['77.60123','77.72','77.50','13.08','12.88']){
  expect(page.url()).not.toContain(coordinate);expect(audit.some(r=>r.url.includes(coordinate))).toBe(false);
  expect(await page.evaluate(()=>JSON.stringify({...localStorage,...sessionStorage}))).not.toContain(coordinate);
 }
 // Simulate only the browser sensor boundary; all following form requests and
 // native search/detail responses use the ordinary rendered product flow.
 for(const [code,message] of [[1,COPY.location.denied],[3,COPY.location.timedOut],[2,COPY.location.unavailable]] as const){
  await openLevel(page,'home');await page.getByRole('button',{name:'Clear location',exact:true}).press('Enter');await expect(status).toHaveText(COPY.location.cleared);
  await page.evaluate(code=>{Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition:(_ok:PositionCallback,fail?:PositionErrorCallback)=>{fail?.({code,message:'owned sensor failure',PERMISSION_DENIED:1,POSITION_UNAVAILABLE:2,TIMEOUT:3});return 1;},clearWatch:()=>{}}});},code);
  await expect(locate).toBeEnabled();await locate.press('Enter');await expect(status).toHaveText(message,{timeout:15000});await expect(marker).toHaveCount(0);
  // The centre is typed by hand; the reverse lookup and the category look around it.
  await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill('77.5857517');await page.getByLabel('Latitude',{exact:true}).fill('12.9235041');await page.getByRole('button',{name:'Show coordinate',exact:true}).press('Enter');await expect(page.getByLabel('Map view',{exact:true})).toContainText('77.585752');
  await openLevel(page,'results');await page.getByRole('button',{name:'Hospitals',exact:true}).press('Enter');await expect(page.getByLabel('Search results')).toContainText('Shanti Hospital');await expect(page.getByRole('button',{name:'Select osm:node:303924572',exact:true})).toBeVisible();
  await dropPinAt(page,'77.5857517','12.9235041');await expect(page.getByRole('region',{name:'Address',exact:true}).getByRole('button',{name:'Select osm:node:303924572',exact:true})).toBeVisible();
  await searchFor(page,'Shanti Hospital');await page.getByRole('button',{name:'Select osm:node:303924572',exact:true}).press('Enter');await expect(page.getByLabel('Selected search detail')).toContainText('osm:node:303924572');
  await expect(state(page)).toContainText('map ready.');expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 }
 await page.screenshot({path:info.outputPath('location-outside.png'),animations:'disabled'});
});
