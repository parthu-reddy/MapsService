import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import {PNG} from 'pngjs';
const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,prefix=process.env.MAPS_POOL_BASE!,run=process.env.MAPS_E2E_RUN_DIR!;
const test=base.extend<{audit:any[]}>({audit:[async({page,context,playwright},use,info)=>{
 const forward=await playwright.request.newContext();
 const rows:any[]=[],pending:Promise<unknown>[]=[],errors:string[]=[],consoleRows:any[]=[];
 await context.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>consoleRows.push({type:m.type(),text:m.text()}));
 // Observe the actual forwarded bytes before delivery, as in the existing
 // search/native-directions recorder. This also retains empty error bodies.
 await page.route('**/v1/**',async route=>{
  if(new URL(route.request().url()).origin!==origin){await route.abort();return;}
  const req=route.request(),headers=await req.allHeaders();expect(headers.cookie).toBeUndefined();expect(headers.authorization).toBeUndefined();
  const response=await forward.fetch(req.url(),{method:req.method(),headers,data:req.postDataBuffer()??undefined,maxRedirects:0});const body=await response.body();expect(body.length).toBeLessThanOrEqual(2097152);
  rows.push({url:route.request().url(),status:response.status(),headers:response.headers(),body:body.toString('utf8'),capture:'forwarded_actual_response'});await route.fulfill({response,body});
 });
 await use(rows);await Promise.allSettled(pending);await info.attach('workspace-network',{body:JSON.stringify({rows,errors,consoleRows},null,2),contentType:'application/json'});await forward.dispose();expect(errors).toEqual([]);
}, {auto:true}]});
const state=(page:Page)=>page.getByRole('status',{name:'Map status',exact:true});
async function open(page:Page){await page.goto(origin+prefix+'?lon=77.6&lat=12.97&z=12');await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});}
async function color(page:Page,rgb:number[]){const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({scale:'css',animations:'disabled'}));let n=0;for(let i=0;i<p.data.length;i+=4)if(rgb.every((v,j)=>Math.abs(p.data[i+j]-v)<16))n++;return n;}
async function search(page:Page){await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Twin Stop');await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('Choose a source result');await page.getByRole('button',{name:'Select osm:node:9102',exact:true}).click();await expect(page.getByLabel('Selected search detail')).toBeVisible();await page.getByRole('button',{name:'Use as start',exact:true}).click();await expect(page.getByLabel('Stop 1 source')).toContainText('osm:node:9102');}
async function route(page:Page){await page.getByRole('button',{name:'Check routing availability',exact:true}).click();await expect(page.getByRole('button',{name:'Calculate directions',exact:true})).toBeEnabled();for(const [i,p] of [[1,['77.602','13.11']],[2,['77.638','13.11']]] as const){await page.getByLabel(`Stop ${i} longitude`,{exact:true}).fill(p[0]);await page.getByLabel(`Stop ${i} latitude`,{exact:true}).fill(p[1]);}await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByLabel('Selected route summary')).toBeVisible();}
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
