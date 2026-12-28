import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {observeResources,resourceCounts} from '../areas/resources';
import {backButton,chooseStyle,goHome,leaveSearch,MAP_ONLY,openLevel,openPIN,rebuildMap,searchFor,stopField} from '../shell';
import {COPY} from '../../../apps/web/src/shell/copy';
import {footprintBytes,retainedDOM,retainedGrowth} from './retained';
import {execFileSync} from 'node:child_process';
const url=process.env.MAPS_ASSET_CLIENT!,privateURL=process.env.MAPS_PRIVATE_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!;
const test=base.extend<{audit:void}>({audit:[async({page,context,browser},use,info)=>{
 const errors:string[]=[],network:any[]=[],console:any[]=[],pending:Promise<void>[]=[];
 await context.addCookies([{name:'workflow_canary',value:'private-cookie',url,secure:true,httpOnly:true},{name:'workflow_canary',value:'private-cookie',url:privateURL,secure:true,httpOnly:true}]);
 await context.route('**/*',async route=>{if(![new URL(url).origin,new URL(privateURL).origin,origin].includes(new URL(route.request().url()).origin)){errors.push('External request '+route.request().url());await route.abort();}else await route.continue();});
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>console.push({type:m.type(),text:m.text()}));
 page.on('requestfailed',r=>network.push({url:r.url(),failure:r.failure()}));const unsettled=new Map<number,string>();let responseSeq=0;page.on('response',r=>{const seq=++responseSeq;unsettled.set(seq,r.url());const p=(async()=>{const headers=await r.request().allHeaders();const entry:any={url:r.url(),status:r.status(),cookie:headers.cookie??null};if(/\/api\/v1\/(search|features|countries)/.test(r.url())&&headers.cookie?.includes('workflow_canary'))errors.push('Public API sent private cookie');if(r.url().includes('/api/'))try{entry.body=await Promise.race([r.json(),new Promise<never>((_,fail)=>setTimeout(fail,5000))]);}catch{/* a body lost to navigation is bounded, not awaited forever */}network.push(entry);})().finally(()=>unsettled.delete(seq));pending.push(p);});
 await use();await Promise.race([Promise.all(pending),new Promise(done=>setTimeout(done,20000))]);if(unsettled.size)errors.push('Response diagnostics never settled: '+[...unsettled.values()].join(' '));await fs.mkdir(info.outputDir,{recursive:true});await fs.writeFile(info.outputPath('diagnostics.json'),JSON.stringify({browser:browser.version(),errors,network,console},null,2));if(!page.isClosed())await page.screenshot({path:info.outputPath('final.png'),fullPage:true,animations:'disabled'});expect(errors).toEqual([]);
 },{auto:true}]});
async function ready(p:Page,theme='Streets'){await expect(p.getByRole('status',{name:'Map status'})).toHaveText(theme+' map ready.',{timeout:25000});}
async function open(p:Page,target=url){await p.goto(target);await ready(p);}
async function select(p:Page){await searchFor(p,'Twin Stop');await p.getByRole('button',{name:'Select osm:node:9102',exact:true}).click();await expect(p.getByLabel('Selected search detail')).toContainText('osm:node:9102');}
/** The place card may say why there is no place; it then holds no place, no actions, and nothing a link would carry. */
async function nothingSelected(p:Page){
 await expect(p.getByLabel('Search route endpoint')).toHaveCount(0);await expect(p.getByLabel('Selected search detail').filter({hasText:/9102|Twin Stop/})).toHaveCount(0);
 const link=new URL(await share(p)).searchParams;for(const key of ['feature','search_release','index'])expect(link.get(key)).toBeNull();
}
/** The link to the view shown: the Share button on the card, or on the account level, or on Layers where there is no account. */
async function share(p:Page){
 if(!await p.getByRole('button',{name:'Share',exact:true}).isVisible()){
  if(await leaveSearch(p).isVisible())await goHome(p);
  await openLevel(p,await p.getByRole('button',{name:/^Account(, needs attention)?$/}).count()?'account':'layers');
 }
 await expect(p.getByRole('button',{name:'Share',exact:true})).toBeEnabled();await p.getByRole('button',{name:'Share',exact:true}).click();return p.getByLabel('Public view link',{exact:true}).inputValue();}
async function purple(p:Page){const png=PNG.sync.read(await p.locator('.map-canvas').screenshot({style:MAP_ONLY}));let n=0;for(let i=0;i<png.data.length;i+=4)if(Math.abs(png.data[i]-161)<4&&Math.abs(png.data[i+1]-63)<4&&Math.abs(png.data[i+2]-130)<4)n++;return n;}

test('long session retains saved route and draft through style remount and native context recovery',async({page,context,browser,browserName},info)=>{
 test.setTimeout(300000);await observeResources(page);await open(page,privateURL);
 // Heap, DOM counters, GPU-process memory and snapshots come from Chrome DevTools. Everything else runs in every engine.
 const chrome=browserName==='chromium',cdp=chrome?await context.newCDPSession(page):null,browserCDP=chrome?await browser.newBrowserCDPSession():null;await cdp?.send('HeapProfiler.enable');await cdp?.send('Performance.enable');
 const fixture=await(await context.request.get(new URL('api/fixture-workflow',url).href)).json();
 // Logged from before the route is loaded, so the poll behind the first revalidation of the loop is on record.
 const requests:{cycle:number;url:string;method:string}[]=[];let cycle=-1;page.on('request',r=>{if(/\/api\/v1\//.test(r.url()))requests.push({cycle,url:r.url(),method:r.method()});});
 await openLevel(page,'account');await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.route_id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);await expect.poll(()=>purple(page)).toBeGreaterThan(20);
 await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();const dialog=page.getByRole('dialog',{name:'Area studio'});
 await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:'Long session retained draft',attributes:{literal:'<script>inert</script>',zero:0},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}}));
 await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();
 const samples:any[]=[];
 const snapshot=async()=>{
  await cdp?.send('HeapProfiler.collectGarbage');const metrics=cdp?(await cdp.send('Performance.getMetrics')).metrics:null;const heap=metrics?.find((m:{name:string})=>m.name==='JSHeapUsedSize')!.value??null,dom=cdp?await retainedDOM(page,cdp):null,resources=await resourceCounts(page),maps=await page.evaluate(()=>(window as any).__mapsResourceSnapshot?.());
  const gpuProcesses=browserCDP?(await browserCDP.send('SystemInfo.getProcessInfo')).processInfo.filter((p:{type:string})=>p.type.toLowerCase().includes('gpu')):[];if(chrome)expect(gpuProcesses.length).toBeGreaterThan(0);
  const gpuFootprints=gpuProcesses.map((p:{id:number})=>{expect(Number.isSafeInteger(p.id)&&p.id>0).toBe(true);return {pid:p.id,footprint_bytes:footprintBytes(execFileSync('/usr/bin/footprint',['-f','bytes','-p',String(p.id)],{encoding:'utf8',timeout:20000}))};});
  expect(maps).toHaveLength(1);expect(maps[0].role).toBe('workspace');expect(resources.webgl).toBe(1);expect(resources.canvases).toBe(1);return {cycle,heap,dom,...resources,maps,gpu_processes:gpuFootprints,gpu_process_footprint_bytes:gpuFootprints.reduce((n:number,row:{footprint_bytes:number})=>n+row.footprint_bytes,0)};
 };
 const started=Date.now();let complete=false,graphicsGrowth:number|null=null;
 try{
  for(cycle=0;cycle<24;cycle++){
   await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();await expect(dialog.getByRole('button',{name:'Draw new part',exact:true})).toBeEnabled({timeout:25000});await expect(dialog.getByLabel('Area name',{exact:true})).toHaveValue('Long session retained draft');
   await page.getByRole('button',{name:'Switch area style',exact:true}).click();await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();
   const theme=cycle%2===0?'Dark':'Streets';await chooseStyle(page,theme==='Dark'?'Dark':'Light');await ready(page,theme);
   await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);await expect.poll(()=>purple(page)).toBeGreaterThan(20);
   await rebuildMap(page);await ready(page,theme);await expect.poll(()=>purple(page)).toBeGreaterThan(20);
   if(cycle===5||cycle===13||cycle===21){
    const loss=await page.locator('.map-canvas canvas').evaluate(canvas=>{const gl=(canvas as HTMLCanvasElement).getContext('webgl2')??(canvas as HTMLCanvasElement).getContext('webgl'),extension=gl?.getExtension('WEBGL_lose_context');if(!extension)return false;extension.loseContext();setTimeout(()=>extension.restoreContext(),1000);return true;});expect(loss).toBe(true);await expect(page.getByRole('status',{name:'Map status'})).toHaveText(COPY.map.lostGraphics);await ready(page,theme);await expect.poll(()=>purple(page)).toBeGreaterThan(20);
   }
   if(cycle>=3&&cycle%4===3)samples.push(await snapshot());
  }
  const baseline=samples[0],last=samples.at(-1);expect(samples).toHaveLength(6);
  for(const row of samples){expect(row.workers).toBe(baseline.workers);expect(row.keydown).toBe(baseline.keydown);expect(row.blobURLs).toBe(baseline.blobURLs);expect(row.maps[0].sources).toBe(baseline.maps[0].sources);expect(row.maps[0].layers).toBe(baseline.maps[0].layers);expect(row.maps[0].listeners).toBeLessThanOrEqual(baseline.maps[0].listeners+4);if(chrome){expect(row.heap!).toBeLessThanOrEqual(baseline.heap+12*1024*1024);expect(row.dom!.jsEventListeners).toBeLessThanOrEqual(baseline.dom.jsEventListeners+20);expect(row.dom!.nodes).toBeLessThanOrEqual(baseline.dom.nodes+100);}for(const kind of ['Buffer','Texture','Program'] as const)expect(row.gpu[kind]).toBeLessThanOrEqual(baseline.gpu[kind]+8);}
  if(chrome){graphicsGrowth=retainedGrowth(samples.map(row=>({cycle:row.cycle,bytes:row.gpu_process_footprint_bytes})));expect(graphicsGrowth,'retained graphics-process memory').toBeLessThanOrEqual(64*1024*1024);}
  // No save was requested: renderer/editor cycling must create no mutation.
  expect(requests.filter(r=>['POST','PUT','PATCH','DELETE'].includes(r.method)&&!r.url.includes('/area-editor/import'))).toEqual([]);
  // Each session poll revalidates the loaded private route once (scopes.ts validateScopes). Every read during the cycles
  // must use up a poll sent before it, with no more than two in hand, so renderer or editor cycling alone can add none.
  let inHand=0;for(const r of requests){if(r.url.endsWith('/api/v1/auth/session'))inHand=Math.min(2,inHand+1);else if(r.method==='GET'&&r.url.includes('/api/v1/saved-routes/')){if(r.cycle>=0)expect(inHand,'saved-route read without a session poll, cycle '+r.cycle).toBeGreaterThan(0);inHand=Math.max(0,inHand-1);}}
  await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);expect(last.maps[0].sources).toBeGreaterThan(1);complete=true;
 }finally{
  if(!complete&&cdp){
   const detached=await cdp.send('DOM.getDetachedDomNodes');await fs.writeFile(info.outputPath('detached-dom.json'),JSON.stringify(detached,null,2));
   const chunks:string[]=[];cdp.on('HeapProfiler.addHeapSnapshotChunk',(event:{chunk:string})=>chunks.push(event.chunk));await cdp.send('HeapProfiler.takeHeapSnapshot',{reportProgress:false});await fs.writeFile(info.outputPath('failure.heapsnapshot'),chunks.join(''));
  }
  await fs.writeFile(info.outputPath('long-session-resources.json'),JSON.stringify({cycles:24,native_context_losses:3,elapsed_ms:Date.now()-started,samples,requests,browser_gpu_process_retained_growth_bytes:graphicsGrowth,budgets:{retained_heap_growth_bytes:12*1024*1024,dom_listener_growth:20,dom_node_growth:100,map_listener_growth:4,gpu_object_growth_per_kind:8,browser_gpu_process_footprint_growth_bytes:64*1024*1024},scope:'Actual UI style/editor/map remount and native WebGL context loss; weak observers, Chromium retained heap/DOM/GL object counts and CDP-owned browser GPU-process macOS footprint. No physical VRAM, eight-hour soak or Java identity claim.'},null,2));await cdp?.detach();await browserCDP?.detach();
 }
});
test('public selection filters and release pins roundtrip through style retry reload and another browser context',async({page,browser})=>{
 await open(page);await select(page);await openLevel(page,'layers');await page.getByLabel('Roads',{exact:true}).uncheck();await backButton(page).click();await page.getByRole('button',{name:'Directions to here',exact:true}).click();await page.getByRole('button',{name:'Swap start and destination',exact:true}).click();await expect(page.getByLabel('Stop 1 source',{exact:true})).toContainText('9102');await chooseStyle(page,'Dark');await ready(page,'Dark');await expect(page.getByLabel('Selected search detail')).toContainText('9102');await page.reload();await ready(page,'Dark');await expect(page.getByLabel('Selected search detail')).toContainText('9102');await expect(page.getByLabel('Roads',{exact:true})).not.toBeChecked();await expect(page.getByLabel('Stop 1 source',{exact:true})).toHaveCount(0);await openLevel(page,'directions');await expect(stopField(page,1)).toHaveValue('');
 const link=await share(page);const q=new URL(link).searchParams;expect(q.get('feature')).toBe('osm:node:9102');expect(q.get('search_release')).toMatch(/^[a-f0-9-]{36}$/);expect(q.get('index')).toMatch(/^sha256:[a-f0-9]{64}$/);expect(link).not.toMatch(/Twin|cookie|token|attributes|geometry|locations|endpoint/);
 const other=await browser.newContext({ignoreHTTPSErrors:true});try{const tab=await other.newPage();await tab.goto(link);await ready(tab,'Dark');await expect(tab.getByLabel('Selected search detail')).toContainText('9102');await expect(tab.getByLabel('Roads',{exact:true})).not.toBeChecked();}finally{await other.close();}
});
test('PIN boundary and corner filter remain release bound through style and public link reload',async({page})=>{
 await open(page);await openPIN(page,'123456');await expect(page.getByRole('status',{name:'Postal status'})).toContainText('loaded');await page.getByLabel('Include corner contacts',{exact:true}).check();await expect(page.getByRole('status',{name:'Postal status'})).toContainText('loaded');await chooseStyle(page,'Dark');await ready(page,'Dark');const link=await share(page);expect(new URL(link).searchParams.get('pin')).toBe('123456');expect(new URL(link).searchParams.get('corners')).toBe('1');await expect(page.getByLabel('Postal page count')).toContainText('of 18');await page.goto(link);await ready(page,'Dark');await expect(page.getByRole('region',{name:'Postal explorer'}).getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();await expect(page.getByRole('status',{name:'Postal status'})).toContainText('loaded');await expect(page.getByLabel('Include corner contacts',{exact:true})).toBeChecked();
});
// The list is opened by its key: from Layers, opening Layers again would go back past the card and end the selection.
test('selected public tile is refetched on style recreation and link opening',async({page})=>{
 await open(page);await searchFor(page,'lonlat:77.6,12.975');await ready(page);await page.locator('.map-canvas canvas').focus();await page.keyboard.press('?');const help=page.getByRole('dialog',{name:'Keyboard shortcuts'});await help.getByRole('button',{name:'In this view',exact:true}).click();const pick=help.getByRole('button',{name:'Inspect osm:way:1',exact:true});const label=await pick.getAttribute('aria-label');await pick.click();await expect(page.getByLabel('Feature inspector')).toContainText(label!.slice(8));await chooseStyle(page,'Dark');await ready(page,'Dark');await expect(page.getByLabel('Feature inspector')).toContainText(label!.slice(8));const link=await share(page);await page.goto(link);await ready(page,'Dark');await expect(page.getByRole('region',{name:'Feature inspector'})).toContainText(label!.slice(8));await page.locator('.map-canvas canvas').focus();await page.keyboard.press('ArrowRight');await ready(page,'Dark');
 // A selection survives a camera move (LiquidGlassMapsUX decision 5) and ends when its layers are filtered.
 const inspected=page.getByLabel('Feature inspector').filter({hasText:label!.slice(8)});await expect(inspected).toHaveCount(1);
 await openLevel(page,'layers');await page.getByLabel('Roads',{exact:true}).uncheck();await expect(inspected).toHaveCount(0);expect(new URL(await share(page)).searchParams.get('tile')).toBeNull();
});
test('private saved path uses current native store and survives style and reload without entering a link',async({page,context},info)=>{
 test.setTimeout(120000);await open(page,privateURL);
 const publicLink=await share(page),publicCamera=new URL(publicLink).searchParams;
 const remembered=()=>page.evaluate(()=>sessionStorage.getItem('maps.public-view.v1:'+location.pathname));
 const fixture=await (await context.request.get(new URL('api/fixture-workflow',url).href)).json();await openLevel(page,'account');
 // On a phone each level's sheet leaves the map another part, so the public centre is read with the account level open, before anything private
 // is asked for. The picture has not moved: that centre is within a pixel of the shared one.
 const publicView=(await remembered())!,initialCamera=await page.getByLabel('Map view',{exact:true}).textContent(),before=new URLSearchParams(publicView);
 for(const key of ['z','bearing','pitch'])expect(before.get(key)).toBe(publicCamera.get(key));
 const pixel=360/(512*2**Number(before.get('z')));for(const key of ['lon','lat'])expect(Math.abs(Number(before.get(key))-Number(publicCamera.get(key)))).toBeLessThan(pixel);
 await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.route_id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);await page.getByRole('region',{name:'Saved routes'}).getByRole('region',{name:'Saved path notes',exact:true}).getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(page.getByRole('region',{name:'Saved routes'})).toContainText('PERMITTED-WORKFLOW-NOTE');await expect(page.getByRole('region',{name:'Saved routes'})).toContainText('<script>inert</script>');await expect(page.getByRole('region',{name:'Saved routes'})).toContainText('0.12345678901234567890123456789');await page.getByLabel('Saved route reference',{exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:info.outputPath('saved-path.png'),animations:'disabled',fullPage:false});await expect.poll(()=>purple(page)).toBeGreaterThan(20);
 await expect(page.getByLabel('Map view',{exact:true})).not.toHaveText(initialCamera!);
 await openLevel(page,'account');await expect(page.getByRole('button',{name:'Share',exact:true})).toBeDisabled();
 await expect(page.getByLabel('Public view link',{exact:true})).toHaveCount(0);
 expect(await remembered()).toBe(publicView);
 await chooseStyle(page,'Dark');await ready(page,'Dark');await expect.poll(()=>purple(page)).toBeGreaterThan(20);
 await openLevel(page,'account');await expect(page.getByRole('button',{name:'Share',exact:true})).toBeDisabled();
 expect(await remembered()).toBe(publicView);
 await page.getByRole('button',{name:'Return to public map view',exact:true}).click();
 await ready(page,'Dark');
 const restoredLink=await share(page),restoredCamera=new URL(restoredLink).searchParams;
 for(const key of ['lon','lat','z','bearing','pitch'])expect(restoredCamera.get(key)).toBe(before.get(key));
 expect(restoredLink).not.toContain(fixture.route_id);
 await page.reload();await ready(page,'Dark');await expect(page.getByLabel('Saved route identity')).toContainText(fixture.route_id);await expect.poll(()=>purple(page)).toBeGreaterThan(20);const stored=await page.evaluate(()=>JSON.stringify({...sessionStorage,...localStorage}));expect(stored).toContain(fixture.route_id);expect(stored).not.toMatch(/Retained native path|path_json|edge_walks|instructions|graph_release/);
 await openLevel(page,'account');await expect(page.getByRole('button',{name:'Share',exact:true})).toBeDisabled();
 await page.getByRole('button',{name:'Return to public map view',exact:true}).click();
 await ready(page,'Dark');const link=await share(page);expect(link).not.toContain(fixture.route_id);await page.goto(link);await ready(page,'Dark');await expect(page.getByLabel('Saved route identity')).toHaveCount(0);
});
test('denied and late private path loads clear overlays and cannot republish stale data',async({page,context})=>{
 await open(page,privateURL);const fixture=await (await context.request.get(new URL('api/fixture-workflow',url).href)).json();await openLevel(page,'account');await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.archived_route_id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByRole('status',{name:'Saved route status'})).toContainText('archived');await expect.poll(()=>purple(page)).toBe(0);await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.route_id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toBeVisible();await context.route('**/api/v1/saved-routes/*',r=>r.fulfill({status:404,json:{error:{code:'NOT_FOUND'}}}));await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByRole('status',{name:'Saved route status'})).toContainText('access changed');await expect(page.getByLabel('Saved route identity')).toHaveCount(0);await expect.poll(()=>purple(page)).toBe(0);await context.unroute('**/api/v1/saved-routes/*');let release!:()=>void,held=false;const barrier=new Promise<void>(r=>release=r);await context.route('**/api/v1/saved-routes/*',async r=>{const response=await r.fetch();held=true;await barrier;await r.fulfill({response}).catch(()=>{});});await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect.poll(()=>held).toBe(true);await page.getByRole('button',{name:'Clear saved route',exact:true}).click();release();await expect(page.getByLabel('Saved route identity')).toHaveCount(0);await expect(page.getByRole('status',{name:'Saved route status'})).toHaveText('Saved route cleared.');
 await context.unroute('**/api/v1/saved-routes/*');await page.getByLabel('Saved route reference',{exact:true}).fill(fixture.route_id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toBeVisible();const before=await (await context.request.get(new URL('api/v1/saved-routes/'+fixture.route_id,url).href)).json();await page.getByLabel('Saved route name',{exact:true}).fill('Recovered native route edit');
 const commands:{key:string;body:string|null;etag:string}[]=[];await context.route('**/api/v1/saved-routes/'+fixture.route_id+'/name',async r=>{commands.push({key:r.request().headers()['idempotency-key'],body:r.request().postData(),etag:r.request().headers()['if-match']});await r.fulfill({status:403,json:{error:{code:'DENIED'}}});});await page.getByRole('button',{name:'Save route name',exact:true}).click();await expect(page.getByLabel('Saved route identity')).toHaveCount(0);await expect.poll(()=>purple(page)).toBe(0);expect(commands).toHaveLength(1);await context.unroute('**/api/v1/saved-routes/'+fixture.route_id+'/name');
 await context.route('**/api/v1/saved-routes/'+fixture.route_id+'/name',async r=>{commands.push({key:r.request().headers()['idempotency-key'],body:r.request().postData(),etag:r.request().headers()['if-match']});await r.continue();});await page.getByRole('button',{name:'Check saved route access'}).click();await expect(page.getByRole('button',{name:'Retry saved route edit'})).toBeVisible();await page.getByRole('button',{name:'Retry saved route edit'}).click();await expect(page.getByLabel('Saved route identity')).toContainText('Recovered native route edit');expect(commands).toHaveLength(2);expect(commands[1]).toEqual(commands[0]);const after=await (await context.request.get(new URL('api/v1/saved-routes/'+fixture.route_id,url).href)).json();expect(after.path_json).toBe(before.path_json);expect(after.revision).toBe(before.revision+1);await expect.poll(()=>purple(page)).toBeGreaterThan(20);await page.screenshot({path:test.info().outputPath('native-route-edit-recovered.png'),fullPage:false});

});
test('hostile oversized duplicate and stale public links recover without arbitrary fetches',async({page})=>{
 for(const query of ['style=https%3A%2F%2Fhostile.invalid%2Fstyle','z=23','z=14&z=15','lat=90','pin=123456','token=secret','style='+('a'.repeat(2050))]){await page.goto(url+'?'+query);await expect(page.getByRole('alert')).toHaveText(COPY.map.badLink);await ready(page);}
 await page.goto(url+'?feature=osm%3Anode%3A9102&search_release=00000000-0000-4000-8000-000000000001&index=sha256%3A'+'f'.repeat(64));await ready(page);await expect(page.getByRole('status',{name:'Search status',exact:true})).toHaveText(COPY.search.releaseChanged);await nothingSelected(page);
});
test('saved area restoration rechecks its reference without replacing a new draft and keeps metadata out of links',async({page,context})=>{
 await open(page,privateURL);await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();const dialog=page.getByRole('dialog',{name:'Area studio'});await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:'Private workflow shape',attributes:{secret:'PRIVATE-WORKFLOW'},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}}));await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();await dialog.getByRole('button',{name:'Save area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision');const identity=await dialog.getByLabel('Saved area revision').textContent(),originalID=await dialog.getByLabel('Saved area',{exact:true}).inputValue();await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();await page.reload();await ready(page);await expect(page.getByRole('status',{name:'Area overlay status'})).toContainText('Saved area shown');const link=await share(page);expect(link).not.toMatch(/PRIVATE-WORKFLOW|Private.workflow|attributes|geometry/);await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();await expect(dialog.getByLabel('Area name',{exact:true})).toHaveValue('Untitled area');await expect(dialog.getByText('Save creates a new area. Load an existing area to update it.',{exact:true})).toBeVisible();await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:'New unbound workflow draft',attributes:{new:true},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}}));await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();await dialog.getByRole('button',{name:'Save area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision');expect(await dialog.getByLabel('Saved area',{exact:true}).inputValue()).not.toBe(originalID);await dialog.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Choose an area');await dialog.getByLabel('Saved area',{exact:true}).selectOption(originalID);await dialog.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(dialog.getByLabel('Saved area revision')).toHaveText(identity!);await expect(dialog.getByLabel('Area name',{exact:true})).toHaveValue('Private workflow shape');await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();
 await context.route('**/api/v1/auth/session',route=>route.fulfill({status:200,json:{available:true,authenticated:false,mfa:false}}));await expect(page.getByRole('status',{name:'Area overlay status',includeHidden:true})).toHaveText('No saved area selected.',{timeout:11000});expect(await page.evaluate(()=>sessionStorage.getItem('maps.area-ref.v1:'+location.pathname))).toBeNull();
});

// The existing selection/reload journey owns this fault boundary. Intercept only
// the upstream response; selection, link creation and recovery use real controls.
for(const fault of ['missing','changed','malformed'])test('restored search '+fault+' detail clears selection and recovers safely',async({page,context})=>{
 await open(page);await select(page);const link=await share(page);
 // The feature is read through the attached release set (.../sets/<release>/search/features/...); a faulted answer still carries its pin.
 const feature=/\/(api\/v1|search)\/features\/osm:node:9102/,pin=(route:any):Record<string,string>=>{const set=/\/sets\/([a-f0-9]{64})\//.exec(route.request().url());return set?{'X-Maps-Release':set[1],'X-Maps-Contract':'1'}:{};};
 await context.route(feature,async route=>{
  if(fault==='missing'){await route.fulfill({status:404,json:{error:{code:'FEATURE_NOT_FOUND'}},headers:pin(route)});return;}
  if(fault==='malformed'){await route.fulfill({status:200,contentType:'application/json',body:'{"secret":"PRIVATE-UPSTREAM-CANARY"',headers:pin(route)});return;}
  const response=await route.fetch(),body=await response.json();body.release.index_release='sha256:'+'f'.repeat(64);await route.fulfill({response,json:body});
 });
 await page.goto(link);await ready(page);
 await expect(page.getByRole('status',{name:'Search status',exact:true})).toHaveText(fault==='missing'?COPY.search.gone:fault==='changed'?COPY.search.releaseChanged:COPY.search.inconsistent);
 await nothingSelected(page);
 await expect(page.locator('body')).not.toContainText('PRIVATE-UPSTREAM-CANARY');
 await context.unroute(feature);await select(page);await expect(page.getByLabel('Selected search detail')).toContainText('osm:node:9102');
});
