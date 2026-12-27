import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {GROUPS,FIRST_CHIPS,countWords,foundWords,groupNamed,kindWords}=await import('../../apps/web/src/search/groups.ts');
const {DEFAULT_FILTERS,validateFilters}=await import('../../apps/web/src/map/model.ts');
const read=path=>readFile(new URL('../../internal/suggest/'+path,import.meta.url),'utf8');
const server=JSON.parse(await read('groups.json')).groups;

test('the page, its links and the server know the same groups',()=>{
 const names=GROUPS.map(g=>g.value);
 assert.deepEqual([...names].sort(),server.map(g=>g.name).sort());
 assert.deepEqual(validateFilters({...DEFAULT_FILTERS,show:names}).show,names);
 assert.equal(new Set(names).size,names.length);assert.ok(FIRST_CHIPS<names.length);assert.equal(names[0],'homes');
});
test('every group has a colour its white icon can be read on',()=>{
 const light=v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;};
 for(const {value,colour} of GROUPS){
  const [r,g,b]=[1,3,5].map(i=>light(parseInt(colour.slice(i,i+2),16)));
  assert.ok(1.05/(.2126*r+.7152*g+.0722*b+.05)>=4.5,value+' '+colour);
 }
});
test('a count is said in words a visitor knows',()=>{
 assert.equal(foundWords(['homes'],53,false),'53 homes here');assert.equal(foundWords(['homes'],1,false),'1 home here');
 assert.equal(foundWords(['homes','food'],2,false),'2 places here');assert.equal(foundWords(['food'],200,true),'More than 200 places to eat here');
 assert.equal(foundWords(['money'],0,false),'No banks and ATMs here');assert.equal(countWords(['homes'],123456),'1,23,456 homes');
});
test('no common kind shows the source\'s own word: it has a plain one, its group\'s, or none',async()=>{
 const groupOf=new Map(server.flatMap(g=>g.kinds.map(kind=>[kind,g.name])));
 const kinds=(await read('testdata/kinds.tsv')).split('\n').filter(line=>line&&!line.startsWith('#')).map(line=>line.split('\t')[0]);
 assert.ok(kinds.length>300);
 for(const kind of kinds){
  const words=kindWords(kind,groupOf.get(kind));
  assert.doesNotMatch(words,/[_:]/,kind);
  if(groupOf.has(kind))assert.ok(words,kind);
 }
 assert.equal(kindWords('building:apartments','homes'),groupNamed('homes').one);
 assert.equal(kindWords('overture:likely_home','homes'),'Probably a residential property');
 // One source files many housing societies under these; the card says nothing rather than a wrong word.
 for(const kind of ['overture:historic_site','overture:real_estate_service','__proto__',null])assert.equal(kindWords(kind,'other'),'',String(kind));
});
