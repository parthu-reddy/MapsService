#!/usr/bin/env python3
"""Probe: are valid area uploads bounded by progress rather than by a fixed 2 s / 3 s total?

Each row sends one valid area document padded with JSON whitespace through proxy -> ApiGateway -> edge:

  large-fast   6,000,000 bytes, unthrottled (control)
  large-slow   6,000,000 bytes at 1 MB/s (~6 s): expected 200 with 1 commit. Before the
               change: 408 UPLOAD_TIMEOUT from the gateway at its fixed 2 s total.
  medium-slow  600,000 bytes at 200 KB/s (~3 s, above the 128 KiB/s floor): expected 200.
  trickle      200,000 bytes at 20 KB/s (below the floor): expected 408 UPLOAD_TIMEOUT, 0 commits.

Each row records status/code/elapsed, the edge events for its request id and the committed revisions
carrying its marker. No credential is written out.

  probe_progress_upload.py [--trials N] [--out report.json]
"""
import argparse
import json
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e2e_body_admission as e2e  # noqa: E402
import probe_decision_lifetime as dl  # noqa: E402

CASES = {'large-fast': (6_000_000, None), 'large-slow': (6_000_000, '1M'),
         'medium-slow': (600_000, '200K'), 'trickle': (200_000, '20K')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=int, default=2)
    parser.add_argument('--out', default=str(e2e.ROOT/'.tools/gw-overflow-e2e/progress-upload-report.json'))
    args = parser.parse_args()
    since = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 2))
    client = e2e.Client()
    e2e.provision(client.login())
    rows = []
    for trial in range(args.trials):
        for kind, (size, rate) in CASES.items():
            dl.SIZE = size
            marker = f'pupl-{kind}-{secrets.token_hex(6)}'
            row = {'trial': trial, 'kind': kind, 'size_bytes': size, 'rate': rate, **dl.send(client, marker, rate)}
            row['committed'] = dl.committed(marker)
            rows.append(row)
            print(json.dumps(row), flush=True)
    time.sleep(2)
    events = e2e.edge_events(since)
    for row in rows:
        row['edge'] = [{k: e.get(k) for k in ('msg', 'operation', 'stage', 'cause', 'status', 'code', 'error_kind', 'elapsed_ms')
                        if k in e} for e in events if e.get('request_id') == row['request_id'] and e.get('msg') != 'span_completed']
    report = {'project': e2e.PROJECT, 'cases': CASES, 'rows': rows}
    Path(args.out).write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps({'report': args.out, 'statuses': [(r['kind'], r['status'], r['code'], r['elapsed_s'], r['committed']) for r in rows]}))


if __name__ == '__main__':
    main()
