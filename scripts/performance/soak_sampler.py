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

It shares the VM's CPU with the serving stack it measures, so a sample starts no process: container facts come from the
Docker Engine's socket, and the database answers over one psql session held open for the whole stage. That session (one
psql, one backend) is a constant part of the database container's own counts; the connection counts leave it out.
"""
import glob
import http.client
import json
import os
import select
import signal
import socket
import subprocess
import sys
import time
import urllib.parse

PROJECT = 'maps-staging'
CGROUP = '/sys/fs/cgroup/system.slice/docker-{id}.scope'
VOLUMES = '/var/lib/docker/volumes'
DOCKER_SOCKET = '/var/run/docker.sock'
TIMEOUT_S = 30
SQL = r"""select json_build_object(
 'db_bytes', pg_database_size(current_database()),
 'shared_memory_bytes', pg_size_bytes(current_setting('shared_memory_size')),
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


class Engine(http.client.HTTPConnection):
    """One connection to the Docker Engine's unix socket."""
    def __init__(self, path=DOCKER_SOCKET):
        super().__init__('localhost', timeout=TIMEOUT_S)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)

    def get(self, path):
        """The decoded answer, or None when the container is gone (404)."""
        self.request('GET', path)
        answer = self.getresponse()
        body = answer.read()
        if answer.status == 404:
            return None
        if answer.status != 200:
            raise http.client.HTTPException('engine refused')
        return json.loads(body)

    def running(self, service=None, cgroup=CGROUP):
        """What the Engine knows of the project's running containers (of one service), newest first. They are found by their
        cgroups and inspected one by one: the Engine's own list costs about twenty times as much as inspecting them all."""
        head, tail = cgroup.split('{id}')
        facts = [self.get(f'/containers/{path[len(head):len(path) - len(tail)]}/json') for path in glob.glob(head + '*' + tail)]
        labels = [(fact, fact['Config']['Labels'] or {}) for fact in facts if fact]  # None: it ended since its cgroup was seen
        return sorted((fact for fact, label in labels if label.get('com.docker.compose.project') == PROJECT and
                       service in (None, label.get('com.docker.compose.service'))), key=lambda fact: fact['Created'], reverse=True)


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
    engine = Engine()
    try:
        facts = engine.running(cgroup=cgroup)
    finally:
        engine.close()
    if not facts:
        return {}, 'docker_ps_empty'
    out = {}
    for fact in facts:
        service = service_of(fact['Name'])
        if service is None:
            continue
        group, pid = cgroup.format(id=fact['Id']), fact['State']['Pid']
        stat = keyed(read(f'{group}/memory.stat'))
        limit = (read(f'{group}/memory.max', '') or '').strip()
        pids = [p for p in (read(f'{group}/cgroup.procs', '') or '').split() if p.isdigit()]
        out[service] = dict(memory_current=int((read(f'{group}/memory.current', '0') or '0').strip() or 0), memory_max=int(limit) if limit.isdigit() else None,
                            anon=stat.get('anon'), shmem=stat.get('shmem'), file=stat.get('file'), sock=stat.get('sock'),
                            pids=int((read(f'{group}/pids.current', '0') or '0').strip() or 0), restarts=fact['RestartCount'],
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


class Session:
    """The sampler's one psql session, opened on first use and again whenever it has ended (a replaced database container,
    a failed query: ON_ERROR_STOP makes psql exit)."""
    ARGV = ('sh', '-c', 'exec psql -X -At -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d maps')

    def __init__(self):
        self.process = None

    def open(self):
        engine = Engine()
        try:
            db = engine.running('database')
        finally:
            engine.close()
        if db:
            self.process = subprocess.Popen(['docker', 'exec', '-i', db[0]['Id'], *self.ARGV], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.DEVNULL, bufsize=0)
        return bool(db)

    def ask(self):
        """The query's one line of JSON, or None when the session ended instead of answering."""
        try:
            self.process.stdin.write(SQL.encode() + b';\n')
        except BrokenPipeError:
            return None
        answer, deadline = b'', time.monotonic() + TIMEOUT_S
        while not answer.endswith(b'\n'):
            if not select.select([self.process.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                raise TimeoutError
            part = os.read(self.process.stdout.fileno(), 65536)
            if not part:
                return None
            answer += part
        return json.loads(answer)

    def close(self):
        process, self.process = self.process, None
        if process is None:
            return
        try:
            process.stdin.close()  # psql exits at the end of its input
        except BrokenPipeError:
            pass
        try:
            process.wait(5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        process.stdout.close()

    def database(self):
        """A session that ended since the last sample is replaced within this one; a new session that ends is a failure."""
        try:
            answer = self.ask() if self.process else None
            if answer is None:
                self.close()
                if not self.open():
                    return None, 'database_not_running'
                answer = self.ask()
        except Exception:
            self.close()  # a late answer must not be read as the next sample's
            raise
        if answer is None:
            self.close()
            return None, 'database_query_failed'
        return answer, None


def sample(results, session):
    # The database first, so its session is already open when the first sample counts the database container's processes.
    line, errors = dict(t=round(time.time(), 3)), []
    for key, source in (('database', session.database), ('containers', containers), ('host', lambda: (host(results), None))):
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
    end, session = clock() + seconds, Session()
    try:
        while clock() < end and not stopping:
            began = clock()
            line = json.dumps(sample(results, session), sort_keys=True) + '\n'
            with open(output, 'a') as file:
                file.write(line)
            while not stopping and clock() < min(began + interval, end):
                sleep(0.5)
    finally:
        session.close()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
