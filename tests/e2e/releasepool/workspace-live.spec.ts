import {expect} from '@playwright/test';
import {test,state,open,color,route} from './workspace-fixture';

const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,prefix=process.env.MAPS_POOL_BASE!;

test('live MVT search and native directions share the workspace pin through recreation and revocation',async({page,request,audit},info)=>{
 await request.post(origin+'/_fixture/admission?deny=0');
 if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'){
  // Labelled HTTP discovery fault; recovery uses the rendered Check again
  // control and the real normally configured process, without a page reload.
  const bootstrap=origin+prefix+'bootstrap';
  await page.route(bootstrap,route=>route.fulfill({status:503,contentType:'application/json',body:'{}'}));
  await page.goto(origin+process.env.MAPS_POOL_UI_BASE+'?lon=77.6&lat=12.97&z=12');
  await expect(page.getByLabel('Search the map',{exact:true})).toBeDisabled();
  await page.unroute(bootstrap);
  await page.getByRole('button',{name:'Check again',exact:true}).click();
  await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 }else await open(page);
 if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'){
  const bootstrap=audit.find(r=>r.url.endsWith('/api/v1/release/bootstrap'));
  expect(bootstrap?.status).toBe(200);expect(JSON.parse(bootstrap.body)).toEqual({version:1,base:prefix});
 }
 // The independently authored native street style paints roads #b16b29.
 await expect.poll(()=>color(page,[177,107,41])).toBeGreaterThan(20);
 await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Meridian Test Cafe');
 await page.getByRole('button',{name:'Search places',exact:true}).click();
 await page.getByRole('button',{name:'Select osm:node:101',exact:true}).click();
 await expect(page.getByLabel('Selected search detail')).toContainText('Meridian Test Cafe');
 await page.getByRole('button',{name:'Load source detail',exact:true}).click();
 await expect(page.getByLabel('Canonical feature detail')).toContainText('Meridian Test Cafe');
 await expect(page.getByRole('status',{name:'Source feature status',exact:true})).toHaveText('Source detail loaded from this map version.');
 await page.getByRole('button',{name:'Use as start',exact:true}).click();
 await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('osm:node:101');
 await route(page,[[1,['77.65','12.95']],[2,['77.655','12.95']]]);
 const summary=await page.getByLabel('Selected route summary').textContent();
 await page.getByRole('button',{name:'Dark',exact:true}).click();
 await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await page.getByRole('button',{name:'Retry map',exact:true}).click();
 await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});
 await expect(page.getByLabel('Selected route summary')).toHaveText(summary!);

 // Exercise existing postal controls through the normally configured pin.
 await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('pin:123456');
 await page.getByRole('button',{name:'Search places',exact:true}).click();
 await page.getByRole('button',{name:'Explore PIN boundary',exact:true}).click();
 await expect(page.getByLabel('Indian PIN',{exact:true})).toHaveValue('123456');
 await page.getByRole('button',{name:'Search PIN',exact:true}).click();
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 1 of 1 edge neighbours.');
 await expect(page.getByLabel('Postal neighbours')).toContainText('234567');
 await page.getByLabel('Include corner contacts',{exact:true}).check();
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 2 of 2 edge and corner contacts.');
 await expect(page.getByLabel('Postal neighbours')).toContainText('Corner contact · 0.00 m');
 await page.getByRole('button',{name:'Streets',exact:true}).click();
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 2 of 2 edge and corner contacts.');
 await page.getByRole('button',{name:'Retry map',exact:true}).click();
 await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByLabel('Postal page count')).toHaveText('Showing 2 of 2 edge and corner contacts.');
 const contexts=audit.filter(r=>r.url.endsWith('/v1/context'));
 expect(contexts).toHaveLength(1);
 const pin=JSON.parse(contexts[0].body).release;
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
 await page.getByRole('button',{name:'Search places',exact:true}).click();
 await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('RELEASE_UNAVAILABLE');
 await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
 await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('RELEASE_UNAVAILABLE');
 // Independent transport check: revoked native tiles cannot escape the same gate.
 const tile=data.find(r=>r.url.endsWith('/tiles/map.json'))!;
 const denied=await request.get(tile.url);expect(denied.status()).toBe(503);expect(denied.headers()['cache-control']).toBe('no-store');
 await request.post(origin+'/_fixture/admission?deny=0');
 await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
 await expect(page.getByRole('button',{name:'Calculate directions',exact:true})).toBeEnabled();
 expect(audit.filter(r=>r.url.endsWith('/v1/context'))).toHaveLength(1);
});
