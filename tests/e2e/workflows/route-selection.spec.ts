import {test,expect} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {observeResources,resourceCounts} from '../areas/resources';
import {retainedDOM} from './retained';
import {MAP_ONLY,openLevel} from '../shell';

// Distinct from the long style/context journey: actually repeat the user action
// that replaces a route, checking one completed native read per explicit load.
test('repeated saved route selection releases prior state with one request per action',async({page,context,browserName},info)=>{
 test.setTimeout(60000);const url=process.env.MAPS_PRIVATE_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!,errors:string[]=[],reads:{status:number;url:string}[]=[],mutations:string[]=[],rows:any[]=[];
 page.on('pageerror',e=>errors.push(e.message));
 await context.route('**/*',async route=>{if(![new URL(url).origin,origin].includes(new URL(route.request().url()).origin)){errors.push('unexpected_origin');await route.abort();}else await route.continue();});
 page.on('response',r=>{if(r.url().includes('/api/v1/saved-routes/'))reads.push({status:r.status(),url:r.url()});});
 page.on('request',r=>{if(['POST','PUT','PATCH','DELETE'].includes(r.method()))mutations.push(r.method());});
 // Each session poll revalidates the loaded route once (scopes.ts validateScopes); that read is not a selection read.
 let polls=0;page.on('request',r=>{if(r.url().endsWith('/api/v1/auth/session'))polls++;});
 await observeResources(page);await page.goto(url);await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});
 const fixture=await(await context.request.get(new URL('api/fixture-workflow',url).href)).json();
 // Heap and DOM counters come from Chrome DevTools; the reads, rendering, access and object-count assertions run in every engine.
 const cdp=browserName==='chromium'?await context.newCDPSession(page):null;await cdp?.send('HeapProfiler.enable');await cdp?.send('Performance.enable');
 try{
  await openLevel(page,'account');
  for(let cycle=0;cycle<4;cycle++){
   if(cycle){await page.getByRole('button',{name:'Clear saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toHaveCount(0);}
   const before=reads.length,pollsBefore=polls,started=Date.now();await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.route_id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();
   await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);
   await expect.poll(async()=>{const png=PNG.sync.read(await page.locator('.map-canvas').screenshot({style:MAP_ONLY}));let n=0;for(let i=0;i<png.data.length;i+=4)if(Math.abs(png.data[i]-161)<4&&Math.abs(png.data[i+1]-63)<4&&Math.abs(png.data[i+2]-130)<4)n++;return n;}).toBeGreaterThan(20);
   expect(reads.length-before).toBeGreaterThanOrEqual(1);expect(reads.length-before-1,'reads beyond the selection read must each follow a session poll').toBeLessThanOrEqual(polls-pollsBefore+1);expect(reads.at(-1)!.status).toBe(200);
   await cdp?.send('HeapProfiler.collectGarbage');const metrics=cdp?(await cdp.send('Performance.getMetrics')).metrics:null,heap=metrics?.find((m:{name:string})=>m.name==='JSHeapUsedSize')!.value??null,dom=cdp?await retainedDOM(page,cdp):null,resources=await resourceCounts(page),maps=await page.evaluate(()=>(window as any).__mapsResourceSnapshot?.());
   expect(maps).toHaveLength(1);rows.push({cycle,elapsed_ms:Date.now()-started,reads:reads.length-before,polls:polls-pollsBefore,heap,dom,resources,maps});const baseline=rows[0];
   expect(maps).toEqual(baseline.maps);expect(resources.workers).toBe(baseline.resources.workers);expect(resources.keydown).toBe(baseline.resources.keydown);expect(resources.blobURLs).toBe(baseline.resources.blobURLs);expect(resources.webgl).toBe(1);expect(resources.canvases).toBe(1);
   for(const kind of ['Buffer','Texture','Program'] as const)expect(resources.gpu[kind]).toBeLessThanOrEqual(baseline.resources.gpu[kind]+8);
   if(cdp){expect(heap!).toBeLessThanOrEqual(baseline.heap+12*1024*1024);expect(dom!.nodes).toBeLessThanOrEqual(baseline.dom.nodes+100);expect(dom!.jsEventListeners).toBeLessThanOrEqual(baseline.dom.jsEventListeners+20);}
  }
  expect(reads.length).toBeGreaterThanOrEqual(4);expect(reads.length-4).toBeLessThanOrEqual(polls);expect(mutations).toEqual([]);expect(errors).toEqual([]);
 }finally{await fs.writeFile(info.outputPath('route-selection-resources.json'),JSON.stringify({rows,reads,polls,mutations,errors,scope:'Four actual UI loads and three clears against the owned native saved-route store; complements the unchanged24cycle style/editor/remount/context-loss resource journey.'},null,2));await cdp?.detach();}
});
