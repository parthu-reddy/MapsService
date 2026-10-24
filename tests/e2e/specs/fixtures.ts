import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
type Diagnostics={browser:{engine:string;version:string;project:string};errors:string[];warnings:string[];unexpected:string[];requests:{url:string;status?:number;error?:string}[]};
export const test=base.extend<{audit:Diagnostics}>({
  audit:[async({page,context,browser},use,testInfo)=>{
    const audit:Diagnostics={browser:{engine:browser.browserType().name(),version:browser.version(),project:testInfo.project.name},errors:[],warnings:[],unexpected:[],requests:[]};
    const allowed=new Set(['MAPS_E2E_EDITOR_URL','MAPS_E2E_OLD_URL','MAPS_E2E_MAP_URL','MAPS_E2E_ACTUAL_URL','MAPS_E2E_TILE_URL'].map(k=>process.env[k]).filter(Boolean));
    await context.route('**/*',async route=>{
      const url=route.request().url(),u=new URL(url);
      if(!allowed.has(u.origin)){audit.unexpected.push(url);await route.abort('blockedbyclient');}
      else await route.continue();
    });
    page.on('pageerror',e=>audit.errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error')audit.errors.push(m.text());else if(m.type()==='warning')audit.warnings.push(m.text());});
    page.on('response',r=>audit.requests.push({url:r.url(),status:r.status()}));
    page.on('requestfailed',r=>audit.requests.push({url:r.url(),error:r.failure()?.errorText}));
    await use(audit);
    const file=testInfo.outputPath('browser-diagnostics.json');await fs.mkdir(testInfo.outputDir,{recursive:true});await fs.writeFile(file,JSON.stringify(audit,null,2));
    await testInfo.attach('browser-diagnostics',{path:file,contentType:'application/json'});
    if(!page.isClosed()){
      try{
        await testInfo.attach('final-page',{body:Buffer.from(await page.locator('body').innerText({timeout:500})),contentType:'text/plain'});
        await testInfo.attach('final-view',{body:await page.screenshot({timeout:2000}),contentType:'image/png'});
      }catch(error){await testInfo.attach('capture-unavailable',{body:Buffer.from(String(error)),contentType:'text/plain'});}
    }
    expect(audit.unexpected,'No undeclared external runtime asset origin').toEqual([]);
    expect(audit.errors,'No browser application/asset errors').toEqual([]);
  },{auto:true}],
});
export {expect};
export const outer=[[77.590,12.970],[77.606,12.970],[77.606,12.983],[77.590,12.983],[77.590,12.970]];
export const hole=[[77.594,12.974],[77.594,12.979],[77.602,12.979],[77.602,12.974],[77.594,12.974]];
export const second=[[77.610,12.970],[77.620,12.970],[77.620,12.980],[77.610,12.980],[77.610,12.970]];
export const newHole=[[77.6108,12.972],[77.6132,12.972],[77.6132,12.9744],[77.6108,12.9744],[77.6108,12.972]];
// Disconnected rectangle in the gap between the two declared components.
// Phone cases zoom using the normal control so every vertex is outside the
// editor's previous/first-vertex closing targets, then still require all four.
export const newPart=[[77.60675,12.971],[77.60925,12.971],[77.60925,12.9785],[77.60675,12.9785],[77.60675,12.971]];
const zoomSteps=new WeakMap<Page,number>();
export async function detailZoom(page:Page,mobile:boolean){
  if(!mobile)return;
  const zoom=page.getByLabel('Map zoom level',{exact:true});
  const initial=Number((await zoom.innerText()).replace('Zoom ',''));expect(Number.isFinite(initial)).toBe(true);
  await page.getByRole('button',{name:'Zoom in',exact:true}).tap();
  await expect.poll(async()=>Number((await zoom.innerText()).replace('Zoom ',''))).toBeCloseTo(initial+1,2);
  zoomSteps.set(page,(zoomSteps.get(page)??0)+1);
}
export async function openEditor(page:Page){
  await page.goto(process.env.MAPS_E2E_EDITOR_URL!);await expect(page.getByRole('status')).toHaveText('Fixture loaded; stable component identities retained');
  await page.locator('summary').click();await expect(page.locator('#canonical')).toBeVisible();return read(page);
}
export async function read(page:Page){return JSON.parse(await page.locator('#canonical').innerText());}
export async function multipart(page:Page){await page.getByRole('button',{name:'Multipart with hole',exact:true}).click();await expect(page.getByRole('status')).toHaveText('New multipart fixture session');return read(page);}
export async function chooseRing(page:Page,label:string){await page.getByLabel('Ring to edit or remove',{exact:true}).selectOption({label});}
// Independent Web Mercator fitBounds oracle; no map instance/global state is
// injected or read. Matches the declared fixture bounds and 30px padding.
export async function screenPoint(page:Page,point:number[]){
  const rect=await page.locator('#map').boundingBox();if(!rect)throw Error('Visible map missing');
  const x=(lon:number)=>(lon+180)/360;
  const y=(lat:number)=>{const s=Math.sin(lat*Math.PI/180);return .5-Math.log((1+s)/(1-s))/(4*Math.PI);};
  const west=x(77.588),east=x(77.622),north=y(12.985),south=y(12.968),scale=Math.min((rect.width-60)/(east-west),(rect.height-60)/(south-north))*2**(zoomSteps.get(page)??0);
  return {x:rect.x+rect.width/2+(x(point[0])-(west+east)/2)*scale,y:rect.y+rect.height/2+(y(point[1])-(north+south)/2)*scale};
}
export async function tapMap(page:Page,point:number[],touch=false){const p=await screenPoint(page,point);if(touch)await page.touchscreen.tap(p.x,p.y);else await page.mouse.click(p.x,p.y);}
export async function drawRing(page:Page,points:number[][],touch=false){for(const point of points)await tapMap(page,point,touch);}
export async function expectDrawnRing(page:Page,actual:number[][],expected:number[][]){
  const box=await page.locator('#map').boundingBox();if(!box)throw Error('Map missing');
  // Pointer positions are quantized by the browser. Bound the discrepancy by
  // 1.1 CSS pixels from the independently declared fit extent, then require
  // exact serialized round trips separately.
  const tolerance=.034/(box.width-60)*1.1/2**(zoomSteps.get(page)??0);
  expect(actual).toHaveLength(expected.length);
  actual.forEach((p,i)=>p.forEach((v,j)=>expect(Math.abs(v-expected[i][j])).toBeLessThanOrEqual(tolerance)));
  expect(actual[0]).toEqual(actual.at(-1));
}
export async function expectMapFill(page:Page,point:number[],filled:boolean){
  const pos=await screenPoint(page,point);
  await expect.poll(async()=>{
    const image=PNG.sync.read(await page.screenshot({clip:{x:Math.floor(pos.x),y:Math.floor(pos.y),width:1,height:1}}));
    const i=(Math.floor(image.height/2)*image.width+Math.floor(image.width/2))*4;
    const [r,_g,b]=image.data.subarray(i,i+3);
    return b-r>40 && b>80;
  },{message:'Actual canvas fill at independently selected point',timeout:5000}).toBe(filled);
}
export function withoutRevision(v:any){const copy=structuredClone(v);delete copy.revision;return copy;}
