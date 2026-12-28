import {expect,test,type BrowserContext,type Page,type Response} from '@playwright/test';
import {execFile,spawn} from 'node:child_process';
import {promisify} from 'node:util';
import {readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {LABEL} from '../../../apps/web/src/shell/copy';
import {backButton,dropPinAt,openLevel,pixels,raise,rest,searchField,title,typeStop} from '../shell';
const runFile=promisify(execFile);
export const root=path.resolve(import.meta.dirname,'../../..');
export const origin=process.env.MAPS_SESSION_ORIGIN!;
const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'maps-local-identity';
if(!/^maps-(?:local-identity|review-[a-z0-9]+)$/.test(project))throw Error('Use an owned Maps Compose project');
const container=(service:string)=>project+'-'+service+'-1';
// An owned review stack on this machine serves a throwaway certificate, so it may run in every pinned engine.
export const loopbackReview=project.startsWith('maps-review-')&&/^https:\/\/localhost:\d+$/.test(origin??'');
export const phone=process.env.MAPS_LIVE_TEST_PHONE!,authority='https://identity.local/maps';
if(!/^9000[0-9]{6}$/.test(phone))throw Error('Use the runner-owned synthetic account');
export const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export async function command(args:string[],includeStderr=false){
 try{
  const output=await runFile('docker',args,{timeout:15000,maxBuffer:65536});
  return (includeStderr?output.stdout+'\n'+output.stderr:output.stdout).trim();
 }
 catch{throw Error('Owned Docker fixture operation failed');}
}
export async function sql(input:string){
 await new Promise<void>((done,fail)=>{
  const child=spawn('docker',['exec','-i',container('database'),'psql','-X','-q','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps'],{stdio:['pipe','ignore','ignore']});
  const timer=setTimeout(()=>{child.kill('SIGTERM');fail(Error('Owned spatial fixture operation timed out'));},15000);
  child.on('error',()=>{clearTimeout(timer);fail(Error('Owned spatial fixture unavailable'));});
  child.on('exit',code=>{clearTimeout(timer);code===0?done():fail(Error('Owned spatial fixture operation refused'));});
  child.stdin.on('error',()=>{});child.stdin.end(input);
 });
}
export async function scalar(input:string){
 return command(['exec',container('database'),'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps','-c',input]);
}
export async function identityFault(action:'pause'|'unpause'){
 const service=container('identity');
 if(!project.startsWith('maps-review-')||
    await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',service])!==project||
    await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.service"}}',service])!=='identity'){
  throw Error('Owned review Identity service required');
 }
 await command([action,service]);
 return await command(['inspect','--format','{{.State.Paused}}',service])==='true';
}
export async function fixtureOwner(){
 for(const service of ['database','identity-cache']){
  const label=await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',container(service)]);
  if(label!==project)throw Error('Local synthetic fixture ownership mismatch');
 }
 const config=JSON.parse(await readFile(path.join(root,'.tools/local-identity/private/java-adapter.json'),'utf8'));
 const localReview=project.startsWith('maps-review-')&&(origin==='https://maps-review.test'||loopbackReview);
 if(config.public_origin!==origin||!localReview&&!/^https:\/\/[a-z0-9-]+\.trycloudflare\.com$/.test(origin))throw Error('Local preview origin mismatch');
}
// The app offers place search only while a national release is attached, and saved routes, area comparison and analysis
// only while none is. An owned review stack publishes one synthetic release over its own services
// (scripts/e2e/review_release.py), so a journey that needs both reloads between them. Always leave it detached.
export async function nationalRelease(attached:boolean){
 const service=container('release-fixture');
 if(!project.startsWith('maps-review-')||await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',service])!==project)throw Error('Owned review release service required');
 await command(['exec',service,...(attached?['touch']:['rm','-f']),'/state/attached']);
}
export async function reloadWithRelease(page:Page,attached:boolean,theme='Streets'){
 await nationalRelease(attached);
 await page.reload();
 await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(theme+' map ready.',{timeout:25000});
 await expect(page.getByLabel('National services scope',{exact:true})).toHaveCount(attached?1:0);
}
// The body the page received. A browser may discard it after a navigation or a cache decision, so then the same address is
// read again from the same product with the same session; the page's own response still supplies the status, and the report
// names every address read twice.
export async function bodyOf(page:Page,response:Response):Promise<Buffer>{
 try{return await response.body();}
 catch(error){
  if(response.request().method()!=='GET')throw error;
  const again=await page.context().request.get(response.url());
  expect(again.status(),'The repeated read must answer as the page saw it').toBe(response.status());
  test.info().annotations.push({type:'body-read-again',description:productPath(response.url())});
  return again.body();
 }
}
export const jsonOf=async(page:Page,response:Response)=>JSON.parse((await bodyOf(page,response)).toString('utf8'));
// The product address a request means: a release set serves the same operations under its own content address.
export function productPath(url:string){
 const pathname=new URL(url).pathname,match=/^\/api\/v1\/release\/v1\/sets\/[0-9a-f]{64}\/(search|postal|graph)\/(.+)$/.exec(pathname);
 return match?{search:'/api/v1/',postal:'/api/v1/countries/IN/postal-codes/',graph:'/api/v1/routes/'}[match[1] as 'search'|'postal'|'graph']+match[2]:pathname;
}
// Copy and paste as a person does, with keys only, so every engine is read the same way: no engine but Chromium lets a
// page read the clipboard on request. The pad's own sentinel is copied first, so an ignored copy cannot pass.
export async function clipboardPad(context:BrowserContext){
 const pad=await context.newPage();
 await pad.setContent('<textarea aria-label="Paste pad"></textarea>');
 const field=pad.getByLabel('Paste pad',{exact:true});
 const paste=async()=>{await pad.bringToFront();await field.fill('');await field.press('ControlOrMeta+V');return field.inputValue();};
 return {paste,close:()=>pad.close(),arm:async(sentinel:string)=>{
  await pad.bringToFront();await field.fill(sentinel);await field.press('ControlOrMeta+A');await field.press('ControlOrMeta+C');
  expect(await paste(),'The clipboard must work before the link is copied').toBe(sentinel);
 }};
}
export async function terrainAdmission(enabled:boolean){
 const volume=project+'_edge_secrets';
 if(await command(['volume','inspect','--format','{{index .Labels "com.docker.compose.project"}}',volume])!==project)throw Error('Owned terrain volume required');
 const image=await command(['inspect','--format','{{.Image}}',container('database')]);
 await command(['run','--rm','--network','none','--user','0','--label','maps.local.feature=terrain-fault','--mount','type=volume,src='+volume+',dst=/target','--entrypoint','/bin/sh',image,'-c',enabled?'test -e /target/terrain/config.off && mv /target/terrain/config.off /target/terrain/config.json':'test ! -e /target/terrain/config.off && mv /target/terrain/config.json /target/terrain/config.off']);
}
// Labels of the shared labouffe sign-in screen (@labouffe/ui), which Maps renders.
export const PHONE_LABEL='PHONE NUMBER',CODE_LABEL='ENTER SECURE CODE';
export async function signIn(page:Page,phoneNumber=phone){
 if(!/^9000[0-9]{6}$/.test(phoneNumber))throw Error('Owned synthetic phone required');
 await openLevel(page,'account');
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 // The sheet moves focus to its first control just after it is drawn; text entered before that would go to that control.
 await expect(page.getByRole('dialog',{name:'Sign in',exact:true}).getByRole('button',{name:'Cancel',exact:true})).toBeFocused();
 await page.getByLabel(PHONE_LABEL,{exact:true}).fill(phoneNumber);
 await expect(page.getByLabel(PHONE_LABEL,{exact:true})).toHaveValue(phoneNumber);
 await page.getByRole('button',{name:'Send One-Time OTP',exact:true}).click();
 await expect(page.getByLabel(CODE_LABEL,{exact:true})).toBeVisible();
 let code=await command(['exec',container('identity-cache'),'redis-cli','--raw','GET','OTP:'+phoneNumber+':LOGIN']);
 if(!/^[0-9]{6}$/.test(code))throw Error('Owned synthetic code unavailable');
 // The page opens afresh once signed in; until then what a test reads or presses is still the page that is leaving.
 await page.evaluate(()=>{(window as Window&{leaving?:boolean}).leaving=true;});
 try{
  await page.getByLabel(CODE_LABEL,{exact:true}).fill(code);code='';
  await page.getByRole('button',{name:'Verify & Secure Log In',exact:true}).click();
 }catch{throw Error('Rendered synthetic sign-in submission failed');}
 finally{code='';const field=page.getByLabel(CODE_LABEL,{exact:true});if(await field.count())await field.fill('',{timeout:1000}).catch(()=>{});} // it leaves with the page
 await expect.poll(()=>page.evaluate(()=>!('leaving' in window)&&!!document.querySelector('#search-field')).catch(()=>false),{timeout:15000,message:'The signed-in page must open'}).toBe(true);
 await openLevel(page,'account');await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
}
export async function session(context:BrowserContext){
 const response=await context.request.get(origin+'/api/v1/maps-session/session');
 if(!response.ok())throw Error('Current session unavailable');
 return await response.json();
}
export async function logout(context:BrowserContext){
 const value=await session(context);
 if(value.authenticated){
  const response=await context.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':value.csrf,'Content-Length':'0'}});
  if(!response.ok())throw Error('Owned test session cleanup failed');
 }
}
// A phone shows a smaller part of the map. Pan down as a keyboard reader would until the named feature is drawn, so the same
// features are compared on every screen; a desktop map already shows it and is not moved.
export async function panIntoView(page:Page,visible:()=>Promise<string[]>,feature:string){
 for(let press=0;press<2;press++){
  if((await visible()).includes(feature))return;
  const view=page.getByRole('status',{name:'Map view',exact:true}),before=await view.innerText();
  await page.locator('.map-canvas canvas').press('ArrowDown');
  await expect(view).not.toHaveText(before);
 }
 await expect.poll(visible,{message:feature+' must be drawn after panning'}).toContain(feature);
}
// The independent client lists what its own map draws, by layer. On a phone the same pan brings the same features in.
export async function panClientIntoView(page:Page,oracle:Record<string,string[]>){
 const drawn=async()=>{const layers=JSON.parse(await page.locator('#features').textContent()||'{}') as Record<string,string[]>;return Object.entries(oracle).every(([layer,ids])=>ids.every(id=>layers[layer]?.includes(id)));};
 for(let press=0;press<2;press++){
  if(await expect.poll(drawn,{timeout:3000}).toBe(true).then(()=>true,()=>false))return;
  await page.locator('#map canvas').press('ArrowDown');
 }
}
// Resize the window and wait until the map has taken its new size.
async function resizeMap(page:Page,size:{width:number;height:number}){
 const box=async()=>JSON.stringify(await page.locator('.map-canvas canvas').boundingBox()),before=await box();
 await page.setViewportSize(size);await expect.poll(box).not.toBe(before);
}
// A click reports whole CSS pixels, and a fractional pixel ratio can give the map a fractional width. Widen the window until
// the map's centre is a whole pixel, so the centre can be clicked. Says whether the window changed.
export async function wholePixelCentre(page:Page){
 const width=async()=>(await page.locator('.map-canvas canvas').boundingBox())!.width;let changed=false;
 for(let step=0;step<16&&await width()%2;step++){const size=page.viewportSize()!;await resizeMap(page,{width:size.width+1,height:size.height});changed=true;}
 expect(await width()%2,'The map centre must be a whole pixel').toBe(0);
 return changed;
}
export async function tallerWindow(page:Page){
 const size=page.viewportSize()!;await resizeMap(page,{width:size.width,height:(Math.floor(size.height/10)+1)*10});
}
/** Studio shows one tool at a time, chosen on its rail. */
export async function openTool(page:Page,tool:'Areas'|'Road notes'|'Compare'|'Analyses'){
 await openLevel(page,'studio');
 const button=page.getByRole('toolbar',{name:'Studio tools',exact:true}).getByRole('button',{name:tool,exact:true});
 await button.click();await expect(button).toHaveAttribute('aria-pressed','true');
}
export async function openAreaStudio(page:Page){await openTool(page,'Areas');await page.getByRole('button',{name:'Open area studio',exact:true}).click();await expect(page.getByRole('button',{name:'Close area studio',exact:true})).toBeVisible({timeout:15000});}
export async function openRoadSelector(page:Page){await openTool(page,'Road notes');await page.getByRole('button',{name:'Open road selector',exact:true}).click();}
/** Two stops on the synthetic roads. The route calculates itself once both are known. */
export async function calculateRoute(page:Page){
 await openLevel(page,'directions');
 await expect(page.getByRole('status',{name:'Directions status',exact:true})).toHaveText(LABEL.chooseAStartAnd,{timeout:15000});
 for(const [stop,lon] of [[1,'77.65'],[2,'77.655']] as const)await typeStop(page,stop,lon,'12.95');
 await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1',{timeout:15000});
}
/** Saves the calculated route and shows the account level, where the saved one is. */
export async function saveRoute(page:Page,name:string){
 await openLevel(page,'directions');
 await page.getByLabel('New saved route name',{exact:true}).fill(name);
 await page.getByRole('button',{name:'Save selected route',exact:true}).click();
 await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText(name);
 await openLevel(page,'account');
}
/** The PIN level without place search, which needs an attached release: a pin dropped inside the PIN's area offers it. */
const INSIDE:Record<string,[string,string]>={'123456':['77.61','12.975'],'234567':['77.625','12.975']};
export async function openPINFromMap(page:Page,code:string){
 await dropPinAt(page,...INSIDE[code]);
 await page.getByRole('button',{name:'Show boundary of PIN '+code,exact:true}).click();
 await expect(title(page)).toHaveText('PIN codes');await rest(page);await raise(page);
}
/** The chosen PIN and its neighbour, kept by a level that may not be the one on screen, and still drawn on the map. */
export async function keptPIN(page:Page,code:string,neighbour?:string){
 await expect(page.getByRole('heading',{name:'PIN '+code,exact:true,includeHidden:true})).toHaveCount(1);
 if(neighbour)await expect(page.getByRole('button',{name:'Select PIN '+neighbour,exact:true,includeHidden:true})).toHaveCount(1);
 await expect.poll(async()=>{
  const color=await page.evaluate(()=>{const c=document.createElement('canvas').getContext('2d')!;c.fillStyle=getComputedStyle(document.documentElement).getPropertyValue('--color-info').trim();c.fillRect(0,0,1,1);return [...c.getImageData(0,0,1,1).data];});
  return pixels(page,color);
 },{message:'PIN '+code+' must stay drawn on the map',timeout:15000}).toBeGreaterThan(20);
}
/** Finds one of the account's own areas in the search field and opens it. */
export async function openOwnArea(page:Page,text:string,name:string){
 await openLevel(page,'search');await searchField(page).fill(text);
 const option=page.getByRole('option').filter({hasText:name});
 await expect(option).toHaveCount(1,{timeout:15000});await option.click();
 const card=page.getByRole('article',{name:LABEL.privateArea,exact:true});await expect(card).toContainText(name);return card;
}
/** Walks Back to a level that has no opener of its own, such as a place card. */
export async function backTo(page:Page,name:string){
 while(await title(page).textContent()!==name){
  const before=await title(page).textContent();await backButton(page).click();await expect(title(page)).not.toHaveText(before!);
 }
 await rest(page);await raise(page);
}
