#!/usr/bin/env python3
"""Validate bounded benchmark evidence; eligibility never grants production capacity."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import math
import secrets
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(root, index):
    """Read only declared, bounded files; independently recompute response and latency checks."""
    root = Path(root).resolve()
    reasons, observed = [], {}

    def require(ok, cause):
        if not ok:
            raise ValueError(cause)

    def read(ref):
        name = ref['path']
        require(isinstance(name, str) and not Path(name).is_absolute() and '..' not in Path(name).parts, 'unsafe_path')
        path = root / name
        require(path.resolve().is_relative_to(root) and path.is_file() and not any(p.is_symlink() for p in [path, *path.parents] if p != root.parent), 'unsafe_path')
        require(path.stat().st_size <= 16 * 1024 * 1024, 'artifact_budget')
        raw = path.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        require(actual == ref['sha256'], 'artifact_digest')
        observed[name] = actual
        return json.loads(raw)

    def utc(value):
        require(isinstance(value, str), 'clock_window')
        parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        require(parsed.utcoffset() == dt.timedelta(0), 'clock_window')
        return parsed

    try:
        require(index['schema_version'] == 1 and index['scope'] == 'local_http_diagnostic', 'scope')
        context = index['context']
        require(len(context['git_commit']) == 40 and all(c in '0123456789abcdef' for c in context['git_commit']), 'commit')
        require(context['sources'] and context['environment']['node_version'] == 'v24.16.0', 'environment')
        require(context['host_limits'] and context['host_limits']['enforced'] is False, 'host_limits')
        for ref in context['sources']:
            # Sources are byte artifacts, not necessarily JSON.
            name = ref['path']
            require(isinstance(name, str) and not Path(name).is_absolute() and '..' not in Path(name).parts, 'unsafe_path')
            path = root / name
            require(path.resolve().is_relative_to(root) and path.is_file() and not path.is_symlink(), 'unsafe_path')
            require(path.stat().st_size <= 16 * 1024 * 1024 and digest(path) == ref['sha256'], 'source_digest')
            observed[name] = ref['sha256']
        data = read(context['data'])
        config = read(index['config'])
        require(isinstance(data, list) and len(data) == 12 and all(isinstance(v, str) for v in data), 'data')
        require(type(config['seed']) is int and 0 <= config['seed'] <= 1000000, 'seed')
        require(type(config['delay_ms']) is int and 0 <= config['delay_ms'] <= 100 and config['fault'] in ['none', 'correctness', 'security'], 'config')
        raw = read(index['raw'])
        require(raw['schema_version'] == 1 and isinstance(index['command'], list) and
                all(isinstance(x, str) and x for x in index['command']) and raw['command'] == index['command'] and
                len(index['command']) >= 5 and '--max-old-space-size=128' in index['command'], 'command')
        require(raw['seed'] == config['seed'], 'seed')
        require(utc(raw['started_at_utc']) <= utc(raw['finished_at_utc']), 'clock_window')
        require(raw['client_limits'] == dict(mode='sequential', concurrency=1, timeout_ms=1000,
            response_bytes=16384, measured_requests=12, warmup_requests=2, node_heap_mib=128), 'client_limits')
        rows = raw['rows']
        require(all(type(r['id']) is int and type(r['warmup']) is bool for r in rows), 'request_inventory')
        require(len(rows) == 14 and [r['id'] for r in rows] == [0, 1] + [(n + config['seed']) % 12 for n in range(12)], 'request_inventory')
        require([r['warmup'] for r in rows] == [True, True] + [False] * 12, 'warmup_inventory')
        samples = []
        for row in rows:
            elapsed = row['elapsed_ms']
            require(type(elapsed) in [int, float] and math.isfinite(elapsed) and elapsed >= 0, 'latency')
            require(utc(raw['started_at_utc']) <= utc(row['started_at_utc']) <= utc(row['finished_at_utc']) <= utc(raw['finished_at_utc']), 'clock_window')
            expected = hashlib.sha256(data[row['id']].encode()).hexdigest()
            correct = row.get('status') == 200 and row.get('response_sha256') == expected
            secure = row.get('visibility') == 'public'
            require(type(row['correct']) is bool and row['correct'] == correct and type(row['secure']) is bool and row['secure'] == secure, 'response_summary')
            if not correct:
                reasons.append('correctness_failure')
            if not secure:
                reasons.append('security_failure')
            if not row['warmup']:
                samples.append(elapsed)
        hist = raw['latency']
        ordered = sorted(samples)
        require(hist['samples_ms'] == samples and hist['count'] == len(samples), 'histogram_population')
        require(all(hist[key] == ordered[math.ceil(len(samples) * rank) - 1] for key, rank in [('p50_ms', .5), ('p95_ms', .95), ('p99_ms', .99)]) and hist['max_ms'] == ordered[-1], 'histogram_percentile')
        require(raw['status'] == ('failed' if reasons else 'passed'), 'run_status')
        require(index['summary_p95_ms'] == hist['p95_ms'], 'summary_percentile')
        require(type(index['latency_limit_ms']) in [int, float] and math.isfinite(index['latency_limit_ms']) and 0 < index['latency_limit_ms'] <= 1000, 'latency_limit')
        if hist['p95_ms'] > index['latency_limit_ms']:
            reasons.append('latency_limit')
        for name, expected in observed.items():
            require(digest(root / name) == expected, 'changed_during_review')
    except (KeyError, TypeError, ValueError, OSError, OverflowError, IndexError):
        # Arbitrary paths/contents/errors never become diagnostics.
        reasons.append('missing_or_invalid_evidence')
    reasons = sorted(set(reasons))
    return dict(status='passed' if not reasons else 'refused', eligible=not reasons,
                reasons=reasons, capacity_rated=False, production_ready=False,
                scope='Evidence eligibility for declared local HTTP diagnostic only.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('index', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    started = time.monotonic()
    try:
        if args.index.stat().st_size > 1024 * 1024:
            raise ValueError('index_budget')
        result = evaluate(Path(__file__).resolve().parents[2], json.loads(args.index.read_text()))
    except (OSError, ValueError):
        result = dict(status='refused', eligible=False, reasons=['missing_or_invalid_evidence'], capacity_rated=False, production_ready=False)
    result.update(operation='benchmark_evidence', stage='decision', run_id=secrets.token_hex(16),
                  duration_seconds=time.monotonic() - started, error_kind='none' if result['eligible'] else 'evidence_refused')
    try:
        with args.output.open('x') as out:
            out.write(json.dumps(result, indent=2) + '\n')
    except OSError:
        result.update(status='refused', eligible=False, error_kind='output_refused')
        print(json.dumps(result))
        return 1
    print(json.dumps(result))
    return 0 if result['eligible'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
