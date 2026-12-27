import {test,beforeEach} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
const {hintDone,hintWanted}=await import('../../apps/web/src/shell/hints.ts');
const {COPY,LABEL}=await import('../../apps/web/src/shell/copy.ts');
const SRC=new URL('../../apps/web/src/',import.meta.url);
const files=async()=>(await readdir(SRC,{recursive:true})).filter(f=>/\.(css|tsx?)$/.test(f));
let kept;
beforeEach(()=>{kept=new Map();globalThis.localStorage={getItem:k=>kept.get(k)??null,setItem:(k,v)=>kept.set(k,v)};});

test('each hint is told until it is done, on its own',()=>{
 assert.ok(hintWanted('press-hold')&&hintWanted('drag-stop'));
 hintDone('press-hold');hintDone('press-hold');
 assert.equal(hintWanted('press-hold'),false);assert.equal(hintWanted('drag-stop'),true);
 kept.set('maps.hints-seen.v1','{broken');assert.equal(hintWanted('press-hold'),false);
 globalThis.localStorage={getItem(){throw Error('blocked');},setItem(){throw Error('blocked');}};
 assert.equal(hintWanted('press-hold'),false);assert.doesNotThrow(()=>hintDone('press-hold'));
});
test('every sentence for a visitor is finished, short and free of engineering words',()=>{
 for(const [group,texts] of Object.entries(COPY))for(const [key,text] of Object.entries(texts)){
  const name=group+'.'+key;
  assert.match(text,/^[A-Z][^]*[.…]$/,name);assert.ok(text.length<=130,name);
  assert.doesNotMatch(text,/\b(release|admitted|candidate|canonical|source-backed|payload|engine|fixture|geometry|UTF-8|ASCII)\b/i,name);
 }
});
// Said after a distance on the same line.
const AFTER_NUMBER=new Set(['fromYou','fromTheMiddle']);
test('every name on a screen is used, said once and written for a visitor',async()=>{
 const code=(await Promise.all((await files()).filter(f=>f!=='shell/copy.ts').map(f=>readFile(new URL(f,SRC),'utf8')))).join('\n');
 assert.equal(new Set(Object.values(LABEL)).size,Object.keys(LABEL).length);
 for(const [key,text] of Object.entries(LABEL)){assert.ok(new RegExp('LABEL\\.'+key+'\\b').test(code),key);assert.match(text,AFTER_NUMBER.has(key)?/^[a-z][^<>{}]*$/:/^[A-Z][^<>{}]*$/,key);assert.equal(text,text.trim(),key);}
});
test('no control waits for the exact words of a message, which may be reworded',async()=>{
 for(const file of await files())assert.doesNotMatch(await readFile(new URL(file,SRC),'utf8'),/[mM]essage\.(startsWith|includes)\('[A-Z]/,file);
});
test('the camera never moves for longer than 900 ms, nothing springs, and no motion is forced on a visitor who asked for less',async()=>{
 for(const file of await files()){
  const text=await readFile(new URL(file,SRC),'utf8');
  for(const [,ms] of text.matchAll(/\bduration:(\d+)/g))assert.ok(Number(ms)<=900,file+' '+ms);
  assert.doesNotMatch(text,/essential:true|--ease-spring/,file);
  if(file.endsWith('.css')&&/animation:(?!none)/.test(text))assert.match(text,/prefers-reduced-motion:reduce/,file);
 }
});
