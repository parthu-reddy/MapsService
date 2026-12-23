import {test,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {LABEL} from '../../../apps/web/src/shell/copy';
import {openLevel,typeStop} from '../shell';

// Anonymous route journey on the deployed site: open the map, enter two Bengaluru stops, and see the route
// the release service answered drawn with its distance, time and instructions. Reached through Cloudflare, Caddy, the
// ApiGateway policy, the release service and Valhalla.
const origin=process.env.MAPS_STAGING_ORIGIN!;
if(!/^https:\/\/[a-z0-9.-]+$/.test(origin??''))throw Error('Use python3 scripts/e2e/staging.py');
const stops=[['77.592','12.97'],['77.608','12.97']];
// A route answer slower than this fails the journey; the service budget itself is checked on the VM (route_latency).
const ROUTE_ANSWER_MS=3000;

// Chromium can drop a protocol response body once the page consumed its stream. Observe a clone of the app's own
// directions response instead; it is never replaced, refetched or replayed.
async function captureDirections(p:Page){
 await p.addInitScript(()=>{
  const w=window as typeof window&{__mapsDirections?:Promise<unknown>[]};w.__mapsDirections=[];
  const original=window.fetch.bind(window);
  window.fetch=async(...args:Parameters<typeof original>)=>{
   const response=await original(...args);
   if(response.url.endsWith('/graph/directions'))w.__mapsDirections!.push(response.clone().json());
   return response;
  };
 });
}
const directions=(p:Page)=>p.getByRole('region',{name:'Directions',exact:true});
const status=(p:Page,name:string)=>p.getByRole('status',{name,exact:true});

test('an anonymous visitor gets car directions between two Bengaluru stops',async({page},info)=>{
 const errors:string[]=[],network:unknown[]=[],opened=new Map<object,{url:string;at:number}>(),slow:unknown[]=[];
 // Requests that never finish, or take over 2 s, are kept so a stall names the resource that caused it.
 page.on('request',r=>opened.set(r,{url:new URL(r.url()).pathname,at:Date.now()}));
 const closed=(r:object)=>{const o=opened.get(r);opened.delete(r);if(o&&Date.now()-o.at>2000)slow.push({url:o.url,ms:Date.now()-o.at});};
 page.on('requestfinished',closed);page.on('requestfailed',closed);
 page.on('pageerror',e=>errors.push('pageerror: '+e.message));
 page.on('console',m=>{if(m.type()==='error')errors.push('console: '+m.text());});
 page.on('requestfailed',r=>network.push({url:new URL(r.url()).pathname,failure:r.failure()?.errorText}));
 page.on('response',r=>{if(new URL(r.url()).origin===origin)network.push({url:new URL(r.url()).pathname,status:r.status()});});
 try{
  await captureDirections(page);
  await page.goto(origin+'/');
  await expect(status(page,'Map status')).toHaveText('Streets map ready.',{timeout:30000});
  await openLevel(page,'directions');
  const answered=page.waitForResponse(r=>r.url().endsWith('/graph/directions')&&r.request().method()==='POST',{timeout:15000});
  // Directions calculate by themselves as soon as the last stop is known, so the clock starts at its question.
  let started=0;page.on('request',r=>{if(r.url().endsWith('/graph/directions'))started=Date.now();});
  for(const [i,[lon,lat]] of stops.entries())await typeStop(page,i+1,lon,lat);
  const response=await answered,elapsed=Date.now()-started;
  network.push({route_answer_ms:elapsed});
  expect(response.status()).toBe(200);
  const body:any=await page.evaluate(async()=>{const all=(window as typeof window&{__mapsDirections:Promise<unknown>[]}).__mapsDirections;return all.length===1?await all[0]:{captured:all.length};});
  expect(body.routes).toHaveLength(1);
  const route=body.routes[0];
  expect(route.id).toMatch(/^sha256:[0-9a-f]{64}$/);
  // Each leg starts and ends at the requested stops (within the 50 m snap the service allows).
  const first=route.legs[0].coordinates[0],last=route.legs.at(-1).coordinates.at(-1);
  for(const [point,stop] of [[first,stops[0]],[last,stops[1]]])
   for(const axis of [0,1])expect(Math.abs(point[axis]-Number(stop[axis]))).toBeLessThan(.0005);
  expect(elapsed).toBeLessThan(ROUTE_ANSWER_MS);
  await expect(status(page,'Directions status')).toHaveText(LABEL.directionsReady,{timeout:10000});
  // The summary shows the answered distance and time, not a placeholder.
  const km=(route.distance_m/1000).toFixed(2);
  await expect(page.getByLabel(LABEL.selectedRouteSummary,{exact:true})).toContainText(`Route 1 · ${km} km`);
  await expect(page.getByLabel(LABEL.selectedRouteSummary,{exact:true})).toContainText(/\d+ min/);
  await directions(page).getByRole('button',{name:LABEL.steps,exact:true}).click();
  const steps=page.getByLabel(LABEL.selectedRouteInstructions,{exact:true}).getByRole('button');
  await expect(steps).toHaveCount(route.legs.reduce((n:number,leg:{maneuvers:unknown[]})=>n+leg.maneuvers.length,0));
  await page.screenshot({path:info.outputPath('route.png'),animations:'disabled'});
  expect(errors).toEqual([]);
 }finally{
  await fs.mkdir(info.outputDir,{recursive:true});
  const unfinished=[...opened.values()].map(o=>({url:o.url,open_ms:Date.now()-o.at}));
  await fs.writeFile(info.outputPath('diagnostics.json'),JSON.stringify({project:info.project.name,errors,slow,unfinished,network},null,2));
 }
});
