#!/usr/bin/env python3
"""Measure the operator Mac -> staging VM network path over the SSH access that already works (P14-T004 E15).

    python3 scripts/performance/path_probe.py [--megabytes 200] [--samples 3] [--streams 1,4] [--out DIR]
        [--via USER@HOST --via-key PATH --via-known-hosts FILE --label NAME]

Before asking for the temporary origin rule (H28-LOAD), this checks whether the path can carry a load mix at all.
- Downstream throughput (VM to Mac, the direction responses travel): the VM writes N MB of zeros to stdout, and ssh
  carries them uncompressed (no -C), so the bytes cross the wire. Each sample runs k parallel ssh streams; their total
  bytes over wall time is the sample's rate. ssh's cipher costs CPU, so the result is a lower bound for plain TLS on
  the same route.
- RTT: TCP connect time to the VM's ssh port, several samples.
With --via, the same samples run from another host (for a remote generator, the user's 16 Dec 2026 permission for
the P14-T004 rerun). A private ssh-agent holds only the staging key and is forwarded for that one session, so the key
is never copied. The staging host key, pinned from this Mac's known_hosts, goes into a temporary file on the remote
host for the session and is removed afterwards. The remote host times its own ssh downloads from the staging VM.
The receipt goes to <out>/<stamp>-path.json. No address (staging VM, Mac or remote host) appears in it.
"""
import argparse
import json
import os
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


def remote_samples(target, via, via_key, via_known_hosts, megabytes, streams, samples):
    """[(bytes, seconds, ok)] for each sample, timed on the remote host `via`."""
    pin = subprocess.run(['ssh-keygen', '-F', target['host']], capture_output=True, text=True, check=True).stdout
    pin = '\n'.join(line for line in pin.splitlines() if line and not line.startswith('#'))
    if not pin:
        raise SystemExit('the staging host key is not pinned in this Mac\'s known_hosts')
    script = f"""set -eu
kh=$(mktemp); trap 'rm -f "$kh"' EXIT; cat > "$kh" <<'PIN'
{pin}
PIN
one() {{ ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$kh" -o ConnectTimeout=15 {target['user']}@{target['host']} 'head -c {megabytes * 1000000} /dev/zero' | wc -c; }}
for s in $(seq {samples}); do
  start=$(date +%s.%N); out=$(mktemp)
  for k in $(seq {streams}); do one >> "$out" & done; wait
  end=$(date +%s.%N); echo "sample $(awk '{{t+=$1}} END {{print t}}' "$out") $start $end $(wc -l < "$out")"; rm -f "$out"
done
"""
    agent = subprocess.run(['ssh-agent', '-s'], capture_output=True, text=True, check=True).stdout
    env = dict(os.environ, **{k: v for k, v in (part.split('=', 1) for part in agent.replace(';', '\n').split() if '=' in part and part.startswith('SSH_A'))})
    try:
        subprocess.run(['ssh-add', '-q', target['ssh_key_path']], env=env, check=True, capture_output=True)
        done = subprocess.run(['ssh', '-A', '-i', via_key, '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes', '-o', f'UserKnownHostsFile={via_known_hosts}',
                               '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=15', via, 'bash -s'],
                              input=script, capture_output=True, text=True, env=env, timeout=3600)
    finally:
        subprocess.run(['ssh-agent', '-k'], env=env, capture_output=True)
    out = []
    for line in done.stdout.splitlines():
        if line.startswith('sample '):
            _, nbytes, start, end, count = line.split()
            out.append((int(nbytes), float(end) - float(start), int(count) == streams and int(nbytes) == streams * megabytes * 1000000))
    if len(out) != samples:
        raise SystemExit(f'remote probe failed (exit {done.returncode}, {len(out)} of {samples} samples)')
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--megabytes', type=int, default=200)
    parser.add_argument('--samples', type=int, default=3)
    parser.add_argument('--streams', default='1,4')
    parser.add_argument('--out', type=Path, default=ROOT/'evidence/P14/P14-T004/path-probe')
    parser.add_argument('--via', help='USER@HOST to measure from instead of this Mac')
    parser.add_argument('--via-key', help='ssh key for --via (stays on this Mac)')
    parser.add_argument('--via-known-hosts', help='known_hosts file pinning --via')
    parser.add_argument('--label', default='mac', help='name of the measuring host in the receipt (no address)')
    args = parser.parse_args(argv)
    target = remote.load_target()
    started = datetime.now(timezone.utc)
    receipt = dict(operation='path_probe', started_at_utc=started.isoformat(), direction=f'vm_to_{args.label}', transport='ssh, uncompressed',
                   target='staging VM (address withheld)', measured_from=args.label,
                   rtt_ms=None if args.via else rtt_ms(target['host']), throughput=[])
    for streams in [int(s) for s in args.streams.split(',')]:
        if args.via:
            for nbytes, seconds, ok in remote_samples(target, args.via, args.via_key, args.via_known_hosts, args.megabytes, streams, args.samples):
                receipt['throughput'].append(dict(streams=streams, megabytes_each=args.megabytes, bytes=nbytes, seconds=round(seconds, 3),
                                                  mbps=round(mbps(nbytes, seconds), 1), complete=ok))
                print(json.dumps(receipt['throughput'][-1]), flush=True)
            continue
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
