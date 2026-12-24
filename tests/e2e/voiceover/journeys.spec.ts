import {test as base} from '@playwright/test';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {inOrder,judge,type Approved} from './phrases';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {Browser,Journey,VoiceOver,network,versions,type BrowserName} from './driver';
const url=process.env.MAPS_ASSET_CLIENT!,out=process.env.MAPS_VOICEOVER_OUT!;
const approved:Approved=JSON.parse(await readFile(new URL('./approved.json',import.meta.url),'utf8'));
const recorded=JSON.parse(await readFile(new URL('../../fixtures/savedroutes/native-directions.json',import.meta.url),'utf8')).find((p:any)=>p.status===200&&p.request.profile==='car'&&p.request.locations.length===2);
const literal=(text:string)=>new RegExp(text.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
const PIN_ANSWER=new RegExp([COPY.search.pinFound,COPY.search.pinNoBoundary,COPY.search.pinObserved].map(text=>literal(text).source).join('|'));
const area=JSON.stringify(JSON.parse(await readFile(new URL('./area.json',import.meta.url),'utf8')));

// VoiceOver runs for one browser's journeys and is stopped when they end or one fails. scripts/compatibility/voiceover.py
// stops it once more after everything, also after Ctrl-C.
const test=base.extend<{journey:Journey},{voice:VoiceOver}>({
 voice:[async({},use)=>{const voice=new VoiceOver();await voice.start();try{await use(voice);}finally{await voice.stop();}},{scope:'worker',timeout:90000}],
 journey:async({voice},use,info)=>{
  const name=info.project.name as BrowserName,browser=new Browser(name),journey=new Journey(voice,browser),from=journey.position,id=`${name}/${info.title.split(':')[0]}`;
  let outcome='failed',failure:string|null=null;
  try{
   await network(true);await browser.open(url);// Only page-load judges the title: in Safari its announcement can give way to the first link before it is read.
   if(id.endsWith('/page-load'))await journey.hears('Page title',/labouffe\W+Maps/,30000);else await voice.listener.expect('Page',/labouffe\W+Maps|Skip to map/,from,30000);
   // VoiceOver goes on to read the page by itself. Give the app time to finish loading, then silence that reading.
   await new Promise(r=>setTimeout(r,8000));await journey.hush();
   await use(journey);
   if(info.errors.length)failure=info.errors[0].message??'failed';else outcome=judge(id,journey.key,approved);
  }catch(e){failure=e instanceof Error?e.message:String(e);throw e;}
  finally{
   await mkdir(out,{recursive:true});
   await writeFile(path.join(out,id.replace('/','-')+'.json'),JSON.stringify({key:id,outcome,failure,...await versions(name),phrases:journey.key,heard:voice.listener.heard.slice(from)},null,2)+'\n');
   await network(true);await browser.close();
  }
 }});

test('page-load: the title is announced and "Skip to map" lands on the map',async({journey:j})=>{
 j.key.push({step:'Skip link',spoken:await j.moveTo('Skip link','findNextLink',/Skip to map(?! tools)/,8)});
 await j.activate();await j.focusIs('Focus after the skip link',/Public map/);
});

// The page's own texts, so a rename there cannot leave these journeys behind. fixture.spec.ts walks the same steps in silence.
const field=literal(LABEL.searchPlacesAddressesPin),picked=literal(COPY.search.pick);

test('search: a place, a PIN and a network failure are spoken without moving focus',async({journey:j})=>{
 await j.moveTo('Search button','findNextControl',literal(LABEL.searchPlacesOrPin),15);await j.activate();
 await j.focusIs('Search field',field);
 await j.type('Twin Stop');await j.enter();await j.hears('Place result',picked);
 await j.focusIs('Focus after the place result',field);
 await j.type('123456');await j.enter();await j.hears('PIN result',PIN_ANSWER);
 await network(false);
 await j.type('Twin Stop');await j.enter();await j.hears('Search with the network off',literal(COPY.search.unavailable));
 await j.focusIs('Focus after the failure',field);
 await network(true);await j.enter();await j.hears('Search with the network back',picked);
});

test('directions: status, summary and instructions are spoken in order',async({journey:j})=>{
 await j.moveTo('Directions button','findNextControl',literal(LABEL.directions),15);await j.activate();
 let from=0;
 for(const [i,name] of [LABEL.from,LABEL.to].entries()){
  const {lon,lat}=recorded.request.locations[i];
  await j.moveTo(`${name} field`,'findNextControl',new RegExp(`\\b${name}\\b`));await j.type(`lonlat:${lon},${lat}`);from=j.position;await j.enter();
 }
 await j.voice.listener.expect('Directions status',literal(LABEL.directionsReady),from,30000);
 // The route's own radio button names it; that its time is only typical is that button's description, which VoiceOver may say as a second phrase.
 await j.moveTo('Route summary','findNextControl',/Route 1\b/);await j.hears('Route time is typical',literal(LABEL.typicalTimeNoLive));
 await j.moveTo('Steps button','findNextControl',new RegExp(`\\b${LABEL.steps}\\b`),5);await j.activate();
 const instructions:string[]=recorded.body.routes[0].legs[0].maneuvers.map((m:any)=>m.instruction);
 await j.moveTo('Last instruction','moveToNext',literal(instructions.at(-1)!),100);
 j.key.push(...inOrder(j.voice.listener.heard.slice(from),[{step:'Status',pattern:literal(LABEL.directionsReady)},{step:'Route summary',pattern:/Route 1\b/},...instructions.map((text,i)=>({step:`Instruction ${i+1}`,pattern:literal(text)}))]));
});

test('area-studio: a dialog that refuses longitude 181 and returns focus',async({journey:j})=>{
 await j.moveTo('Account button','findNextControl',new RegExp(`\\b${LABEL.account}\\b`),15);await j.activate();
 await j.moveTo('Studio button','findNextControl',literal(LABEL.openStudio));await j.activate();
 await j.moveTo('Opening button','findNextControl',/Open area studio/);
 await j.activate();await j.hears('Dialog',/Area studio.*dialog|dialog.*Area studio/i);
 // The coordinate fields work only on a draft, so one is imported first.
 await j.moveTo('Import section','findNextControl',/Import area/);await j.activate();
 await j.moveTo('Import text','findNextControl',/Area import JSON/,6);await j.type(area);
 await j.moveTo('Preview button','findNextControl',/Preview import/,6);await j.activate();
 await j.hears('Import preview',/Review the import preview/);
 await j.moveTo('Use import button','findNextControl',/Use imported draft/,10);await j.activate();
 await j.moveTo('Longitude field','findPreviousControl',/Area longitude/);await j.type('181');await j.enter();
 await j.hears('Refusal of 181',/refused.*longitude/i);
 await j.moveTo('Closing button','findPreviousControl',/Close area studio/);await j.activate();
 await j.focusIs('Focus after closing',/Open area studio/);
});
