// Recorder fault contracts, separate from rendered application acceptance.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {installRoadCapture,captureCompleteness} from '../e2e/roads/response-capture.ts';

const url='https://owned.test/maps-service/api/v1/road-metadata/records/owned';
function setup(response,sink){
 Object.defineProperty(response,'url',{value:url});
 let requests=0;
 const window={fetch:async()=>{requests++;return response;}};
 vm.runInNewContext('('+installRoadCapture.toString()+')()',{
  window,location:{href:'https://owned.test/maps-service/'},URL,Request,TextDecoder,Uint8Array,performance,
 });
 window.__mapsRoadCapture=sink;
 return {window,requests:()=>requests};
}

test('recorder drains current streamed raw JSON before handoff and leaves original response consumable',async()=>{
 const raw='{"decimal":0.12345678901234567890123456789,"ಕನ್ನಡ":"é","empty":"","null":null,"zero":0,"false":false}';
 const bytes=new TextEncoder().encode(raw),rows=[];
 let finish;const stream=new ReadableStream({start(c){c.enqueue(bytes.slice(0,17));finish=()=>{c.enqueue(bytes.slice(17));c.close();};}});
 const original=new Response(stream,{headers:{'Cache-Control':'private, no-store'}});
 const fixture=setup(original,async entry=>rows.push(entry));
 const waiting=fixture.window.fetch(url);await new Promise(r=>setImmediate(r));
 assert.equal(rows.length,0);assert.equal(fixture.window.__mapsRoadCaptures.size,1);
 finish();const actual=await waiting;
 assert.equal(actual,original);assert.equal(actual.bodyUsed,false);assert.equal(fixture.requests(),1);
 assert.equal(rows[0].raw_body,raw);assert.equal(rows[0].bytes,bytes.length);
 assert.equal(await actual.text(),raw);assert.equal(rows[0].failure,undefined);
 assert.equal(fixture.window.__mapsRoadCaptures.size,0);
 const limitBody='"'+'x'.repeat(2097150)+'"',limitRows=[];
 const limitResponse=new Response(limitBody);
 const limitFixture=setup(limitResponse,async entry=>limitRows.push(entry));
 const limitActual=await limitFixture.window.fetch(url);
 assert.equal(limitRows.length,1);
 assert.equal(limitRows[0].raw_body,limitBody);
 assert.equal(limitRows[0].bytes,2097152);
 assert.equal(limitRows[0].failure,undefined);
 assert.equal(limitActual,limitResponse);
 assert.equal(limitFixture.requests(),1);
 assert.equal(await limitActual.text(),limitBody);
 assert.equal(limitFixture.window.__mapsRoadCaptures.size,0);
});

test('recorder size/read/sink failures retain safe causes and cannot silently pass completeness',async()=>{
 const tooLarge=new Response('x'.repeat(2*1024*1024+1)),rows=[];
 const large=setup(tooLarge,async entry=>rows.push(entry));
 assert.equal(await large.window.fetch(url),tooLarge);
 assert.equal(rows[0].failure,'capture_size_limit');assert.equal(rows[0].raw_body,undefined);
 // The observer's limit does not truncate the original application body.
 assert.equal((await tooLarge.text()).length,2*1024*1024+1);
 const broken=new Response(new ReadableStream({start(c){c.error(new Error('private arbitrary message'));}}));
 const failure=setup(broken,async entry=>rows.push(entry));
 assert.equal(await failure.window.fetch(url),broken);
 assert.equal(rows[1].failure,'capture_stream_read_failed');assert.ok(!JSON.stringify(rows).includes('private arbitrary message'));
 const invalid=new Response(new Uint8Array([0xff])),utf8=setup(invalid,async entry=>rows.push(entry));
 assert.equal(await utf8.window.fetch(url),invalid);assert.equal(rows[2].failure,'capture_invalid_utf8');assert.equal(rows[2].raw_body,undefined);
 const intact=new Response('{}'),sink=setup(intact,async()=>{throw Error('lost sink');});
 assert.equal(await sink.window.fetch(url),intact);assert.equal(await intact.text(),'{}');assert.equal(sink.requests(),1);
 const p=[{key:'same'},{key:'same'}];
 assert.deepEqual(captureCompleteness(p,[{key:'same',raw_body:'{}'}]),{complete:false,protocol_responses:2,captured_responses:1,missing:1,unexpected:0,failures:0});
 assert.equal(captureCompleteness([{key:'same'}],[{key:'same',failure:'capture_size_limit'}]).complete,false);
 assert.equal(captureCompleteness([{key:'same'}],[{key:'other',raw_body:'{}'}]).complete,false);
 assert.equal(captureCompleteness(p,[{key:'same',raw_body:'{}'},{key:'same',raw_body:'{}'}]).complete,true);
 assert.deepEqual(captureCompleteness([{key:'same'}],[{key:'same'}]),{complete:false,protocol_responses:1,captured_responses:1,missing:0,unexpected:0,failures:1});
 assert.deepEqual(captureCompleteness([{key:'same'}],[{key:'same',raw_body:'{}'},{key:'same',raw_body:'{}'}]),{complete:false,protocol_responses:1,captured_responses:2,missing:0,unexpected:1,failures:0});
 assert.deepEqual(captureCompleteness([{key:'same'}],[{key:'same',raw_body:''}]),{complete:true,protocol_responses:1,captured_responses:1,missing:0,unexpected:0,failures:0});
});
