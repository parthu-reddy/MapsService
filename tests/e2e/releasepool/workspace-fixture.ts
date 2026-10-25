import {test as base,expect,type Page} from '@playwright/test';
import {PNG} from 'pngjs';
import {createHash} from 'node:crypto';
const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,prefix=process.env.MAPS_POOL_BASE!,run=process.env.MAPS_E2E_RUN_DIR!;
export const test=base.extend<{audit:any[]}>({audit:[async({page,context,playwright},use,info)=>{
 const forward=await playwright.request.newContext();
 const rows:any[]=[],pending:Promise<unknown>[]=[],errors:string[]=[],consoleRows:any[]=[];
 await context.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>consoleRows.push({type:m.type(),text:m.text()}));
 // Observe the actual forwarded bytes before delivery, as in the existing
 // search/native-directions recorder. This also retains empty error bodies.
 await page.route('**/v1/**',async route=>{
  if(new URL(route.request().url()).origin!==origin){await route.abort();return;}
  // Configured startup's foundation fallback has separate account/capability
  // contracts. Only the public release namespace must omit browser credentials.
  if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'&&!route.request().url().startsWith(origin+prefix)){await route.continue();return;}
  const req=route.request(),headers=await req.allHeaders();expect(headers.cookie).toBeUndefined();expect(headers.authorization).toBeUndefined();
  const response=await forward.fetch(req.url(),{method:req.method(),headers,data:req.postDataBuffer()??undefined,maxRedirects:0});const body=await response.body();expect(body.length).toBeLessThanOrEqual(2097152);
  rows.push({url:route.request().url(),status:response.status(),headers:response.headers(),body:body.toString('utf8'),body_base64:body.toString('base64'),bytes:body.length,sha256:createHash('sha256').update(body).digest('hex'),capture:'forwarded_actual_response'});await route.fulfill({response,body});
 });
 await use(rows);await Promise.allSettled(pending);await info.attach('workspace-network',{body:JSON.stringify({rows,errors,consoleRows},null,2),contentType:'application/json'});await forward.dispose();expect(errors).toEqual([]);
}, {auto:true}]});
export const state=(page:Page)=>page.getByRole('status',{name:'Map status',exact:true});
export async function open(page:Page){await page.goto(origin+(process.env.MAPS_POOL_UI_BASE??prefix)+'?lon=77.6&lat=12.97&z=12');await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});}
export async function color(page:Page,rgb:number[]){const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({scale:'css',animations:'disabled'}));let n=0;for(let i=0;i<p.data.length;i+=4)if(rgb.every((v,j)=>Math.abs(p.data[i+j]-v)<16))n++;return n;}
export async function search(page:Page){await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Twin Stop');await page.getByRole('button',{name:'Search places',exact:true}).click();await expect(page.getByRole('status',{name:'Search status',exact:true})).toContainText('Choose a source result');await page.getByRole('button',{name:'Select osm:node:9102',exact:true}).click();await expect(page.getByLabel('Selected search detail')).toBeVisible();await page.getByRole('button',{name:'Use as start',exact:true}).click();await expect(page.getByLabel('Stop 1 source')).toContainText('osm:node:9102');}
export async function route(page:Page,stops:readonly (readonly [number,readonly [string,string]])[]=[[1,['77.602','13.11']],[2,['77.638','13.11']]]){await page.getByRole('button',{name:'Check routing availability',exact:true}).click();await expect(page.getByRole('button',{name:'Calculate directions',exact:true})).toBeEnabled();for(const [i,p] of stops){await page.getByLabel(`Stop ${i} longitude`,{exact:true}).fill(p[0]);await page.getByLabel(`Stop ${i} latitude`,{exact:true}).fill(p[1]);}await page.getByRole('button',{name:'Calculate directions',exact:true}).click();await expect(page.getByLabel('Selected route summary')).toBeVisible();}
