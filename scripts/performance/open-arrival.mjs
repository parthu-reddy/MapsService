// Bounded open-arrival HTTP diagnostic. This does not establish a capacity rating.
import {performance} from 'node:perf_hooks';
import {setTimeout as delay} from 'node:timers/promises';
import {randomUUID} from 'node:crypto';

export function histogram(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const rank = p => sorted.length ? sorted[Math.ceil(sorted.length * p) - 1] : null;
  return {count: sorted.length, samples_ms: values, p50_ms: rank(.5), p95_ms: rank(.95), p99_ms: rank(.99), max_ms: sorted.at(-1) ?? null};
}

export async function runLoad({url, rate, durationMs, maxInFlight, timeoutMs,
  maxStartLagMs = 50, signal, onOffer = () => {}}) {
  const target = new URL(url);
  if (!['http:', 'https:'].includes(target.protocol) || target.username || target.password || target.search || target.hash ||
      !Number.isInteger(rate) || rate < 1 || rate > 100 || !Number.isInteger(durationMs) || durationMs < 1 || durationMs > 60000 ||
      !Number.isInteger(maxInFlight) || maxInFlight < 1 || maxInFlight > 64 ||
      !Number.isInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 10000 ||
      !Number.isFinite(maxStartLagMs) || maxStartLagMs < 1 || maxStartLagMs > 1000) throw Error('invalid_load_budget');
  const count = Math.ceil(rate * durationMs / 1000);
  const start = performance.now(), rows = [], pending = new Set();
  let inFlight = 0, peak = 0;
  async function send(row) {
    const deadline = AbortSignal.timeout(timeoutMs);
    const requestSignal = signal ? AbortSignal.any([signal, deadline]) : deadline;
    try {
      const response = await fetch(new URL(String(row.id), target), {signal: requestSignal, redirect: 'error', credentials: 'omit'});
      row.status = response.status;
      const reader = response.body?.getReader(); let bytes = 0;
      while (reader) {
        const chunk = await reader.read(); if (chunk.done) break;
        bytes += chunk.value.byteLength;
        if (bytes > 65536) {await reader.cancel(); throw Error('response_budget');}
      }
      row.bytes = bytes;
      row.outcome = response.ok ? 'success' : 'http_failure';
    } catch {
      row.outcome = signal?.aborted ? 'cancelled' : deadline.aborted ? 'timeout' : 'transport_or_response_failure';
    } finally {
      row.finished_ms = performance.now() - start;
      row.wire_ms = row.finished_ms - row.started_ms;
      row.offered_latency_ms = row.finished_ms - row.scheduled_ms;
      inFlight--;
    }
  }
  for (let id = 0; id < count; id++) {
    const scheduled = id * 1000 / rate;
    let remaining = start + scheduled - performance.now();
    while (remaining > 0 && !signal?.aborted) {
      // Timer delays are rounded by the runtime; recheck the monotonic deadline.
      try {await delay(Math.ceil(remaining), undefined, {signal});} catch { /* every cancelled offer is still recorded */ }
      remaining = start + scheduled - performance.now();
    }
    onOffer(id);
    const observed = performance.now() - start;
    const row = {id, scheduled_ms: scheduled, observed_ms: observed, generator_lag_ms: Math.max(0, observed - scheduled)};
    rows.push(row);
    if (signal?.aborted) row.outcome = 'unsent_cancelled';
    else if (row.generator_lag_ms > maxStartLagMs) row.outcome = 'unsent_generator_late';
    else if (inFlight >= maxInFlight) row.outcome = 'unsent_capacity';
    else {
      row.started_ms = performance.now() - start; inFlight++; peak = Math.max(peak, inFlight);
      const task = send(row); pending.add(task); task.finally(() => pending.delete(task));
    }
  }
  await Promise.all(pending);
  const dispatched = rows.filter(r => r.started_ms !== undefined);
  const unsent = rows.filter(r => r.started_ms === undefined);
  const failures = dispatched.filter(r => r.outcome !== 'success');
  return {operation: 'load_generator', stage: 'complete', run_id:randomUUID(), duration_ms: performance.now() - start,
    error_kind: failures.length || unsent.length ? 'incomplete_offered_work' : 'none',
    budget: {rate, duration_ms: durationMs, max_in_flight: maxInFlight, timeout_ms: timeoutMs, max_start_lag_ms: maxStartLagMs},
    offered: count, dispatched: dispatched.length, completed: dispatched.length, successful: dispatched.length - failures.length,
    failed: failures.length, unsent: unsent.length, peak_in_flight: peak,
    all_offered_succeeded: failures.length === 0 && unsent.length === 0,
    latency: {offered_to_finish: histogram(dispatched.map(r => r.offered_latency_ms)),
      dispatch_to_finish: histogram(dispatched.map(r => r.wire_ms)),
      generation_lag: histogram(rows.map(r => r.generator_lag_ms))}, rows,
    scope: 'All offered work is accounted for. Unsent work has no invented response latency. Failed/late responses remain in latency distributions; this is not a production rating.'};
}
