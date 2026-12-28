#!/usr/bin/env node
/** Measures the map's frame rate while it holds 200 places (MapExperience phase 2: at least 55 frames a second).
 *
 *   node scripts/testing/places_frame_rate.mjs --origin https://HOST --out DIR [--rounds 3] [--max-seconds 1200]
 *
 * Desktop Chromium with its default graphics, gestures and frame counting of ux_baseline.mjs. Every gesture starts on a
 * freshly opened page over central Bengaluru, once the page's own places answer has come. Cases:
 *   control      zoom 14, no filter: the same view without our places
 *   food         zoom 14, the Food filter: most of the 200 places are on the screen
 *   everything   zoom 15, no filter: places of all groups
 *   food-slow    as food, with the page's processor time cut to a quarter; for information, never judged
 * The judged cases run --rounds times, the other two once. Runs follow each other: two at once would slow each other.
 * A run counts only with 200 places held and no 429 or 5xx. The browser draws at most 60 frames a second.
 * "Held" is what the answer gave the map; the map hides icons that would overlap, so fewer are drawn.
 * Writes DIR/places-frame-rate.json, DIR/raw/*.json (frame times) and one screenshot a case. Reads only, signed out.
 * Exit: 0 every judged run is at 55 or more, 1 one is below or was not measured, 2 refused, 3 browser or time limit.
 */
import {existsSync,mkdirSync,realpathSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {COMPARABILITY,GESTURES,GRAPHICS,READY,SHARED_USE,bounded,checkOrigin,during,gesture,judgeSample,mapSettled,open,provenance,renderer,sanitize,softwareRenderer,toolkit,watchReady} from './ux_baseline.mjs';

export const FLOOR=55,PLACES=200,CENTRE=[77.6055,12.9735];
export const CASES=[
  {id:'control',zoom:14,show:null,slowdown:1,places:0,judged:false},
  {id:'food',zoom:14,show:'food',slowdown:1,places:PLACES,judged:true},
  {id:'everything',zoom:15,show:null,slowdown:1,places:PLACES,judged:true},
  {id:'food-slow',zoom:14,show:'food',slowdown:4,places:PLACES,judged:false},
];
export const pathOf=({zoom,show})=>`/?lon=${CENTRE[0]}&lat=${CENTRE[1]}&z=${zoom}${show?'&show='+show:''}`;
/** How many points lie inside a north-up view of `width` by `height` pixels (512-pixel world tiles, as MapLibre). */
export function onScreen(points,[lon,lat],zoom,{width,height}){
  const world=512*2**zoom,x=v=>(v+180)/360*world,y=v=>(1-Math.asinh(Math.tan(v*Math.PI/180))/Math.PI)/2*world;
  return points.filter(p=>Math.abs(x(p[0])-x(lon))<=width/2&&Math.abs(y(p[1])-y(lat))<=height/2).length;
}
/** A run that did not hold the places it was to be measured with is no measurement. */
export const judgeHeld=(run,held,wanted)=>held===wanted?run:{...run,ok:false,message:`${held} places held, not ${wanted}`};
/** The slowest run decides; a run that failed is never dropped. */
export function verdict(runs,cases=CASES){
  const problems=[];
  for(const c of cases)for(const name of Object.keys(GESTURES)){
    const mine=runs.filter(r=>r.case===c.id&&r.gesture===name);
    if(!mine.length)problems.push(`${c.id} ${name}: not measured`);
    for(const r of mine){
      if(!r.ok)problems.push(`${c.id} ${name} round ${r.round}: ${r.message}`);
      else if(c.judged&&r.fps<FLOOR)problems.push(`${c.id} ${name} round ${r.round}: ${r.fps.toFixed(1)} frames a second, below ${FLOOR}`);
    }
  }
  return {passed:!problems.length,problems};
}
export function options(argv){
  const {values}=parseArgs({args:argv,options:{origin:{type:'string'},out:{type:'string'},rounds:{type:'string',default:'3'},'max-seconds':{type:'string',default:'1200'}}});
  if(!values.origin||!values.out)throw Error('--origin and --out are required');
  const rounds=Number(values.rounds),maxSeconds=Number(values['max-seconds']);
  if(!Number.isInteger(rounds)||rounds<1||rounds>5)throw Error('--rounds must be an integer from 1 to 5');
  if(!(maxSeconds>0&&maxSeconds<=3600))throw Error('--max-seconds must be above 0 and at most 3600');
  return {origin:checkOrigin(values.origin),out:resolve(values.out),rounds,maxSeconds};
}

/** In the page: the points of its last places answer, from a copy, since Chromium drops a body the page has read. */
function keepPlaces(){
  const original=window.fetch.bind(window);
  window.fetch=async(...args)=>{
    const response=await original(...args);
    if(response.ok&&new URL(response.url||location.href).pathname.endsWith('/places'))void response.clone().json().then(b=>{window.__places=b.places.map(p=>p.point);});
    return response;
  };
}
async function one(context,{origin,out,raw},c,name,round){
  const page=await context.newPage();
  try{
    await page.addInitScript(watchReady,READY);
    await page.addInitScript(keepPlaces);
    if(c.slowdown>1)await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate',{rate:c.slowdown});
    let held=0,visible=0;
    const [measured,seen]=await during(context,origin,async()=>{
      await open(page,origin,pathOf(c));
      if(c.places)await page.waitForFunction(()=>window.__places,null,{timeout:15000});
      await mapSettled(page);await page.waitForTimeout(1500);
      const points=await page.evaluate(()=>window.__places??[]);held=points.length;visible=onScreen(points,CENTRE,c.zoom,SHARED_USE.viewport);
      if(round===1&&name==='pan')await page.screenshot({path:join(out,c.id+'.png')});
      const frames={},result=await gesture(page,name,frames);
      raw[`${c.id}-${name}-${round}.json`]=Object.values(frames)[0]??[];
      return result;
    });
    return {case:c.id,gesture:name,round,places_held:held,places_in_view:visible,...judgeHeld(judgeSample(measured,seen),held,c.places)};
  }catch(e){return {case:c.id,gesture:name,round,ok:false,message:sanitize(e.message)};}
  finally{await page.close();}
}
async function collect(o,opened){
  const tools=toolkit(),browser=await tools.playwright.chromium.launch({headless:true,...GRAPHICS});opened.add(browser);
  const {headless,...use}=SHARED_USE,context=await browser.newContext(use);context.setDefaultTimeout(6000);
  const probe=await context.newPage(),used=await renderer(probe);await probe.close();
  if(softwareRenderer(used))throw Error('software renderer: '+used);
  const runs=[],raw={};
  for(let round=1;round<=o.rounds;round++)for(const c of CASES)if(c.judged||round===1)for(const name of Object.keys(GESTURES)){
    const run=await one(context,{...o,raw},c,name,round);runs.push(run);
    process.stderr.write(`${c.id} ${name} ${round}: ${run.ok?`${run.fps.toFixed(1)} fps, p95 ${run.p95_frame_ms.toFixed(1)} ms, ${run.places_held} held, ${run.places_in_view} in view`:'FAILED '+run.message}\n`);
    if(/ 429/.test(run.message))return {used,runs,raw,tools,version:browser.version()};
  }
  return {used,runs,raw,tools,version:browser.version()};
}
export async function main(argv){
  let o;try{o=options(argv);}catch(e){console.log(e.message);return 2;}
  mkdirSync(join(o.out,'raw'),{recursive:true});
  let found;try{found=await bounded(o.maxSeconds,opened=>collect(o,opened));}
  catch(e){console.log('measurement stopped: '+sanitize(e.message));return 3;}
  const save=(name,value)=>writeFileSync(join(o.out,name),JSON.stringify(value,null,1)+'\n'),judged=verdict(found.runs);
  for(const [name,value] of Object.entries(found.raw))save(join('raw',name),value);
  save('places-frame-rate.json',{schema_version:1,origin:o.origin,floor_fps:FLOOR,centre:CENTRE,viewport:SHARED_USE.viewport,cases:CASES,...judged,
    renderer:found.used,browser:found.version,provenance:provenance(found.tools),comparability:COMPARABILITY,runs:found.runs});
  console.log(judged.passed?'PASSED':'FAILED\n'+judged.problems.join('\n'));
  return judged.passed?0:1;
}
if(process.argv[1]&&existsSync(process.argv[1])&&import.meta.url===pathToFileURL(realpathSync(process.argv[1])).href)
  process.exitCode=await main(process.argv.slice(2));
