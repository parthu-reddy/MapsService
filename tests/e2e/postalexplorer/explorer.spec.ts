import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {MAP_ONLY,chooseStyle,freeCentre,openLevel,openPIN,pinned,pixels,rebuildMap,rest,searchField,searchFor,themeColour,title} from '../shell';
const url=process.env.MAPS_ASSET_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!;
const test=base.extend<{audit:{responses:{url:string;body:any}[]}}>({audit:[async({page,context,browser},use,info)=>{
 const responses:{url:string;body:any}[]=[],errors:string[]=[],network:unknown[]=[],console:unknown[]=[];
 await context.addCookies([{name:'maps_postal_private_canary',value:'owned-account-cookie',url,secure:true,httpOnly:true}]);
 await context.route('**/*',async route=>{if(![new URL(url).origin,origin].includes(new URL(route.request().url()).origin)){errors.push('Unexpected external request '+route.request().url());await route.abort();}else await route.continue();});
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>console.push({type:m.type(),text:m.text()}));page.on('requestfailed',r=>network.push({url:r.url(),failure:r.failure()}));
 page.on('response',async r=>{network.push({url:r.url(),status:r.status()});if(r.url().includes('/postal/')){const headers=await r.request().allHeaders();if(headers.cookie?.includes('maps_postal_private_canary'))errors.push('Public postal request sent account cookie');try{responses.push({url:r.url(),body:await r.json()});}catch{}}});
 await use({responses});await fs.mkdir(info.outputDir,{recursive:true});await fs.writeFile(info.outputPath('diagnostics.json'),JSON.stringify({browser:browser.version(),project:info.project.name,responses,errors,network,console},null,2));if(!page.isClosed())await page.screenshot({path:info.outputPath('final.png'),fullPage:true,timeout:30000});expect(errors).toEqual([]);
 },{auto:true}]});
const state=(p:Page)=>p.getByRole('status',{name:'Postal status'});
const sidebar=(p:Page)=>p.getByRole('region',{name:'Postal explorer'});
const neighbors=(p:Page)=>p.getByRole('list',{name:'Postal neighbours'});
async function open(p:Page){await p.goto(url);await expect(p.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});}
async function search(p:Page,code:string){await openPIN(p,code);await expect(state(p)).not.toHaveText(LABEL.loadingPostalBoundaryAnd);}
const searchState=(p:Page)=>p.getByRole('status',{name:'Search status',exact:true});
/** While a page loads the button stands disabled; it goes with the last page. */
async function all(p:Page){const more=p.getByRole('button',{name:'Load more neighbours'}),count=neighbors(p).getByRole('button');while(await more.count()){const before=await count.count();await more.click();await expect.poll(()=>count.count()).toBeGreaterThan(before);}}
async function point(p:Page,lon:string,lat:string){await openLevel(p,'home');await p.getByLabel('Longitude',{exact:true}).fill(lon);await p.getByLabel('Latitude',{exact:true}).fill(lat);await p.getByRole('button',{name:'Show coordinate',exact:true}).click();await expect(p.getByRole('status',{name:'Map status'})).toContainText('map ready.');}
/** The middle of the nth shape from the bottom of the strip of 16 equal neighbours the first page draws (230001 is lowest). */
async function neighbourRow(p:Page,n:number){await rest(p);const [r,g,b]=await themeColour(p,'--color-success'),area=p.locator('.map-canvas'),box=(await area.boundingBox())!,png=PNG.sync.read(await area.screenshot({style:MAP_ONLY}));let left=Infinity,right=-1,top=Infinity,bottom=-1;for(let i=0;i<png.data.length;i+=4){if(Math.abs(png.data[i]-r)>3||Math.abs(png.data[i+1]-g)>3||Math.abs(png.data[i+2]-b)>3)continue;const x=i/4%png.width,y=Math.floor(i/4/png.width);left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);}expect(right).toBeGreaterThan(left);const scale=png.width/box.width;return {x:box.x+(left+right)/2/scale,y:box.y+(bottom-(bottom-top)*(n-.5)/16)/scale};}
/** Asking about a point is dropping a pin there: its card looks the PIN up. */
const lookup=async(p:Page)=>{await p.getByRole('button',{name:'Drop pin at map centre',exact:true}).click();await expect(title(p)).toHaveText("What's here");};
const lookupState=(p:Page)=>p.getByRole('status',{name:'Postal boundary lookup status'});
async function colors(p:Page){return {selected:await pixels(p,await themeColour(p,'--color-info')),edge:await pixels(p,await themeColour(p,'--color-success')),corner:await pixels(p,await themeColour(p,'--color-warning'))};}

test('search pages exact canonical highlights and edge/corner list lengths match actual API',async({page,audit})=>{
 await open(page);await search(page,'123456');await expect(state(page)).toContainText('loaded');await expect(page.getByLabel('Postal page count')).toHaveText('Showing 16 of 17 edge neighbours.');await all(page);await expect(neighbors(page).getByRole('button')).toHaveCount(17);
 await expect.poll(()=>audit.responses.filter(r=>r.url.includes('/123456/neighbors')&&r.body.features).length).toBe(2);const pages=audit.responses.filter(r=>r.url.includes('/123456/neighbors')&&r.body.features);const expected=pages.flatMap(r=>r.body.features);
 expect(expected.map(f=>f.properties.postal_code).sort()).toEqual(['234567',...Array.from({length:16},(_,i)=>'230'+String(i+1).padStart(3,'0'))].sort());
 for(const f of expected)await expect(neighbors(page).getByRole('listitem').filter({has:page.getByRole('button',{name:'Select PIN '+f.properties.postal_code,exact:true})})).toContainText(f.properties.shared_border_m.toFixed(2)+' m');
 const outline=()=>audit.responses.find(r=>r.url.includes('/123456/geometry'));await expect.poll(()=>!!outline()).toBe(true);const geom=outline()!.body;expect(geom.geometry.coordinates).toHaveLength(2);expect(geom.geometry.coordinates[0]).toHaveLength(2);expect(geom.geometry.coordinates[0][0][1][0]).toBe(4.000000000123456);
 await expect.poll(async()=>(await colors(page)).selected).toBeGreaterThan(20);await expect.poll(async()=>(await colors(page)).edge).toBeGreaterThan(20);
 await page.getByLabel('Include corner contacts',{exact:true}).check();await expect(state(page)).toContainText('loaded');await all(page);await expect(neighbors(page).getByRole('button')).toHaveCount(18);await expect(neighbors(page).locator('li.corner')).toContainText('678901');await expect(neighbors(page).locator('li.corner')).toContainText('Corner contact · 0.00 m');await expect.poll(async()=>(await colors(page)).corner).toBeGreaterThan(20);
 await sidebar(page).getByText('Postal sources and release',{exact:true}).click();await expect(sidebar(page)).toContainText('Synthetic engineering data');await expect(sidebar(page)).toContainText('2026-10-01');await page.getByLabel('Include corner contacts').uncheck();await expect(state(page)).toContainText('loaded');await expect.poll(async()=>(await colors(page)).corner).toBe(0);
});
test('map polygon clicks and equivalent neighbour buttons select the same PIN',async({page})=>{
 await open(page);await search(page,'123456');await expect(state(page)).toContainText('loaded');const at=await freeCentre(page);await page.mouse.click(at.x,at.y,{button:'right'});await expect(title(page)).toHaveText("What's here");await openLevel(page,'pin-code');await expect(sidebar(page).getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();const row=await neighbourRow(page,4);await page.mouse.click(row.x,row.y);await expect(sidebar(page).getByRole('heading',{name:'PIN 230004',exact:true})).toBeVisible();await expect(neighbors(page).getByRole('button',{name:'Select PIN 123456',exact:true})).toBeVisible();await neighbors(page).getByRole('button',{name:'Select PIN 123456',exact:true}).click();await expect(sidebar(page).getByRole('heading',{name:'PIN 123456',exact:true})).toBeVisible();
});
test('late selection cannot overwrite a newer PIN across a map style change',async({page,context})=>{
 let release!:()=>void;const barrier=new Promise<void>(r=>release=r);let held=false;
 await context.route('**/postal/123456',async route=>{held=true;const response=await route.fetch();await barrier;await route.fulfill({response}).catch(()=>{});});
 await open(page);await openPIN(page,'123456');await expect.poll(()=>held).toBe(true);await chooseStyle(page,'Dark','pin-code');await search(page,'567890');release();await expect(state(page)).toHaveText('No exact neighbours in this complete postal release.');await expect(sidebar(page).getByRole('heading',{name:'PIN 567890'})).toBeVisible();await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.',{timeout:25000});await expect(neighbors(page).getByRole('button')).toHaveCount(0);
});
test('malformed unknown unavailable incomplete and complete-empty states stay distinct',async({page,context})=>{
 // A PIN without a boundary has nothing to open, so its state is told where it was searched. Five digits are not a PIN.
 await open(page);await searchFor(page,'12345');await expect(searchState(page)).not.toHaveText('Searching…');await expect(page.getByLabel('Search PIN result')).toHaveCount(0);
 for(const [code,expected] of [['999999',COPY.postal.unknown],['345678',COPY.search.pinNoBoundary]]){await searchFor(page,code);await expect(searchState(page)).toHaveText(expected);await expect(page.getByRole('button',{name:'Show boundary',exact:true})).toHaveCount(0);}
 for(const [code,expected] of [['456789',COPY.postal.maybeMore],['567890','No exact neighbours in this complete postal release.']]){await search(page,code);await expect(state(page)).toHaveText(expected);await expect(neighbors(page).getByRole('button')).toHaveCount(0);}
 await context.route('**/postal/123456',route=>route.fulfill({status:503,headers:pinned(route),json:{error:{code:'POSTAL_UNAVAILABLE'}}}));await search(page,'123456');await expect(state(page)).toHaveText(COPY.postal.temporarily);await expect(page.getByRole('list',{name:'Postal neighbours'})).toHaveCount(0);await context.unroute('**/postal/123456');await search(page,'123456');await expect(state(page)).toContainText('loaded');
});
test('changed release and failed next pages cannot merge stale neighbour highlights',async({page,context})=>{
 await open(page);await search(page,'123456');await context.route('**/neighbors?**',async route=>{const u=new URL(route.request().url());if(!u.searchParams.has('cursor'))return route.continue();const r=await route.fetch(),p=await r.json();p.adjacency_release_id='00000000-0000-4000-8000-000000000799';await route.fulfill({response:r,json:p});});await page.getByRole('button',{name:'Load more neighbours'}).click();await expect(state(page)).toHaveText(COPY.postal.released);await expect(neighbors(page)).toHaveCount(0);await expect.poll(async()=>(await colors(page)).edge).toBe(0);await context.unroute('**/neighbors?**');await search(page,'123456');await all(page);await expect(neighbors(page).getByRole('button')).toHaveCount(17);
});
test('keyboard controls and map point candidates provide accessible selection',async({page,context})=>{
 await open(page);await openLevel(page,'results');await searchField(page).focus();await page.keyboard.type('345678');await page.keyboard.press('Enter');await expect(searchState(page)).toHaveText(COPY.search.pinNoBoundary);await searchField(page).fill('123456');await page.keyboard.press('Enter');const boundary=page.getByRole('button',{name:'Show boundary',exact:true});await boundary.focus();await page.keyboard.press('Enter');await expect(title(page)).toHaveText('PIN codes');await expect(state(page)).toContainText('loaded');await page.getByLabel('Include corner contacts').focus();await page.keyboard.press('Space');await expect(page.getByLabel('Include corner contacts')).toBeChecked();await expect(state(page)).toContainText('loaded');
 // Inject a point-boundary ambiguity response, independently from the rendered
 // search and candidate controls. Native exact point classification is W01 proof.
 await context.route('**/at-point?**',route=>route.fulfill({headers:pinned(route),json:{state:'AMBIGUOUS_MATCH',supported_coverage:true,dataset_complete:true,ambiguous:true,release:{country_iso:'IN',release_id:'00000000-0000-4000-8000-000000000701',boundary_release_id:'00000000-0000-4000-8000-000000000702',sources:[]},matches:[{country_iso:'IN',postal_code:'123456',on_boundary:true},{country_iso:'IN',postal_code:'234567',on_boundary:true}]}}));await openLevel(page,'home');await lookup(page);await expect(lookupState(page)).toHaveText(COPY.postal.several);const candidate=page.getByRole('list',{name:'Postal boundary candidates'}).getByRole('button',{name:'Show boundary of PIN 234567'});await candidate.focus();await page.keyboard.press('Enter');await expect(sidebar(page).getByRole('heading',{name:'PIN 234567'})).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('canonical selection survives style recreation resize and retry',async({page})=>{
 await open(page);await search(page,'123456');await all(page);await chooseStyle(page,'Dark','pin-code');await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.',{timeout:25000});await expect(neighbors(page).getByRole('button')).toHaveCount(17);await expect.poll(async()=>(await colors(page)).edge).toBeGreaterThan(20);const v=page.viewportSize()!;await page.setViewportSize({width:v.height,height:v.width});await rebuildMap(page);await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.',{timeout:25000});await expect.poll(async()=>(await colors(page)).selected).toBeGreaterThan(20);await expect(neighbors(page).getByRole('button')).toHaveCount(17);
});

test('real point lookup preserves incomplete coverage for interior holes and outside points',async({page})=>{
 await open(page);await search(page,'123456');
 for(const [lon,lat,expected] of [['1','1',COPY.postal.incomplete],['2','2',COPY.postal.incomplete],['21','21','This point is outside supported postal coverage.']]){await point(page,lon,lat);await lookup(page);await expect(lookupState(page)).toHaveText(expected);}
});
