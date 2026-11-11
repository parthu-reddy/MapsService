import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validateScopes} from '../../apps/web/src/scopes.ts';

test('cancellation hides work promptly while ignored callbacks retain the global bound',async()=>{
 let finish;const held=new Promise(resolve=>finish=resolve);let invoked=0;
 const scopes=Array.from({length:8},()=>({validate:async()=>{invoked++;await held;}}));
 const cancelled=new AbortController();const first=validateScopes(scopes,cancelled.signal);
 await new Promise(resolve=>setImmediate(resolve));assert.equal(invoked,4);cancelled.abort();await assert.rejects(first);
 for(let i=0;i<10;i++)await assert.rejects(validateScopes(scopes,new AbortController().signal));
 assert.equal(invoked,4);finish();await new Promise(resolve=>setImmediate(resolve));
 await validateScopes([{validate:async()=>{invoked++;}}],new AbortController().signal);assert.equal(invoked,5);
});
test('oversized fanout never invokes private callbacks',async()=>{
 let invoked=0;const scopes=Array.from({length:33},()=>({validate:async()=>{invoked++;}}));
 await assert.rejects(validateScopes(scopes,new AbortController().signal));assert.equal(invoked,0);
});
