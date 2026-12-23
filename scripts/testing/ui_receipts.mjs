#!/usr/bin/env node
// Which passed acceptance procedures drove controls that the page no longer has (LiquidGlassMapsUX P9.3).
//   node scripts/testing/ui_receipts.mjs BASE [--evidence DIR] [--out FILE]
// BASE is the commit before the page was rebuilt. For every browser test at BASE this follows the test through the
// functions it calls, in its own file and the ones it imports, and matches each control it names with the page's
// controls at BASE and now, by the rules of ui_inventory.mjs. A control that matched then and matches nothing now is
// gone. A procedure's tests are the titles its reports ran, else the titles its command selected, else every test of
// the browser files it pinned; the last is only a hint, so those rows say "file" and need a reader.
// --evidence: the checkout that holds the evidence folder (default: this one). Nothing is written but --out.
import {execFileSync} from 'node:child_process';
import {existsSync,readFileSync,readdirSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {acceptance,compare,sorted} from './ui_acceptance.mjs';
import {inventoryUi,match,readSpec} from './ui_inventory.mjs';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const {parseSync}=await import(pathToFileURL(createRequire(path.join(ROOT,'apps/web/package.json')).resolve('vite')).href);

// The page's names live in shell/copy.ts: put the words back where a component uses them.
export function withWords(source,words){
 return source.replace(/\b(?:LABEL|COPY)(?:\.\w+)+/g,use=>{
  const value=use.split('.').reduce((at,key)=>at?.[key],words);
  return typeof value==='string'?JSON.stringify(value):use;
 });
}

// name -> {text, calls, rows} for every named function and every test of one browser file.
export function parts(filename,source){
 const {program}=parseSync(filename,source),spec=readSpec(filename,source),lineAt=offset=>source.slice(0,offset).split('\n').length;
 const functions=new Map(),tests=[],imports=new Map();
 const calls=node=>{const found=new Set();(function visit(n){
  if(!n||typeof n!=='object')return;
  if(Array.isArray(n))return n.forEach(visit);
  if(n.type==='Identifier')found.add(n.name);
  for(const key in n)visit(n[key]);
 })(node);return found;};
 const own=node=>{const from=lineAt(node.start),to=lineAt(node.end);return spec.rows.filter(r=>r.line>=from&&r.line<=to);};
 (function visit(n){
  if(!n||typeof n!=='object')return;
  if(Array.isArray(n))return n.forEach(visit);
  if(n.type==='ImportDeclaration'&&n.source.value.startsWith('.'))
   for(const s of n.specifiers)imports.set(s.local.name,{file:path.posix.join(path.posix.dirname(filename),n.source.value),name:s.imported?.name??s.local.name});
  if(n.type==='FunctionDeclaration'&&n.id)functions.set(n.id.name,{uses:calls(n.body),rows:own(n)});
  if(n.type==='VariableDeclarator'&&n.id.type==='Identifier'&&/Function/.test(n.init?.type??''))functions.set(n.id.name,{uses:calls(n.init.body),rows:own(n)});
  if(n.type==='CallExpression'&&n.arguments.length>1&&/Function/.test(n.arguments.at(-1).type)&&/^(test|setup)\b/.test(source.slice(n.callee.start,n.callee.end))
   &&!/\.(describe|extend|beforeEach|afterEach|beforeAll|afterAll|step|use)$/.test(source.slice(n.callee.start,n.callee.end))){
   const title=n.arguments[0];
   tests.push({title:title.type==='Literal'?String(title.value):source.slice(title.start,title.end),uses:calls(n.arguments.at(-1)),rows:own(n)});
  }
  for(const key in n)visit(n[key]);
 })(program);
 return {functions,tests,imports};
}

export function rowsOf(test,file,files){
 const seen=new Set(),rows=[...test.rows],queue=[...test.uses].map(name=>[file,name]);
 while(queue.length){
  const [at,name]=queue.pop(),key=at+'\0'+name;
  if(seen.has(key))continue;
  seen.add(key);
  const here=files.get(at),found=here?.functions.get(name);
  if(found){rows.push(...found.rows);queue.push(...[...found.uses].map(n=>[at,n]));continue;}
  const from=here?.imports.get(name);
  if(from){const target=[from.file,`${from.file}.ts`,`${from.file}/index.ts`].find(f=>files.has(f));if(target)queue.push([target,from.name]);}
 }
 return rows;
}

const label=r=>`${r.kind}(${[r.role,r.name].filter(Boolean).join(' ')})`;
// The controls of one test that the page had and no longer has.
export function gone(rows,before,now){
 const found=new Set();
 for(const r of rows)if(/^getBy(Role|Label|Text)$/.test(r.kind)&&!['none','dynamic'].includes(match(r,before).match)&&match(r,now).match==='none')found.add(label(r));
 return sorted(found);
}

// The -g/--grep text of a recorded command, else every quoted-looking "original ..." expression in it.
export function selected(command,titles){
 const at=command.findIndex(p=>p==='--grep'||p==='-g');
 let wanted=at>=0?[command[at+1]]:command.filter(p=>/^original /.test(p));
 if(command.length===1||!wanted.length){
  const text=command.join(' '),grep=/--grep\s+(?:'([^']+)'|"([^"]+)"|(.+?)(?=\s--|$))/.exec(text);
  wanted=grep?[grep[1]??grep[2]??grep[3]]:text.match(/original [(A-Z][^\s'"]*(?:\|original [^\s'"]+)*/g)??[];
 }
 const tests=wanted.flatMap(w=>{try{const re=new RegExp(w.trim());return titles.filter(t=>re.test(t.title));}catch{return [];}});
 return tests;
}

function main(args){
 const base=args[0],option=name=>{const at=args.indexOf(name);return at<0?null:args[at+1];};
 if(!base||base.startsWith('-'))throw Error('usage: ui_receipts.mjs BASE [--evidence DIR] [--out FILE]');
 const evidence=path.resolve(option('--evidence')??ROOT);
 const git=(...a)=>execFileSync('git',['-C',ROOT,...a],{encoding:'utf8',maxBuffer:1<<28});
 const at=file=>git('show',`${base}:${file}`),listed=folder=>git('ls-tree','-r','--name-only',base,folder).split('\n').filter(Boolean);
 const before=listed('apps/web/src').filter(f=>f.endsWith('.tsx')).flatMap(f=>inventoryUi(f,at(f)));
 const copy=readFileSync(path.join(ROOT,'apps/web/src/shell/copy.ts'),'utf8');
 return import('node:module').then(async({stripTypeScriptTypes})=>{
  const words=await import('data:text/javascript,'+encodeURIComponent(stripTypeScriptTypes(copy)));
  const now=[];
  (function visit(folder){for(const e of readdirSync(path.join(ROOT,folder),{withFileTypes:true})){
   const file=`${folder}/${e.name}`;
   if(e.isDirectory())visit(file);
   else if(file.endsWith('.tsx'))now.push(...inventoryUi(file,withWords(readFileSync(path.join(ROOT,file),'utf8'),words)));
  }})('apps/web/src');
  const files=new Map(listed('tests/e2e').filter(f=>/\.ts$/.test(f)&&!/\.(config|d)\.ts$/.test(f)).map(f=>[f,parts(f,at(f))]));
  // independent/client.spec.ts opens its own small client, not this page.
  const tests=[...files].filter(([file])=>!file.includes('/independent/')).flatMap(([file,p])=>p.tests.map(t=>{const rows=rowsOf(t,file,files);return {file,title:t.title,controls:rows.length,gone:gone(rows,before,now)};}));
  const titled=new Map();
  for(const r of acceptance(ROOT).rows)if(r.titles.length)titled.set(r.manifest,r.titles);
  const ledger=JSON.parse(readFileSync(path.join(ROOT,'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'))).rows;
  const state=JSON.parse(readFileSync(path.join(ROOT,'execution/STATE.json'))).scenarios,known=new Set(ledger.map(r=>r.scenario_id));
  const passed=[...ledger.filter(r=>r.status==='passed').map(r=>[r.scenario_id,'ledger',r.verified_receipt]),
   ...Object.entries(state).filter(([id,v])=>v.status==='passed'&&!known.has(id)).map(([id,v])=>[id,'baseline',v.evidence_path])];
  const rows=[];
  for(const [scenario,list,receipt] of passed){
   const file=path.join(evidence,receipt);
   if(!existsSync(file)){rows.push({scenario,list,receipt,class:'receipt_absent'});continue;}
   const data=JSON.parse(readFileSync(file)),inputs=Object.keys(data.inputs_sha256??{});
   const pins=inputs.map(k=>k.replace(/^evidence\/.*?\/(?=(?:apps|tests|scripts)\/)/,'').replace(/\.snapshot$/,''));
   const specs=new Set(pins.filter(p=>/^tests\/e2e\/.*\.spec\.ts$/.test(p)));
   if(!specs.size&&!titled.has(receipt)&&!pins.some(p=>p.startsWith('apps/web/src/'))){continue;}
   const command=[data.command??[]].flat().map(String),ran=titled.get(receipt);
   let basis,mine;
   if(ran){basis='title';mine=tests.filter(t=>ran.some(r=>r.file===t.file&&r.title===t.title));}
   else{mine=selected(command,tests);basis=mine.length?'command':'file';if(!mine.length)mine=tests.filter(t=>specs.has(t.file));}
   const named=new RegExp(`${scenario}\\b|${scenario.split('-')[0]}-[T0-9 ]*\\b${scenario.split('-')[1]}\\b`),own=tests.filter(t=>named.test(t.title)&&(basis==='file'||mine.includes(t)));
   const used=own.length?own:mine,lost=used.filter(t=>t.gone.length);
   rows.push({scenario,list,receipt,basis:own.length?'own title':basis,tests:used.length,class:!lost.length?'bytes_only':(basis==='file'&&!own.length)?'read':'journey_changed',
    controls:Math.max(0,...used.map(t=>t.controls)),lost:lost.map(t=>({file:t.file,title:t.title,gone:t.gone}))});
  }
  const count={};for(const r of rows)(count[r.list]??={})[r.class]=(count[r.list][r.class]??0)+1;
  const out={base:git('rev-parse',base).trim(),count,rows:rows.sort((a,b)=>compare(a.scenario,b.scenario))};
  if(option('--out'))writeFileSync(option('--out'),JSON.stringify(out,null,1)+'\n');
  console.log(JSON.stringify(count));
  return {out,tests,before,now};
 });
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))await main(process.argv.slice(2));
