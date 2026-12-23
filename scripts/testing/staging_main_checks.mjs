#!/usr/bin/env node
// The few main checks of the live site after a ship, once each, with pictures (user, 23 December 2026: test only the main things).
//
//   node scripts/testing/staging_main_checks.mjs OUT_DIR [ORIGIN]
//
// Map, search, PIN and directions on desktop Chromium; map and search on an emulated iPhone; both side by side. It reads public pages
// only: nobody signs in, so sign-in is checked as far as its phone number form. Prints one line per check and exits 1 on any failure.
import {mkdirSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
const {chromium,webkit,devices}=createRequire(new URL('../../tests/e2e/package.json',import.meta.url))('@playwright/test');
const [out,origin='https://maps.labouffe.in']=process.argv.slice(2);
if(!out){console.error('usage: staging_main_checks.mjs OUT_DIR [ORIGIN]');process.exit(2);}
mkdirSync(out,{recursive:true});
const results=[];
async function visit(name,type,options,checks){
 const browser=await type.launch(),page=await (await browser.newContext(options)).newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 const shot=label=>page.screenshot({path:path.join(out,`${name}-${label}.png`)});
 const check=async(label,run)=>{
  const at=Date.now();let error=null,note='';
  try{note=await run()??'';}catch(e){error=e.message.split('\n').slice(0,4).join(' ');}
  try{await shot(label);}catch(e){error??='no picture: '+e.message.split('\n')[0];}
  results.push({name,label,passed:!error,seconds:(Date.now()-at)/1000,note,error});
  console.log(`${error?'FAIL':'pass'} ${name} ${label} ${((Date.now()-at)/1000).toFixed(1)}s ${error??note}`);
 };
 try{await checks(page,check);}finally{await check('no-page-errors',async()=>{if(errors.length)throw Error(errors.join(' | '));});await browser.close();}
}
const until=(locator,ms=20000)=>locator.first().waitFor({state:'visible',timeout:ms});
const button=(p,name)=>p.getByRole('button',{name,exact:true});
async function raise(p){const grip=button(p,'Expand panel');if(await grip.count()){await grip.click();await p.waitForTimeout(700);}}
const loads=async p=>{
 const at=Date.now();await p.goto(origin+'/');
 await p.getByRole('status',{name:'Map status'}).filter({hasText:'map ready'}).waitFor({state:'attached',timeout:40000});const ready=Date.now()-at;
 await p.waitForTimeout(2500);const title=await p.title();if(title!=='labouffe Maps')throw Error('title is '+title);return `ready in ${ready} ms`;
};
const searches=async(p,query)=>{
 await button(p,'Search places or PIN codes').click();await p.waitForTimeout(700);await raise(p);
 await p.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill(query);await button(p,'Search places').click();
 await until(p.getByRole('list',{name:'Search results'}).getByRole('button').or(p.getByLabel('Search PIN result')));
 return (await p.getByRole('status',{name:'Search status',exact:true}).textContent())?.slice(0,120);
};
await Promise.all([
 visit('desktop',chromium,{viewport:{width:1280,height:800}},async(p,check)=>{
  await check('map',()=>loads(p));
  await check('search',()=>searches(p,'Cubbon Park'));
  await check('place',async()=>{await p.getByRole('list',{name:'Search results'}).getByRole('button').first().click();await until(p.getByLabel('Selected search detail'));await p.waitForTimeout(2500);});
  await check('pin',async()=>{await p.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('560001');await button(p,'Search places').click();await until(p.getByLabel('Search PIN result'));});
  await check('directions',async()=>{
   await button(p,'Directions').click();await button(p,'Check routing availability').click();
   const state=p.getByRole('status',{name:'Directions status'});await state.filter({hasText:'Choose stops'}).waitFor({timeout:20000});
   for(const [i,[lon,lat]] of [['77.5946','12.9716'],['77.6408','12.9784']].entries()){await p.getByLabel(`Stop ${i+1} longitude`,{exact:true}).fill(lon);await p.getByLabel(`Stop ${i+1} latitude`,{exact:true}).fill(lat);}
   const answered=p.waitForResponse(r=>/directions|route/.test(new URL(r.url()).pathname)&&r.request().method()==='POST',{timeout:30000});
   await button(p,'Calculate directions').click();const answer=await answered;
   await state.filter({hasText:'Directions ready'}).waitFor({timeout:30000});await p.waitForTimeout(2500);
   const text=await answer.text(),types=[...new Set([...text.matchAll(/"type":"([a-z_]+)"/g)].map(m=>m[1]))],via=text.match(/"via":\[[^\]]*\]/)?.[0];
   if(!via||!types.length)throw Error('the answer has no turn types or via');return `${via}, ${types.length} turn types`;
  });
  await check('sign-in',async()=>{
   await p.goto(origin+'/');await p.getByRole('status',{name:'Map status'}).filter({hasText:'map ready'}).waitFor({state:'attached',timeout:40000});
   await p.getByRole('button',{name:/^Account/}).click();await p.waitForTimeout(2500);
   await button(p,'Sign in').click();await until(p.getByRole('button',{name:/Send One-Time OTP/}));
  });
 }),
 visit('desktop-dark',chromium,{viewport:{width:1280,height:800},colorScheme:'dark'},async(p,check)=>{
  await check('map',()=>loads(p));await check('layers',async()=>{await button(p,'Layers').click();await p.waitForTimeout(900);});}),
 visit('iphone',webkit,devices['iPhone 15'],async(p,check)=>{
  await check('map',()=>loads(p));await check('search',()=>searches(p,'Cubbon Park'));}),
]);
writeFileSync(path.join(out,'report.json'),JSON.stringify({origin,finished_at_utc:new Date().toISOString(),results},null,2)+'\n');
process.exit(results.every(r=>r.passed)?0:1);
