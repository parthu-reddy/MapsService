#!/usr/bin/env python3
"""Probe the two remaining ways a valid signed-in area create could be told to sign in again.

A Java decision is valid for about 750 ms at the edge (1 s `decisionLimit` minus 250 ms clock skew).

  lockwait  fast upload; an owned admin session holds EXCLUSIVE on spatial.actor_authorities for
            1.4 s, so the write's FOR SHARE waits past the decision. Expected after the fix: 200,
            1 commit (the commit renews the decision). Before: 401, 0 commits.
  outage    slow upload (~2 s at 100 KB/s); the owned Java IdentityService container is stopped
            0.6 s into the upload and restarted afterwards. Expected after the fix: 503, 0 commits
            (Java is unreachable). Before: 401 AUTHENTICATION_REQUIRED, 0 commits.
  control   fast upload, no interference: 200, 1 commit.

Each row records status/code/elapsed, the edge's identity events for that request id and the
committed revisions carrying the row's marker. No credential is written out.

  probe_residual_401.py [--trials N] [--out report.json]
"""
import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e2e_body_admission as e2e  # noqa: E402
import probe_decision_lifetime as dl  # noqa: E402

IDENTITY = e2e.PROJECT + '-identity-1'


def psql(sql, timeout=30):
    return subprocess.run(['docker', 'exec', '-i', e2e.PROJECT+'-database-1', 'psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1',
                           '-U', 'maps_bootstrap', '-d', 'maps'], input=sql, text=True, capture_output=True, timeout=timeout)


def healthy(name, limit=120):
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        out = subprocess.run(['docker', 'inspect', '--format', '{{.State.Health.Status}}', name], capture_output=True, text=True, timeout=30)
        if out.stdout.strip() == 'healthy':
            return True
        time.sleep(1)
    return False


def lockwait(client, marker):
    holder = threading.Thread(target=psql, args=('BEGIN; LOCK TABLE spatial.actor_authorities IN EXCLUSIVE MODE; '
                                                 'SELECT pg_sleep(1.4); COMMIT;',))
    holder.start()
    time.sleep(0.3)  # the lock is held before the request is sent
    row = dl.send(client, marker, None)
    holder.join()
    return row


def outage(client, marker):
    def stop():
        time.sleep(0.6)
        subprocess.run(['docker', 'stop', '--time', '0', IDENTITY], capture_output=True, timeout=60)
    stopper = threading.Thread(target=stop)
    stopper.start()
    row = dl.send(client, marker, '100K')
    stopper.join()
    subprocess.run(['docker', 'start', IDENTITY], capture_output=True, check=True, timeout=60)
    row['identity_restarted_healthy'] = healthy(IDENTITY)
    return row


KINDS = {'control': lambda c, m: dl.send(c, m, None), 'lockwait': lockwait, 'outage': outage}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=int, default=3)
    parser.add_argument('--out', default=str(e2e.ROOT/'.tools/gw-overflow-e2e/residual-401-report.json'))
    args = parser.parse_args()
    assert healthy(IDENTITY, 10), IDENTITY + ' is not the healthy owned identity container'
    since = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 2))
    client = e2e.Client()
    e2e.provision(client.login())
    rows = []
    for trial in range(args.trials):
        for kind, run in KINDS.items():
            marker = f'r401-{kind}-{trial}-{time.time_ns() % 10**9}'
            row = {'trial': trial, 'kind': kind, **run(client, marker)}
            row['committed'] = dl.committed(marker)
            rows.append(row)
            print(json.dumps(row), flush=True)
    time.sleep(2)
    events = e2e.edge_events(since)
    for row in rows:
        row['edge'] = [{k: e.get(k) for k in ('msg', 'operation', 'stage', 'cause', 'status', 'code', 'error_kind', 'elapsed_ms')
                        if k in e} for e in events if e.get('request_id') == row['request_id'] and e.get('msg') != 'span_completed']
    report = {'project': e2e.PROJECT, 'size_bytes': dl.SIZE, 'kinds': list(KINDS), 'rows': rows}
    Path(args.out).write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps({'report': args.out, 'statuses': [(r['kind'], r['status'], r['code'], r['elapsed_s'], r['committed']) for r in rows]}))


if __name__ == '__main__':
    main()
