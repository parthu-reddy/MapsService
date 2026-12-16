#!/usr/bin/env python3
"""Measure the operator Mac -> staging VM network path over the SSH access that already works (P14-T004 E15).

    python3 scripts/performance/path_probe.py [--megabytes 200] [--samples 3] [--streams 1,4] [--out DIR]

Before asking for the temporary origin rule (H28-LOAD), this checks whether the path can carry a load mix at all.
- Downstream throughput (VM to Mac, the direction responses travel): the VM writes N MB of zeros to stdout, and ssh
  carries them uncompressed (no -C), so the bytes cross the wire. Each sample runs k parallel ssh streams; their total
  bytes over wall time is the sample's rate. ssh's cipher costs CPU, so the result is a lower bound for plain TLS on
  the same route.
- RTT: TCP connect time to the VM's ssh port, several samples.
The receipt goes to <out>/<stamp>-path.json. The VM's address and the Mac's public address never appear in it.
"""
import argparse
import json
import socket
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import remote  # noqa: E402


def mbps(nbytes, seconds):
    return nbytes * 8 / seconds / 1e6


def stream(target, megabytes):
    """Bytes received from one ssh stream of `megabytes` MB of zeros, and its seconds."""
    command = [*remote.ssh_argv(target), f'head -c {megabytes * 1000000} /dev/zero']
    start = time.monotonic()
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        got = 0
        while chunk := proc.stdout.read(1 << 20):
            got += len(chunk)
        proc.wait(timeout=60)
    return got, time.monotonic() - start, proc.returncode


def sample(target, megabytes, streams):
    start = time.monotonic()
    with ThreadPoolExecutor(streams) as pool:
        results = list(pool.map(lambda _: stream(target, megabytes), range(streams)))
    wall = time.monotonic() - start
    total = sum(r[0] for r in results)
    ok = all(r[2] == 0 and r[0] == megabytes * 1000000 for r in results)
    return dict(streams=streams, megabytes_each=megabytes, bytes=total, seconds=round(wall, 3), mbps=round(mbps(total, wall), 1), complete=ok)


def rtt_ms(host, port=22, samples=10):
    out = []
    for _ in range(samples):
        start = time.monotonic()
        with socket.create_connection((host, port), timeout=10):
            out.append((time.monotonic() - start) * 1000)
        time.sleep(0.2)
    return dict(samples=len(out), min=round(min(out), 1), median=round(statistics.median(out), 1), max=round(max(out), 1))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--megabytes', type=int, default=200)
    parser.add_argument('--samples', type=int, default=3)
    parser.add_argument('--streams', default='1,4')
    parser.add_argument('--out', type=Path, default=ROOT/'evidence/P14/P14-T004/path-probe')
    args = parser.parse_args(argv)
    target = remote.load_target()
    started = datetime.now(timezone.utc)
    receipt = dict(operation='path_probe', started_at_utc=started.isoformat(), direction='vm_to_mac', transport='ssh, uncompressed',
                   target='staging VM (address withheld)', rtt_ms=rtt_ms(target['host']), throughput=[])
    for streams in [int(s) for s in args.streams.split(',')]:
        for _ in range(args.samples):
            receipt['throughput'].append(sample(target, args.megabytes, streams))
            print(json.dumps(receipt['throughput'][-1]), flush=True)
    by = {}
    for s in receipt['throughput']:
        by.setdefault(s['streams'], []).append(s['mbps'])
    receipt['summary_mbps'] = {str(k): dict(min=min(v), median=statistics.median(v), max=max(v)) for k, v in by.items()}
    receipt['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out/f"{started.strftime('%Y%m%dT%H%M%SZ')}-path.json"
    path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(dict(receipt=str(path.relative_to(ROOT)), rtt_ms=receipt['rtt_ms'], summary_mbps=receipt['summary_mbps'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
