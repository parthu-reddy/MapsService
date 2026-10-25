import {expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import {test,state,open,color,search,route} from './workspace-fixture';
const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,prefix=process.env.MAPS_POOL_BASE!,run=process.env.MAPS_E2E_RUN_DIR!;
test('workspace retains one pin across switch, real controls and renderer recreation',async({page,context,request,audit})=>{
 await request.post(origin+'/_fixture/publish?set=blue');await open(page);await expect.poll(()=>color(page,[0,123,141])).toBeGreaterThan(30);
 await request.post(origin+'/_fixture/publish?set=green');const fresh=await context.newPage();await open(fresh);await expect.poll(()=>color(fresh,[184,74,34])).toBeGreaterThan(30);
 await search(page);await route(page);const summary=await page.getByLabel('Selected route summary').textContent();
 await page.getByRole('button',{name:'Dark',exact:true}).click();await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});await page.getByRole('button',{name:'Retry map',exact:true}).click();await expect(state(page)).toHaveText('Dark map ready.',{timeout:25000});await expect(page.getByLabel('Selected route summary')).toHaveText(summary!);
 await request.post(origin+'/_fixture/outage?value=1');await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('RELEASE_UNAVAILABLE');await request.post(origin+'/_fixture/outage?value=0');await search(page);
 const contexts=audit.filter(r=>r.url.endsWith('/v1/context'));expect(contexts).toHaveLength(1);const pin=JSON.parse(contexts[0].body).release;
 const data=audit.filter(r=>r.url.includes('/v1/sets/'));expect(data.length).toBeGreaterThan(20);for(const r of data){expect(r.url).toContain('/v1/sets/'+pin+'/');expect(r.capture_failed).toBeFalsy();}
 expect(data.some(r=>r.url.includes('/search/features/')&&r.status===200)).toBe(true);expect(data.some(r=>r.url.endsWith('/graph/directions')&&r.status===200)).toBe(true);
 expect(audit.some(r=>r.url.includes('/api/v1/'))).toBe(false);
 const shots=path.join(run,'review');fs.mkdirSync(shots,{recursive:true});await page.screenshot({path:path.join(shots,'workspace-'+test.info().project.name+'.png'),fullPage:false,scale:'css',animations:'disabled'});await fresh.close();
});
test('expired workspace refuses old services until explicit reload recreates all state',async({page,context,request,audit})=>{
 await request.post(origin+'/_fixture/publish?set=blue');await open(page);await search(page);await route(page);await request.post(origin+'/_fixture/publish?set=green');const fresh=await context.newPage();await open(fresh);await fresh.close();await request.post(origin+'/_fixture/expire');
 await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('status',{name:'Map version status',exact:true})).toContainText('no longer available');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('RELEASE_RELOAD_REQUIRED');await expect(page.getByLabel('Selected route summary')).toHaveCount(0);
 const before=audit.filter(r=>r.url.endsWith('/v1/context'));expect(before).toHaveLength(1);await page.getByRole('button',{name:'Reload current map',exact:true}).click();await expect(state(page)).toContainText('map ready.',{timeout:25000});await expect(page.getByLabel('Selected route summary')).toHaveCount(0);await expect(page.getByLabel('Stop 1 longitude',{exact:true})).toHaveValue('');await expect.poll(()=>color(page,[184,74,34])).toBeGreaterThan(30);await search(page);await route(page);
 const pins=audit.filter(r=>r.url.endsWith('/v1/context')).map(r=>JSON.parse(r.body).release);expect(pins).toHaveLength(2);expect(pins[0]).not.toBe(pins[1]);
});
