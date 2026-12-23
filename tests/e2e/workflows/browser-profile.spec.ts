import {test,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {createHash} from 'node:crypto';
import {MAP_ONLY,openLevel,rebuildMap} from '../shell';

// Keep this measurement in the existing actual-store workflow fixture. Public
// search/postal responses are explicit retained native captures at HTTPS ingress;
// saved-route and editor validation requests execute the current Go/PostGIS code.
test('cold warm viewports and neighbour route edit journeys retain network CPU measurements',async({browser,browserName},info)=>{
 test.setTimeout(240000);
 // Network and CPU shaping, the request log and the trace are Chrome DevTools features; other engines run the same journeys unshaped.
 const chrome=browserName==='chromium';
 const url=process.env.MAPS_ASSET_CLIENT!,privateURL=process.env.MAPS_PRIVATE_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!;
 const contractRaw=await fs.readFile(new URL('../../../config/contracts/workloads.v1.json',import.meta.url),'utf8'),contractHash=createHash('sha256').update(contractRaw).digest('hex'),contract=JSON.parse(contractRaw);
 const target=contract.latency_targets.find((r:{id:string})=>r.id==='viewport_usable');
 const profile=contract.device_profile.emulation;
 expect(profile).toEqual({download_mbps:10,upload_mbps:2,rtt_ms:80,cpu_slowdown:4});
 const samples:any[]=[],journeys:any[]=[],network:any[]=[],errors:string[]=[],commands:any[]=[],traces:any[]=[];
 const allowed=new Set([new URL(url).origin,new URL(privateURL).origin,origin]);
 const quantile=(values:number[],p:number)=>[...values].sort((a,b)=>a-b)[Math.ceil(values.length*p)-1];
 let phase='setup';
 const pixels=async(p:Page)=>{
  const png=PNG.sync.read(await p.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}));
  let varied=0;const first=png.data.subarray(0,3);
  for(let i=0;i<png.data.length;i+=4)if(Math.abs(png.data[i]-first[0])+Math.abs(png.data[i+1]-first[1])+Math.abs(png.data[i+2]-first[2])>40)varied++;
  expect(varied).toBeGreaterThan(500);
 };
 try{
  for(let iteration=0;iteration<8;iteration++){
   const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:1000},locale:'en-US',timezoneId:'Asia/Kolkata'});
   const page=await context.newPage(),cdp=chrome?await context.newCDPSession(page):null;
   await page.addInitScript(()=>{
    const tasks:{start_ms:number;duration_ms:number}[]=[];
    if(PerformanceObserver.supportedEntryTypes.includes('longtask'))new PerformanceObserver(list=>{for(const e of list.getEntries())tasks.push({start_ms:e.startTime,duration_ms:e.duration});}).observe({type:'longtask',buffered:true});
    (window as any).__profile={tasks,usable:null,pending:true};
    const observer=new MutationObserver(()=>{
     const status=document.querySelector('[aria-label="Map status"]');
     if(!/^(Streets|Dark) map ready\.$/.test(status?.textContent??''))(window as any).__profile.pending=true;
     if(/^(Streets|Dark) map ready\.$/.test(status?.textContent??'')&&(window as any).__profile.pending&&(window as any).__profile.usable===null)
      requestAnimationFrame(()=>requestAnimationFrame(()=>{if((window as any).__profile.usable===null)(window as any).__profile.usable=performance.now();}));
    });observer.observe(document,{subtree:true,childList:true,characterData:true});
   });
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(!allowed.has(new URL(r.url()).origin))errors.push('unexpected_origin');});
   cdp?.on('Network.requestWillBeSent',e=>network.push({kind:'request',iteration,phase,id:e.requestId,url:e.request.url,method:e.request.method,timestamp:e.timestamp}));
   cdp?.on('Network.requestWillBeSentExtraInfo',e=>network.push({kind:'condition',iteration,phase,id:e.requestId,condition:e.appliedNetworkConditionsId}));
   cdp?.on('Network.responseReceived',e=>network.push({kind:'response',iteration,phase,id:e.requestId,status:e.response.status,url:e.response.url,timing:e.response.timing,from_disk_cache:e.response.fromDiskCache,from_service_worker:e.response.fromServiceWorker,timestamp:e.timestamp}));
   cdp?.on('Network.loadingFinished',e=>network.push({kind:'finished',iteration,phase,id:e.requestId,encoded_bytes:e.encodedDataLength,timestamp:e.timestamp}));
   try{
    await cdp?.send('Network.enable');
    const conditions={urlPattern:'',latency:profile.rtt_ms,downloadThroughput:profile.download_mbps*1000000/8,uploadThroughput:profile.upload_mbps*1000000/8};
    const rules=cdp?await cdp.send('Network.emulateNetworkConditionsByRule',{matchedNetworkConditions:[conditions]}):null;
    await cdp?.send('Emulation.setCPUThrottlingRate',{rate:profile.cpu_slowdown});
    if(rules){commands.push({iteration,network:conditions,rule_ids:rules.ruleIds,cpu_slowdown:profile.cpu_slowdown});expect(rules.ruleIds).toHaveLength(1);}
    // Clear/disable only this owned browser context's HTTP cache. This never
    // claims cold OS buffers, DB pages, engine state or geographical latency.
    await cdp?.send('Network.clearBrowserCache');await cdp?.send('Network.setCacheDisabled',{cacheDisabled:true});
    const events:any[]=[];cdp?.on('Tracing.dataCollected',e=>events.push(...e.value));
    if(iteration===0)await cdp?.send('Tracing.start',{categories:'devtools.timeline,blink.user_timing,loading',transferMode:'ReportEvents'});
    const theme=iteration%2?'Dark':'Streets',destination=url+(iteration%2?'?style=dark':'');
    for(const cache of ['cold','warm']){
     phase=cache;
     if(cache==='cold')await page.goto(destination);
     else{
      await cdp?.send('Network.setCacheDisabled',{cacheDisabled:false});
      await rebuildMap(page,()=>page.evaluate(()=>{(window as any).__profile.usable=null;(window as any).__profile.pending=false;performance.mark('profile-warm-start');}));
     }
     await expect(page.getByRole('status',{name:'Map status'})).toHaveText(theme+' map ready.',{timeout:25000});
     await page.waitForFunction(()=>(window as any).__profile.usable!==null);
     const row=await page.evaluate((cache)=>{
      const data=(window as any).__profile,start=cache==='cold'?0:performance.getEntriesByName('profile-warm-start').at(-1)!.startTime;
      return {start_ms:start,usable_ms:data.usable,elapsed_ms:data.usable-start,tasks:data.tasks.filter((t:any)=>t.start_ms>=start&&t.start_ms<=data.usable),resources:performance.getEntriesByType('resource').filter(r=>r.startTime>=start).map(r=>r.toJSON()),navigation:performance.getEntriesByType('navigation').map(r=>r.toJSON()),dpr:devicePixelRatio,viewport:[innerWidth,innerHeight]};
     },cache);
     expect(row.elapsed_ms).toBeGreaterThan(0);
     samples.push({iteration,cache,theme,...row});await pixels(page);
    }
    if(rules)expect(network.some(r=>r.kind==='condition'&&r.iteration===iteration&&r.condition===rules.ruleIds[0])).toBe(true);
    // Original journeys run once per style under the same shaping, using real
    // controls. They are not direct state writes or Playwright route fulfillments.
    if(iteration<2){
     phase='journeys';const started=()=>performance.now();
     const browserNow=()=>page.evaluate(()=>performance.now());
     const detail=(start:number)=>page.evaluate(start=>({browser_start_ms:start,browser_end_ms:performance.now(),long_tasks:(window as any).__profile.tasks.filter((t:any)=>t.start_ms>=start),resources:performance.getEntriesByType('resource').filter(r=>r.startTime>=start).map(r=>r.toJSON())}),start);
     await openLevel(page,'results');let start=started(),browserStart=await browserNow();await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('123456');await page.getByRole('button',{name:'Search places',exact:true}).click();await page.getByRole('button',{name:'Explore PIN boundary',exact:true}).click();
     await expect(page.getByRole('status',{name:'Postal status'})).toContainText('loaded');await expect(page.getByLabel('Postal page count')).toHaveText('Showing 16 of 17 edge neighbours.');
     journeys.push({iteration,operation:'neighbour',network_inclusive_ms:started()-start,...await detail(browserStart),source:'explicit retained native public HTTPS transport'});
     const fixture=await(await context.request.get(new URL('api/fixture-workflow',url).href)).json();
     // The client hides saved routes while a national release is attached, so the route and area journeys use the private origin.
     await page.goto(privateURL+(iteration%2?'?style=dark':''));await expect(page.getByRole('status',{name:'Map status'})).toHaveText(theme+' map ready.',{timeout:25000});
     await openLevel(page,'directions');await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.route_id);start=started();browserStart=await browserNow();await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);
     journeys.push({iteration,operation:'route',network_inclusive_ms:started()-start,...await detail(browserStart),source:'actual current native saved-route read'});
     await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();const dialog=page.getByRole('dialog',{name:'Area studio'});
     await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:'Shaped network draft',attributes:{zero:0},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}}));
     await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();
     await dialog.getByLabel('Area longitude',{exact:true}).fill('77.6001');await dialog.getByLabel('Area latitude',{exact:true}).fill('12.9741');await dialog.getByRole('button',{name:'Apply area coordinate',exact:true}).click();
     expect(JSON.parse((await dialog.getByLabel('Area draft',{exact:true}).textContent())!).feature.geometry.coordinates[0][0]).toEqual([77.6001,12.9741]);
     start=started();browserStart=await browserNow();await dialog.getByRole('button',{name:'Validate area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Area status'})).toContainText('Server validation complete');
     journeys.push({iteration,operation:'edit',network_inclusive_ms:started()-start,...await detail(browserStart),source:'actual current native Go geometry validation'});
     await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();
    }
    if(iteration===0&&cdp){
     const ended=new Promise<void>(resolve=>cdp.once('Tracing.tracingComplete',()=>resolve()));await cdp.send('Tracing.end');await ended;
     await fs.writeFile(info.outputPath('browser-lab-trace.json'),JSON.stringify({traceEvents:events}));traces.push('browser-lab-trace.json');
    }
   }finally{await cdp?.detach();await context.close();}
  }
  expect(samples).toHaveLength(16);expect(journeys).toHaveLength(6);expect(errors).toEqual([]);
 }finally{
  const summaries=Object.fromEntries(['cold','warm'].map(cache=>{
   const rows=samples.filter(r=>r.cache===cache),values=rows.map(r=>r.elapsed_ms),p75=values.length?quantile(values,.75):null,p95=values.length?quantile(values,.95):null;
   return [cache,{count:values.length,p75_ms:p75,p95_ms:p95,p75_target_ms:contract.additional_targets.viewport_p75_ms,p95_target_ms:target.p95_ms,p75_met:p75!==null&&p75<=contract.additional_targets.viewport_p75_ms,p95_met:p95!==null&&p95<=target.p95_ms,long_tasks:rows.reduce((n,r)=>n+r.tasks.length,0),long_task_ms:rows.reduce((n,r)=>n+r.tasks.reduce((s:number,t:any)=>s+t.duration_ms,0),0)}];
  }));
  await fs.writeFile(info.outputPath('browser-lab-measurements.json'),JSON.stringify({contract_sha256:contractHash,profile,browser:browser.version(),samples,journeys,summaries,network,commands,traces,errors,shaped:chrome,scope:(chrome?'':browser.browserType().name()+' run: UNSHAPED, no network/CPU throttling, request log, long tasks or trace; journeys and data assertions only. Chromium text follows. ')+'Local pinned Chromium 1280x1000 software rendering; network/CPU shaped browser measurements. Warm repeats map in same document retaining loaded application code; HTTP cache hits are observed, never assumed. Cold browser HTTP cache reset, not DB/OS/engine cold. Public postal is retained native HTTPS replay; route/editor are actual current native reads/validation. Timing targets are compared without alteration; misses remain failed performance objectives. No worldwide latency, rated capacity, Java or physical hardware claim.',capacity_rated:false},null,2));
 }
});
