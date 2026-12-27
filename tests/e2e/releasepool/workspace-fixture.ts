import {test as base,expect,type Page} from '@playwright/test';
import {PNG} from 'pngjs';
import {writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {MAP_ONLY,openLevel,searchFor,typeStop} from '../shell';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
const origin=process.env.MAPS_POOL_BROWSER_ORIGIN!,prefix=process.env.MAPS_POOL_BASE!,run=process.env.MAPS_E2E_RUN_DIR!;
export const test=base.extend<{audit:any[];settleAudit:()=>Promise<void>}>({audit:[async({page,context,playwright},use,info)=>{
 const forward=await playwright.request.newContext();
 const direct=process.env.MAPS_PHONE_PREVIEW==='owned-development';
 const rows:any[]=[],pending:Promise<unknown>[]=[],errors:string[]=[],consoleRows:any[]=[];
 const forwardResponse=async(req:any)=>{
  expect(new URL(req.url()).origin).toBe(origin);
  const headers=await req.allHeaders();expect(headers.cookie).toBeUndefined();expect(headers.authorization).toBeUndefined();
  // The forwarding recorder must outlive the country's existing 22s UI
  // deadline; Playwright's inherited 6s action limit is not its API budget.
  const timeout=process.env.MAPS_COUNTRY_ROUTING==='1'&&new URL(req.url()).pathname.endsWith('/graph/directions')?25000:6000;
  const response=await forward.fetch(req.url(),{method:req.method(),headers,data:req.postDataBuffer()??undefined,maxRedirects:0,timeout});
  const body=await response.body();expect(body.length).toBeLessThanOrEqual(2097152);
  rows.push({url:req.url(),status:response.status(),headers:response.headers(),body:body.toString('utf8'),body_base64:body.toString('base64'),bytes:body.length,sha256:createHash('sha256').update(body).digest('hex'),capture:'forwarded_actual_response'});
  return {response,body};
 };
 (rows as any).forwardResponse=forwardResponse;
 await context.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>consoleRows.push({type:m.type(),text:m.text()}));
 if(direct)page.on('response',response=>{if(!response.url().startsWith(origin+prefix)||response.url().endsWith('.pbf')||!response.url().includes('/tiles/')&&response.headers()['x-maps-fixture-fault']!=='transport-outage')return;pending.push((async()=>{try{const [body,headers]=await Promise.all([response.status()===304||response.status()===204?Promise.resolve(Buffer.alloc(0)):response.body(),response.allHeaders()]);expect(body.length).toBeLessThanOrEqual(2097152);rows.push({url:response.url(),status:response.status(),headers,body:body.toString('utf8'),body_base64:body.toString('base64'),bytes:body.length,sha256:createHash('sha256').update(body).digest('hex'),capture:'observed_direct_https_response'});}catch(error){errors.push('direct_response_capture_failed:'+new URL(response.url()).pathname.split('/').slice(-2).join('/')+':'+(error instanceof Error?error.message.slice(0,180):'unknown'));}})());});
 // Observe the actual forwarded bytes before delivery, as in the existing
 // search/native-directions recorder. This also retains empty error bodies.
 await page.route(url=>url.pathname.includes('/v1/')||url.pathname.endsWith('/bootstrap'),async route=>{
  if(new URL(route.request().url()).origin!==origin){await route.abort();return;}
  // Configured startup's foundation fallback has separate account/capability
  // contracts. Only the public release namespace must omit browser credentials.
  if(process.env.MAPS_RELEASE_STARTUP==='owned-disposable'&&!route.request().url().startsWith(origin+prefix)){await route.continue();return;}
  const req=route.request(),headers=await req.allHeaders();expect(headers.cookie).toBeUndefined();expect(headers.authorization).toBeUndefined();
  // Keep text assets on the browser transport to preserve WebKit charset.
  // Capture binary PBF bytes before delivery: Chromium can evict their response
  // bodies when a later pan/style change replaces the tile requests.
  if(direct&&req.url().includes('/tiles/')&&!req.url().endsWith('.pbf')){await route.continue();return;}
  const {response,body}=await forwardResponse(req);await route.fulfill({response,body});
 });
 (rows as any).settle=async()=>{await Promise.all(pending);};
 await use(rows);await Promise.allSettled(pending);{const file=info.outputPath('workspace-network.json');await writeFile(file,JSON.stringify({rows,errors,consoleRows},null,2));await info.attach('workspace-network',{path:file,contentType:'application/json'});}await forward.dispose();expect(errors).toEqual([]);
}, {auto:true}],settleAudit:async({audit},use)=>{await use(async()=>{await (audit as any).settle();});}});
/** The contexts the browser pinned: one per startup document it read. It never asks v1/context itself. */
export function pins(audit:any[]):any[]{expect(audit.filter(r=>r.url.endsWith('/v1/context'))).toHaveLength(0);return audit.filter(r=>r.url.endsWith('/bootstrap')).map(r=>JSON.parse(r.body).context);}
export const state=(page:Page)=>page.getByRole('status',{name:'Map status',exact:true});
export async function open(page:Page){await page.goto(origin+(process.env.MAPS_POOL_UI_BASE??prefix)+'?lon=77.6&lat=12.97&z=12');await expect(state(page)).toHaveText('Streets map ready.',{timeout:25000});}
export async function color(page:Page,rgb:number[]){const p=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({scale:'css',animations:'disabled',style:MAP_ONLY}));let n=0;for(let i=0;i<p.data.length;i+=4)if(rgb.every((v,j)=>Math.abs(p.data[i+j]-v)<16))n++;return n;}
export const searchStatus=(page:Page)=>page.getByRole('status',{name:LABEL.searchStatus,exact:true});
export const directionsStatus=(page:Page)=>page.getByRole('status',{name:LABEL.directionsStatus,exact:true});
/** Where the chosen place came from, on its own card. */
export const provenance=(page:Page)=>page.locator('[data-level="place"] .search-provenance');
/** Searches for a name and opens one of the places it can mean. */
export async function find(page:Page,name:string,id:string){
 await searchFor(page,name);await expect(searchStatus(page)).toHaveText(COPY.search.pick,{timeout:15000});
 await page.getByRole('button',{name:'Select '+id,exact:true}).click();await expect(page.getByLabel(LABEL.selectedSearchDetail,{exact:true})).toBeVisible();
}
/** Uses the place on the card as the start or the destination, and proves the stop kept its source. */
export async function placeStop(page:Page,stop:1|2,id:string){
 // A place's card offers the way to it; swapping the stops starts the route there instead.
 await page.getByRole('button',{name:LABEL.directionsToHere,exact:true}).click();
 if(stop===1)await page.getByRole('button',{name:LABEL.swapStartAndDestination,exact:true}).click();
 await expect(page.getByLabel('Stop '+stop+' source',{exact:true})).toContainText(id);
}
export async function search(page:Page){await find(page,'Twin Stop','osm:node:9102');await placeStop(page,1,'osm:node:9102');}
/** Two exact stops. The route calculates itself once both are known. */
export async function route(page:Page,stops:readonly (readonly [number,readonly [string,string]])[]=[[1,['77.602','13.11']],[2,['77.638','13.11']]]){
 await openLevel(page,'directions');for(const [i,p] of stops)await typeStop(page,i,...p);
 await expect(directionsStatus(page)).toHaveText(LABEL.directionsReady,{timeout:20000});await expect(page.getByLabel('Selected route summary')).toBeVisible();
}
