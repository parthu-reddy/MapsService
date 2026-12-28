import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {getEventListeners} from 'node:events';
import {anySignal} from '../../apps/web/src/signals.ts';

test('the first source to abort ends the combined signal, with its reason, and the others let go of it',()=>{
 const [a,b]=[new AbortController(),new AbortController()],nested=anySignal([anySignal([a.signal,b.signal])]);
 assert.equal(nested.aborted,false);b.abort('b');a.abort('a');
 assert.equal(nested.aborted,true);assert.equal(nested.reason,'b');
 assert.equal(getEventListeners(a.signal,'abort').length,0);
});
test('a source that has already aborted ends it at once',()=>{
 const live=new AbortController(),signal=anySignal([live.signal,AbortSignal.abort('gone')]);
 assert.equal(signal.aborted,true);assert.equal(signal.reason,'gone');assert.equal(getEventListeners(live.signal,'abort').length,0);
});
test('a time limit still ends as a TimeoutError',async()=>{
 const hold=setTimeout(()=>{},1000),signal=anySignal([new AbortController().signal,AbortSignal.timeout(5)]);
 await new Promise(done=>signal.addEventListener('abort',done));clearTimeout(hold);
 assert.equal(signal.reason.name,'TimeoutError');
});
test('the page combines signals in this one way',async()=>{
 const src=new URL('../../apps/web/src/',import.meta.url),users=[];
 for(const file of await readdir(src,{recursive:true}))if(/\.tsx?$/.test(file)&&/AbortSignal\s*\.\s*any\s*\(/.test(await readFile(new URL(file,src),'utf8')))users.push(file);
 assert.deepEqual(users,[]);
});
