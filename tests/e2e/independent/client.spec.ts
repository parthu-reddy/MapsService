import {test as base,expect,type Page,type Request} from '@playwright/test';
import fs from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
type Audit={flush:()=>Promise<void[]>;browser:string;requests:any[];console:any[];pageErrors:string[];unexpected:string[];pending:number;peak:number};
const test=base.extend<{audit:Audit}>({audit:[async({page,context,browser},use,info)=>{
 const headerReads:Promise<void>[]=[];
 const audit={flush:()=>Promise.all(headerReads),browser:browser.version(),requests:[] as any[],console:[] as any[],pageErrors:[] as string[],unexpected:[] as string[],pending:0,peak:0};
 const allowed=new Set([new URL(process.env.MAPS_ASSET_CLIENT!).origin,new URL(process.env.MAPS_ASSET_ORIGIN!).origin]);
 await context.route('**/*',async route=>{const u=new URL(route.request().url());if(!allowed.has(u.origin)){audit.unexpected.push(u.href);await route.abort('blockedbyclient');}else await route.continue();});
 const seen=new Map<any,any>();page.on('request',r=>{const record:any={url:r.url(),headers:{},started:Date.now()};seen.set(r,record);headerReads.push(r.allHeaders().then(h=>{record.headers=h;record.headers_complete=true;}).catch(e=>{record.headers_error=String(e);}));audit.requests.push(record);audit.peak=Math.max(audit.peak,++audit.pending);});
 // Both completion-event overloads carry the same Request; only the name varies.
 for(const event of ['requestfinished','requestfailed'] as const)page.on(event as 'requestfinished',(r:Request)=>{const row=seen.get(r);if(row){row.finished=Date.now();row.failure=r.failure()?.errorText;audit.pending--;}});
 page.on('response',r=>{const row=seen.get(r.request());if(row){row.status=r.status();row.responseHeaders=r.headers();}});
 page.on('pageerror',e=>audit.pageErrors.push(e.message));page.on('console',m=>audit.console.push({type:m.type(),text:m.text()}));
 await use(audit);await audit.flush();await fs.mkdir(info.outputDir,{recursive:true});await fs.writeFile(info.outputPath('diagnostics.json'),JSON.stringify(audit,null,2));await info.attach('diagnostics',{path:info.outputPath('diagnostics.json'),contentType:'application/json'});if(!page.isClosed())await info.attach('final-view',{body:await page.screenshot(),contentType:'image/png'});expect(audit.unexpected).toEqual([]);expect(audit.pageErrors).toEqual([]);
},{auto:true}]});
const ready=(p:Page,dense=false)=>expect(p.getByRole('status',{name:'Map status'})).toHaveText(dense?'Dense map ready.':'Public map ready.',{timeout:20000});
async function rows(p:Page){await p.getByText('Rendered public features',{exact:true}).click();const r=JSON.parse(await p.locator('#features').innerText());
 // The open feature dump must not widen the page: on a phone a wider layout viewport moves every tap target.
 expect(await p.evaluate(()=>document.documentElement.scrollWidth),'page is wider than the screen').toBeLessThanOrEqual(p.viewportSize()!.width);await p.getByText('Rendered public features',{exact:true}).click();return r;}
async function view(p:Page,lon:string,lat:string,z:string){for(const [label,value]of [['Longitude',lon],['Latitude',lat],['Zoom',z]])await p.getByLabel(label,{exact:true}).fill(value);await p.getByRole('button',{name:'Show view',exact:true}).click();}
test('independent complete HTTPS chain, styles and public presentation filters',async({page,context,audit},info)=>{
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);const r=await rows(page);
 expect(r.roads).toContain('osm:way:1');expect(r.labels).toContain('osm:node:1');expect(r.pois).toContain('osm:node:2');expect(r.water).toContain('osm:relation:1');
 await expect(page.locator('.maplibregl-ctrl-attrib')).toContainText('self-authored synthetic fixture');
 await page.getByLabel('Roads',{exact:true}).uncheck();await page.getByLabel('Places of interest',{exact:true}).uncheck();await ready(page);await expect.poll(async()=>await rows(page)).not.toHaveProperty('roads');expect(await rows(page)).not.toHaveProperty('pois');
 await page.getByLabel('Style',{exact:true}).selectOption('dark');await ready(page);expect(await rows(page)).not.toHaveProperty('roads');await page.getByLabel('Roads',{exact:true}).check();await page.getByLabel('Places of interest',{exact:true}).check();await expect.poll(async()=>(await rows(page)).roads??[]).toContain('osm:way:1');
 const [scaleBox,attributionBox]=await Promise.all([page.locator('.maplibregl-ctrl-scale').boundingBox(),page.locator('.maplibregl-ctrl-attrib').boundingBox()]);expect(scaleBox).not.toBeNull();expect(attributionBox).not.toBeNull();expect(scaleBox!.y+scaleBox!.height<=attributionBox!.y||scaleBox!.x+scaleBox!.width<=attributionBox!.x).toBe(true);
 await page.screenshot({path:info.outputPath('dark.png'),fullPage:true});
 for(const part of ['/styles/streets.json','/styles/dark.json','/basemap.json','/tiles/14/','/glyphs/','/sprites/poi','NotoSansKannada-Regular.ttf','NotoSansDevanagari-Regular.ttf'])expect(audit.requests.some((r:any)=>r.url.includes(part)&&r.status===200),part).toBe(true);
 await audit.flush();
 const cookies=await context.cookies();await info.attach('fixture-cookie-inventory',{body:Buffer.from(JSON.stringify(cookies)),contentType:'application/json'});expect(cookies.some(c=>c.name==='public_client_canary'&&c.value==='owned_fixture')).toBe(true);
 const publicRequests=audit.requests.filter((r:any)=>new URL(r.url).origin===process.env.MAPS_ASSET_ORIGIN);expect(publicRequests.length).toBeGreaterThan(5);for(const r of publicRequests){expect(r.headers_complete).toBe(true);expect(r.headers.cookie).toBeUndefined();expect(r.headers.authorization).toBeUndefined();if(r.status===200)expect(r.responseHeaders['access-control-allow-origin']).toBe('*');}
 expect(audit.requests.some((r:any)=>r.url.includes('/api/'))).toBe(false);expect(audit.console.filter((x:any)=>x.type==='error')).toEqual([]);
});
test('UI zoom zero through 22, native overzoom and ordinary controls',async({page,audit})=>{
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);
 for(const z of ['0','14','15','22']){await view(page,'77.596','12.974',z);await ready(page);const v=JSON.parse(await page.getByLabel('Map view',{exact:true}).innerText());expect(v.zoom).toBeGreaterThanOrEqual(Number(z));expect(v.zoom).toBeLessThanOrEqual(22);if(z!=='0')expect(v.zoom).toBeCloseTo(Number(z),4);}
 for(const r of audit.requests){const match=r.url.match(/\/tiles\/(\d+)\//);if(match)expect(Number(match[1])).toBeLessThanOrEqual(14);}
 await page.getByRole('button',{name:'Zoom out',exact:true}).click();await ready(page);expect(JSON.parse(await page.getByLabel('Map view',{exact:true}).innerText()).zoom).toBe(21);
 await page.getByRole('button',{name:'Fixture view',exact:true}).click();await ready(page);const canvas=page.locator('canvas');await canvas.focus();await page.keyboard.press('ArrowRight');await ready(page);expect(JSON.parse(await page.getByLabel('Map view',{exact:true}).innerText()).center[0]).toBeGreaterThan(77.596);
 await expect(page.getByRole('button',{name:'Drag to rotate map, click to reset north'})).toBeVisible();
 const readView=async()=>JSON.parse(await page.getByLabel('Map view',{exact:true}).innerText());
 await page.getByRole('button',{name:'Fixture view',exact:true}).click();await ready(page);
 await canvas.scrollIntoViewIfNeeded();const box=(await canvas.boundingBox())!,cx=box.x+box.width/2,cy=box.y+box.height/2;
 const start=await readView();await page.mouse.move(cx,cy);await page.mouse.down();await page.mouse.move(cx+60,cy+20,{steps:8});await page.mouse.up();await ready(page);
 await expect.poll(async()=>Math.abs((await readView()).center[0]-start.center[0])).toBeGreaterThan(.00001);await ready(page);
 await page.mouse.move(cx,cy);await page.mouse.down({button:'right'});await page.mouse.move(cx+75,cy,{steps:8});await page.mouse.up({button:'right'});await ready(page);
 await expect.poll(async()=>Math.abs((await readView()).bearing)).toBeGreaterThan(1);await ready(page);
 await page.getByRole('button',{name:'Drag to rotate map, click to reset north'}).click();await expect.poll(async()=>Math.abs((await readView()).bearing)).toBeLessThan(.01);await ready(page);
 const before=page.viewportSize()!;await page.setViewportSize({width:before.height,height:before.width});await ready(page);const extent=await canvas.evaluate(c=>({width:c.clientWidth,height:c.clientHeight,pixels:(c as HTMLCanvasElement).width}));expect(extent.width).toBeGreaterThan(200);expect(extent.height).toBeGreaterThan(200);expect(extent.pixels).toBeGreaterThanOrEqual(extent.width);
});
test('empty viewport and invalid coordinates remain usable',async({page,audit})=>{
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);await view(page,'0','0','14');await ready(page);expect(await rows(page)).toEqual({});
 await view(page,'181','0','14');await expect(page.getByRole('status',{name:'Input status'})).toContainText('finite longitude');await page.getByRole('button',{name:'Fixture view',exact:true}).click();await ready(page);expect((await rows(page)).roads).toContain('osm:way:1');expect(audit.console.filter((x:any)=>x.type==='error')).toEqual([]);
});
test('dense source renders every one of 128 mandatory boundary references',async({page},info)=>{
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);await page.getByRole('button',{name:'Dense boundaries',exact:true}).click();await ready(page,true);const r=await rows(page);const expected=Array.from({length:128},(_,i)=>'osm:way:'+(600+i)).sort();expect(r.boundaries).toEqual(expected);
 await info.attach('dense-membership',{body:Buffer.from(JSON.stringify({expected,observed:r.boundaries})),contentType:'application/json'});await page.screenshot({path:info.outputPath('dense.png'),fullPage:true});
});
test('bounded viewport stress converges after delayed and cancelled tile work',async({page,context,browser,browserName,audit},info)=>{
 const actors=process.env.MAPS_VIEWPORT_ACTORS==='owned';
 const contractRaw=await fs.readFile(new URL('../../../config/contracts/workloads.v1.json',import.meta.url),'utf8'),contract=JSON.parse(contractRaw);
 const profile=contract.device_profile.emulation;
 const cdp=browserName==='chromium'?await context.newCDPSession(page):null;
 const browserCDP=actors?await browser.newBrowserCDPSession():null;
 if(actors)expect(browserName).toBe('chromium');
 const commands:any[]=[];
 if(cdp){
  await cdp.send('Performance.enable');
  if(actors){
   expect(profile).toEqual({download_mbps:10,upload_mbps:2,rtt_ms:80,cpu_slowdown:4});
   await cdp.send('Network.enable');
   const conditions={urlPattern:'',latency:profile.rtt_ms,downloadThroughput:profile.download_mbps*1000000/8,uploadThroughput:profile.upload_mbps*1000000/8};
   const rules=await cdp.send('Network.emulateNetworkConditionsByRule',{matchedNetworkConditions:[conditions]});
   await cdp.send('Emulation.setCPUThrottlingRate',{rate:profile.cpu_slowdown});
   expect(rules.ruleIds).toHaveLength(1);commands.push({network:conditions,rule_ids:rules.ruleIds,cpu_slowdown:profile.cpu_slowdown});
  }
 }
 const fixture=new URL('/api/v1/areas/_overlay-fixture',process.env.MAPS_ASSET_CLIENT!);
 // Actor selection is native fixture setup; each subsequent overlay read uses
 // actual PostGIS authority. This is not an identity/login journey.
 let ids:{a:string;b:string}|undefined;
 if(actors){const response=await page.request.post(fixture.href+'?actor=A&grant=0');expect(response.ok()).toBe(true);ids=await response.json();}
 await context.route('**/tiles/**',async route=>{await new Promise(r=>setTimeout(r,120));try{await route.fallback();}catch{ /* Superseded native requests may already be cancelled. */ }});
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);await page.getByRole('button',{name:'Dense boundaries',exact:true}).click();await ready(page,true);
 const privateRows:any[]=[];
 const privateCorrect=async(actor:'A'|'B')=>{
  if(!ids)return;
  const expected=actor==='A'?ids.a:ids.b;
  await expect(page.getByLabel('Private overlay state',{exact:true})).toHaveText(JSON.stringify([expected]));
  // A separate view brings both authored private polygons inside the viewport.
  await view(page,'77.604','12.977','14');await ready(page,true);
  await expect(page.getByLabel('Rendered private feature IDs',{exact:true})).toHaveText(JSON.stringify([expected]));
  privateRows.push({actor,expected,observed:JSON.parse(await page.getByLabel('Rendered private feature IDs',{exact:true}).innerText())});
 };
 await privateCorrect('A');
 await view(page,'77.596','12.974','14');await ready(page,true);
 await page.evaluate(()=>{const w=window as any;w.frameSamples=[];w.frameRunning=true;let last=performance.now();const tick=(at:number)=>{w.frameSamples.push(at-last);last=at;if(w.frameRunning)requestAnimationFrame(tick);};requestAnimationFrame(tick);});
 const memorySamples:any[]=[];
 const sample=async(stage:string)=>{
  if(!cdp)return;
  const {metrics}=await cdp.send('Performance.getMetrics'),values=Object.fromEntries(metrics.map((m:{name:string;value:number})=>[m.name,m.value]));
  const processes:any[]=[];
  if(browserCDP){
   const owned=(await browserCDP.send('SystemInfo.getProcessInfo')).processInfo.filter((p:{type:string})=>['renderer','GPU'].includes(p.type));
   for(const p of owned){expect(Number.isSafeInteger(p.id)&&p.id>0).toBe(true);const rss=Number(execFileSync('/bin/ps',['-p',String(p.id),'-o','rss='],{encoding:'utf8',timeout:3000}).trim());expect(rss).toBeGreaterThan(0);processes.push({type:p.type,pid:p.id,rss_bytes:rss*1024});}
   expect(processes.some(p=>p.type==='GPU')).toBe(true);expect(processes.some(p=>p.type==='renderer')).toBe(true);
  }
  memorySamples.push({stage,used_js_heap_bytes:values.JSHeapUsedSize,total_js_heap_bytes:values.JSHeapTotalSize,nodes:values.Nodes,documents:values.Documents,processes});
 };
 const start=Date.now(),offset=audit.requests.length;await sample('dense_start');
 for(let i=0;i<8;i++){
  if(i===4&&actors){const response=await page.request.post(fixture.href+'?actor=B&grant=0');expect(response.ok()).toBe(true);await page.getByRole('button',{name:'Refresh private overlay',exact:true}).click();await privateCorrect('B');}
  await view(page,i%2?'77.605':'77.587','12.975',String(12+i%5));await sample('pan_'+i);
 }
 await view(page,'77.596','12.974','14');await ready(page,true);
 const expected=Array.from({length:128},(_,i)=>'osm:way:'+(600+i)).sort();expect((await rows(page)).boundaries).toEqual(expected);
 await page.getByRole('button',{name:'Fixture view',exact:true}).click();await ready(page);expect((await rows(page)).roads).toContain('osm:way:1');
 await expect.poll(()=>audit.pending,{timeout:10000}).toBe(0);
 const telemetry=await page.evaluate(()=>{const w=window as any;w.frameRunning=false;return {frame_ms:w.frameSamples as number[]};});
 await sample('converged');if(cdp)await cdp.detach();if(browserCDP)await browserCDP.detach();
 const requests=audit.requests.slice(offset),ordered=[...telemetry.frame_ms].sort((a,b)=>a-b),percentile=(p:number)=>ordered[Math.min(ordered.length-1,Math.ceil(ordered.length*p)-1)]??null,p95=percentile(.95);
 const frameDistribution={count:ordered.length,p50_ms:percentile(.5),p75_ms:percentile(.75),p95_ms:p95,p99_ms:percentile(.99),maximum_ms:ordered.at(-1)??null};
 const heapDistribution=memorySamples.length?{status:actors?'observed_JS_heap_and_owned_renderer_GPU_RSS':'observed_renderer_JS_heap_only',samples:memorySamples,peak_used_bytes:Math.max(...memorySamples.map(s=>s.used_js_heap_bytes)),start_used_bytes:memorySamples[0].used_js_heap_bytes,end_used_bytes:memorySamples.at(-1)!.used_js_heap_bytes,declared_heap_acceptance_budget_bytes:null}:{status:'unavailable_on_this_browser',samples:[]};
 if(cdp){expect(memorySamples).toHaveLength(10);for(const m of memorySamples){expect(Number.isFinite(m.used_js_heap_bytes)).toBe(true);expect(m.used_js_heap_bytes).toBeGreaterThan(0);expect(m.total_js_heap_bytes).toBeGreaterThanOrEqual(m.used_js_heap_bytes);}}
 const tiles=requests.filter((r:any)=>/\/tiles\//.test(r.url)),cancelled=tiles.filter((r:any)=>r.failure);
 const measured={duration_ms:Date.now()-start,requests:requests.length,cancelled:cancelled.length,tile_requests:tiles,peak_requests:audit.peak,pending_at_end:audit.pending,frame_p95_ms:p95,frame_distribution:frameDistribution,heap_distribution:heapDistribution,...telemetry,private_actors:privateRows,mandatory_ids:expected,profile:actors?profile:null,profile_commands:commands,contract_sha256:createHash('sha256').update(contractRaw).digest('hex'),fixture_budgets:{duration_ms:30000,requests:256,peak_requests:32},frame_reference_ms:contract.additional_targets.mobile_p95_frame_ms,frame_reference_met:p95!==null&&p95<=contract.additional_targets.mobile_p95_frame_ms,scope:'Bounded local software-rendered desktop/Android emulation. Adopted network/CPU settings, actual fixed-principal native overlay reads, renderer and GPU-process RSS (not physical VRAM). Frame reference misses are reported; no physical-device, Java identity, rated capacity or production claim.'};
 await info.attach('viewport-measurements',{body:Buffer.from(JSON.stringify(measured,null,2)),contentType:'application/json'});
 expect(measured.duration_ms).toBeLessThan(30000);expect(measured.requests).toBeLessThanOrEqual(256);expect(measured.peak_requests).toBeLessThanOrEqual(32);expect(telemetry.frame_ms.length).toBeGreaterThan(5);
 if(actors){expect(privateRows.map(r=>r.actor)).toEqual(['A','B']);expect(cancelled.length).toBeGreaterThan(0);}
});
test('missing style is diagnosed and recovers through rendered Retry',async({page,context})=>{
 let deny=true;await context.route('**/styles/streets.json',async route=>deny?await route.fulfill({status:503,body:'Owned outage'}):await route.fallback());
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await expect(page.getByRole('status',{name:'Map status'})).toContainText('resource failed');deny=false;await page.getByRole('button',{name:'Retry map',exact:true}).click();await ready(page);expect((await rows(page)).roads).toContain('osm:way:1');
});
test('unsupported WebGL has accessible guidance and retains coordinate input',async({page})=>{
 // Platform fault only, installed before the renderer; no application state injection.
 await page.addInitScript(()=>{const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(this:HTMLCanvasElement,kind:any,...rest:any[]){return String(kind).includes('webgl')?null:(get as any).call(this,kind,...rest);} as any;});
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await expect(page.getByRole('status',{name:'Map status'})).toContainText('Check browser graphics support');await page.getByLabel('Longitude',{exact:true}).fill('77.600123456');await page.getByRole('button',{name:'Retry map',exact:true}).click();await expect(page.getByRole('status',{name:'Map status'})).toContainText('WebGL');await expect(page.getByLabel('Longitude',{exact:true})).toHaveValue('77.600123456');
});
test('native WebGL context loss recovers through Retry without losing form or view',async({page},info)=>{
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);await page.getByLabel('Longitude',{exact:true}).fill('77.600123456');
 const fault=await page.locator('canvas').evaluate(canvas=>{const gl=(canvas as HTMLCanvasElement).getContext('webgl2')??(canvas as HTMLCanvasElement).getContext('webgl');const extension=gl?.getExtension('WEBGL_lose_context');if(!extension)return 'extension_unavailable';extension.loseContext();return 'native_context_loss';});
 await info.attach('graphics-fault',{body:Buffer.from(fault),contentType:'text/plain'});expect(fault).toBe('native_context_loss');await expect(page.getByRole('status',{name:'Map status'})).toContainText('graphics were interrupted');await expect(page.getByLabel('Longitude',{exact:true})).toHaveValue('77.600123456');await page.getByRole('button',{name:'Retry map',exact:true}).click();await ready(page);expect((await rows(page)).roads).toContain('osm:way:1');await expect(page.getByLabel('Longitude',{exact:true})).toHaveValue('77.600123456');
});

test('decoded four-tile corner renders continuous road polygon and one placed label',async({page,audit},info)=>{
 const {PNG}=await import('pngjs');
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);
 await view(page,'77.607421875','12.9786','14');await ready(page);
 const inspect=async()=>{const details=page.locator('details').filter({has:page.getByText('Rendered public features',{exact:true})});if(!await details.evaluate(d=>(d as HTMLDetailsElement).open))await page.getByText('Rendered public features',{exact:true}).click();const value=JSON.parse(await page.getByLabel('Rendered public geometry',{exact:true}).innerText());await page.getByText('Rendered public features',{exact:true}).click();return value as any[];};
 const mercatorY=(lat:number)=>(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2;
 const evidence:any[]=[];
 for(const theme of ['streets','dark']){
  if(theme==='dark'){await page.getByLabel('Style',{exact:true}).selectOption('dark');await ready(page);}
  await expect.poll(async()=>(await inspect()).filter(f=>f.layer==='place-labels'&&f.id==='osm:node:3').length).toBe(1);
  const geometry=await inspect(),label=geometry.filter(f=>f.layer==='place-labels'&&f.id==='osm:node:3');expect(label).toHaveLength(1);expect(label[0].properties.name).toBe('Synthetic Corner');
  expect(geometry.some(f=>f.layer==='roads'&&f.id==='osm:way:1')).toBe(true);expect(geometry.some(f=>f.layer==='land'&&f.id==='osm:way:301')).toBe(true);
  const state=JSON.parse(await page.getByLabel('Map view',{exact:true}).innerText()),canvas=page.locator('canvas');await canvas.scrollIntoViewIfNeeded();
  const raw=await canvas.screenshot({scale:'css',animations:'disabled'});await fs.writeFile(info.outputPath('seam-'+theme+'.png'),raw);const pixels=PNG.sync.read(raw),scale=512*2**state.zoom;
  const project=(lon:number,lat:number)=>({x:pixels.width/2+(lon-state.center[0])/360*scale,y:pixels.height/2+(mercatorY(lat)-mercatorY(state.center[1]))*scale});
  const color=(x:number,y:number,rgb:number[])=>{if(x<0||y<0||x>=pixels.width||y>=pixels.height)return false;const i=(y*pixels.width+x)*4;return rgb.every((v,k)=>Math.abs(pixels.data[i+k]-v)<=14);};
  const road=theme==='dark'?[237,190,105]:[177,107,41],land=theme==='dark'?[32,59,57]:[219,232,204],seam=project(77.607421875,12.975),inside=project(77.607421875,12.986);
  const roadColumns=[];
  for(let dx=-30;dx<=30;dx++){let painted=false;for(let dy=-3;dy<=3;dy++)if(color(Math.round(seam.x)+dx,Math.round(seam.y)+dy,road))painted=true;roadColumns.push(painted);}
  expect(roadColumns.every(Boolean),'authored road has no blank seam columns').toBe(true);
  const landColumns=[];for(let dx=-20;dx<=20;dx++)landColumns.push(color(Math.round(inside.x)+dx,Math.round(inside.y),land));expect(landColumns.every(Boolean),'authored polygon has no blank vertical seam').toBe(true);
  // A second sample crosses the horizontal tile boundary inside the same polygon,
  // away from the corner label's collision box and road-label halo.
  const horizontal=project(77.6045,12.9831477),landRows=[];for(let dy=-15;dy<=15;dy++)landRows.push(color(Math.round(horizontal.x),Math.round(horizontal.y)+dy,land));expect(landRows.every(Boolean),'authored polygon has no blank horizontal seam').toBe(true);
  evidence.push({theme,geometry,label_count:label.length,view:state,pixel_oracles:{road_columns:roadColumns,land_columns:landColumns,land_rows:landRows}});
 }
 await audit.flush();for(const tile of ['14/11723/7595','14/11723/7596','14/11724/7595','14/11724/7596'])expect(audit.requests.some((r:any)=>r.url.includes('/tiles/'+tile+'.mvt')&&r.status===200),tile).toBe(true);
 await fs.writeFile(info.outputPath('seam-rendering.json'),JSON.stringify(evidence,null,2));
});

test('dense sparse zoom payload measurements bind affected client release evidence',async({page,context,audit,browserName,request},info)=>{
 // Heap figures come from Chrome DevTools. Other engines expose no equivalent: every other assertion runs in them.
 const cdp=browserName==='chromium'?await context.newCDPSession(page):null;await cdp?.send('Performance.enable');
 const payloads:any[]=[],captures:Promise<void>[]=[];
 page.on('response',response=>{if(!/\/tiles\/\d+\/.*\.mvt$/.test(response.url()))return;const task=(async()=>{// WebKit can drop a delivered body before it is read; the tile is immutable, so the same bytes are fetched again and marked.
  let refetched=false;const body=response.status()===204?Buffer.alloc(0):await response.body().catch(async()=>{refetched=true;const again=await request.get(response.url());/* a cookie-free context: public reads carry no credentials */expect(again.status()).toBe(response.status());return again.body();}),{createHash}=await import('node:crypto');payloads.push({refetched,url:response.url(),status:response.status(),body_bytes:body.length,sha256:createHash('sha256').update(body).digest('hex')});})();captures.push(task);});
 await page.goto(process.env.MAPS_ASSET_CLIENT!);await ready(page);
 const measurements:any[]=[];
 for(const phase of ['A','B']){
  if(phase==='B'){await page.getByRole('button',{name:'Dense boundaries',exact:true}).click();await ready(page,true);await page.getByLabel('Style',{exact:true}).selectOption('dark');await ready(page,true);}
  const cells:any[]=[];
  for(const z of ['0','8','12','14','22']){
   const at=Date.now(),offset=audit.requests.length;await view(page,'77.596','12.974',z);await ready(page,phase==='B');await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
   const heap=cdp?Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((v:{name:string;value:number})=>[v.name,v.value])):null;
   const geometry=await rows(page);if(z==='14'&&phase==='B')expect(geometry.boundaries).toEqual(Array.from({length:128},(_,i)=>'osm:way:'+(600+i)).sort());if(z==='14'&&phase==='A')expect(geometry.roads).toContain('osm:way:1');
   cells.push({zoom:Number(z),network_and_usable_ms:Date.now()-at,requests:audit.requests.length-offset,used_js_heap_bytes:heap?.JSHeapUsedSize??null,total_js_heap_bytes:heap?.JSHeapTotalSize??null,rendered_ids:geometry});
  }
  measurements.push({phase,dataset:phase==='A'?'owned sparse roads/places':'owned dense128boundaries',style:phase==='A'?'streets':'dark',cells});
 }
 await Promise.all(captures);await audit.flush();const bytes=payloads.reduce((n,v)=>n+v.body_bytes,0),oversized=payloads.filter(v=>v.body_bytes>512*1024);
 for(const cell of cdp?measurements.flatMap(v=>v.cells):[]){expect(cell.used_js_heap_bytes).toBeGreaterThan(0);expect(cell.total_js_heap_bytes).toBeGreaterThanOrEqual(cell.used_js_heap_bytes);}
 for(const r of payloads){const z=Number(r.url.match(/\/tiles\/(\d+)\//)![1]);expect(z).toBeLessThanOrEqual(14);}
 expect(oversized).toEqual([]);expect(payloads.length).toBeGreaterThan(0);await cdp?.detach();
 await fs.writeFile(info.outputPath('client-measurements.json'),JSON.stringify({status:'passed',measurements,payloads,total_tile_body_bytes:bytes,review_limit_bytes:512*1024,oversized,required_dense_ids:128,native_maxzoom:14,ui_maxzoom:22,scope:'Recorded owned sparse/dense fixture and actual affected style/data client measurements; renderer JS heap only (Chromium; null in other engines), no physical/GPU/rated capacity claim.'},null,2));
});
