import {test,expect,url,open,loaded,save,draft} from '../savedareas/fixtures';
import {PNG} from 'pngjs';
import {chooseStyle,MAP_ONLY,openLevel} from '../shell';

const fixture=new URL('api/v1/areas/_overlay-fixture',url).href;
const list=(page:any)=>page.getByRole('list',{name:'Private areas',exact:true});
const item=(page:any,id:string)=>list(page).locator('[data-area-id="'+id+'"]');
async function pink(page:any){const raw=await page.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}),p=PNG.sync.read(raw);let count=0;for(let i=0;i<p.data.length;i+=4)if(p.data[i]>145&&p.data[i]<215&&p.data[i+1]<75&&p.data[i+2]>65&&p.data[i+2]<150)count++;return count;}

test('private overlay actor isolation and current grant revocation fence held responses',async({page},info)=>{
 // Fixed actor selection is isolated fixture setup, not an authentication journey.
 const f=await(await page.request.post(fixture+'?actor=A&grant=0')).json();await open(page);await page.getByRole('button',{name:'Close area studio',exact:true}).click();await openLevel(page,'layers');
 const seen=page.waitForResponse(r=>r.url().includes('/areas/overlay/')&&r.status()===200);await page.getByRole('switch',{name:/My areas/}).check();const response=await seen;
 expect(response.headers()['cache-control']).toBe('private, no-store');expect(response.headers()['vary']).toBe('Cookie, Authorization');expect((await response.json()).features.some((x:any)=>x.id===f.a)).toBe(true);
 await expect(item(page,f.a)).toHaveCount(1);await expect(item(page,f.b)).toHaveCount(0);await expect.poll(()=>pink(page)).toBeGreaterThan(10);
 let held=false,holdNext=true,superseded=false,release!:()=>void,finished!:()=>void;const wait=new Promise<void>(r=>release=r),done=new Promise<void>(r=>finished=r);
 await page.route('**/api/v1/areas/overlay/**',async route=>{if(!holdNext){await route.continue();return;}holdNext=false;try{const value=await route.fetch();expect((await value.json()).features.some((x:any)=>x.id===f.a)).toBe(true);held=true;await wait;if(route.request().failure())return;try{await route.fulfill({response:value});}catch(error){if(!superseded||!String(error).includes('Route is already handled'))throw error;}}finally{finished();}});
 await page.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect.poll(()=>held).toBe(true);
 await page.request.post(fixture+'?actor=B');await expect(item(page,f.a)).toHaveCount(0,{timeout:11000});superseded=true;release();await done;await page.unroute('**/api/v1/areas/overlay/**');
 await page.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect(item(page,f.b)).toHaveCount(1);await expect(item(page,f.a)).toHaveCount(0);
 await page.request.post(fixture+'?grant=1');await page.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect(item(page,f.a)).toHaveCount(1);
 await page.request.post(fixture+'?grant=0');await expect(item(page,f.a)).toHaveCount(0,{timeout:11000});await expect(item(page,f.b)).toHaveCount(1);
 await page.screenshot({path:info.outputPath('actor-b-current.png'),animations:'disabled'});
 const stores=await page.evaluate(()=>({local:{...localStorage},session:{...sessionStorage}}));expect(JSON.stringify(stores)).not.toContain(f.a);expect(JSON.stringify(stores)).not.toContain('coordinates');
});

test('committed geometry refresh and selected private area survive a rebuilt map style',async({page,context},info)=>{
 const f=await(await page.request.post(fixture+'?actor=A&grant=0')).json();await open(page);await page.getByRole('button',{name:'Close area studio',exact:true}).click();await openLevel(page,'layers');
 await page.getByRole('switch',{name:/My areas/}).check();await expect(item(page,f.a)).toHaveCount(1);
 const choice=()=>item(page,f.a);await choice().click();await expect(choice()).toHaveAttribute('aria-pressed','true');
 // Change a real vertex through the editor coordinate form and save through HTTP.
 await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();await loaded(page,f.a);
 await page.getByLabel('Area ring',{exact:true}).selectOption({label:'Part 1 · outer 0'});
 const before=await draft(page),old=before.feature.geometry.coordinates[0][0][0];const edited=old-0.00001;
 await page.getByLabel('Area longitude',{exact:true}).fill(String(edited));await page.getByRole('button',{name:'Apply area coordinate',exact:true}).click();
 const request=page.waitForResponse(async r=>r.url().includes('/areas/overlay/')&&r.status()===200&&(await r.json()).features.some((x:any)=>x.id===f.a&&x.properties.revision>f.a_revision));await save(page);const next=await request;const overlay=await next.json();const area=overlay.features.find((x:any)=>x.id===f.a);
 await page.getByRole('button',{name:'Close area studio',exact:true}).click();await openLevel(page,'layers');expect(area.properties.revision).toBeGreaterThan(f.a_revision);expect(area.geometry.coordinates.flat(2).some((p:number)=>typeof p==='number'&&Math.abs(p-edited)<1e-8)).toBe(true);await expect(choice()).toContainText('revision '+area.properties.revision);await expect(choice()).toHaveAttribute('aria-pressed','true');
 await expect.poll(()=>pink(page)).toBeGreaterThan(10);await chooseStyle(page,'Dark');await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.');await expect(choice()).toHaveAttribute('aria-pressed','true');await expect.poll(()=>pink(page)).toBeGreaterThan(10);
 await page.screenshot({path:info.outputPath('private-dark-revision.png'),animations:'disabled'});
 await openLevel(page,'home');const link=page.getByRole('button',{name:'Share',exact:true});await link.click();const href=await page.getByLabel('Public view link',{exact:true}).inputValue();expect(href).not.toContain(f.a);expect(href).not.toContain(String(edited));expect([...new URL(href).searchParams.keys()].sort()).toEqual(['bearing','highways','lat','lon','pitch','pois','roads','style','z']);
 // Another actor is selected only at the owned fixture boundary. The public
 // destination receives no selected private resource or overlay request.
 await page.request.post(fixture+'?actor=B&grant=0');
 const other=await context.newPage();const privateRequests:string[]=[];other.on('request',r=>{if(r.url().includes('/areas/overlay/'))privateRequests.push(r.url());});try{const session=await other.request.get(new URL('api/v1/auth/session',url).href);expect((await session.json()).subject).toBe('B');await other.goto(href);await expect(other.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.');await openLevel(other,'layers');await expect(other.getByRole('switch',{name:/My areas/})).not.toBeChecked();await expect(item(other,f.a)).toHaveCount(0);expect(privateRequests).toEqual([]);}finally{await other.close();}
});
