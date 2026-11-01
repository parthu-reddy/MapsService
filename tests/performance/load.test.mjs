import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import {setTimeout as delay} from 'node:timers/promises';
import {mkdir, writeFile} from 'node:fs/promises';
import {runLoad} from '../../scripts/performance/open-arrival.mjs';

async function fixture(name, handler, check) {
  const received = [], server = http.createServer(async (req, res) => {
    const id = Number(req.url.slice(1)); received.push({id, received_at_utc: new Date().toISOString()});
    await handler(id, res);
  });
  server.requestTimeout = 3000;
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  try {
    const record=async result=>{
      if (process.env.MAPS_PERFORMANCE_EVIDENCE) {
        await mkdir(process.env.MAPS_PERFORMANCE_EVIDENCE, {recursive:true});
        await writeFile(`${process.env.MAPS_PERFORMANCE_EVIDENCE}/${name}.json`, JSON.stringify({result, received}, null, 2));
      }
    };
    await check(`http://127.0.0.1:${server.address().port}/`, received, record);
  } finally {server.closeAllConnections(); await new Promise(r => server.close(r));}
}
function reconcile(r) {
  assert.equal(r.offered, r.dispatched + r.unsent);
  assert.equal(r.completed, r.successful + r.failed);
  assert.equal(new Set(r.rows.map(x => x.id)).size, r.offered);
  assert.equal(r.latency.offered_to_finish.count, r.dispatched);
  assert.equal(r.latency.dispatch_to_finish.count, r.dispatched);
  assert.equal(r.latency.generation_lag.count, r.offered);
  assert.ok(r.peak_in_flight <= r.budget.max_in_flight);
  for (const row of r.rows.filter(x => x.started_ms !== undefined)) {
    assert.ok(row.offered_latency_ms >= row.wire_ms);
    assert.ok(Math.abs(row.offered_latency_ms - row.wire_ms - (row.started_ms - row.scheduled_ms)) < .01);
  }
}
test('open arrivals retain a real server stall, rejected work and later recovery', {timeout:6000}, async () => {
  await fixture('stall', async (id, res) => {await delay(id < 2 ? 350 : 5); res.end('ok');}, async (url, received, record) => {
    const r = await runLoad({url, rate:40, durationMs:700, maxInFlight:2, timeoutMs:1500, maxStartLagMs:100});
    await record(r);
    reconcile(r); assert.equal(r.offered,28); assert.ok(r.unsent > 5); assert.equal(r.failed,0);
    assert.equal(r.all_offered_succeeded,false); assert.ok(r.latency.offered_to_finish.max_ms >= 340);
    assert.equal(received.length,r.dispatched); assert.ok(r.rows.some(x => x.id > 18 && x.outcome === 'success'));
    return r;
  });
});
test('generator stalls are visible as unsent offers, without catch-up bursts', {timeout:6000}, async () => {
  await fixture('generator-late', async (_, res) => res.end('ok'), async (url, _, record) => {
    const r = await runLoad({url, rate:50, durationMs:500, maxInFlight:2, timeoutMs:1000, maxStartLagMs:30,
      onOffer:id => {if(id === 3) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,140);}});
    await record(r);
    reconcile(r); assert.equal(r.offered,25); assert.ok(r.rows.filter(x=>x.outcome==='unsent_generator_late').length >= 5);
    assert.ok(r.latency.generation_lag.max_ms >= 130); assert.equal(r.all_offered_succeeded,false);
    return r;
  });
});
test('slow HTTP failures and timeouts remain in the complete latency population', {timeout:6000}, async () => {
  await fixture('failure-timeout', async (id, res) => {await delay(id % 2 ? 300 : 50); res.statusCode=503; res.end('unavailable');}, async (url, _, record) => {
    const r = await runLoad({url, rate:10, durationMs:600, maxInFlight:3, timeoutMs:120, maxStartLagMs:100});
    await record(r);
    reconcile(r); assert.equal(r.offered,6); assert.equal(r.unsent,0); assert.equal(r.failed,6); assert.equal(r.successful,0);
    assert.equal(r.rows.filter(x=>x.outcome==='timeout').length,3); assert.equal(r.rows.filter(x=>x.outcome==='http_failure').length,3);
    assert.equal(r.latency.offered_to_finish.count,6); assert.ok(r.latency.offered_to_finish.max_ms >= 110);
    return r;
  });
});
test('cancellation drains owned work and explicitly accounts for every remaining offer', {timeout:6000}, async () => {
  await fixture('cancel', async (_, res) => {await delay(400);res.end('ok');}, async (url, _, record) => {
    const abort = new AbortController(), timer=setTimeout(()=>abort.abort(),80);
    try {
      const r=await runLoad({url, rate:20, durationMs:500,maxInFlight:2,timeoutMs:1000,maxStartLagMs:100,signal:abort.signal});
      await record(r);
      reconcile(r);assert.equal(r.offered,10);assert.ok(r.rows.some(x=>x.outcome==='cancelled'));assert.ok(r.rows.some(x=>x.outcome==='unsent_cancelled'));
      return r;
    } finally {clearTimeout(timer);}
  });
});
