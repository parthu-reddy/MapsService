import {test as base,expect,type Page} from '@playwright/test';
import {chooseStyle,freeCentre,MAP_ONLY,openLevel} from '../shell';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {createHash} from 'node:crypto';
import {installRoadCapture,captureCompleteness} from './response-capture';
const url=process.env.MAPS_ASSET_CLIENT!;
const captures=new WeakMap<Page,any[]>();
async function drainCaptures(page:Page){if(!page.isClosed())await page.evaluate(async()=>{await Promise.allSettled([...(window as typeof window&{__mapsRoadCaptures?:Set<Promise<unknown>>}).__mapsRoadCaptures??[]]);});}
const test=base.extend<{audit:void}>({audit:[async({page,context,browser},use,info)=>{
 const errors:string[]=[],network:any[]=[],rows:any[]=[],protocol:any[]=[],reads:Promise<void>[]=[];
 const auditStarted=performance.now(),auditFailures:string[]=[];
 const diagnostic=(stage:string,request_id:string,cause:string,elapsed_ms:number)=>{auditFailures.push(cause);network.push({operation:'road_response_capture',stage,run_id:info.testId,request_id,cause,elapsed_ms});};
 const observed=new Set<Page>(),frames=new WeakMap<object,number>();let frameCount=0;
 const frameID=(frame:object)=>{if(!frames.has(frame))frames.set(frame,++frameCount);return frames.get(frame)!;};
 const key=(frame:object,method:string,url:string,status:number)=>JSON.stringify([frameID(frame),method,url,status]);
 await context.exposeBinding('__mapsRoadCapture',({frame},entry:any)=>{
  const row:any={...entry,key:key(frame,entry.method,entry.url,entry.status),request_id:'capture-'+(rows.length+1),run_id:info.testId,operation:'road_response_capture',stage:'browser_stream',raw_body_sha256:typeof entry.raw_body==='string'?createHash('sha256').update(entry.raw_body).digest('hex'):undefined};
  // Parsed compatibility copy is auxiliary. raw_body preserves every numeric token.
  if(typeof entry.raw_body==='string'){try{row.body=JSON.parse(entry.raw_body);}catch{}}
  rows.push(row);
  if(entry.failure)diagnostic(row.stage,row.request_id,entry.failure,entry.elapsed_ms);
 });
 await context.addInitScript(installRoadCapture);
 function observe(page:Page){if(observed.has(page))return;observed.add(page);
  page.on('pageerror',e=>errors.push(String(e)));page.on('console',e=>network.push({type:e.type(),text:e.text()}));page.on('requestfailed',r=>network.push({url:r.url(),failure:r.failure()}));
  page.on('response',r=>{if(['/api/v1/roads/','/api/v1/inspection/','/api/v1/road-metadata/'].some(p=>r.url().includes(p))){
   const started=performance.now(),row:any={key:key(r.frame(),r.request().method(),r.url(),r.status()),request_id:'protocol-'+(protocol.length+1),url:r.url(),method:r.request().method(),status:r.status(),headers:{}};protocol.push(row);
   reads.push((async()=>{try{row.headers=await r.allHeaders();}catch{row.failure='protocol_headers_unavailable';diagnostic('protocol_headers',row.request_id,row.failure,performance.now()-started);}})());
  }});
 }
 observe(page);context.on('page',observe);
 await use();
 for(const p of context.pages()){const started=performance.now();try{await drainCaptures(p);}catch{diagnostic('drain','audit','capture_drain_failed',performance.now()-started);}}
 await Promise.allSettled(reads);
 const capture=captureCompleteness(protocol,rows);
 if(!capture.complete)diagnostic('inventory','audit','capture_inventory_incomplete',performance.now()-auditStarted);
 await fs.mkdir(info.outputDir,{recursive:true});
 await fs.writeFile(info.outputPath('map-captures.json'),JSON.stringify(captures.get(page)??[],null,2));
 await fs.writeFile(info.outputPath('road-http.json'),JSON.stringify({browser:browser.version(),capture_method:'bounded current browser fetch response clone; handoff before original response returned',capture,audit_failures:auditFailures,errors,network,rows,protocol_responses:protocol},null,2));
 if(!page.isClosed())await page.screenshot({path:info.outputPath('final.png'),fullPage:false,animations:'disabled',scale:'css'});
 expect(errors).toEqual([]);expect(auditFailures).toEqual([]);expect(capture,'Every observed response must retain its exact current body').toMatchObject({complete:true,missing:0,unexpected:0,failures:0});
 for(const r of protocol){expect(r.failure).toBeUndefined();expect(r.headers['cache-control']).toContain('no-store');}
 },{auto:true}]});
const status=(p:Page)=>p.getByRole('status',{name:'Road selection status',exact:true});
const button=(p:Page,name:string)=>p.getByRole('button',{name,exact:true});
async function ready(p:Page){await expect(p.getByRole('status',{name:'Map status',exact:true})).toContainText('map ready',{timeout:25000});}
async function open(p:Page){await p.goto(url);await ready(p);await openCatalogue(p);}
/** Studio shows one tool at a time, chosen in its toolbar. */
async function roadTool(p:Page){await openLevel(p,'studio');await p.getByRole('toolbar',{name:'Studio tools'}).getByRole('button',{name:'Road notes',exact:true}).click();}
async function openCatalogue(p:Page){await roadTool(p);await button(p,'Open road selector').click();await button(p,'Refresh roads').click();await expect(status(p)).toContainText('Choose a road.');const select=p.getByLabel('Road catalogue',{exact:true});const option=process.env.MAPS_ROAD_CLOSED_EDGE==='owned'?select.locator('option').nth(1):select.getByRole('option',{name:/^Owned native curve ·/});const v=await option.getAttribute('value');await select.selectOption(v!);await button(p,'Load road').click();await expect(status(p)).toContainText('Road loaded.');}
async function add(p:Page,from='12.3403',to='87.3543'){await p.getByLabel('Road start percent',{exact:true}).fill(from);await p.getByLabel('Road end percent',{exact:true}).fill(to);await button(p,'Add directed interval').click();}
async function preview(p:Page){await button(p,'Preview road selection').click();await expect(status(p)).toContainText('Selection preview ready.');return JSON.parse(await p.getByLabel('Road binding JSON',{exact:true}).textContent()??'{}');}
async function save(p:Page){await button(p,'Save road section').click();await expect(status(p)).toContainText('Saved private road section.');const id=await p.getByLabel('Saved section reference',{exact:true}).inputValue();await inspect(p);return id;}
const inspector=(p:Page)=>p.getByRole('region',{name:'Selected road metadata',exact:true});
async function inspect(p:Page){const region=inspector(p);await region.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(region.getByRole('article')).toHaveCount(2);await expect(region).toContainText('0.12345678901234567890123456789');await expect(region).toContainText('independent-map-source-0');await expect(region).toContainText('independent-map-source-1');await expect(region).toContainText('<script>inert</script>');expect(await region.locator('script').count()).toBe(0);const v=JSON.parse(await p.getByLabel('Road binding JSON',{exact:true}).textContent()??'{}');const matches=await region.getByRole('article').first().locator('details pre').first().textContent();const m=JSON.parse(matches!);expect(m.every((x:any)=>x.kind==='road_selection'&&v.selection.spans.some((s:any,i:number)=>x.sequence===i&&[s.from_ppm,s.to_ppm].sort((a,b)=>a-b).join() === [x.from_ppm,x.to_ppm].sort((a,b)=>a-b).join()))).toBe(true);return region.getByRole('article').evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-label')));}
async function mapRaster(p:Page,path?:string){
 await p.getByRole('region',{name:'Public map',exact:true}).scrollIntoViewIfNeeded();
 await expect(p.getByRole('status',{name:'Map status',exact:true})).toContainText('map ready.',{timeout:25000});
 const box=await p.locator('.map-canvas canvas').boundingBox(),view=p.viewportSize();if(!box||!view)throw Error('Map canvas is unavailable.');
 const x=Math.max(0,box.x),y=Math.max(0,box.y),width=Math.min(view.width,box.x+box.width)-x,height=Math.min(view.height,box.y+box.height)-y;
 expect(width).toBeGreaterThan(50);expect(height).toBeGreaterThan(50);
 const w=Math.min(450,width),h=Math.min(450,height),clip={x:x+(width-w)/2,y:y+(height-h)/2,width:w,height:h};
 const row:any={box,view,clip,path,started:performance.now()};const rows=captures.get(p)??[];rows.push(row);captures.set(p,rows);
 try{const result=await p.screenshot({path,clip,animations:'disabled',scale:'css',style:MAP_ONLY});row.bytes=result.length;return result;}catch(e){row.error=String(e);throw e;}finally{row.elapsed_ms=performance.now()-row.started;}

}
async function pixels(p:Page){const png=PNG.sync.read(await mapRaster(p));let count=0;for(let i=0;i<png.data.length;i+=4){const [r,g,b]=png.data.subarray(i,i+3);if(Math.abs(r-192)<3&&Math.abs(g-77)<3&&Math.abs(b-22)<3)count++;}return count;}

test('native curved partial selection saves and reloads exact scope with visible style recovery',async({page},info)=>{
 await page.goto(url);await ready(page);
 await openLevel(page,'account');await button(page,'Share').click();
 const oldLink=await page.getByLabel('Public view link',{exact:true}).inputValue();
 const remembered=()=>page.evaluate(()=>sessionStorage.getItem('maps.public-view.v1:'+location.pathname));
 const oldView=await remembered();
 await openCatalogue(page);
 // The private view is neither linked nor remembered; leaving Studio gives the public one back, and its link.
 await expect(page.getByLabel('Public view link',{exact:true})).toHaveCount(0);expect(await remembered()).toBe(oldView);
 await openLevel(page,'account');await button(page,'Share').click();await expect(page.getByLabel('Public view link',{exact:true})).toHaveValue(oldLink);expect(await remembered()).toBe(oldView);
 await openLevel(page,'studio');await add(page);const before=await preview(page);expect(before.selection.spans).toEqual([{edge_id:before.bindings[0].edge_id,from_ppm:123403,to_ppm:873543}]);expect(typeof before.bindings[0].edge_id).toBe('string');expect(before.bindings[0].edge.shape.length).toBeGreaterThan(2);await expect.poll(()=>pixels(page)).toBeGreaterThan(30);await mapRaster(page,info.outputPath('curved-selection.png'));
 const reference=await save(page);const raw=await page.getByLabel('Road binding JSON',{exact:true}).textContent();await chooseStyle(page,'Dark','studio');await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Dark map ready.',{timeout:25000});await button(page,'Load saved section').click();await expect.poll(()=>pixels(page)).toBeGreaterThan(30);await page.reload();await ready(page);await roadTool(page);await expect(status(page)).toContainText('Saved section restored from reference.');await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveValue(reference);await expect(page.getByLabel('Road binding JSON',{exact:true})).toHaveText(raw!);await inspect(page);await inspector(page).scrollIntoViewIfNeeded();await page.screenshot({path:info.outputPath('section-metadata.png'),animations:'disabled',fullPage:false});expect(page.url()).toBe(url);
 await openLevel(page,'account');await ready(page);
 await button(page,'Share').click();
 const link=await page.getByLabel('Public view link',{exact:true}).inputValue();
 for(const key of ['lon','lat','z','bearing','pitch'])expect(new URL(link).searchParams.get(key)).toBe(new URL(oldLink).searchParams.get(key));
 expect(link).not.toContain(reference);


});

if(process.env.MAPS_ROAD_CLOSED_EDGE==='owned')test('single closed physical edge saves full and reverse traversal with distinct seam positions',async({page},info)=>{
 await open(page);await add(page,'0','100');const full=await preview(page);
 expect(full.graph_release).toBe('self-authored-single-closed-edge-v1');
 expect(full.bindings[0].edge.node_ids[0]).toBe(full.bindings[0].edge.node_ids[1]);
 expect(full.bindings[0].edge.geometry[0]).toEqual(full.bindings[0].edge.geometry[1]);
 expect(full.bindings[0].edge.shape).toEqual([[77.65,12.95],[77.652,12.95],[77.652,12.952],[77.65,12.952],[77.65,12.95]]);
 expect(full.selection.spans).toEqual([{edge_id:'18446744073709551614',from_ppm:0,to_ppm:1000000}]);
 await expect.poll(()=>pixels(page)).toBeGreaterThan(30);await mapRaster(page,info.outputPath('closed-loop.png'));
 const reference=await save(page),exact=await page.getByLabel('Road binding JSON',{exact:true}).textContent();
 // The existing complete metadata/restart oracle requires a genuinely rendered
 // extra record. Reuse its editor instead of injecting rows or weakening it.
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true});
 await editor.getByRole('button',{name:'New metadata record',exact:true}).click();
 await editor.getByLabel('Metadata attributes JSON',{exact:true}).fill('{"closed":true,"exact":0.12345678901234567890123456789}');
 await editor.getByLabel('Metadata sources JSON',{exact:true}).fill('["self-authored closed-loop browser source"]');
 await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(editor.getByLabel('Metadata revision',{exact:true})).toContainText('revision 1 · draft');
 // Choosing a style leaves Studio, which returns the map to the public view, about 6 km west of this road.
 await chooseStyle(page,'Dark','studio');await ready(page);for(const key of ['-','-','-','ArrowRight','ArrowRight']){await page.locator('.map-canvas canvas').focus();await page.keyboard.press(key);await ready(page);}await expect.poll(()=>pixels(page)).toBeGreaterThan(30);
 await page.reload();await ready(page);await roadTool(page);await expect(status(page)).toContainText('Saved section restored from reference.');await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveValue(reference);await expect(page.getByLabel('Road binding JSON',{exact:true})).toHaveText(exact!);await inspect(page);
 await button(page,'Refresh roads').click();await page.getByLabel('Road catalogue',{exact:true}).selectOption(full.selection.road_id);await button(page,'Load road').click();await expect(status(page)).toContainText('Road loaded.');
 await page.getByLabel('Road scope',{exact:true}).selectOption('point');await page.getByLabel('Road start percent',{exact:true}).fill('0');await button(page,'Select road point').click();const seamStart=await preview(page);
 await page.getByLabel('Road start percent',{exact:true}).fill('100');await button(page,'Select road point').click();const seamEnd=await preview(page);
 expect(seamStart.selection.anchors).toEqual(seamEnd.selection.anchors);expect(seamStart.selection.spans).not.toEqual(seamEnd.selection.spans);
 await page.getByLabel('Road scope',{exact:true}).selectOption('interval');await page.getByLabel('Directed road edge',{exact:true}).selectOption('18446744073709551615');await add(page,'100','0');const reverse=await preview(page);
 expect(reverse.selection.spans).toEqual([{edge_id:'18446744073709551615',from_ppm:1000000,to_ppm:0}]);expect(await save(page)).not.toBe(reference);
});
test('saved road section metadata authoring publication correction and immutable history reload',async({page},info)=>{
 await open(page);await add(page);await preview(page);const reference=await save(page);
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true});
 await editor.getByRole('button',{name:'New metadata record',exact:true}).click();
 const attrs=editor.getByLabel('Metadata attributes JSON',{exact:true}),revision=editor.getByLabel('Metadata revision',{exact:true});
 const rawValues='{"decimal":0.12345678901234567890123456789,"null":null,"false":false,"zero":0,"empty":"","ಕನ್ನಡ":"é","text":"<script>inert</script>"}';
 await attrs.fill(rawValues);await editor.getByLabel('Metadata sources JSON',{exact:true}).fill('["Unverified browser road source"]');
 await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 1 · draft');
 const record=(await revision.textContent())!.split(' · ')[0];await expect(editor.getByLabel('Metadata subject',{exact:true})).toContainText(reference);
 await editor.getByLabel('Metadata change reason',{exact:true}).fill('Reviewed complete section note ಕನ್ನಡ');
 await editor.getByRole('button',{name:'Publish metadata',exact:true}).click();await expect(revision).toContainText('revision 2 · published');
 await inspector(page).getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(inspector(page).getByRole('article',{name:'Inspected metadata '+record,exact:true})).toContainText('0.12345678901234567890123456789');
 await attrs.fill('{"corrected":false,"decimal":0.12345678901234567890123456789}');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 3 · draft');
 await inspect(page);await editor.getByRole('button',{name:'Publish metadata',exact:true}).click();await expect(revision).toContainText('revision 4 · published');
 await editor.getByRole('button',{name:'Withdraw metadata',exact:true}).click();await expect(revision).toContainText('revision 5 · withdrawn');await inspect(page);
 await editor.getByRole('button',{name:'Metadata history',exact:true}).click();await expect(editor.getByLabel('Metadata history',{exact:true})).toContainText('Reviewed complete section note ಕನ್ನಡ');
 await editor.getByRole('button',{name:'Inspect metadata revision 1',exact:true}).click();await expect(editor.getByLabel('Historical metadata snapshot',{exact:true})).toContainText('"zero":0');
 await page.reload();await ready(page);await roadTool(page);await expect(status(page)).toContainText('Saved section restored from reference.');await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveValue(reference);
 await editor.getByRole('button',{name:'Refresh metadata records',exact:true}).click();await expect(editor.getByRole('status',{name:'Metadata status',exact:true})).toContainText('Choose a metadata record');await editor.getByLabel('Metadata record',{exact:true}).selectOption(record);await editor.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect(attrs).toHaveValue('{"corrected":false,"decimal":0.12345678901234567890123456789}');await expect(revision).toContainText('revision 5 · withdrawn');
 await editor.scrollIntoViewIfNeeded();await page.screenshot({path:info.outputPath('road-metadata-editor.png'),animations:'disabled',fullPage:false});

 // Reuse this owned section and record for the routing endpoint's two-editor contract.
 const other=await page.context().newPage();
 try{
  await other.goto(url);await ready(other);
  await roadTool(other);await button(other,'Open road selector').click();await other.getByLabel('Saved section reference',{exact:true}).fill(reference);await button(other,'Load saved section').click();await expect(status(other)).toContainText('Saved section loaded.');
  const stale=other.getByRole('region',{name:'Metadata editor',exact:true}),draft=stale.getByLabel('Metadata attributes JSON',{exact:true}),head=stale.getByLabel('Metadata revision',{exact:true}),message=stale.getByRole('status',{name:'Metadata status',exact:true});
  await stale.getByRole('button',{name:'Refresh metadata records',exact:true}).click();await expect(message).toContainText('Choose a metadata record');await stale.getByLabel('Metadata record',{exact:true}).selectOption(record);await stale.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect(head).toContainText('revision 5 · withdrawn');
  const winner='{"decimal":0.12345678901234567890123456789,"note":"concurrent winner"}',loser='{"decimal":0.98765432109876543210987654321,"note":"retained local draft","null":null}';
  await attrs.fill(winner);await editor.getByLabel('Metadata change reason',{exact:true}).fill('Concurrent road winner');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 6 · draft');
  async function localDraft(){await draft.fill(loser);await stale.getByLabel('Metadata sources JSON',{exact:true}).fill('["Local unverified road source"]');await stale.getByLabel('Effective from UTC',{exact:true}).fill('2026-01-01T00:00:00Z');await stale.getByLabel('Effective to UTC',{exact:true}).fill('2035-01-01T00:00:00Z');await stale.getByLabel('Metadata change reason',{exact:true}).fill('Explicitly reapplied local road draft');}
  await localDraft();
  const attempts:{etag:string|undefined;status:number}[]=[];
  other.on('response',response=>{if(response.request().method()==='PUT'&&response.url()===new URL('api/v1/road-metadata/records/'+record,url).href)attempts.push({etag:response.request().headers()['if-match'],status:response.status()});});
  await stale.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('STALE_REVISION');await expect(draft).toHaveValue(loser);await expect(head).toContainText('revision 5 · withdrawn');
  await stale.getByRole('button',{name:'Compare metadata revision',exact:true}).click();const comparison=stale.getByLabel('Metadata comparison',{exact:true});await expect(comparison).toContainText('Revision 6: ');await expect(comparison).toContainText(winner);await expect(comparison).toContainText('"subject_id":"'+reference+'"');await expect(comparison).toContainText('"subject_revision":"1"');
  await expect(draft).toHaveValue(loser);await expect(stale.getByLabel('Metadata sources JSON',{exact:true})).toHaveValue('["Local unverified road source"]');await expect(stale.getByLabel('Effective from UTC',{exact:true})).toHaveValue('2026-01-01T00:00:00Z');await expect(stale.getByLabel('Effective to UTC',{exact:true})).toHaveValue('2035-01-01T00:00:00Z');await expect(stale.getByLabel('Metadata change reason',{exact:true})).toHaveValue('Explicitly reapplied local road draft');await expect(head).toContainText('revision 5 · withdrawn');
  await stale.scrollIntoViewIfNeeded();await other.screenshot({path:info.outputPath('road-stale-comparison.png'),animations:'disabled',fullPage:false});
  // Comparing must not silently rebase the original precondition or permit overwrite.
  await stale.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('STALE_REVISION');await expect(draft).toHaveValue(loser);
  await stale.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect(message).toContainText('Loaded metadata revision 6.');await expect(draft).toHaveValue(winner);await expect(head).toContainText('revision 6 · draft');await expect(stale.getByLabel('Metadata comparison',{exact:true})).toHaveCount(0);
  await localDraft();await stale.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('Saved metadata revision 7.');await expect(head).toContainText(record+' · revision 7 · draft');await expect(stale.getByLabel('Metadata subject',{exact:true})).toContainText(reference+' · revision 1');await expect(draft).toHaveValue(loser);
  expect(attempts).toEqual([{etag:`"metadata:${record}:5"`,status:412},{etag:`"metadata:${record}:5"`,status:412},{etag:`"metadata:${record}:6"`,status:200}]);await fs.writeFile(info.outputPath('road-stale-write-preconditions.json'),JSON.stringify(attempts,null,2));
  await stale.getByRole('button',{name:'Metadata history',exact:true}).click();await expect(stale.getByLabel('Metadata history',{exact:true}).getByRole('listitem')).toHaveCount(7);await stale.getByRole('button',{name:'Inspect metadata revision 6',exact:true}).click();await expect(stale.getByLabel('Historical metadata snapshot',{exact:true})).toContainText('0.12345678901234567890123456789');await expect(stale.getByLabel('Historical metadata snapshot',{exact:true})).toContainText('concurrent winner');await expect(draft).toHaveValue(loser);
 }finally{await drainCaptures(other);await other.close();}


});

test('road template builder pins exact typed values history retirement and denied reads',async({page},info)=>{
 await open(page);await add(page);await preview(page);const reference=await save(page);
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true}),message=editor.getByRole('status',{name:'Metadata status',exact:true});
 const attrs=editor.getByLabel('Metadata attributes JSON',{exact:true}),revision=editor.getByLabel('Metadata revision',{exact:true});
 await editor.getByRole('button',{name:'New metadata record',exact:true}).click();await editor.getByText('Optional metadata template',{exact:true}).click();
 await editor.getByLabel('Template field key',{exact:true}).fill('distance');await editor.getByLabel('Template field label',{exact:true}).fill('Measured distance');await editor.getByLabel('Template field type',{exact:true}).selectOption('number');await editor.getByLabel('Template numeric unit',{exact:true}).fill('m');await editor.getByLabel('Template field required',{exact:true}).check();await editor.getByRole('button',{name:'Add or replace template field',exact:true}).click();
 const attempts:{key:string|undefined;body:string|null}[]=[];let first=true;
 await page.route('**/api/v1/road-metadata/templates',async route=>{if(route.request().method()!=='POST'){await route.continue();return;}attempts.push({key:route.request().headers()['idempotency-key'],body:route.request().postData()});if(first){first=false;const response=await route.fetch();expect(response.status()).toBe(200);await route.abort('failed');}else await route.continue();});
 await editor.getByRole('button',{name:'Save as new template',exact:true}).click();await expect(message).toContainText('Metadata outcome unknown');await editor.getByRole('button',{name:'Retry same metadata operation',exact:true}).click();await expect(message).toHaveText('Saved template revision 1.');expect(attempts).toHaveLength(2);expect(attempts[0]).toEqual(attempts[1]);await page.unroute('**/api/v1/road-metadata/templates');
 const template=await editor.getByLabel('Metadata template',{exact:true}).inputValue();expect(template).toMatch(/^[0-9a-f-]{36}$/);
 await editor.getByLabel('Metadata field distance',{exact:true}).fill('0.123456789012345678901');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 1 · draft');await expect(attrs).toHaveValue('{"distance":0.123456789012345678901}');const record=(await revision.textContent())!.split(' · ')[0];
 await editor.getByLabel('Metadata change reason',{exact:true}).fill('Explicit unit change');await attrs.fill('{"distance":"wrong type"}');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('TEMPLATE_MISMATCH');await expect(attrs).toHaveValue('{"distance":"wrong type"}');await expect(revision).toContainText('revision 1 · draft');
 await editor.getByLabel('Metadata template JSON',{exact:true}).fill('{"schema_version":1,"name":"Centimetre inspection","additional_fields":true,"fields":{"distance":{"type":"number","label":"Centimetres","unit":"cm","required":true}}}');await editor.getByRole('button',{name:'Save template revision',exact:true}).click();await expect(message).toHaveText('Saved template revision 2.');await expect(editor.getByRole('group',{name:'Centimetre inspection · pinned revision 2',exact:true})).toBeVisible();await editor.getByLabel('Metadata field distance',{exact:true}).fill('5');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 2 · draft');
 await editor.getByRole('button',{name:'Metadata history',exact:true}).click();await editor.getByRole('button',{name:'Inspect metadata revision 1',exact:true}).click();const historical=editor.getByLabel('Historical metadata snapshot',{exact:true});await expect(historical).toContainText('0.123456789012345678901');await expect(historical).toContainText('"unit":"m"');await expect(historical).toContainText('"subject_id":"'+reference+'"');await expect(historical).toContainText('"id":"'+template+'","revision":1');await expect(attrs).toHaveValue('{"distance":5}');
 await editor.getByRole('button',{name:'Retire metadata template',exact:true}).click();await expect(message).toHaveText('Template retired. Historical definitions retained.');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('TEMPLATE_RETIRED');await expect(revision).toContainText('revision 2 · draft');
 await editor.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect(message).toHaveText('Loaded metadata revision 2.');await expect(editor.getByRole('group',{name:'Centimetre inspection · pinned revision 2',exact:true})).toBeVisible();await expect(attrs).toHaveValue('{"distance":5}');
 await editor.getByRole('button',{name:'Refresh metadata templates',exact:true}).click();await expect(message).toHaveText('Choose an optional template.');await editor.getByLabel('Metadata template',{exact:true}).selectOption(template);
 // Transport denial is distinct from the native current-grant revocation checks. It hides the whole private editor.
 await page.route('**/api/v1/road-metadata/templates/'+template+'/*',r=>r.fulfill({status:404,headers:{'Cache-Control':'private, no-store'},json:{code:'NOT_FOUND'}}));await editor.getByRole('button',{name:'Load metadata template',exact:true}).click();await expect(attrs).toHaveCount(0);await expect(revision).toHaveCount(0);await expect(editor.getByLabel('Metadata template',{exact:true})).toHaveCount(0);await page.unroute('**/api/v1/road-metadata/templates/'+template+'/*');
 await fs.writeFile(info.outputPath('road-template-retry.json'),JSON.stringify({reference,record,template,attempts},null,2));await page.screenshot({path:info.outputPath('road-template.png'),animations:'disabled',fullPage:false});
});

test('road metadata pagination preserves exact next records older history and unsaved drafts',async({page},info)=>{
 // 41 real UI writes plus page assertions: the measured 21-write prefix uses 60 seconds.
 test.setTimeout(180000);
 await open(page);await add(page);await preview(page);const reference=await save(page);
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true}),attrs=editor.getByLabel('Metadata attributes JSON',{exact:true}),revision=editor.getByLabel('Metadata revision',{exact:true});
 const initial='{"decimal":0.12345678901234567890123456789,"empty":"","false":false,"null":null,"zero":0}';
 await editor.getByRole('button',{name:'New metadata record',exact:true}).click();await attrs.fill(initial);await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 1 · draft');
 const record=(await revision.textContent())!.split(' · ')[0];
 const message=editor.getByRole('status',{name:'Metadata status',exact:true});
 const choose=editor.getByLabel('Metadata record',{exact:true});
 const next=editor.getByRole('button',{name:'Next metadata page',exact:true});
 const older=editor.getByRole('button',{name:'Older metadata history',exact:true});
 const rows=editor.getByLabel('Metadata history',{exact:true});
 const requests:string[]=[];
 page.on('request',r=>{const u=new URL(r.url());if(r.method()==='GET'&&(u.pathname.endsWith('/road-metadata/sections/'+reference)||u.pathname.endsWith('/road-metadata/records/'+record+'/history')))requests.push(u.pathname+u.search);});
 const values=new Map<string,{raw:string;revision:number}>([[record,{raw:initial,revision:1}]]);
 const optionIDs=()=>choose.locator('option').evaluateAll(ns=>ns.map(n=>n.getAttribute('value')!).filter(Boolean));
 const historyRevisions=()=>rows.getByRole('button').evaluateAll(ns=>ns.filter(n=>n.textContent!.startsWith('Inspect metadata revision ')).map(n=>Number(n.textContent!.split(' ').at(-1))));
 const local='{"decimal":0.98765432109876543210987654321,"note":"unsaved pagination draft"}';
 const kept=async()=>{await expect(attrs).toHaveValue(local);await expect(editor.getByLabel('Metadata change reason',{exact:true})).toHaveValue('Uncommitted pagination reason');};
 let ordered:string[]=[];
 await test.step('record pages enumerate 21 UI-created IDs exactly and reset without changing the draft',async()=>{
  for(let i=1;i<=20;i++){
   await editor.getByRole('button',{name:'New metadata record',exact:true}).click();
   const raw='{"decimal":0.12345678901234567890123456789,"page_record":'+i+'}';
   await attrs.fill(raw);await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('Saved metadata revision 1.');
   const id=(await revision.textContent())!.split(' · ')[0];expect(values.has(id)).toBe(false);values.set(id,{raw,revision:1});
  }
  ordered=[...values.keys()].sort();expect(ordered).toHaveLength(21);
  await editor.getByRole('button',{name:'New metadata record',exact:true}).click();await attrs.fill(local);await editor.getByLabel('Metadata change reason',{exact:true}).fill('Uncommitted pagination reason');
  await editor.getByRole('button',{name:'Refresh metadata records',exact:true}).click();await expect(message).toContainText('Choose a metadata record');
  expect(await optionIDs()).toEqual(ordered.slice(0,20));await expect(next).toBeVisible();await kept();
  await next.click();await expect(message).toContainText('Choose a metadata record');expect(await optionIDs()).toEqual(ordered.slice(20));await expect(next).toHaveCount(0);await kept();
  const tail=ordered[20],expected=values.get(tail)!;await choose.selectOption(tail);await editor.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect(message).toHaveText('Loaded metadata revision '+expected.revision+'.');await expect(attrs).toHaveValue(expected.raw);await expect(revision).toContainText(tail+' · revision '+expected.revision+' ·');
  // Clear the selected head so the dropdown's retained-head option cannot conceal a page error.
  await editor.getByRole('button',{name:'New metadata record',exact:true}).click();await editor.getByRole('button',{name:'Refresh metadata records',exact:true}).click();await expect(message).toContainText('Choose a metadata record');expect(await optionIDs()).toEqual(ordered.slice(0,20));await expect(next).toBeVisible();
  if(!ordered.slice(0,20).includes(record)){await next.click();await expect(message).toContainText('Choose a metadata record');}
  await choose.selectOption(record);await editor.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect(message).toHaveText('Loaded metadata revision 1.');await expect(attrs).toHaveValue(values.get(record)!.raw);
 });
 await test.step('older history reaches the immutable first revision while preserving the current draft and head',async()=>{
  for(let n=2;n<=21;n++){
   await attrs.fill('{"decimal":0.12345678901234567890123456789,"page_revision":'+n+'}');await editor.getByLabel('Metadata change reason',{exact:true}).fill('Pagination revision '+n);await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(message).toContainText('Saved metadata revision '+n+'.');
  }
  await attrs.fill(local);await editor.getByLabel('Metadata change reason',{exact:true}).fill('Uncommitted pagination reason');
  await editor.getByRole('button',{name:'Metadata history',exact:true}).click();await expect(message).toHaveText('Immutable metadata history.');
  const first=Array.from({length:20},(_,i)=>21-i);expect(await historyRevisions()).toEqual(first);for(let n=2;n<=21;n++)await expect(rows.getByRole('listitem').filter({hasText:'Revision '+n+' ·'})).toContainText('Pagination revision '+n);await expect(older).toBeVisible();await kept();
  await editor.getByRole('button',{name:'Inspect metadata revision 6',exact:true}).click();await expect(editor.getByLabel('Historical metadata snapshot',{exact:true})).toContainText('{"decimal":0.12345678901234567890123456789,"page_revision":6}');await kept();
  await older.click();await expect(message).toHaveText('Immutable metadata history.');expect(await historyRevisions()).toEqual([1]);await expect(older).toHaveCount(0);await kept();
  await editor.getByRole('button',{name:'Inspect metadata revision 1',exact:true}).click();const historical=editor.getByLabel('Historical metadata snapshot',{exact:true});await expect(historical).toContainText('"decimal":0.12345678901234567890123456789');await expect(historical).toContainText('"empty":""');await expect(historical).toContainText('"false":false');await expect(historical).toContainText('"null":null');await expect(historical).toContainText('"zero":0');await expect(historical).toContainText('"subject_id":"'+reference+'"');await expect(historical).toContainText('"subject_revision":"1"');await kept();await expect(revision).toContainText(record+' · revision 21 · draft');
  await editor.scrollIntoViewIfNeeded();await page.screenshot({path:info.outputPath('road-pagination-oldest-history.png'),animations:'disabled',fullPage:false});
  await editor.getByRole('button',{name:'Metadata history',exact:true}).click();await expect(message).toHaveText('Immutable metadata history.');expect(await historyRevisions()).toEqual(first);await expect(older).toBeVisible();await kept();await expect(revision).toContainText(record+' · revision 21 · draft');
 });
 const sectionPath=new URL('api/v1/road-metadata/sections/'+reference,url).pathname,historyPath=new URL('api/v1/road-metadata/records/'+record+'/history',url).pathname;
 expect(requests).toContain(sectionPath+'?after='+ordered[19]);expect(requests).toContain(historyPath+'?before=2');// The periodic access check repeats both reads.
 expect(requests.filter(p=>p===sectionPath).length).toBeGreaterThanOrEqual(2);expect(requests.filter(p=>p===historyPath).length).toBeGreaterThanOrEqual(2);
 await fs.writeFile(info.outputPath('road-pagination-observations.json'),JSON.stringify({section:reference,record,ordered_ids:ordered,first_page:ordered.slice(0,20),last_page:ordered.slice(20),history_first:Array.from({length:20},(_,i)=>21-i),history_last:[1],requests},null,2));
});
test('reverse intervals point scope both directions and whole road stay explicit',async({page})=>{
 await open(page);const select=page.getByLabel('Directed road edge',{exact:true});await select.selectOption({index:1});await expect(page.getByLabel('Road start percent',{exact:true})).toHaveValue('100');await add(page,'87.3543','12.3403');let v=await preview(page);expect(v.selection.spans[0].from_ppm).toBe(873543);expect(v.selection.spans[0].to_ppm).toBe(123403);expect(v.bindings[0].edge.forward).toBe(false);await save(page);
 await page.getByLabel('Road scope',{exact:true}).selectOption('point');await page.getByLabel('Road start percent',{exact:true}).fill('50');await button(page,'Select road point').click();v=await preview(page);expect(v.selection.spans[0].from_ppm).toBe(v.selection.spans[0].to_ppm);await save(page);
 await page.getByLabel('Road scope',{exact:true}).selectOption('whole_road');await page.getByLabel('Road direction',{exact:true}).selectOption('both');await button(page,'Select whole mapped road').click();v=await preview(page);expect(v.selection.direction).toBe('both');expect(v.selection.spans).toHaveLength(1);expect([v.selection.spans[0].from_ppm,v.selection.spans[0].to_ppm].sort((a,b)=>a-b)).toEqual([0,1000000]);await save(page);
});
test('keyboard controls preserve ordered repeated traversals and exact decimal edge identity',async({page})=>{
 await open(page);await page.getByLabel('Road scope',{exact:true}).selectOption('section');await add(page,'0','100');await page.getByLabel('Directed road edge',{exact:true}).selectOption({index:1});await expect(page.getByLabel('Road start percent',{exact:true})).toHaveValue('100');await button(page,'Add directed interval').focus();await page.keyboard.press('Enter');let v=await preview(page);expect(v.selection.spans).toHaveLength(2);expect(v.selection.spans.map((s:any)=>[s.from_ppm,s.to_ppm])).toEqual([[0,1000000],[1000000,0]]);expect(v.bindings[0].edge.segment_id).toBe(v.bindings[1].edge.segment_id);
 await page.getByLabel('Directed road edge',{exact:true}).selectOption({index:0});await expect(page.getByLabel('Road start percent',{exact:true})).toHaveValue('0');await button(page,'Add directed interval').click();v=await preview(page);expect(v.selection.spans).toHaveLength(3);expect(v.selection.spans[0]).toEqual(v.selection.spans[2]);expect(v.selection.spans[1].edge_id).not.toBe(v.selection.spans[0].edge_id);await save(page);await button(page,'Close road selector').click();await button(page,'Open road selector').click();await expect(inspector(page).getByRole('article')).toHaveCount(0);await inspect(page);await expect(page.getByLabel('Selected road intervals',{exact:true}).getByRole('listitem')).toHaveCount(3);for(const article of await inspector(page).getByRole('article').all()){const occurrences=JSON.parse((await article.locator('details pre').first().textContent())!);expect(occurrences.map((m:any)=>m.sequence)).toEqual([0,1,2]);expect(occurrences[0].edge_id).toBe(occurrences[2].edge_id);expect(occurrences.map((m:any)=>[m.from_ppm,m.to_ppm])).toEqual([[0,1000000],[1000000,0],[0,1000000]]);}expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('invalid fractions stale graph and malformed catalogue fail closed with draft retained',async({page})=>{
 await open(page);await add(page,'100.0001','100');await expect(status(page)).toContainText('exceeds 100');await expect(page.getByLabel('Selected road intervals',{exact:true}).getByRole('listitem')).toHaveCount(0);await add(page);await page.route('**/api/v1/roads/preview',r=>r.fulfill({status:409,headers:{'Cache-Control':'private, no-store'},json:{code:'ROAD_GRAPH_CONTEXT_UNAVAILABLE'}}));await button(page,'Preview road selection').click();await expect(status(page)).toContainText('ROAD_GRAPH_CONTEXT_UNAVAILABLE');await expect(button(page,'Save road section')).toBeDisabled();await expect(page.getByLabel('Selected road intervals',{exact:true}).getByRole('listitem')).toHaveCount(1);
 await page.unroute('**/api/v1/roads/preview');await page.route('**/api/v1/roads/catalog/*',async r=>{const response=await r.fetch();const body=await response.json();body.edges[0].edge_id=18446744073709551615;await r.fulfill({response,json:body});});await button(page,'Load road').click();await expect(status(page)).toContainText('catalogue is invalid');await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);
});
test('lost save reply retries identical operation after the actual durable commit',async({page})=>{
 await open(page);await add(page);await preview(page);const keys:string[]=[],bodies:string[]=[];let first=true;await page.route('**/api/v1/roads/sections',async r=>{keys.push(r.request().headers()['idempotency-key']);bodies.push(r.request().postData()!);if(first){first=false;const committed=await r.fetch();expect(committed.status()).toBe(200);await r.abort('failed');}else await r.continue();});await button(page,'Save road section').click();await expect(status(page)).toContainText('Save outcome unknown.');await expect(page.getByLabel('Road start percent',{exact:true})).toBeDisabled();await page.context().setOffline(true);await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);await page.context().setOffline(false);await expect(button(page,'Open road selector')).toBeEnabled();await button(page,'Open road selector').click();await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveValue('');await button(page,'Retry same road save').click();await expect(status(page)).toContainText('Saved private road section.');expect(keys).toHaveLength(2);expect(keys[0]).toBe(keys[1]);expect(bodies[0]).toBe(bodies[1]);
});
test('cancelled late reads cannot restore selection and revoked reads clear protected geometry',async({page})=>{
 await open(page);await add(page);await preview(page);await save(page);
 let releaseMetadata!:()=>void,heldMetadata=false;const metadataBarrier=new Promise<void>(r=>releaseMetadata=r);
 await page.route('**/api/v1/inspection/road-sections/**',async r=>{const response=await r.fetch();heldMetadata=true;await metadataBarrier;await r.fulfill({response}).catch(()=>{});});
 await inspector(page).getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect.poll(()=>heldMetadata).toBe(true);await page.getByLabel('Road start percent',{exact:true}).fill('25');releaseMetadata();await expect(inspector(page).getByRole('article')).toHaveCount(0);await page.unroute('**/api/v1/inspection/road-sections/**');
 await button(page,'Load saved section').click();await expect(status(page)).toContainText('Saved section loaded.');await inspect(page);
 heldMetadata=false;let cancelRelease!:()=>void;const cancelBarrier=new Promise<void>(r=>cancelRelease=r);await page.route('**/api/v1/inspection/road-sections/**',async r=>{const response=await r.fetch();heldMetadata=true;await cancelBarrier;await r.fulfill({response}).catch(()=>{});});await inspector(page).getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect.poll(()=>heldMetadata).toBe(true);await inspector(page).getByRole('button',{name:'Cancel metadata inspection',exact:true}).click();cancelRelease();await expect(inspector(page).getByRole('article')).toHaveCount(0);await expect(inspector(page).getByRole('status')).toHaveText('Metadata request cancelled.');await page.unroute('**/api/v1/inspection/road-sections/**');
 await page.route('**/api/v1/inspection/road-sections/**',r=>r.fulfill({status:404,headers:{'Cache-Control':'private, no-store'},json:{code:'NOT_FOUND'}}));await inspector(page).getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(inspector(page).getByRole('status')).toContainText('Metadata unavailable');await expect(inspector(page).getByRole('article')).toHaveCount(0);await page.unroute('**/api/v1/inspection/road-sections/**');
 let release!:()=>void,held=false;const barrier=new Promise<void>(r=>release=r);await page.route('**/api/v1/roads/sections/*',async r=>{const response=await r.fetch();held=true;await barrier;try{await r.fulfill({response});}catch{}});await button(page,'Load saved section').click();await expect.poll(()=>held).toBe(true);await button(page,'Cancel road request').click();release();await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await page.unroute('**/api/v1/roads/sections/*');await button(page,'Load saved section').click();await expect(status(page)).toContainText('Saved section loaded.');await page.route('**/api/v1/roads/sections/*',r=>r.fulfill({status:404,headers:{'Cache-Control':'private, no-store'},json:{code:'NOT_FOUND'}}));await button(page,'Load saved section').click();await expect(status(page)).toContainText('cleared after access changed');await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await expect(button(page,'Save road section')).toHaveCount(0);
});

test('road metadata lost acknowledgement retry and late selection reads retain the exact original draft target',async({page})=>{
 await open(page);await add(page);await preview(page);const reference=await save(page);
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true}),attrs=editor.getByLabel('Metadata attributes JSON',{exact:true}),revision=editor.getByLabel('Metadata revision',{exact:true}),ms=editor.getByRole('status',{name:'Metadata status',exact:true});
 await editor.getByRole('button',{name:'New metadata record',exact:true}).click();await attrs.fill('{"committed":0.123456789012345678901}');
 const attempts:{key:string;body:string}[]=[];let first=true;
 await page.route('**/api/v1/road-metadata/records',async route=>{attempts.push({key:route.request().headers()['idempotency-key'],body:route.request().postData()!});if(first){first=false;const response=await route.fetch();expect(response.status()).toBe(200);await route.abort('failed');}else await route.continue();});
 await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(ms).toContainText('Metadata outcome unknown');await attrs.fill('{"newer":"retained"}');await button(page,'Close road selector').click();await button(page,'Open road selector').click();await editor.getByRole('button',{name:'Retry same metadata operation',exact:true}).click();await expect(revision).toContainText('revision 1 · draft');expect(attempts).toHaveLength(2);expect(attempts[0]).toEqual(attempts[1]);expect(JSON.parse(attempts[0].body).subject_id).toBe(reference);await expect(attrs).toHaveValue('{"newer":"retained"}');await page.unroute('**/api/v1/road-metadata/records');
 const record=(await revision.textContent())!.split(' · ')[0];await editor.getByLabel('Metadata change reason',{exact:true}).fill('Retain original target');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(revision).toContainText('revision 2 · draft');
 let release!:()=>void,held=false;const barrier=new Promise<void>(r=>release=r);
 await page.route('**/api/v1/road-metadata/records/'+record,async route=>{const response=await route.fetch();held=true;await barrier;await route.fulfill({response}).catch(()=>{});});await editor.getByRole('button',{name:'Load metadata record',exact:true}).click();await expect.poll(()=>held).toBe(true);await button(page,'Clear road selection').click();release();await expect(revision).toHaveCount(0);await expect(editor.getByLabel('Metadata comparison',{exact:true})).toHaveCount(0);await expect(attrs).toHaveValue('{"newer":"retained"}');await expect(editor.getByRole('button',{name:'Save metadata',exact:true})).toBeDisabled();
});

test('level-separated crossing feature clicks keep flyover records off the ground road',async({page},info)=>{
 await page.goto(url);await ready(page);await roadTool(page);await button(page,'Open road selector').click();
 const choose=async(label:RegExp)=>{
  await button(page,'Refresh roads').click();await expect(status(page)).toContainText('Choose a road.');
  const select=page.getByLabel('Road catalogue',{exact:true});const id=await select.getByRole('option',{name:label}).getAttribute('value');await select.selectOption(id!);
  await button(page,'Load road').click();await expect(status(page)).toContainText('Road loaded.');
 };
 const pickCrossing=async()=>{
  await button(page,'Pick point on loaded road').click();
  const map=page.getByRole('region',{name:'Public map',exact:true});await map.scrollIntoViewIfNeeded();
  const view=(await page.getByLabel('Map view',{exact:true}).textContent())!;
  const match=view.match(/^(-?[\d.]+), (-?[\d.]+) · z([\d.]+) · bearing (-?[\d.]+)/);expect(match).not.toBeNull();
  const [,lon,lat,zoom,bearing]=match!;expect(Number(bearing)).toBe(0);
  const box=(await page.locator('.map-canvas canvas').boundingBox())!,scale=512*2**Number(zoom);
  const merc=(latitude:number)=>.5-Math.log((1+Math.sin(latitude*Math.PI/180))/(1-Math.sin(latitude*Math.PI/180)))/(4*Math.PI);
  const centre=await freeCentre(page),x=centre.x+(77.634-Number(lon))/360*scale,y=centre.y+(merc(12.992)-merc(Number(lat)))*scale;
  expect(x).toBeGreaterThan(box.x);expect(x).toBeLessThan(box.x+box.width);expect(y).toBeGreaterThan(box.y);expect(y).toBeLessThan(box.y+box.height);
  if(info.project.use.hasTouch)await page.touchscreen.tap(x,y);else await page.mouse.click(x,y);
  await expect(status(page)).toContainText('Point selected on the loaded graph feature.');
  const chosen=await preview(page);expect(chosen.selection.scope).toBe('point');expect(chosen.selection.spans[0].from_ppm).toBe(chosen.selection.spans[0].to_ppm);
  expect(Math.abs(chosen.selection.anchors[0][0]-77.634)).toBeLessThan(.00005);expect(Math.abs(chosen.selection.anchors[0][1]-12.992)).toBeLessThan(.00005);
  await button(page,'Save road section').click();await expect(status(page)).toContainText('Saved private road section.');
  await inspector(page).getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(inspector(page).getByRole('article')).toHaveCount(2);
  return chosen;
 };
 await choose(/^Owned native flyover ·/);const flyover=await pickCrossing();
 expect(flyover.bindings[0].edge.level).toBe(1);expect(flyover.bindings[0].edge.osm_way_id).toBe('9002');
 await expect(inspector(page)).toContainText('flyover_only');await expect(inspector(page)).toContainText('independent-flyover-source-0');await expect(inspector(page)).toContainText('independent-flyover-source-1');
 const flyoverIDs=await inspector(page).getByRole('article').evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-label')));
 await chooseStyle(page,'Dark','studio');await ready(page);await choose(/^Owned native curve ·/);const ground=await pickCrossing();
 expect(ground.bindings[0].edge.level).toBe(0);expect(ground.bindings[0].edge.osm_way_id).toBe('9001');
 expect(ground.selection.road_id).not.toBe(flyover.selection.road_id);expect(ground.bindings[0].edge.segment_id).not.toBe(flyover.bindings[0].edge.segment_id);
 await expect(inspector(page)).not.toContainText('flyover_only');await expect(inspector(page)).toContainText('independent-map-source-0');
 const groundIDs=await inspector(page).getByRole('article').evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-label')));expect(groundIDs.some(id=>flyoverIDs.includes(id))).toBe(false);
 // Keep the owning fixture's fresh rendered-metadata/restart gate meaningful;
 // newly added native crossing records cannot satisfy it by their mere count.
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true});await editor.getByRole('button',{name:'New metadata record',exact:true}).click();
 await editor.getByLabel('Metadata attributes JSON',{exact:true}).fill('{"browser_crossing":true,"false":false,"exact":0.12345678901234567890123456789}');await editor.getByLabel('Metadata sources JSON',{exact:true}).fill('["owned crossing browser source"]');
 await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(editor.getByLabel('Metadata revision',{exact:true})).toContainText('revision 1 · draft');
 await fs.writeFile(info.outputPath('crossing-feature-clicks.json'),JSON.stringify({flyover,ground,flyoverIDs,groundIDs,version:'actual-source9001-source9002-native-catalogue'},null,2));
});
