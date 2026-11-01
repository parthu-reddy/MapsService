import test from 'node:test';
import assert from 'node:assert/strict';
import {measure} from '../../scripts/performance/benchmark-client.mjs';

test('client records actual body and visibility failures with a complete raw latency population', {timeout:10000}, async () => {
  const data = Array.from({length:12}, (_, i) => `owned sample ${i}`);
  for (const [fault, field] of [['none', null], ['correctness', 'correct'], ['security', 'secure']]) {
    const result = await measure({seed:11, delay_ms:0, fault}, data);
    assert.equal(result.rows.length, 14);
    assert.equal(result.received.length, 14);
    assert.equal(result.latency.count, 12);
    assert.deepEqual(result.latency.samples_ms, result.rows.slice(2).map(r => r.elapsed_ms));
    assert.equal(result.status, field ? 'failed' : 'passed');
    if (field) assert.deepEqual(result.rows.filter(r => !r[field]).map(r => r.id), [7]);
    for (const row of result.rows) {
      assert.equal(row.response_sha256.length, 64);
      assert.ok(row.started_at_utc <= row.finished_at_utc);
    }
  }
});

test('invalid fixtures refuse before owning a listener', async () => {
  await assert.rejects(measure({seed:11, delay_ms:101, fault:'none'}, Array(12).fill('owned')));
  await assert.rejects(measure({seed:11, delay_ms:0, fault:'unknown'}, Array(12).fill('owned')));
});
