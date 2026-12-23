// The UX baseline recorder's pure parts. No browser, network or tests/e2e installation: ajv and vite come from apps/web.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,readFileSync,writeFileSync,existsSync,rmSync} from 'node:fs';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {parseSync} from '../../apps/web/node_modules/vite/dist/node/index.js';
import {INTERACTIONS,PROJECTS,SHARED_USE,answeredAll,breaker,bundle,judgeLoad,judgeSample,checkOrigin,failures,frameStats,main,median,options,requestRow,safePath,sanitize,serialPredecessors,softwareRenderer,judgeRenderer,visitorLaunch,summarize,transferred,validate} from '../../scripts/testing/ux_baseline.mjs';

const root=mkdtempSync(join(tmpdir(),'ux-baseline-'));
process.on('exit',()=>rmSync(root,{recursive:true,force:true}));
const dist=join(root,'dist');mkdirSync(join(dist,'assets'),{recursive:true});
writeFileSync(join(dist,'assets/app.js'),'x'.repeat(1000));writeFileSync(join(dist,'assets/app.css'),'a{}');writeFileSync(join(dist,'index.html'),'<p>');

const load=()=>({ok:true,message:'ready',navigation:{response_start_ms:1,response_end_ms:2,dom_content_loaded_ms:3,load_event_end_ms:4,transfer_bytes:5},first_tile_request_ms:6,client_error_responses:0,map_ready_ms:7,maplibre_load_ms:null,maplibre_load_reason:'not observable',requests:[{path:'/',same_origin:true,failure:null,start_ms:0,end_ms:1,status:200,transfer_bytes:5,from_cache:false,predecessor:null}]});
const gesture={ok:true,message:'measured',duration_ms:3000,frames:90,fps:30,median_frame_ms:33,p95_frame_ms:40};
function measured(samples,browsers=Object.keys(PROJECTS)){
  const many=make=>Array.from({length:samples},make);
  const browser=()=>({version:'1.0',viewport:{width:390,height:664},device_scale_factor:3,startup:{cold:many(load),warm:many(load)},
    interactions:Object.fromEntries(INTERACTIONS.map(i=>[i.id,summarize(many(()=>({ok:true,ms:10,message:'done'})))])),
    accessibility:{ok:true,message:'analysed',violations:[{rule:'label',impact:'serious',nodes:2}]}});
  return {playwright_version:'1.64.1',axe_version:'4.14.1',raw:{},browsers:Object.fromEntries(browsers.map(b=>[b,browser()])),
    frame_rate:browsers.includes('chromium-desktop')?{renderer:'software',browser:'chromium-desktop',gestures:{pan:{...gesture},zoom:{...gesture},rotate:{...gesture}}}:null};
}
let run=0;
async function record(value,extra=[],see=()=>{}){
  const out=join(root,'out'+run++),lines=[];
  const code=await main(['--origin','http://127.0.0.1:1','--out',out,'--samples','2','--dist',dist,...extra],{record:async o=>{see(o);return value;},write:l=>lines.push(l)});
  const read=name=>existsSync(join(out,name))?JSON.parse(readFileSync(join(out,name),'utf8')):null;
  return {code,out,read,text:lines.join('\n')};
}
const good=(await record(measured(2))).read('baseline.json');

test('median takes the middle value and summaries keep the maximum',()=>{
  assert.equal(median([9,1,2]),2);
  assert.equal(median([1,2,4,100]),3);
  const result=summarize([10,11,90].map(ms=>({ok:true,ms,message:'done'})));
  assert.deepEqual([result.status,result.median_ms,result.max_ms],['ok',11,90]);
});
test('a failed sample voids the median instead of being dropped',()=>{
  const result=summarize([{ok:true,ms:10,message:'done'},{ok:false,ms:null,message:'unavailable'}]);
  assert.deepEqual([result.status,result.median_ms,result.max_ms,result.samples.length],['failed',null,null,2]);
});
test('serial predecessor is the latest request that ended before the start',()=>{
  const rows=[[0,10],[2,5],[11,30],[12,null],[31,40],[10,10]].map(([start_ms,end_ms])=>({start_ms,end_ms}));
  assert.deepEqual(serialPredecessors(rows),[null,null,5,5,2,0]);
});
test('frame statistics come from the frame intervals',()=>{
  const stats=frameStats([0,10,20,30,130]);
  assert.deepEqual([stats.frames,stats.duration_ms,stats.median_frame_ms,stats.p95_frame_ms],[4,130,10,100]);
  assert.throws(()=>frameStats([1]),/no animation frames/);
});
test('only https or loopback http origins are accepted',()=>{
  assert.equal(checkOrigin('https://maps.example.test/'),'https://maps.example.test');
  assert.equal(checkOrigin('http://127.0.0.1:8080'),'http://127.0.0.1:8080');
  assert.equal(checkOrigin('http://localhost:8080'),'http://localhost:8080');
  for(const bad of ['http://maps.example.test','http://127.0.0.1.example.test','https://10.0.0.1','https://u:p@maps.example.test','https://maps.example.test/path','https://maps.example.test/?a=1','file:///tmp','nonsense'])
    assert.throws(()=>checkOrigin(bad),/--origin/,bad);
});
test('options refuse unknown browsers and sample counts outside the schema',()=>{
  const base=['--origin','http://localhost:1','--out',root];
  assert.equal(options(base).samples,5);
  assert.throws(()=>options([...base,'--browsers','firefox-desktop']),/unknown browser/);
  for(const n of ['0','11','1.5'])assert.throws(()=>options([...base,'--samples',n]),/--samples/);
});
test('messages lose urls and addresses',()=>{
  assert.equal(sanitize('net::ERR at http://127.0.0.1:9/a?q=1 from 10.1.2.3:443\ncall log'),'net::ERR at <url> from <address>');
});
test('the bundle lists built JavaScript and CSS with raw and gzip bytes',()=>{
  const result=bundle(dist);
  assert.deepEqual(result.files.map(f=>[f.path,f.raw_bytes]),[['assets/app.css',3],['assets/app.js',1000]]);
  assert.ok(result.totals.js.gzip_bytes>0&&result.totals.js.gzip_bytes<1000);
});
test('a complete recording is written and matches the schema',()=>{
  assert.deepEqual(validate(good),[]);
});
const rejects=[
  ['a missing browser',d=>{delete d.browsers['webkit-ios-emulated'];}],
  ['a missing cold sample',d=>{d.browsers['chromium-desktop'].startup.cold=[];}],
  ['a missing warm load',d=>{delete d.browsers['chromium-desktop'].startup.warm;}],
  ['a wrong startup sample count',d=>{d.browsers['webkit-ios-emulated'].startup.warm.pop();}],
  ['a wrong interaction sample count',d=>{d.browsers['chromium-desktop'].interactions.pin_lookup.samples.pop();}],
  ['a missing interaction',d=>{delete d.browsers['chromium-desktop'].interactions.pin_lookup;}],
  ['an extra property',d=>{d.browsers['chromium-desktop'].cookies=[];}],
  ['an extra top-level property',d=>{d.ip='';}],
  ['a load without a tile request',d=>{d.browsers['chromium-desktop'].startup.cold[0].first_tile_request_ms=null;}],
  ['a load without its client-error count',d=>{delete d.browsers['chromium-desktop'].startup.cold[0].client_error_responses;}],
  ['a negative time',d=>{d.browsers['chromium-desktop'].startup.cold[0].map_ready_ms=-1;}],
  ['a failed sample',d=>{d.browsers['chromium-desktop'].interactions.pin_lookup.samples[0].ok=false;}],
  ['a query string in a path',d=>{d.browsers['chromium-desktop'].startup.cold[0].requests[0].path='/a?lon=1';}],
  ['a missing frame rate',d=>{d.frame_rate=null;}],
];
for(const [name,plant] of rejects)test('the schema rejects '+name,()=>{
  const bad=structuredClone(good);plant(bad);
  assert.notDeepEqual(validate(bad),[]);
});
test('a failed interaction exits non-zero, keeps its message and writes no baseline',async()=>{
  const value=measured(2);
  value.browsers['chromium-desktop'].interactions.reverse_lookup=summarize([{ok:true,ms:5,message:'done'},{ok:false,ms:null,message:'Search isn\'t working right now. Try again.'}]);
  const result=await record(value);
  assert.equal(result.code,1);
  assert.match(result.text,/reverse_lookup run 2: Search isn't working/);
  assert.equal(result.read('baseline.json'),null);
  assert.equal(result.read('baseline.failed.json').browsers['chromium-desktop'].interactions.reverse_lookup.median_ms,null);
});
test('a failed load, accessibility run or gesture is a failure too',()=>{
  const value=measured(1);
  value.browsers['chromium-desktop'].startup.warm[0].ok=false;
  value.browsers['webkit-ios-emulated'].accessibility.ok=false;
  value.frame_rate.gestures.zoom.ok=false;
  assert.equal(failures(value).length,3);
});
const request=(path,extra={})=>({path,same_origin:true,start_ms:5,end_ms:9,status:200,failure:null,...extra});
const tile=request('/public/r/tiles/3/5/2.mvt');
const judged=(...extra)=>judgeLoad({requests:[request('/'),tile,...extra],ready:true,message:'ready'});
test('a clean waterfall counts, with page aborts and other origins ignored',()=>{
  const result=judged(request('/a',{end_ms:null,status:null,failure:'net::ERR_ABORTED'}),request('/b',{end_ms:null,status:null,failure:'Load request cancelled'}),
    request('/other',{same_origin:false,status:503}));
  assert.deepEqual(result,{ok:true,message:'ready',first_tile_request_ms:5,client_error_responses:0});
});
test('a load without a tile request fails',()=>{
  const result=judgeLoad({requests:[request('/'),request('/glyphs/0-255.pbf')],ready:true,message:'ready'});
  assert.deepEqual([result.ok,result.first_tile_request_ms],[false,null]);
  assert.match(result.message,/no tile request/);
});
for(const [name,extra,expected] of [
  ['a 429',{status:429},'/x 429'],['a 503',{status:503},'/x 503'],
  ['an unfinished request',{end_ms:null},'/x unfinished'],
  ['a broken connection',{end_ms:null,status:null,failure:'net::ERR_CONNECTION_RESET'},'/x net::ERR_CONNECTION_RESET'],
])test('a load with '+name+' fails and names it',()=>{
  const result=judged(request('/x',extra));
  assert.equal(result.ok,false);
  assert.ok(result.message.includes(expected),result.message);
});
test('a 401 is counted and does not fail the load, even when its body is never read',()=>{
  const result=judged(request('/session',{status:401}),request('/unread',{status:404,end_ms:null}));
  assert.deepEqual([result.ok,result.client_error_responses],[true,2]);
});
test('at most five failed requests are listed',()=>{
  const message=judged(...[1,2,3,4,5,6,7].map(i=>request('/t'+i,{status:500}))).message;
  assert.match(message,/^7 request\(s\) failed/);
  assert.ok(message.includes('/t5 500')&&!message.includes('/t6'),message);
});
test('a 429 or 5xx during a measurement fails it, a 401 does not',()=>{
  const sample={ok:true,ms:4,message:'done'};
  assert.equal(judgeSample(sample,[request('/s',{status:401})]),sample);
  for(const status of [429,502]){
    const result=judgeSample(sample,[request('/s',{status})]);
    assert.equal(result.ok,false);
    assert.ok(result.message.includes('/s '+status),result.message);
  }
});
test('a failed first cold load or any same-origin 429 stops the browser',()=>{
  const failed=breaker();failed.firstCold({ok:true});
  assert.equal(failed.reason,null);
  failed.firstCold({ok:false});
  assert.equal(failed.reason,'skipped after the first load failed');
  const throttled=breaker();throttled.response(request('/s',{status:503}));throttled.response(request('/s',{status:429,same_origin:false}));
  assert.equal(throttled.reason,null);
  throttled.response(request('/s',{status:429}));
  assert.equal(throttled.reason,'skipped after a 429 response');
});
test('a run limited to one browser is written as partial',async()=>{
  const result=await record(measured(2,['webkit-ios-emulated']),['--browsers','webkit-ios-emulated']);
  assert.equal(result.code,0,result.text);
  assert.ok(result.read('baseline.partial.json'));
  assert.equal(result.read('baseline.json'),null);
});
test('a run of page loads only times no interaction and is never written as a baseline',async()=>{
  let asked;const own=measured(2,['chromium-desktop','webkit-ios-emulated']);
  for(const entry of Object.values(own.browsers))entry.interactions={};
  const result=await record(own,['--loads-only'],o=>{asked=o.interactions;});
  assert.equal(result.code,0,result.text);
  assert.deepEqual([asked,result.read('loads.json').inputs,result.read('baseline.json')],[[],[],null]);
});
test('the hard time limit ends the run and closes open browsers',async()=>{
  let closed=false;
  const code=await main(['--origin','http://localhost:1','--out',join(root,'late'),'--dist',dist,'--max-seconds','0.05'],
    {write(){},record:(_,{opened})=>{opened.add({close:async()=>{closed=true;}});return new Promise(()=>{});}});
  assert.deepEqual([code,closed],[3,true]);
});
test('a dry run prints the plan and makes no request',async()=>{
  let hits=0;
  const server=createServer((_,response)=>{hits++;response.end();});
  await new Promise(done=>server.listen(0,'127.0.0.1',done));
  const lines=[];
  try{
    const code=await main(['--origin','http://127.0.0.1:'+server.address().port,'--out',join(root,'dry'),'--dry-run'],
      {write:l=>lines.push(l),record:()=>{throw Error('a dry run must not record');}});
    assert.equal(code,0);
  }finally{await new Promise(done=>server.close(done));}
  assert.equal(hits,0);
  assert.equal(JSON.parse(lines[0]).interactions.length,INTERACTIONS.length);
  assert.equal(existsSync(join(root,'dry')),false);
});

/** A config expression as data; `...devices['X']` becomes the device name. */
function literal(node){
  if(node.type==='Literal')return node.value;
  if(node.type==='ArrayExpression')return node.elements.map(literal);
  if(node.type!=='ObjectExpression')return undefined;
  return Object.fromEntries(node.properties.map(p=>p.type==='SpreadElement'?['device',p.argument.property.value]:[p.key.name??p.key.value,literal(p.value)]));
}
function configured(source){
  const {program,errors}=parseSync('playwright.config.ts',source);
  assert.deepEqual(errors,[]);
  const call=program.body.find(n=>n.type==='ExportDefaultDeclaration').declaration;
  const property=name=>call.arguments[0].properties.find(p=>p.key?.name===name).value;
  const shared=literal(property('use'));
  const projects=Object.fromEntries(literal(property('projects')).map(p=>{const {device=null,...use}=p.use;return [p.name,{device,use}];}));
  return {shared,projects};
}
test('browser projects do not drift from tests/e2e/playwright.config.ts',()=>{
  const source=readFileSync(new URL('../e2e/playwright.config.ts',import.meta.url),'utf8');
  const agrees=text=>{
    const {shared,projects}=configured(text);
    for(const [name,project] of Object.entries(PROJECTS))assert.deepEqual(project,projects[name],name);
    for(const [key,value] of Object.entries(SHARED_USE))assert.deepEqual(value,shared[key],key);
  };
  agrees(source);
  for(const [from,to] of [["devices['iPhone 13']","devices['iPhone 14']"],['--use-angle=swiftshader','--use-angle=metal'],['height:1000','height:900'],["name:'webkit-ios-emulated'","name:'webkit-ios'"]]){
    assert.ok(source.includes(from),from);
    assert.throws(()=>agrees(source.replaceAll(from,to)),assert.AssertionError,from);
  }
});

test('frame rate is refused on a software renderer',()=>{
  for(const name of ['ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (LLVM 10.0.0) (0x0000C0DE)), SwiftShader driver)','llvmpipe (LLVM 15.0.7, 256 bits)','WebGL unavailable'])assert.equal(softwareRenderer(name),true,name);
  for(const name of ['ANGLE (Apple, ANGLE Metal Renderer: Apple M1 Pro, Unspecified Version)','ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0)'])assert.equal(softwareRenderer(name),false,name);
});

test('a request in flight at the end of a load is waited for, and one that hangs is still reported',async()=>{
  const row=()=>({done:null,failure:null});
  const late=row(),broken=row();let slept=0;
  assert.equal(await answeredAll([late,broken],async ms=>{slept+=ms;if(slept===300)late.done={};if(slept===400)broken.failure='net::ERR_FAILED';}),true);
  assert.equal(slept,400);
  slept=0;assert.equal(await answeredAll([{done:{},failure:null},row()],async ms=>{slept+=ms;},1000),false);assert.equal(slept,1000);
  slept=0;assert.equal(await answeredAll([{done:{},failure:null}],async ms=>{slept+=ms;}),true);assert.equal(slept,0);
});

/** A stand-in Playwright request: the body size on the wire, the server address and two response headers. */
const finished=(body,type,encoding,engine='chromium',address=null)=>transferred({sizes:async()=>({responseBodySize:body,responseHeadersSize:100}),
  response:async()=>({serverAddr:async()=>address,headerValue:async name=>name==='content-type'?type:encoding})},engine);
const seen={path:'/a',same_origin:true,begun:1100,status:200,failure:null};

test('a recorded row carries its timing, size and encoding, and the schema accepts it',async()=>{
  const found=await finished(5000,'Application/JSON; charset=utf-8','br');
  const row=requestRow({...seen,done:{timing:{startTime:1200,responseEnd:40},...found}},1000);
  assert.deepEqual(row,{path:'/a',same_origin:true,start_ms:200,end_ms:240,duration_ms:40,status:200,failure:null,
    transfer_bytes:5100,from_cache:false,content_type:'application/json',content_encoding:'br',body_bytes:5000});
  const document=structuredClone(good);
  document.browsers['chromium-desktop'].startup.cold[0].requests=[{...row,predecessor:null}];
  document.browsers['chromium-desktop'].startup.cold[0].maplibre_load_ms=5;
  document.browsers['chromium-desktop'].startup.cold[0].maplibre_load_reason=null;
  assert.deepEqual(validate(document),[]);
});
test('a row whose response was never read leaves the content fields out',()=>{
  const row=requestRow({...seen,done:null},1000);
  assert.ok(!('content_encoding' in row)&&!('body_bytes' in row));
  assert.deepEqual([row.end_ms,row.duration_ms],[null,null]);
});
test('a cache answer has no size on the wire, in either engine',async()=>{
  for(const found of [await finished(-100,'text/css',null),await finished(10,'text/css',null,'webkit',null)])
    assert.deepEqual([found.from_cache,found.transfer_bytes,found.body_bytes,found.content_encoding],[true,0,null,null]);
});
test('a recorded path names nothing of a person',()=>{
  assert.equal(safePath('/api/v1/areas/0f8fad5b-d9cb-469f-a165-70867728950e/x'),'/api/v1/areas/:id/x');
});

test('page loads use default graphics on desktop, and a software renderer fails them',()=>{
  assert.deepEqual(visitorLaunch('chromium-desktop'),{headless:true,channel:'chromium',chromiumSandbox:true,args:[]});
  assert.deepEqual(visitorLaunch('webkit-ios-emulated'),{headless:true});
  const load={ok:true,message:'ready',map_ready_ms:4000};
  const refused=judgeRenderer('chromium-desktop','ANGLE (Google, SwiftShader driver)',load);
  assert.equal(refused.ok,false);assert.match(refused.message,/software renderer/);
  assert.equal(judgeRenderer('chromium-desktop','ANGLE (Apple, ANGLE Metal Renderer: Apple M4)',load),load);
  assert.equal(judgeRenderer('webkit-ios-emulated','Apple GPU',load),load);
});
