#!/usr/bin/env python3
"""Probe: does a valid signed-in area create fail with 401 when its upload outlasts the Java decision?

The Java decision is valid for at most one second (Go `decisionLimit`, minus 250 ms clock skew). The edge
resolves it before the area handler reads the body, so a client-paced upload consumes it.

Each trial sends one valid ~200 KB area document (whitespace padded), chunked, with a valid Idempotency-Key:

  fast      unthrottled (control: must commit, 200)
  slow      curl --limit-rate so the upload takes about 2 s

For each: client status/code/elapsed, the edge's identity/dependency/request events for that request id, and
the number of committed revisions carrying this run's marker. No credential is written out.

  probe_decision_lifetime.py [--trials N] [--out report.json]
"""
import argparse
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e2e_body_admission as e2e  # noqa: E402

SIZE = 200_000
RATES = {'fast': None, 'slow': '100K'}


def send(client, marker, rate):
    work = e2e.ROOT/'.tools/gw-overflow-e2e/requests'
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    body, headers, response = work/'dl-body', work/'dl-headers', work/'dl-response'
    doc = json.dumps({'name': marker, 'attributes': {},
                      'geometry': {'type': 'Polygon', 'coordinates': [[[77, 12], [77.1, 12], [77.1, 12.1], [77, 12.1], [77, 12]]]}}).encode()
    body.write_bytes(doc + b' ' * (SIZE - len(doc)))
    h = {'Content-Type': 'application/json', 'Origin': e2e.ORIGIN, 'X-CSRF-Token': client.csrf, 'Transfer-Encoding': 'chunked',
         'Idempotency-Key': 'dlife-' + secrets.token_hex(12), 'Cookie': '; '.join(f'{k}={v}' for k, v in client.cookies.items())}
    fd = os.open(headers, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(''.join(f'{k}: {v}\n' for k, v in h.items()) + 'Expect:\n')
    try:
        argv = ['curl', '--silent', '--show-error', '--http1.1', '--cacert', e2e.CA, '--max-time', '30', '--request', 'POST',
                '--header', '@' + str(headers), '--data-binary', '@' + str(body), '--dump-header', '-', '--output', str(response),
                '--write-out', '\n%{http_code}']
        if rate:
            argv += ['--limit-rate', rate]
        started = time.monotonic()
        out = subprocess.run(argv + [e2e.ORIGIN + '/api/v1/areas'], capture_output=True, text=True, timeout=60)
        elapsed = round(time.monotonic() - started, 3)
        lines = out.stdout.strip().splitlines()
        rid = next((l.split(':', 1)[1].strip() for l in lines if l.lower().startswith('x-request-id:')), '')
        try:
            value = json.loads(response.read_bytes())
            code = value.get('code') or (value.get('error') or {}).get('code')
        except (ValueError, OSError, AttributeError):
            code = None
        return {'status': int(lines[-1]) if lines and lines[-1].isdigit() else 'curl-exit-%d' % out.returncode,
                'code': code, 'elapsed_s': elapsed, 'request_id': rid}
    finally:
        for p in (body, headers, response):
            p.unlink(missing_ok=True)


def committed(marker):
    sql = "SELECT count(*) FROM spatial.area_revisions WHERE document::text LIKE '%" + marker + "%'"
    out = subprocess.run(['docker', 'exec', e2e.PROJECT+'-database-1', 'psql', '-X', '-At', '-U', 'maps_bootstrap', '-d', 'maps', '-c', sql],
                         capture_output=True, text=True, timeout=30)
    return int(out.stdout.strip()) if out.stdout.strip().isdigit() else out.stdout.strip() + out.stderr.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=int, default=3)
    parser.add_argument('--out', default=str(e2e.ROOT/'.tools/gw-overflow-e2e/decision-lifetime-report.json'))
    args = parser.parse_args()
    since = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 2))
    client = e2e.Client()
    e2e.provision(client.login())
    rows = []
    for trial in range(args.trials):
        for kind, rate in RATES.items():
            # A fresh sign-in activity window is not needed: each trial is well inside the 5-minute idle limit.
            marker = f'dlife-{kind}-{secrets.token_hex(6)}'
            row = {'trial': trial, 'kind': kind, **send(client, marker, rate)}
            row['committed'] = committed(marker)
            rows.append(row)
            print(json.dumps(row), flush=True)
    time.sleep(2)
    events = e2e.edge_events(since)
    for row in rows:
        row['edge'] = [{k: e.get(k) for k in ('msg', 'operation', 'stage', 'cause', 'status', 'code', 'error_kind', 'elapsed_ms', 'duration_seconds')
                        if k in e} for e in events if e.get('request_id') == row['request_id'] and e.get('msg') != 'span_completed']
    report = {'project': e2e.PROJECT, 'size_bytes': SIZE, 'rates': RATES, 'rows': rows}
    Path(args.out).write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps({'report': args.out, 'statuses': [(r['kind'], r['status'], r['code'], r['elapsed_s'], r['committed']) for r in rows]}))


if __name__ == '__main__':
    main()
