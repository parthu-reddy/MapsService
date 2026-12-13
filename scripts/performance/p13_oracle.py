#!/usr/bin/env python3
"""P13-T011 on Oracle staging: candidate build limits protect serving under rated public load.

    python3 scripts/performance/p13_oracle.py [--baseline-seconds 1800]

Plan and decisions: execution/maps-priority/p13-t011-oracle/. Workload and budgets are the frozen v8 policy
(evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json); only placement is the VM's (D1).

Stages, all on the VM: readiness (expected tile hashes and route captured once, D2, then a 30 s generator check) →
baseline (1800 s) → healthy candidate build under load → exhausted candidate build (16 MiB scratch, then one --resume)
under load → recovery (60 s). The generator is scripts/performance/mixed-public-load.mjs on the pinned Linux Node in a
container capped at 0.5 CPU / 256 MiB on the host network, reaching Caddy on loopback over HTTPS. The candidate is the
P04 engine fixture (maps-engine-build, its prepared input and pinned Valhalla 3.9.1 image) in a container with 1 CPU,
768 MiB and no network. Active data: the release id and every user table's exact row count are compared before/after.

Evidence goes to evidence/P13/P13-T011/oracle-runs/<run>/ (report.json, per-stage generator summaries and gzipped
response rows, candidate proof files). Exit 0 only when every assertion passes, 2 when any fails, 1 on an error.
Everything the run creates on the VM carries the label maps.p13-oracle=<run> and is removed at the end.
"""
import argparse
import base64
import datetime
import gzip
import hashlib
import io
import json
import math
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import remote  # noqa: E402

POLICY_FILE = ROOT/'evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json'
FIXTURE = ROOT/'evidence/P04/engine-regional-runs/20261025T175349.390507Z'
NODE = ROOT/'.tools/node-linux-v24.16.0/node'
NODE_SHA256 = '3a988781edde7f1c76751f771cf402e0866fb4a81fbcd0852a2ce2f5bd2ccd37'
GENERATOR_IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'
GO = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
RELEASE = '00000000-0000-4000-8000-000000000461'
STAGING = ROOT/'config/deploy/oracle-staging.json'
RUNS = ROOT/'evidence/P13/P13-T011/oracle-runs'
VM_ROOT = '/opt/maps/p13-t011'
ORIGIN_CERT = '/opt/maps/runtime/private/origin.crt'
LABEL = 'maps.p13-oracle'
# D1: the VM's placement. Workload and budgets come from the frozen policy unchanged.
# D3: the gateway admits 100 public requests/s per client, so the 25 actors are 5 clients (shards) of 5 actors at 41/s, each its
# own container on the stack's ingress network reaching Caddy as a separate peer. The limiter is unchanged.
PLACEMENT = dict(shards=5, generator_cpus='0.2', generator_memory='128m', generator_pids=64, generator_network='maps-staging_ingress',
                 proxy='proxy', candidate_cpus='1', candidate_memory='768m', candidate_pids=128, exhausted_scratch='16m',
                 readiness_seconds=30, loaded_seconds=120, warmup_seconds=10, candidate_cpu_shares=2, candidate_blkio_weight=10,
                 start_lead_seconds=20)
# D6: every stage starts fresh generator processes, whose first seconds open new TLS connections (run 20261213T065928Z:
# the first 10 s of every stage was slow, baseline included, with no build running). Each stage therefore runs
# warmup_seconds longer and starts measuring after that warm-up. Every warm-up request must still be correct; only
# latency excludes it. The candidate starts after the warm-up and runs at the lowest CPU and disk priority on top of its
# quotas.
# D7: the shards together offer exactly the single generator's schedule from one start instant on the VM's clock
# (start_lead_seconds after the configs are written), so routes stay 200 ms apart. Run 20261213T091106Z showed shards on
# their own clocks put routes at random phases fixed for a whole stage, which alone moved route p95 by up to 50%.
SHORT_ROUTE = [{'lon': 77.592, 'lat': 12.97}, {'lon': 77.608, 'lat': 12.97}]
CENTRE_TILE = (14, 11740, 7600)  # Bengaluru, the staging map's opening view


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def log(stage, run_id, started, error_kind=None, **extra):
    print(json.dumps(dict(operation='p13_oracle', stage=stage, run_id=run_id, elapsed_seconds=round(time.monotonic() - started, 1),
                          error_kind=error_kind, **extra)), flush=True)


# ------------------------------------------------------------------ evaluation (pure; unit-tested)
def evaluate(policy, stages, candidate, before, after):
    """stages: {name: generator summary}; candidate: {'healthy': {...}, 'exhausted': {...}}; before/after: active data.
    Returns (passed, assertions) with every original assertion named."""
    a = {}
    for name in ('readiness', 'baseline', 'healthy', 'exhausted', 'recovery'):
        s = stages.get(name) or {}
        a[f'{name}_all_offered_work_correct'] = s.get('status') == 'passed' and s.get('failed') == 0 and s.get('unsent') == 0 \
            and s.get('offered') == s.get('completed') and s.get('offered', 0) > 0
        if name == 'readiness':
            continue
        a[f'{name}_absolute_latency'] = all(
            (s.get('p95_ms') or {}).get(kind, math.inf) <= policy['absolute_p95_ms'][kind]
            and (s.get('p99_ms') or {}).get(kind, math.inf) <= policy['absolute_p99_ms'][kind] for kind in ('map', 'route'))
    base = stages.get('baseline') or {}
    a['baseline_duration'] = (base.get('elapsed_seconds') or 0) >= policy['baseline_seconds']
    a['baseline_rate'] = base.get('logical_tiles', 0) >= policy['logical_tile_rps'] * policy['baseline_seconds'] \
        and base.get('native_routes', 0) >= policy['route_rps'] * policy['baseline_seconds'] and base.get('logical_actors') == policy['logical_actors']
    for name in ('healthy', 'exhausted'):
        s = stages.get(name) or {}
        a[f'{name}_window_at_least_minimum'] = (s.get('elapsed_seconds') or 0) >= policy['loaded_minimum_seconds']
        a[f'{name}_interference_within_bound'] = all(
            (s.get('p95_ms') or {}).get(kind, math.inf) <= (1 + policy['max_p95_increase_fraction']) * (base.get('p95_ms') or {}).get(kind, 0)
            for kind in ('map', 'route'))
    a['recovery_duration'] = ((stages.get('recovery') or {}).get('elapsed_seconds') or 0) >= policy['recovery_seconds']
    healthy, exhausted = candidate.get('healthy') or {}, candidate.get('exhausted') or {}
    a['healthy_candidate_built_within_quota'] = healthy.get('exit') == 0 and healthy.get('result_status') == 'built' \
        and healthy.get('memory_peak_bytes', math.inf) <= healthy.get('memory_limit_bytes', 0) and healthy.get('within_loaded_window') is True
    a['exhausted_candidate_refused_visibly'] = exhausted.get('first_status') == 'rejected' and exhausted.get('first_code') in (
        'ENGINE_BUILD_FAILED', 'ENGINE_CHECKPOINT_FAILED', 'JOB_DISK_QUOTA', 'ENGINE_DISK_FULL') and exhausted.get('within_loaded_window') is True
    a['exhaustion_actually_reached'] = exhausted.get('scratch_available_bytes_min') == 0
    a['no_unbounded_retry'] = exhausted.get('exits') == [1, 1] and exhausted.get('retry_status') == 'rejected'
    a['failed_candidate_never_sealed'] = exhausted.get('sealed') is False
    a['exhausted_within_memory_quota'] = exhausted.get('memory_peak_bytes', math.inf) <= exhausted.get('memory_limit_bytes', 0)
    a['active_release_unchanged'] = bool(before.get('release')) and before.get('release') == after.get('release')
    a['user_tables_unchanged'] = bool(before.get('tables')) and before.get('tables') == after.get('tables')
    # Serving stayed up: the same containers, none restarted or recreated (restart count and start time unchanged).
    a['serving_never_restarted'] = bool(before.get('containers')) and before.get('containers') == after.get('containers')
    return all(a.values()), a


def rank(values, p):
    """Nearest rank, as open-arrival.mjs histogram() computes it."""
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * p) - 1] if ordered else None


def merge(summaries, rows, warmup_ms=0):
    """One stage from its shards: counts add (warm-up included, so every request must be correct), percentiles come from
    every shard's rows scheduled after the warm-up (D6)."""
    latency = {'map': [], 'route': []}
    for row in rows:
        if row['scheduled_ms'] >= warmup_ms:
            latency[row['kind']].append(row['offered_elapsed_ms'])
    complete = len(summaries) == PLACEMENT['shards'] and all(summaries)
    total = lambda key: sum((s or {}).get(key) or 0 for s in summaries)  # noqa: E731
    firsts = [s.get('first_failure') for s in summaries if s and s.get('first_failure')]
    return dict(status='passed' if complete and all(s.get('status') == 'passed' for s in summaries) and len(rows) == total('completed') else 'failed',
                shards=len(summaries), offered=total('offered'), completed=total('completed'), failed=total('failed'), unsent=total('unsent'),
                rows=len(rows), elapsed_seconds=(min(((s or {}).get('elapsed_seconds') or 0) for s in summaries) - warmup_ms / 1000) if summaries else 0,
                p95_ms={k: rank(v, .95) for k, v in latency.items()}, p99_ms={k: rank(v, .99) for k, v in latency.items()},
                logical_tiles=total('logical_tiles'), native_routes=total('native_routes'), logical_actors=total('logical_actors'),
                max_in_flight=total('max_in_flight'), error_kind=next((s.get('error_kind') for s in summaries if s and s.get('error_kind') != 'none'), 'none'),
                first_failure=firsts[0] if firsts else None)


# ------------------------------------------------------------------ VM helpers
class Run:
    def __init__(self, run_id):
        self.target, self.id, self.dir = remote.load_target(), run_id, f'{VM_ROOT}/{run_id}'
        self.started = time.monotonic()

    def sh(self, script, stage, timeout=300):
        return remote.run(self.target, script, 'p13_oracle', stage, timeout=timeout, root=True)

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

    def fetch(self, path, stage):
        done = subprocess.run([*remote.ssh_argv(self.target), f"sudo -n cat {self.dir}/{path}"], capture_output=True, timeout=600)
        if done.returncode:
            raise RuntimeError(f'fetch_failed:{stage}')
        return done.stdout


# Runs on the VM (python3, as root): follows the browser's chain to the tile template and the route path, then captures the
# expected answers once (D2). Prints one `ready=<json>` line; never prints addresses.
READINESS = r'''
import base64, hashlib, json, socket, ssl, sys, http.client
spec = json.loads(base64.b64decode(sys.argv[1]))
host = spec['host']
context = ssl.create_default_context(cafile=spec['ca_file'])
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
class Loopback(http.client.HTTPSConnection):
    def connect(self):
        self.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=30), server_hostname=host)
def call(path, body=None):
    c = Loopback(host, timeout=30)
    c.request('POST' if body else 'GET', path, json.dumps(body).encode() if body else None,
              {'Host': host, 'Accept': 'application/json', 'User-Agent': 'maps-p13-t011-load/1', **({'Content-Type': 'application/json'} if body else {})})
    r = c.getresponse(); raw = r.read(); headers = {k.lower(): v for k, v in r.getheaders()}; c.close()
    return r.status, raw, headers
from urllib.parse import urljoin, urlsplit
def path_of(url, base):
    return urlsplit(urljoin('https://' + host + base, url)).path
status, raw, _ = call('/api/v1/release/v1/context'); assert status == 200, ('context', status)
pin = json.loads(raw); base = '/api/v1/release/'
services = {k: path_of(v, base) for k, v in pin['services'].items()}
# The browser's chain: the deployed asset release names the tile release (basemap.json), which names the tile template.
status, raw, _ = call(spec['asset_release']); assert status == 200, ('asset release', status)
tilejson = path_of(json.loads(raw)['tilejson'], spec['asset_release'])
status, raw, _ = call(tilejson); assert status == 200, ('tilejson', status)
template = path_of(json.loads(raw)['tiles'][0], tilejson)
z, cx, cy = spec['centre']
tiles, release_headers = [], set()
for dy in range(-3, 4):
    for dx in range(-3, 4):
        path = template.replace('{z}', str(z)).replace('{x}', str(cx + dx)).replace('{y}', str(cy + dy))
        status, raw, headers = call(path)
        if status == 200 and raw and len(tiles) < 29:
            tiles.append(dict(path=path, sha256=hashlib.sha256(raw).hexdigest(), xyz=[z, cx + dx, cy + dy]))
            release_headers.add(headers.get('x-maps-release'))
assert len(tiles) == 29 and len(release_headers) == 1, ('tiles', len(tiles), len(release_headers))
status, raw, _ = call(services['graph'] + 'capabilities'); assert status == 200, ('capabilities', status)
graph = json.loads(raw)
body = dict(locations=spec['route'], profile='car', graph_release=graph['graph_release'], coverage_snapshot=graph['coverage_snapshot'],
            profile_gate=graph['profile_gate'], exclude_ferries=True, alternatives=False, routing_scope='country_development')
status, raw, headers = call(services['graph'] + 'directions', body); assert status == 200, ('route', status)
route = json.loads(raw); route.pop('save_selection', None)
for r in route.get('routes', []):
    r.pop('computed_at_utc', None)
print('ready=' + json.dumps(dict(release=pin['release'], route_release=headers.get('x-maps-release'), tile_release=release_headers.pop(),
                                 tiles=tiles, route_path=services['graph'] + 'directions', route_body=body, expected_route=route)))
'''

ACTIVE_DATA = r'''set -eu
db=$(docker ps -q --filter label=com.docker.compose.project=maps-staging --filter label=com.docker.compose.service=database | head -1)
user=$(docker exec "$db" printenv POSTGRES_USER)
tables=$(docker exec "$db" psql -X -At -U "$user" -d maps -c "select format('select %L||''=''||count(*) from %I.%I', schemaname||'.'||relname, schemaname, relname) from pg_stat_user_tables order by 1" | paste -sd ';' -)
echo "restarts=$(docker ps -q --filter label=com.docker.compose.project=maps-staging | xargs docker inspect -f '{{index .Config.Labels "com.docker.compose.service"}}:{{.RestartCount}}:{{.State.StartedAt}}' | sort | paste -sd ',' -)"
echo "tables=$(docker exec "$db" psql -X -At -U "$user" -d maps -c "$tables" | paste -sd ',' -)"
'''


def active_data(run, stage, host):
    text = run.sh(ACTIVE_DATA, stage)
    tables = dict(item.split('=', 1) for item in text.split('tables=', 1)[1].strip().split(',') if '=' in item)
    restarts = dict(item.split(':', 1) for item in text.split('restarts=', 1)[1].split('\n', 1)[0].strip().split(',') if ':' in item)
    spec = base64.b64encode(json.dumps(dict(host=host)).encode()).decode()
    release = run.sh(f"python3 - '{spec}' <<'PY'\n" + CONTEXT_RELEASE + "\nPY\n", stage + '_release')
    return dict(tables=tables, release=release.split('release=', 1)[1].strip(), containers=restarts)


CONTEXT_RELEASE = r'''
import base64, json, socket, ssl, sys, http.client
host = json.loads(base64.b64decode(sys.argv[1]))['host']
context = ssl.create_default_context(cafile='/opt/maps/runtime/private/origin.crt')
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
c = http.client.HTTPSConnection(host, timeout=30)
c.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=30), server_hostname=host)
c.request('GET', '/api/v1/release/v1/context', headers={'Host': host, 'User-Agent': 'maps-p13-t011-load/1'})
r = c.getresponse(); body = json.loads(r.read())
print('release=' + body['release'])
'''


# Runs on the VM beside every stage (sh, as root): once a second, the host CPU line, memory available and page cache, and
# every container's CPU use, CFS throttling, major faults and memory from its cgroup. A container's name is printed the first
# time its id is seen. Diagnostic evidence only (run 20261213T072055Z: route latency rose during and after candidate builds
# for a cause not visible in the generator or engine logs); it changes no assertion.
SAMPLER = r"""out=$1
end=$(( $(date +%s) + $2 ))
seen=' '
: > "$out"
while [ "$(date +%s)" -lt "$end" ]; do
  {
    echo "t $(date +%s.%N)"
    head -1 /proc/stat
    awk '/^(MemAvailable|Cached):/{printf "%s %s ", $1, $2} END{print ""}' /proc/meminfo | sed 's/^/m /'
    for d in /sys/fs/cgroup/system.slice/docker-*.scope; do
      [ -d "$d" ] || continue
      id=${d##*/docker-}; id=${id%.scope}
      case "$seen" in *" $id "*) ;; *) seen="$seen$id "; echo "n $id $(docker inspect -f '{{.Name}}' "$id" 2>/dev/null)";; esac
      echo "c $id $(awk '$1~/^(usage_usec|throttled_usec|nr_throttled)$/{printf "%s=%s ", $1, $2}' "$d/cpu.stat" 2>/dev/null)$(awk '$1~/^(pgmajfault|file)$/{printf "%s=%s ", $1, $2}' "$d/memory.stat" 2>/dev/null)current=$(cat "$d/memory.current" 2>/dev/null)"
    done
  } >> "$out" 2>/dev/null
  sleep 1
done
"""


def role(name):
    """A container's role from its name: the compose service, the generator or the candidate."""
    name = name.lstrip('/')
    if name.startswith('p13-gen-'):
        return 'generator'
    if name.startswith('p13-cand-'):
        return 'candidate'
    if name.startswith('maps-staging-'):
        return name[len('maps-staging-'):].rsplit('-', 1)[0]
    return 'other'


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
        elif kind == 'n':
            cid, _, name = rest.partition(' ')
            names[cid] = role(name)
        elif kind == 'c':
            cid, _, fields = rest.partition(' ')
            values = dict(f.split('=', 1) for f in fields.split() if '=' in f and f.split('=', 1)[1].isdigit())
            bucket = current['roles'].setdefault(names.get(cid, 'other'), {})
            for key, value in values.items():
                bucket[key] = bucket.get(key, 0) + int(value)
    rows = []
    for before, after in zip(samples, samples[1:]):
        if 'cpu' not in before or 'cpu' not in after:
            continue
        seconds = after['t'] - before['t']
        delta = [b - a for a, b in zip(before['cpu'], after['cpu'])]
        total = sum(delta[:8]) or 1
        row = dict(t=after['t'], busy_pct=100 * (total - delta[3] - delta[4]) / total, iowait_pct=100 * delta[4] / total,
                   steal_pct=100 * delta[7] / total, mem_available=after.get('mem', {}).get('MemAvailable'),
                   cached=after.get('mem', {}).get('Cached'), roles={})
        for name, now in after['roles'].items():
            was = before['roles'].get(name)
            if not was:
                continue
            row['roles'][name] = dict(cores=max(0, now.get('usage_usec', 0) - was.get('usage_usec', 0)) / 1e6 / seconds,
                                      throttled_ms_per_s=max(0, now.get('throttled_usec', 0) - was.get('throttled_usec', 0)) / 1e3 / seconds,
                                      major_faults=max(0, now.get('pgmajfault', 0) - was.get('pgmajfault', 0)),
                                      memory=now.get('current'), file=now.get('file'))
        rows.append(row)

    def summary(selected):
        if not selected:
            return None
        stat = lambda values: dict(mean=round(sum(values) / len(values), 3), max=round(max(values), 3)) if values else None  # noqa: E731
        out = dict(samples=len(selected), host={k: stat([r[k] for r in selected]) for k in ('busy_pct', 'iowait_pct', 'steal_pct')},
                   mem_available_min=min((r['mem_available'] for r in selected if r['mem_available'] is not None), default=None),
                   cached_min=min((r['cached'] for r in selected if r['cached'] is not None), default=None), roles={})
        for name in sorted({n for r in selected for n in r['roles']}):
            values = [r['roles'][name] for r in selected if name in r['roles']]
            out['roles'][name] = dict(cores=stat([v['cores'] for v in values]), throttled_ms_per_s=stat([v['throttled_ms_per_s'] for v in values]),
                                      major_faults=sum(v['major_faults'] for v in values),
                                      file_min=min((v['file'] for v in values if v['file'] is not None), default=None),
                                      file_max=max((v['file'] for v in values if v['file'] is not None), default=None))
        return out
    result = dict(all=summary(rows))
    for label, (start, end) in (windows or {}).items():
        result[label] = summary([r for r in rows if start < r['t'] <= end])
    return result


def generator_script(run, stage, seconds):
    """The stage's shards run together; each is its own client of Caddy on the ingress network (D3)."""
    names = [f'p13-gen-{run.id.lower()}-{stage}-{k}' for k in range(PLACEMENT['shards'])]
    lines = [f'set -u\ncd {run.dir}\ninstall -d -m 0777 results']
    for k, name in enumerate(names):
        shard = f'{stage}-{k}'
        lines.append(f'''docker rm -f {name} >/dev/null 2>&1 || true
timeout {seconds + 120} docker run --name {name} --label {LABEL}={run.id} --network {PLACEMENT['generator_network']} --read-only \\
  --user 65534:65534 --cpus {PLACEMENT['generator_cpus']} --memory {PLACEMENT['generator_memory']} --memory-swap {PLACEMENT['generator_memory']} \\
  --pids-limit {PLACEMENT['generator_pids']} --cap-drop ALL --security-opt no-new-privileges:true --tmpfs /tmp:rw,size=8m \\
  --mount type=bind,src={run.dir}/node,dst=/node,readonly --mount type=bind,src={run.dir}/runner,dst=/runner,readonly \\
  --mount type=bind,src={run.dir}/config-{shard}.json,dst=/config.json,readonly --mount type=bind,src={run.dir}/results,dst=/results \\
  --entrypoint /node {GENERATOR_IMAGE} /runner/mixed-public-load.mjs /config.json /results/{shard}-load-result.json \\
  /results/{shard}-responses.jsonl /results/{shard}-progress.json > results/{shard}-stdout.txt 2> results/{shard}-stderr.txt &''')
    lines.append('wait')
    for k, name in enumerate(names):
        shard = f'{stage}-{k}'
        lines.append(f"docker inspect {name} --format '{{{{json .HostConfig}}}}' > results/{shard}-host-config.json\n"
                     f"docker rm {name} >/dev/null\ngzip -f results/{shard}-responses.jsonl")
    return names, '\n'.join(lines) + '\n'


def candidate_script(run, stage, exhausted, image):
    name = f'p13-cand-{run.id.lower()}-{stage}'
    jobs = f"--tmpfs /jobs:rw,size={PLACEMENT['exhausted_scratch']}" if exhausted else f'--mount type=bind,src={run.dir}/jobs-{stage},dst=/jobs'
    inner = f'''/maps-engine-build --prepared /prepared --output-root /jobs --release {RELEASE} --policy /policy.json > /proof/{stage}-first.json 2> /proof/{stage}-first.log
first=$?
df -B1 /jobs > /proof/{stage}-disk.txt
cat /sys/fs/cgroup/memory.peak > /proof/{stage}-memory.txt
cat /sys/fs/cgroup/memory.max > /proof/{stage}-memory-max.txt
'''
    if exhausted:
        inner += f'''tar -czf /proof/exhausted-attempt.tgz -C /jobs .
/maps-engine-build --prepared /prepared --output-root /jobs --release {RELEASE} --policy /policy.json --resume > /proof/exhausted-retry.json 2> /proof/exhausted-retry.log
retry=$?
df -B1 /jobs >> /proof/{stage}-disk.txt
printf '%s %s\\n' "$first" "$retry" > /proof/exhausted-exits.txt
exit "$first"
'''
    else:
        inner += 'exit "$first"\n'
    return name, f'''set -u
cd {run.dir}
install -d -m 0777 proof jobs-{stage}
start=$(date +%s.%N)
docker run --name {name} --label {LABEL}={run.id} --network none --read-only --cpus {PLACEMENT['candidate_cpus']} \\
  --cpu-shares {PLACEMENT['candidate_cpu_shares']} --blkio-weight {PLACEMENT['candidate_blkio_weight']} \\
  --memory {PLACEMENT['candidate_memory']} --memory-swap {PLACEMENT['candidate_memory']} --pids-limit {PLACEMENT['candidate_pids']} \\
  --cap-drop ALL --security-opt no-new-privileges:true --tmpfs /tmp:rw,size=8m {jobs} \\
  --mount type=bind,src={run.dir}/maps-engine-build,dst=/maps-engine-build,readonly \\
  --mount type=bind,src={run.dir}/prepared,dst=/prepared,readonly --mount type=bind,src={run.dir}/policy.json,dst=/policy.json,readonly \\
  --mount type=bind,src={run.dir}/proof,dst=/proof --entrypoint /bin/sh {image} -c '{inner.replace("'", "'\\''")}' > proof/{stage}-container.txt 2>&1
code=$?
end=$(date +%s.%N)
docker inspect {name} --format '{{{{json .HostConfig}}}}' > proof/{stage}-host-config.json
docker rm {name} >/dev/null
echo "exit=$code start=$start end=$end"
'''


def candidate_facts(run, stage, exhausted, window, line):
    facts = dict(kv.split('=', 1) for kv in line.split() if kv.split('=', 1)[0] in ('exit', 'start', 'end'))
    proof = lambda name: run.fetch(f'proof/{name}', stage).decode()  # noqa: E731
    out = dict(exit=int(facts['exit']), memory_peak_bytes=int(proof(f'{stage}-memory.txt')), memory_limit_bytes=int(proof(f'{stage}-memory-max.txt')),
               duration_seconds=float(facts['end']) - float(facts['start']), within_loaded_window=float(facts['end']) - float(facts['start']) <= window)
    first = json.loads(proof(f'{stage}-first.json') or '{}')
    if exhausted:
        retry = json.loads(proof('exhausted-retry.json') or '{}')
        disk = [line.split() for line in proof(f'{stage}-disk.txt').splitlines() if line.startswith('tmpfs') or line.startswith('/')]
        with tarfile.open(fileobj=io.BytesIO(run.fetch('proof/exhausted-attempt.tgz', stage))) as archive:
            sealed = any(n.endswith('/build.json') for n in archive.getnames())
        out.update(first_status=first.get('status'), first_code=first.get('code'), retry_status=retry.get('status'),
                   exits=[int(x) for x in proof('exhausted-exits.txt').split()], sealed=sealed,
                   scratch_available_bytes_min=min(int(row[3]) for row in disk) if disk else None)
    else:
        out.update(result_status=(first.get('result') or {}).get('status'))
    return out


def config(policy, ready, stage, seconds, run_id, ca, start_at_ms):
    """One shard's share of the frozen workload: the shards together offer the policy's rate from its actors (D3)."""
    cycle = ['route'] + ['map'] * 40
    shards, rate = PLACEMENT['shards'], policy['logical_tile_rps'] + policy['route_rps']
    if rate % shards or policy['logical_actors'] % shards or (rate // shards) % len(cycle):
        raise RuntimeError('workload_not_divisible_into_shards')
    base, index = stage.rsplit('-', 1)
    return dict(origin='https://' + json.loads(STAGING.read_text())['public_hostname'] + '/', connect=dict(address=PLACEMENT['proxy'], ca=ca),
                stage=base, shard=dict(index=int(index), count=shards, startAtEpochMs=start_at_ms), runId=run_id, seconds=seconds, rps=rate // shards, actors=policy['logical_actors'] // shards,
                maxInFlight=policy['maximum_in_flight'] // shards, timeoutMs=policy['request_timeout_seconds'] * 1000, maxLagMs=policy['max_dispatch_lag_ms'],
                cycle=cycle, tiles=ready['tiles'], routePath=ready['route_path'], routeBody=ready['route_body'],
                expectedRoute=ready['expected_route'], release=ready['route_release'], tileRelease=ready['tile_release'])


def deployed_asset_release():
    """The asset release the deployed stack serves, as the deploy tooling derives it (stack.release_config)."""
    import stack
    value = json.loads(stack.release_config(stack.load_config()))['national']['basemap_release']
    if len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        raise RuntimeError('asset_release_invalid')
    return value


def build_engine(out):
    env = dict(GOOS='linux', GOARCH='arm64', CGO_ENABLED='0', GOTOOLCHAIN='local', GOFLAGS='-mod=readonly',
               GOCACHE=str(ROOT/'.tools/go-cache'), GOPATH=str(ROOT/'.tools/go-path'), PATH='/usr/bin:/bin', HOME=str(Path.home()))
    subprocess.run([str(GO), 'build', '-trimpath', '-o', str(out), './cmd/maps-engine-build'], cwd=ROOT, env=env, check=True, timeout=600)
    return sha(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--baseline-seconds', type=int, default=None, help='only for a bounded engineering check; acceptance uses the policy value')
    args = parser.parse_args(argv)
    policy = json.loads(POLICY_FILE.read_text())
    baseline = args.baseline_seconds or policy['baseline_seconds']
    run_id = stamp()
    out = RUNS/run_id
    out.mkdir(parents=True)
    run = Run(run_id)
    host = json.loads(STAGING.read_text())['public_hostname']
    fixture_policy = json.loads((FIXTURE/'fixture/policy.json').read_text())
    report = dict(run_id=run_id, procedure='P13-T011', policy=str(POLICY_FILE.relative_to(ROOT)), policy_sha256=sha(POLICY_FILE),
                  placement=PLACEMENT, engineering_only=baseline != policy['baseline_seconds'], baseline_seconds=baseline,
                  candidate_image=fixture_policy['engine_image'], generator_image=GENERATOR_IMAGE, capacity_rated=False, production_ready=False,
                  decisions='execution/maps-priority/p13-t011-oracle/DECISIONS.md', stages={}, candidate={}, errors=[])
    stage = 'prepare'
    try:
        if sha(NODE) != NODE_SHA256:
            raise RuntimeError('node_binary_pin_mismatch')
        with tempfile.TemporaryDirectory() as folder:
            engine = Path(folder)/'maps-engine-build'
            report['engine_build_sha256'] = build_engine(engine)
            files = {'node': (NODE, 0o555), 'maps-engine-build': (engine, 0o555), 'sampler.sh': (SAMPLER.encode(), 0o555), 'policy.json': (FIXTURE/'fixture/policy.json', 0o444),
                     'runner/mixed-public-load.mjs': (ROOT/'scripts/performance/mixed-public-load.mjs', 0o444),
                     'runner/open-arrival.mjs': (ROOT/'scripts/performance/open-arrival.mjs', 0o444)}
            for path in sorted((FIXTURE/'prepared').rglob('*')):
                if path.is_file():
                    files['prepared/' + str(path.relative_to(FIXTURE/'prepared'))] = (path, 0o444)
            report['inputs_sha256'] = {name: sha(src) if isinstance(src, Path) else hashlib.sha256(src).hexdigest() for name, (src, _) in files.items()}
            run.upload(files, stage)
        log(stage, run_id, run.started)
        stage = 'images'
        run.sh(f"docker image inspect {GENERATOR_IMAGE} >/dev/null && (docker image inspect {fixture_policy['engine_image']} >/dev/null 2>&1 || docker pull -q {fixture_policy['engine_image']} >/dev/null)", stage, timeout=900)
        stage = 'active_data_before'
        report['before'] = before = active_data(run, stage, host)
        stage = 'readiness_capture'
        report['asset_release'] = asset_release = deployed_asset_release()
        spec = base64.b64encode(json.dumps(dict(host=host, ca_file=ORIGIN_CERT, centre=CENTRE_TILE, route=SHORT_ROUTE,
                                                asset_release=f'/assets/{asset_release}/release.json')).encode()).decode()
        ready = json.loads(run.sh(f"python3 - '{spec}' <<'PY'\n" + READINESS + "\nPY\n", stage).split('ready=', 1)[1])
        report['expected'] = dict(tiles=ready['tiles'], route_release=ready['route_release'], tile_release=ready['tile_release'],
                                  route_sha256=hashlib.sha256(json.dumps(ready['expected_route'], sort_keys=True).encode()).hexdigest())
        ca = run.sh(f'cat {ORIGIN_CERT}', 'origin_certificate')
        log(stage, run_id, run.started)

        def load(name, seconds, candidate=None):
            shards = [f'{name}-{k}' for k in range(PLACEMENT['shards'])]
            at = int(run.sh('date +%s%3N', name + '_clock').strip()) + PLACEMENT['start_lead_seconds'] * 1000  # D7: one instant for every shard
            run.upload({f'config-{shard}.json': (json.dumps(config(policy, ready, shard, seconds + PLACEMENT['warmup_seconds'], run_id, ca, at)).encode(), 0o444) for shard in shards},
                       name + '_config')
            _, gen = generator_script(run, name, seconds + PLACEMENT['warmup_seconds'])
            body = gen if candidate is None else \
                f"(\n{gen}) &\ngen=$!\nsleep $(awk -v now=$(date +%s%3N) 'BEGIN{{printf \"%.3f\", ({at + (PLACEMENT['warmup_seconds'] + 5) * 1000} - now) / 1000}}')\n(\n{candidate[1]}) > {run.dir}/results/{name}-candidate.txt 2>&1\nwait $gen\n"
            # the candidate starts 5 s into the measured window, after the generators' warm-up; the sampler runs beside the stage
            script = (f"set -u\ninstall -d -m 0777 {run.dir}/results\n"
                      f"sh {run.dir}/sampler.sh {run.dir}/results/{name}-samples.txt {seconds + PLACEMENT['warmup_seconds'] + PLACEMENT['start_lead_seconds'] + 900} &\nsampler=$!\n"
                      f"(\n{body}) &\nmain=$!\nwait $main\nkill $sampler 2>/dev/null\nwait $sampler 2>/dev/null\ngzip -f {run.dir}/results/{name}-samples.txt\n")
            run.sh(script, name, timeout=seconds + PLACEMENT['start_lead_seconds'] + (300 if candidate is None else 900))
            start = at / 1000
            windows = dict(warmup=(start, start + PLACEMENT['warmup_seconds']), measured=(start + PLACEMENT['warmup_seconds'], math.inf))
            if candidate is not None:
                facts = dict(kv.split('=', 1) for kv in run.fetch(f'results/{name}-candidate.txt', name).decode().split() if kv.startswith(('start=', 'end=')))
                windows.update(candidate=(float(facts['start']), float(facts['end'])), after_candidate=(float(facts['end']), math.inf))
            samples = run.fetch(f'results/{name}-samples.txt.gz', name)
            (out/f'{name}-samples.txt.gz').write_bytes(samples)
            report.setdefault('resources', {})[name] = resources(gzip.decompress(samples).decode(), windows)
            summaries, rows = [], []
            for shard in shards:  # the shard's own output first, so a shard that never started still names why
                for stream in ('stdout', 'stderr'):
                    (out/f'{shard}-{stream}.txt').write_bytes(run.fetch(f'results/{shard}-{stream}.txt', name))
                raw = run.fetch(f'results/{shard}-load-result.json', name)
                summaries.append(json.loads(raw) if raw else None)
                (out/f'{shard}-load-result.json').write_bytes(raw)
                compressed = run.fetch(f'results/{shard}-responses.jsonl.gz', name)
                (out/f'{shard}-responses.jsonl.gz').write_bytes(compressed)
                rows += [json.loads(line) for line in gzip.decompress(compressed).splitlines() if line]
                (out/f'{shard}-generator-host-config.json').write_bytes(run.fetch(f'results/{shard}-host-config.json', name))
            report['stages'][name] = summary = merge(summaries, rows, PLACEMENT['warmup_seconds'] * 1000)
            log(name, run_id, run.started, None if summary.get('status') == 'passed' else 'offered_work_failed', status=summary.get('status'))
            return summary

        stage = 'readiness'
        load('readiness', PLACEMENT['readiness_seconds'])
        stage = 'baseline'
        load('baseline', baseline)
        for stage, exhausted in (('healthy', False), ('exhausted', True)):
            load(stage, PLACEMENT['loaded_seconds'], candidate_script(run, stage, exhausted, fixture_policy['engine_image']))
            line = run.fetch(f'results/{stage}-candidate.txt', stage).decode()
            report['candidate'][stage] = candidate_facts(run, stage, exhausted, PLACEMENT['loaded_seconds'], line)
            for name in [f'{stage}-first.json', f'{stage}-first.log', f'{stage}-disk.txt', f'{stage}-host-config.json'] + \
                    (['exhausted-retry.json', 'exhausted-retry.log', 'exhausted-exits.txt'] if exhausted else []):
                (out/f'candidate-{name}').write_bytes(run.fetch(f'proof/{name}', stage))
        stage = 'recovery'
        load('recovery', policy['recovery_seconds'])
        stage = 'active_data_after'
        report['after'] = after = active_data(run, stage, host)
        report['passed'], report['assertions'] = evaluate(policy, report['stages'], report['candidate'], before, after)
    except Exception as error:  # the kind is recorded, never a message that could carry an address
        report['errors'].append(dict(stage=stage, error_kind=type(error).__name__, detail=str(error)[:120] if isinstance(error, (RuntimeError, AssertionError, KeyError)) else None))
        report['passed'] = False
    finally:
        try:
            run.sh(f"docker ps -aq --filter label={LABEL}={run_id} | xargs -r docker rm -f >/dev/null; rm -rf {run.dir}", 'cleanup', timeout=300)
            report['cleanup'] = 'removed'
        except Exception as error:
            report['cleanup'] = type(error).__name__
        report['elapsed_seconds'] = round(time.monotonic() - run.started, 1)
        (out/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    log('finished', run_id, run.started, None if report['passed'] else 'assertion_failed', passed=report['passed'])
    print(out.relative_to(ROOT))
    return 0 if report['passed'] else (1 if report['errors'] else 2)


if __name__ == '__main__':
    sys.exit(main())
