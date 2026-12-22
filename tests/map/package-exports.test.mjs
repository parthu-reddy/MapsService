// What liquid_glass_ux.py phase2 takes as the exports of the shared UI package. Small fixtures only, never a built package.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdirSync,mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const script=fileURLToPath(new URL('../../scripts/testing/package_exports.mjs',import.meta.url));

function run(t,files){
 const root=mkdtempSync(path.join(tmpdir(),'package-exports-'));
 t.after(()=>rmSync(root,{recursive:true,force:true}));
 for(const [name,text] of Object.entries(files)){
  mkdirSync(path.dirname(path.join(root,name)),{recursive:true});
  writeFileSync(path.join(root,name),text);
 }
 return spawnSync(process.execPath,[script,path.join(root,'index.d.ts')],{encoding:'utf8'});
}

function exportsOf(t,files){
 const result=run(t,files);
 assert.equal(result.status,0,result.stderr);
 return JSON.parse(result.stdout);
}

test('values, type exports and inline type specifiers, by their exported names',t=>{
 assert.deepEqual(exportsOf(t,{'index.d.ts':`
export { Button, type ButtonProps } from './Button';
export { default as Modal } from './Modal';
export { Inner as Outer } from './Inner';
export type { Tone, Theme as Scheme } from './model';
`}),{values:['Button','Modal','Outer'],types:['ButtonProps','Scheme','Tone']});
});

test('declarations in the file, and local names exported by a list',t=>{
 assert.deepEqual(exportsOf(t,{'index.d.ts':`
import type { Imported } from './a';
export declare const DURATION: number, EASE: string;
export declare function formatPhone(value: string): string;
export declare class Store {}
export interface Props { a: 1 }
export type Alias = string;
interface Local { b: 2 }
declare const Kept: number;
export { Local, Imported, Kept };
`}),{values:['DURATION','EASE','Kept','Store','formatPhone'],types:['Alias','Imported','Local','Props']});
});

test('export * is followed relative to the file that says it',t=>{
 assert.deepEqual(exportsOf(t,{
  'index.d.ts':"export * from './sheet';\nexport type * from './typed.js';\nexport * as motion from './typed';\n",
  'sheet/index.d.ts':"export * from './Sheet';\nexport * from '../index';\nexport default Hidden;\ndeclare const Hidden: 1;\n",
  'sheet/Sheet.d.ts':'export declare function Sheet(): null;\nexport interface SheetProps {}\n',
  'typed.d.ts':'export declare const Sized: 1;\n',
 }),{values:['Sheet','motion'],types:['SheetProps','Sized']});
});

test('a missing export * target or a file that does not parse fails',t=>{
 const missing=run(t,{'index.d.ts':"export * from './gone';\n"});
 assert.equal(missing.status,1);
 assert.match(missing.stderr,/\.\/gone, which does not exist/);
 const broken=run(t,{'index.d.ts':'export {\n'});
 assert.equal(broken.status,1);
 assert.match(broken.stderr,/index\.d\.ts does not parse/);
});
