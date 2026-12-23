import {test as base,expect,type Page,type Locator} from '@playwright/test';
import {openLevel,opener} from '../shell';
import fs from 'node:fs/promises';
const url=process.env.MAPS_ASSET_CLIENT!;
const test=base.extend<{audit:void}>({audit:[async({page,browser},use,info)=>{
 const events:any[]=[],pending:Promise<void>[]=[],errors:string[]=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',m=>events.push({kind:'console',type:m.type(),text:m.text()}));
 page.on('requestfailed',r=>events.push({kind:'failure',url:r.url(),failure:r.failure()}));
 page.on('response',r=>{if(['/api/v1/area','/api/v1/search/resources','/api/v1/resources'].some(path=>r.url().includes(path)))pending.push((async()=>{try{const raw=await r.text(),headers:Record<string,string|null>={};for(const key of ['cache-control','content-type','content-disposition','etag','x-request-id'])headers[key]=await r.headerValue(key);events.push({kind:'response',url:r.url(),status:r.status(),raw_body:raw,body:JSON.parse(raw),headers});}catch{}})());});
 await use();await Promise.all(pending);await fs.writeFile(info.outputPath('acceptance-network.json'),JSON.stringify({browser:browser.version(),errors,events},null,2));
 if(!page.isClosed())await page.screenshot({path:info.outputPath('acceptance.png'),fullPage:false,animations:'disabled',timeout:30000});expect(errors).toEqual([]);
 },{auto:true}]});
const areaStatus=(p:Page)=>p.getByRole('status',{name:'Area status',exact:true});
const savedStatus=(p:Page)=>p.getByRole('status',{name:'Persistence status',exact:true});
const button=(p:Page,name:string)=>p.getByRole('button',{name,exact:true});
const draft=async(p:Page)=>JSON.parse((await p.getByLabel('Area draft',{exact:true}).textContent())!);
const ring=(cx:number,cy:number,r:number,n:number,clockwise=false)=>{
 const points=Array.from({length:n-1},(_,i)=>{const a=(clockwise?-1:1)*i*2*Math.PI/(n-1);return [cx+r*Math.cos(a),cy+r*Math.sin(a)];});return [...points,points[0]];
};
const small={type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]};
const envelope=(geometry:any=small)=>JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document:{name:'Area acceptance '+crypto.randomUUID(),attributes:{literal:'<script>inert</script>',zero:0,false:false,null:null},geometry}});
async function open(p:Page){await p.goto(url);await expect(p.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});}
// Every activation uses native keyboard navigation, including the disclosure.
// WebKit uses Option+Tab for all controls under its default macOS preference. DOM reads only inspect focus; no focus/state injection.
const tabKey=(p:Page,reverse=false)=>(p.context().browser()?.browserType().name()==='webkit'?'Alt+':'')+(reverse?'Shift+':'')+'Tab';
async function tabTo(p:Page,target:Locator){
 const visited:any[]=[];for(let i=0;i<140;i++){if(await target.evaluate(e=>e===document.activeElement))return;visited.push(await p.evaluate(()=>{const e=document.activeElement as HTMLElement;return {tag:e?.tagName,label:e?.getAttribute('aria-label'),text:e?.textContent?.slice(0,45),name:e?.closest('label')?.textContent?.slice(0,45)};}));await p.keyboard.press(tabKey(p));}
 throw Error('Control is not reachable with Tab: '+JSON.stringify(await target.evaluate(e=>e.outerHTML))+'; last focus: '+JSON.stringify(visited.slice(-35)));
}
async function activate(p:Page,target:Locator){await tabTo(p,target);await p.keyboard.press('Enter');}
async function type(p:Page,target:Locator,value:string){await tabTo(p,target);await p.keyboard.press('ControlOrMeta+a');await p.keyboard.insertText(value);await expect(target).toHaveValue(value);}
async function importPointer(p:Page,raw:string){await p.getByText('Import area',{exact:true}).click();await p.getByLabel('Area import JSON',{exact:true}).fill(raw);await button(p,'Preview import').click();await expect(button(p,'Use imported draft')).toBeVisible();await button(p,'Use imported draft').click();}

test('keyboard-only import correction validation save export and modal exit',async({page,audit})=>{
 test.setTimeout(120000);await open(page);await activate(page,opener(page,'account'));await activate(page,opener(page,'studio'));await activate(page,button(page,'Open area studio'));await expect(button(page,'Draw area')).toBeEnabled({timeout:25000});
 await activate(page,page.getByText('Import area',{exact:true}));await type(page,page.getByLabel('Area import JSON',{exact:true}),envelope().replace('Area acceptance ','Area acceptance <script>inert</script> ').replace('"attributes":{','"attributes":{"decimal":0.12345678901234567890123456789,'));await activate(page,button(page,'Preview import'));await expect(button(page,'Use imported draft')).toBeVisible();await activate(page,button(page,'Use imported draft'));await expect(page.getByLabel('Area longitude',{exact:true})).toHaveValue('77.6');await expect(page.getByLabel('Area latitude',{exact:true})).toHaveValue('12.974');const original=(await draft(page)).feature.geometry;
 await type(page,page.getByLabel('Area longitude',{exact:true}),'181');await activate(page,button(page,'Apply area coordinate'));await expect(areaStatus(page)).toContainText('Edit refused');expect((await draft(page)).feature.geometry).toEqual(original);
 await type(page,page.getByLabel('Area longitude',{exact:true}),'77.6001');await activate(page,button(page,'Apply area coordinate'));expect((await draft(page)).feature.geometry.coordinates[0][0]).toEqual([77.6001,12.974]);
 await activate(page,button(page,'Validate area'));await expect(areaStatus(page)).toContainText('Server validation complete');await activate(page,button(page,'Save area'));await expect(savedStatus(page)).toContainText('Saved revision 1');await type(page,page.getByLabel('Area longitude',{exact:true}),'77.6002');await activate(page,button(page,'Apply area coordinate'));const pendingDownload=page.waitForEvent('download');await activate(page,button(page,'Download saved area JSON'));const downloaded=await pendingDownload;expect(downloaded.suggestedFilename()).toMatch(/^area-[a-f0-9-]{36}-r1\.json$/);const stream=await downloaded.createReadStream();expect(stream).not.toBeNull();const chunks:Buffer[]=[];for await(const chunk of stream!)chunks.push(Buffer.from(chunk));const exported=Buffer.concat(chunks).toString('utf8');expect(exported).toContain('0.12345678901234567890123456789');expect(JSON.parse(exported).document.geometry.coordinates[0][0]).toEqual([77.6001,12.974]);expect((await draft(page)).feature.geometry.coordinates[0][0]).toEqual([77.6002,12.974]);await activate(page,button(page,'Validate area'));await expect(areaStatus(page)).toContainText('Server validation complete');await activate(page,button(page,'Export canonical area'));await expect(page.getByLabel('Canonical export JSON',{exact:true})).toBeVisible();
 await tabTo(page,button(page,'Close area studio'));await page.keyboard.press(tabKey(page,true));expect(await page.evaluate(()=>document.activeElement?.closest('dialog')?.getAttribute('aria-label'))).toBe('Area studio');await page.keyboard.press(tabKey(page));await expect(button(page,'Close area studio')).toBeFocused();await page.keyboard.press('Escape');await expect(page.getByRole('dialog',{name:'Area studio',exact:true})).toHaveCount(0);await expect(button(page,'Open area studio')).toBeFocused();await expect(page.getByRole('status',{name:'Area overlay status'})).toContainText('revision 1');
});

test('declared 551-position workload preserves holes parts and exact saved round-trip',async({page,isMobile,context,browserName,audit},info)=>{
 test.setTimeout(120000);await open(page);await openLevel(page,'studio');await button(page,'Open area studio').click();await expect(button(page,'Draw area')).toBeEnabled({timeout:25000});
 const geometry={type:'MultiPolygon',coordinates:[[ring(77.603,12.977,.0025,513),ring(77.603,12.977,.0005,33,true)],[[[77.608,12.974],[77.61,12.974],[77.61,12.976],[77.608,12.976],[77.608,12.974]]]]};
 await importPointer(page,envelope(geometry));const before=await draft(page);expect(before.feature.geometry).toEqual(geometry);
 const cdp=browserName==='chromium'?await context.newCDPSession(page):null;const began=Date.now();let baseline:any=null,after:any=null;
 try{
  if(cdp){await cdp.send('Performance.enable');baseline=(await cdp.send('Performance.getMetrics')).metrics;}
  await page.getByLabel('Area ring',{exact:true}).selectOption({label:'Part 1 · hole 1'});await page.getByLabel('Area longitude',{exact:true}).fill('77.60351');await page.getByLabel('Area latitude',{exact:true}).fill('12.977');await page.getByLabel('Area latitude',{exact:true}).press('Enter');
  const edited=await draft(page);expect(edited.parts).toEqual(before.parts);expect(edited.feature.geometry.coordinates[0][0]).toEqual(geometry.coordinates[0][0]);expect(edited.feature.geometry.coordinates[1]).toEqual(geometry.coordinates[1]);
  for(const name of ['Apply area coordinate','Save area','Validate area','Switch area style']){const box=await button(page,name).boundingBox();expect(box!.height).toBeGreaterThanOrEqual(44);}
  await button(page,'Save area').click();await expect(savedStatus(page)).toContainText('Saved revision 1');const canonical=(await draft(page)).feature.geometry;
  await button(page,'Switch area style').click();await button(page,'Close area studio').click();await expect(page.getByRole('status',{name:'Area overlay status'})).toContainText('revision 1');await openLevel(page,'studio');await button(page,'Open area studio').click();await expect(button(page,'Draw new part')).toBeEnabled({timeout:25000});const savedReference=(await page.getByLabel('Saved area revision',{exact:true}).textContent())!.match(/[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}/)![0];await page.getByLabel('Saved area search',{exact:true}).fill(await page.getByLabel('Area name',{exact:true}).inputValue());await button(page,'Find saved areas').click();await expect(page.getByLabel('Saved area',{exact:true})).toContainText('Area acceptance');await page.getByLabel('Saved area',{exact:true}).selectOption(savedReference);await button(page,'Load selected area').click();await expect(savedStatus(page)).toContainText('Loaded saved revision 1');expect((await draft(page)).feature.geometry).toEqual(canonical);
  await button(page,'Export canonical area').click();const exported=JSON.parse(await page.getByLabel('Canonical export JSON',{exact:true}).inputValue());expect(exported.document.geometry).toEqual(canonical);expect(exported.document.geometry.coordinates.flat(2)).toHaveLength(551);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  if(cdp)after=(await cdp.send('Performance.getMetrics')).metrics;
  await fs.writeFile(info.outputPath('complexity-observations.json'),JSON.stringify({positions:551,parts:2,holes:1,isMobile,elapsed_ms:Date.now()-began,baseline,after,scope:'Finite browser-emulation workflow observations; no physical-device frame/memory or national capacity acceptance.'},null,2));
 }finally{await cdp?.detach();}
});

test('unauthorized save response retains exact draft and retry without browser persistence',async({page,context,audit})=>{
 await open(page);await openLevel(page,'studio');await button(page,'Open area studio').click();await expect(button(page,'Draw area')).toBeEnabled({timeout:25000});await importPointer(page,envelope());const before=await draft(page),requests:any[]=[];
 await context.route('**/api/v1/areas',async route=>{if(route.request().method()!=='POST'){await route.continue();return;}requests.push({key:route.request().headers()['idempotency-key'],body:route.request().postData()});await route.fulfill({status:401,json:{code:'UNAUTHORIZED'}});});
 await button(page,'Save area').click();await expect(savedStatus(page)).toContainText('cleared after access changed');expect(await draft(page)).toEqual(before);await expect(page.getByLabel('Saved area revision',{exact:true})).toHaveCount(0);await button(page,'Close area studio').click();await expect(page.getByRole('status',{name:'Area overlay status'})).toHaveText('No saved area selected.');await openLevel(page,'studio');await button(page,'Open area studio').click();expect(await draft(page)).toEqual(before);
 expect(await page.evaluate(()=>JSON.stringify({...localStorage,...sessionStorage}))).not.toContain(before.metadata.name);expect(new URL(page.url()).search).toBe('');
 await context.unroute('**/api/v1/areas');await context.route('**/api/v1/areas',async route=>{if(route.request().method()==='POST')requests.push({key:route.request().headers()['idempotency-key'],body:route.request().postData()});await route.continue();});await button(page,'Check saved area access').click();await expect(savedStatus(page)).toContainText(/Access checked|could not be verified/);if(await button(page,'Check saved area access').isVisible()){await button(page,'Check saved area access').click();}await button(page,'Retry same save').click();await expect(savedStatus(page)).toContainText('Saved revision 1');expect(requests).toHaveLength(2);expect(requests[0]).toEqual(requests[1]);
 // This is an injected transport denial, not a provider/session-expiry proof.
});
