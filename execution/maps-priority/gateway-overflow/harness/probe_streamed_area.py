#!/usr/bin/env python3
"""Probe: what the Go edge does with a chunked area POST that crosses the gateway's 10,000,000-byte limit.

Each upload carries a valid Idempotency-Key, so the edge reaches its body read; the E2E's generic
body() sends none, so its area case is refused from headers before any body byte is read.

  exact      valid document padded with whitespace to exactly 10,000,000 bytes (control: must commit)
  over       the same document padded to 10,000,100 bytes (the PR 28 record's experiment)
  over-json  unterminated JSON string of 10,000,001 bytes

For each: client status/code/hop, the edge's request_completed status/code, and the number of
committed revisions whose document name is this run's marker. No credential is written out.
"""
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e2e_body_admission as e2e  # noqa: E402

LIMIT = 10_000_000


def payload(kind, marker, size):
    if kind == 'over-json':
        return b'{"name":"' + b'a' * (size - 9)
    doc = json.dumps({'name': marker, 'attributes': {},
                      'geometry': {'type': 'Polygon', 'coordinates': [[[77, 12], [77.1, 12], [77.1, 12.1], [77, 12.1], [77, 12]]]}}).encode()
    return doc + b' ' * (size - len(doc))


def send(client, data):
    work = e2e.ROOT/'.tools/gw-overflow-e2e/requests'
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    body, headers, response = work/'probe-body', work/'probe-headers', work/'probe-response'
    body.write_bytes(data)
    h = {'Content-Type': 'application/json', 'Origin': e2e.ORIGIN, 'X-CSRF-Token': client.csrf, 'Transfer-Encoding': 'chunked',
         'Idempotency-Key': 'gwovf-' + secrets.token_hex(12),
         'Cookie': '; '.join(f'{k}={v}' for k, v in client.cookies.items())}
    fd = os.open(headers, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(''.join(f'{k}: {v}\n' for k, v in h.items()) + 'Expect:\n')
    try:
        started = time.monotonic()
        out = subprocess.run(['curl', '--silent', '--show-error', '--http1.1', '--cacert', e2e.CA, '--max-time', '60', '--request', 'POST',
                              '--header', '@' + str(headers), '--data-binary', '@' + str(body), '--dump-header', '-', '--output', str(response),
                              '--write-out', '\n%{http_code}', e2e.ORIGIN + '/api/v1/areas'], capture_output=True, text=True, timeout=90)
        elapsed = round(time.monotonic() - started, 3)
        lines = out.stdout.strip().splitlines()
        rid = next((l.split(':', 1)[1].strip() for l in lines if l.lower().startswith('x-request-id:')), '')
        try:
            code = json.loads(response.read_bytes())
            code = code.get('code') or (code.get('error') or {}).get('code')
        except (ValueError, OSError, AttributeError):
            code = None
        return {'status': int(lines[-1]) if lines and lines[-1].isdigit() else 'curl-exit-%d' % out.returncode, 'code': code,
                'answered_by': 'edge' if rid else 'gateway', 'request_id': rid, 'client_seconds': elapsed}
    finally:
        for p in (body, headers, response):
            p.unlink(missing_ok=True)


def committed(marker):
    sql = f"SELECT count(*) FROM spatial.area_revisions WHERE document->>'name' = '{marker}';"
    return int(subprocess.run(['docker', 'exec', e2e.PROJECT+'-database-1', 'psql', '-X', '-qtA', '-U', 'maps_bootstrap', '-d', 'maps', '-c', sql],
                              capture_output=True, text=True, check=True, timeout=30).stdout.strip())


def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    started = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 2))
    client = e2e.Client()
    e2e.provision(client.login())
    rows = []
    plan = [('exact', LIMIT)] + [('over', LIMIT + 100), ('over-json', LIMIT + 1)] * trials
    for kind, size in plan:
        marker = 'gwovf-' + kind + '-' + secrets.token_hex(4)
        row = {'kind': kind, 'size': size, 'marker': marker, **send(client, payload(kind, marker, size))}
        rows.append(row)
    time.sleep(3)
    by_request = {}
    for e in e2e.edge_events(started):
        if e.get('request_id'):
            by_request.setdefault(e['request_id'], []).append(e)
    for row in rows:
        done = [e for e in by_request.get(row['request_id'], []) if e.get('msg') == 'request_completed']
        row['edge_completed'] = [{'status': e.get('status'), 'code': e.get('code'), 'seconds': e.get('duration_seconds')} for e in done]
        row['committed_revisions'] = committed(row['marker'])
        print(json.dumps(row), flush=True)
    # A gateway refusal carries no edge request id, so list every edge area write in the window, in order.
    writes = [{'status': e.get('status'), 'code': e.get('code'), 'seconds': e.get('duration_seconds'), 'request_id': e.get('request_id')}
              for rid in by_request for e in by_request[rid] if e.get('msg') == 'request_completed' and e.get('operation') == 'area_mutation']
    print(json.dumps({'edge_area_writes': writes}), flush=True)
    problems = []
    for row in rows:
        if row['kind'] == 'exact' and (row['status'] != 200 or row['committed_revisions'] != 1):
            problems.append(('control did not commit', row['marker']))
        if row['kind'] != 'exact' and (row['status'] != 413 or row['code'] != 'PAYLOAD_TOO_LARGE' or row['answered_by'] != 'gateway'
                                       or row['committed_revisions']):
            problems.append(('overflow not refused by the gateway alone', row['marker']))
    print(json.dumps({'rows': len(rows), 'problems': problems}))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
