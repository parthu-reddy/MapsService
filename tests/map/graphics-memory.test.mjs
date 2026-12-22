// The graphics-memory rule of the 24-cycle journey (tests/e2e/workflows/flows.spec.ts), on made-up and on stored readings.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {footprintBytes,retainedGrowth} from '../e2e/workflows/retained.ts';
const MB=1024*1024,LIMIT=64*MB,cycles=[3,7,11,15,19,23];
const growth=(mb)=>retainedGrowth(mb.map((m,i)=>({cycle:cycles[i],bytes:Math.round(m*MB)})))/MB;
const near=(a,b)=>assert.ok(Math.abs(a-b)<.01,`${a} is not ${b}`);
const leak=(mb,perCycle)=>mb.map((m,i)=>m+perCycle*cycles[i]);
const stored=JSON.parse(await readFile(new URL('../fixtures/workflows/graphics-memory-readings.json',import.meta.url),'utf8'));

test('a steady leak counts in full: the limit is 3.2 MB per cycle',()=>{
 const flat=Array(6).fill(450);near(growth(flat),0);near(growth(leak(flat,3.2)),64);
 assert.ok(growth(leak(flat,3.1))<64);assert.ok(growth(leak(flat,3.3))>64);near(growth(leak(flat,-5)),-100);
});
test('one high or low reading decides nothing, whichever it is',()=>{
 for(let i=0;i<6;i++)for(const odd of [150,750]){const s=Array(6).fill(450);s[i]=odd;near(growth(s),0);}
});
test('a high first reading does not hide a leak',()=>{
 const s=leak(Array(6).fill(450),4);s[0]=703;assert.ok(growth(s)>64);assert.ok(Math.max(...s)-s[0]<64,'the old check missed this one');
});
test('memory that settles after a jump in the middle still counts',()=>{assert.ok(growth([450,450,450,550,550,550])>64);});
test('missing, unordered or empty readings are refused',()=>{
 const r=cycles.map(cycle=>({cycle,bytes:450*MB}));
 for(const bad of [r.slice(1),[r[1],r[0],...r.slice(2)],[r[0],r[0],...r.slice(2)],[{cycle:3,bytes:0},...r.slice(1)],[{cycle:3,bytes:NaN},...r.slice(1)]])assert.throws(()=>retainedGrowth(bad));
});
test('the footprint is read in bytes from one process, or refused',()=>{
 const line=n=>`====\nChromium Helper [69657]: 64-bit    Footprint: ${n} B (16384 bytes per page)\n====\n   475136 B    0 B    0 B    5    Malloc Small\n`;
 assert.equal(footprintBytes(line(1851800)),1851800);
 for(const bad of ['',line(0),line(1)+line(2),line(1).replace(' B (',' MB ('),'Unable to find process'])assert.throws(()=>footprintBytes(bad));
});
test('stored runs: three false alarms go, no run newly fails, and growth added on paper is still found',()=>{
 const old=b=>Math.max(...b)-b[0]>LIMIT,now=b=>retainedGrowth(b.map((bytes,i)=>({cycle:stored.cycles[i],bytes})))>LIMIT;
 assert.equal(stored.runs.length,34);
 assert.deepEqual(stored.runs.filter(r=>old(r.bytes)!==now(r.bytes)).map(r=>r.run),['20261219T151452.665826Z','20261222T081906.234784Z','20261222T083707.212167Z']);
 assert.deepEqual(stored.runs.filter(r=>now(r.bytes)),[]);
 const caught=(rule,perCycle)=>stored.runs.filter(r=>rule(r.bytes.map((b,i)=>b+perCycle*MB*stored.cycles[i]))).length;
 // Arithmetic only: in the real browser, leaked memory leaves these readings (STATUS.md). [MB per cycle, old, now]. Just above the limit both miss runs whose own readings happen to fall.
 for(const [perCycle,before,after] of [[3.5,15,14],[4,19,21],[5,24,26],[6,26,26],[8,30,33],[11,32,34]]){assert.equal(caught(old,perCycle),before);assert.equal(caught(now,perCycle),after);}
});
