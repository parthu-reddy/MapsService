// What the VoiceOver journeys decide about speech, with a pretend VoiceOver. scripts/compatibility/voiceover.py runs the real one.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {Listener,inOrder,judge} from '../e2e/voiceover/phrases.ts';
const spoken=[{step:'Title',spoken:'Atlas · Maps'},{step:'Status',spoken:'Directions ready.'}];
async function listen(source,use){const l=new Listener(source,1);l.start();try{return await use(l);}finally{await l.stop();}}
const saying=phrases=>{let i=0;return async()=>phrases[Math.min(i++,phrases.length-1)];};

test('wording nobody approved waits; it never counts as a match',()=>{
 assert.equal(judge('safari/page-load',spoken,{}),'awaiting approval');
 assert.equal(judge('safari/page-load',spoken,{'chrome/page-load':spoken}),'awaiting approval');
 assert.equal(judge('constructor',spoken,{}),'awaiting approval');
});
test('approved wording matches only itself',()=>{
 const approved={'safari/page-load':spoken},key='safari/page-load';
 assert.equal(judge(key,spoken,approved),'matches approval');
 assert.equal(judge(key,[{...spoken[0],spoken:'Atlas ·  Maps '},spoken[1]],approved),'matches approval');
 for(const changed of [[spoken[0],{...spoken[1],spoken:'Directions ready'}],[spoken[0]],[...spoken,{step:'More',spoken:'x'}],[spoken[1],spoken[0]],[{...spoken[0],step:'Other'},spoken[1]]])assert.throws(()=>judge(key,changed,approved),/changed since approval/);
});
test('a journey that heard nothing is an error, also before approval',()=>{
 assert.throws(()=>judge('k',[],{}),/no phrase/);assert.throws(()=>judge('k',[{step:'Title',spoken:'  '}],{}),/no phrase/);
});
test('each phrase is kept once, in order, without empty ones',async()=>{
 await listen(saying(['','Search  heading','Search heading','Searching…','Result','Searching…']),async l=>{
  await l.expect('Again',/Searching/,3,1000);assert.deepEqual(l.heard.map(h=>h.text),['Search heading','Searching…','Result','Searching…']);
 });
});
test('a phrase from before the last key does not answer for it',async()=>{
 await listen(saying(['Choose a source result','typed','typed']),async l=>{
  await l.expect('First',/Choose/,0,1000);await l.expect('Typed',/typed/,1,1000);
  await assert.rejects(l.expect('Second',/Choose/,1,30),/Second: nothing spoken matched .*typed/);
 });
});
test('a busy moment is survived; a VoiceOver that stops answering is reported',async()=>{
 let n=0;await listen(async()=>{if(++n<9)throw Error('busy');return 'Ready';},async l=>{assert.equal(await l.expect('Ready',/Ready/,0,1000),'Ready');});
 await listen(async()=>{throw Error('not allowed');},async l=>{await assert.rejects(l.expect('Ready',/Ready/,0,5000),e=>/stopped answering/.test(e.message)&&e.cause.message==='not allowed');});
});
test('the order of speech is held',()=>{
 const heard=['Directions ready','Route 1, estimate','Drive east','You have arrived'].map(text=>({at:0,text})),want=(...p)=>p.map(pattern=>({step:String(pattern),pattern}));
 assert.deepEqual(inOrder(heard,want(/ready/,/Route 1/,/arrived/)).map(k=>k.spoken),['Directions ready','Route 1, estimate','You have arrived']);
 assert.throws(()=>inOrder(heard,want(/Route 1/,/ready/)),/not spoken in this order/);
 assert.throws(()=>inOrder(heard,want(/Drive/,/Drive/)),/not spoken in this order/);
});
