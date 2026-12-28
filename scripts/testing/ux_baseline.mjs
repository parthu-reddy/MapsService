#!/usr/bin/env node
/** Records how fast and accessible the maps site is, so later UI phases can show what changed.
 *
 *   node scripts/testing/ux_baseline.mjs --origin https://HOST --out DIR
 *        [--samples 5] [--browsers chromium-desktop,webkit-ios-emulated] [--dist apps/web/dist]
 *        [--max-seconds 900] [--dry-run] [--loads-only]
 *
 * --loads-only leaves out the seven timed interactions, whose controls belong to the page before phase 4, and writes
 * DIR/loads.json: page loads, frame rate and accessibility only.
 * Writes DIR/baseline.json (only when every measurement succeeded and it matches baseline.schema.json) and
 * DIR/raw/*.json. A run with any failed measurement writes DIR/baseline.failed.json instead and exits 1.
 * A load fails without a tile request, or when a same-origin request answers 429 or 5xx, breaks or never finishes; an
 * interaction or gesture fails on a 429 or 5xx. After any 429, or a failed first cold load, the rest of that browser's
 * measurements are skipped and marked failed.
 * Exit: 0 recorded, 1 a measurement failed, 2 refused or invalid, 3 browser/time-limit failure.
 * Each load's request list carries, per request: path (no query string; UUIDs replaced by :id), start_ms, duration_ms,
 * transfer_bytes, from_cache, content_type, content_encoding and body_bytes (the encoded size on the wire). A full
 * successful run also writes report.json, the same document, which `liquid_glass_ux.py phase3 --report` reads.
 * maplibre_load_ms is the time of the page's own `map_load` log line, null when it logs none.
 * Never records IP addresses, response bodies, cookies or tokens. Playwright, its browsers and axe-core come from the
 * pinned tests/e2e package and are loaded only when really recording.
 */
import {execFileSync} from 'node:child_process';
import {existsSync,mkdirSync,mkdtempSync,readdirSync,readFileSync,realpathSync,rmSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import os from 'node:os';
import {isAbsolute,join,relative,resolve,sep} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {gzipSync} from 'node:zlib';

export const ROOT=fileURLToPath(new URL('../../',import.meta.url));
const SCHEMA=join(ROOT,'docs/implementation-plan/LiquidGlassMapsUX/Phase1_Inventory/baseline.schema.json');

/** Mirrors tests/e2e/playwright.config.ts (tests/map/ux-baseline.test.mjs fails when they differ). */
export const SHARED_USE={headless:true,viewport:{width:1280,height:1000},locale:'en-US',timezoneId:'Asia/Kolkata'};
export const PROJECTS={
  'chromium-desktop':{device:null,use:{browserName:'chromium',channel:'chromium',launchOptions:{chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader']}}},
  'webkit-ios-emulated':{device:'iPhone 13',use:{browserName:'webkit'}},
};
const DESKTOP='chromium-desktop';
/** The test project draws with SwiftShader, on the CPU, which says nothing about a user's frame rate. Gestures therefore
 * run in the same browser build with its default graphics, and a software renderer fails them. */
export const GRAPHICS={channel:'chromium',chromiumSandbox:true,args:[]};
export const softwareRenderer=name=>/swiftshader|llvmpipe|software|unavailable/i.test(name);
/** Page loads run with default graphics too: in a new profile SwiftShader blocks the page for up to 2 s while WebGL starts.
 * The phase 1 baseline loaded the page with SwiftShader. */
export function visitorLaunch(name){
  const {channel,launchOptions={}}=PROJECTS[name].use;
  return {headless:true,...(name===DESKTOP?GRAPHICS:{...(channel?{channel}:{}),...launchOptions})};
}
export const judgeRenderer=(name,used,measured)=>name===DESKTOP&&softwareRenderer(used)?{...measured,ok:false,message:'software renderer: '+used}:measured;

/** Every input the run types into the site. Bengaluru points: the staging route journey's pair, address nodes from
 * config/deploy/national-search-corpus.json, and Koramangala to Silk Board on public roads. Long distance: config/deploy/national-services.json interstate. */
export const INTERACTIONS=[
  {id:'search_submit',kind:'search',query:'MG Road, Bengaluru'},
  {id:'reverse_lookup',kind:'reverse',point:['77.6086452','12.9752131']},
  {id:'pin_lookup',kind:'pin',pin:'560001'},
  {id:'directions_bengaluru_short',kind:'directions',stops:[['77.592','12.97'],['77.608','12.97']]},
  {id:'directions_bengaluru_central',kind:'directions',stops:[['77.6086452','12.9752131'],['77.6392134','12.9648993']]},
  {id:'directions_bengaluru_south',kind:'directions',stops:[['77.6226','12.9346'],['77.623','12.9172']]},
  {id:'directions_delhi_bengaluru',kind:'directions',stops:[['77.21561026','28.62951652'],['77.5857517','12.9235041']]},
];
export const READY='Streets map ready.';
export const COMPARABILITY='Timings and frame figures are comparable only between runs on the same machine, WebGL renderer, browser builds and network path.';
const LOAD_REASON='The page logged no map_load line, so the map load event was not observed.';
const LIMITS={ready:45000,outcome:30000,action:6000,navigation:45000};

/** A URL path as recorded: no query or fragment (the caller passes a pathname), and no UUID, which may name a person's thing. */
export const safePath=pathname=>pathname.replace(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi,':id');
/** What one finished request transferred. A cache answer has no body size on the wire. */
export async function transferred(request,engine){
  const response=await request.response(),sizes=await request.sizes();
  // A cache answer: Chromium reports a negative body size; WebKit reports no server connection.
  const from_cache=engine==='chromium'?sizes.responseBodySize<0:(await response.serverAddr())===null;
  const [type,encoding]=await Promise.all([response.headerValue('content-type'),response.headerValue('content-encoding')]);
  return {from_cache,transfer_bytes:from_cache?0:Math.max(0,sizes.responseHeadersSize)+Math.max(0,sizes.responseBodySize),
    content_type:type?type.split(';')[0].trim().toLowerCase():null,content_encoding:encoding||null,
    body_bytes:from_cache?null:Math.max(0,sizes.responseBodySize)};
}
/** One request of the list. The content fields are left out, not guessed, when the response could not be read. */
export function requestRow({path,same_origin,begun,status,failure,done},zero){
  const start=Math.max(0,(done&&done.timing.startTime>0?done.timing.startTime:begun)-zero);
  const duration=done?Math.max(0,done.timing.responseEnd):null;
  return {path,same_origin,start_ms:start,end_ms:done?start+duration:null,duration_ms:duration,status,failure,
    transfer_bytes:done?.transfer_bytes??null,from_cache:done?.from_cache??null,
    ...(done?.content_type===undefined?{}:{content_type:done.content_type,content_encoding:done.content_encoding,body_bytes:done.body_bytes})};
}
export function median(values){
  if(!values.length)throw Error('median of no values');
  const sorted=[...values].sort((a,b)=>a-b),middle=sorted.length>>1;
  return sorted.length%2?sorted[middle]:(sorted[middle-1]+sorted[middle])/2;
}
/** Median and maximum of one interaction. Any failed sample voids both: none is dropped silently. */
export function summarize(samples){
  const ok=samples.length>0&&samples.every(s=>s.ok);
  return {status:ok?'ok':'failed',samples,median_ms:ok?median(samples.map(s=>s.ms)):null,max_ms:ok?Math.max(...samples.map(s=>s.ms)):null};
}
/** Each request's serial predecessor: the index of the latest-ending request that finished before it started. This is
 * inferred from timing only; it does not prove the later request waited for the earlier one. */
export function serialPredecessors(rows){
  return rows.map((row,i)=>{
    let best=null;
    rows.forEach((other,j)=>{
      if(j===i||other.end_ms===null||other.end_ms>row.start_ms||(other.end_ms===row.start_ms&&other.start_ms>=row.start_ms))return;
      if(best===null||other.end_ms>=rows[best].end_ms)best=j;
    });
    return best;
  });
}
export function frameStats(timestamps){
  const intervals=timestamps.slice(1).map((t,i)=>t-timestamps[i]);
  if(!intervals.length)throw Error('no animation frames were counted');
  const total=intervals.reduce((a,b)=>a+b,0),sorted=[...intervals].sort((a,b)=>a-b);
  return {duration_ms:total,frames:intervals.length,fps:intervals.length/(total/1000),median_frame_ms:median(intervals),p95_frame_ms:sorted[Math.ceil(.95*sorted.length)-1]};
}
const serverError=r=>r.same_origin&&(r.status===429||r.status>=500);
const clientError=r=>r.same_origin&&r.status>=400&&r.status<500&&r.status!==429;
// A request the page itself gave up on (a tile no longer in view) is not the server's failure.
const PAGE_ABORT=/ERR_ABORTED|cancell?ed/i;
const TILE=/\/\d{1,2}\/\d+\/\d+\.(mvt|pbf)$/;
/** Whether one load counts, judged from its request waterfall. A 4xx other than 429 is counted, not failed. */
export function judgeLoad({requests,ready,message}){
  // A 4xx answer whose body the page never read does not finish either; it is already counted.
  const broken=requests.filter(r=>serverError(r)||r.same_origin&&(r.failure?!PAGE_ABORT.test(r.failure):r.end_ms===null&&!clientError(r)));
  const tile=requests.find(r=>TILE.test(r.path));
  const problems=[];
  if(!ready)problems.push(message);
  else if(!tile)problems.push('no tile request: the map reported ready without map data');
  if(broken.length)problems.push(`${broken.length} request(s) failed: `+broken.slice(0,5).map(r=>`${r.path} ${serverError(r)?r.status:r.failure?sanitize(r.failure):'unfinished'}`).join(', '));
  return {ok:!problems.length,message:problems.join('; ')||'ready',first_tile_request_ms:tile?tile.start_ms:null,client_error_responses:requests.filter(clientError).length};
}
/** A sample or gesture during which the site answered 429 or 5xx does not count. */
export function judgeSample(result,responses){
  const bad=responses.filter(serverError);
  if(!bad.length)return result;
  return {...result,ok:false,message:sanitize('server error during the measurement: '+bad.slice(0,5).map(r=>`${r.path} ${r.status}`).join(', '))};
}
/** Stops measuring a browser against a site that is struggling; `reason` marks everything not run. */
export function breaker(){
  let reason=null;
  return {
    get reason(){return reason;},
    response(r){if(r.same_origin&&r.status===429)reason??='skipped after a 429 response';},
    firstCold(load){if(!load.ok)reason??='skipped after the first load failed';},
  };
}
export function checkOrigin(value){
  let url;try{url=new URL(value);}catch{throw Error('--origin must be an https origin, or http on 127.0.0.1 or localhost');}
  const local=['127.0.0.1','localhost'].includes(url.hostname);
  const literalAddress=/^[0-9.]+$/.test(url.hostname)||url.hostname.startsWith('[');
  if(!(url.protocol==='https:'&&!literalAddress||url.protocol==='http:'&&local)||url.username||url.password||url.search||url.hash||url.pathname!=='/')
    throw Error('--origin must be an https origin, or http on 127.0.0.1 or localhost');
  return url.origin;
}
/** Visible or thrown text with addresses removed, one line, bounded. */
export function sanitize(text){
  return String(text).split('\n')[0].replace(/\b(?:https?|wss?|blob):\S+/g,'<url>').replace(/\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b/g,'<address>').replace(/\[[0-9a-f:]+\](?::\d+)?/gi,'<address>').slice(0,300);
}
export function failures(document){
  const found=[];
  for(const [name,browser] of Object.entries(document.browsers)){
    for(const phase of ['cold','warm'])browser.startup[phase].forEach((load,i)=>{if(!load.ok)found.push(`${name} ${phase} load ${i+1}: ${load.message}`);});
    for(const [id,result] of Object.entries(browser.interactions))result.samples.forEach((s,i)=>{if(!s.ok)found.push(`${name} ${id} run ${i+1}: ${s.message}`);});
    if(!browser.accessibility.ok)found.push(`${name} accessibility: ${browser.accessibility.message}`);
  }
  for(const [gesture,result] of Object.entries(document.frame_rate?.gestures??{}))if(!result.ok)found.push(`frame rate ${gesture}: ${result.message}`);
  return found;
}
/** Validates with the pinned ajv. A run limited to some browsers requires only those. */
export function validate(document,browsers=Object.keys(PROJECTS),schema=JSON.parse(readFileSync(SCHEMA,'utf8'))){
  const narrowed=structuredClone(schema);
  narrowed.properties.browsers.required=browsers;
  if(!browsers.includes(DESKTOP))narrowed.properties.frame_rate={type:'null'};
  const Ajv=createRequire(join(ROOT,'apps/web/package.json'))('ajv/dist/2020.js');
  const check=new Ajv({strict:false,allErrors:true}).compile(narrowed);
  return check(document)?[]:check.errors.map(e=>`${e.instancePath||'/'} ${e.message} ${JSON.stringify(e.params)}`);
}
export function bundle(dist){
  const files=readdirSync(dist,{recursive:true}).map(String).filter(f=>/\.(m?js|css)$/.test(f)).sort().map(f=>{
    const body=readFileSync(join(dist,f));
    return {path:f.split(sep).join('/'),raw_bytes:body.length,gzip_bytes:gzipSync(body).length};
  });
  if(!files.length)throw Error('no built JavaScript or CSS under '+dist+'; build apps/web first');
  const total=pattern=>files.filter(f=>pattern.test(f.path)).reduce((t,f)=>({raw_bytes:t.raw_bytes+f.raw_bytes,gzip_bytes:t.gzip_bytes+f.gzip_bytes}),{raw_bytes:0,gzip_bytes:0});
  const inside=relative(ROOT,dist);
  return {dist:inside&&!inside.startsWith('..')&&!isAbsolute(inside)?inside:'outside the repository',files,totals:{js:total(/\.m?js$/),css:total(/\.css$/)}};
}
export function options(argv){
  const {values}=parseArgs({args:argv,options:{origin:{type:'string'},out:{type:'string'},samples:{type:'string',default:'5'},browsers:{type:'string'},dist:{type:'string'},'max-seconds':{type:'string',default:'900'},'dry-run':{type:'boolean',default:false},'loads-only':{type:'boolean',default:false}}});
  if(!values.origin||!values.out)throw Error('--origin and --out are required');
  const samples=Number(values.samples),maxSeconds=Number(values['max-seconds']);
  if(!Number.isInteger(samples)||samples<1||samples>10)throw Error('--samples must be an integer from 1 to 10');
  if(!Number.isFinite(maxSeconds)||maxSeconds<=0||maxSeconds>3600)throw Error('--max-seconds must be above 0 and at most 3600');
  const browsers=values.browsers?[...new Set(values.browsers.split(','))]:Object.keys(PROJECTS);
  for(const name of browsers)if(!Object.hasOwn(PROJECTS,name))throw Error('unknown browser '+name+'; choose from '+Object.keys(PROJECTS).join(', '));
  return {origin:checkOrigin(values.origin),out:resolve(values.out),samples,browsers,dist:resolve(values.dist??join(ROOT,'apps/web/dist')),maxSeconds,dryRun:values['dry-run'],interactions:values['loads-only']?[]:INTERACTIONS};
}
export function plan(o){
  return {origin:o.origin,out:o.out,samples:o.samples,browsers:o.browsers,max_seconds:o.maxSeconds,
    per_browser:[`${o.samples} cold loads in fresh contexts, each followed by one warm load`,'axe-core on the home view',`${o.samples} runs of each of ${o.interactions.length} interactions`],
    frame_rate:o.browsers.includes(DESKTOP)?'3 s each of pan, zoom and rotate on '+DESKTOP:'not run',interactions:o.interactions,
    output:!o.interactions.length?'loads.json':o.browsers.length===Object.keys(PROJECTS).length?'baseline.json':'baseline.partial.json'};
}

// ---- functions evaluated inside the page
export function watchReady(expected){
  // The page's structured map_load line (docs/development/TELEMETRY.md) is the only sign of MapLibre's load event.
  const info=console.info;
  console.info=function(...args){
    try{const line=JSON.parse(args[0]);if(window.__uxLoadAt===undefined&&line.stage==='map_load'&&!line.error_kind)window.__uxLoadAt=performance.now();}catch{/* not a structured line */}
    return info.apply(this,args);
  };
  const read=()=>{if(window.__uxReadyAt===undefined&&document.querySelector('[role="status"][aria-label="Map status"]')?.textContent===expected)window.__uxReadyAt=performance.now();};
  new MutationObserver(read).observe(document,{subtree:true,childList:true,characterData:true});read();
}
/** Times from the user's click to the frame that shows the settled result. */
function arm({status,progress,success,selector,heading}){
  const text=()=>document.querySelector(`[role="status"][aria-label="${status}"]`)?.textContent??'';
  const before=text();let clicked=null,worked=false;window.__uxOutcome=null;window.__uxWatch?.disconnect();
  window.addEventListener('click',()=>{clicked??=performance.now();},{capture:true,once:true});
  const watch=window.__uxWatch=new MutationObserver(()=>{
    if(clicked===null)return;
    const message=text();
    if(progress.includes(message)){worked=true;return;}
    if(message===before&&!worked)return;
    watch.disconnect();
    const ok=success.some(s=>message.startsWith(s))&&(!selector||!!document.querySelector(selector))&&(!heading||[...document.querySelectorAll('h3')].some(h=>h.textContent===heading));
    requestAnimationFrame(()=>requestAnimationFrame(()=>{window.__uxOutcome={ok,message,ms:performance.now()-clicked};}));
  });
  watch.observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true});
}

// ---- recording
async function until(page,read,timeout,arg){
  const end=Date.now()+timeout;
  for(;;){
    const value=await page.evaluate(read,arg);
    if(value!==null&&value!==undefined&&value!==false)return value;
    if(Date.now()>end)return null;
    await page.waitForTimeout(100);
  }
}
const statusText=(page,name)=>page.evaluate(n=>document.querySelector(`[role="status"][aria-label="${n}"]`)?.textContent??null,name).catch(()=>null);
export async function open(page,origin,path='/'){
  await page.goto(origin+path,{waitUntil:'load',timeout:LIMITS.navigation});
  const ready=await until(page,()=>window.__uxReadyAt,LIMITS.ready);
  if(ready===null)throw Error('map not ready: '+(await statusText(page,'Map status')??'no "Map status" on the page'));
  return ready;
}
/** Waits for the requests that are open now, so one that has just begun (the page checks its session every 5 s) is not taken
 * for one that hangs. False when some never ended. */
export async function answeredAll(rows,sleep,limit=15000,step=50){
  const open=()=>rows.some(r=>!r.done&&!r.failure);
  for(let waited=0;open()&&waited<limit;waited+=step)await sleep(step);
  return !open();
}
/** One load's timings and request waterfall. Uses no request interception, which would disable the HTTP cache. */
async function load(context,page,origin,engine){
  const seen=new Map(),pending=[];
  const started=r=>{const url=new URL(r.url());if(/^https?:$/.test(url.protocol))seen.set(r,{path:safePath(url.pathname),same_origin:url.origin===origin,begun:Date.now(),status:null,failure:null,done:null});};
  const answered=response=>{const row=seen.get(response.request());if(row)row.status=response.status();};
  const failed=r=>{const row=seen.get(r);if(row)row.failure=sanitize(r.failure()?.errorText??'failed');};
  const finished=r=>{const row=seen.get(r);if(!row)return;const done=row.done={timing:r.timing(),from_cache:null,transfer_bytes:null};
    pending.push(transferred(r,engine).then(found=>{Object.assign(done,found);}).catch(()=>{}));};
  const events=[['request',started],['response',answered],['requestfailed',failed],['requestfinished',finished]];
  for(const [name,handler] of events)context.on(name,handler);
  let ready=null,message='ready';
  try{
    try{ready=await open(page,origin);}catch(e){message=sanitize(e.message);}
    await page.waitForLoadState('networkidle',{timeout:15000}).catch(()=>{});
    context.off('request',started);
    await answeredAll([...seen.values()],ms=>page.waitForTimeout(ms));
    await Promise.all(pending);
  }finally{for(const [name,handler] of events)context.off(name,handler);}
  const navigation=await page.evaluate(()=>{const n=performance.getEntriesByType('navigation')[0];return n?{origin:performance.timeOrigin,response_start_ms:n.responseStart,response_end_ms:n.responseEnd,dom_content_loaded_ms:n.domContentLoadedEventEnd,load_event_end_ms:n.loadEventEnd,transfer_bytes:n.transferSize}:null;}).catch(()=>null);
  const zero=navigation?.origin??Math.min(...[...seen.values()].map(r=>r.begun));
  const rows=[...seen.values()].map(r=>requestRow(r,zero)).sort((a,b)=>a.start_ms-b.start_ms);
  serialPredecessors(rows).forEach((p,i)=>{rows[i].predecessor=p;});
  if(navigation)delete navigation.origin;
  const verdict=judgeLoad({requests:rows,ready:ready!==null&&navigation!==null,message});
  const loaded=await page.evaluate(()=>window.__uxLoadAt??null).catch(()=>null);
  return {...verdict,navigation,map_ready_ms:ready,maplibre_load_ms:loaded,maplibre_load_reason:loaded===null?LOAD_REASON:null,requests:rows};
}
const skippedLoad=reason=>({ok:false,message:reason,client_error_responses:0,first_tile_request_ms:null,navigation:null,map_ready_ms:null,maplibre_load_ms:null,maplibre_load_reason:LOAD_REASON,requests:[]});
const skippedGesture=message=>({ok:false,message,duration_ms:0,frames:0,fps:0,median_frame_ms:0,p95_frame_ms:0});
export const mapSettled=page=>until(page,expected=>document.querySelector('[role="status"][aria-label="Map status"]')?.textContent===expected,10000,READY);
export const answer=(response,origin)=>{const url=new URL(response.url());return {path:url.pathname,same_origin:url.origin===origin,status:response.status()};};
/** Collects the site's answers while `work` runs, including requests the map worker makes. */
export async function during(context,origin,work){
  const seen=[],note=response=>seen.push(answer(response,origin));
  context.on('response',note);
  try{return [await work(),seen];}finally{context.off('response',note);}
}
async function prepare(page,item){
  const field=name=>page.getByLabel(name,{exact:true}),button=name=>page.getByRole('button',{name,exact:true});
  if(item.kind==='search'){
    await button('Clear search').click();await field('Place, address, PIN or coordinate').fill(item.query);
    return {button:button('Search places'),watch:{status:'Search status',progress:['Searching…'],success:['Choose a source result'],selector:'[aria-label="Search results"] li'}};
  }
  if(item.kind==='reverse'){
    if(!await field('Search longitude').isVisible())await page.getByText('Reverse lookup and nearby places',{exact:true}).click();
    await button('Clear search').click();await field('Search longitude').fill(item.point[0]);await field('Search latitude').fill(item.point[1]);
    return {button:button('Reverse lookup'),watch:{status:'Search status',progress:['Searching…'],success:['Choose a source result'],selector:'[aria-label="Search results"] li'}};
  }
  if(item.kind==='pin'){
    await field('Indian PIN').fill(item.pin);
    return {button:button('Search PIN'),watch:{status:'Postal status',progress:['Loading postal boundary and neighbours…'],heading:'PIN '+item.pin,
      success:['Postal boundary and exact neighbours loaded.','No exact neighbours in this complete postal release.','Postal coverage is incomplete.']}};
  }
  const region=page.getByRole('region',{name:'Directions',exact:true});
  await region.getByRole('button',{name:'Clear route',exact:true}).click();
  for(const [i,[lon,lat]] of item.stops.entries()){await field(`Stop ${i+1} longitude`).fill(lon);await field(`Stop ${i+1} latitude`).fill(lat);}
  return {button:region.getByRole('button',{name:'Calculate directions',exact:true}),watch:{status:'Directions status',progress:['Checking routing availability…','Calculating directions…'],success:['Directions ready.'],selector:'[aria-label="Selected route summary"]'}};
}
async function measure(page,item,ready){
  let status;
  try{
    if(ready)await mapSettled(page);
    const {button,watch}=await prepare(page,item);status=watch.status;
    await page.evaluate(arm,watch);
    await button.click();
    const outcome=await until(page,()=>window.__uxOutcome,LIMITS.outcome);
    if(!outcome)return {ok:false,ms:null,message:sanitize('no result in time: '+(await statusText(page,status)??'no status on the page'))};
    // The camera moves to the result and asks for tiles after the panel has answered; watch those answers too.
    await page.waitForTimeout(500);if(ready)await mapSettled(page);
    return {ok:outcome.ok,ms:outcome.ok?outcome.ms:null,message:sanitize(outcome.message)};
  }catch(e){
    const names={search:'Search status',reverse:'Search status',pin:'Postal status',directions:'Directions status'};
    return {ok:false,ms:null,message:sanitize(`control unavailable (${await statusText(page,names[item.kind])??'no status on the page'}): ${e.message}`)};
  }
}
async function accessibility(page,source){
  try{
    // page.evaluate runs the source over the debugging protocol, so the site's script-src policy stays enforced.
    await page.evaluate(source);
    const found=await page.evaluate(async()=>(await window.axe.run(document,{resultTypes:['violations']})).violations.map(v=>({rule:v.id,impact:v.impact??'unknown',nodes:v.nodes.length})));
    return {ok:true,message:'analysed',violations:found.sort((a,b)=>a.rule.localeCompare(b.rule))};
  }catch(e){return {ok:false,message:sanitize(e.message),violations:[]};}
}
// Each gesture starts at the map centre; `reach` keeps the pointer inside the map on the narrowest viewport.
export const GESTURES={
  async pan(page,x,y,part,reach){if(part===0){await page.mouse.move(x,y);await page.mouse.down();}else if(part===1)await page.mouse.up();else await page.mouse.move(x+reach*part,y+reach/2*Math.sin(part*Math.PI*4));},
  async zoom(page,x,y,part){if(part===0)await page.mouse.move(x,y);else if(part<1)await page.mouse.wheel(0,part<2/3?-30:30);},
  async rotate(page,x,y,part,reach){if(part===0){await page.mouse.move(x,y);await page.mouse.down({button:'right'});}else if(part===1)await page.mouse.up({button:'right'});else await page.mouse.move(x+reach*part,y);},
};
export async function gesture(page,name,raw){
  try{
    const box=await page.getByLabel('Interactive public map',{exact:true}).boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2,reach=Math.min(box.width,box.height)*.35,view=()=>page.evaluate(()=>document.querySelector('[aria-label="Map view"]')?.textContent??null);
    const before=await view();
    await page.evaluate(()=>{const seen=window.__uxFrames=[];const tick=t=>{if(window.__uxFrames!==seen)return;seen.push(t);requestAnimationFrame(tick);};requestAnimationFrame(tick);});
    await GESTURES[name](page,x,y,0,reach);
    const start=Date.now();
    for(let part=(Date.now()-start)/3000;part<1;part=(Date.now()-start)/3000){if(part>0)await GESTURES[name](page,x,y,part,reach);await page.waitForTimeout(16);}
    const frames=await page.evaluate(()=>{const seen=window.__uxFrames;window.__uxFrames=null;return seen;});
    await GESTURES[name](page,x,y,1,reach);
    raw[`frames-${name}.json`]=frames;
    const moved=await until(page,old=>document.querySelector('[aria-label="Map view"]')?.textContent!==old,8000,before);
    await mapSettled(page);
    return {ok:!!moved,message:moved?'measured':'the map view did not change',...frameStats(frames)};
  }catch(e){return skippedGesture(sanitize(e.message));}
}
export const renderer=page=>page.evaluate(()=>{const gl=document.createElement('canvas').getContext('webgl2');if(!gl)return 'WebGL unavailable';const info=gl.getExtension('WEBGL_debug_renderer_info');return String(gl.getParameter(info?info.UNMASKED_RENDERER_WEBGL:gl.RENDERER));});

export function toolkit(){
  process.env.PLAYWRIGHT_BROWSERS_PATH??=join(ROOT,'.tools/playwright-browsers');
  const need=createRequire(join(ROOT,'tests/e2e/package.json'));
  const pinned=JSON.parse(readFileSync(join(ROOT,'tests/e2e/package.json'),'utf8')).devDependencies;
  for(const name of ['@playwright/test','axe-core'])if(need(name+'/package.json').version!==pinned[name])throw Error(`installed ${name} is not the pinned ${pinned[name]}`);
  return {playwright:need('@playwright/test'),axe:readFileSync(need.resolve('axe-core/axe.min.js'),'utf8'),playwright_version:pinned['@playwright/test'],axe_version:pinned['axe-core']};
}
/** One browser at a time, one page at a time: nothing is requested beyond what the page itself asks for. */
async function collect({origin,browsers,samples,interactions},{opened,log}){
  const tools=toolkit(),result={playwright_version:tools.playwright_version,axe_version:tools.axe_version,browsers:{},frame_rate:null,raw:{}};
  for(const name of browsers){
    const {device,use}=PROJECTS[name],{browserName,channel,launchOptions={}}=use;
    const contextOptions={...SHARED_USE,...(device?tools.playwright.devices[device]:{})};
    delete contextOptions.headless;delete contextOptions.defaultBrowserType;
    const options={headless:true,...(channel?{channel}:{}),...launchOptions},engine=tools.playwright[browserName];
    const browser=await engine.launch(options);
    opened.add(browser);
    const stop=breaker();
    const prepared=async context=>{
      context.setDefaultTimeout(LIMITS.action);
      context.on('response',response=>stop.response(answer(response,origin)));
      const page=await context.newPage();await page.addInitScript(watchReady,READY);
      return {context,page};
    };
    const session=async(from=browser)=>prepared(await from.newContext(contextOptions));
    // A visitor's browser keeps a disk cache. WebKit's throwaway contexts have none, so a warm load there would download
    // everything again; each cold and warm pair gets a new profile on disk instead.
    const visitor=async()=>{
      const profile=mkdtempSync(join(os.tmpdir(),'maps-ux-'));
      const clean=()=>rmSync(profile,{recursive:true,force:true,maxRetries:5});
      try{
        const context=await engine.launchPersistentContext(profile,{...visitorLaunch(name),...contextOptions});opened.add(context);
        const close=async()=>{await context.close();opened.delete(context);clean();};
        return {...await prepared(context),close};
      }catch(error){clean();throw error;}
    };
    const entry={version:browser.version(),viewport:contextOptions.viewport,device_scale_factor:contextOptions.deviceScaleFactor??1,startup:{cold:[],warm:[]},interactions:{},accessibility:null};
    for(let i=0;i<samples;i++){
      const opening=stop.reason?null:await visitor();
      for(const phase of ['cold','warm']){
        let measured;
        if(stop.reason)measured=skippedLoad(stop.reason);
        else{
          log(`${name} ${phase} load ${i+1}/${samples}`);
          if(phase==='warm')await opening.page.goto('about:blank');
          measured=await load(opening.context,opening.page,origin,browserName);
          // Asked after the load: asking first would start WebGL and fill the new profile's shader cache.
          measured=judgeRenderer(name,await renderer(opening.page),measured);
          if(i===0&&phase==='cold')stop.firstCold(measured);
        }
        entry.startup[phase].push(measured);result.raw[`${name}-${phase}-${i+1}.json`]=measured;
      }
      await opening?.close();
    }
    const frameRate=(renderer,gestures)=>({renderer,browser:name,gestures});
    const unmeasured=message=>Object.fromEntries(Object.keys(GESTURES).map(g=>[g,skippedGesture(message)]));
    if(stop.reason){
      entry.accessibility={ok:false,message:stop.reason,violations:[]};
      if(name===DESKTOP)result.frame_rate=frameRate('not measured',unmeasured(stop.reason));
    }else{
      log(`${name} home view`);
      const {context,page}=await session();
      try{
        const [analysed,responses]=await during(context,origin,async()=>{await open(page,origin);return accessibility(page,tools.axe);});
        entry.accessibility=judgeSample(analysed,responses);
        if(name===DESKTOP){
          const graphics=await tools.playwright[browserName].launch({headless:true,...GRAPHICS});opened.add(graphics);
          const drawn=await session(graphics);await open(drawn.page,origin);
          const used=await renderer(drawn.page),frames=result.frame_rate=frameRate(used,{});
          for(const g of Object.keys(GESTURES)){
            const refused=stop.reason??(softwareRenderer(used)?'software renderer: '+used:null);
            if(refused){frames.gestures[g]=skippedGesture(refused);continue;}
            log(`${name} ${g}`);
            const [measured,seen]=await during(drawn.context,origin,()=>gesture(drawn.page,g,result.raw));
            frames.gestures[g]=judgeSample(measured,seen);
          }
          await graphics.close();opened.delete(graphics);
        }
      }catch(e){
        const message=sanitize(e.message);
        // The page never became ready, but what it shows can still be analysed for the record; the run stays failed.
        entry.accessibility={...await accessibility(page,tools.axe),ok:false,message};
        if(name===DESKTOP)result.frame_rate=frameRate(await renderer(page).catch(()=>'unknown'),unmeasured(message));
      }
      await context.close();
    }
    const panels=stop.reason||!interactions.length?null:await session();
    // Without a ready map the panels can still be tried; the load samples already record that failure.
    const ready=panels&&await open(panels.page,origin).then(()=>true,()=>false);
    for(const item of interactions){
      const runs=[];
      for(let i=0;i<samples;i++){
        if(stop.reason){runs.push({ok:false,ms:null,message:stop.reason});continue;}
        log(`${name} ${item.id} ${i+1}/${samples}`);
        const [measured,seen]=await during(panels.context,origin,()=>measure(panels.page,item,ready));
        const judged=judgeSample(measured,seen);
        runs.push(judged.ok?judged:{...judged,ms:null});
      }
      entry.interactions[item.id]=summarize(runs);
    }
    await panels?.context.close();await browser.close();opened.delete(browser);
    result.browsers[name]=entry;
  }
  return result;
}
export function provenance(measured){
  const git=(...args)=>execFileSync('git',args,{cwd:ROOT,encoding:'utf8'}).trim();
  return {git_commit:git('rev-parse','HEAD'),git_dirty:git('status','--porcelain')!=='',generated_at_utc:new Date().toISOString(),
    machine:{platform:process.platform,arch:process.arch,cpu_model:os.cpus()[0]?.model??'unknown',cpu_count:os.cpus().length,memory_bytes:os.totalmem()},
    node_version:process.version,playwright_version:measured.playwright_version,axe_version:measured.axe_version,axe_injection:'page.evaluate(source)'};
}
export async function bounded(seconds,work){
  const opened=new Set();let timer;
  const running=work(opened);running.catch(()=>{});
  try{return await Promise.race([running,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error(`time limit of ${seconds} s reached`)),seconds*1000);})]);}
  finally{clearTimeout(timer);await Promise.all([...opened].map(b=>b.close().catch(()=>{})));}
}
export async function main(argv,{record=collect,write=console.log}={}){
  let o,built;
  try{
    o=options(argv);
    if(o.dryRun){write(JSON.stringify({dry_run:true,...plan(o)},null,2));return 0;}
    built=bundle(o.dist);
  }catch(e){write(e.message);return 2;}
  let measured;
  try{measured=await bounded(o.maxSeconds,opened=>record(o,{opened,log:line=>process.stderr.write(line+'\n')}));}
  catch(e){write('recording stopped: '+sanitize(e.message));return 3;}
  const document={schema_version:1,origin:o.origin,samples:o.samples,provenance:provenance(measured),comparability:COMPARABILITY,
    inputs:o.interactions,browsers:measured.browsers,frame_rate:measured.frame_rate,bundle:built};
  mkdirSync(join(o.out,'raw'),{recursive:true});
  const save=(name,value)=>writeFileSync(join(o.out,name),JSON.stringify(value,null,1)+'\n');
  for(const [name,value] of Object.entries(measured.raw??{}))save(join('raw',name),value);
  const found=failures(document),partial=o.browsers.length!==Object.keys(PROJECTS).length;
  if(found.length){
    save('baseline.failed.json',document);
    write(`FAILED: ${found.length} measurement(s); wrote ${join(o.out,'baseline.failed.json')} and no baseline\n`+found.join('\n'));
    return 1;
  }
  if(!o.interactions.length){save('loads.json',document);write('wrote '+join(o.out,'loads.json'));return 0;}
  const errors=validate(document,o.browsers);
  if(errors.length){save('baseline.failed.json',document);write('baseline does not match its schema:\n'+errors.slice(0,20).join('\n'));return 2;}
  const name=partial?'baseline.partial.json':'baseline.json';
  save(name,document);
  if(!partial)save('report.json',document);
  write('wrote '+join(o.out,name));
  return 0;
}
if(process.argv[1]&&existsSync(process.argv[1])&&import.meta.url===pathToFileURL(realpathSync(process.argv[1])).href)
  process.exitCode=await main(process.argv.slice(2));
