#!/usr/bin/env node
// Parse supplemental Mermaid sources only; never modify the original plan.
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
const here=path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args=process.argv.slice(2);
const pos=args.indexOf('--module-dir');
const modules=pos>=0?args[pos+1]:undefined;
if (!modules) throw new Error('Pass --module-dir /absolute/path/node_modules containing mermaid and jsdom. Nothing is installed automatically.');
const {JSDOM}=await import(pathToFileURL(path.join(modules,'jsdom/lib/api.js')).href);
const dom=new JSDOM('<!doctype html><html><body></body></html>');
for (const name of ['window','document','HTMLElement','Element','SVGElement']) globalThis[name]=name==='window'?dom.window:name==='document'?dom.window.document:dom.window[name];
const mermaid=(await import(pathToFileURL(path.join(modules,'mermaid/dist/mermaid.core.mjs')).href)).default;
mermaid.initialize({startOnLoad:false,securityLevel:'strict',flowchart:{htmlLabels:false}});
const version=JSON.parse(await fs.readFile(path.join(modules,'mermaid/package.json'),'utf8')).version;
const model=JSON.parse(await fs.readFile(path.join(here,'SUPPLEMENTAL-PLAN.json'),'utf8'));
const sha=source=>crypto.createHash('sha256').update(source).digest('hex');
const checks=[];
for (const phase of model.phases) {
  try {await mermaid.parse(phase.mermaid);checks.push({id:`FD-${phase.id}`,sha256:sha(phase.mermaid),syntax_valid:true});}
  catch(error){checks.push({id:`FD-${phase.id}`,sha256:sha(phase.mermaid),syntax_valid:false,error:String(error.message??error)});}
}
const blocks=[];
const rootMarkdown=(await fs.readdir(here)).filter(name=>name.endsWith('.md'));
for (const file of [...rootMarkdown,...model.phases.flatMap(p=>[p.plan_path,p.checklist_path,p.validation_path])].sort()) {
  const text=await fs.readFile(path.join(here,file),'utf8');let index=0;
  for (const match of text.matchAll(/```mermaid\n([\s\S]*?)\n```/g)) {
    index++;
    try {await mermaid.parse(match[1]);blocks.push({path:file,block:index,sha256:sha(match[1]),syntax_valid:true});}
    catch(error){blocks.push({path:file,block:index,sha256:sha(match[1]),syntax_valid:false,error:String(error.message??error)});}
  }
}
const report={scope:'Supplemental Mermaid syntax only. No layout, runtime or application correctness claim.',parser:'mermaid',parser_version:version,checked_at_utc:new Date().toISOString(),passed:[...checks,...blocks].every(c=>c.syntax_valid),catalogue_diagrams:checks,markdown_blocks:blocks};
if(args.includes('--write-report')) await fs.writeFile(path.join(here,'DIAGRAM-VALIDATION.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({passed:report.passed,parser_version:version,distinct_diagrams:checks.length,markdown_blocks:blocks.length,failed:[...checks,...blocks].filter(c=>!c.syntax_valid)},null,2));
process.exitCode=report.passed?0:1;
