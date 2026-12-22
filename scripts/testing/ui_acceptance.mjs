// What the tracked acceptance manifests say about the UI: which scenarios pin apps/web/src and which browser tests
// they ran. Only git-tracked files are read, so a clean checkout gives the same answer (CP-110).
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import path from 'node:path';

// UTF-8 byte order is code point order.
export const compare=(a,b)=>Buffer.compare(Buffer.from(a),Buffer.from(b));
export const sorted=values=>[...new Set(values)].sort(compare);

// Files phase 9 changes besides the UI. A trailing slash means everything under the folder.
const PINNED=['internal/mapassets/','internal/routinggraph/directions.go','scripts/mapassets/','deploy/Caddyfile.cloudflare',
 'internal/nationalrelease/','internal/countrysearch/','internal/discovery/','apps/web/package.json','tests/e2e/package.json'];
const pinned=file=>PINNED.some(p=>p.endsWith('/')?file.startsWith(p):file===p);
// A manifest pins either the file or the copy it took of it.
const source=key=>/^evidence\//.test(key)
 ?key.replace(/^evidence\/.*?\/(?:inputs|sources|candidate-source|before|sdk-before)\//,'').replace(/\.snapshot$/,''):key;

// The tests a Playwright JSON report ran: skipped ones did not run.
function executed(report){
 const found=[];
 const visit=suite=>{
  for(const spec of suite.specs??[]){
   if(!spec.tests.some(t=>t.results.some(r=>r.status!=='skipped')))continue;
   const full=path.posix.join(report.config.rootDir,spec.file),at=full.indexOf('/tests/e2e/');
   if(at<0)throw Error(`report test outside tests/e2e: ${full}`);
   found.push({file:full.slice(at+1),title:spec.title});
  }
  for(const child of suite.suites??[])visit(child);
 };
 for(const suite of report.suites)visit(suite);
 return found;
}

export function acceptance(root){
 const tracked=new Set(execFileSync('git',['-C',root,'ls-files','-z'],{encoding:'utf8',maxBuffer:1<<28}).split('\0').filter(Boolean));
 const text=file=>readFileSync(path.join(root,file),'utf8');
 const json=file=>{try{return JSON.parse(text(file));}catch(error){throw Error(`${file}: ${error.message}`);}};
 const rows=[],pins=new Map(),reports=new Map();
 const titlesOf=file=>{if(!reports.has(file))reports.set(file,executed(json(file)));return reports.get(file);};
 for(const manifest of sorted([...tracked].filter(f=>f.startsWith('evidence/')&&f.endsWith('/manifest.json')))){
  const data=json(manifest);
  if(!data?.inputs_sha256)continue;
  const inputs=sorted(Object.keys(data.inputs_sha256).map(source));
  for(const file of inputs.filter(pinned))pins.set(file,[...pins.get(file)??[],manifest]);
  const uiFiles=inputs.filter(f=>f.startsWith('apps/web/src/'));
  if(!uiFiles.length)continue;
  // Reports the manifest lists, or that a run record it lists names by full path.
  const found=new Set();
  for(const {path:artifact} of data.artifacts??[]){
   if(!tracked.has(artifact)||!artifact.endsWith('.json')||!/^(evidence|execution)\//.test(artifact))continue;
   if(path.posix.basename(artifact)==='playwright.json')found.add(artifact);
   else for(const [named] of text(artifact).matchAll(/evidence\/[A-Za-z0-9_./-]+\/playwright\.json/g))
    if(tracked.has(named))found.add(named);
  }
  const titles=new Map();
  for(const report of sorted(found))for(const t of titlesOf(report))titles.set(JSON.stringify([t.file,t.title]),t);
  const ran=sorted(titles.keys()).map(k=>titles.get(k));
  const specFiles=sorted([...inputs.filter(f=>f.startsWith('tests/e2e/')&&f.endsWith('.spec.ts')),...ran.map(t=>t.file)]);
  rows.push({key:manifest,scenario:data.id,manifest,status:data.status,basis:ran.length?'title':specFiles.length?'spec-file':'none',
   ui_files:uiFiles,spec_files:specFiles,titles:ran});
 }
 return {rows,pins:Object.fromEntries(sorted(pins.keys()).map(k=>[k,pins.get(k)]))};
}
