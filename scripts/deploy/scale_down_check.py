#!/usr/bin/env python3
"""Scale Valhalla to two replicas and back on the VM while probing: a scale-down must not fail a request.

    python3 scripts/deploy/scale_down_check.py

On 20 December 2026 both P14-T006 calibrations saw the release context fail while maps-autoscale.service removed the
second replica. The check holds the rollout lock for the whole run, so neither a deploy nor the autoscaler changes the
replicas meanwhile, and always ends at one replica. Exit 0 when every release context request answered 200, else 2.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402
import stack  # noqa: E402

SERVICE = 'valhalla'

PROBE = r'''
import collections, http.client, json, shlex, socket, ssl, subprocess, sys, threading, time
host, compose, project, service = sys.argv[1], shlex.split(sys.argv[2]), sys.argv[3], sys.argv[4]

def run(*command):
    return subprocess.run(command, capture_output=True, text=True, timeout=240, check=True).stdout

def scale(count):
    run(*compose, 'up', '--detach', '--no-deps', '--no-recreate', '--pull', 'never', '--wait', '--scale', f'{service}={count}', service)

def replicas():
    ids = run('docker', 'ps', '-q', '--filter', f'label=com.docker.compose.project={project}',
              '--filter', f'label=com.docker.compose.service={service}').split()
    found = {}
    for cid in ids:
        name, address = run('docker', 'inspect', '-f', '{{.Name}} {{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}', cid).split()
        found[name.lstrip('/')] = address
    return found

context = ssl.create_default_context(cafile='/opt/maps/runtime/private/origin.crt')
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN

def release_status():
    c = http.client.HTTPSConnection(host, timeout=10)
    c.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=10), server_hostname=host)
    c.request('GET', '/api/v1/release/v1/context', headers={'Host': host, 'User-Agent': 'maps-scale-down-check/1'})
    r = c.getresponse(); r.read(); c.close()
    return r.status

def replica_status(address):
    c = http.client.HTTPConnection(address, 8002, timeout=2)
    c.request('GET', '/status')
    r = c.getresponse(); r.read(); c.close()
    return r.status

samples, stop = [], threading.Event()

def poll(target, probe, began):
    while not stop.is_set():
        at = time.monotonic()
        try:
            answer = str(probe())
        except Exception as failure:  # a finite class name only
            answer = type(failure).__name__
        samples.append((target, round(at - began[0], 2), answer))
        time.sleep(0.1)

try:
    scale(2)
    both = replicas()
    assert len(both) == 2, 'two_replicas_required'
    began = [time.monotonic()]
    probes = {'context': release_status}
    probes.update({name: (lambda a=address: replica_status(a)) for name, address in both.items()})
    threads = [threading.Thread(target=poll, args=(n, p, began)) for n, p in probes.items()]
    for t in threads:
        t.start()
    time.sleep(5)
    down_from = round(time.monotonic() - began[0], 2)
    scale(1)
    down_to = round(time.monotonic() - began[0], 2)
    time.sleep(8)
    stop.set()
    for t in threads:
        t.join()
    left = replicas()
    report = dict(down_from=down_from, down_to=down_to, removed=sorted(set(both) - set(left)), targets={})
    for name in probes:
        mine = [(at, answer) for target, at, answer in samples if target == name]
        other = [(at, answer) for at, answer in mine if answer != '200']
        report['targets'][name] = dict(samples=len(mine), answers=dict(collections.Counter(a for _, a in mine)),
                                       first_not_200=other[0] if other else None, last_not_200=other[-1] if other else None)
    print('report=' + json.dumps(report, sort_keys=True))
finally:
    stop.set()
    scale(1)
'''


def script(host):
    """The VM script: the probe under the rollout lock."""
    args = ' '.join(f"'{value}'" for value in (host, stack.COMPOSE, stack.PROJECT, SERVICE))
    return (f'exec 9>{stack.SERVER_RUNTIME}/.up.lock\nflock -w 120 9 || {{ echo rollout_lock_held >&2; exit 3; }}\n'
            f"python3 - {args} <<'PY'\n{PROBE}\nPY\n")


def verdict(report):
    """Passed only when the context was probed throughout and never answered anything but 200."""
    context = report['targets']['context']
    return bool(report['removed']) and context['samples'] > 20 and set(context['answers']) == {'200'}


def main():
    target = remote.load_target()
    host = stack.load_config()['public_hostname']
    out = remote.run(target, script(host), 'scale_down_check', 'drill', root=True, timeout=600)
    report = json.loads(out.split('report=', 1)[1])
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if verdict(report) else 2


if __name__ == '__main__':
    raise SystemExit(main())
