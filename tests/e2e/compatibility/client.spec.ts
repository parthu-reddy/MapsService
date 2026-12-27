import {test as base,expect,type Page,type Locator} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
import {mapPoint,projection} from '../areas/drawing';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {backButton,chooseStyle,expectHome,freeCentre,leaveSearch,openHelp,openLevel,openPIN,opener,searchField,searchFor,sheet,stopField,title,type Level,typeStop,contextLoss,rebuildMap} from '../shell';
const url=process.env.MAPS_ASSET_CLIENT!,origin=process.env.MAPS_ASSET_ORIGIN!;
const paths=JSON.parse(await fs.readFile(new URL('../../fixtures/savedroutes/native-directions.json',import.meta.url),'utf8'));
const recorded=paths.find((p:any)=>p.status===200&&p.request.profile==='car'&&p.request.locations.length===2);
const test=base.extend<{audit:void}>({audit:[async({page,context,browser},use,info)=>{
 const errors:string[]=[],network:any[]=[],console:any[]=[];
 await context.route('**/*',async r=>{if(![new URL(url).origin,origin].includes(new URL(r.request().url()).origin)){errors.push('External request '+r.request().url());await r.abort();}else await r.continue();});
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>console.push({type:m.type(),text:m.text()}));page.on('response',r=>network.push({url:r.url(),status:r.status()}));page.on('requestfailed',r=>network.push({url:r.url(),failure:r.failure()}));
 await use();await fs.mkdir(info.outputDir,{recursive:true});await fs.writeFile(info.outputPath('diagnostics.json'),JSON.stringify({browser:browser.version(),errors,network,console},null,2));if(!page.isClosed())await page.screenshot({path:info.outputPath('final.png'),fullPage:false,animations:'disabled',scale:'css'});expect(errors).toEqual([]);
 },{auto:true}]});
const status=(p:Page)=>p.getByRole('status',{name:'Map status'});
async function open(p:Page,query=''){await p.goto(url+query);await expect(status(p)).toHaveText('Streets map ready.',{timeout:25000});}
// Sequential focus starts where focus was last, and an engine need not wrap from the last tab stop back to the first:
// when a press moves nothing, the walk reverses instead of repeating a stuck element until the budget ends.
async function tabTo(p:Page,target:Locator){await expect(target).toBeVisible();await expect(target).toBeEnabled();let reverse=await target.evaluate(e=>!!document.activeElement&&!!(e.compareDocumentPosition(document.activeElement)&Node.DOCUMENT_POSITION_FOLLOWING));const where=()=>p.evaluate(()=>[...document.querySelectorAll('*')].indexOf(document.activeElement!));const visited:string[]=[];let previous=-2;for(let i=0;i<400;i++){if(await target.evaluate(e=>e===document.activeElement))return;const at=await where();if(at===previous&&at>=0)reverse=!reverse;previous=at;visited.push(await p.evaluate(()=>document.activeElement?.outerHTML.slice(0,200)??'none'));await p.keyboard.press((p.context().browser()?.browserType().name()==='webkit'?'Alt+':'')+(reverse?'Shift+':'')+'Tab');}throw Error('Unreachable by keyboard: '+await target.evaluate(e=>e.outerHTML.slice(0,200))+'; '+JSON.stringify(visited));}
async function activate(p:Page,target:Locator){await tabTo(p,target);await p.keyboard.press('Enter');}
async function type(p:Page,target:Locator,value:string){await tabTo(p,target);await p.keyboard.press('ControlOrMeta+A');await p.keyboard.insertText(value);}
const button=(p:Page,name:string)=>p.getByRole('button',{name,exact:true});
const area={format:'maps-area-v1',crs:'EPSG:4326',document:{name:'Keyboard area',attributes:{exact:'0.12345678901234567890',feedback:'text, not colour'},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}};
/** A level, by pointer or by keyboard alone. The search field opens where it is when it takes the focus; Studio is opened
 * from the account level, and that from the map alone, which a card's Close or Back leads to. */
async function reach(p:Page,level:Exclude<Level,'home'|'pin-code'>,keyboard:boolean){
 if(!keyboard)return openLevel(p,level);
 if(level==='search')return tabTo(p,searchField(p));
 // A card comes back once the search over it is left, and the PIN level closes to the search it was opened from.
 const leave=async()=>{if(await leaveSearch(p).isVisible())await activate(p,leaveSearch(p));};
 await leave();
 if(level==='studio'){
  while(await title(p).isVisible()){const before=(await title(p).textContent())!,close=sheet(p).getByRole('button',{name:'Close',exact:true});await activate(p,await close.isVisible()?close:backButton(p));await expect(title(p).filter({hasText:before})).toHaveCount(0);await leave();}
  await expectHome(p);await activate(p,opener(p,'account'));await expect(title(p)).toHaveText('Your account');
 }
 await activate(p,opener(p,level));
}
/** Every level a visitor can open from a control: the old page showed all of their panels at once. */
const LEVELS=['search','directions','layers','pin-code','studio','account'] as const;
/** The PIN level shows by a search for its code and the search by one for a name; the others by their own control. */
async function show(p:Page,level:typeof LEVELS[number]){
 if(level==='pin-code')return openPIN(p,'123456');
 if(level!=='search')return openLevel(p,level);
 await searchFor(p,'Twin Stop');await expect(button(p,'Select osm:node:9102')).toBeVisible();
}
/** A level's own content: in the sheet, or for the search in its bar. The map controls, the search bar and the sheet's header
 * are on screen at many levels, so only what is found in here shows that the level itself was looked at. */
const content=(p:Page,level:typeof LEVELS[number])=>level==='search'?p.getByRole('navigation',{name:'Search and account'}):sheet(p).locator(`[data-level="${level}"]`);
async function importArea(p:Page,keyboard=false){
 await reach(p,'studio',keyboard);
 const dialog=p.getByRole('dialog',{name:'Area studio'});if(keyboard){await activate(p,button(p,'Open area studio'));await activate(p,dialog.locator('summary').filter({hasText:/^Import area$/}));await type(p,dialog.getByLabel('Area import JSON',{exact:true}),JSON.stringify(area));await activate(p,dialog.getByRole('button',{name:'Preview import',exact:true}));await activate(p,dialog.getByRole('button',{name:'Use imported draft',exact:true}));}
 else{await button(p,'Open area studio').click();await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify(area));await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();}return dialog;
}
// Directions are addressed through the attached release set (.../sets/<release>/graph/directions); the answer must carry its pin.
const directionsURL=/\/(api\/v1\/routes|graph)\/directions$/;
const fulfillRecorded=(r:any)=>{const set=/\/sets\/([a-f0-9]{64})\//.exec(r.request().url());return r.fulfill({status:200,json:recorded.body,headers:set?{'X-Maps-Release':set[1],'X-Maps-Contract':'1'}:{}});};
async function routeReplay(p:Page){await p.route(directionsURL,async r=>{expect(r.request().postDataJSON()).toEqual({...recorded.request,exclude_ferries:false});await fulfillRecorded(r);});}
/** Directions calculate by themselves once every stop is set. */
async function stops(p:Page,keyboard=false){
 await reach(p,'directions',keyboard);await expect(p.getByRole('status',{name:LABEL.directionsStatus,exact:true})).toHaveText(LABEL.chooseAStartAnd);
 for(const [i,{lon,lat}] of recorded.request.locations.entries()){if(keyboard){await type(p,stopField(p,i+1),`lonlat:${lon},${lat}`);await p.keyboard.press('Enter');}else await typeStop(p,i+1,lon,lat);}
}
async function route(p:Page,keyboard=false){await routeReplay(p);await stops(p,keyboard);await expect(p.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');}
/** `outline` is an area's own teal line, also where a saved copy is painted over the draft; no fixture feature has such a colour. */
async function areaPixels(p:Page){const png=PNG.sync.read(await p.locator('.area-map canvas').screenshot({animations:'disabled',scale:'css'}));let canonical=0,editor=0,dark=0,outline=0;for(let i=0;i<png.data.length;i+=4){const [r,g,b]=png.data.subarray(i,i+3);if(Math.abs(r-26)<=2&&Math.abs(g-128)<=2&&Math.abs(b-121)<=2)canonical++;if(Math.abs(r-63)<=2&&Math.abs(g-151)<=2&&Math.abs(b-224)<=2)editor++;if(r<40&&g<60&&b<70)dark++;if(g-r>40&&b-r>30&&g<140)outline++;}return {canonical,editor,dark,outline};}

test('keyboard public selection PIN route validation save export and deterministic modal focus',async({page})=>{
 await open(page);await activate(page,page.getByRole('link',{name:'Skip to map',exact:true}));await expect(page.getByRole('region',{name:'Public map',exact:true})).toBeFocused();await tabTo(page,page.getByLabel('Interactive public map',{exact:true}));const before=await page.getByLabel('Map view').textContent();await page.keyboard.press('ArrowRight');await expect(page.getByLabel('Map view')).not.toHaveText(before!);
 await page.keyboard.press('?');const help=page.getByRole('dialog',{name:'Keyboard shortcuts'});await activate(page,help.getByRole('button',{name:'In this view',exact:true}));await activate(page,help.getByRole('list',{name:'Visible public features'}).getByRole('button').first());await expect(help).toHaveCount(0);await expect(page.getByRole('status',{name:'Selection status'})).toContainText('Display attributes');
 const inspector=page.getByRole('region',{name:'Feature inspector'});await activate(page,inspector.locator('summary').filter({hasText:/^About this data$/}));await expect(inspector).toContainText(/(node|way|relation):\d+/);await expect(inspector.getByText('Details describe the selected display feature.')).toBeVisible();
 await reach(page,'search',true);await type(page,searchField(page),'123456');await page.keyboard.press('Enter');await activate(page,button(page,'Show boundary'));await expect(page.getByRole('status',{name:'Postal status'})).toContainText('loaded');
 await route(page,true);const dialog=await importArea(page,true);await type(page,dialog.getByLabel('Area longitude',{exact:true}),'181');await activate(page,dialog.getByRole('button',{name:'Apply area coordinate',exact:true}));await expect(dialog.getByRole('status',{name:'Area status'})).toContainText('refused');await type(page,dialog.getByLabel('Area longitude',{exact:true}),'77.6');await activate(page,dialog.getByRole('button',{name:'Apply area coordinate',exact:true}));await activate(page,dialog.getByRole('button',{name:'Save area',exact:true}));await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision');await activate(page,dialog.getByRole('button',{name:'Export canonical area',exact:true}));expect(JSON.parse(await dialog.getByLabel('Canonical export JSON',{exact:true}).inputValue())).toEqual(area);
 const download=page.waitForEvent('download');await activate(page,dialog.getByRole('button',{name:'Download area JSON',exact:true}));expect((await download).suggestedFilename()).toBe('area.json');await activate(page,dialog.getByRole('button',{name:'Close area studio',exact:true}));await expect(button(page,'Open area studio')).toBeFocused();
});

test.describe('high DPR touch and layout',()=>{
test.use({deviceScaleFactor:2,hasTouch:true});
test('high DPR viewport orientation resize and style preserve selection and unsaved draft',async({page,context,browserName},info)=>{
 await open(page);await route(page);const routeSummary=await page.getByLabel('Selected route summary',{exact:true}).textContent();
 const gestures:any[]=[];
 if(browserName==='chromium'){
  const cdp=await context.newCDPSession(page),canvas=page.locator('.map-canvas canvas');await canvas.scrollIntoViewIfNeeded();const {x,y}=await freeCentre(page);
  const before=await page.getByLabel('Map view').textContent(),scroll=await page.evaluate(()=>scrollY);
  await cdp.send('Input.synthesizeScrollGesture',{x,y,xDistance:60,yDistance:0,gestureSourceType:'touch'});await expect(page.getByLabel('Map view')).not.toHaveText(before!);
  const panned=await page.getByLabel('Map view').textContent();await cdp.send('Input.synthesizePinchGesture',{x,y,scaleFactor:1.4,gestureSourceType:'touch'});await expect(page.getByLabel('Map view')).not.toHaveText(panned!);
  expect(await page.evaluate(()=>scrollY)).toBe(scroll);expect(await page.evaluate(()=>visualViewport!.scale)).toBe(1);await expect(page.getByLabel('Selected route summary',{exact:true})).toHaveText(routeSummary!);
  gestures.push({kind:'native_touch_pan_and_pinch',before,after:await page.getByLabel('Map view').textContent(),page_scroll:scroll,page_scale:1});await cdp.detach();
 }else{
  // The active plan accepts browser touch emulation. Playwright's documented
  // legacy TouchEvent input path exercises WebKit's real MapLibre handlers;
  // it never writes map/application state or changes an isTrusted guard.
  // OS-native iPhone page gestures remain in the separate physical checklist.
  const canvas=page.locator('.map-canvas canvas');await canvas.scrollIntoViewIfNeeded();const {x,y}=await freeCentre(page),scroll=await page.evaluate(()=>scrollY);
  const before=await page.getByLabel('Map view').textContent();
  const points=(offsets:number[])=>offsets.map((dx,identifier)=>({identifier,clientX:x+dx,clientY:y,pageX:x+dx,pageY:y+scroll,screenX:x+dx,screenY:y}));
  const send=async(kind:string,offsets:number[])=>{const touches=points(offsets);await canvas.dispatchEvent(kind,{touches,changedTouches:touches,targetTouches:touches,bubbles:true,cancelable:true});await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>resolve())));};
  await send('touchstart',[0]);for(let i=1;i<=8;i++)await send('touchmove',[i*8]);await send('touchend',[]);await expect(page.getByLabel('Map view')).not.toHaveText(before!);
  const panned=await page.getByLabel('Map view').textContent();await send('touchstart',[-20,20]);for(let i=1;i<=8;i++)await send('touchmove',[-20-i*5,20+i*5]);await send('touchend',[]);await expect(page.getByLabel('Map view')).not.toHaveText(panned!);
  expect(await page.evaluate(()=>scrollY)).toBe(scroll);expect(await page.evaluate(()=>visualViewport!.scale)).toBe(1);await expect(page.getByLabel('Selected route summary',{exact:true})).toHaveText(routeSummary!);
  gestures.push({kind:'documented_legacy_touch_input_emulation',before,after:await page.getByLabel('Map view').textContent(),steps_per_gesture:8,unique_finger_identifiers:[0,1],page_scroll:scroll,page_scale:1,is_trusted:false,application_state_injection:false,guide:'https://playwright.dev/docs/touch-events',scope:'WebKit application touch-handler emulation; physical OS gestures remain separate.'});
 }
 const dialog=await importArea(page);await dialog.getByLabel('Area name',{exact:true}).fill('Unsaved rotated draft');let draft=await dialog.getByLabel('Area draft',{exact:true}).textContent();
 const samples:any[]=[];for(const size of [{width:844,height:390},{width:390,height:844},{width:1440,height:1000}]){await page.setViewportSize(size);await expect.poll(async()=>{const sample=await dialog.locator('canvas').evaluate((c:HTMLCanvasElement)=>{const box=c.getBoundingClientRect(),container=c.closest('.area-map')!.getBoundingClientRect();return {container:[container.width,container.height],view:[Math.round(innerWidth),Math.round(innerHeight)],backing:[c.width,c.height],box:[box.x,box.y,box.width,box.height],dpr:devicePixelRatio};});samples.push({requested:size,...sample});await fs.writeFile(info.outputPath('viewport-samples.json'),JSON.stringify(samples,null,2));return sample.view[0]===size.width&&sample.view[1]===size.height&&Math.abs(sample.box[2]-sample.container[0])<1&&Math.abs(sample.box[3]-sample.container[1])<1&&Math.abs(sample.container[0]*sample.dpr-sample.backing[0])<3&&Math.abs(sample.container[1]*sample.dpr-sample.backing[1])<3;}).toBe(true);await expect(dialog.getByLabel('Area name',{exact:true})).toHaveValue('Unsaved rotated draft');await expect(dialog.getByLabel('Area draft',{exact:true})).toHaveText(draft!);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
 // Independent CSS-pixel Mercator oracle after all resizes, with DPR=2. The
 // renderer's projection is not used to manufacture expected coordinates.
 await dialog.getByRole('button',{name:'Draw new part',exact:true}).click();const shell=[[100,-110],[200,-110],[200,-10],[100,-10],[100,-110]];
 for(const point of shell)await mapPoint(page,point,true);
 await expect(dialog.getByRole('status',{name:'Area status'})).toContainText('Drawing added');
 const drawn=JSON.parse((await dialog.getByLabel('Area draft',{exact:true}).textContent())!);await fs.writeFile(info.outputPath('drawn-dpr-diagnosis.json'),JSON.stringify({drawn,expected:shell.slice(0,-1).map(projection),samples},null,2));expect(drawn.parts).toHaveLength(2);expect(drawn.feature.geometry.coordinates[0]).toEqual(area.document.geometry.coordinates);
 for(const expected of shell.slice(0,-1).map(projection))expect(drawn.feature.geometry.coordinates[1][0].some((actual:number[])=>Math.abs(actual[0]-expected[0])<.00005&&Math.abs(actual[1]-expected[1])<.00005)).toBe(true);
 await dialog.getByLabel('Area ring',{exact:true}).selectOption({label:'Part 2 · outer 0'});await dialog.getByLabel('Area longitude',{exact:true}).fill('77.6072');await dialog.getByLabel('Area latitude',{exact:true}).fill('12.9788');await dialog.getByRole('button',{name:'Apply area coordinate',exact:true}).click();
 const edited=JSON.parse((await dialog.getByLabel('Area draft',{exact:true}).textContent())!);expect(edited.feature.geometry.coordinates[1][0][0]).toEqual([77.6072,12.9788]);expect(edited.feature.geometry.coordinates[1][0].at(-1)).toEqual([77.6072,12.9788]);expect(edited.feature.geometry.coordinates[0]).toEqual(area.document.geometry.coordinates);draft=await dialog.getByLabel('Area draft',{exact:true}).textContent();
 await expect.poll(async()=>(await areaPixels(page)).canonical,{timeout:15000}).toBeGreaterThan(20);await dialog.getByRole('button',{name:'Switch area style',exact:true}).click();await expect(dialog.getByLabel('Area draft',{exact:true})).toHaveText(draft!);await expect.poll(async()=>{const pixels=await areaPixels(page);return pixels.canonical>20&&pixels.dark>10000;},{timeout:15000}).toBe(true);await page.screenshot({path:info.outputPath('resized-draft.png'),fullPage:true,scale:'css',animations:'disabled'});await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();await expect.poll(()=>page.locator('.map-canvas canvas').evaluate(c=>Math.abs(c.getBoundingClientRect().width*devicePixelRatio-(c as HTMLCanvasElement).width))).toBeLessThan(3);await expect(page.getByLabel('Selected route summary',{exact:true})).toHaveText(routeSummary!);
 await fs.writeFile(info.outputPath('touch-dpr-oracles.json'),JSON.stringify({gestures,samples,route_preserved:true,drawn,edited,expected_dpr:2,native_multitouch_complete:browserName==='chromium',browser_touch_emulation_complete:true,scope:'Owned browser emulation, actual controls and independent geometry; Chromium native protocol gestures and explicitly labelled WebKit legacy TouchEvent input. No application state injection, physical-device or Java claim.'},null,2));
});
});

for(const fault of ['stale','future','inaccurate','invalid'])test('location '+fault+' fix is rejected with manual continuation',async({page})=>{
 await page.addInitScript(f=>{navigator.geolocation.watchPosition=ok=>{ok({coords:{longitude:f==='invalid'?NaN:77.60123,latitude:12.97654,accuracy:f==='inaccurate'?1001:15},timestamp:Date.now()+(f==='future'?6000:f==='stale'?-31000:0)} as GeolocationPosition);return 0;};},fault);
 await open(page);await button(page,'Locate me').click();await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location[fault==='inaccurate'?'rough':fault==='invalid'?'unavailable':fault==='future'?'clock':'old'],{timeout:15000});await expect(button(page,'Try again')).toBeVisible();await expect(page.locator('.maplibregl-marker')).toHaveCount(0);const view=page.getByLabel('Map view'),before=await view.textContent();await page.locator('.map-canvas canvas').focus();await page.keyboard.press('ArrowRight');await expect(view).not.toHaveText(before!);
});

test('location clear fences a delayed fix and exposes uncertainty on an accepted one',async({page,context})=>{
 await context.grantPermissions(['geolocation']);await page.addInitScript(()=>{navigator.geolocation.watchPosition=ok=>{(window as any).deliverFix=()=>ok({coords:{longitude:77.60123,latitude:12.97654,accuracy:25},timestamp:Date.now()-2000} as GeolocationPosition);return 0;};});
 await open(page);await button(page,'Locate me').click();await openLevel(page,'layers');await button(page,'Clear location').click();await page.evaluate(()=>(window as any).deliverFix());await expect(page.locator('.maplibregl-marker')).toHaveCount(0);await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location.cleared);await button(page,'Locate me').click();await page.evaluate(()=>(window as any).deliverFix());await expect(page.getByRole('status',{name:'Location status'})).toContainText('±25 m, 2 s old');await expect(page.locator('.maplibregl-marker')).toHaveCount(1);await button(page,'Clear location').click();await expect(page.locator('.maplibregl-marker')).toHaveCount(0);await openLevel(page,'account');await expect(button(page,'Share')).toBeDisabled();expect(await page.evaluate(()=>JSON.stringify({...localStorage,...sessionStorage}))).not.toContain('77.60123');
});

test('permission revocation removes a location and rejects late callbacks',async({page})=>{
 // Permission platform fault; the application still receives the normal API events.
 await page.addInitScript(()=>{const permission=new EventTarget() as EventTarget&{state:string};permission.state='granted';navigator.permissions.query=async()=>permission as PermissionStatus;(window as any).revokeTestPermission=()=>{permission.state='denied';permission.dispatchEvent(new Event('change'));};navigator.geolocation.watchPosition=ok=>{(window as any).deliverFix=()=>ok({coords:{longitude:77.60123,latitude:12.97654,accuracy:15},timestamp:Date.now()} as GeolocationPosition);return 0;};});
 await open(page);await button(page,'Locate me').click();await page.evaluate(()=>(window as any).deliverFix());await expect(page.locator('.maplibregl-marker')).toHaveCount(1);await page.evaluate(()=>(window as any).revokeTestPermission());await page.evaluate(()=>(window as any).deliverFix());await expect(page.locator('.maplibregl-marker')).toHaveCount(0);await expect(page.getByRole('status',{name:'Location status'})).toHaveText(COPY.location.revoked);
});

test('real graphics context loss restore and repeated retry retain route results and area draft',async({page})=>{
 // The route is still being calculated when the graphics go, and its answer arrives while they are gone.
 await open(page);let deliver!:()=>void,held=false;const barrier=new Promise<void>(r=>deliver=r);await page.route(directionsURL,async r=>{expect(r.request().postDataJSON()).toEqual({...recorded.request,exclude_ferries:false});held=true;await barrier;await fulfillRecorded(r);});await stops(page);await expect.poll(()=>held).toBe(true);await contextLoss(page,'.map-canvas canvas');await expect(status(page)).toHaveText(COPY.map.lostGraphics);deliver();await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');const summary=await page.getByLabel('Selected route summary',{exact:true}).textContent();await page.evaluate(()=>(window as any).restoreTestGraphics());await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});for(let i=0;i<2;i++){await rebuildMap(page);await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await expect(page.locator('.map-canvas canvas')).toHaveCount(1);await expect(page.locator('.maplibregl-ctrl-scale')).toHaveCount(1);await expect(page.getByLabel('Selected route summary',{exact:true})).toHaveText(summary!);}
 const dialog=await importArea(page);await expect(dialog.getByRole('button',{name:'Draw new part',exact:true})).toBeEnabled();await dialog.getByRole('button',{name:'Save area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision 1');const saved=(await dialog.getByLabel('Saved area revision',{exact:true}).textContent())!;const draft=await dialog.getByLabel('Area draft',{exact:true}).textContent();await contextLoss(page,'.area-map canvas');await expect(dialog.getByRole('status',{name:'Area status'})).toContainText('interrupted');await page.evaluate(()=>(window as any).restoreTestGraphics());await expect(dialog.getByRole('status',{name:'Area status'})).toContainText('restored',{timeout:25000});await expect.poll(async()=>{const p=await areaPixels(page);return p.outline;},{timeout:15000}).toBeGreaterThan(20);await dialog.getByRole('button',{name:'Retry area map',exact:true}).click();await expect(dialog.getByRole('button',{name:'Draw new part',exact:true})).toBeEnabled({timeout:25000});await expect(dialog.getByLabel('Area draft',{exact:true})).toHaveText(draft!);await expect(dialog.locator('canvas')).toHaveCount(1);await expect.poll(async()=>{const p=await areaPixels(page);return p.outline;},{timeout:15000}).toBeGreaterThan(20);await expect(dialog.getByLabel('Saved area revision',{exact:true})).toHaveText(saved);await dialog.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Loaded saved revision 1');expect(JSON.parse((await dialog.getByLabel('Area draft',{exact:true}).textContent())!).feature.geometry).toEqual(area.document.geometry);
});

test('unsupported graphics leaves textual search import save and retry available',async({page})=>{
 await page.addInitScript(()=>{const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(kind:any,...args:any[]){if((window as any).denyTestGPU!==false&&String(kind).includes('webgl'))return null;return (original as any).call(this,kind,...args);};});
 await page.goto(url);await expect(status(page)).toHaveText(COPY.map.noGraphics,{timeout:25000});await expect(button(page,'Retry map')).toBeEnabled();const dialog=await importArea(page);await expect(dialog.getByRole('status',{name:'Area status'})).toContainText('draft');await dialog.getByRole('button',{name:'Save area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision');await page.evaluate(()=>(window as any).denyTestGPU=false);await dialog.getByRole('button',{name:'Retry area map',exact:true}).click();await expect(dialog.getByRole('button',{name:'Draw new part',exact:true})).toBeEnabled({timeout:25000});await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();await button(page,'Retry map').click();await expect(status(page)).toHaveText('Streets map ready.',{timeout:25000});await searchFor(page,'Twin Stop');await button(page,'Select osm:node:9102').click();await expect(page.getByLabel('Selected search detail')).toContainText('9102');
});

test('reduced motion forced colours and large layout retain labels focus and touch targets',async({page},info)=>{
 await page.emulateMedia({reducedMotion:'reduce',forcedColors:'active'});await open(page);await page.setViewportSize({width:640,height:900});await page.addStyleTag({content:'.workspace{zoom:1.5}'});await expect.poll(()=>page.locator('.map-canvas canvas').evaluate((c:HTMLCanvasElement)=>{const box=c.closest('.map-canvas') as HTMLElement;return Math.abs(c.width-box.clientWidth*devicePixelRatio)<3&&Math.abs(c.height-box.clientHeight*devicePixelRatio)<3;})).toBe(true);await expect(status(page)).toHaveText('Streets map ready.');const help=await openHelp(page);await help.getByRole('button',{name:'In this view',exact:true}).click();await expect(help.getByRole('list',{name:'Visible public features'}).getByRole('button').first()).toBeVisible();await page.keyboard.press('Escape');await expect(help).toHaveCount(0);await openLevel(page,'studio');await tabTo(page,button(page,'Open area studio'));expect(await button(page,'Open area studio').evaluate(e=>getComputedStyle(e).outlineStyle)).not.toBe('none');
 for(const [level,role,name] of [['layers','radio','Light'],['layers','radio','Dark'],['home','button','Locate me']] as const){await openLevel(page,level);const box=await page.getByRole(role,{name,exact:true}).boundingBox();expect(box!.height,name).toBeGreaterThanOrEqual(44);}
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);await page.screenshot({path:info.outputPath('large-forced-colours.png'),fullPage:false,scale:'css',animations:'disabled'});
});

// Weak network. The text a user reads must be the application's own: an engine's fetch error ("Failed to fetch",
// "Load failed", "NetworkError when attempting to fetch resource.") says nothing about what failed or what to do.
const engineErrorText=/failed to fetch|load failed|networkerror|type ?error|aborted|signal/i;
const searchURL=/\/(api\/v1|search)\/search\?/;
const searchStatus=(p:Page)=>p.getByRole('status',{name:'Search status',exact:true});
const searchPIN=(p:Page)=>searchFor(p,'123456');
// The page finds a PIN without search (text-search.ts), so only a word shows what a failed search says.
const searchWord=(p:Page)=>searchFor(p,'Twin Stop');

test('slow network keeps public search PIN directions and area journeys working',async({page,context},info)=>{
 test.setTimeout(180000);const delayed:string[]=[];
 await context.route('**/*',async r=>{delayed.push(r.request().url());await new Promise(done=>setTimeout(done,700));await r.fallback().catch(()=>{});});
 await page.goto(url);await expect(status(page)).toHaveText('Streets map ready.',{timeout:90000});
 await searchPIN(page);await button(page,'Show boundary').click();await expect(page.getByRole('status',{name:'Postal status'})).toContainText('loaded',{timeout:20000});
 await route(page);const dialog=await importArea(page);await dialog.getByRole('button',{name:'Save area',exact:true}).click();await expect(dialog.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision',{timeout:20000});
 expect(delayed.length).toBeGreaterThan(10);await fs.writeFile(info.outputPath('slow-network.json'),JSON.stringify({added_latency_ms:700,requests:delayed.length}));
});

test('dropped and stalled requests are reported in readable words and a retry recovers',async({page},info)=>{
 test.setTimeout(120000);await open(page);const shown:Record<string,string>={};
 await page.route(searchURL,r=>r.abort('internetdisconnected'),{times:1});await searchWord(page);
 await expect(searchStatus(page)).not.toHaveText('Searching…',{timeout:15000});shown.dropped_search=(await searchStatus(page).innerText()).trim();expect(shown.dropped_search).not.toMatch(engineErrorText);expect(shown.dropped_search).toMatch(/unavailable|try again|retry|timed out/i);
 await searchWord(page);await expect(button(page,'Select osm:node:9102')).toBeVisible();
 let release!:()=>void;const stalled=new Promise<void>(done=>release=done);
 await page.route(searchURL,async r=>{await stalled;await r.abort().catch(()=>{});},{times:1});await searchWord(page);
 await expect(searchStatus(page)).toHaveText('Search took too long. Try again.',{timeout:15000});release();await searchWord(page);await expect(button(page,'Select osm:node:9102')).toBeVisible();
 const directions=page.getByRole('status',{name:'Directions status',exact:true});
 await page.route(directionsURL,r=>r.abort('internetdisconnected'),{times:1});await stops(page);
 // The request starts a moment after the last stop is set; until then the level still asks for the stops.
 await expect(directions).not.toHaveText(LABEL.chooseAStartAnd,{timeout:15000});await expect(directions).not.toHaveText(LABEL.findingYourRoute,{timeout:15000});shown.dropped_directions=(await directions.innerText()).trim();expect(shown.dropped_directions).not.toMatch(engineErrorText);expect(shown.dropped_directions).toMatch(/unavailable|try again|retry|timed out/i);
 await routeReplay(page);await button(page,LABEL.tryAgain).click();await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');
 await fs.writeFile(info.outputPath('dropped-request-text.json'),JSON.stringify(shown,null,2));
});

// Names, roles and announcements, computed the same way in every engine. A screen reader still has to be tried by a
// person (HumanResponsibility/screen-reader-checklist.md); this only proves the page gives it something to read.
async function everyControlIsNamed(scope:Locator){
 const controls=scope.locator('button:visible,a[href]:visible,input:visible:not([type=hidden]),select:visible,textarea:visible,summary:visible,[tabindex="0"]:visible,canvas[tabindex]:visible');
 const count=await controls.count();
 for(let i=0;i<count;i++){const c=controls.nth(i);await expect(c,await c.evaluate(e=>e.outerHTML.slice(0,160))).toHaveAccessibleName(/\S/);}
 return count;
}
// WCAG contrast of each visible run of text against the nearest opaque background behind it.
const lowContrast=(scope:Locator)=>scope.evaluate(root=>{
 const rgb=(c:string)=>{const m=c.match(/[\d.]+/g);return m?[+m[0],+m[1],+m[2],m[3]===undefined?1:+m[3]]:[0,0,0,0];};
 const luminance=(c:number[])=>c.slice(0,3).map(v=>{const s=v/255;return s<=.03928?s/12.92:((s+.055)/1.055)**2.4;}).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
 const background=(e:Element|null):number[]=>{for(;e;e=e.parentElement){const c=rgb(getComputedStyle(e).backgroundColor);if(c[3]>=.99)return c;}return [255,255,255,1];};
 const found:{text:string;ratio:number;needed:number}[]=[];let measured=0;
 for(const e of root.querySelectorAll<HTMLElement>('*')){
  const text=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent!.trim()).join(' ').trim();
  if(!text||!e.checkVisibility({visibilityProperty:true,opacityProperty:true})||e.closest('.maplibregl-map,canvas,[disabled],[aria-disabled=true],select,option'))continue;
  const box=e.getBoundingClientRect();if(box.width<2||box.height<2)continue;
  const style=getComputedStyle(e),a=luminance(rgb(style.color)),b=luminance(background(e)),ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  const size=parseFloat(style.fontSize),needed=size>=24||size>=18.66&&+style.fontWeight>=700?3:4.5;measured++;
  if(ratio<needed)found.push({text:text.slice(0,60),ratio:Math.round(ratio*100)/100,needed});
 }
 return {measured,found};
});

test('controls, status regions and landmarks are named and announcements reuse their live region',async({page},info)=>{
 test.setTimeout(150000);await open(page);
 await expect(page.getByRole('main')).toHaveCount(1);await expectHome(page);await everyControlIsNamed(page.locator('body'));
 // A level that is not shown has no accessible names, so each level's controls and regions are read while it is shown.
 let workspace=0;for(const level of LEVELS){await show(page,level);workspace+=await everyControlIsNamed(page.locator('body'));
  // The sheet's title is the page's one heading of the first rank; the open search has no sheet.
  await expect(page.getByRole('heading',{level:1})).toHaveCount(level==='search'?0:1);
  expect(await everyControlIsNamed(content(page,level)),level+': controls in the level').toBeGreaterThan(0);
  for(const region of await page.locator('[role=status]:visible,[role=alert]:visible').all())await expect(region,await region.evaluate(e=>e.outerHTML.slice(0,160))).toHaveAccessibleName(/\S/);}
 expect(workspace).toBeGreaterThan(20);await openLevel(page,'search');
 // A screen reader announces changes inside a region that already exists; a region inserted with its text is often silent.
 const region=await searchStatus(page).elementHandle();await searchPIN(page);await expect(button(page,'Show boundary')).toBeVisible();
 expect(await region!.evaluate(e=>e.isConnected&&e.textContent!.trim().length>0)).toBe(true);
 const dialog=await importArea(page);await expect(dialog).toHaveAccessibleName(/\S/);const studio=await everyControlIsNamed(dialog);expect(studio).toBeGreaterThan(8);
 await fs.writeFile(info.outputPath('named-controls.json'),JSON.stringify({workspace,studio}));
});

test('text meets contrast minimums in both themes',async({page},info)=>{
 await open(page);const results:Record<string,unknown>={};
 for(const theme of ['Streets','Dark']){await chooseStyle(page,theme==='Dark'?'Dark':'Light');await expect(status(page)).toHaveText(theme+' map ready.',{timeout:25000});const r={measured:0,found:[] as {text:string;ratio:number;needed:number}[]};
  for(const level of LEVELS){await show(page,level);await page.mouse.move(0,0);const seen=await lowContrast(page.locator('body'));expect((await lowContrast(content(page,level))).measured,theme+' '+level+': text measured in the level').toBeGreaterThan(0);r.measured+=seen.measured;r.found.push(...seen.found);}
  results[theme]=r;expect(r.measured).toBeGreaterThan(20);expect.soft(r.found,theme).toEqual([]);}
 await fs.writeFile(info.outputPath('contrast.json'),JSON.stringify(results,null,2));
});

// Script rendering only (multilingual search and locale switching stay parked). The map draws Devanagari and Kannada
// with the two pinned fonts it serves; page text uses the engine's own fonts.
function missingFromFont(font:Uint8Array,points:number[]){
 const d=new DataView(font.buffer,font.byteOffset,font.byteLength),tables=d.getUint16(4);let cmap=0;
 for(let i=0;i<tables;i++){const at=12+i*16;if(String.fromCharCode(...font.subarray(at,at+4))==='cmap')cmap=d.getUint32(at+8);}
 const covered=new Set<number>();
 for(let i=0;i<d.getUint16(cmap+2);i++){const s=cmap+d.getUint32(cmap+4+i*8+4),format=d.getUint16(s);
  if(format===4){const segments=d.getUint16(s+6)/2,ends=s+14,starts=ends+segments*2+2,deltas=starts+segments*2,offsets=deltas+segments*2;
   for(let g=0;g<segments;g++){const start=d.getUint16(starts+g*2),end=d.getUint16(ends+g*2),delta=d.getInt16(deltas+g*2),offset=d.getUint16(offsets+g*2);for(const p of points)if(p>=start&&p<=end){const glyph=offset?d.getUint16(offsets+g*2+offset+(p-start)*2):(p+delta)&0xffff;if(glyph)covered.add(p);}}}
  if(format===12)for(let g=0;g<d.getUint32(s+12);g++){const at=s+16+g*12;for(const p of points)if(p>=d.getUint32(at)&&p<=d.getUint32(at+4))covered.add(p);}
 }
 return points.filter(p=>!covered.has(p)).map(p=>'U+'+p.toString(16).toUpperCase().padStart(4,'0'));
}
const scripts=[{font:'NotoSansDevanagari-Regular.ttf',words:['परीक्षण','बेंगलुरु'],conjunct:'क्ष'},{font:'NotoSansKannada-Regular.ttf',words:['ಪರೀಕ್ಷೆ','ಬೆಂಗಳೂರು'],conjunct:'ಕ್ಷ'}];
test('Devanagari and Kannada render with real glyphs and shaped conjuncts',async({page},info)=>{
 const styles:string[]=[];page.on('response',r=>{if(/\/styles\/streets\.json$/.test(r.url()))styles.push(r.url());});await open(page);expect(styles.length).toBeGreaterThan(0);
 const evidence:any[]=[];
 for(const script of scripts){
  const href=new URL('../fonts/'+script.font,styles[0]).href,response=await page.request.get(href);expect(response.ok()).toBe(true);
  const points=[...new Set(script.words.join('').split('').map(c=>c.codePointAt(0)!))];
  expect(missingFromFont(new Uint8Array(await response.body()),points)).toEqual([]);
  // Negative control for the reader above: an unassigned code point in the Kannada block is reported.
  expect(missingFromFont(new Uint8Array(await response.body()),[0x0c8d])).toEqual(['U+0C8D']);
  const drawn=await page.evaluate(async({href,words,conjunct})=>{
   const face=new FontFace('script-probe',`url(${JSON.stringify(href)})`);await face.load();document.fonts.add(face);
   const canvas=document.createElement('canvas');canvas.width=canvas.height=96;const c=canvas.getContext('2d',{willReadFrequently:true})!;
   const bitmap=(text:string,family:string)=>{c.clearRect(0,0,96,96);c.font=`48px ${family}`;c.fillText(text,16,64);return canvas.toDataURL();};
   const bad:string[]=[],ui=getComputedStyle(document.body).fontFamily;
   for(const family of ['script-probe',ui]){const box=bitmap('\u{10FFFD}',family),blank=bitmap(' ',family);for(const ch of words.join('').match(/\p{L}/gu)!){const got=bitmap(ch,family);if(got===box||got===blank)bad.push(family+' '+ch.codePointAt(0)!.toString(16));}}
   c.font='48px script-probe';const shaped=c.measureText(conjunct).width,apart=[...conjunct].reduce((sum,ch)=>sum+c.measureText(ch).width,0);
   return {bad,shaped,apart,ui};
  },{href,words:script.words,conjunct:script.conjunct});
  expect(drawn.bad).toEqual([]);expect(drawn.shaped).toBeLessThan(drawn.apart);evidence.push({font:script.font,...drawn,points});
 }
 await fs.writeFile(info.outputPath('script-rendering.json'),JSON.stringify(evidence,null,2));
});
