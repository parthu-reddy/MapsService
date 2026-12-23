#!/usr/bin/env node
// Used by liquid_glass_ux.py phase4: what the sources under DIR/apps/web/src hold, parsed and never run.
//
//   node scripts/testing/liquid_glass_source.mjs DIR
//
// {path under src: {names: [{literal, patterns}], strings: [text inside JSX], glass: [{what, variants, classes}],
//   panels: [{level, renders}], tags: [JSX tags], map_effects: [[dependency names]], imports: [path under src]}}
import {existsSync,readFileSync,readdirSync,statSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {inventoryUi} from './ui_inventory.mjs';

const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {parseSync}=await import(pathToFileURL(require.resolve('vite')).href);

const children=node=>Object.values(node).flatMap(value=>Array.isArray(value)?value:[value]).filter(item=>item&&typeof item.type==='string');
function walk(node,visit,parents=[]){
 visit(node,parents);
 for(const child of children(node))walk(child,visit,[...parents,node]);
}
/** Every written-out string below a node, so both arms of a condition count. */
function written(node){
 const found=[];
 if(node)walk(node,n=>{
  if(n.type==='Literal'&&typeof n.value==='string')found.push(n.value);
  else if(n.type==='TemplateElement')found.push(n.value.cooked);
  else if(n.type==='JSXText')found.push(n.value);
 });
 return found.map(text=>text.replace(/\s+/g,' ').trim()).filter(Boolean);
}
const tag=name=>name.type==='JSXMemberExpression'?`${tag(name.object)}.${name.property.name}`:name.name;
const attribute=(element,name)=>element.openingElement.attributes.find(a=>a.type==='JSXAttribute'&&a.name.name===name);
const classes=element=>element?written(attribute(element,'className')?.value).flatMap(text=>text.split(' ')):[];

function facts(src,file){
 const source=readFileSync(path.join(src,file),'utf8'),{program,errors}=parseSync(file,source);
 if(errors.length)throw Error(`${file} does not parse: ${errors[0].message}`);
 const found={names:[],strings:[],glass:[],panels:[],tags:[],map_effects:[],imports:[]},maps=new Set();
 for(const node of program.body){
  if(node.type==='ImportDeclaration'&&node.source.value==='maplibre-gl')
   for(const s of node.specifiers)if(s.imported?.name==='Map'&&s.importKind!=='type'&&node.importKind!=='type')maps.add(s.local.name);
  if(node.type==='ImportDeclaration'&&node.source.value.startsWith('.')&&node.importKind!=='type'){
   const base=path.posix.join(path.posix.dirname(file),node.source.value);
   const target=['',...['.ts','.tsx','/index.ts','/index.tsx']].map(end=>base+end).find(t=>existsSync(path.join(src,t))&&statSync(path.join(src,t)).isFile());
   if(target&&/\.tsx?$/.test(target))found.imports.push(target);
  }
 }
 // An aria-labelledby value is an id, not a name.
 found.names=inventoryUi(file,source).filter(r=>r.name_source!=='aria-labelledby').map(r=>({literal:r.literal,patterns:r.patterns??[]}));
 walk(program,(node,parents)=>{
  if(node.type==='JSXElement'){
   // The inventory lists DOM controls and labelled components; the package's Button is named by its text.
   if(tag(node.openingElement.name)==='Button'&&!attribute(node,'aria-label'))
    for(const literal of written({type:'JSXFragment',children:node.children}))found.names.push({literal,patterns:[]});
   const name=tag(node.openingElement.name),dom=/^[a-z]/.test(name);
   found.tags.push(name);
   if(!parents.some(p=>p.type==='JSXElement'||p.type==='JSXFragment'))found.strings.push(...written(node));
   const glass=(what,variants)=>found.glass.push({what,variants,classes:classes(node)});
   if(name==='Surface'){const v=attribute(node,'variant');if(v)glass('Surface',written(v.value));}
   else if(name==='IconButton'){const s=attribute(node,'surface');if(!s||written(s.value).join()!=='none')glass('IconButton',['glass-float']);}
   else if(name==='ContextMenu'||name==='ToastRegion')glass(name,['glass-float']);
   else if(dom&&attribute(node,'data-surface'))glass('data-surface',written(attribute(node,'data-surface').value));
   if(name==='Panel'){
    const spread=node.openingElement.attributes.find(a=>a.type==='JSXSpreadAttribute'),renders=[];
    walk(node,n=>{if(n!==node&&n.type==='JSXElement')renders.push(tag(n.openingElement.name));});
    found.panels.push({level:written(spread?.argument??attribute(node,'name')?.value)[0]??null,renders});
   }
  }
  if(node.type!=='CallExpression')return;
  if(node.callee.name==='surfaceStyle'){
   const variant=node.arguments[0]?.properties?.find(p=>p.key?.name==='variant');
   if(variant)found.glass.push({what:'surfaceStyle',variants:written(variant.value),classes:classes(parents.findLast(p=>p.type==='JSXElement'))});
  }
  if(node.callee.name==='useEffect'&&node.arguments[0]){
   let builds=false;
   walk(node.arguments[0],n=>{if(n.type==='NewExpression'&&maps.has(n.callee.name))builds=true;});
   if(builds){
    const names=[];
    if(node.arguments[1])walk(node.arguments[1],n=>{if(n.type==='Identifier')names.push(n.name);});
    else names.push('(no dependency list)');
    found.map_effects.push(names);
   }
  }
 });
 return found;
}

const [root,...rest]=process.argv.slice(2);
if(!root||rest.length){
 console.error('usage: node scripts/testing/liquid_glass_source.mjs DIR');
 process.exit(2);
}
try{
 const src=path.join(root,'apps/web/src');
 const files=readdirSync(src,{recursive:true}).map(f=>String(f).split(path.sep).join('/')).filter(f=>/\.tsx?$/.test(f)&&!f.endsWith('.d.ts')).sort();
 if(!files.length)throw Error('no TypeScript under apps/web/src');
 process.stdout.write(JSON.stringify(Object.fromEntries(files.map(f=>[f,facts(src,f)])))+'\n');
}catch(error){
 console.error(`liquid_glass_source: ${error.message}`);
 process.exit(1);
}
