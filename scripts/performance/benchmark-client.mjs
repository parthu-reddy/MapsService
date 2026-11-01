// Sequential HTTP evidence workload. Its timings are never a capacity rating.
import http from 'node:http';
import {createHash, randomUUID} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {setTimeout as delay} from 'node:timers/promises';
import {pathToFileURL} from 'node:url';
import {histogram} from './open-arrival.mjs';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');

export async function measure(config, data, signal) {
  if (!Number.isInteger(config.seed) || config.seed < 0 || config.seed > 1000000 ||
      !Number.isInteger(config.delay_ms) || config.delay_ms < 0 || config.delay_ms > 100 ||
      !['none', 'correctness', 'security'].includes(config.fault) ||
      !Array.isArray(data) || data.length !== 12 || data.some(x => typeof x !== 'string' || Buffer.byteLength(x) > 256))
    throw Error('invalid_fixture');
  const runId = randomUUID(), rows = [], received = [];
  const server = http.createServer(async (req, res) => {
    const match = /^\/(\d+)$/.exec(req.url);
    if (!match || Number(match[1]) >= data.length) {res.writeHead(404); res.end(); return;}
    const id = Number(match[1]); received.push({id, at_utc: new Date().toISOString()});
    try {await delay(config.delay_ms, undefined, {signal});} catch {res.destroy(); return;}
    res.setHeader('Content-Type', 'text/plain');
    res.setHeader('X-Maps-Visibility', config.fault === 'security' && id === 7 ? 'private' : 'public');
    res.end(config.fault === 'correctness' && id === 7 ? 'incorrect fixture value' : data[id]);
  });
  server.requestTimeout = 1500;
  await new Promise((resolve, reject) => {server.once('error', reject); server.listen(0, '127.0.0.1', resolve);});
  const startedAt = new Date().toISOString(), start = performance.now();
  try {
    // Two explicit warmup observations remain in the raw output, outside the histogram.
    const order = [0, 1, ...Array.from({length:12}, (_, n) => (n + config.seed) % 12)];
    for (const [index, id] of order.entries()) {
      const begin = performance.now();
      const row = {id, warmup:index < 2, started_at_utc:new Date().toISOString()};
      rows.push(row);
      try {
        const response = await fetch(`http://127.0.0.1:${server.address().port}/${id}`, {
          signal:AbortSignal.any([AbortSignal.timeout(1000), ...(signal ? [signal] : [])]),
          credentials:'omit', redirect:'error', headers:{Accept:'text/plain'},
        });
        const chunks = []; let bytes = 0;
        for await (const chunk of response.body) {
          bytes += chunk.byteLength;
          if (bytes > 16384) throw Error('response_budget');
          chunks.push(chunk);
        }
        row.status = response.status; row.bytes = bytes;
        row.response_sha256 = digest(Buffer.concat(chunks));
        row.visibility = response.headers.get('x-maps-visibility');
        row.correct = response.status === 200 && row.response_sha256 === digest(data[id]);
        row.secure = row.visibility === 'public';
        row.error_kind = row.correct && row.secure ? 'none' : 'response_contract';
      } catch {
        row.correct = false; row.secure = false;
        row.error_kind = signal?.aborted ? 'cancelled' : 'transport_or_response_budget';
      } finally {
        row.elapsed_ms = performance.now() - begin;
        row.finished_at_utc = new Date().toISOString();
      }
    }
  } finally {
    server.closeAllConnections(); await new Promise(resolve => server.close(resolve));
  }
  return {schema_version:1, operation:'benchmark_workload', stage:'complete', run_id:runId,
    started_at_utc:startedAt, finished_at_utc:new Date().toISOString(), duration_ms:performance.now() - start,
    status:rows.length === 14 && rows.every(r => r.correct && r.secure) ? 'passed' : 'failed',
    seed:config.seed, client_limits:{mode:'sequential', concurrency:1, timeout_ms:1000, response_bytes:16384,
      measured_requests:12, warmup_requests:2, node_heap_mib:128},
    rows, received, latency:histogram(rows.filter(r => !r.warmup).map(r => r.elapsed_ms)),
    scope:'Owned same-host loopback HTTP evidence fixture; sequential samples, no Maps capacity or production rating.'};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const start = performance.now(), runId = randomUUID(), abort = new AbortController();
  for (const name of ['SIGTERM', 'SIGINT']) process.once(name, () => abort.abort());
  try {
    if (process.argv.length !== 5) throw Error('arguments');
    const [config, data] = await Promise.all(process.argv.slice(2, 4).map(async p => {
      const bytes = await readFile(p); if (bytes.length > 16384) throw Error('input_budget'); return JSON.parse(bytes);
    }));
    const result = await measure(config, data, abort.signal);
    result.command = [process.execPath, ...process.execArgv, ...process.argv.slice(1)];
    await writeFile(process.argv[4], JSON.stringify(result, null, 2) + '\n', {flag:'wx', mode:0o600});
    console.log(JSON.stringify({operation:'benchmark_workload', stage:'recorded', run_id:result.run_id,
      duration_seconds:(performance.now() - start) / 1000, error_kind:result.status === 'passed' ? 'none' : 'response_contract'}));
    process.exitCode = result.status === 'passed' ? 0 : 2;
  } catch {
    console.error(JSON.stringify({operation:'benchmark_workload', stage:'record', run_id:runId,
      duration_seconds:(performance.now() - start) / 1000, error_kind:'invalid_input_or_output'}));
    process.exitCode = 1;
  }
}
