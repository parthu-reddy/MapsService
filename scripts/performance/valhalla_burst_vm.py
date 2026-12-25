#!/usr/bin/env python3
"""The server side of the 41-minute Valhalla test (valhalla_burst.py uploads and starts it, as root; never by hand).

It sends small /locate requests straight to the engine over two kept connections, closes them, and watches what closing
does to the engine. Once a second it reads the limits; the first one crossed ends the sending at once. A reading it cannot
take ends it too. The sending lives in this process only, so it ends however this process ends.

Written to the run folder: status.json, samples.jsonl, result.json. Only numbers and finite names: no address, no error text.
"""
import http.client
import json
import os
import signal
import socket
import ssl
import statistics
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import stress_guard

MIB = 1 << 20
MEMORY_LIMIT, AVAILABLE_FLOOR, DISK_FLOOR = 2304*MIB, 4096*MIB, 5120*MIB
DIRECTIONS_SECONDS, CONTACT_SECONDS, REQUEST_SECONDS, SERVING_EVERY = 3, 60, 10, 5
# Small spread of places in Bengaluru, the short route of valhalla_state.py among them.
PLACES = [(round(77.55 + 0.01*i, 3), round(12.93 + 0.01*j, 3)) for i in range(5) for j in range(4)]
ROUTE = [dict(lon=77.592, lat=12.97), dict(lon=77.608, lat=12.97)]


class Refused(Exception):
    """An answer that is not a 200."""


def crossed(now, first):
    """The limits one reading crosses, by name. first: the reading before any request."""
    out = stress_guard.breaches(now['available'], now['disk'], now['serving'], first['serving'], (AVAILABLE_FLOOR, DISK_FLOOR))
    if now['memory'] > MEMORY_LIMIT:
        out.append('memory_above_2304_mib')
    if now['limit_hits'] > first['limit_hits'] or now['kills'] > first['kills']:
        out.append('limit_hit')
    if now['heartbeat_age'] > CONTACT_SECONDS:
        out.append('contact_lost')
    return out


def heartbeat_age(folder):
    try:
        return time.time() - (folder/'heartbeat').stat().st_mtime
    except OSError:
        return float('inf')


class Server:
    """The live engine and the public path to it."""
    def __init__(self, spec, folder):
        self.host, self.folder = spec['host'], folder
        ids = stress_guard.run(['docker', 'ps', '-q', '--no-trunc', '--filter', f'label=com.docker.compose.project={stress_guard.PROJECT}',
                                '--filter', 'label=com.docker.compose.service=valhalla']).stdout.split()
        if len(ids) != 1:
            raise RuntimeError
        self.cgroup = Path(f'/sys/fs/cgroup/system.slice/docker-{ids[0]}.scope')
        self.engine = stress_guard.run(['docker', 'inspect', '-f', '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}', ids[0]]).stdout.strip()
        self.tls = ssl.create_default_context(cafile='/opt/maps/runtime/private/origin.crt')
        self.tls.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
        base = '/api/v1/release/'
        self.graph = urlsplit(urljoin(f'https://{self.host}{base}', self.public(base + 'v1/context')['services']['graph'])).path
        pins = self.public(self.graph + 'capabilities')
        self.route = dict(locations=ROUTE, profile='car', exclude_ferries=True, alternatives=False, routing_scope='country_development',
                          **{k: pins[k] for k in ('graph_release', 'coverage_snapshot', 'profile_gate')})

    def table(self, name):
        return {k: int(v) for k, v in (line.split() for line in (self.cgroup/name).read_text().splitlines())}

    def reading(self, serving=True):
        events, (available, disk) = self.table('memory.events'), stress_guard.host()
        return dict(memory=int((self.cgroup/'memory.current').read_text()), anon=self.table('memory.stat')['anon'], limit_hits=events['max'],
                    kills=events['oom_kill'], cpu_usec=self.table('cpu.stat')['usage_usec'], available=available, disk=disk,
                    serving=stress_guard.serving() if serving else None, heartbeat_age=heartbeat_age(self.folder))

    def connect(self):
        return http.client.HTTPConnection(self.engine, 8002, timeout=REQUEST_SECONDS)

    def close(self, connection):
        connection.close()

    def locate(self, connection, n):
        lon, lat = PLACES[n % len(PLACES)]
        connection.request('POST', '/locate', json.dumps(dict(locations=[dict(lon=lon, lat=lat)], costing='auto', verbose=False)),
                           {'Content-Type': 'application/json'})
        answer = connection.getresponse()
        answer.read()
        if answer.status != 200:
            raise Refused

    def public(self, path, body=None):
        """One request through the front door, as a visitor's browser sends it."""
        connection = http.client.HTTPSConnection(self.host, timeout=DIRECTIONS_SECONDS)
        try:
            connection.sock = self.tls.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=DIRECTIONS_SECONDS), server_hostname=self.host)
            connection.request('POST' if body else 'GET', path, json.dumps(body) if body else None,
                               {'Host': self.host, 'User-Agent': 'maps-valhalla-burst/1', 'Content-Type': 'application/json'})
            answer = connection.getresponse()
            raw = answer.read()
            if answer.status != 200:
                raise Refused
            return json.loads(raw)
        finally:
            connection.close()

    def directions(self):
        started = time.monotonic()
        self.public(self.graph + 'directions', self.route)
        return time.monotonic() - started


class Burst:
    def __init__(self, spec, world, folder):
        self.spec, self.world, self.folder = spec, world, folder
        self.halt, self.finished, self.reasons, self.lock = threading.Event(), threading.Event(), [], threading.Lock()
        self.phase, self.sent, self.first, self.samples, self.started = 'before', [0]*spec['connections'], None, [], time.monotonic()

    def stop(self, reason):
        with self.lock:
            if reason not in self.reasons:
                self.reasons.append(reason)
        self.halt.set()

    def write(self, name, value):
        part = self.folder/f'{name}.part'
        part.write_text(json.dumps(value, sort_keys=True))
        part.replace(self.folder/name)

    def status(self, state):
        self.write('status.json', dict(state=state, phase=self.phase, sent=sum(self.sent), stopped=self.reasons,
                                       memory_mib=round(self.samples[-1]['memory']/MIB) if self.samples else None))

    def look(self, tick):
        """One reading against every limit. Anything unreadable stops the run."""
        try:
            now = self.world.reading(serving=tick % SERVING_EVERY == 0)
            if self.first is None:
                self.first = now
            for reason in crossed(now, self.first):
                self.stop(reason)
            if (self.folder/'stop').exists():
                self.stop('asked_to_stop')
            if time.monotonic() - self.started > self.spec['hard_seconds']:
                self.stop('time_limit')
            now = dict({k: v for k, v in now.items() if k != 'serving'}, t=round(time.monotonic() - self.started, 2), phase=self.phase, sent=sum(self.sent))
            self.samples.append(now)
            with open(self.folder/'samples.jsonl', 'a') as file:
                file.write(json.dumps(now, sort_keys=True) + '\n')
            self.status('running')
        except Exception:
            self.stop('reading_failed')

    def watch(self):
        tick = 0
        while not self.finished.wait(self.spec['tick_seconds']):
            tick += 1
            self.look(tick)

    def probe(self):
        """One directions request; over DIRECTIONS_SECONDS or anything but a 200 stops the run."""
        try:
            if self.world.directions() > DIRECTIONS_SECONDS:
                self.stop('directions_slow')
        except TimeoutError:
            self.stop('directions_slow')
        except Exception:
            self.stop('directions_failed')

    def probes(self):
        while not self.finished.wait(self.spec['probe_seconds']):
            self.probe()

    def send(self, slot, connection):
        share, rate = self.spec['requests']//self.spec['connections'], self.spec['rate']/self.spec['connections']
        started = time.monotonic()
        try:
            for n in range(1, share + 1):
                if self.halt.wait(max(0, started + n/rate - time.monotonic())):
                    return
                self.world.locate(connection, n)
                self.sent[slot] = n
        except Exception:
            self.stop('request_failed')

    def load(self):
        connections = []
        try:
            for _ in range(self.spec['connections']):
                connections.append(self.world.connect())
            threads = [threading.Thread(target=self.send, args=pair, daemon=True) for pair in enumerate(connections)]
            [t.start() for t in threads]
            [t.join() for t in threads]
            if not self.halt.is_set():
                self.phase = 'closing'
        except Exception:
            self.stop('request_failed')
        finally:
            for connection in connections:
                self.world.close(connection)

    def first_answer(self):
        """Seconds until the engine answers a new connection, asked right after the old ones closed."""
        started, connection = time.monotonic(), None
        try:
            connection = self.world.connect()
            self.world.locate(connection, 0)
            return time.monotonic() - started
        except Exception:
            self.stop('request_failed')
        finally:
            if connection is not None:
                self.world.close(connection)

    def run(self):
        answer = None
        self.look(0)
        if not self.halt.is_set():
            self.probe()
        if not self.halt.is_set():
            self.phase = 'load'
            helpers = [threading.Thread(target=work, daemon=True) for work in (self.watch, self.probes)]
            [t.start() for t in helpers]
            self.load()
            if not self.halt.is_set():
                answer = self.first_answer()
                self.halt.wait(self.spec['idle_seconds'])
            self.finished.set()
            [t.join() for t in helpers]
            if not self.halt.is_set():
                self.phase = 'done'
        result = dict(self.facts(), stopped=self.reasons, phase=self.phase, sent=sum(self.sent), first_answer_seconds=answer,
                      seconds=round(time.monotonic() - self.started, 1))
        self.write('result.json', result)
        self.status('ended')
        return result

    def facts(self):
        before = [s['anon'] for s in self.samples if s['phase'] in ('before', 'load')][-60:]
        after = [s for s in self.samples if s['phase'] == 'closing']
        if not before or not after:
            return dict(jump_mib=None, before_mib=None, closing_cpu_seconds=None)
        level = statistics.median(before)
        soon = [s for s in after if s['t'] <= after[0]['t'] + 10]
        return dict(jump_mib=round((max(s['anon'] for s in after) - level)/MIB, 1), before_mib=round(level/MIB),
                    closing_cpu_seconds=round((soon[-1]['cpu_usec'] - soon[0]['cpu_usec'])/1e6, 2))


def main(folder):
    spec = json.loads((folder/'spec.json').read_text())
    try:
        burst = Burst(spec, Server(spec, folder), folder)
    except Exception:  # its text could name the engine's address
        (folder/'result.json').write_text(json.dumps(dict(stopped=['server_not_ready'], phase='before', sent=0)))
        (folder/'status.json').write_text(json.dumps(dict(state='ended', phase='before', sent=0, stopped=['server_not_ready'])))
        return 1
    signal.signal(signal.SIGTERM, lambda *_: burst.stop('asked_to_stop'))
    return 1 if burst.run()['stopped'] else 0


if __name__ == '__main__':
    os.umask(0o077)
    sys.exit(main(Path(sys.argv[1])))
