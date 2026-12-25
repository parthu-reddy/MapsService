#!/usr/bin/env python3
"""Build national address/POI search (Nominatim) on the staging VM (deploy Phase 12, H12a).

    python3 scripts/deploy/national_search.py send     # ship the admitted OSM extract (resumable), verify its SHA-256 on the VM
    python3 scripts/deploy/national_search.py start    # start or resume the owned build container (background)
    python3 scripts/deploy/national_search.py status   # stage log, free space, memory, container state (receipt)
    python3 scripts/deploy/national_search.py stop     # stop the build cleanly (PostgreSQL shut down; resumable)
    python3 scripts/deploy/national_search.py seal     # after a finished build: write the manifest the release service pins
    python3 scripts/deploy/national_search.py corpus   # sample the national check's address/POI corpus and record engine answers

`seal` writes config/deploy/national-search.manifest.json (committed; stack.py configure pins its SHA-256) and the same
bytes to /opt/maps/data/search/manifest.json, which deploy/nominatim-serve.sh compares with the database's own marker.

config/deploy/national-search.json pins the source, the engine image and the limits. The user decided on 3 Dec 2026
to build on the VM (docs/development/INPUT-DECISIONS.md). The build runs scripts/deploy/national_search_build.sh in
the pinned image as `maps-search-build`: 2 CPU, 4 GiB, no network, scratch in /opt/maps/data/search/build, outside
the managed runtime trees. It never touches the live stack's containers. The job's watchdog stops it before the data
volume falls below the 8 GiB reserve; `start` also refuses to begin below it.

Data travels over a plain ssh `cat` (CP-094): remote.run executes its stdin as the script, so it never carries data.
Receipts go to evidence/deploy/oracle-staging/national-search/.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))

CONFIG = ROOT/'config/deploy/national-search.json'
JOB = ROOT/'scripts/deploy/national_search_build.sh'
RECEIPTS = ROOT/'evidence/deploy/oracle-staging/national-search'
DATA = '/opt/maps/data/search'
SOURCE = f'{DATA}/source/india.osm.pbf'
BUILD = f'{DATA}/build'
JOB_VM = f'{DATA}/job/build.sh'
MANIFEST_VM = f'{DATA}/manifest.json'
MANIFEST = ROOT/'config/deploy/national-search.manifest.json'
CONTAINER = 'maps-search-build'
LABEL = 'mapsservice.search.build'
CHUNK = 1 << 20


class Refused(Exception):
    pass


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def load_config(path=CONFIG):
    config = json.loads(Path(path).read_text())
    if config['source_sha256'] not in admitted_sources():
        raise Refused('the search source is not admitted for this host')
    return config


def admitted_sources():
    import stack_build
    return stack_build.H6_ADMITTED_SOURCES


def recipe_sha256(config):
    """Identity of what the build runs: the job script, the source, the engine image and the limits. The job writes it
    into the database marker; changing any of them after a build means the sealed build no longer matches."""
    digest = hashlib.sha256(JOB.read_bytes())
    digest.update(json.dumps({k: config[k] for k in ('source_sha256', 'engine_image', 'engine_version', 'build')}, sort_keys=True).encode())
    return digest.hexdigest()


def remote_run(target, script, stage, timeout=300):
    import remote
    return remote.run(target, script, 'national_search', stage, timeout=timeout, root=True)


def send_bytes(target, path, data):
    """Write a small root-owned 0644 file on the VM over a plain ssh `cat` (CP-094)."""
    import remote
    command = f"sudo -n sh -c 'install -d -m 0755 {os.path.dirname(path)} && cat > {path}.tmp && chmod 0644 {path}.tmp && mv {path}.tmp {path}'"
    if subprocess.run([*remote.ssh_argv(target), command], input=data, capture_output=True, timeout=300).returncode:
        raise Refused(f'could not write {path} on the VM')


def remote_source_state(target):
    """(sha256 of the finished source or '', bytes already in the partial file)."""
    out = remote_run(target, f"""set -e
install -d -m 0755 {os.path.dirname(SOURCE)}
if [ -f {SOURCE} ]; then echo "final $(sha256sum {SOURCE} | cut -d' ' -f1)"; else echo 'final -'; fi
if [ -f {SOURCE}.part ]; then echo "part $(stat -c %s {SOURCE}.part)"; else echo 'part 0'; fi
""", 'source_state', timeout=900)
    fields = dict(line.split(' ', 1) for line in out.splitlines() if ' ' in line)
    if 'final' not in fields or not fields.get('part', '').isdigit():
        raise Refused('could not read the source state on the VM')
    return ('' if fields['final'] == '-' else fields['final']), int(fields['part'])


def send(config, target=None):
    """Ship the source, resuming a partial upload from its current length (CP-079), then verify on the VM."""
    import remote
    target = target or remote.load_target()
    started = time.monotonic()
    local = ROOT/config['source_file']
    if local.stat().st_size != config['source_bytes']:
        raise Refused('the local source does not have the pinned size')
    final, offset = remote_source_state(target)
    if final == config['source_sha256']:
        return dict(operation='national_search_send', status='already_present', sent_bytes=0, elapsed_seconds=0.0)
    if offset > config['source_bytes']:
        remote_run(target, f'rm -f {SOURCE}.part', 'discard_partial')
        offset = 0
    sent = 0
    argv = [*remote.ssh_argv(target), f"sudo -n sh -c 'cat >> {SOURCE}.part'"]
    with subprocess.Popen(argv, stdin=subprocess.PIPE) as process, local.open('rb') as handle:
        handle.seek(offset)
        while chunk := handle.read(CHUNK):
            process.stdin.write(chunk)
            sent += len(chunk)
        process.stdin.close()
        if process.wait() != 0:
            raise Refused('the source stream to the VM failed; run send again to resume')
    out = remote_run(target, f"""set -e
test "$(sha256sum {SOURCE}.part | cut -d' ' -f1)" = {config['source_sha256']}
chmod 0644 {SOURCE}.part && mv {SOURCE}.part {SOURCE} && echo verified""", 'verify', timeout=900)
    if out.strip() != 'verified':
        raise Refused('the source on the VM does not match its pin')
    return dict(operation='national_search_send', status='sent', resumed_from_bytes=offset, sent_bytes=sent,
                elapsed_seconds=round(time.monotonic()-started, 1))


def start_script(config, run_id):
    b = config['build']
    recipe = recipe_sha256(config)
    job_args = ' '.join(str(v) for v in (b['reserve_bytes'], b['threads'], b['osm2pgsql_cache_mib'], b['shared_buffers_mib'],
                                         b['maintenance_work_mem_mib'], config['source_sha256'], recipe, run_id))
    floor = b['reserve_bytes'] + (2 << 30)
    return f"""set -e
test "$(sha256sum {SOURCE} | cut -d' ' -f1)" = {config['source_sha256']} || {{ echo source_mismatch; exit 3; }}
if [ "$(docker inspect -f '{{{{.State.Running}}}}' {CONTAINER} 2>/dev/null)" = true ]; then echo already_running; exit 4; fi
if docker inspect {CONTAINER} >/dev/null 2>&1; then
  test "$(docker inspect -f '{{{{index .Config.Labels "{LABEL}"}}}}' {CONTAINER})" != '' || {{ echo not_owned; exit 5; }}
  docker logs {CONTAINER} > {BUILD}/container.$(date +%s).log 2>&1 || true
  docker rm {CONTAINER} >/dev/null
fi
install -d -m 0755 {BUILD}
avail=$(df -B1 --output=avail {DATA} | tail -1 | tr -d ' ')
test "$avail" -gt {floor} || {{ echo "below_reserve $avail"; exit 6; }}
docker run -d --name {CONTAINER} --label {LABEL}={run_id} --network none --cpus {b['cpus']} --cpu-shares 128 \\
  --memory {b['memory_bytes']} --memory-swap {b['memory_bytes']} --shm-size {b['shm_bytes']} --pids-limit 4096 \\
  --log-driver local --log-opt max-size=20m --log-opt max-file=2 --stop-timeout 300 \\
  -v {SOURCE}:/input/source.osm.pbf:ro -v {JOB_VM}:/job/build.sh:ro -v {BUILD}:/output \\
  --entrypoint bash {config['engine_image']} /job/build.sh {job_args} >/dev/null
# memory.peak counts reclaimable page cache, so it reads the cap during an import; sample anonymous memory and cache
# from the host every 15 s into memory.tsv until the container's cgroup goes away.
cg=/sys/fs/cgroup/system.slice/docker-$(docker inspect -f '{{{{.Id}}}}' {CONTAINER}).scope
nohup sh -c "while [ -d $cg ]; do printf '%s\\t%s\\t%s\\n' \\$(date +%s) \\$(awk '/^anon /{{print \\$2}}' $cg/memory.stat) \\$(awk '/^file /{{print \\$2}}' $cg/memory.stat) >> {BUILD}/memory.tsv; sleep 15; done" >/dev/null 2>&1 &
echo "started $avail"
"""


def start(config, target=None):
    import remote
    target = target or remote.load_target()
    run_id = os.urandom(8).hex()
    send_bytes(target, JOB_VM, JOB.read_bytes())
    try:
        out = remote_run(target, start_script(config, run_id), 'start', timeout=300)
    except remote.RemoteError as error:
        raise Refused(f'the build did not start ({error.kind}); run status to see why')
    return dict(operation='national_search_start', run_id=run_id, recipe_sha256=recipe_sha256(config), result=out.strip())


STATUS = f"""avail=$(df -B1 --output=avail {DATA} | tail -1 | tr -d ' ')
state=$(docker inspect -f '{{{{.State.Status}}}} {{{{.State.ExitCode}}}} {{{{.State.OOMKilled}}}} {{{{.State.StartedAt}}}} {{{{.State.FinishedAt}}}}' {CONTAINER} 2>/dev/null || echo 'absent - - - -')
python3 - "$avail" "$state" <<'PY'
import json, os, sys
build = '{BUILD}'
def tail(name, n):
    try:
        with open(os.path.join(build, name), errors='replace') as f:
            return f.read().splitlines()[-n:]
    except OSError:
        return []
status, code, oom, started, finished = sys.argv[2].split(' ')
stages = []
for line in tail('stages.jsonl', 400):
    try:
        stages.append(json.loads(line))
    except ValueError:
        pass
print(json.dumps(dict(avail_bytes=int(sys.argv[1]), container=dict(status=status, exit_code=code, oom_killed=oom, started_at=started,
      finished_at=finished), stages=stages, disk=tail('disk.tsv', 40), nominatim_log=tail('nominatim.log', 15),
      stop_reason=tail('stop-reason', 1), done=tail('done', 1))))
PY
"""


def status(target=None):
    import remote
    target = target or remote.load_target()
    return dict(operation='national_search_status', **json.loads(remote_run(target, STATUS, 'status', timeout=120)))


def stop(target=None):
    import remote
    target = target or remote.load_target()
    out = remote_run(target, f"""if [ "$(docker inspect -f '{{{{index .Config.Labels "{LABEL}"}}}}' {CONTAINER} 2>/dev/null)" = '' ]; then echo absent_or_not_owned; exit 0; fi
docker stop -t 300 {CONTAINER} >/dev/null && echo stopped""", 'stop', timeout=400)
    return dict(operation='national_search_stop', result=out.strip())


def manifest_bytes(config, done):
    """The sealed build description (internal/nationalrelease SearchManifest), from the job's final counts."""
    counts = json.loads(done)
    if counts.get('pending_rows') != 0 or counts.get('placex_rows', 0) < 1 or counts.get('search_name_rows', 0) < 1:
        raise Refused('the build is not complete: rows are still pending or the index is empty')
    manifest = dict(version=1, source_sha256=config['source_sha256'], recipe_sha256=recipe_sha256(config),
                    engine_version=config['engine_version'], placex_rows=counts['placex_rows'],
                    search_name_rows=counts['search_name_rows'], database_bytes=counts['database_bytes'])
    return (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()


def seal(config, target=None):
    import remote
    target = target or remote.load_target()
    out = remote_run(target, f"""set -e
test -s {BUILD}/done
test "$(docker inspect -f '{{{{.State.Running}}}}' {CONTAINER} 2>/dev/null)" != true
python3 -c 'import json,sys; print(json.dumps(dict(done=open(sys.argv[1]).read())))' {BUILD}/done
""", 'seal', timeout=120)
    state = json.loads(out)
    data = manifest_bytes(config, state['done'])
    send_bytes(target, MANIFEST_VM, data)
    MANIFEST.write_bytes(data)
    return dict(operation='national_search_seal', manifest_sha256=hashlib.sha256(data).hexdigest(), manifest=json.loads(data))


PROBE = 'maps-search-probe'
PROBE_LABEL = 'mapsservice.search.probe'
SERVE_VM = f'{DATA}/job/nominatim-serve.sh'
PROBE_JOB_VM = f'{DATA}/job/probe.sh'
PROBE_OUT_VM = f'{DATA}/job/probe.out'
PROBE_LIMIT_S = 1800
SERVE = ROOT/'deploy/nominatim-serve.sh'
CORPUS = ROOT/'config/deploy/national-search-corpus.json'
ANSWERS = ROOT/'internal/nationalrelease/testdata/nominatim/answers.json'
SEED = 'maps-national-search-20261204'
# Centres and categories for the POI corpus: the browser's category list, in four cities.
POI_CASES = (('amenity:hospital', 77.5946, 12.9716), ('amenity:cafe', 77.6101, 12.9759), ('amenity:pharmacy', 77.2167, 28.6315),
             ('amenity:school', 72.8777, 19.0760), ('shop:supermarket', 80.2707, 13.0827), ('leisure:park', 88.3639, 22.5726))
POI_RADIUS_M = 1000


def probe_script(config, sql, paths):
    """Start the engine on the sealed build in a temporary owned container (loopback only), wait for it, run the corpus
    SQL and the recorded requests, then remove it. The live stack must not be serving the same database."""
    import base64
    payload = base64.b64encode(json.dumps(dict(sql=sql, paths=paths)).encode()).decode()
    return f"""set -e
if docker ps -q --filter label=com.docker.compose.service=nominatim | grep -q .; then echo live_engine_running; exit 7; fi
docker rm -f {PROBE} >/dev/null 2>&1 || true
docker run -d --name {PROBE} --label {PROBE_LABEL}=1 --user 100:103 --read-only --cap-drop ALL --security-opt no-new-privileges:true \
  --memory 3g --cpus 2 --shm-size 256m --tmpfs /tmp:rw,nosuid,size=64m,uid=100,gid=103,mode=0700 -p 127.0.0.1:18080:8080 \
  -e NOMINATIM_DATABASE_DSN='pgsql:host=/tmp;dbname=nominatim;user=www-data' -e MAPS_SEARCH_RELEASE_WAIT=0 -v {BUILD}/db:/data/db \
  -v {MANIFEST_VM}:/search/manifest.json:ro -v {SERVE_VM}:/serve/nominatim-serve.sh:ro --entrypoint bash \
  {config['engine_image']} /serve/nominatim-serve.sh >/dev/null
trap 'docker stop -t 60 {PROBE} >/dev/null 2>&1; docker rm {PROBE} >/dev/null 2>&1' EXIT
started=$(date +%s)
until curl -sf 'http://127.0.0.1:18080/status?format=json' >/dev/null; do
  [ "$(docker inspect -f '{{{{.State.Running}}}}' {PROBE})" = true ] || {{ docker logs {PROBE} 2>&1 | tail -5; echo probe_exited; exit 8; }}
  [ $(($(date +%s) - started)) -lt 600 ] || {{ echo probe_timeout; exit 9; }}
  sleep 2
done
echo "ready_seconds=$(($(date +%s) - started))"
printf %s '{payload}' | base64 -d > /tmp/maps-search-probe.json
python3 - <<'PY'
import json, subprocess, time, urllib.request
job = json.load(open('/tmp/maps-search-probe.json'))
out = dict(sql=[], answers={{}}, timings_ms={{}})
for q in job['sql']:
    r = subprocess.run(['docker', 'exec', '{PROBE}', '/usr/lib/postgresql/16/bin/psql', '-h', '/tmp', '-d', 'nominatim', '-At', '-c', q],
                       capture_output=True, text=True, timeout=600)
    out['sql'].append(r.stdout if r.returncode == 0 else 'ERROR ' + r.stderr[-300:])
for key, path in job['paths'].items():
    t = time.monotonic()
    with urllib.request.urlopen('http://127.0.0.1:18080' + path, timeout=30) as res:
        out['answers'][key] = res.read().decode()
    out['timings_ms'][key] = round((time.monotonic() - t) * 1000)
peak = open('/sys/fs/cgroup/system.slice/docker-' + subprocess.run(['docker', 'inspect', '-f', '{{{{.Id}}}}', '{PROBE}'], capture_output=True, text=True).stdout.strip() + '.scope/memory.peak').read().strip()
out['memory_peak_bytes'] = int(peak)
print('PROBE ' + json.dumps(out))
PY
"""


def probe(config, sql, paths, target=None):
    import remote
    target = target or remote.load_target()
    send_bytes(target, SERVE_VM, SERVE.read_bytes())
    # The probe runs detached on the VM and is polled: a long probe over one ssh session lost its whole result when the
    # connection dropped (ssh exit 255 after 588 s) while the VM kept running it.
    send_bytes(target, PROBE_JOB_VM, probe_script(config, sql, paths).encode())
    remote_run(target, f"""set -e
if [ "$(docker inspect -f '{{{{.State.Running}}}}' {PROBE} 2>/dev/null)" = true ]; then echo probe_running; exit 4; fi
rm -f {PROBE_OUT_VM}
setsid nohup bash -c 'bash {PROBE_JOB_VM}; echo "PROBE_EXIT $?"' > {PROBE_OUT_VM} 2>&1 < /dev/null &
""", 'probe_start', timeout=60)
    started = time.monotonic()
    while True:
        time.sleep(10)
        tail = remote_run(target, f"tail -n 1 {PROBE_OUT_VM}", 'probe_poll', timeout=60).strip()
        if tail.startswith('PROBE_EXIT '):
            break
        if time.monotonic() - started > PROBE_LIMIT_S:
            raise Refused(f'the probe did not finish in {PROBE_LIMIT_S} s; see {PROBE_OUT_VM} on the VM')
    out = remote_run(target, f"cat {PROBE_OUT_VM}", 'probe_result', timeout=120)
    if tail != 'PROBE_EXIT 0':
        raise Refused(f"the probe failed ({tail}): " + ' | '.join(out.splitlines()[-6:-1]))
    ready = next((line.split('=', 1)[1] for line in out.splitlines() if line.startswith('ready_seconds=')), None)
    result = json.loads(next(line for line in out.splitlines() if line.startswith('PROBE '))[6:])
    result['ready_seconds'] = int(ready) if ready else None
    return result


def box_degrees(lat):
    """Half-width in degrees of a box holding every point within POI_RADIUS_M of a point at this latitude (with margin).
    A row's centroid lies inside its geometry's bounding box, so `geometry && box` keeps every row whose centroid is in
    range while letting the GiST index on geometry answer (a bare geography ST_DWithin scans all of placex: 76 s each)."""
    return round(POI_RADIUS_M / (111_320 * math.cos(math.radians(abs(lat)))) * 1.25, 6)


def sample_sql():
    addresses = f"""SELECT json_agg(t) FROM (SELECT osm_type, osm_id, housenumber, address->'street' AS street, address->'city' AS city,
 ST_X(centroid) AS lon, ST_Y(centroid) AS lat FROM placex WHERE osm_type='N' AND country_code='in' AND rank_address=30
 AND housenumber ~ '^[0-9]{{1,4}}$' AND address ? 'street' AND address ? 'city' AND linked_place_id IS NULL AND indexed_status=0
 ORDER BY md5(osm_id::text || '{SEED}') LIMIT 40) t"""
    pois = []
    for category, lon, lat in POI_CASES:
        cls, typ = category.split(':')
        pois.append(f"""SELECT json_agg(t) FROM (SELECT osm_type, osm_id, ST_Distance(centroid::geography, ST_SetSRID(ST_MakePoint({lon},{lat}),4326)::geography) AS d
 FROM placex WHERE class='{cls}' AND type='{typ}' AND linked_place_id IS NULL AND indexed_status=0
 AND geometry && ST_Expand(ST_SetSRID(ST_MakePoint({lon},{lat}),4326), {box_degrees(lat)})
 AND ST_DWithin(centroid::geography, ST_SetSRID(ST_MakePoint({lon},{lat}),4326)::geography, {POI_RADIUS_M}) ORDER BY d) t""")
    return [addresses, *pois]


TYPES = {'N': 'node', 'W': 'way', 'R': 'relation'}
TYPES_SHORT = {v: k for k, v in TYPES.items()}


def corpus(config, target=None):
    """Sample the check corpus from the engine's own rows (seeded), keep the address rows the engine answers by its own
    /search (so the corpus tests the public chain, not Nominatim's ranking), and record raw answers for the Go fakes."""
    sql = sample_sql()
    first = probe(config, sql, {}, target)
    rows = json.loads(first['sql'][0] or 'null') or []
    paths = {}
    for row in rows:
        q = f"{row['housenumber']} {row['street']}, {row['city']}"
        paths['address:' + str(row['osm_id'])] = '/search?' + urllib.parse.urlencode(dict(q=q, format='jsonv2', limit='10', countrycodes='in', addressdetails='1', **{'accept-language': 'en'}))
    for category, lon, lat in POI_CASES:
        cls, typ = category.split(':')
        paths['poi:' + category] = '/search?' + urllib.parse.urlencode(dict(q=f'[{cls}={typ}] {lat:.7f},{lon:.7f}', format='jsonv2', limit='50', countrycodes='in', addressdetails='1', **{'accept-language': 'en'}))
    fixed = {'/search?MG Road, Bengaluru': dict(q='MG Road, Bengaluru', format='jsonv2', addressdetails='1', countrycodes='in', limit='5', **{'accept-language': 'en'}),
             '/status': dict(format='json'),
             '/reverse?77.5946000,12.9716000': dict(lat='12.9716000', lon='77.5946000', format='jsonv2', addressdetails='1', zoom='18', **{'accept-language': 'en'}),
             '/reverse?93.0000000,8.0000000': dict(lat='8.0000000', lon='93.0000000', format='jsonv2', addressdetails='1', zoom='18', **{'accept-language': 'en'}),
             '/search?[amenity=cafe] 12.9716000,77.5946000': dict(q='[amenity=cafe] 12.9716000,77.5946000', format='jsonv2', addressdetails='1', countrycodes='in', limit='50', **{'accept-language': 'en'})}
    for key, query in fixed.items():
        paths['fixed:' + key] = key.split('?')[0] + '?' + urllib.parse.urlencode(query)
    second = probe(config, [], paths, target)
    answers = second['answers']
    addresses, rejected = [], 0
    for row in rows:
        found = json.loads(answers['address:' + str(row['osm_id'])])
        if any(r.get('osm_type') == 'node' and r.get('osm_id') == row['osm_id'] for r in found):
            addresses.append(dict(query=f"{row['housenumber']} {row['street']}, {row['city']}", id=f"osm:node:{row['osm_id']}", lon=row['lon'], lat=row['lat']))
        else:
            rejected += 1
    addresses = addresses[:20]
    pois = []
    for (category, lon, lat), raw in zip(POI_CASES, first['sql'][1:]):
        within = json.loads(raw or 'null') or []
        if within:
            pois.append(dict(category=category, lon=lon, lat=lat, radius_m=POI_RADIUS_M, nearest=f"osm:{TYPES[within[0]['osm_type']]}:{within[0]['osm_id']}",
                             expected_ids=[f"osm:{TYPES[r['osm_type']]}:{r['osm_id']}" for r in within]))
    CORPUS.write_text(json.dumps(dict(seed=SEED, source='national_search.py corpus: seeded rows of the sealed build (placex)', addresses=addresses,
                                      pois=pois), indent=1) + '\n')
    recorded = {k.split(':', 1)[1]: json.loads(v) for k, v in answers.items() if k.startswith('fixed:')}
    # Detail lookups for the first MG Road answer and for an id the build does not hold.
    top = recorded['/search?MG Road, Bengaluru'][0]
    lookups = {f"/lookup?{TYPES_SHORT[top['osm_type']]}{top['osm_id']}": f"{TYPES_SHORT[top['osm_type']]}{top['osm_id']}", '/lookup?N1': 'N1'}
    third = probe(config, [], {k: '/lookup?' + urllib.parse.urlencode(dict(osm_ids=v, format='jsonv2', addressdetails='1', **{'accept-language': 'en'}))
                               for k, v in lookups.items()}, target)
    recorded.update({k: json.loads(v) for k, v in third['answers'].items()})
    first_address = addresses[0]['id'].split(':')[2] if addresses else None
    ANSWERS.parent.mkdir(parents=True, exist_ok=True)
    ANSWERS.write_text(json.dumps(recorded, indent=1, ensure_ascii=False) + '\n')
    return dict(operation='national_search_corpus', sampled_addresses=len(rows), engine_found=len(rows) - rejected, kept=len(addresses),
                poi_cases=len(pois), poi_expected=[len(p['expected_ids']) for p in pois], timings_ms=second['timings_ms'],
                probe_ready_seconds=[first['ready_seconds'], second['ready_seconds']], probe_memory_peak_bytes=[first['memory_peak_bytes'], second['memory_peak_bytes']],
                first_address=first_address)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('send', 'start', 'status', 'stop', 'seal', 'corpus'))
    args = parser.parse_args()
    started = time.monotonic()
    receipt = dict(command=args.command, started_at=stamp())
    try:
        config = load_config()
        receipt.update({'send': lambda: send(config), 'start': lambda: start(config), 'status': status, 'stop': stop, 'seal': lambda: seal(config), 'corpus': lambda: corpus(config)}[args.command]())
        code = 0
    except Refused as error:
        receipt.update(status='refused', reason=str(error))
        code = 2
    receipt['elapsed_seconds'] = round(time.monotonic()-started, 1)
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    path = RECEIPTS/f"{receipt['started_at']}-{args.command}.json"
    path.write_text(json.dumps(receipt, indent=2) + '\n')
    summary = {k: v for k, v in receipt.items() if k not in ('stages', 'disk', 'nominatim_log')}
    if 'stages' in receipt:
        summary['last_stages'] = receipt['stages'][-4:]
        summary['nominatim_log'] = receipt['nominatim_log'][-4:]
    print(json.dumps(summary, indent=1))
    print(f'receipt: {path.relative_to(ROOT)}')
    return code


if __name__ == '__main__':
    raise SystemExit(main())
