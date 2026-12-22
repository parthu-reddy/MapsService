#!/usr/bin/env node
// Lists what a built package's declaration file exports, by parsing it (never running it):
//
//   node scripts/testing/package_exports.mjs PACKAGE/dist/index.d.ts
//
// Prints {"values":[...],"types":[...]}. `export type`, inline `type` specifiers, interfaces and type aliases are types;
// an alias counts by its exported name; a relative `export *` is followed. A re-export from another file is taken as
// written (value unless marked `type`). Exits 1 if a file cannot be read or parsed, 2 on wrong usage.
// Used by liquid_glass_ux.py phase2 (exports_present).
import {existsSync,readFileSync,statSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {parseSync}=await import(pathToFileURL(require.resolve('vite')).href);

const TYPE_DECLARATIONS=new Set(['TSInterfaceDeclaration','TSTypeAliasDeclaration']);
const nameOf=node=>node.name??node.value;

function declaredNames(declaration){
 if(declaration.type==='VariableDeclaration')return declaration.declarations.map(d=>d.id.name);
 return declaration.id?[nameOf(declaration.id)]:[];
}

// The file a relative specifier of a declaration file names.
function resolveFrom(file,source){
 if(!source.startsWith('.'))throw new Error(`export * from a package cannot be followed: ${source}`);
 const base=path.resolve(path.dirname(file),source),stem=base.replace(/\.[cm]?[jt]sx?$/,'');
 const found=[base,`${stem}.d.ts`,`${stem}.ts`,`${stem}.tsx`,path.join(base,'index.d.ts'),path.join(base,'index.ts')]
  .find(candidate=>existsSync(candidate)&&statSync(candidate).isFile());
 if(!found)throw new Error(`${path.basename(file)} exports * from ${source}, which does not exist`);
 return found;
}

function collect(file,seen){
 const values=new Set(),types=new Set();
 if(seen.has(file))return {values,types};
 seen.add(file);
 const parsed=parseSync(file,readFileSync(file,'utf8'));
 if(parsed.errors.length)throw new Error(`${path.basename(file)} does not parse: ${parsed.errors[0].message}`);
 const add=(name,isType)=>(isType?types:values).add(name);
 // Names that are types in this file, so that a plain `export {Name}` of one is still a type.
 const localTypes=new Set();
 for(const node of parsed.program.body){
  const declaration=node.type==='ExportNamedDeclaration'?node.declaration:node;
  if(declaration&&TYPE_DECLARATIONS.has(declaration.type))localTypes.add(declaration.id.name);
  if(node.type==='ImportDeclaration')
   for(const specifier of node.specifiers)
    if(node.importKind==='type'||specifier.importKind==='type')localTypes.add(specifier.local.name);
 }
 for(const node of parsed.program.body){
  const typeOnly=node.exportKind==='type';
  if(node.type==='ExportNamedDeclaration'){
   if(node.declaration){
    for(const name of declaredNames(node.declaration))add(name,TYPE_DECLARATIONS.has(node.declaration.type));
   }
   for(const specifier of node.specifiers){
    const local=!node.source&&localTypes.has(nameOf(specifier.local));
    add(nameOf(specifier.exported),typeOnly||specifier.exportKind==='type'||local);
   }
  }else if(node.type==='ExportDefaultDeclaration'){
   const local=node.declaration.type==='Identifier'&&localTypes.has(node.declaration.name);
   add('default',local||TYPE_DECLARATIONS.has(node.declaration.type));
  }else if(node.type==='ExportAllDeclaration'){
   if(node.exported){add(nameOf(node.exported),typeOnly);continue;}
   const inner=collect(resolveFrom(file,node.source.value),seen);
   for(const name of inner.values)if(name!=='default')add(name,typeOnly);
   for(const name of inner.types)if(name!=='default')add(name,true);
  }
 }
 return {values,types};
}

const [file,...rest]=process.argv.slice(2);
if(!file||rest.length){
 console.error('usage: node scripts/testing/package_exports.mjs PACKAGE/dist/index.d.ts');
 process.exit(2);
}
try{
 const {values,types}=collect(path.resolve(file),new Set());
 process.stdout.write(JSON.stringify({values:[...values].sort(),types:[...types].sort()})+'\n');
}catch(error){
 console.error(`package_exports: ${error.message}`);
 process.exit(1);
}
