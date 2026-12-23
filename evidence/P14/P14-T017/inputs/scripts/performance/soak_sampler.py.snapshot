#!/usr/bin/env python3
"""P14-T007 slow sampler: runs on the VM (as root) beside the per-second sampler for the whole soak stage.

    python3 soak_sampler.py <output .jsonl> <seconds> [interval seconds]

Once a minute it appends one JSON line holding what the soak judges for growth (execution/maps-priority/p14-t007-oracle,
S7): per serving container (by compose service) its cgroup memory (anon, shmem = its tmpfs scratch, file, sock), memory
limit, pids, threads, open file descriptors, TCP sockets (established inbound to a listening port, established
outbound, time-wait) and restart count; the host's root filesystem, memory available, swap and the run's own results
size; and the database's size, WAL, client connections by state and by role, the mutation outbox (pending, pending after
a failed attempt, dead-lettered) and delivery jobs by state.

It never prints an address, a path argument, a query or a value from a table: sockets are counted, database answers are
numbers and role names. A failing source is recorded as its own error kind on that line and the sampler goes on.
"""
import json
import os
import signal
import subprocess
import sys
import time

PROJECT = 'maps-staging'
CGROUP = '/sys/fs/cgroup/system.slice/docker-{id}.scope'
VOLUMES = '/var/lib/docker/volumes'
SQL = r"""select json_build_object(
 'db_bytes', pg_database_size(current_database()),
 'wal_bytes', (select coalesce(sum(size), 0) from pg_ls_waldir()),
 'connections_by_state', (select coalesce(json_object_agg(st, n), '{}') from (select coalesce(state, 'none') st, count(*) n from pg_stat_activity
    where backend_type = 'client backend' and pid <> pg_backend_pid() group by 1) s),
 'connections_by_role', (select coalesce(json_object_agg(r, n), '{}') from (select coalesce(usename, 'none') r, count(*) n from pg_stat_activity
    where backend_type = 'client backend' and pid <> pg_backend_pid() group by 1) s),
 'outbox', (select json_build_object('rows', count(*),
    'pending', count(*) filter (where delivered_at is null and dead_lettered_at is null),
    'pending_after_failed_attempt', count(*) filter (where delivered_at is null and dead_lettered_at is null and attempts > 0),
    'dead_lettered', count(*) filter (where dead_lettered_at is not null),
    'extra_attempts', coalesce(sum(greatest(attempts - 1, 0)), 0)) from spatial.mutation_outbox),
 'delivery_jobs', (select coalesce(json_object_agg(state, n), '{}') from (select state, count(*) n from spatial.delivery_jobs group by 1) s),
 'locks_waiting', (select count(*) from pg_locks where not granted),
 'xact', (select json_build_object('commit', xact_commit, 'rollback', xact_rollback, 'deadlocks', deadlocks, 'temp_bytes', temp_bytes)
    from pg_stat_database where datname = current_database()))"""
TCP_STATES = {'01': 'established', '06': 'time_wait', '0A': 'listen'}


def run(argv, timeout=30):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def read(path, default=None):
    try:
        with open(path) as file:
            return file.read()
    except OSError:
        return default


def keyed(text):
    """`key value` lines (memory.stat) → {key: int}."""
    out = {}
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].isdigit():
            out[parts[0]] = int(parts[1])
    return out


def tcp_counts(proc, pid):
    """Sockets in the network namespace of `pid` (its /proc net tables): established split by whether the local port is
    one the namespace listens on (inbound) or not (outbound), and time-wait. Addresses are parsed, never returned."""
    rows = []
    for table in ('tcp', 'tcp6'):
        for line in (read(f'{proc}/{pid}/net/{table}', '') or '').splitlines()[1:]:
            parts = line.split()
            if len(parts) > 3:
                rows.append((int(parts[1].rsplit(':', 1)[1], 16), TCP_STATES.get(parts[3])))
    listening = {port for port, state in rows if state == 'listen'}
    return dict(established_in=sum(1 for port, state in rows if state == 'established' and port in listening),
                established_out=sum(1 for port, state in rows if state == 'established' and port not in listening),
                time_wait=sum(1 for _, state in rows if state == 'time_wait'), listen=len(listening))


def process_counts(proc, pids):
    fds = threads = 0
    for pid in pids:
        try:
            fds += len(os.listdir(f'{proc}/{pid}/fd'))
        except OSError:
            pass
        status = read(f'{proc}/{pid}/status', '') or ''
        threads += next((int(line.split()[1]) for line in status.splitlines() if line.startswith('Threads:')), 0)
    return dict(fds=fds, threads=threads)


def service_of(name):
    name = name.lstrip('/')
    return name[len(PROJECT) + 1:].rsplit('-', 1)[0] if name.startswith(PROJECT + '-') else None


def containers(proc='/proc', cgroup=CGROUP):
    """{service: facts} for the project's running containers."""
    listed = run(['docker', 'ps', '-q', '--no-trunc', '--filter', f'label=com.docker.compose.project={PROJECT}'])
    ids = listed.stdout.split()
    if not ids:
        return {}, 'docker_ps_empty'
    inspected = run(['docker', 'inspect', '-f', '{{.Id}} {{.Name}} {{.State.Pid}} {{.RestartCount}}', *ids])
    out = {}
    for line in inspected.stdout.splitlines():
        cid, name, pid, restarts = line.split()
        service = service_of(name)
        if service is None:
            continue
        group = cgroup.format(id=cid)
        stat = keyed(read(f'{group}/memory.stat'))
        limit = (read(f'{group}/memory.max', '') or '').strip()
        pids = [p for p in (read(f'{group}/cgroup.procs', '') or '').split() if p.isdigit()]
        out[service] = dict(memory_current=int((read(f'{group}/memory.current', '0') or '0').strip() or 0), memory_max=int(limit) if limit.isdigit() else None,
                            anon=stat.get('anon'), shmem=stat.get('shmem'), file=stat.get('file'), sock=stat.get('sock'),
                            pids=int((read(f'{group}/pids.current', '0') or '0').strip() or 0), restarts=int(restarts),
                            **process_counts(proc, pids), **tcp_counts(proc, pid))
    return out, None


def tree_bytes(path):
    total = 0
    for folder, _, names in os.walk(path):
        for name in names:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass
    return total


def host(results):
    meminfo = keyed('\n'.join(line.replace(':', '').replace(' kB', '') for line in (read('/proc/meminfo', '') or '').splitlines()))
    fs = os.statvfs('/')
    volumes = {}
    for name in sorted(os.listdir(VOLUMES)) if os.path.isdir(VOLUMES) else ():
        # The database volume is measured by the database itself (db_bytes, wal_bytes); walking it every minute is not.
        if name.startswith(PROJECT + '_') and name != PROJECT + '_database':
            volumes[name[len(PROJECT) + 1:]] = tree_bytes(os.path.join(VOLUMES, name, '_data'))
    return dict(root_used=(fs.f_blocks - fs.f_bfree) * fs.f_frsize, root_available=fs.f_bavail * fs.f_frsize,
                mem_available=meminfo.get('MemAvailable', 0) * 1024, swap_used=(meminfo.get('SwapTotal', 0) - meminfo.get('SwapFree', 0)) * 1024,
                results_bytes=tree_bytes(results), volumes=volumes)


def database():
    db = run(['docker', 'ps', '-q', '--filter', f'label=com.docker.compose.project={PROJECT}', '--filter', 'label=com.docker.compose.service=database']).stdout.split()
    if not db:
        return None, 'database_not_running'
    user = run(['docker', 'exec', db[0], 'printenv', 'POSTGRES_USER']).stdout.strip()
    done = run(['docker', 'exec', db[0], 'psql', '-X', '-At', '-U', user, '-d', 'maps', '-c', SQL])
    if done.returncode:
        return None, 'database_query_failed'
    return json.loads(done.stdout), None


def sample(results):
    line, errors = dict(t=round(time.time(), 3)), []
    for key, source in (('containers', containers), ('host', lambda: (host(results), None)), ('database', database)):
        try:
            value, error = source()
        except Exception as failure:  # a finite class name only, never the message
            value, error = None, 'unexpected_' + type(failure).__name__
        line[key] = value
        if error:
            errors.append(f'{key}:{error}')
    line['errors'] = errors
    line['elapsed_ms'] = round((time.time() - line['t']) * 1000)
    return line


def main(argv, sleep=time.sleep, clock=time.time):
    """Samples until `seconds` pass or SIGTERM (the stage's end) arrives; a sample being written is finished first, so the
    file never ends in a partial line."""
    output, seconds = argv[0], int(argv[1])
    interval = int(argv[2]) if len(argv) > 2 else 60
    results = os.path.dirname(os.path.abspath(output))
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))
    end = clock() + seconds
    while clock() < end and not stopping:
        began = clock()
        line = json.dumps(sample(results), sort_keys=True) + '\n'
        with open(output, 'a') as file:
            file.write(line)
        while not stopping and clock() < min(began + interval, end):
            sleep(0.5)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
