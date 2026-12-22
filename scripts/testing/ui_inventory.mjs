#!/usr/bin/env node
// Builds the interaction map: every interactive element of apps/web/src/**/*.tsx, every distinct locator of the
// browser tests (tests/e2e/**/*.ts except configs and declarations), and the acceptance scenarios that own them, so a
// redesign can prove that no interaction was lost. Source is parsed, never run.
//
//   node scripts/testing/ui_inventory.mjs [--root DIR]                  print the map
//   node scripts/testing/ui_inventory.mjs [--root DIR] --write FILE [--drop KEY]...   create or update FILE
//   node scripts/testing/ui_inventory.mjs [--root DIR] --check FILE     report where FILE is stale
//
// Shape: {"format", "ui": [row], "selectors": [row], "acceptance": [row], "pins": {path: [manifest]}}, one row per
// line. No row holds a line number or a count, so moving code changes nothing.
//   ui         one per element. key: file, component, element, name expression, ordinal.
//   selectors  one per distinct (kind, role, name expression, exact). match is how a getByRole/getByLabel name meets a
//              ui row's accessible name under Playwright's rules (and a getByText string meets its text), best first:
//              exact, substring, pattern (a name computed on either side fits by its static parts), partial (one of
//              the element's written alternatives, or an element of unknown role); else none, or dynamic (nothing of the
//              test's name is written out). ui lists the keys of every row matched.
//   owners          scenarios whose executed test titles use the selector.
//   owners_by_file  scenarios tied to it only through a spec or helper file: no title was recorded, a recorded title no
//                   longer exists, or the locator is in helper code.
// Hand-made fields are every field that is not generated (target, reason, ...). --write keeps them, joined on key, and
// refuses to lose one unless --drop names its row. --check compares the generated fields only.
import {readFileSync,readdirSync,realpathSync,renameSync,statSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {acceptance,compare,sorted} from './ui_acceptance.mjs';

const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {parseSync}=await import(pathToFileURL(require.resolve('vite')).href);

const FORMAT='maps-interaction-map-v2';
const FIELDS={
 ui:['key','file','component','element','role','input_type','aria_role','name_source','name','literal','patterns','label_props','owners','owners_by_file'],
 selectors:['key','kind','role','name','literal','exact','files','ui','match','owners','owners_by_file'],
 acceptance:['key','scenario','manifest','status','basis','ui_files','spec_files','titles'],
};
const CONTROLS=new Set(['button','a','input','select','textarea','summary','form']);
const LABELABLE=new Set(['button','input','select','textarea']);
const NAMED_BY_CONTENT=new Set(['button','a','summary']);
const CONTENT_ROLES=new Set(['button','link','tab','option','menuitem','menuitemcheckbox','menuitemradio','checkbox','radio','switch','treeitem','heading','cell','gridcell','columnheader','rowheader']);
const LOCATORS=new Set(['getByRole','getByLabel','getByText','getByTestId','getByPlaceholder','getByTitle','getByAltText','locator','frameLocator']);

const squash=text=>text.replace(/\s+/g,' ').trim();
const isFunction=node=>/^(FunctionDeclaration|FunctionExpression|ArrowFunctionExpression)$/.test(node?.type??'');

function children(node){
 const found=[];
 for(const value of Object.values(node))
  for(const item of Array.isArray(value)?value:[value])
   if(item&&typeof item.type==='string')found.push(item);
 return found;
}
function walk(node,visit,parents=[]){
 visit(node,parents);
 parents.push(node);
 for(const child of children(node))walk(child,visit,parents);
 parents.pop();
}
function parse(filename,source){
 const {program,errors}=parseSync(filename,source);
 if(errors.length)throw Error(`${filename}: cannot parse\n${errors.map(e=>e.codeframe||e.message).join('\n')}`);
 const starts=[0];
 for(let i=source.indexOf('\n');i>=0;i=source.indexOf('\n',i+1))starts.push(i+1);
 // Offsets are UTF-16 code units, the same unit as JavaScript string indexes.
 const line=offset=>{let low=0,high=starts.length;while(high-low>1){const mid=(low+high)>>1;if(starts[mid]<=offset)low=mid;else high=mid;}return low+1;};
 const text=node=>squash(source.slice(node.start,node.end));
 return {program,line,text};
}
function staticString(node){
 if(node?.type==='Literal'&&typeof node.value==='string')return node.value;
 if(node?.type==='TemplateLiteral'&&!node.expressions.length)return node.quasis[0].value.cooked;
 return null;
}
// A computed name is a list of alternatives, each a list of static strings and gaps (null).
const GAP=null,LIMIT=64;
function join(a,b){
 if(a.length*b.length>LIMIT)return [[GAP]];
 return a.flatMap(x=>b.map(y=>[...x,...y]));
}
const joined=list=>list.reduce(join,[[]]);
function alternatives(node){
 switch(node.type){
  case 'Literal':return typeof node.value==='string'?[[node.value]]:node.value===null||typeof node.value==='boolean'?[[]]:[[GAP]];
  case 'TemplateLiteral':return joined(node.quasis.flatMap((q,i)=>[[[q.value.cooked]],...node.expressions[i]?[alternatives(node.expressions[i])]:[]]));
  case 'ConditionalExpression':return [...alternatives(node.consequent),...alternatives(node.alternate)];
  case 'LogicalExpression':return [...node.operator==='&&'?[[]]:alternatives(node.left),...alternatives(node.right)];
  case 'BinaryExpression':return node.operator==='+'?join(alternatives(node.left),alternatives(node.right)):[[GAP]];
  case 'MemberExpression':{
   let object=node.object;
   while(object.type==='ParenthesizedExpression'||object.type==='TSAsExpression')object=object.expression;
   return object.type==='ObjectExpression'?object.properties.flatMap(p=>p.type==='Property'?alternatives(p.value):[[GAP]]):[[GAP]];
  }
  case 'JSXElement':case 'JSXFragment':return joined(node.children.map(c=>c.type==='JSXText'?[[jsxText(c.value)]]:alternatives(c)));
  case 'JSXExpressionContainer':case 'ParenthesizedExpression':case 'TSAsExpression':case 'TSNonNullExpression':case 'ChainExpression':return alternatives(node.expression);
  case 'JSXEmptyExpression':return [[]];
  default:return [[GAP]];
 }
}
// Merged and whitespace-normalised. An alternative with a gap needs a static part of 3 characters, or it would fit anything.
function patterns(list){
 const found=new Map();
 for(const parts of list){
  const merged=[];
  for(const part of parts){
   if(part===GAP){if(merged.at(-1)!==GAP||!merged.length)merged.push(GAP);}
   else if(typeof merged.at(-1)==='string')merged[merged.length-1]+=part;
   else if(part)merged.push(part);
  }
  let clean=merged.map(p=>p===GAP?p:p.replace(/\s+/g,' '));
  if(typeof clean[0]==='string')clean[0]=clean[0].trimStart();
  if(typeof clean.at(-1)==='string')clean[clean.length-1]=clean.at(-1).trimEnd();
  clean=clean.filter(p=>p!=='');
  if(clean.length&&(!clean.includes(GAP)||clean.some(p=>p!==GAP&&p.replace(/\s/g,'').length>=3)))found.set(JSON.stringify(clean),clean);
 }
 return sorted(found.keys()).map(k=>found.get(k));
}
// Rows come in source order; equal identities are numbered in that order.
function keyed(rows,identity){
 const seen=new Map();
 return rows.map(row=>{
  const base=JSON.stringify(identity(row)),n=(seen.get(base)??0)+1;
  seen.set(base,n);
  return {key:`${base}#${n}`,...row};
 });
}

function functionName(node,parents){
 if(node.id?.name)return node.id.name;
 let i=parents.length-1,parent=parents[i];
 if(parent?.type==='CallExpression'&&/(^|\.)(memo|forwardRef)$/.test(parent.callee.name??parent.callee.property?.name??''))parent=parents[--i];
 if(parent?.type==='VariableDeclarator')return parent.id.name??null;
 if(parent?.type==='Property'||parent?.type==='MethodDefinition')return parent.key.name??parent.key.value??null;
 return null;
}
const enclosingComponent=parents=>{
 for(let i=parents.length-1;i>=0;i--)
  if(isFunction(parents[i])){const name=functionName(parents[i],parents.slice(0,i));if(name)return name;}
 return null;
};
const tagName=node=>node.type==='JSXMemberExpression'?`${tagName(node.object)}.${node.property.name}`
 :node.type==='JSXNamespacedName'?`${node.namespace.name}:${node.name.name}`:node.name;
function attributes(element){
 const found=new Map();
 for(const a of element.openingElement.attributes)if(a.type==='JSXAttribute')found.set(tagName(a.name),a);
 return found;
}
// {expression source, literal} of an attribute; null when it is absent.
function value(attribute,file){
 if(!attribute)return null;
 const v=attribute.value;
 if(!v)return {name:'true',literal:null};
 if(v.type==='JSXExpressionContainer')return {name:file.text(v.expression),literal:staticString(v.expression),patterns:patterns(alternatives(v.expression))};
 const literal=staticString(v);
 // The parser does not decode HTML entities, so such a value is not claimed to be known.
 return {name:file.text(v),literal:literal!==null&&/&#?\w+;/.test(literal)?null:literal};
}
// JSX drops whitespace that contains a line break at the edges of a text line.
function jsxText(raw){
 const lines=raw.split(/\r\n|\n|\r/);
 return lines.map((l,i)=>{
  if(i>0)l=l.replace(/^[ \t]+/,'');
  if(i<lines.length-1)l=l.replace(/[ \t]+$/,'');
  return l;
 }).filter(Boolean).join(' ');
}
const holdsControl=node=>{let found=false;walk(node,n=>{if(n.type==='JSXElement'&&LABELABLE.has(tagName(n.openingElement.name)))found=true;});return found;};
// The text an element's children give it: static text as written, expressions as {source}. Controls are left out.
function content(element,file){
 let name='',literal='',known=true;
 let computed=[[]];
 const add=(shown,plain,from)=>{name+=shown;if(plain===null)known=false;else literal+=plain;computed=join(computed,from??[[plain??GAP]]);};
 const visit=node=>{
  for(const child of node.children){
   if(child.type==='JSXText'){const t=jsxText(child.value);add(t,/&#?\w+;/.test(t)?null:t);}
   else if(child.type==='JSXExpressionContainer'){
    if(child.expression.type==='JSXEmptyExpression'||holdsControl(child))continue;
    const plain=staticString(child.expression);
    if(plain===null)add(`{${file.text(child.expression)}}`,null,alternatives(child.expression));else add(plain,plain);
   }else if(child.type==='JSXFragment')visit(child);
   else if(child.type==='JSXElement'){
    const attrs=attributes(child),hidden=value(attrs.get('aria-hidden'),file);
    if(LABELABLE.has(tagName(child.openingElement.name))||hidden&&hidden.name!=='false'&&hidden.literal!=='false')continue;
    const label=value(attrs.get('aria-label'),file);
    if(label)add(label.literal??`{${label.name}}`,label.literal,label.patterns);else visit(child);
   }
  }
 };
 visit(element);
 name=squash(name);
 return name?{name,literal:known?squash(literal):null,patterns:patterns(computed)}:null;
}

// The role Playwright gives the element; '?' when the source does not settle it.
const TAG_ROLES={button:'button',textarea:'textbox',ul:'list',ol:'list',li:'listitem',nav:'navigation',aside:'complementary',article:'article',dialog:'dialog',output:'status',p:'paragraph',fieldset:'group',details:'group',table:'table'};
const INPUT_ROLES={button:'button',submit:'button',reset:'button',image:'button',file:'button',checkbox:'checkbox',radio:'radio',number:'spinbutton',range:'slider',search:'searchbox',hidden:null};
function ariaRole(element,attrs,role,type){
 if(role)return role.literal===null?'?':role.literal.split(' ')[0];
 if(!/^[a-z]/.test(element)||element.includes('.'))return '?';
 if(element==='input')return type&&type.literal===null?'?':type?.literal in INPUT_ROLES?INPUT_ROLES[type.literal]:'textbox';
 if(element==='select')return attrs.has('multiple')||attrs.has('size')?'listbox':'combobox';
 if(element==='a')return attrs.has('href')?'link':null;
 if(element==='section'||element==='form')return attrs.has('aria-label')||attrs.has('aria-labelledby')?element==='form'?'form':'region':null;
 if(/^h[1-6]$/.test(element))return 'heading';
 return TAG_ROLES[element]??null;
}

export function inventoryUi(filename,source){
 const file=parse(filename,source),labels=[],elements=[];
 walk(file.program,(node,parents)=>{
  if(node.type!=='JSXElement')return;
  const element=tagName(node.openingElement.name),attrs=attributes(node),component=enclosingComponent(parents);
  if(element==='label'&&attrs.has('htmlFor'))labels.push({component,target:value(attrs.get('htmlFor'),file).name,node});
  const wrapping=parents.findLast(p=>p.type==='JSXElement'&&tagName(p.openingElement.name)==='label');
  elements.push({node,element,attrs,component,wrapping});
 });
 const rows=[];
 for(const {node,element,attrs,component,wrapping} of elements){
  const dom=/^[a-z]/.test(element);
  const custom=!dom&&(attrs.has('label')||attrs.has('aria-label')||attrs.has('aria-labelledby'));
  if(!(CONTROLS.has(element)||attrs.has('role')||attrs.has('aria-label')||attrs.has('aria-labelledby')||custom))continue;
  const role=value(attrs.get('role'),file),type=value(attrs.get('type'),file);
  const attribute=name=>()=>value(attrs.get(name),file);
  const sources=[
   ['aria-labelledby',attribute('aria-labelledby')],
   ['aria-label',attribute('aria-label')],
   ['label',()=>dom?null:value(attrs.get('label'),file)],
   ['wrapping-label',()=>wrapping&&LABELABLE.has(element)?content(wrapping,file):null],
   ['htmlfor-label',()=>{
    const id=value(attrs.get('id'),file);
    const label=id&&LABELABLE.has(element)&&labels.find(l=>l.component===component&&l.target===id.name);
    return label?content(label.node,file):null;
   }],
   ['text',()=>NAMED_BY_CONTENT.has(element)||CONTENT_ROLES.has(role?.literal)?content(node,file):null],
   ['title',attribute('title')],
   ['placeholder',attribute('placeholder')],
  ];
  let source_='none',named={name:null,literal:null};
  for(const [kind,read] of sources){const found=read();if(found){source_=kind;named=found;break;}}
  const row={file:filename,line:file.line(node.start),component,element,role:role?role.literal??role.name:null,
   input_type:element==='input'?type?.literal??null:null,aria_role:ariaRole(element,attrs,role,type),name_source:source_,name:named.name,literal:named.literal};
  if(named.literal===null&&named.patterns?.length)row.patterns=named.patterns;
  if(!dom){
   const props=[...attrs.keys()].filter(k=>/label$|title$/i.test(k)).sort(compare);
   row.label_props=Object.fromEntries(props.map(k=>[k,value(attrs.get(k),file).name]));
  }
  rows.push(row);
 }
 return keyed(rows,r=>['ui',r.file,r.component,r.element,r.name]);
}

// test(...), a name given to <test>.extend(), or their only/skip/fixme/fail/slow forms, given a title and a body.
function testTitle(node,aliases,file){
 let callee=node.callee;
 while(callee.type==='MemberExpression'&&/^(only|skip|fixme|fail|slow)$/.test(callee.property.name))callee=callee.object;
 if(callee.type!=='Identifier'||!aliases.has(callee.name))return null;
 if(node.arguments.length<2||!isFunction(node.arguments.at(-1)))return null;
 const title=node.arguments[0];
 return staticString(title)??file.text(title);
}

export function readSpec(filename,source){
 const file=parse(filename,source),aliases=new Set(['test']),rows=[],tests=[],imports=[];
 walk(file.program,node=>{
  const callee=node.type==='VariableDeclarator'&&node.init?.type==='CallExpression'&&node.init.callee;
  if(callee&&callee.type==='MemberExpression'&&callee.property.name==='extend')aliases.add(node.id.name);
 });
 walk(file.program,(node,parents)=>{
  if(/^(ImportDeclaration|ExportNamedDeclaration|ExportAllDeclaration)$/.test(node.type)&&node.source?.value.startsWith('.'))
   imports.push(path.posix.join(path.posix.dirname(filename),node.source.value));
  if(node.type!=='CallExpression')return;
  const title=testTitle(node,aliases,file);
  if(title!==null)tests.push(title);
  if(node.callee.type!=='MemberExpression'||!LOCATORS.has(node.callee.property.name))return;
  const kind=node.callee.property.name,[first,second]=node.arguments;
  let test=null;
  for(let i=parents.length-1;i>=0&&test===null;i--)if(parents[i].type==='CallExpression')test=testTitle(parents[i],aliases,file);
  const option=key=>second?.type==='ObjectExpression'?second.properties.find(p=>p.type==='Property'&&(p.key.name??p.key.value)===key)?.value:undefined;
  let role=null,dynamicRole=false,named=kind==='getByRole'?option('name'):first;
  // Options that are not written out may hold the name: keep their source.
  const hidden=kind==='getByRole'&&!named&&second&&(second.type!=='ObjectExpression'||second.properties.some(p=>p.type!=='Property'));
  if(kind==='getByRole'){
   dynamicRole=!!first&&staticString(first)===null;
   role=first?staticString(first)??file.text(first):null;
   if(hidden)named=second;
  }
  const exact=option('exact');
  rows.push({file:filename,line:file.line(node.callee.property.start),test,kind,role,name:named?file.text(named):null,
   literal:named&&!hidden?staticString(named):null,
   exact:!exact?null:typeof exact.value==='boolean'?exact.value:file.text(exact),
   regex:named?.regex??null,patterns:named&&!hidden?patterns(alternatives(named)):[],dynamicRole});
 });
 rows.sort((a,b)=>a.line-b.line);
 return {rows,tests,imports};
}
export const inventorySpec=(filename,source)=>readSpec(filename,source).rows;

function list(root,folder,wanted){
 const found=[];
 const visit=relative=>{
  for(const entry of readdirSync(path.join(root,relative),{withFileTypes:true})){
   const child=`${relative}/${entry.name}`;
   if(entry.name==='node_modules')continue;
   if(entry.isDirectory()||entry.isSymbolicLink()&&!wanted(entry.name)&&statSync(path.join(root,child)).isDirectory())visit(child);
   else if(wanted(entry.name))found.push(child);
  }
 };
 visit(folder);
 if(!found.length)throw Error(`${folder}: no files to inventory`);
 return found.sort(compare);
}
const LABEL_SOURCES=new Set(['aria-label','wrapping-label','htmlfor-label','label']);
// What getByText can find: names that are rendered text.
const TEXT_SOURCES=new Set(['text','wrapping-label','htmlfor-label']);
const RANK={exact:0,substring:1,pattern:2,partial:3};
const escape=text=>text.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const statics=parts=>parts.filter(p=>p!==GAP).join('').replace(/\s/g,'').length;
const source=(parts,gap='.+')=>parts.map(p=>p===GAP?gap:escape(p)).join('');
// How a written-out name meets one written-out string, by Playwright's rules.
function nameMatch(selector,name){
 if(selector.regex){
  const found=new RegExp(selector.regex.pattern,selector.regex.flags.replace(/[gy]/g,'')).exec(name);
  return found&&(found[0]===name?'exact':'substring');
 }
 const wanted=squash(selector.literal);
 if(selector.exact===true)return name===wanted?'exact':null;
 const [a,b]=[name.toLowerCase(),wanted.toLowerCase()];
 return a===b?'exact':a.includes(b)?'substring':null;
}
// Whether a written-out name can be, or without exact be part of, a name built from a pattern with gaps.
function fits(wanted,parts,exact){
 const flags=exact?'':'i',test=text=>new RegExp(text,flags).test(wanted);
 if(test(`^${source(parts)}$`))return true;
 if(exact)return false;
 if(parts.some(p=>p!==GAP&&p.toLowerCase().includes(wanted.toLowerCase())))return true;
 // The start or end of a name: there a gap stands for one word, so that it cannot swallow what tells rows apart.
 return parts.some((p,i)=>{
  if(p!==GAP)return false;
  const head=parts.slice(0,i),tail=parts.slice(i+1);
  return statics(head)>=3&&test(`^${source(head)}\\S+$`)||statics(tail)>=3&&test(`^\\S+${source(tail)}$`);
 });
}
// A computed test name against one alternative of a computed element name: same static start, and same static end.
function compatible(a,b,exact){
 const same=(x,y)=>exact?x===y:x.toLowerCase()===y.toLowerCase();
 const first=parts=>parts.find(p=>p!==GAP),last=parts=>parts.at(-1)===GAP?null:parts.at(-1);
 return same(first(a),first(b))&&(last(a)===null||last(b)===null||same(last(a),last(b)));
}
// The match of one test name (written out, or the selector's patterns) with one element.
function rowMatch(selector,row){
 if(row.literal===null&&!row.patterns)return null;
 const exact=selector.exact===true;
 if(selector.literal!==null||selector.regex){
  if(row.literal!==null)return nameMatch(selector,row.literal);
  let best=null;
  for(const parts of row.patterns){
   if(!parts.includes(GAP)){if(nameMatch(selector,parts[0]))best??='partial';}
   else if(!selector.regex&&fits(squash(selector.literal),parts,exact))best='pattern';
  }
  return best;
 }
 const found=selector.patterns.some(wanted=>{
  const written=!wanted.includes(GAP);
  return (row.literal!==null?[[row.literal]]:row.patterns).some(parts=>{
   if(!parts.includes(GAP))return written?!!nameMatch({literal:wanted[0],exact},parts[0])
    :new RegExp(exact?`^${source(wanted)}$`:source(wanted),exact?'':'i').test(parts[0]);
   return written?fits(wanted[0],parts,exact):compatible(wanted,parts,exact);
  });
 });
 return found?'pattern':null;
}
export function match(selector,uiRows){
 const byRole=selector.kind==='getByRole',byText=selector.kind==='getByText';
 const written=selector.literal!==null||!!selector.regex,computed=!written&&selector.patterns.length>0;
 const unknown=selector.dynamicRole||typeof selector.exact==='string'||selector.name!==null&&!written&&!computed;
 if(unknown)return {match:'dynamic',ui:[]};
 if(!byRole&&!byText&&selector.kind!=='getByLabel')return {match:written||selector.name===null?'none':'dynamic',ui:[]};
 if(!written&&!computed)return {match:'none',ui:[]};
 const found=[];
 for(const row of uiRows){
  if(byRole&&row.aria_role!==selector.role&&row.aria_role!=='?')continue;
  // An aria-labelledby value is an id, not the name.
  if(row.name_source==='aria-labelledby'||byText&&!TEXT_SOURCES.has(row.name_source)||selector.kind==='getByLabel'&&!LABEL_SOURCES.has(row.name_source))continue;
  const how=rowMatch(selector,row);
  if(how)found.push({key:row.key,how:byRole&&row.aria_role==='?'?'partial':how});
 }
 found.sort((a,b)=>RANK[a.how]-RANK[b.how]);
 return {match:found[0]?.how??'none',ui:sorted(found.map(f=>f.key))};
}
// A source title written as a template matches the titles it can produce.
function titleMatches(written,ran){
 if(written===ran)return true;
 if(!written.startsWith('`'))return false;
 const fixed=written.slice(1,-1).split(/\$\{[^}]*\}/).map(p=>p.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
 return new RegExp(`^${fixed.join('.+')}$`).test(ran);
}
// Adds owners and owners_by_file to the selectors, from the acceptance rows.
function own(selectors,specs,rows){
 const uses=new Map([...specs].map(([name,spec])=>[name,spec.rows.map(r=>({test:r.test,selector:selectors.get(selectorKey(r))}))]));
 const helpers=seeds=>{
  const seen=new Set(seeds),queue=[...seeds],found=[];
  while(queue.length)for(const target of specs.get(queue.pop())?.imports??[]){
   const name=[target,`${target}.ts`,`${target}/index.ts`].find(n=>specs.has(n));
   if(name&&!seen.has(name)){seen.add(name);queue.push(name);found.push(name);}
  }
  return found;
 };
 for(const selector of selectors.values()){selector.owners=new Set();selector.owners_by_file=new Set();}
 for(const row of rows){
  const byFile=(files,wanted=()=>true)=>{for(const f of files)for(const use of uses.get(f)??[])if(wanted(use))use.selector.owners_by_file.add(row.scenario);};
  if(row.basis!=='title'){byFile([...row.spec_files,...helpers(row.spec_files)]);continue;}
  const ran=sorted(row.titles.map(t=>t.file));
  for(const file of ran)for(const use of uses.get(file)??[])
   if(use.test!==null&&row.titles.some(t=>t.file===file&&titleMatches(use.test,t.title)))use.selector.owners.add(row.scenario);
  byFile(ran,use=>use.test===null);
  byFile(helpers(ran));
  // A title that no current test produces: only the file is known.
  byFile(sorted(row.titles.filter(t=>!specs.get(t.file)?.tests.some(w=>titleMatches(w,t.title))).map(t=>t.file)));
 }
}

const selectorKey=r=>JSON.stringify(['selector',r.kind,r.role,r.name,r.exact]);
const pick=(row,fields)=>Object.fromEntries(fields.filter(f=>row[f]!==undefined).map(f=>[f,row[f]]));
export function build(root){
 const read=(folder,wanted,parseFile)=>list(root,folder,wanted).map(name=>[name,parseFile(name,readFileSync(path.join(root,name),'utf8'))]);
 const ui=read('apps/web/src',name=>name.endsWith('.tsx'),inventoryUi).flatMap(([,rows])=>rows);
 const specs=new Map(read('tests/e2e',name=>name.endsWith('.ts')&&!name.endsWith('.config.ts')&&!name.endsWith('.d.ts'),readSpec));
 const selectors=new Map();
 for(const [file,spec] of specs)for(const r of spec.rows){
  const key=selectorKey(r);
  if(!selectors.has(key))selectors.set(key,{...r,key,files:[]});
  selectors.get(key).files.push(file);
 }
 const found=acceptance(root);
 own(selectors,specs,found.rows);
 const owners=new Map(ui.map(r=>[r.key,{title:new Set(),file:new Set()}]));
 const rows=[...selectors.values()].map(selector=>{
  const matched=match(selector,ui);
  for(const key of matched.ui){
   for(const id of selector.owners)owners.get(key).title.add(id);
   for(const id of selector.owners_by_file)owners.get(key).file.add(id);
  }
  return pick({...selector,...matched,files:sorted(selector.files),owners:sorted(selector.owners),
   owners_by_file:sorted([...selector.owners_by_file].filter(id=>!selector.owners.has(id)))},FIELDS.selectors);
 });
 const byKey=(a,b)=>compare(a.key,b.key);
 return {format:FORMAT,
  ui:ui.map(r=>pick({...r,owners:sorted(owners.get(r.key).title),
   owners_by_file:sorted([...owners.get(r.key).file].filter(id=>!owners.get(r.key).title.has(id)))},FIELDS.ui)).sort(byKey),
  selectors:rows.sort(byKey),
  acceptance:found.rows,
  pins:found.pins};
}

// One row or pin per line, so that a change reads as the rows it touches.
export function serialize(map){
 const block=(open,lines,close)=>lines.length?`${open}\n${lines.join(',\n')}\n${close}`:open+close;
 const parts=Object.entries(map).map(([key,value])=>`${JSON.stringify(key)}:`+(
  Array.isArray(value)?block('[',value.map(row=>JSON.stringify(row)),']')
  :key==='pins'?block('{',Object.entries(value).map(([k,v])=>`${JSON.stringify(k)}:${JSON.stringify(v)}`),'}')
  :JSON.stringify(value)));
 return `{\n${parts.join(',\n')}\n}\n`;
}
function indexed(saved,group){
 if(!Array.isArray(saved[group]))throw Error(`no ${group} row list`);
 const rows=new Map();
 for(const row of saved[group]){
  if(rows.has(row.key))throw Error(`duplicate ${group} row ${row.key}`);
  rows.set(row.key,row);
 }
 return rows;
}
// The fresh map carrying the hand-made fields of the saved one. Losing a hand-made field needs the row named in drop.
export function merge(fresh,saved,drop=[]){
 if(saved.format!==FORMAT)throw Error(`format is not ${FORMAT}`);
 const result={...saved,...fresh},orphans=[];
 for(const group of Object.keys(FIELDS)){
  const old=indexed(saved,group);
  result[group]=fresh[group].map(row=>{
   const hand=Object.entries(old.get(row.key)??{}).filter(([f])=>!FIELDS[group].includes(f));
   old.delete(row.key);
   return {...row,...Object.fromEntries(hand)};
  });
  for(const [key,row] of old)if(Object.keys(row).some(f=>!FIELDS[group].includes(f)))orphans.push(key);
 }
 const lost=orphans.filter(key=>!drop.includes(key)),unknown=drop.filter(key=>!orphans.includes(key));
 if(lost.length)throw Error(`not written: ${lost.length} row(s) with hand-made fields are no longer in the source; pass --drop KEY for each\n${lost.join('\n')}`);
 if(unknown.length)throw Error(`not written: --drop names no such row\n${unknown.join('\n')}`);
 return result;
}
export function differences(fresh,saved){
 if(saved?.format!==FORMAT)return [`format is not ${FORMAT}`];
 const found=[];
 for(const [group,fields] of Object.entries(FIELDS)){
  let old;
  try{old=indexed(saved,group);}catch(error){found.push(error.message);continue;}
  for(const row of fresh[group]){
   const before=old.get(row.key);
   if(!before){found.push(`missing ${group} ${row.key}`);continue;}
   const changed=fields.filter(f=>JSON.stringify(before[f])!==JSON.stringify(row[f]));
   if(changed.length)found.push(`changed ${group} ${changed.join(',')} ${row.key}`);
   old.delete(row.key);
  }
  for(const key of old.keys())found.push(`extra ${group} ${key}`);
 }
 if(JSON.stringify(fresh.pins)!==JSON.stringify(saved.pins))found.push('changed pins');
 return found;
}

function main(args){
 let root=fileURLToPath(new URL('../../',import.meta.url)),check=null,write=null;
 const drop=[],usage='usage: ui_inventory.mjs [--root DIR] [--check FILE | --write FILE [--drop KEY]...]';
 while(args.length){
  const flag=args.shift(),operand=args.shift();
  if(!operand)throw Error(usage);
  if(flag==='--root')root=operand;else if(flag==='--check')check=operand;
  else if(flag==='--write')write=operand;else if(flag==='--drop')drop.push(operand);else throw Error(usage);
 }
 if(check&&write||drop.length&&!write)throw Error(usage);
 const fresh=build(root);
 const counts=`${fresh.ui.length} ui, ${fresh.selectors.length} selectors, ${fresh.acceptance.length} acceptance rows`;
 if(write){
  let saved=null;
  try{saved=readFileSync(write,'utf8');}catch(error){if(error.code!=='ENOENT')throw error;}
  if(saved===null&&drop.length)throw Error(usage);
  const text=serialize(saved===null?fresh:merge(fresh,JSON.parse(saved),drop));
  writeFileSync(write+'.tmp',text);
  renameSync(write+'.tmp',write);
  console.log(`${write}: written (${counts})`);
 }else if(check){
  const found=differences(fresh,JSON.parse(readFileSync(check,'utf8')));
  if(!found.length){console.log(`${check}: current (${counts})`);return;}
  const shown=found.slice(0,20);
  if(found.length>shown.length)shown.push(`... and ${found.length-shown.length} more`);
  throw Error(`${check}: stale, ${found.length} difference(s)\n${shown.join('\n')}`);
 }else process.stdout.write(serialize(fresh));
}
// Importing this module runs nothing. Real paths, so that a run through a symlink is not silently a no-op.
if(process.argv[1]&&realpathSync(process.argv[1])===realpathSync(fileURLToPath(import.meta.url))){
 try{main(process.argv.slice(2));}
 catch(error){console.error(error.message);process.exitCode=1;}
}
