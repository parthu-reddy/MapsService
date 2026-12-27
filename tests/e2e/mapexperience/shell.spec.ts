import {test,expect,type Page,type Route,type TestInfo} from '@playwright/test';
import {PNG} from 'pngjs';
import axe from 'axe-core';
import fs from 'node:fs/promises';
import {COPY} from '../../../apps/web/src/shell/copy';
import {backButton,closeCard,expectHome,freeCentre,leaveSearch,openLevel,raise,rest,searchField,sheet,stopField,title} from '../shell';
// The shell's own promises: every panel has a level, one level closes at a time, focus follows, and nothing but the
// sheet scrolls. What the panels do is tested where it always was.
const url=process.env.MAPS_ASSET_CLIENT!;
const status=(p:Page)=>p.getByRole('status',{name:'Map status'});
const ready=(p:Page)=>expect(status(p)).toHaveText('Streets map ready.',{timeout:25000});
const measure=(p:Page)=>p.evaluate(()=>{const page=document.scrollingElement!;
 return {scroll:{scroll_width:page.scrollWidth,scroll_height:page.scrollHeight,inner_width:innerWidth,inner_height:innerHeight},glass:[...document.querySelectorAll('*')].filter(e=>e.checkVisibility({visibilityProperty:true})&&getComputedStyle(e).backdropFilter!=='none'&&(getComputedStyle(e).backdropFilter??'')!=='').map(e=>e.className||e.tagName)};});
/** The page is exactly the screen, and at most four parts of it are glass. */
async function calm(p:Page){
 const {scroll,glass}=await measure(p);
 expect(Math.max(scroll.scroll_width-scroll.inner_width,scroll.scroll_height-scroll.inner_height),'the page scrolls').toBeLessThanOrEqual(0);expect(glass.length,'glass surfaces: '+glass.join(' | ')).toBeLessThanOrEqual(4);expect(glass.length).toBeGreaterThan(0);
}
/** What the page as a whole shows: the package's dark tokens or its light ones. */
const ground=(p:Page)=>p.evaluate(()=>{const root=document.documentElement,style=getComputedStyle(root);return [root.classList.contains('dark'),style.getPropertyValue('--color-paper').trim(),style.colorScheme,document.querySelector('meta[name=theme-color]')?.getAttribute('content')===style.getPropertyValue('--color-paper-sunken').trim()?'bar':'another bar'].join(' ');});
const DARK='true #12161c dark bar',LIGHT='false #fffcf8 light bar';
/** The source name and the scale stand clear of each other, the sheet and the controls. */
async function uncrowded(p:Page){
 const boxes:{name:string;x:number;y:number;width:number;height:number}[]=[];
 for(const [name,found] of [['source',p.locator('.maplibregl-ctrl-attrib summary')],['scale',p.locator('.maplibregl-ctrl-scale')],['sheet',sheet(p)],['controls',p.getByRole('group',{name:'Map controls'})]] as const)if(await found.isVisible())boxes.push({name,...(await found.boundingBox())!});
 expect(boxes.map(b=>b.name)).toContain('source');
 const crossed=boxes.flatMap((a,i)=>boxes.slice(i+1).filter(b=>a.x<b.x+b.width&&b.x<a.x+a.width&&a.y<b.y+b.height&&b.y<a.y+a.height).map(b=>a.name+' on '+b.name));
 expect(crossed.filter(pair=>pair!=='sheet on controls')).toEqual([]);
}
/** Counts the map's WebGL contexts: a restyle makes none, a rebuild makes a second. */
async function countContexts(p:Page){
 await p.addInitScript(()=>{
  const made=new Set<HTMLCanvasElement>(),get=HTMLCanvasElement.prototype.getContext as (this:HTMLCanvasElement,...a:unknown[])=>unknown;
  Object.assign(window,{mapContexts:made});
  HTMLCanvasElement.prototype.getContext=function(this:HTMLCanvasElement,...a:unknown[]){const context=get.apply(this,a);if(a[0]==='webgl2'&&context)made.add(this);return context;} as typeof HTMLCanvasElement.prototype.getContext;
 });
 return ()=>p.evaluate(()=>(window as unknown as {mapContexts:Set<unknown>}).mapContexts.size);
}
/** As in the location specs: a pinned engine's synthetic fix can be dated ahead of the page clock. */
const currentFixes=(p:Page)=>p.addInitScript(()=>{const geo=navigator.geolocation,watch=geo.watchPosition.bind(geo),now=(ok:PositionCallback):PositionCallback=>fix=>ok({coords:fix.coords,timestamp:Date.now()} as GeolocationPosition);
 geo.watchPosition=(ok,err,options)=>watch(now(ok),err,options);});
/** How much of the selection's red is drawn on the part of the map that nothing covers. */
async function marked(p:Page){
 const card=await sheet(p).isVisible()?await sheet(p).boundingBox():null,size=p.viewportSize()!,wide=size.width>=768,x=wide&&card?card.x+card.width+8:0;
 const clip=wide?{x,y:0,width:size.width-x,height:size.height}:{x:0,y:84,width:size.width,height:(card?.y??size.height)-84};
 const {data}=PNG.sync.read(await p.screenshot({clip,scale:'css'}));let red=0;
 for(let i=0;i<data.length;i+=4)if(Math.abs(data[i]-220)<20&&Math.abs(data[i+1]-36)<20&&Math.abs(data[i+2]-72)<20)red++;
 return red;
}
/** Where a linked centre is drawn while only the map and the search bar are there: the middle of what they leave free. */
async function linkCentre(p:Page){await rest(p);const size=p.viewportSize()!;return {x:size.width/2,y:size.width>=768?size.height/2:(84+size.height)/2};}
/** A signed-in answer of the account service, which this fixture does not run. */
const signedIn=(p:Page)=>p.route('**/api/v1/{auth,maps-session}/session',r=>r.fulfill({json:{available:true,authenticated:true,mfa:false,authority:'fixture-authority',subject:'fixture-subject',csrf:'c'.repeat(43),expires_at:new Date(Date.now()+3600000).toISOString()}}));
type Entry={name:string;heading:string;holds:string};
const FROM_ANYWHERE:Entry[]=[
 {name:'Directions',heading:'Directions',holds:'.directions-panel'},
 {name:'Layers',heading:'Layers',holds:'[data-level=layers] [role=radiogroup]'},
 {name:'Account',heading:'Your account',holds:'[data-level=account] p >> nth=0'}];

test('every level opens, holds its panel, and closes with focus back where it was',async({page},info)=>{
 await page.goto(url);await ready(page);await expectHome(page);await calm(page);
 await page.screenshot({path:info.outputPath('home.png')});
 // The search field is the bar itself: it opens where it is, with no sheet, and Escape gives the map back.
 await searchField(page).focus();await expect(leaveSearch(page)).toBeVisible();await expect(page.getByRole('region',{name:'Location search'})).toBeVisible();await expect(sheet(page)).toHaveCount(0);
 await page.waitForTimeout(600);await calm(page);await page.screenshot({path:info.outputPath('search.png')});
 await page.keyboard.press('Escape');await expectHome(page);
 // Tab passes the field by, on to the buttons beside it; ArrowDown and letters open it. Safari needs Option to reach links and buttons.
 const tab=page.context().browser()!.browserType().name()==='webkit'?'Alt+Tab':'Tab';
 await page.locator('.brand-home').focus();await page.keyboard.press(tab);await expect(searchField(page)).toBeFocused();await expect(leaveSearch(page)).toHaveCount(0);
 await page.keyboard.press(tab);await expect(page.getByRole('button',{name:'Directions',exact:true})).toBeFocused();
 await page.keyboard.press('Shift+'+tab);await expect(searchField(page)).toBeFocused();await page.keyboard.press('ArrowDown');await expect(leaveSearch(page)).toBeVisible();await page.keyboard.press('Escape');await expectHome(page);
 await page.locator('.brand-home').focus();await page.keyboard.press(tab);await page.keyboard.type('cafe');await expect(leaveSearch(page)).toBeVisible();await expect(searchField(page)).toHaveValue('cafe');await searchField(page).fill('');await page.keyboard.press('Escape');await expectHome(page);
 for(const {name,heading,holds} of FROM_ANYWHERE){
  const opener=page.getByRole('button',{name,exact:true});await opener.focus();await page.keyboard.press('Enter');
  await expect(title(page)).toHaveText(heading);await expect(title(page)).toBeFocused();
  await expect(sheet(page).locator(holds)).toBeVisible();await expect(sheet(page).locator('[data-level]:visible')).toHaveCount(1);
  // The spring has come to rest.
  await page.waitForTimeout(600);await calm(page);await page.screenshot({path:info.outputPath(heading.toLowerCase().replaceAll(' ','-')+'.png')});
  await page.keyboard.press('Escape');await expectHome(page);await expect(opener).toBeFocused();
 }
});
test('the cross of the search bar, or Escape in it, closes the card to the map; a card the bar does not name has its own',async({page})=>{
 const clear=page.getByRole('button',{name:'Clear search',exact:true}),own=sheet(page).getByRole('button',{name:'Close',exact:true}),options=page.getByRole('option');
 // A phone's map makes room for its card and stays there, so each card is opened on a map just given its place.
 const open=async()=>{await page.goto('about:blank');await page.goto(url+'?lon=77.608&lat=12.975&z=15');await ready(page);const free=await linkCentre(page);await page.mouse.click(free.x,free.y);await expect(sheet(page).locator('[data-level=place]')).toBeVisible();await expect(clear).toBeVisible();await rest(page);};
 await open();await clear.click();await expectHome(page);await expect(options).toHaveCount(0);await expect(searchField(page)).toHaveValue('');
 // By the keyboard alone: Tab stops at the field without opening it, and the cross is next.
 await open();await clear.focus();await page.keyboard.press('Enter');await expectHome(page);
 await open();await clear.focus();await page.keyboard.press('Shift+Tab');await expect(searchField(page)).toBeFocused();await page.keyboard.press('Escape');await expectHome(page);await expect(searchField(page)).toHaveValue('');
 await page.locator('.map-canvas canvas').focus();await page.keyboard.press('p');await expect(title(page)).toHaveText("What's here");await expect(clear).toHaveCount(0);
 await expect(own).toBeVisible();await own.click();await expectHome(page);
});
test('Back, Escape on the map and the browser each close one level, and a reload keeps the place',async({page})=>{
 await page.goto(url);await ready(page);
 const open=async(name:string)=>page.getByRole('button',{name,exact:true}).click(),deep=async()=>{await open('Directions');await open('Layers');await open('Account');await expect(title(page)).toHaveText('Your account');};
 await deep();await backButton(page).click();await expect(title(page)).toHaveText('Layers');
 await page.locator('.map-canvas canvas').focus();await page.keyboard.press('Escape');await expect(title(page)).toHaveText('Directions');
 await page.goBack();await expectHome(page);
 await page.goForward();await expect(title(page)).toHaveText('Directions');
 await open('Layers');
 // The card opens again over the same place: the kept view is a bare map's, and every reload would move it by half a card.
 const view=page.getByLabel('Map view');await rest(page);const kept=await view.textContent();
 for(const reload of ['first','second']){await page.reload();await ready(page);await expect(title(page)).toHaveText('Layers');await expect(view,`After the ${reload} reload`).toHaveText(kept!);}
 await page.goBack();await expect(title(page)).toHaveText('Directions');await page.goBack();await expectHome(page);
 expect(page.url()).toBe(url);
 // The area studio is a dialog inside the sheet: Escape is the studio's there, and the level under it stays.
 // By keyboard: a tap gives a button no focus in Safari, so there would be nothing to give back.
 await signedIn(page);await openLevel(page,'account');await page.getByRole('button',{name:'Open Studio',exact:true}).press('Enter');await expect(title(page)).toHaveText('Studio');await expect(sheet(page).locator('[data-level]:visible')).toHaveCount(1);
 await open('Open area studio');const studio=page.getByRole('dialog',{name:'Area studio'});await expect(studio).toBeVisible();
 await page.keyboard.press('Escape');await expect(studio).toHaveCount(0);await expect(title(page)).toHaveText('Studio');
 await page.keyboard.press('Escape');await expect(title(page)).toHaveText('Your account');await expect(page.getByRole('button',{name:'Open Studio',exact:true})).toBeFocused();
});
/** The fixture has no search or postal service. A release document names both, and the test answers for them. */
async function releasedServices(p:Page){
 const base=new URL('api/v1/release/',url).pathname,release='a'.repeat(64),set=base+'v1/sets/'+release+'/',id='00000000-0000-4000-8000-000000000001',on={available:true,reason:'RELEASE_ACTIVE'};
 await p.route('**'+base+'bootstrap',r=>r.fulfill({json:{version:1,base,context:{contract:1,release,expires_at_utc:new Date(Date.now()+3600000).toISOString(),synthetic:true,services:Object.fromEntries(['graph','tiles','search','postal'].map(s=>[s,set+s+'/']))},
  route_capabilities:{production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:false,modes:[]},search_options:null,attribution:null,assets:null,features:{map:on,postal:on,routing:on,editing:on,search:on,terrain:on},suggest:{available:false,reason:'DATA_RELEASE_UNAVAILABLE'}}}));
 const headers={'X-Maps-Release':release,'X-Maps-Contract':'1'};
 const answers={
  address:{headers,json:{release:{release_id:id,index_release:'sha256:'+release,source_id:'fixture-source',source_sha256:release,prepared_sha256:release,coverage_release_id:id,source_effective_at:null,production_admitted:false},
   features:[{id:'osm:node:2',osm_type:'node',osm_id:'2',name:'Fixture cafe',label:{text:'Fixture cafe',language:null,basis:'name'},category:null,address:{'addr:street':'Fixture Road'},geometry:{type:'Point',coordinates:[77.608,12.975]},geometry_status:'available',supported_coverage:true}],
   next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}}},
  pin:{headers,json:{state:'MATCH',supported_coverage:true,dataset_complete:true,ambiguous:false,release:{country_iso:'IN',release_id:id,boundary_release_id:id,sources:[]},matches:[{country_iso:'IN',postal_code:'560001',on_boundary:false}]}}};
 // Every lookup is held until the test answers it.
 const held={address:[] as Route[],pin:[] as Route[]},cancelled:string[]=[];
 await p.route('**'+set+'search/reverse?**',r=>{held.address.push(r);});await p.route('**'+set+'postal/at-point?**',r=>{held.pin.push(r);});
 await p.route('**'+set+'search/features/osm:node:2?**',r=>r.fulfill(answers.address));
 // Watched in the page: WebKit's driver does not always report a request that is dropped while the test holds it.
 await p.exposeFunction('dropped',(name:string)=>{cancelled.push(name);});
 await p.addInitScript(set=>{const ask=window.fetch.bind(window);window.fetch=(input,init)=>{
  const url=input instanceof Request?input.url:String(input),signal=init?.signal??(input instanceof Request?input.signal:undefined);let open=true;
  if(url.includes(set))signal?.addEventListener('abort',()=>{if(open)void (window as unknown as {dropped:(name:string)=>void}).dropped(new URL(url,location.href).pathname.split('/').at(-1)!);});
  return ask(input,init).finally(()=>{open=false;});
 };},set);
 return {answers,held,cancelled,unavailable:{status:503,headers,json:{error:{code:'SEARCH_UNAVAILABLE'}}}};
}
test('a pin dropped by press, right-click or key shows what is here',async({page},info)=>{
 await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});
 const {answers,held,cancelled,unavailable}=await releasedServices(page),asked=()=>[held.address.length,held.pin.length];
 await page.goto(url+'?lon=77.608&lat=12.975&z=15');await ready(page);await page.waitForTimeout(600);
 const {x,y}=await linkCentre(page),wide=page.viewportSize()!.width>=768;
 const canvas=page.locator('.map-canvas canvas'),marker=page.locator('.maplibregl-marker.pin-marker'),panel=sheet(page).locator('[data-level=pin]');
 const finger={pointerId:7,pointerType:'touch',isPrimary:true,button:0,clientX:x,clientY:y};
 if(wide)await page.mouse.click(x,y,{button:'right'});
 else{
  // A finger held still, then Android's own long press of the same gesture.
  await canvas.dispatchEvent('pointerdown',finger);await expect(marker).toHaveCount(1);
  await canvas.dispatchEvent('contextmenu',{button:2,clientX:x,clientY:y});await canvas.dispatchEvent('pointerup',finger);
 }
 await expect(title(page)).toHaveText("What's here");await expect(marker).toHaveCount(1);
 if(!wide){
  // The camera has brought the pin out from under the sheet. The click some engines add on it is no tap on its road.
  await expect.poll(async()=>(await sheet(page).boundingBox())!.y-(await marker.boundingBox())!.y-(await marker.boundingBox())!.height).toBeGreaterThan(8);await ready(page);
  const pinned=(await marker.boundingBox())!;await canvas.dispatchEvent('click',{clientX:pinned.x+pinned.width/2,clientY:pinned.y+pinned.height/2});
  await expect(title(page)).toHaveText("What's here");
 }
 // Both are asked for before either has answered.
 await expect.poll(asked).toEqual([1,1]);await expect(panel.locator('.skeleton-rows')).toHaveCount(2);await panel.locator('.skeleton-rows').last().scrollIntoViewIfNeeded();await page.screenshot({path:info.outputPath('whats-here-loading.png')});
 const point=new URL(held.address[0].request().url()).searchParams;expect(Number(point.get('lon'))).toBeCloseTo(77.608,3);expect(Number(point.get('lat'))).toBeCloseTo(12.975,3);
 await held.address[0].fulfill(unavailable);await held.pin[0].fulfill(answers.pin);
 await expect(panel.getByRole('button',{name:'Show boundary of PIN 560001',exact:true})).toBeVisible();await expect(panel.getByRole('status',{name:'Address lookup status'})).toHaveText(COPY.search.unavailable);await panel.getByRole('button',{name:'Retry address lookup'}).evaluate(e=>e.scrollIntoView({block:'center'}));await calm(page);await page.screenshot({path:info.outputPath('whats-here-one-failed.png')});
 await panel.getByRole('button',{name:'Retry address lookup'}).click();await expect.poll(asked).toEqual([2,1]);await held.address[1].fulfill(answers.address);
 await expect(panel.getByRole('region',{name:'Address',exact:true})).toContainText('Fixture Road');await expect(panel).toContainText('address unverified');await page.screenshot({path:info.outputPath('whats-here-loaded.png')});
 await expect(panel.getByRole('region',{name:'Coordinates'})).toContainText(point.get('lat')+', '+point.get('lon'));
 // A found place opens as a search result, with its own point for directions, and Back returns to the pin.
 await panel.getByRole('button',{name:'Select osm:node:2',exact:true}).click();await expect(title(page)).toHaveText('Fixture cafe');
 await expect(sheet(page).locator('[data-level=place]').getByLabel('Selected search detail')).toContainText('Latitude, longitude: 12.975, 77.608');
 await expect.poll(()=>held.pin.length).toBe(2);await held.pin[1].fulfill(answers.pin);
 await page.keyboard.press('Escape');await expect(title(page)).toHaveText("What's here");await expect(marker).toHaveCount(1);
 // Explicit platform fault: the clipboard refuses.
 await page.evaluate(()=>{Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('refused'))}});});
 const coordinates=panel.getByRole('region',{name:'Coordinates'});await coordinates.getByRole('button',{name:'Copy latitude, longitude'}).click();await expect(coordinates.getByRole('status',{name:'Copy status'})).toHaveText(COPY.search.copyByHand);
 await panel.getByRole('button',{name:'Show boundary of PIN 560001',exact:true}).click();await expect(title(page)).toHaveText('PIN codes');await expect(sheet(page).locator('.pin-level')).toBeVisible();
 await page.keyboard.press('Escape');await expect(title(page)).toHaveText("What's here");
 await panel.getByRole('button',{name:'Directions to here'}).click();await expect(title(page)).toHaveText('Directions');await expect(stopField(page,2)).toHaveValue('Dropped pin');await expect(marker).toHaveCount(1);
 await page.keyboard.press('Escape');await expect(title(page)).toHaveText("What's here");await page.keyboard.press('Escape');await expectHome(page);await expect(marker).toHaveCount(0);
 // By key, at the centre of the free part; a newer pin cancels what the older one asked for.
 await canvas.focus();await page.keyboard.press('p');await expect(title(page)).toHaveText("What's here");await expect.poll(asked).toEqual([3,3]);
 await ready(page);await canvas.focus();await page.keyboard.press('p');await expect.poll(asked).toEqual([4,4]);await expect.poll(()=>cancelled.sort()).toEqual(['at-point','reverse']);await expect(marker).toHaveCount(1);
 // The pin outlives a change of style.
 await page.emulateMedia({colorScheme:'dark'});await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});await expect(marker).toHaveCount(1);
 // The pin keeps a rim that shows on the dark ground.
 await expect(marker.locator('> *')).toHaveCSS('border-top-color','rgb(255, 255, 255)');
 await page.reload();await expectHome(page);await expect(marker).toHaveCount(0);
});
test('a tapped place opens over the map, survives a pan and is dismissed by an empty tap',async({page},info)=>{
 await page.goto(url+'?lon=77.608&lat=12.975&z=15');await ready(page);
 // The link's centre is drawn in the middle of the part of the map that nothing covers.
 const canvas=page.locator('.map-canvas canvas'),free=await linkCentre(page),wide=page.viewportSize()!.width>=768;
 const place=sheet(page).locator('[data-level=place]');await page.mouse.click(free.x,free.y);await expect(place).toBeVisible();await expect(place).toContainText('osm:way:1');
 // A card closes to the map; it has no Back, for nothing lies under it. One cross closes it: a desktop's is the search bar's.
 const cross=sheet(page).getByRole('button',{name:'Close',exact:true});if(wide)await expect(cross).toHaveCount(0);else await expect(cross).toBeVisible();await expect(closeCard(page)).toHaveCount(1);await expect(backButton(page)).toHaveCount(0);
 await page.waitForTimeout(600);await calm(page);await expect.poll(()=>marked(page)).toBeGreaterThan(100);await page.screenshot({path:info.outputPath('place.png')});
 // What it is comes first; where that came from waits behind its disclosure.
 const card_=place.getByRole('region',{name:'Feature inspector'}),release_=card_.getByText('osm:way:1',{exact:true});
 await expect(card_.locator('dt').first()).toHaveText('Class');await expect(release_).toBeHidden();await raise(page);
 await card_.getByText('About this data',{exact:true}).click();await expect(release_).toBeVisible();await expect(card_.getByText('Details describe the selected display feature.')).toBeVisible();
 await card_.getByRole('button',{name:'Share',exact:true}).click();await expect(card_.getByLabel('Public view link',{exact:true})).toHaveValue(/[?&]tile=osm%3Away%3A1&/);
 await card_.getByRole('button',{name:'Directions to here',exact:true}).click();await expect(title(page)).toHaveText('Directions');
 await expect(stopField(page,2)).not.toHaveValue('');
 await page.keyboard.press('Escape');await expect(place).toBeVisible();
 const grip=page.getByRole('button',{name:'Collapse panel'});if(await grip.count())await grip.click();await page.waitForTimeout(600);
 const view=page.getByLabel('Map view'),before=await view.textContent();
 await canvas.focus();await page.keyboard.press('ArrowRight');await expect(view).not.toHaveText(before!);await ready(page);
 await expect(place).toContainText('osm:way:1');
 // Off the fixture's roads there is nothing to select. On a phone the sheet's present height decides where that is.
 await page.mouse.click(free.x,wide?free.y-110:(await sheet(page).boundingBox())!.y-60);await expectHome(page);await expect.poll(()=>marked(page)).toBe(0);
});
test('In this view reaches a feature, its card and a public link by keyboard alone',async({page},info)=>{
 await page.emulateMedia({reducedMotion:'reduce'});
 await page.goto(url+'?lon=77.608&lat=12.975&z=15');await ready(page);expect(await marked(page)).toBe(0);
 // The source is named briefly and never as OpenStreetMap for this fixture; the full required text opens by keyboard.
 const source=page.locator('.maplibregl-ctrl-attrib summary'),full=page.getByText('MapsService self-authored synthetic fixture; no actual India coverage');
 await expect(source).toHaveText('Map data');await expect(source).toHaveAccessibleName('Map data, full attribution');await expect(full).toBeHidden();await uncrowded(page);
 await source.focus();await page.keyboard.press('Enter');await expect(full).toBeVisible();await page.keyboard.press('Enter');await expect(full).toBeHidden();
 // A phone shows the scale only for a moment after a zoom.
 const scale=page.locator('.maplibregl-ctrl-scale'),phone=page.viewportSize()!.width<768;
 await expect(scale).toBeVisible({visible:!phone});
 await page.locator('.map-canvas canvas').focus();await page.keyboard.press('+');await expect(scale).toBeVisible();await uncrowded(page);await page.keyboard.press('-');
 if(phone)await expect(scale).toBeHidden();await ready(page);
 // With nothing selected the view itself can be shared, from the account level.
 await page.getByRole('button',{name:'Account',exact:true}).press('Enter');await sheet(page).getByRole('button',{name:'Share',exact:true}).press('Enter');const link=sheet(page).getByLabel('Public view link',{exact:true});await expect(link).toHaveValue(/[?&]lon=/);await expect(link).not.toHaveValue(/tile=/);
 // The camera's own arithmetic can leave 77.60799999999995.
 expect(Number(new URL(await link.inputValue()).searchParams.get('lon'))).toBeCloseTo(77.608,6);
 await page.keyboard.press('Escape');await expectHome(page);
 const canvas=page.locator('.map-canvas canvas');await canvas.focus();await page.keyboard.press('?');const help=page.getByRole('dialog',{name:'Keyboard shortcuts'});
 await help.getByRole('button',{name:'In this view',exact:true}).press('Enter');
 const item=help.getByRole('list',{name:'Visible public features'}).getByRole('button',{name:'Inspect osm:way:1',exact:true});await expect(item).toBeAttached();
 await item.press('Enter');await expect(help).toHaveCount(0);await expect(sheet(page).locator('[data-level=place]')).toContainText('osm:way:1');await expect(title(page)).toBeFocused();
 await expect(page.getByRole('status',{name:'Selection status'})).toHaveCount(1);await expect.poll(()=>marked(page)).toBeGreaterThan(100);
 // A road chosen from the list has no tapped spot, so there is nothing to send directions to.
 await expect(sheet(page).getByRole('button',{name:'Directions to here'})).toHaveCount(0);
 await page.waitForTimeout(600);await page.screenshot({path:info.outputPath('in-view.png')});
 await page.keyboard.press('Escape');await expectHome(page);await expect(canvas).toBeFocused();
});
test('the picture stays still when a sheet opens, and the centre moves into what is left of the map',async({page})=>{
 await page.goto(url+'?lon=77.6&lat=12.975&z=15');await ready(page);
 const wide=page.viewportSize()!.width>=768,view=page.getByLabel('Map view');await expect(view).toContainText('77.600000, 12.975000');
 await page.getByRole('button',{name:'Layers',exact:true}).click();await expect(title(page)).toHaveText('Layers');await ready(page);
 // Beside a card the middle of the free part is a point further east; over a rising sheet, further north.
 if(wide)await expect.poll(async()=>Number((await view.textContent())!.split(/[ ,]+/)[0])).toBeGreaterThan(77.603);
 else await expect.poll(async()=>Number((await view.textContent())!.split(/[ ,]+/)[1])).toBeGreaterThan(12.9755);
 await page.keyboard.press('Escape');await expectHome(page);
 await expect.poll(async()=>(await view.textContent())!.split(/[ ,]+/).slice(0,2).map(n=>Number(n).toFixed(5))).toEqual(['77.60000','12.97500']);
});
test('a style change keeps the map, the selection and the filters',async({page},info)=>{
 const contexts=await countContexts(page);
 await page.goto(url+'?lon=77.608&lat=12.975&z=15');await ready(page);
 const open=()=>page.getByRole('button',{name:'Layers',exact:true}).click(),motorway=page.getByLabel('motorway',{exact:true}),dark=page.getByRole('radio',{name:'Dark',exact:true});
 // The filter comes first: changing one drops the selection.
 await open();await page.getByText('Highway classes',{exact:true}).click();await motorway.uncheck();await page.keyboard.press('Escape');await expectHome(page);
 // The spring has come to rest.
 await page.waitForTimeout(600);await ready(page);
 const at=await linkCentre(page);await page.mouse.click(at.x,at.y);
 const place=sheet(page).locator('[data-level=place]');await expect(place).toBeVisible();await expect(place).toContainText('osm:way:1');expect(await contexts()).toBe(1);
 await open();await raise(page);await dark.click();
 await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});expect(await contexts()).toBe(1);await expect(motorway).not.toBeChecked();
 await page.keyboard.press('Escape');await expect(place).toBeVisible();await expect(place).toContainText('osm:way:1');await expect.poll(()=>marked(page)).toBeGreaterThan(100);
 await page.screenshot({path:info.outputPath('place-dark.png')});
 await page.keyboard.press('Escape');await expectHome(page);
 await page.locator('.map-canvas canvas').focus();await page.keyboard.press('?');const help=page.getByRole('dialog',{name:'Keyboard shortcuts'});
 await help.getByRole('button',{name:'In this view',exact:true}).click();await expect(help.getByRole('list',{name:'Visible public features'}).getByRole('button',{name:'Inspect osm:way:1',exact:true})).toBeVisible();
 await page.keyboard.press('Escape');await expect(help).toHaveCount(0);
 await open();await page.getByRole('radio',{name:'Light',exact:true}).click();await dark.click();
 await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});await expect(dark).toBeChecked();expect(await contexts()).toBe(1);
});
test('Auto follows the system on the living map, and a style in the link wins over Auto',async({page,context})=>{
 await context.grantPermissions(['geolocation']);await context.setGeolocation({longitude:77.6,latitude:12.975,accuracy:200});
 const contexts=await countContexts(page),styles:string[]=[];await currentFixes(page);
 page.on('request',request=>{const style=/\/styles\/(\w+)\.json$/.exec(request.url());if(style)styles.push(style[1]);});
 await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'});
 const darkReady=()=>expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
 const radio=(name:string)=>page.getByRole('radio',{name,exact:true}),layers=async()=>{await page.getByRole('button',{name:'Layers',exact:true}).click();await raise(page);};
 // What the page is when the first thing appears in it.
 await page.addInitScript(()=>new MutationObserver((_,watch)=>{if(document.getElementById('root')?.firstChild){watch.disconnect();Object.assign(window,{firstPaintDark:document.documentElement.classList.contains('dark')});}}).observe(document,{childList:true,subtree:true}));
 // The first map is built dark: no light style is asked for.
 await page.goto(url);await darkReady();expect(styles).toEqual(['dark']);
 expect(await page.evaluate(()=>(window as unknown as {firstPaintDark:boolean}).firstPaintDark)).toBe(true);expect(await ground(page)).toBe(DARK);
 const locate=page.getByRole('group',{name:'Map controls'}).getByRole('button',{name:'Locate me',exact:true}),dot=page.locator('.maplibregl-marker.location-dot');
 await locate.click();await expect(dot).toHaveCount(1);await darkReady();await locate.click();await expect(locate).toHaveAttribute('aria-pressed','true');
 await page.emulateMedia({colorScheme:'light'});await ready(page);expect(await ground(page)).toBe(LIGHT);
 expect(await contexts()).toBe(1);await expect(dot).toHaveCount(1);await expect(locate).toHaveAttribute('aria-pressed','true');
 await page.goto(url+'?style=dark');await darkReady();await layers();await expect(radio('Dark')).toBeChecked();expect(await ground(page)).toBe(DARK);
});
test('a chosen style survives a reload, and a recalled view is no choice',async({page},info)=>{
 await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});
 const darkReady=()=>expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
 const radio=(name:string)=>page.getByRole('radio',{name,exact:true}),layers=async()=>{await page.getByRole('button',{name:'Layers',exact:true}).click();await raise(page);};
 await page.goto(url);await ready(page);
 // The view this tab recalls names the light style it showed. Nobody chose that, so Auto stays.
 await expect.poll(()=>page.evaluate(()=>Object.values(sessionStorage).join())).toContain('style=streets');
 await page.reload();await ready(page);await layers();await expect(radio('Auto')).toBeChecked();
 for(const select of await sheet(page).locator('[data-level=layers] select').all())expect((await select.boundingBox())!.height).toBeGreaterThanOrEqual(44);
 await radio('Dark').click();await darkReady();await page.waitForTimeout(600);await calm(page);await page.screenshot({path:info.outputPath('layers-dark.png')});
 await page.reload();await darkReady();await expect(radio('Dark')).toBeChecked();
});
test('the controls and the keyboard do the same things',async({page,context},info)=>{
 await context.grantPermissions(['geolocation']);const at=(longitude:number)=>context.setGeolocation({longitude,latitude:12.975,accuracy:200});
 await at(77.6);
 await currentFixes(page);
 // Camera moves and springs jump, which keeps this long walk inside its time.
 await page.emulateMedia({reducedMotion:'reduce'});
 await page.goto(url+'?lon=77.6&lat=12.975&z=15');await ready(page);
 const controls=page.getByRole('group',{name:'Map controls'}),button=(name:string)=>controls.getByRole('button',{name,exact:true}),canvas=page.locator('.map-canvas canvas'),view=page.getByLabel('Map view');
 const home=async()=>{await page.keyboard.press('Escape');await expectHome(page);};
 const share=sheet(page).getByRole('button',{name:'Share',exact:true}),account=()=>page.getByRole('button',{name:'Account',exact:true}).click();
 await button('Layers').click();await expect(title(page)).toHaveText('Layers');await home();
 await canvas.focus();await page.keyboard.press('l');await expect(title(page)).toHaveText('Layers');await home();
 // The key puts the caret in the search field, where letters are typed and ask for nothing.
 const field=searchField(page);await canvas.focus();await page.keyboard.press('/');await expect(field).toBeFocused();await expect(leaveSearch(page)).toBeVisible();
 await field.fill('');await field.press('l');await expect(field).toHaveValue('l');await expect(sheet(page)).toHaveCount(0);await field.fill('');await leaveSearch(page).click();await expectHome(page);
 // The dialog closes alone, and the level under it stays.
 await button('Layers').click();await canvas.focus();await page.keyboard.press('?');const help=page.getByRole('dialog',{name:'Keyboard shortcuts'});await expect(help).toBeVisible();
 await page.screenshot({path:info.outputPath('help.png'),animations:'disabled'});
 const single=help.getByRole('switch',{name:'Single-key shortcuts'});await single.click();await expect(single).toHaveAttribute('aria-checked','false');
 await page.keyboard.press('Escape');await expect(help).toHaveCount(0);await expect(title(page)).toHaveText('Layers');await expect(canvas).toBeFocused();
 await home();
 // Switched off, the letter does nothing.
 await canvas.focus();await page.keyboard.press('l');await expectHome(page);
 await button('Layers').click();await raise(page);await sheet(page).getByRole('button',{name:'Keyboard shortcuts',exact:true}).click();await single.click();await expect(single).toHaveAttribute('aria-checked','true');await page.keyboard.press('Escape');await expect(help).toHaveCount(0);await home();
 await expect(button('Reset north')).toHaveCount(0);await canvas.focus();await page.keyboard.press('Shift+ArrowRight');await expect(view).not.toContainText('bearing 0.0');
 await button('Reset north').click();await expect(view).toContainText('bearing 0.0');await expect(button('Reset north')).toHaveCount(0);
 const tilt=page.getByRole('switch',{name:'Tilted view',exact:true});await button('Layers').click();await raise(page);await tilt.click();await expect(tilt).toHaveAttribute('aria-checked','true');await tilt.click();await expect(tilt).toHaveAttribute('aria-checked','false');await home();
 await ready(page);await button('Locate me').click();const dot=page.locator('.maplibregl-marker.location-dot');await expect(dot).toHaveCount(1);await expect(page.getByRole('status',{name:'Location status'})).toContainText('Location shown');
 await expect(button('Locate me')).toHaveAttribute('aria-pressed','false');await ready(page);await calm(page);
 const paused=sheet(page).getByText('Share is paused in this tab because your location was used. Open the map in a new tab to share.');
 await account();await expect(share).toBeDisabled();await expect(paused).toBeVisible();await page.screenshot({path:info.outputPath('located.png')});await page.keyboard.press('Escape');await expect(sheet(page)).toHaveCount(0);
 // The circle is a length on the ground, so one zoom level doubles it; only full motion pulses.
 const across=async()=>(await dot.locator('i').boundingBox())!.width,before=await across();expect(before).toBeGreaterThan(30);
 await canvas.focus();await page.keyboard.press('+');await expect.poll(async()=>(await across())/before).toBeCloseTo(2,1);await ready(page);
 const pulse=()=>dot.evaluate(e=>getComputedStyle(e,'::after').animationName);expect(await pulse()).toBe('none');await page.emulateMedia({reducedMotion:'no-preference'});expect(await pulse()).toBe('location-pulse');await page.emulateMedia({reducedMotion:'reduce'});
 // Following goes where the device goes, until the visitor drags the map away.
 await button('Locate me').click();await expect(button('Locate me')).toHaveAttribute('aria-pressed','true');await at(77.601);await expect(view).toContainText('77.601000, 12.975000');
 const {x,y}=await freeCentre(page);
 await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x,y+90,{steps:6});await page.mouse.up();await expect(button('Locate me')).toHaveAttribute('aria-pressed','false');await expect(dot).toHaveCount(1);
 await canvas.focus();await page.keyboard.press('Escape');await expect(dot).toHaveCount(0);await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location.cleared);await expect(button('Locate me')).not.toHaveAttribute('aria-pressed');
 // Clearing does not bring sharing back in this tab, as the reason says; a new tab does share.
 await account();await expect(share).toBeDisabled();await expect(paused).toBeVisible();await home();
 const other=await context.newPage();await other.goto(url);await ready(other);await openLevel(other,'account');await sheet(other).getByRole('button',{name:'Share',exact:true}).press('Enter');await expect(sheet(other).getByLabel('Public view link',{exact:true})).toHaveValue(/[?&]lon=/);await other.close();
 // A refused request is seen, as the fourth glass surface at most, until it is dismissed.
 // Explicit platform fault, as in the location specs: an engine keeps its grant once given.
 await page.evaluate(()=>{navigator.geolocation.watchPosition=(_ok,err)=>{err?.({code:1} as GeolocationPositionError);return 0;};});await button('Locate me').click();const dismiss=page.getByRole('button',{name:'Dismiss',exact:true});await expect(dismiss).toBeVisible();await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location.denied);
 await calm(page);await page.screenshot({path:info.outputPath('denied.png')});await dismiss.click();await expect(dismiss).toHaveCount(0);await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location.denied);
});

/** One state of the shell as the phase 4 gate reads it, with its picture. */
async function capture(p:Page,info:TestInfo,state:string,theme:'light'|'dark'){
 // The spring and the colours have come to rest.
 await p.waitForTimeout(600);await calm(p);await uncrowded(p);
 await p.screenshot({path:info.outputPath(`phase4-${state}-${theme}.png`)});
 await p.evaluate(axe.source);
 const violations=await p.evaluate(async()=>(await (window as unknown as {axe:typeof axe}).axe.run(document,{resultTypes:['violations']})).violations.map(v=>({rule:v.id,impact:v.impact,targets:v.nodes.slice(0,3).map(n=>n.target.join(' '))})));
 expect.soft(violations.filter(v=>v.impact==='serious'||v.impact==='critical'),state+' '+theme).toEqual([]);
 return {state,theme,...await measure(p),axe:{version:axe.version,violations}};
}
for(const theme of ['light','dark'] as const)test('the four states are recorded for the phase 4 gate in '+theme,async({page},info)=>{
 await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});
 const contexts=await countContexts(page),{answers,held}=await releasedServices(page),states=[];
 await page.goto(url+'?lon=77.608&lat=12.975&z=15');await ready(page);
 const layers=async()=>{await page.getByRole('button',{name:'Layers',exact:true}).click();await expect(title(page)).toHaveText('Layers');},home=async()=>{await page.keyboard.press('Escape');await expectHome(page);};
 let switched:{contexts_before:number;contexts_after:number}|undefined;
 if(theme==='dark'){
  // The dark states are reached by a switch on the living map.
  const before=await contexts();await layers();await raise(page);await page.getByRole('radio',{name:'Dark',exact:true}).click();await expect(status(page)).toHaveText('Dark map ready.',{timeout:25000});
  switched={contexts_before:before,contexts_after:await contexts()};await home();
 }
 expect(await ground(page)).toBe(theme==='dark'?DARK:LIGHT);
 states.push(await capture(page,info,'home',theme));
 const {x,y}=await linkCentre(page);
 await page.mouse.click(x,y);await expect(sheet(page).locator('[data-level=place]')).toBeVisible();states.push(await capture(page,info,'place',theme));await home();
 await page.locator('.map-canvas canvas').focus();await page.keyboard.press('p');await expect(title(page)).toHaveText("What's here");
 await expect.poll(()=>[held.address.length,held.pin.length]).toEqual([1,1]);await held.address[0].fulfill(answers.address);await held.pin[0].fulfill(answers.pin);
 await expect(page.getByRole('button',{name:'Show boundary of PIN 560001',exact:true})).toBeVisible();states.push(await capture(page,info,'pin',theme));await home();
 await layers();states.push(await capture(page,info,'layers',theme));
 await fs.writeFile(info.outputPath('phase4-evidence.json'),JSON.stringify({format:'maps-phase4-evidence-v1',project:info.project.name,states,...(switched?{theme_switch:switched}:{})},null,1));
});
