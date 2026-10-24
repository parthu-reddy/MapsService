// Supplemental visual diagnostics against an already running OWNED probe.
// Normal rendered actions only; this is not another complete acceptance run.
import {chromium,devices,expect} from '../../tests/e2e/node_modules/@playwright/test/index.mjs';
import {readFile,writeFile,mkdir,readdir} from 'node:fs/promises';
import {resolve,relative} from 'node:path';
import {createHash} from 'node:crypto';
const root=resolve(import.meta.dirname,'../..'),runtime=resolve(process.argv[2]);
if(!runtime.startsWith(root+'/.tools/mapexperience/'))throw Error('Use the owned map probe runtime');
const config=JSON.parse(await readFile(runtime+'/ingress.json','utf8'));
const url='https://localhost:'+config.clientPort+config.base,origin='https://localhost:'+config.mapsPort;
const run=root+'/evidence/P06/map-visual-capture/'+new Date().toISOString().replace(/[-:]/g,'');await mkdir(run,{recursive:true});
const inputs={};
async function sha(path){return createHash('sha256').update(await readFile(path)).digest('hex');}
async function hashTree(dir){for(const f of await readdir(dir,{withFileTypes:true})){const p=dir+'/'+f.name;if(f.isDirectory())await hashTree(p);else inputs[relative(root,p)]=await sha(p);}}
await hashTree(runtime+'/web');inputs[relative(root,import.meta.filename)]=await sha(import.meta.filename);
const report={status:'running',scope:'Supplemental screenshot/resize diagnosis on owned synthetic app. Not a full inventory or physical-device proof.',url,started_at_utc:new Date().toISOString(),inputs_sha256:inputs,observations:[],errors:[]};
const browser=await chromium.launch({channel:'chromium',chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader']});
try{
 const context=await browser.newContext({...devices['Pixel 7'],ignoreHTTPSErrors:true});const page=await context.newPage();
 await context.route('**/*',route=>new Set([new URL(url).origin,origin]).has(new URL(route.request().url()).origin)?route.continue():route.abort());
 page.on('pageerror',e=>report.errors.push(e.message));
 const ready=page.getByRole('status',{name:'Map status'});
 await page.goto(url);await expect(ready).toHaveText('Streets map ready.',{timeout:25000});
 await page.getByLabel('Longitude',{exact:true}).fill('77.588');await page.getByLabel('Latitude',{exact:true}).fill('12.976');await page.getByRole('button',{name:'Show coordinate',exact:true}).click();await expect(ready).toHaveText('Streets map ready.');
 await page.getByRole('button',{name:'Browse visible features'}).click();await page.getByRole('button',{name:'Inspect osm:relation:1',exact:true}).click();
 async function observe(name){report.observations.push({name,...await page.evaluate(()=>({viewport:[innerWidth,innerHeight],scroll:[scrollX,scrollY],document:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],mapRect:document.querySelector('.map-stage').getBoundingClientRect().toJSON(),status:document.querySelector('[aria-label="Map status"]').textContent,selection:document.querySelector('.feature-inspector h2').textContent}))});}
 await observe('before-full-page');await page.screenshot({path:run+'/full-page.png',fullPage:true});await observe('after-full-page');
 await expect(ready).toHaveText('Streets map ready.',{timeout:20000});await page.getByRole('region',{name:'Public map'}).scrollIntoViewIfNeeded();await expect(ready).toHaveText('Streets map ready.',{timeout:20000});
 await observe('restored-viewport');await page.screenshot({path:run+'/map-viewport.png'});
 await page.getByRole('button',{name:'Browse visible features'}).click();await page.getByRole('button',{name:'Inspect osm:relation:1',exact:true}).click();await page.getByRole('region',{name:'Feature inspector'}).screenshot({path:run+'/inspector.png'});
 await context.close();report.browser=browser.version();
}catch(e){report.errors.push(String(e));}finally{await browser.close();}
report.status=report.errors.length?'failed':'passed';report.finished_at_utc=new Date().toISOString();report.artifacts_sha256={};for(const n of await readdir(run))report.artifacts_sha256[n]=await sha(run+'/'+n);
await writeFile(run+'/report.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,report:relative(root,run)+'/report.json',errors:report.errors}));if(report.errors.length)process.exitCode=1;
