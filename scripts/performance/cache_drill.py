#!/usr/bin/env python3
"""P14-T017 cache drill: runs on the VM (as root) beside the samplers for the whole drill stage.

    python3 cache_drill.py <output .jsonl> <seconds> <start epoch ms> <drill instants ms, comma separated> [lead ms]

The stage's caches on staging (execution/maps-priority/p14-t017-oracle, K2) are the host's page cache (Martin's MBTiles,
Valhalla's tiles, Nominatim's and PostGIS's files) and each PostgreSQL's shared buffers; Martin's tile cache is off and
the generator bypasses Cloudflare. At `lead` ms before each drill instant (start + instant) the drill reads the host's
page cache, runs sync, writes 3 to /proc/sys/vm/drop_caches (clean page cache, dentries and inodes) and reads it again,
writing one `drop` line. The shards' synchronised burst follows at the instant itself (mixed-public-load.mjs).

From 20 s before each instant to 120 s after it, once a second, it records each database's client connections by state
and its max_connections through one psql session kept open per database (K6). It never prints an address, a query argument or a table value.

Reversible by construction: dropping clean pages loses no data and needs no restore; the kernel refills them on demand.
The drill writes only its output file. SIGTERM (the stage's end) stops it after the line being written.
"""
import json
import os
import select
import signal
import subprocess
import sys
import time

PROJECT = 'maps-staging'
LEAD_MS = 15000  # dropping 18 GB took 6.6 s on staging (run 20261218T115111Z)
BEFORE_S, AFTER_S = 20, 120
READ_TIMEOUT_S = 5
NOMINATIM_SQL = ("select json_build_object('max_connections', current_setting('max_connections')::int, 'connections_by_state', "
                 "(select coalesce(json_object_agg(st, n), '{}') from (select coalesce(state, 'none') st, count(*) n from pg_stat_activity "
                 "where backend_type = 'client backend' and pid <> pg_backend_pid() group by 1) s))")
MAPS_SQL = NOMINATIM_SQL.replace("json_build_object(", "json_build_object('locks_waiting', (select count(*) from pg_locks where not granted), ", 1)


class ReadFailed(ValueError):
    """A reading that did not arrive; its text is a finite kind."""


def run(argv, timeout=10):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def plan(start_ms, instants_ms, lead_ms=LEAD_MS):
    """[(drill, drop at, sample from, sample to)] in epoch ms, in drill order."""
    return [(d, start_ms + at - lead_ms, start_ms + at - BEFORE_S * 1000, start_ms + at + AFTER_S * 1000) for d, at in enumerate(instants_ms)]


def page_cache():
    """(file page cache, Buffers) bytes from /proc/meminfo. `Cached` also counts shared memory (PostgreSQL's buffers), which
    is not page cache and which no drop can free: over 400 MB on staging (run 20261218T151213Z)."""
    values = {}
    with open('/proc/meminfo') as file:
        for line in file:
            key, value = line.split(':', 1)
            values[key] = int(value.split()[0]) * 1024
    return values['Cached'] - values['Shmem'], values['Buffers']


def drop():
    os.sync()
    with open('/proc/sys/vm/drop_caches', 'w') as file:
        file.write('3\n')


def service(name):
    ids = run(['docker', 'ps', '-q', '--filter', f'label=com.docker.compose.project={PROJECT}', '--filter', f'label=com.docker.compose.service={name}']).stdout.split()
    return ids[0] if ids else None


class Session:
    """One psql kept open in a database's container, asked once a second. A `docker exec` per reading loads psql from the
    disk the drill has just made cold: two of them took over 10 s on 18 Dec 2026, which says nothing about the database."""
    def __init__(self, name, user, database, sql, host=None):
        self.name, self.user, self.database, self.sql, self.host, self.process = name, user, database, sql, host, None

    def open(self):
        container = service(self.name)
        if not container:
            raise ReadFailed('not_running')
        user = self.user or run(['docker', 'exec', container, 'printenv', 'POSTGRES_USER']).stdout.strip()
        argv = ['docker', 'exec', '-i', container, 'psql', '-X', '-At', *(['-h', self.host] if self.host else []), *(['-U', user] if user else []), '-d', self.database]
        self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def close(self):
        if self.process is not None:
            self.process.kill()
            self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def read(self, timeout=READ_TIMEOUT_S):
        """The query's one JSON line. Any failure closes the session, so the next reading opens a new one."""
        try:
            if self.process is None:
                self.open()
            self.process.stdin.write(self.sql.encode() + b';\n')
            self.process.stdin.flush()
            data, end = b'', time.monotonic() + timeout
            while not data.endswith(b'\n'):
                ready, _, _ = select.select([self.process.stdout], [], [], max(0, end - time.monotonic()))
                if not ready:
                    raise ReadFailed('no_answer')
                chunk = os.read(self.process.stdout.fileno(), 65536)
                if not chunk:
                    raise ReadFailed('session_ended')
                data += chunk
            return json.loads(data)
        except (OSError, ValueError, subprocess.SubprocessError) as failure:
            self.close()
            raise failure if isinstance(failure, ReadFailed) else ReadFailed('unexpected_' + type(failure).__name__) from None


def databases(sessions):
    """{maps: {connections_by_state, max_connections, locks_waiting} | None, nominatim: ... | None}, [error kinds]."""
    out, errors = {}, []
    for key, session in sessions.items():
        try:
            out[key] = session.read()
        except ReadFailed as failure:
            out[key] = None
            errors.append(f'{key}:{failure}')
    return out, errors


def main(argv, sleep=time.sleep, clock=time.time, read_cache=page_cache, drop_cache=drop, read_databases=None):
    output, seconds, start_ms = argv[0], int(argv[1]), int(argv[2])
    instants = [int(x) for x in argv[3].split(',')]
    lead = int(argv[4]) if len(argv) > 4 else LEAD_MS
    sessions = {}
    if read_databases is None:
        sessions = dict(maps=Session('database', None, 'maps', MAPS_SQL), nominatim=Session('nominatim', None, 'nominatim', NOMINATIM_SQL, host='/tmp'))
        databases(sessions)  # opens both before the first drop, while psql is still in the page cache
        read_databases = lambda: databases(sessions)  # noqa: E731
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))

    def write(line):
        with open(output, 'a') as file:
            file.write(json.dumps(dict(t=round(clock(), 3), **line), sort_keys=True) + '\n')
    drills = plan(start_ms, instants, lead)
    write(dict(event='started', start_ms=start_ms, instants_ms=instants, lead_ms=lead))
    end = clock() + seconds
    pending = list(drills)
    while clock() < end and not stopping:
        now_ms = clock() * 1000
        if pending and now_ms >= pending[0][1]:
            d, planned, _, _ = pending.pop(0)
            try:
                before = read_cache()
                began = clock() * 1000
                drop_cache()
                done = clock() * 1000
                after = read_cache()
                write(dict(event='drop', drill=d, planned_ms=planned, started_ms=round(began, 1), done_ms=round(done, 1), cached_before=before[0],
                           buffers_before=before[1], cached_after=after[0], buffers_after=after[1], error_kind=None))
            except Exception as failure:  # a finite class name only, never the message
                write(dict(event='drop', drill=d, planned_ms=planned, error_kind='unexpected_' + type(failure).__name__))
            continue
        window = next((d for d, _, low, high in drills if low <= now_ms <= high), None)
        if window is not None:
            began = clock()
            try:
                value, errors = read_databases()
            except Exception as failure:
                value, errors = None, ['unexpected_' + type(failure).__name__]
            write(dict(event='databases', drill=window, databases=value, errors=errors))
            rest = 1 - (clock() - began)
            if pending:  # a drop is never late by the rest of a reading's second (871 ms late in run 20261218T151213Z)
                rest = min(rest, pending[0][1] / 1000 - clock())
            sleep(max(0.0, rest))
        else:
            sleep(min(1.0, max(0.05, (pending[0][1] - now_ms) / 1000)) if pending else 1.0)
    for session in sessions.values():
        session.close()
    write(dict(event='stopped', drops=len(drills) - len(pending)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
