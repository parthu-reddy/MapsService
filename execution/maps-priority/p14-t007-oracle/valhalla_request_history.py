#!/usr/bin/env python3
"""Local leak check for Valhalla's HTTP layer (prime_server 0.12.0). It needs Docker on this Mac; see VALHALLA-MEMORY.md.

    python3 valhalla_request_history.py --graph <folder with tiles/> --image <pinned Valhalla image already on this Mac> --patched <image built from deploy/Dockerfile.valhalla>

It answers one question: does the engine keep memory for every answered request, and which setting stops it? It is not a
performance measurement. It sends only /status, so no route is computed and a tiny graph is enough. Two cases side by side, each in a
fresh container with a 1 GiB limit, on a loopback port, at a steady 500 requests a second for 40 minutes. Memory is judged from
minute 15 on: every worker remembers an interrupt for 600 s (INTERRUPT_AGE_CUTOFF), so before that a fixed engine grows too,
up to a level, while an unfixed one never stops.
  current   the pinned image, no request timeout, two connections kept open (the engine as deployed until 24 December 2026)
  patched   the patched image, httpd.service.timeout_seconds = 60, two connections kept open
The runs of 24 December 2026 also had the pinned image with the timeout, with recycled connections and with both (see commit 5750b7ae4).
--client instead runs the release service's own engine client (internal/routinggraph engine_connection_integration_test.go,
needs Go on PATH) against the pinned engine: once with the serving timeout, once with a 0 s timeout to see the 504.
--connections instead asks whether the engine keeps memory for every closed connection: one container with the timeout, 10,000
connections of one request each that the engine closes, then 10,000 that the client closes. About 700 bytes a connection is
expected from the interrupts alone; 20 KB or more means the connection itself is kept, 3 KB or less that it is not.
It never pulls an image, and removes only the containers it created.
"""
import argparse
import concurrent.futures
import contextlib
import http.client
import json
import os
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
CLOSED = 10_000
RATE, WINDOW, SECONDS, CONNECTIONS, TIMEOUT = 500, 900, 2400, 2, 60
CASES = {'current': -1, 'patched': TIMEOUT}


def slope(samples):
    """Bytes kept per request after the window: the least-squares line through (requests sent, memory)."""
    points = [(sent, memory) for at, sent, memory in samples if at >= WINDOW]
    x, y = (sum(p[k] for p in points)/len(points) for k in (0, 1))
    return sum((a - x)*(b - y) for a, b in points)/sum((a - x)**2 for a, _ in points)


def judge(readings):
    """Whether the readings support the explanation, and the fix. Expected bytes for current: about 80."""
    if set(readings) != set(CASES):
        return dict(incomplete=sorted(set(CASES) - set(readings)))
    kept = {name: slope(r['samples']) for name, r in readings.items()}
    jump = {name: (r['closed'] - r['samples'][-1][2])/2**20 for name, r in readings.items()}
    return dict(bytes_per_request={k: round(v, 1) for k, v in kept.items()}, jump_mib={k: round(v, 1) for k, v in jump.items()},
                leak_reproduced=50 <= kept['current'] <= 120 and jump['current'] > 32,
                fix_holds=kept['patched'] <= 0.1*kept['current'] and jump['patched'] < 8)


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


def send(connections, sent, stop):
    """Each connection keeps to its share of RATE until stop is set. Errors end the case."""
    errors = []

    def work(slot):
        try:
            started, n = time.monotonic(), 0
            while not stop.is_set():
                n += 1
                ask(connections[slot])
                sent[slot] = n
                time.sleep(max(0, started + n*len(connections)/RATE - time.monotonic()))
        except Exception as error:
            errors.append(error)
    threads = [threading.Thread(target=work, args=(slot,), daemon=True) for slot in range(len(connections))]
    [t.start() for t in threads]
    return threads, errors


@contextlib.contextmanager
def engine(label, timeout, image, graph, folder):
    config = json.loads(SERVING.read_text())
    config['httpd']['service']['timeout_seconds'] = timeout
    path = Path(folder)/f'{label}.json'
    path.write_text(json.dumps(config))
    path.chmod(0o644)
    name = f'valhalla-history-{label}-{uuid.uuid4().hex[:8]}'
    try:
        docker('run', '--detach', '--pull', 'never', '--name', name, '--memory', '1g', '--cpus', '1', '--read-only', '--tmpfs', '/tmp',
               '--env', TUNABLES, '--log-driver', 'none', '--publish', '127.0.0.1::8002',
               '--volume', f'{graph}:/output:ro', '--volume', f'{path}:/runtime/valhalla.json:ro',
               '--entrypoint', 'valhalla_service', image, '/runtime/valhalla.json', '2')
        port = int(docker('port', name, '8002/tcp').splitlines()[0].rsplit(':', 1)[1])
        for attempt in range(60):
            try:
                ask(client(port), close=True)
                break
            except (OSError, http.client.HTTPException):
                if attempt == 59:
                    raise
                time.sleep(0.5)
        yield name, port
    finally:
        subprocess.run(['docker', 'rm', '--force', name], capture_output=True, timeout=60)


def run_client(image, graph, folder):
    codes = []
    for label, timeout, variable in (('serving', TIMEOUT, 'MAPS_VALHALLA_URL'), ('zero', 0, 'MAPS_VALHALLA_TIMEOUT_URL')):
        with engine(label, timeout, image, graph, folder) as (_, port):
            codes.append(subprocess.run(['go', 'test', '-tags', 'integration', '-count=1', '-v', '-run', 'RealEngine', './internal/routinggraph'],
                                        cwd=ROOT, env={**os.environ, variable: f'http://127.0.0.1:{port}'}, timeout=600).returncode)
    return max(codes)


def run_connections(image, graph, folder):
    """Bytes kept per closed connection, by who closes it, at 100 connections a second."""
    kept = {}
    with engine('connections', TIMEOUT, image, graph, folder) as (name, port):
        for _ in range(500):  # what the first requests allocate once
            ask(client(port), close=True)
        time.sleep(10)
        for closer in ('engine', 'client'):
            before, started = anon(name), time.monotonic()
            for n in range(1, CLOSED + 1):
                connection = client(port)
                ask(connection, close=closer == 'engine')
                connection.close()
                time.sleep(max(0, started + n/100 - time.monotonic()))
                if n % 1_000 == 0:
                    print(closer, n, round(time.monotonic() - started), anon(name), flush=True)
            time.sleep(10)
            sockets = docker('exec', name, 'sh', '-c', 'ls /proc/1/fd | wc -l')
            kept[closer] = dict(bytes_per_connection=round((anon(name) - before)/CLOSED), open_files=int(sockets))
    for result in kept.values():
        result['connection_kept'] = {True: 'yes', False: 'unclear'}[result['bytes_per_connection'] >= 20_000]
        if result['bytes_per_connection'] <= 3_000:
            result['connection_kept'] = 'no'
    print(json.dumps(kept, indent=2))
    return 0


def run(case, image, graph, folder):
    with engine(case, CASES[case], image, graph, folder) as (name, port):
        connections, sent, stop, samples = [client(port) for _ in range(CONNECTIONS)], [0]*CONNECTIONS, threading.Event(), []
        started = time.monotonic()
        threads, errors = send(connections, sent, stop)
        while (at := time.monotonic() - started) < SECONDS and not errors:
            samples.append((round(at), sum(sent), anon(name)))
            time.sleep(15)
        stop.set()
        [t.join() for t in threads]
        if errors:
            raise errors[0]
        samples.append((round(time.monotonic() - started), sum(sent), anon(name)))
        [c.close() for c in connections]
        time.sleep(0.2)
        closing = time.monotonic()
        ask(client(port), close=True)
        stall = time.monotonic() - closing
        time.sleep(10)
        return dict(closed=anon(name), first_answer_after_close_seconds=round(stall, 3), requests=sum(sent), samples=samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--image', required=True)
    parser.add_argument('--patched', help='the patched image, for the patched case')
    parser.add_argument('--graph', required=True, type=Path)
    parser.add_argument('--case', action='append', choices=tuple(CASES), help='only this case; repeatable (no verdict without all)')
    parser.add_argument('--client', action='store_true', help='test the release service\'s client against the real engine instead')
    parser.add_argument('--connections', action='store_true', help='measure what each closed connection keeps instead')
    args = parser.parse_args()
    if not (args.client or args.connections or args.patched or args.case == ['current']):
        parser.error('the patched case needs --patched')
    if not (args.graph/'tiles').is_dir():
        parser.error('the graph folder has no tiles/')
    readings = {}
    with tempfile.TemporaryDirectory(dir=args.graph.resolve().parent) as folder:
        if args.connections:
            return run_connections(args.image, args.graph.resolve(), folder)
        if args.client:
            return run_client(args.image, args.graph.resolve(), folder)
        with concurrent.futures.ProcessPoolExecutor(len(CASES)) as cases:  # a process each: one would not keep the rate
            running = {case: cases.submit(run, case, args.patched if case == 'patched' else args.image, args.graph.resolve(), folder) for case in args.case or CASES}
            for case, result in running.items():
                readings[case] = result.result()
                print(case, json.dumps(readings[case]), flush=True)
    verdict = judge(readings)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict.get('leak_reproduced') and verdict.get('fix_holds') else 2


if __name__ == '__main__':
    sys.exit(main())
