#!/usr/bin/env node
// The few main checks of the site, once each, with pictures (user, 23 December 2026: test only the main things).
//
//   node scripts/testing/staging_main_checks.mjs OUT_DIR [NAME]                 the live site, after a ship
//   node scripts/testing/staging_main_checks.mjs OUT_DIR --preview [NAME]       a page that is built and not shipped, after
//     VITE_PUBLIC_MAP_RELEASE=$(node scripts/testing/staging_main_checks.mjs --release) npm --prefix apps/web run build
//
// Set PLAYWRIGHT_BROWSERS_PATH=.tools/playwright-browsers. NAME runs one visit. Prints one line per check, exits 1 on a failure.
// Live, it reads public pages only: nobody signs in, so sign-in is checked as far as its phone number form.
// --preview opens the same live address and gives the browser the new page's own files from apps/web/dist, and this checkout's map bundle
// (styles, fonts, icons) under the live bundle's address: page and bundle ship together, and the page refuses a bundle with another list of
// files. The bundle needs the glyph files (scripts/mapassets/glyphs.py). Everything else public (tiles, search, PIN, directions) is answered
// by the live site, except directions when MAPS_DIRECTIONS names a route service of this checkout. Nothing private reaches it: the session, saved places and areas are answered here, by a
// stand-in. Suggestions and the places in view come from the index of this checkout that MAPS_SUGGEST_INDEX names (an absolute folder),
// asked through its probe, MAPS_SUGGEST_PROBE (go build ./cmd/maps-suggest-probe). So it proves the page and that index, not the services.
import {execFileSync,spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {existsSync,mkdirSync,mkdtempSync,readdirSync,readFileSync,rmSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {createInterface} from 'node:readline';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {pageHeaders,watchPageErrors} from './page_errors.mjs';
const ORIGIN='https://maps.labouffe.in',API='/api/v1/';
if(process.argv[2]==='--release'){
 const {assets}=await (await fetch(ORIGIN+API+'release/bootstrap')).json();
 console.log(assets.asset_url+'/release.json');process.exit(0);
}
const preview=process.argv.includes('--preview'),[out,only]=process.argv.slice(2).filter(a=>a!=='--preview'),DIST=fileURLToPath(new URL('../../apps/web/dist/',import.meta.url));
if(!out||preview&&!existsSync(DIST+'index.html')){console.error('usage: staging_main_checks.mjs OUT_DIR [--preview] [NAME]; --preview needs a build');process.exit(2);}
if(preview&&!readdirSync(DIST+'assets').some(f=>f.endsWith('.js')&&readFileSync(DIST+'assets/'+f,'utf8').includes(ORIGIN+'/assets/'))){
 console.error('this build names no live map: build it with VITE_PUBLIC_MAP_RELEASE as above');process.exit(2);
}
const {chromium,firefox,webkit,devices}=createRequire(new URL('../../tests/e2e/package.json',import.meta.url))('@playwright/test');
mkdirSync(out,{recursive:true});
const TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.woff2':'font/woff2','.svg':'image/svg+xml','.json':'application/json'};
const uuid=n=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`,AT='2026-12-23T10:00:00.000000Z',csrf='c'.repeat(43);
// One Overture place as the built index gives it; the preview adds it to the answers, the live site has to know it itself.
const OVERTURE={id:'overture:6c425cc9-df3c-4434-940f-9d4da17ae3d0',name:'Truffles St. Marks',point:[77.60096,12.971812],category:'overture:burger_restaurant',street:"22, St Mark's Rd"};
const overtureFeature={id:OVERTURE.id,name:OVERTURE.name,category:OVERTURE.category,names:{},address:{'addr:street':OVERTURE.street,'addr:city':'Bengaluru','addr:state':'Karnataka'},
 details:{website:'https://truffles.example/'},geometry:{type:'Point',coordinates:OVERTURE.point},geometry_status:'available',supported_coverage:true,distance_m:null,
 label:{text:`${OVERTURE.name}, ${OVERTURE.street}, Bengaluru, Karnataka`,language:null,basis:'overture_places'}};
const results=[];

/** This checkout's map bundle as internal/mapassets would serve it, at the live bundle's address. */
async function newBundle(){
 const {assets,attribution}=await (await fetch(ORIGIN+API+'release/bootstrap')).json(),scratch=mkdtempSync(path.join(tmpdir(),'main-checks-')),dir=path.join(scratch,'bundle');
 try{
  execFileSync('python3',[fileURLToPath(new URL('../mapassets/build.py',import.meta.url)),dir,'--osm-india-source-sha256',attribution.notices[0].source_sha256]);
  const files=new Map(),index={};
  for(const [name,{content_type}] of Object.entries(JSON.parse(readFileSync(path.join(dir,'manifest.json'),'utf8')).files)){
   let body=readFileSync(path.join(dir,name));
   if(name.startsWith('styles/'))body=Buffer.from(body.toString().replaceAll('{{ASSETS}}',assets.asset_url).replaceAll('{{TILEJSON}}',assets.tilejson));
   files.set(name,{body,content_type});index[name]={sha256:createHash('sha256').update(body).digest('hex'),content_type};
  }
  return {files,prefix:new URL(assets.asset_url).pathname+'/',release:{...assets,files:index},used:new Set()};
 }finally{rmSync(scratch,{recursive:true,force:true});}
}
const bundle=preview?await newBundle():null;
// The page's own headers, as the proxy will send them with this build.
const CADDY=readFileSync(new URL('../../deploy/Caddyfile.cloudflare',import.meta.url),'utf8');
const PAGE_HEADERS=pageHeaders(CADDY);

/** The new index itself, answering as the service does: the probe reads a question a line and stays for the next one. */
function openIndex(){
 const probe=spawn(process.env.MAPS_SUGGEST_PROBE,[process.env.MAPS_SUGGEST_INDEX],{stdio:['pipe','pipe','inherit']}),waiting=new Map();let last=0;
 createInterface({input:probe.stdout}).on('line',line=>{const answer=JSON.parse(line);waiting.get(answer.id)(answer);waiting.delete(answer.id);});
 probe.on('exit',code=>{if(waiting.size){console.error('the index probe stopped with '+code);process.exit(1);}});probe.unref();
 return question=>new Promise(resolve=>{const id=String(++last);waiting.set(id,resolve);probe.stdin.write(JSON.stringify({id,...question})+'\n');});
}
const index=preview&&process.env.MAPS_SUGGEST_INDEX?openIndex():null;

/** Answers for one browser: `state` is its account and its places. */
async function answers(context,state){
 const json=(route,value,status=200,headers={})=>route.fulfill({status,headers:{'content-type':'application/json','cache-control':'private, no-store',...headers},body:JSON.stringify(value)});
 // Firefox also accepts zstd, which Playwright cannot read back.
 const ask=(route,options={})=>route.fetch({...options,headers:{...route.request().headers(),'accept-encoding':'gzip'}});
 // What only the new index can answer goes out as the live search's own answer would: its release, and the headers that name it.
 async function fromIndex(route,make){
  if(!state.live){const url=ORIGIN+new URL(route.request().url()).pathname.replace(/[^/]+$/,'search')+'?'+new URLSearchParams({q:'Bengaluru',limit:'1',lang:'en'}),live=await ask(route,{url});state.live={headers:live.headers(),release:(await live.json()).release};}
  const {status=200,...value}=make(state.live.release);
  return route.fulfill({status,headers:{...state.live.headers,'content-type':'application/json'},body:JSON.stringify(value)});
 }
 await context.route(url=>url.origin===ORIGIN,async route=>{
  const request=route.request(),url=new URL(request.url()),file=path.join(DIST,url.pathname==='/'?'index.html':decodeURIComponent(url.pathname));
  if(file.startsWith(DIST)&&path.extname(file)&&existsSync(file))return route.fulfill({status:200,headers:{...PAGE_HEADERS,'content-type':TYPES[path.extname(file)]??'application/octet-stream'},body:readFileSync(file)});
  const at=url.pathname;
  if(at.startsWith(bundle.prefix)){
   const name=decodeURIComponent(at.slice(bundle.prefix.length)),file=bundle.files.get(name.replace(/^glyphs\/[^/]+\//,'glyphs/'));
   if(name==='release.json')return json(route,bundle.release);
   if(!file)return json(route,{},404);
   bundle.used.add(name);return route.fulfill({status:200,headers:{'content-type':file.content_type},body:file.body});
  }
  if(at===API+'release/bootstrap'){
   const live=await ask(route),value=await live.json();
   return route.fulfill({response:live,json:{...value,assets:bundle.release,route_capabilities:{...value.route_capabilities,alternatives_supported:true},suggest:{available:state.suggest,reason:state.suggest?'RELEASE_ACTIVE':'DATA_RELEASE_UNAVAILABLE'}}});
  }
  // A route service of this checkout, when its address is given: MAPS_DIRECTIONS=http://127.0.0.1:PORT
  if(at.endsWith('/graph/directions')&&process.env.MAPS_DIRECTIONS){
   const live=await ask(route),own=await fetch(process.env.MAPS_DIRECTIONS+'/directions',{method:'POST',headers:{'content-type':'application/json'},body:request.postData()});
   return route.fulfill({response:live,status:own.status,json:await own.json()});
  }
  if(at.endsWith('/search/features/'+OVERTURE.id)){
   const search=new URL(url);search.pathname=at.replace(/features\/[^/]+$/,'search');search.search=new URLSearchParams({q:'Bengaluru',limit:'1',lang:'en'});
   const live=await ask(route,{url:search.href}),page=await live.json();
   return route.fulfill({response:live,json:{...page,features:[overtureFeature]}});
  }
  // The live search may not know the map's position yet.
  if(at.endsWith('/search/search')){const search=new URL(url);search.searchParams.delete('lon');search.searchParams.delete('lat');return route.fulfill({response:await ask(route,{url:search.href})});}
  if(at.endsWith('/search/places')){
   const groups=url.searchParams.get('groups')?.split(',')??[];state.boxes.push({groups,box:url.searchParams.get('bbox')});
   const {places,total,error}=index?await index({box:url.searchParams.get('bbox').split(',').map(Number),groups}):{};
   return fromIndex(route,release=>error?{status:422,error:{code:'ZOOM_IN'}}:{release,places:places??[],total:total??0});
  }
  if(at.endsWith('/suggest')){
   state.suggested++;
   if(index){
    const q=url.searchParams.get('q')??'',{items,error}=await index({q,lon:Number(url.searchParams.get('lon')??77.6),lat:Number(url.searchParams.get('lat')??13)});
    return fromIndex(route,release=>error?{status:400,error:{code:'MALFORMED_REQUEST'}}:{release,suggestions:items??[],exhaustive:false});
   }
   const search=new URL(url);search.pathname=at.replace(/suggest$/,'search');search.search=new URLSearchParams({q:url.searchParams.get('q')??'',limit:'5',lang:'en'});
   const live=await ask(route,{url:search.href}),page=await live.json();
   if(!live.ok()||!page.features)return route.fulfill({response:live});
   const suggestions=page.features.filter(f=>f.geometry?.type==='Point').map(f=>({kind:'place',id:f.id,label:f.label.text,secondary:'Bengaluru',category:f.category??'',group:f.group??'',point:f.geometry.coordinates,match:'exact'}));
   if(/^truffles/i.test(url.searchParams.get('q')))suggestions.push({kind:'place',id:OVERTURE.id,label:OVERTURE.name,secondary:OVERTURE.street+', Bengaluru, Karnataka',category:OVERTURE.category,group:'food',point:OVERTURE.point,match:'exact'});
   return route.fulfill({response:live,json:{release:page.release,suggestions,exhaustive:false}});
  }
  if(at.startsWith(API+'maps-session/')){
   const name=at.split('/').at(-1);state.session.push(name);
   if(name==='logout'){state.signedIn=false;return json(route,{local_invalidated:true,upstream_revoked:true});}
   if(name==='session')return json(route,state.signedIn?{available:true,authenticated:true,mfa:false,subject:'tester',authority:ORIGIN,csrf,expires_at:new Date(Date.now()+3600e3).toISOString()}:{available:true,authenticated:false,mfa:false,csrf});
   return json(route,{});
  }
  if(!at.startsWith(API)||at.startsWith(API+'release/'))return route.continue();
  // Everything else under the API belongs to an account.
  state.private.push(request.method()+' '+at);
  if(!state.signedIn)return json(route,{code:'UNAUTHENTICATED'},401);
  const [,id,action]=at.match(/\/places(?:\/([^/]+))?(?:\/(archive|restore))?$/)??[];
  if(!at.startsWith(API+'places'))return json(route,{items:[]});
  if(request.method()==='GET')return json(route,{items:state.places.filter(p=>!p.archived).map(({archived,...p})=>p)});
  const place=state.places.find(p=>p.id===id);
  if(action){place.archived=action==='archive';place.revision++;}
  else if(place)Object.assign(place,request.postDataJSON(),{revision:place.revision+1});
  else state.places.push({id:uuid(state.places.length+1),revision:1,...request.postDataJSON(),created_at:AT,updated_at:AT});
  const now=place??state.places.at(-1);
  return json(route,{event_id:uuid(900+now.revision),resource_id:now.id,revision:now.revision,epoch:1});
 });
}
const watches=new WeakMap();
async function visit(name,type,options,start,checks){
 if(only&&only!==name)return;
 const browser=await type.launch(type===chromium?{args:['--use-gl=angle','--use-angle=swiftshader']}:{});
 const context=await browser.newContext({serviceWorkers:'block',...options}),state={suggest:true,signedIn:false,places:[],private:[],session:[],suggested:0,boxes:[],...start};
 if(preview)await answers(context,state);const page=await context.newPage();page.setDefaultTimeout(preview?10000:20000);
 const watch=watchPageErrors(page);watches.set(page,watch);
 if(process.env.VERBOSE)page.on('console',m=>console.log('  console',m.type(),m.text().slice(0,400)));
 let broken=false;
 const check=async(label,run)=>{
  if(broken)return results.push({name,label,passed:false,error:'not run: an earlier step failed'}),console.log(`skip ${name} ${label}`);
  const at=Date.now();let error=null,note='';
  try{note=await run()??'';}catch(e){error=e.message.split('\n').slice(0,5).join(' ');broken=true;}
  try{await watches.get(page).picture({path:path.join(out,`${name}-${label}.png`)});}catch(e){error??='no picture: '+e.message.split('\n')[0];}
  results.push({name,label,passed:!error,seconds:(Date.now()-at)/1000,note,error});
  console.log(`${error?'FAIL':'pass'} ${name} ${label} ${((Date.now()-at)/1000).toFixed(1)}s ${error??note}`);
 };
 try{await checks(page,check,state);broken=false;await check('no-page-errors',async()=>{if(watch.errors.length)throw Error(watch.errors.join(' | '));return [watch.cut&&`${watch.cut} requests cut by loading again`,watch.edge&&`Cloudflare's statistics script refused ${watch.edge} times`].filter(Boolean).join(', ');});}finally{await browser.close();}
}
const button=(p,name)=>p.getByRole('button',{name,exact:true});
const seen=(locator,ms)=>locator.first().waitFor({state:'visible',timeout:ms});
const status=(p,name,text,ms=30000)=>p.getByRole('status',{name,exact:true}).filter({hasText:text}).waitFor({state:'attached',timeout:ms});
const need=(ok,text)=>{if(!ok)throw Error(text);};
const raise=async p=>{await p.waitForTimeout(700);const grip=button(p,'Expand panel');if(await grip.count()&&await grip.isVisible()){await grip.click();await p.waitForTimeout(700);}};
const loads=async p=>{const at=Date.now();await watches.get(p).goto(ORIGIN+'/');
 // A map that failed says so at once; waiting out the minute would tell nothing more.
 await status(p,'Map status',/map ready|didn't load/,60000);await status(p,'Map status','map ready',1000);await p.waitForTimeout(2000);return `ready in ${Date.now()-at} ms`;};
const field=(p,name)=>p.getByRole('combobox',{name,exact:true});
const typed=preview?6000:2500;
const pick=async(p,box,text,name=new RegExp(text,'i'))=>{await box.click();await box.pressSequentially(text,{delay:40});
 // Suggestions come by themselves where the site has them; Enter searches everywhere.
 const row=p.getByRole('option').filter({hasText:name}).or(p.getByRole('list',{name:'Search results'}).getByRole('listitem').filter({hasText:name}).getByRole('button'));
 if(!await seen(row,typed).then(()=>true,()=>false)){await box.press('Enter');await seen(row);}
 await row.first().click();
};
/** What the directions are to: the field fills just after the screen has opened. */
// Beside a desktop's search bar the bar's cross closes the card; a phone's card has its own.
const closeCard=async p=>{const own=p.getByRole('region',{name:'Map panel'}).getByRole('button',{name:'Close',exact:true}),bar=button(p,'Clear search');await (await own.isVisible()?own:bar).click();};
const destination=async p=>{const to=p.locator('.route-stops').getByRole('combobox').last();for(let n=0;n<20&&!await to.inputValue();n++)await p.waitForTimeout(100);return to.inputValue();};
/** A visitor looks for an apartment block by a mistyped name, and then for all homes around it. */
const homes=async(p,check,state)=>{
 const box=field(p,'Search places, addresses, PIN codes'),chip=()=>p.getByRole('group',{name:'Show only'}).getByRole('button',{name:'Homes'}),count=p.getByRole('status',{name:'Places shown'});
 await check('a-mistyped-name-offers-the-right-home',async()=>{
  need(await p.getByRole('combobox').count()===1,'there is not exactly one search field');
  await box.click();await box.pressSequentially('keerthi rendezvous',{delay:30});
  await seen(p.getByText('Nothing is spelled exactly like that. Did you mean:'));await seen(p.getByRole('option').filter({hasText:'Keerthi Redezvour'}));
 });
 await check('its-card-says-what-and-where',async()=>{
  await p.getByRole('option').filter({hasText:'Keerthi Redezvour'}).click();
  await seen(p.getByRole('heading',{level:1,name:'Keerthi Redezvour'}));const card=p.getByLabel('Selected search detail');
  await seen(card.getByText('Probably a residential property',{exact:true}));await seen(card.getByText(/16th Cross/));
  need(await card.locator('.filled').count()===1,'there is not exactly one filled button');await p.waitForTimeout(2500);
 });
 await check('homes-alone-keeps-its-card',async()=>{
  await chip().click();need(await chip().getAttribute('aria-pressed')==='true','the chip is not pressed');await p.waitForTimeout(2500);
  await seen(p.getByRole('heading',{level:1,name:'Keerthi Redezvour'}));const asked=state.boxes.at(-1).groups.join();need(asked==='homes','it asked for '+asked);
 });
 await check('directions-lead-there-and-back',async()=>{
  await button(p,'Directions to here').click();await seen(p.getByRole('heading',{level:1,name:'Directions'}));
  const to=await destination(p);need(/Keerthi Redezvour/.test(to),'the destination is '+to);
  await button(p,'Back').click();await seen(p.getByRole('heading',{level:1,name:'Keerthi Redezvour'}));
 });
 await check('the-map-says-how-many-homes',async()=>{
  await closeCard(p);await seen(count);await p.waitForTimeout(1500);const said=await count.textContent();need(/^(More than )?\d+ homes here$/.test(said),'it said '+said);return said;
 });
 await check('a-home-on-the-map-opens',async()=>{
  // The middle of the map is where the card's place was: its mark is drawn there again.
  const at=await p.locator('.map-canvas canvas').first().boundingBox();let opened=false;
  for(const [x,y] of [[0,0],[0,-8],[0,8],[-12,0],[12,0],[0,-20],[0,20]]){
   await p.mouse.click(at.x+at.width/2+x,at.y+at.height/2+y);if(await seen(button(p,'Directions to here'),1500).then(()=>true,()=>false)){opened=true;break;}
  }
  need(opened,'no mark was hit');await p.waitForTimeout(1500);return p.getByRole('heading',{level:1}).textContent();
 });
 await check('show-all-ends-it',async()=>{
  await closeCard(p);await button(p,'Show all').click();await count.waitFor({state:'detached'});need(await chip().getAttribute('aria-pressed')==='false','the chip stayed pressed');await p.waitForTimeout(2000);
 });
 await check('directions-start-where-the-visitor-is',async()=>{
  // An invented position; the emulated one of WebKit carries a time that the page rightly refuses.
  await p.evaluate(()=>{navigator.geolocation.watchPosition=ok=>{setTimeout(()=>ok({coords:{longitude:77.6650,latitude:12.9870,accuracy:20,heading:null},timestamp:Date.now()}));return 0;};});
  await button(p,'Locate me').click();await seen(p.locator('.maplibregl-marker').first());
  await pick(p,field(p,'Search places, addresses, PIN codes'),'Keerthi Redezvour');await button(p,'Directions to here').click();
  await seen(p.getByRole('heading',{level:1,name:'Directions'}));const start=p.locator('.route-stops').getByRole('combobox').first();for(let n=0;n<20&&!await start.inputValue();n++)await p.waitForTimeout(100);const from=await start.inputValue();need(from==='Your location','it starts from '+from);
  need(/Keerthi Redezvour/.test(await destination(p)),'the destination changed');
 });
};
const suggestion=async(p,check)=>{
 await check('search-opens-the-place',async()=>{
  await pick(p,field(p,'Search places, addresses, PIN codes'),'Cubbon');
  await seen(p.getByRole('heading',{level:1,name:/Cubbon/}));await seen(button(p,'Directions to here'));await p.waitForTimeout(1500);
 });
};
const route=async(p,check)=>{
 await check('two-stops-give-a-route',async()=>{
  await loads(p);await button(p,'Directions').click();await raise(p);
  const boxes=p.locator('.route-stops').getByRole('combobox');
  // The middle of the stadium is 110 metres from the nearest open road, so the page tells where the route starts.
  await pick(p,boxes.nth(0),'M Chinnaswamy Stadium');await p.getByLabel('Stop 1 source').waitFor({state:'attached'});
  await boxes.nth(1).fill('lonlat:77.6408,12.9784');await boxes.nth(1).press('Enter');
  await status(p,'Directions status','Directions ready.');
  await seen(p.getByRole('list',{name:'Away from your stops'}).getByText(/^Starts at the nearest open road, 1\d\d m from M Chinnaswamy Stadium\.$/));
  need(!await p.getByRole('button',{name:/calculate/i}).count(),'a Calculate button is shown');await p.waitForTimeout(1500);
  return p.getByRole('radio',{name:/^Route 1/}).getAttribute('aria-label');
 });
 await check('steps',async()=>{
  await button(p,'Steps').click();const list=p.locator('.route-steps li');await seen(list);await p.waitForTimeout(800);
  need(await list.locator('svg').count()>=await list.count(),'a step has no icon');return await list.count()+' steps';
 });
};

const desktop={viewport:{width:1280,height:800}};
await visit('desktop',chromium,desktop,{},async(p,check,state)=>{
 await check('map',()=>loads(p));
 await suggestion(p,check);
 await check('pin-search-opens-it',async()=>{
  const box=field(p,'Search places, addresses, PIN codes');await box.fill('560001');await box.press('Enter');
  await seen(p.getByLabel('Search PIN result').or(p.getByRole('heading',{name:/PIN 560001/})));
  const show=button(p,'Show boundary');if(await show.count())await show.click();
  await seen(p.getByRole('heading',{name:/PIN 560001/}));await p.waitForTimeout(2500);
 });
 await route(p,check);
 await check('drag-changes-the-route',async()=>{
  await button(p,'Back to routes').click();
  const before=await p.getByLabel('Selected route identity').textContent(),pin=p.locator('.stop-pin').last(),box=await pin.boundingBox();
  await p.mouse.move(box.x+box.width/2,box.y+box.height/2);await p.mouse.down();await p.mouse.move(box.x+40,box.y+70,{steps:8});await p.mouse.up();
  await p.waitForFunction(old=>{const now=document.querySelector('[aria-label="Selected route identity"]')?.textContent;return now&&now!==old;},before,{timeout:30000});
  await status(p,'Directions status','Directions ready.');await p.waitForTimeout(1200);
 });
 if(preview)await check('signed-out-asked-for-nothing-private',async()=>{need(!state.private.length,'asked: '+state.private.join(', '));return state.suggested+' suggestion requests';});
});
await visit('overture',chromium,desktop,{},async(p,check)=>{
 await check('map',()=>loads(p));
 await check('a-business-opens-with-its-own-credit',async()=>{
  await pick(p,field(p,'Search places, addresses, PIN codes'),'truffles st marks',/Truffles St\. Marks/);
  const card=p.getByLabel('Selected search detail');await seen(p.getByRole('heading',{level:1,name:/Truffles St\. Marks/}));await seen(button(p,'Directions to here'));
  need(!await card.getByText(/From OpenStreetMap/).count(),'the place is credited to OpenStreetMap');
  await seen(card.getByText(/Overture Maps/).or(card.locator('summary')));await p.waitForTimeout(1500);
  need(/Overture Maps/.test(await card.textContent()),'the place does not name Overture Maps');
 });
});
await visit('dark',chromium,{...desktop,colorScheme:'dark'},{},async(p,check)=>{
 await check('map',()=>loads(p));await suggestion(p,check);await route(p,check);
});
if(preview)await visit('no-type-ahead',chromium,desktop,{suggest:false},async(p,check,state)=>{
 await check('map',()=>loads(p));await suggestion(p,check);await route(p,check);
 await check('asked-for-no-suggestion',async()=>need(!state.suggested,'it asked '+state.suggested+' times'));
});
if(index)for(const [name,type,options] of [['homes-desktop',chromium,desktop],['homes-dark',chromium,{...desktop,colorScheme:'dark'}],['homes-iphone',webkit,devices['iPhone 13']],['homes-iphone-dark',webkit,{...devices['iPhone 13'],colorScheme:'dark'}]])
 await visit(name,type,options,{},async(p,check,state)=>{
  await check('first-screen',async()=>{const note=await loads(p);need(!await p.getByRole('region',{name:'Map panel'}).isVisible(),'a panel is open');return note;});
  await homes(p,check,state);
 });
if(!preview)await visit('sign-in',chromium,desktop,{},async(p,check)=>{
 await check('map',()=>loads(p));
 await check('form',async()=>{await p.getByRole('button',{name:/^Account/}).click();await button(p,'Sign in').click();await seen(p.getByRole('button',{name:/Send One-Time OTP/}));});
});
if(preview)await visit('account',chromium,desktop,{signedIn:true},async(p,check,state)=>{
 await check('map',()=>loads(p));
 await suggestion(p,check);
 await check('save-home',async()=>{
  const save=p.getByLabel('Selected search detail').getByRole('button',{name:'Save',exact:true});
  need(await save.count()===1,await save.count()+' Save buttons');await save.click();await button(p,'Save as Home').click();await seen(p.getByText('Saved as Home',{exact:true}));
  need(state.places.length===1&&state.places[0].kind==='home','nothing was saved');
 });
 await check('home-is-the-first-row-of-the-search',async()=>{
  // The address reopens the place, above the search it came from.
  await loads(p);await p.evaluate(()=>localStorage.removeItem('maps.recent-searches.v1'));const box=field(p,'Search places, addresses, PIN codes');await box.click();await box.fill('');
  await p.getByRole('option').filter({hasText:/^Home/}).click();await seen(p.getByLabel('Selected search detail'));await button(p,'Directions to here').click();await seen(p.getByRole('heading',{level:1,name:'Directions'}));
  need(await destination(p),'the destination is empty');
  await p.waitForTimeout(300);need(await p.evaluate(()=>localStorage.getItem('maps.recent-searches.v1'))===null,'a saved place joined the recent searches');
 });
 await check('studio-opens-and-closes',async()=>{
  await p.getByRole('button',{name:/^Account/}).click();await seen(p.getByRole('region',{name:'Your places'}));
  await button(p,'Open Studio').click();const rail=p.getByRole('toolbar',{name:'Studio tools'});await seen(rail);await button(p,'Compare').click();await p.waitForTimeout(800);
  await watches.get(p).picture({path:path.join(out,'account-studio.png')});
  await button(p,'Close Studio').click();await rail.waitFor({state:'detached'});
 });
 await check('sign-out-clears-home',async()=>{
  await p.getByRole('button',{name:/^Account/}).click().catch(()=>{});await button(p,'Sign out').click();await seen(button(p,'Sign in'));
  await button(p,'Directions').click();await p.waitForTimeout(500);
  need((await p.locator('.route-stops').getByRole('combobox').last().inputValue())==='','the saved place is still in the directions');
 });
});
if(preview)await visit('remove',chromium,desktop,{signedIn:true,places:[{id:uuid(1),kind:'home',label:'Home',point:[77.5951,12.9764],revision:1,created_at:AT,updated_at:AT}]},async(p,check,state)=>{
 await check('map',()=>loads(p));
 await check('remove-home',async()=>{
  await p.getByRole('button',{name:/^Account/}).click();
  await p.getByRole('region',{name:'Your places'}).getByRole('button',{name:/^Remove/}).click();await status(p,'Saved places status','Removed from your places.');
  await p.waitForTimeout(400);need(state.places[0].archived,'it was not removed');
 });
});
await visit('iphone',webkit,devices['iPhone 13'],{},async(p,check)=>{
 await check('map',()=>loads(p));await suggestion(p,check);await route(p,check);
});
await visit('firefox',firefox,desktop,{},async(p,check)=>{
 await check('map',()=>loads(p));await suggestion(p,check);await route(p,check);
});
await visit('offline',chromium,desktop,{suggest:false},async(p,check)=>{
 await check('map',()=>loads(p));
 const box=field(p,'Search places, addresses, PIN codes'),found=p.getByLabel('Search PIN result').or(p.getByRole('heading',{name:/PIN 560001/}));
 await check('a-search-waits-while-offline',async()=>{
  await box.click();await p.context().setOffline(true);await status(p,'Connection status','You\'re offline.');
  await box.fill('560001');await box.press('Enter');
  // Longer than the eight seconds a search may take with a connection.
  await p.waitForTimeout(10000);await status(p,'Search status','Searching…',1000);need(!await found.count(),'it answered without a connection');
 });
 await check('and-goes-on-when-back',async()=>{await p.context().setOffline(false);await seen(found);need(!await p.getByText('You\'re offline.').count(),'the note stayed');});
});
if(preview)console.log('map files used: '+[...bundle.used].filter(n=>/^(styles|fonts)/.test(n)).sort().join(', '));
writeFileSync(path.join(out,'report'+(only?'-'+only:'')+'.json'),JSON.stringify({origin:ORIGIN,finished_at_utc:new Date().toISOString(),results},null,2)+'\n');
process.exit(results.every(r=>r.passed)?0:1);
