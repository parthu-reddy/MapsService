#!/usr/bin/env python3
"""P14-T017 cache drill: runs on the VM (as root) beside the samplers for the whole drill stage.

    python3 cache_drill.py <output .jsonl> <seconds> <start epoch ms> <drill instants ms, comma separated> [lead ms]

The stage's caches on staging (execution/maps-priority/p14-t017-oracle, K2) are the host's page cache (Martin's MBTiles,
Valhalla's tiles, Nominatim's and PostGIS's files) and each PostgreSQL's shared buffers; Martin's tile cache is off and
the generator bypasses Cloudflare. At `lead` ms before each drill instant (start + instant) the drill reads the host's
page cache, runs sync, writes 3 to /proc/sys/vm/drop_caches (clean page cache, dentries and inodes) and reads it again,
writing one `drop` line. The shards' synchronised burst follows at the instant itself (mixed-public-load.mjs).

From 10 s before each instant to 120 s after it, once a second, it records each database's client connections by state
and its max_connections: the Maps PostGIS through soak-sampler.py's own query and Nominatim's cluster through one count
(K6). It never prints an address, a query argument or a table value.

Reversible by construction: dropping clean pages loses no data and needs no restore; the kernel refills them on demand.
The drill writes only its output file. SIGTERM (the stage's end) stops it after the line being written.
"""
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time

PROJECT = 'maps-staging'
LEAD_MS = 2000
BEFORE_S, AFTER_S = 10, 120
NOMINATIM_SQL = ("select json_build_object('max_connections', current_setting('max_connections')::int, 'connections_by_state', "
                 "(select coalesce(json_object_agg(st, n), '{}') from (select coalesce(state, 'none') st, count(*) n from pg_stat_activity "
                 "where backend_type = 'client backend' and pid <> pg_backend_pid() group by 1) s))")
MAPS_MAX_SQL = "show max_connections"


def run(argv, timeout=10):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def plan(start_ms, instants_ms, lead_ms=LEAD_MS):
    """[(drill, drop at, sample from, sample to)] in epoch ms, in drill order."""
    return [(d, start_ms + at - lead_ms, start_ms + at - BEFORE_S * 1000, start_ms + at + AFTER_S * 1000) for d, at in enumerate(instants_ms)]


def page_cache():
    """(Cached, Buffers) bytes from /proc/meminfo."""
    values = {}
    with open('/proc/meminfo') as file:
        for line in file:
            key, value = line.split(':', 1)
            values[key] = int(value.split()[0]) * 1024
    return values['Cached'], values['Buffers']


def drop():
    os.sync()
    with open('/proc/sys/vm/drop_caches', 'w') as file:
        file.write('3\n')


def service(name):
    ids = run(['docker', 'ps', '-q', '--filter', f'label=com.docker.compose.project={PROJECT}', '--filter', f'label=com.docker.compose.service={name}']).stdout.split()
    return ids[0] if ids else None


def sampler_module():
    """soak-sampler.py, uploaded beside this script, for its database query (one reader, not two)."""
    spec = importlib.util.spec_from_file_location('soak_sampler', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'soak-sampler.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def databases(soak):
    """{maps: {connections_by_state, max_connections} | None, nominatim: … | None}, [error kinds]."""
    out, errors = {}, []
    value, error = soak.database()
    if error:
        errors.append('maps:' + error)
        out['maps'] = None
    else:
        db = service('database')
        user = run(['docker', 'exec', db, 'printenv', 'POSTGRES_USER']).stdout.strip() if db else ''
        done = run(['docker', 'exec', db, 'psql', '-X', '-At', '-U', user, '-d', 'maps', '-c', MAPS_MAX_SQL]) if db else None
        out['maps'] = dict(connections_by_state=value['connections_by_state'], max_connections=int(done.stdout) if done and not done.returncode else None,
                           locks_waiting=value['locks_waiting'])
        if out['maps']['max_connections'] is None:
            errors.append('maps:max_connections_unreadable')
    search = service('nominatim')
    done = run(['docker', 'exec', search, 'psql', '-X', '-At', '-h', '/tmp', '-d', 'nominatim', '-c', NOMINATIM_SQL]) if search else None
    if done is None or done.returncode:
        errors.append('nominatim:' + ('not_running' if done is None else 'query_failed'))
        out['nominatim'] = None
    else:
        out['nominatim'] = json.loads(done.stdout)
    return out, errors


def main(argv, sleep=time.sleep, clock=time.time, read_cache=page_cache, drop_cache=drop, read_databases=None):
    output, seconds, start_ms = argv[0], int(argv[1]), int(argv[2])
    instants = [int(x) for x in argv[3].split(',')]
    lead = int(argv[4]) if len(argv) > 4 else LEAD_MS
    if read_databases is None:
        soak = sampler_module()
        read_databases = lambda: databases(soak)  # noqa: E731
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
            sleep(max(0.0, 1 - (clock() - began)))
        else:
            sleep(min(1.0, max(0.05, (pending[0][1] - now_ms) / 1000)) if pending else 1.0)
    write(dict(event='stopped', drops=len(drills) - len(pending)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
