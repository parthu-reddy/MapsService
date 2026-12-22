"""Shared VM machinery for the rated loads on Oracle staging: P13-T011 (p13_oracle.py) and P14-T005 (p14_oracle.py).

One generator (scripts/performance/mixed-public-load.mjs) runs as capped shards on the stack's ingress network, each its own
client of Caddy, all following one schedule from one start instant on the VM's clock (CP-112). This module holds what both
procedures share: the run folder and transfers, the shard containers, the per-second resource sampler, the active-data
snapshot and one stage's orchestration and merge. Procedure-specific workloads, readiness and assertions stay in their
controllers.
"""
import array
import datetime
import gzip
import hashlib
import io
import json
import math
import subprocess
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import remote  # noqa: E402

NODE = ROOT/'.tools/node-linux-v24.16.0/node'
NODE_SHA256 = '3a988781edde7f1c76751f771cf402e0866fb4a81fbcd0852a2ce2f5bd2ccd37'
GENERATOR_IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'
STAGING = ROOT/'config/deploy/oracle-staging.json'
ORIGIN_CERT = '/opt/maps/runtime/private/origin.crt'
GENERATOR = 'scripts/performance/mixed-public-load.mjs'
# The generator and what it imports, uploaded under runner/ with the repository's own layout so relative imports (the
# browser's validators under apps/web/src) resolve the same on the VM.
RUNNER = ('scripts/performance/mixed-public-load.mjs', 'scripts/performance/open-arrival.mjs')


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def public_hostname():
    return json.loads(STAGING.read_text())['public_hostname']


def log(operation, stage, run_id, started, error_kind=None, **extra):
    print(json.dumps(dict(operation=operation, stage=stage, run_id=run_id, elapsed_seconds=round(time.monotonic() - started, 1),
                          error_kind=error_kind, **extra)), flush=True)


def runner_files(paths=RUNNER):
    """{vm relative path: (Path, mode)} for the generator's own files."""
    return {'runner/' + rel: (ROOT/rel, 0o444) for rel in paths}


# ------------------------------------------------------------------ the run folder on the VM
class Run:
    def __init__(self, run_id, vm_root, operation, label):
        self.target, self.id, self.dir, self.operation, self.label = remote.load_target(), run_id, f'{vm_root}/{run_id}', operation, label
        self.started = time.monotonic()

    def sh(self, script, stage, timeout=300, retain_stderr=True):
        return remote.run(self.target, script, self.operation, stage, timeout=timeout, root=True, retain_stderr=retain_stderr)

    def upload(self, files, stage):
        """files: {vm relative path: (bytes or Path, mode)} → one tar over ssh into the run directory."""
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
            for name, (source, mode) in files.items():
                data = source.read_bytes() if isinstance(source, Path) else source
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(data), mode
                archive.addfile(info, io.BytesIO(data))
        command = f"sudo -n sh -c 'install -d -m 0755 {self.dir} && tar -xzf - -C {self.dir} --no-same-owner'"
        done = subprocess.run([*remote.ssh_argv(self.target), command], input=buffer.getvalue(), capture_output=True, timeout=900)
        if done.returncode:
            raise RuntimeError(f'upload_failed:{stage}')

    def fetch(self, path, stage, missing_ok=False):
        """A run file's bytes. missing_ok: None when the file does not exist (exit 3), so one shard that never wrote its
        result does not hide the other files of the run; any other failure still raises."""
        done = subprocess.run([*remote.ssh_argv(self.target), f"sudo -n sh -c 'test -e {self.dir}/{path} || exit 3; cat {self.dir}/{path}'"],
                              capture_output=True, timeout=600)
        if missing_ok and done.returncode == 3:
            return None
        if done.returncode:
            raise RuntimeError(f'fetch_failed:{stage}')
        return done.stdout

    def fetch_to(self, path, dest, stage, missing_ok=False, tries=5, sleep=time.sleep):
        """Stream a run file to `dest` without holding it in memory, verified against the VM's SHA-256 and retried when a
        transfer breaks (the Mac's link drops and runs at 4-27 Mbps; P14-T004 E15). Returns the SHA-256, or None when
        missing_ok and the file does not exist."""
        part = Path(str(dest) + '.part')
        for attempt in range(tries):
            if attempt:
                sleep(min(120, 10 * 2 ** attempt))
            try:
                done = subprocess.run([*remote.ssh_argv(self.target), f"sudo -n sh -c 'test -e {self.dir}/{path} || exit 3; sha256sum {self.dir}/{path}'"],
                                      capture_output=True, timeout=900)
                if missing_ok and done.returncode == 3:
                    return None
                if done.returncode:
                    continue
                want = done.stdout.split()[0].decode()
                with open(part, 'wb') as file:
                    done = subprocess.run([*remote.ssh_argv(self.target), f"sudo -n cat {self.dir}/{path}"], stdout=file, stderr=subprocess.DEVNULL, timeout=7200)
                if done.returncode == 0 and sha(part) == want:
                    part.replace(dest)
                    return want
            except subprocess.TimeoutExpired:
                continue
        part.unlink(missing_ok=True)
        raise RuntimeError(f'fetch_failed:{stage}')

    def remove(self):
        self.sh(f"docker ps -aq --filter label={self.label}={self.id} | xargs -r docker rm -f >/dev/null; rm -rf {self.dir}", 'cleanup', timeout=300)


# ------------------------------------------------------------------ schedule
def cycle(mix):
    """One cycle of the declared mix ({kind: offers per cycle}), each non-map kind spread evenly and the rest tiles.
    {'map': 40, 'route': 1} gives P13-T011's ['route'] + ['map'] * 40."""
    n = sum(mix.values())
    slots = [None] * n
    others = sorted(((k, v) for k, v in mix.items() if k != 'map'), key=lambda kv: (-kv[1], kv[0]))
    step = n // (len(others) * max(v for _, v in others)) if others else 0  # each kind starts a little later than the last
    for i, (kind, rate) in enumerate(others):
        for j in range(rate):
            p = (j * n // rate + i * step) % n
            while slots[p] is not None:
                p = (p + 1) % n
            slots[p] = kind
    return [s or 'map' for s in slots]


# ------------------------------------------------------------------ shard containers
def generator_script(run, stage, seconds, placement, prefix, command, mounts=(), extra=''):
    """The stage's shards run together; each is its own capped client of Caddy on the ingress network (P13 D3, P14 D1).
    command(shard) is the container's entrypoint and arguments; mounts(shard) adds bind mounts."""
    names = [f'{prefix}-{run.id.lower()}-{stage}-{k}' for k in range(placement['shards'])]
    lines = [f'set -u\ncd {run.dir}\ninstall -d -m 0777 results']
    # A heap cap below the container's memory limit (P14-T007 S14): without it node sizes its heap from the VM's memory,
    # grows lazily and meets the cgroup limit as an OOM kill rather than a garbage collection.
    heap = f"-e NODE_OPTIONS=--max-old-space-size={placement['generator_heap_mb']} " if placement.get('generator_heap_mb') else ''
    for k, name in enumerate(names):
        shard = f'{stage}-{k}'
        more = ''.join(f' \\\n  --mount type=bind,src={src},dst={dst}{",readonly" if ro else ""}' for src, dst, ro in mounts(shard)) if mounts else ''
        lines.append(f'''docker rm -f {name} >/dev/null 2>&1 || true
timeout {seconds + placement.get('shard_slack_seconds', 300)} docker run --name {name} --label {run.label}={run.id} --network {placement['generator_network']} --read-only \\
  --user 65534:65534 --cpus {placement['generator_cpus']} --memory {placement['generator_memory']} --memory-swap {placement['generator_memory']} \\
  --pids-limit {placement['generator_pids']} --cap-drop ALL --security-opt no-new-privileges:true --tmpfs /tmp:rw,size=8m {heap}{extra}\\
  --mount type=bind,src={run.dir}/node,dst=/node,readonly --mount type=bind,src={run.dir}/runner,dst=/runner,readonly \\
  --mount type=bind,src={run.dir}/config-{shard}.json,dst=/config.json,readonly --mount type=bind,src={run.dir}/results,dst=/results{more} \\
  {command(shard)} > results/{shard}-stdout.txt 2> results/{shard}-stderr.txt &''')
    lines.append('wait')
    for k, name in enumerate(names):
        shard = f'{stage}-{k}'
        lines.append(f"docker inspect {name} --format '{{{{json .HostConfig}}}}' > results/{shard}-host-config.json\n"
                     f"docker rm {name} >/dev/null\ngzip -f results/{shard}-responses.jsonl")
    return names, '\n'.join(lines) + '\n'


def node_command(shard):
    """The generator alone (P13-T011)."""
    return (f'--entrypoint /node {GENERATOR_IMAGE} /runner/{GENERATOR} /config.json /results/{shard}-load-result.json '
            f'/results/{shard}-responses.jsonl /results/{shard}-progress.json')


# ------------------------------------------------------------------ resources beside every stage
# Runs on the VM beside every stage (sh, as root): once a second, the host CPU line, memory available and page cache, and
# every container's CPU use, CFS throttling, major faults and memory from its cgroup. A container's name is printed the first
# time its id is seen. Diagnostic evidence only (run 20261213T072055Z: route latency rose during and after candidate builds
# for a cause not visible in the generator or engine logs); it changes no assertion.
SAMPLER = r"""out=$1
end=$(( $(date +%s) + $2 ))
seen=' '
# CPU pressure: the microseconds in which something was ready to run and had no CPU ("some" total of cpu.pressure).
# A file that is missing or unreadable is written as unavailable, never as zero.
stall() {
  v=$(awk '$1=="some"{for(i=2;i<=NF;i++) if($i~/^total=[0-9]+$/){print substr($i,7)}}' "$1" 2>/dev/null)
  echo "${v:-unavailable}"
}
: > "$out"
while [ "$(date +%s)" -lt "$end" ]; do
  {
    echo "t $(date +%s.%N)"
    head -1 /proc/stat
    echo "p $(stall /sys/fs/cgroup/cpu.pressure)"
    awk '/^(MemAvailable|Cached):/{printf "%s %s ", $1, $2} END{print ""}' /proc/meminfo | sed 's/^/m /'
    for d in /sys/fs/cgroup/system.slice/docker-*.scope; do
      [ -d "$d" ] || continue
      id=${d##*/docker-}; id=${id%.scope}
      case "$seen" in *" $id "*) ;; *) seen="$seen$id "; echo "n $id $(docker inspect -f '{{.Name}}' "$id" 2>/dev/null)";; esac
      echo "c $id $(awk '$1~/^(usage_usec|throttled_usec|nr_throttled)$/{printf "%s=%s ", $1, $2}' "$d/cpu.stat" 2>/dev/null)$(awk '$1~/^(pgmajfault|file)$/{printf "%s=%s ", $1, $2}' "$d/memory.stat" 2>/dev/null)current=$(cat "$d/memory.current" 2>/dev/null) stall_usec=$(stall "$d/cpu.pressure")"
    done
  } >> "$out" 2>/dev/null
  sleep 1
done
"""


def role(name):
    """A container's role from its name: the compose service, a generator shard or the candidate."""
    name = name.lstrip('/')
    if name.startswith(('p13-gen-', 'p14-gen-')):
        return 'generator'
    if name.startswith('p13-cand-'):
        return 'candidate'
    if name.startswith('maps-staging-'):
        return name[len('maps-staging-'):].rsplit('-', 1)[0]
    return 'other'


def stalled(before, after, seconds):
    """Milliseconds per second spent waiting for a CPU between two samples, or None when either lacks the reading."""
    if 'stall_usec' not in before or 'stall_usec' not in after:
        return None
    return max(0, after['stall_usec'] - before['stall_usec']) / 1e3 / seconds


def resources(text, windows=None):
    """Per-second deltas from SAMPLER output → host and per-role summaries. windows: {label: (start epoch, end epoch)};
    each window gets its own summary beside the whole stage's ('all'). Never reads addresses: the sampler prints none."""
    names, samples, current = {}, [], None
    for line in text.splitlines():
        kind, _, rest = line.partition(' ')
        if kind == 't':
            current = dict(t=float(rest), roles={})
            samples.append(current)
        elif current is None:
            continue
        elif kind == 'cpu':
            current['cpu'] = [int(x) for x in rest.split()]
        elif kind == 'm':
            parts = rest.split()
            current['mem'] = {parts[i].rstrip(':'): int(parts[i + 1]) * 1024 for i in range(0, len(parts) - 1, 2)}
        elif kind == 'p':
            if rest.isdigit():
                current['stall_usec'] = int(rest)
        elif kind == 'n':
            cid, _, name = rest.partition(' ')
            names[cid] = role(name)
        elif kind == 'c':
            cid, _, fields = rest.partition(' ')
            values = dict(f.split('=', 1) for f in fields.split() if '=' in f and f.split('=', 1)[1].isdigit())
            bucket = current['roles'].setdefault(names.get(cid, 'other'), {})
            for key, value in values.items():
                bucket[key] = bucket.get(key, 0) + int(value)
            if 'stall_usec' not in values:
                bucket['stall_unknown'] = 1  # one container without a reading leaves its role's sum unknown
    rows = []
    for before, after in zip(samples, samples[1:]):
        if 'cpu' not in before or 'cpu' not in after:
            continue
        seconds = after['t'] - before['t']
        delta = [b - a for a, b in zip(before['cpu'], after['cpu'])]
        total = sum(delta[:8]) or 1
        row = dict(t=after['t'], busy_pct=100 * (total - delta[3] - delta[4]) / total, iowait_pct=100 * delta[4] / total,
                   steal_pct=100 * delta[7] / total, mem_available=after.get('mem', {}).get('MemAvailable'),
                   cached=after.get('mem', {}).get('Cached'), stall_ms_per_s=stalled(before, after, seconds), roles={})
        for name, now in after['roles'].items():
            was = before['roles'].get(name)
            if not was:
                continue
            row['roles'][name] = dict(cores=max(0, now.get('usage_usec', 0) - was.get('usage_usec', 0)) / 1e6 / seconds,
                                      throttled_ms_per_s=max(0, now.get('throttled_usec', 0) - was.get('throttled_usec', 0)) / 1e3 / seconds,
                                      major_faults=max(0, now.get('pgmajfault', 0) - was.get('pgmajfault', 0)),
                                      stall_ms_per_s=None if 'stall_unknown' in now or 'stall_unknown' in was else stalled(was, now, seconds),
                                      memory=now.get('current'), file=now.get('file'))
        rows.append(row)

    def summary(selected):
        if not selected:
            return None
        stat = lambda values: dict(mean=round(sum(values) / len(values), 3), max=round(max(values), 3)) if values else None  # noqa: E731
        known = lambda rows, k: stat([r[k] for r in rows if r[k] is not None])  # noqa: E731 (None: no reading at all)
        out = dict(samples=len(selected), host={k: known(selected, k) for k in ('busy_pct', 'iowait_pct', 'steal_pct', 'stall_ms_per_s')},
                   mem_available_min=min((r['mem_available'] for r in selected if r['mem_available'] is not None), default=None),
                   cached_min=min((r['cached'] for r in selected if r['cached'] is not None), default=None), roles={})
        for name in sorted({n for r in selected for n in r['roles']}):
            values = [r['roles'][name] for r in selected if name in r['roles']]
            out['roles'][name] = dict(cores=stat([v['cores'] for v in values]), throttled_ms_per_s=stat([v['throttled_ms_per_s'] for v in values]),
                                      stall_ms_per_s=known(values, 'stall_ms_per_s'), major_faults=sum(v['major_faults'] for v in values),
                                      file_min=min((v['file'] for v in values if v['file'] is not None), default=None),
                                      file_max=max((v['file'] for v in values if v['file'] is not None), default=None))
        return out
    result = dict(all=summary(rows))
    for label, (start, end) in (windows or {}).items():
        result[label] = summary([r for r in rows if start < r['t'] <= end])
    return result


# ------------------------------------------------------------------ active data
ACTIVE_DATA = r'''set -eu
db=$(docker ps -q --filter label=com.docker.compose.project=maps-staging --filter label=com.docker.compose.service=database | head -1)
user=$(docker exec "$db" printenv POSTGRES_USER)
tables=$(docker exec "$db" psql -X -At -U "$user" -d maps -c "select format('select %L||''=''||count(*) from %I.%I', schemaname||'.'||relname, schemaname, relname) from pg_stat_user_tables order by 1" | paste -sd ';' -)
echo "restarts=$(docker ps -q --filter label=com.docker.compose.project=maps-staging | xargs docker inspect -f '{{index .Config.Labels "com.docker.compose.service"}}:{{.RestartCount}}:{{.State.StartedAt}}' | sort | paste -sd ',' -)"
echo "tables=$(docker exec "$db" psql -X -At -U "$user" -d maps -c "$tables" | paste -sd ',' -)"
'''

CONTEXT_RELEASE = r'''
import base64, json, socket, ssl, sys, http.client
host = json.loads(base64.b64decode(sys.argv[1]))['host']
context = ssl.create_default_context(cafile='/opt/maps/runtime/private/origin.crt')
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
c = http.client.HTTPSConnection(host, timeout=30)
c.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=30), server_hostname=host)
c.request('GET', '/api/v1/release/v1/context', headers={'Host': host, 'User-Agent': 'maps-oracle-load/1'})
r = c.getresponse(); body = json.loads(r.read())
print('release=' + body['release'])
'''


def active_data(run, stage, host):
    import base64
    text = run.sh(ACTIVE_DATA, stage)
    tables = dict(item.split('=', 1) for item in text.split('tables=', 1)[1].strip().split(',') if '=' in item)
    restarts = dict(item.split(':', 1) for item in text.split('restarts=', 1)[1].split('\n', 1)[0].strip().split(',') if ':' in item)
    spec = base64.b64encode(json.dumps(dict(host=host)).encode()).decode()
    release = run.sh(f"python3 - '{spec}' <<'PY'\n" + CONTEXT_RELEASE + "\nPY\n", stage + '_release')
    return dict(tables=tables, release=release.split('release=', 1)[1].strip(), containers=restarts)


def deployed_asset_release():
    """The asset release the deployed stack serves, as the deploy tooling derives it (stack.release_config)."""
    import stack
    value = json.loads(stack.release_config(stack.load_config()))['national']['basemap_release']
    if len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        raise RuntimeError('asset_release_invalid')
    return value


# ------------------------------------------------------------------ merge
def rank(values, p):
    """Nearest rank, as open-arrival.mjs histogram() computes it."""
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * p) - 1] if ordered else None


class Merge:
    """One pass over a stage's response rows, so a long stage (P14-T007's 6.3 M rows) never holds them all: per endpoint
    counts over every row (warm-up included, so every request must be correct), offered latency of rows scheduled after the
    warm-up (kept as doubles), kinds, actors, and the row facts the controllers assert on (writes per user, incorrect
    2xx, unnamed 429)."""
    def __init__(self, warmup_ms=0):
        self.warmup_ms, self.rows, self.endpoints, self.by_kind, self.by_endpoint = warmup_ms, 0, {}, {}, {}
        self.kinds, self.actors, self.writes_by_user, self.incorrect_2xx, self.unnamed_429 = {}, set(), {}, 0, 0

    def add(self, row):
        self.rows += 1
        name = row.get('endpoint') or row['kind']
        e = self.endpoints.setdefault(name, dict(kind=row['kind'], offered=0, completed=0, correct=0, failed=0, unsent=0, classes={}, refusals={}))
        e['offered'] += 1
        if row.get('unsent'):
            e['unsent'] += 1
        else:
            e['completed'] += 1
            e['correct' if row.get('correct') else 'failed'] += 1
        cls = row.get('status_class') or ('unsent' if row.get('unsent') else '2xx' if row.get('correct') else 'other')
        e['classes'][cls] = e['classes'].get(cls, 0) + 1
        if row.get('refusal_code'):
            e['refusals'][row['refusal_code']] = e['refusals'].get(row['refusal_code'], 0) + 1
        if not row.get('unsent') and row['scheduled_ms'] >= self.warmup_ms:
            self.by_endpoint.setdefault(name, array.array('d')).append(row['offered_elapsed_ms'])
            self.by_kind.setdefault(row['kind'], array.array('d')).append(row['offered_elapsed_ms'])
        self.kinds[row['kind']] = self.kinds.get(row['kind'], 0) + 1
        self.actors.add(row['logical_actor'])
        if row['kind'] in ('write', 'relation'):
            self.writes_by_user[row['user']] = self.writes_by_user.get(row['user'], 0) + 1
        self.incorrect_2xx += row.get('status_class') == '2xx' and not row.get('correct')
        self.unnamed_429 += row.get('status_class') == '429' and not row.get('refusal_code')
        return self

    def endpoint_stats(self):
        out = {}
        for name, e in self.endpoints.items():
            values = self.by_endpoint.get(name, ())
            out[name] = dict(e, classes=dict(e['classes']), refusals=dict(e['refusals']), measured=len(values), p50_ms=rank(values, .5),
                             p95_ms=rank(values, .95), p99_ms=rank(values, .99), max_ms=max(values) if values else None)
        return out

    def facts(self):
        return dict(rows=self.rows, writes_by_user=dict(self.writes_by_user), incorrect_2xx=self.incorrect_2xx, unnamed_429=self.unnamed_429)

    def result(self, summaries, shards):
        """One stage from its shards: counts add, percentiles come from every shard's rows scheduled after the warm-up
        (P13 D6), and each response row is either a completed or an emitted unsent offer."""
        complete = len(summaries) == shards and all(summaries)
        total = lambda key: sum((s or {}).get(key) or 0 for s in summaries)  # noqa: E731
        firsts = [s.get('first_failure') for s in summaries if s and s.get('first_failure')]
        return dict(status='passed' if complete and all(s.get('status') == 'passed' for s in summaries) and self.rows == total('offered') else 'failed',
                    shards=len(summaries), offered=total('offered'), completed=total('completed'), failed=total('failed'), unsent=total('unsent'),
                    rows=self.rows, elapsed_seconds=(min(((s or {}).get('elapsed_seconds') or 0) for s in summaries) - self.warmup_ms / 1000) if summaries else 0,
                    p95_ms={k: rank(v, .95) for k, v in self.by_kind.items()}, p99_ms={k: rank(v, .99) for k, v in self.by_kind.items()},
                    kinds=dict(self.kinds), endpoints=self.endpoint_stats(),
                    logical_tiles=self.kinds.get('map', 0), native_routes=self.kinds.get('route', 0), logical_actors=len(self.actors),
                    max_in_flight=total('max_in_flight'), error_kind=next((s.get('error_kind') for s in summaries if s and s.get('error_kind') != 'none'), 'none'),
                    first_failure=firsts[0] if firsts else None)


def accumulate(rows, warmup_ms=0):
    merged = Merge(warmup_ms)
    for row in rows:
        merged.add(row)
    return merged


def endpoint_stats(rows, warmup_ms=0):
    """Per endpoint, from the response rows themselves (Merge)."""
    return accumulate(rows, warmup_ms).endpoint_stats()


def merge(summaries, rows, shards, warmup_ms=0):
    """One stage from its shards and their rows (Merge.result)."""
    return accumulate(rows, warmup_ms).result(summaries, shards)


# ------------------------------------------------------------------ one stage
def side_argument(argument, run, at):
    """One side-script argument with its placeholders filled: {label} the run's container label filter, {at} the start
    instant (epoch ms)."""
    return argument.replace('{label}', f'{run.label}={run.id}').replace('{at}', str(at))


def run_stage(run, out, name, seconds, placement, configs, prefix, command=node_command, mounts=None, extra='', wrap=None,
              shard_files=(), scrub=lambda data: data, more_windows=None, side=(), on_launch=None, keep_rows=True):
    """Write each shard's config for one shared start instant, start the stage on the VM, wait for it, then fetch and
    merge. configs(shard, at_ms) → config bytes. wrap(generator script, at_ms) → the stage body (P13 adds its
    candidate); more_windows() adds resource windows read after the stage (P13's candidate). shard_files: extra per-shard
    result names to fetch (e.g. 'sessions.jsonl'). scrub(bytes) → bytes is applied to every text file before it is
    written to evidence. side: (script, output, *arguments) run-folder scripts started beside the sampler for the whole
    stage as `python3 <script> <output> <seconds> <arguments>`, where an argument `{label}` becomes the run's container
    label filter and `{at}` the shards' shared start instant in epoch ms (P14-T017's cache drill and P14-T018's build
    drill act on the generator's own clock); each output is gzipped before the samples (P14-T007's slow sampler, P14-T006's guard). on_launch(at)
    runs once the stage is started on the VM (P14-T007 writes its provisional report there). keep_rows=False streams
    the rows to evidence without returning them (P14-T007's 6.3 M rows). Returns (summary, rows or None, extra files by
    shard)."""
    shards = [f'{name}-{k}' for k in range(placement['shards'])]
    at = int(run.sh('date +%s%3N', name + '_clock').strip()) + placement['start_lead_seconds'] * 1000  # one instant for every shard
    total = seconds + placement['warmup_seconds']
    run.upload({f'config-{shard}.json': (configs(shard, at), 0o444) for shard in shards}, name + '_config')
    _, gen = generator_script(run, name, total, placement, prefix, command, mounts, extra)
    body = gen if wrap is None else wrap(gen, at)
    # The stage's last step gzips the samples: that file existing is how wait_stage knows the stage ended.
    length = total + placement['start_lead_seconds'] + placement.get('shard_slack_seconds', 300) + 600
    starts = ''.join(f"python3 {run.dir}/{script} {run.dir}/results/{name}-{output} {length}{''.join(' ' + side_argument(a, run, at) for a in args)} &\nside{k}=$!\n"
                     for k, (script, output, *args) in enumerate(side))
    stops = ''.join(f"kill $side{k} 2>/dev/null\nwait $side{k} 2>/dev/null\ngzip -f {run.dir}/results/{name}-{output}\n" for k, (_, output, *_) in enumerate(side))
    script = (f"set -u\ninstall -d -m 0777 {run.dir}/results\n"
              f"sh {run.dir}/sampler.sh {run.dir}/results/{name}-samples.txt {length} &\nsampler=$!\n{starts}"
              f"(\n{body}) &\nmain=$!\nwait $main\n{stops}kill $sampler 2>/dev/null\nwait $sampler 2>/dev/null\ngzip -f {run.dir}/results/{name}-samples.txt\n")
    run.upload({f'stage-{name}.sh': (script.encode(), 0o500)}, name + '_script')
    # Detached from the ssh session (its own session, stdin closed): a lost controller connection (run 20261215T104510Z,
    # the Mac's network dropped 11 minutes into the rated run) no longer decides whether the stage or its evidence finish.
    run.sh(f"install -d -m 0777 {run.dir}/results && setsid -f sh {run.dir}/stage-{name}.sh > {run.dir}/results/{name}-stage.log 2>&1 < /dev/null",
           name + '_launch')
    if on_launch is not None:
        on_launch(at)
    return collect_stage(run, out, name, placement, wait_stage(run, name, stage_deadline(total, placement, wrap)),
                         shard_files=shard_files, scrub=scrub, more_windows=more_windows, side=side, keep_rows=keep_rows)


def stage_deadline(total, placement, wrap=None):
    """Seconds after which a stage that has not ended is a failure: its length, the start lead, the shards' slack after
    the window (300 s unless the placement sets more) and the cleanup margin."""
    return total + placement['start_lead_seconds'] + placement.get('shard_slack_seconds', 300) + (300 if wrap is None else 900)


def wait_stage(run, name, deadline_seconds, poll_seconds=30, sleep=time.sleep, clock=time.monotonic):
    """Wait for a started stage to end, riding out lost ssh connections until the deadline. Returns how many polls could
    not reach the VM; a stage still running at the deadline raises stage_did_not_finish."""
    deadline, lost = clock() + deadline_seconds, 0
    while True:
        try:
            if run.sh(f"test -e {run.dir}/results/{name}-samples.txt.gz && echo ended || echo running", name + '_wait').strip() == 'ended':
                return lost
        except remote.RemoteError as error:
            lost += 1
            log(run.operation, name + '_wait', run.id, run.started, str(error), lost_polls=lost)
        if clock() >= deadline:
            raise RuntimeError('stage_did_not_finish')
        sleep(poll_seconds)


def stage_start(run, name):
    """The shared start instant (epoch seconds) of a stage, as its shard configs on the VM carry it."""
    return json.loads(run.fetch(f'config-{name}-0.json', name + '_start'))['shard']['startAtEpochMs'] / 1000


def collect_stage(run, out, name, placement, lost_polls=0, shard_files=(), scrub=lambda data: data, more_windows=None, side=(), keep_rows=True):
    """Fetch and merge an ended stage. Also how a controller that lost its connection resumes the run (p14_oracle
    --resume): everything it needs is in the run directory on the VM. Response rows are streamed line by line (fetched to
    disk, scrubbed, recompressed and merged in one pass); keep_rows=False returns None instead of the rows."""
    shards = [f'{name}-{k}' for k in range(placement['shards'])]
    start = stage_start(run, name)
    windows = dict(warmup=(start, start + placement['warmup_seconds']), measured=(start + placement['warmup_seconds'], math.inf))
    if more_windows is not None:
        windows.update(more_windows())
    samples = run.fetch(f'results/{name}-samples.txt.gz', name)
    (out/f'{name}-samples.txt.gz').write_bytes(samples)
    for _, output, *_ in side:
        (out/f'{name}-{output}.gz').write_bytes(gzip.compress(scrub(gzip.decompress(run.fetch(f'results/{name}-{output}.gz', name)))))
    summaries, rows, extras, missing = [], [] if keep_rows else None, {}, []
    merged = Merge(placement['warmup_seconds'] * 1000)

    def take(shard, item):
        """Every file of every shard is fetched even when another is absent: a shard that stopped early still leaves its
        own error and its keeper's log in evidence. An absent file is listed in the summary's `missing_files`."""
        data = run.fetch(f'results/{shard}-{item}', name, missing_ok=True)
        if data is None:
            missing.append(f'{shard}-{item}')
            return b''
        return data

    for shard in shards:  # the shard's own output first, so a shard that never started still names why
        for stream in ('stdout', 'stderr'):
            (out/f'{shard}-{stream}.txt').write_bytes(scrub(take(shard, f'{stream}.txt')))
        for item in shard_files:
            data = scrub(take(shard, item))
            (out/f'{shard}-{item}').write_bytes(data)
            extras.setdefault(shard, {})[item] = data
        raw = scrub(take(shard, 'load-result.json'))
        summaries.append(json.loads(raw) if raw else None)
        (out/f'{shard}-load-result.json').write_bytes(raw)
        fetched = out/f'.{shard}-responses.fetched.gz'
        if run.fetch_to(f'results/{shard}-responses.jsonl.gz', fetched, name, missing_ok=True) is None:
            missing.append(f'{shard}-responses.jsonl.gz')
            fetched.write_bytes(gzip.compress(b''))
        with gzip.open(fetched, 'rb') as source, gzip.open(out/f'{shard}-responses.jsonl.gz', 'wb') as sink:
            for line in source:
                line = scrub(line)
                sink.write(line)
                if line.strip():
                    row = json.loads(line)
                    merged.add(row)
                    if keep_rows:
                        rows.append(row)
        fetched.unlink()
        (out/f'{shard}-generator-host-config.json').write_bytes(scrub(take(shard, 'host-config.json')))
    summary = merged.result(summaries, placement['shards'])
    summary['row_facts'] = merged.facts()
    summary['missing_files'] = missing
    if missing:
        summary['status'] = 'failed'
    summary['resources'] = resources(gzip.decompress(samples).decode(), windows)
    summary['start_epoch'] = start
    summary['controller_lost_polls'] = lost_polls
    # The detached stage's own shell output; absent only when the stage never started.
    (out/f'{name}-stage.log').write_bytes(scrub(run.fetch(f'results/{name}-stage.log', name, missing_ok=True) or b''))
    return summary, rows, extras
