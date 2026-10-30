// Reusable rendered local-preview journey using the existing pinned browser.
import {createRequire} from 'node:module';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../tests/e2e/package.json',import.meta.url));
const {chromium}=require('@playwright/test');
const [url,output]=process.argv.slice(2),at=performance.now();
const base=new URL(url);assert.equal(base.protocol,'http:');assert.equal(base.hostname,'127.0.0.1');assert.equal(base.pathname,'/');assert.ok(base.port&&!base.search&&!base.hash&&!base.username&&!base.password);
await mkdir(output,{recursive:false});
let browser,context,page;
let browserVersion=null;
const consoleLog=[],network=[],errors=[],captures=[];
let tileBytes=0,tileResponses=0;
let passed=false;
try{
browser=await chromium.launch({headless:true,channel:'chromium',chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader']});
browserVersion=browser.version();
context=await browser.newContext({viewport:{width:1400,height:960},locale:'en-US',timezoneId:'Asia/Kolkata'});
page=await context.newPage();
await context.tracing.start({screenshots:true,snapshots:true,sources:true});
page.on('console',m=>{if(consoleLog.length<2000)consoleLog.push({type:m.type(),text:m.text()});});
page.on('pageerror',e=>errors.push(e.message));
await page.route('**/*',async route=>{const u=new URL(route.request().url());if(u.protocol==='http:'&&u.origin===base.origin)return route.continue();if(['blob:','data:'].includes(u.protocol))return route.continue();errors.push('Unapproved resource origin: '+u.origin);return route.abort();});
page.on('response',r=>{const u=new URL(r.url());if(network.length<5000)network.push({path:u.pathname,status:r.status()});if(u.pathname.startsWith('/public/')&&u.pathname.endsWith('.pbf')&&r.status()===200){tileResponses++;captures.push(r.body().then(b=>{tileBytes+=b.length;}).catch(()=>{}));}});
 await page.goto(base.href,{waitUntil:'domcontentloaded'});
 await page.getByText('India basemap ready. Pan, zoom or choose coordinates.',{exact:true}).waitFor({timeout:60000});
 assert.match(await page.locator('#quality').innerText(),/polygon shapes omitted and recorded/);
 assert.match(await page.locator('.maplibregl-ctrl-attrib').innerText(),/OpenStreetMap contributors/);
 assert.doesNotMatch(await page.locator('.maplibregl-ctrl-attrib').innerText(),/self-authored|synthetic fixture/);
 await page.screenshot({path:output+'/india.png',fullPage:true});
 for(const location of [{lon:77.6,lat:12.97,label:'bengaluru'},{lon:72.8777,lat:19.076,label:'mumbai'},{lon:88.3639,lat:22.5726,label:'kolkata'}]){
  const priorTiles=tileResponses;
  // Independent slippy-map oracle. Register before the ordinary UI click so
  // an old idle/network state cannot satisfy the new city request assertion.
  const x=Math.floor((location.lon+180)/360*16384),y=Math.floor((1-Math.asinh(Math.tan(location.lat*Math.PI/180))/Math.PI)/2*16384);
  const expectedSuffix=`/14/${x}/${y}.pbf`;
  const cityTile=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith(expectedSuffix)&&r.status()===200,{timeout:30000});
  await page.getByLabel('Longitude',{exact:true}).fill(String(location.lon));await page.getByLabel('Latitude',{exact:true}).fill(String(location.lat));
  await page.getByRole('button',{name:'Go to coordinates',exact:true}).click();
  await cityTile;
  await page.getByText('India basemap ready. Pan, zoom or choose coordinates.',{exact:true}).waitFor({timeout:30000});
  // Wait for tile transport as well as the text, which can remain from an
  // earlier idle. Screenshots are kept as visual evidence, not geography proof.
  await page.waitForLoadState('networkidle',{timeout:30000});
  assert.ok(tileResponses>priorTiles,'new native tiles for '+location.label);
  await page.screenshot({path:output+'/'+location.label+'.png',fullPage:true});
 }
 await page.getByLabel('Map view',{exact:true}).selectOption('dark');await page.waitForLoadState('networkidle',{timeout:30000});
 await page.getByText('India basemap ready. Pan, zoom or choose coordinates.',{exact:true}).waitFor({timeout:30000});
 await page.getByRole('button',{name:'Show India',exact:true}).click();await page.waitForLoadState('networkidle',{timeout:30000});
 await page.getByText('India basemap ready. Pan, zoom or choose coordinates.',{exact:true}).waitFor({timeout:30000});
 await Promise.allSettled(captures);assert.ok(tileResponses>=10&&tileBytes>1000,'actual local vector tiles loaded');assert.deepEqual(errors,[]);assert.ok(!network.some(r=>r.status>=400),'no failed public resource');
 await page.screenshot({path:output+'/dark-india.png',fullPage:true});passed=true;
}catch(e){errors.push(e instanceof Error?e.message:'probe_failed');await page?.screenshot({path:output+'/failure.png',fullPage:true}).catch(()=>{});}
finally{
 await context?.tracing.stop({path:output+'/trace.zip'}).catch(()=>{});await browser?.close();
 const inputs={};for(const relative of ['scripts/national/probe_preview.mjs','tests/e2e/package-lock.json','apps/web/country.html','apps/web/src/country.ts','apps/web/src/countryStyle.ts','apps/web/src/country.css'])inputs[relative]=createHash('sha256').update(await readFile(new URL('../../'+relative,import.meta.url))).digest('hex');
 const report={status:passed?'passed':'failed',scope:'Rendered loopback-only India preview, coordinate navigation to three cities, theme and home controls; no physical-device, coverage-quality, routing/search/postal/terrain or production claim.',browserVersion,nodeVersion:process.version,inputs_sha256:inputs,tileResponses,tileBytes,errors,network,console:consoleLog,elapsed_seconds:(performance.now()-at)/1000,production_ready:false};
 await writeFile(output+'/report.json',JSON.stringify(report,null,2)+'\n',{flag:'wx'});process.stdout.write(JSON.stringify({status:report.status,tileResponses,tileBytes,elapsed_seconds:report.elapsed_seconds})+'\n');if(!passed)process.exitCode=1;
}
