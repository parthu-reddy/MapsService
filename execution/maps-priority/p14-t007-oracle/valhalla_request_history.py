#!/usr/bin/env python3
"""Local leak check for Valhalla's HTTP layer (prime_server 0.12.0). It needs Docker on this Mac; see VALHALLA-MEMORY.md.

    python3 valhalla_request_history.py --graph <folder with tiles/> --image <pinned Valhalla image already on this Mac>

It answers one question: does the engine keep memory for every answered request, and which setting stops it? It is not a
performance measurement. It sends only /status, so no route is computed and a tiny graph is enough. Three cases, each in a
fresh container with a 1 GiB limit and two CPUs, on a loopback port:
  current   the serving configuration as deployed, two connections kept open
  timeout   httpd.service.timeout_seconds = 60, connections kept open
  both      the same timeout, and each connection closed after 1,000 requests
It never pulls an image, and removes only the containers it created.
"""
import argparse
import http.client
import json
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SERVING = ROOT/'internal/countryrouting/testdata/valhalla-serving.json'
TUNABLES = 'GLIBC_TUNABLES=glibc.malloc.trim_threshold=134217728:glibc.malloc.mmap_threshold=33554432'
WARM, REQUESTS, CONNECTIONS, RECYCLE, TIMEOUT = 40_000, 200_000, 2, 1_000, 60
CASES = {'current': (-1, None), 'timeout': (TIMEOUT, None), 'both': (TIMEOUT, RECYCLE)}


def judge(readings):
    """Bytes kept per request in each case, and whether they support the explanation. Expected for current: about 80."""
    kept = {name: (r['loaded'] - r['warm'])/REQUESTS for name, r in readings.items()}
    return dict(bytes_per_request={k: round(v, 1) for k, v in kept.items()},
                jump_mib={k: round((r['closed'] - r['loaded'])/2**20, 1) for k, r in readings.items()},
                leak_reproduced=50 <= kept['current'] <= 120,
                fix_holds=kept['both'] <= 0.25*kept['current'] and readings['both']['closed'] - readings['both']['loaded'] < 8 << 20)


def docker(*args):
    return subprocess.run(['docker', *args], check=True, capture_output=True, text=True, timeout=60).stdout.strip()


def anon(name):
    stat = docker('exec', name, 'cat', '/sys/fs/cgroup/memory.stat')
    return int(next(line.split()[1] for line in stat.splitlines() if line.startswith('anon ')))


def client(port):
    return http.client.HTTPConnection('127.0.0.1', port, timeout=30)


def ask(connection, close=False):
    connection.request('GET', '/status', headers={'Connection': 'close'} if close else {})
    response = connection.getresponse()
    response.read()
    if response.status != 200:
        raise RuntimeError(f'status {response.status}')


def send(port, connections, count, recycle):
    errors = []

    def work(slot):
        try:
            for n in range(1, count//len(connections) + 1):
                last = bool(recycle) and n % recycle == 0
                ask(connections[slot], close=last)
                if last:
                    connections[slot].close()
                    connections[slot] = client(port)
        except Exception as error:
            errors.append(error)
    threads = [threading.Thread(target=work, args=(slot,)) for slot in range(len(connections))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    if errors:
        raise errors[0]


def run(case, image, graph, folder):
    timeout, recycle = CASES[case]
    config = json.loads(SERVING.read_text())
    config['httpd']['service']['timeout_seconds'] = timeout
    path = Path(folder)/f'{case}.json'
    path.write_text(json.dumps(config))
    path.chmod(0o644)
    name = f'valhalla-history-{case}-{uuid.uuid4().hex[:8]}'
    docker('run', '--detach', '--pull', 'never', '--name', name, '--memory', '1g', '--cpus', '2', '--read-only', '--tmpfs', '/tmp',
           '--env', TUNABLES, '--log-driver', 'none', '--publish', '127.0.0.1::8002',
           '--volume', f'{graph}:/output:ro', '--volume', f'{path}:/runtime/valhalla.json:ro',
           '--entrypoint', 'valhalla_service', image, '/runtime/valhalla.json', '2')
    try:
        port = int(docker('port', name, '8002/tcp').splitlines()[0].rsplit(':', 1)[1])
        for attempt in range(60):
            try:
                ask(client(port), close=True)
                break
            except (OSError, http.client.HTTPException):
                if attempt == 59:
                    raise
                time.sleep(0.5)
        connections = [client(port) for _ in range(CONNECTIONS)]
        settle = TIMEOUT + 5 if timeout > 0 else 2  # let the timeout expire what it is meant to expire
        send(port, connections, WARM, recycle)
        time.sleep(settle)
        warm = anon(name)
        send(port, connections, REQUESTS, recycle)
        time.sleep(settle)
        loaded = anon(name)
        [c.close() for c in connections]
        time.sleep(0.2)
        started = time.monotonic()
        ask(client(port), close=True)
        stall = time.monotonic() - started
        time.sleep(10)
        return dict(warm=warm, loaded=loaded, closed=anon(name), first_answer_after_close_seconds=round(stall, 3))
    finally:
        subprocess.run(['docker', 'rm', '--force', name], capture_output=True, timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--image', required=True)
    parser.add_argument('--graph', required=True, type=Path)
    args = parser.parse_args()
    if not (args.graph/'tiles').is_dir():
        parser.error('the graph folder has no tiles/')
    readings = {}
    with tempfile.TemporaryDirectory(dir=args.graph.resolve().parent) as folder:
        for case in CASES:
            readings[case] = run(case, args.image, args.graph.resolve(), folder)
            print(case, json.dumps(readings[case]), flush=True)
    verdict = judge(readings)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict['leak_reproduced'] and verdict['fix_holds'] else 2


if __name__ == '__main__':
    sys.exit(main())
