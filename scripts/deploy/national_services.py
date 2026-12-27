#!/usr/bin/env python3
"""Ship the retained all-India routing, postal and type-ahead builds to the staging VM (deploy Phase 12).

Nothing is rebuilt. config/deploy/national-services.json pins every input by SHA-256:

    python3 scripts/deploy/national_services.py prepare   # verify pins and admission, derive PIN adjacency, write shipment.json
    python3 scripts/deploy/national_services.py push      # send what the VM lacks (resumable per file), verify every hash
    python3 scripts/deploy/national_services.py check     # read-only: every shipped file on the VM matches its pin (exit 2 if not)

`prepare` refuses a source that is not admitted for this host (stack_build.H6_ADMITTED_SOURCES for OSM,
stack_build.POSTAL_ADMITTED_SOURCES for the PIN boundaries, stack_build.OVERTURE_ADMITTED_SOURCES for places), any file whose hash differs from its pin, and inputs built
from different sources. It writes .tools/deploy/oracle-staging/national-services/{shipment.json,adjacency.json}; file
hashes are cached by (size, mtime) so an unchanged 4.7 GB graph is not hashed again.

`push` lays the files out under /opt/maps/data/national (outside the managed runtime trees, like the basemap archive).
The VM has no rsync: push asks the VM which files are missing or differ (sha256sum -c), streams just those as one tar
over ssh, then verifies again. An interrupted push leaves partial files that fail the hash and are resent next time.
Files not in the shipment are deleted, because the routing graph refuses unlisted tiles. Receipts go to
evidence/deploy/oracle-staging/national/.
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'scripts/national'))
import stack_build  # noqa: E402
import valhalla_serving  # noqa: E402

CONFIG = ROOT/'config/deploy/national-services.json'
OUT = ROOT/'.tools/deploy/oracle-staging/national-services'
RECEIPTS = ROOT/'evidence/deploy/oracle-staging/national'
DATA = '/opt/maps/data/national'
MANIFEST = '/opt/maps/data/national.sha256'  # written only after every file in it was verified on the VM
WANTED = f'{MANIFEST}.wanted'  # what a push or check compares the files with
RESERVE_BYTES = 8 << 30  # the VM keeps this much free on the data root after a push
EARTH_RADIUS_M = 6371008.8
ADJACENCY_ALGORITHM = 'exact-shared-segment-v1'  # internal/nationalrelease AdjacencyAlgorithm


class Refused(Exception):
    pass


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def sha256_file(path, cache=None, chunk=1 << 24):
    stat = os.stat(path)
    key = str(path)
    if cache is not None and cache.get(key, [None, None])[:2] == [stat.st_size, stat.st_mtime_ns]:
        return cache[key][2]
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        while block := handle.read(chunk):
            digest.update(block)
    if cache is not None:
        cache[key] = [stat.st_size, stat.st_mtime_ns, digest.hexdigest()]
    return digest.hexdigest()


def load_config(path=CONFIG):
    return json.loads(Path(path).read_text())


def haversine(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 2*EARTH_RADIUS_M*math.asin(min(1.0, math.sqrt(h)))


def adjacency(source):
    """PIN contacts from the original polygons: two PINs whose rings share at least one identical segment are
    EDGE_NEIGHBOUR with the summed length of their shared segments; PINs that share only vertices are POINT_CONTACT."""
    raw = json.loads(Path(source).read_text())
    segment_owners, vertex_owners = {}, {}
    for feature in raw['features']:
        code, geometry = feature['properties']['Pincode'], feature['geometry']
        polygons = [geometry['coordinates']] if geometry['type'] == 'Polygon' else geometry['coordinates']
        for polygon in polygons:
            for ring in polygon:
                for i in range(len(ring) - 1):
                    a, b = (ring[i][0], ring[i][1]), (ring[i+1][0], ring[i+1][1])
                    vertex_owners.setdefault(a, set()).add(code)
                    if a == b:
                        continue
                    segment_owners.setdefault((min(a, b), max(a, b)), set()).add(code)
    shared = collections.defaultdict(float)
    for (a, b), owners in segment_owners.items():
        if len(owners) > 1:
            length = haversine(a, b)
            for x in owners:
                for y in owners:
                    if x < y:
                        shared[(x, y)] += length
    touching = set()
    for owners in vertex_owners.values():
        if len(owners) > 1:
            touching.update((x, y) for x in owners for y in owners if x < y)
    contacts = collections.defaultdict(list)
    for x, y in touching | set(shared):
        relation, border = ('EDGE_NEIGHBOUR', shared[(x, y)]) if (x, y) in shared else ('POINT_CONTACT', 0)
        if relation == 'EDGE_NEIGHBOUR' and border <= 0:
            raise Refused(f'{x}/{y}: shared segments with no length')
        contacts[x].append(dict(postal_code=y, relation=relation, shared_border_m=border))
        contacts[y].append(dict(postal_code=x, relation=relation, shared_border_m=border))
    return {code: sorted(rows, key=lambda row: row['postal_code']) for code, rows in sorted(contacts.items())}


def plan(config, cache):
    """(vm_path, local_path, sha256) for every shipped file, after checking admission, pins and cross-source agreement."""
    if config['osm_source_sha256'] not in stack_build.H6_ADMITTED_SOURCES:
        raise Refused('OSM source is not admitted for this host (stack_build.H6_ADMITTED_SOURCES)')
    postal, routing = config['postal'], config['routing']
    if postal['source_sha256'] not in stack_build.POSTAL_ADMITTED_SOURCES:
        raise Refused('postal source is not admitted for this host (stack_build.POSTAL_ADMITTED_SOURCES)')
    suggest = config['suggest']
    if suggest['overture_sha256'] not in stack_build.OVERTURE_ADMITTED_SOURCES:
        raise Refused('Overture source is not admitted for this host (stack_build.OVERTURE_ADMITTED_SOURCES)')
    files = []

    def pinned(local, vm, sha):
        local = ROOT/local
        actual = sha256_file(local, cache)
        if actual != sha:
            raise Refused(f'{local}: SHA-256 {actual} does not match its pin {sha}')
        files.append((vm, local, sha))

    graph = ROOT/routing['graph_directory']
    pinned(graph/'build.json', f'{DATA}/routing/graph/build.json', routing['build_sha256'])
    build = json.loads((graph/'build.json').read_text())
    if build['source_sha256'] != config['osm_source_sha256'] or build['graph_manifest_sha256'] != routing['graph_manifest_sha256']:
        raise Refused('routing build names another source or graph manifest')
    pinned(graph/'valhalla.json', f'{DATA}/routing/graph/valhalla.json', build['recipe_sha256'])
    for row in build['files']:
        pinned(graph/row['path'], f"{DATA}/routing/graph/{row['path']}", row['sha256'])
    pinned(routing['serving_file'], f'{DATA}/routing/valhalla-serving.json', routing['serving_sha256'])
    pinned(routing['access_file'], f'{DATA}/routing/access-index.bin', routing['access_sha256'])
    pinned(routing['qa_file'], f'{DATA}/routing/route-qa.json', routing['qa_sha256'])
    pinned(routing['corpus_file'], f'{DATA}/routing/corpus.json', routing['corpus_sha256'])
    pinned(postal['source_file'], f'{DATA}/postal/boundaries.geojson', postal['source_sha256'])
    pinned(postal['index_file'], f'{DATA}/postal/index.json', postal['index_sha256'])
    if json.loads((ROOT/postal['index_file']).read_text())['source_sha256'] != postal['source_sha256']:
        raise Refused('postal index was built from another source')
    index = ROOT/suggest['directory']
    pinned(index/'manifest.json', f'{DATA}/suggest/manifest.json', suggest['manifest_sha256'])
    built = json.loads((index/'manifest.json').read_text())
    if (built['source_sha256'], built['overture_sha256']) != (config['osm_source_sha256'], suggest['overture_sha256']):
        raise Refused('type-ahead index was built from another source')
    pinned(index/'suggest.idx', f'{DATA}/suggest/suggest.idx', built['index_sha256'])
    return files


def prepare(config_path=CONFIG, out=OUT):
    started = time.monotonic()
    config = load_config(config_path)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cache_path = out/'hash-cache.json'
    cache = json.loads(cache_path.read_text()) if cache_path.is_file() else {}
    try:
        files = plan(config, cache)
    finally:
        cache_path.write_text(json.dumps(cache) + '\n')
    postal = config['postal']
    adjacency_path = out/'adjacency.json'
    reuse = adjacency_path.is_file() and (lambda v: v.get('source_sha256') == postal['source_sha256'] and v.get('index_sha256') == postal['index_sha256']
                                          and v.get('algorithm') == ADJACENCY_ALGORITHM)(json.loads(adjacency_path.read_text()))
    if not reuse:
        table = dict(version=1, algorithm=ADJACENCY_ALGORITHM, source_sha256=postal['source_sha256'], index_sha256=postal['index_sha256'],
                     contacts=adjacency(ROOT/postal['source_file']))
        adjacency_path.write_text(json.dumps(table, separators=(',', ':'), sort_keys=True) + '\n')
    adjacency_sha = sha256_file(adjacency_path)
    files.append((f'{DATA}/postal/adjacency.json', adjacency_path, adjacency_sha))
    contacts = json.loads(adjacency_path.read_text())['contacts']
    shipment = dict(version=1, data=DATA, files={vm: sha for vm, _, sha in files}, sources={vm: str(local) for vm, local, _ in files},
                    bytes=sum(os.stat(local).st_size for _, local, _ in files), adjacency_sha256=adjacency_sha,
                    config_sha256=sha256_file(config_path))
    (out/'shipment.json').write_text(json.dumps(shipment, indent=1, sort_keys=True) + '\n')
    record = dict(operation='national_services_prepare', files=len(files), bytes=shipment['bytes'], adjacency_reused=reuse,
                  adjacency_sha256=adjacency_sha, pins_with_edges=sum(1 for rows in contacts.values() if any(r['relation'] == 'EDGE_NEIGHBOUR' for r in rows)),
                  max_contacts=max(len(rows) for rows in contacts.values()), shipment_sha256=sha256_file(out/'shipment.json'),
                  elapsed_seconds=round(time.monotonic()-started, 1))
    return record


def manifest_text(shipment):
    return ''.join(f'{sha}  {vm}\n' for vm, sha in sorted(shipment['files'].items()))


def send(target, path, data):
    """Write bytes to a root-owned 0644 file on the VM. remote.run executes its stdin as the script, so data goes over a
    plain ssh `cat` instead."""
    import remote
    command = f"sudo -n sh -c 'install -d -m 0755 {os.path.dirname(path)} && cat > {path}.tmp && chmod 0644 {path}.tmp && mv {path}.tmp {path}'"
    if subprocess.run([*remote.ssh_argv(target), command], input=data, capture_output=True, timeout=300).returncode:
        raise Refused(f'could not write {path} on the VM')


def remove(target, paths, stage):
    """Delete exact paths under DATA. The list travels base64-encoded inside the script, never as script text."""
    import base64
    import remote
    if any(not p.startswith(DATA + '/') or '/../' in p for p in paths):
        raise Refused('refusing to delete outside the national data directory')
    listing = base64.b64encode('\0'.join(paths).encode()).decode()
    remote.run(target, f"printf %s '{listing}' | base64 -d | xargs -0 -r rm -f --", 'national_services_push', stage, root=True)


def remote_state(target, shipment):
    """vm paths that are missing or differ on the VM, and files under DATA that the shipment does not list."""
    import remote
    send(target, WANTED, manifest_text(shipment).encode())
    out = remote.run(target, f'sha256sum -c {WANTED} 2>/dev/null | grep -v ": OK$" || true; echo "--extra--"; find {DATA} -type f | sort',
                     'national_services_push', 'verify', timeout=1200, root=True)
    failed, _, listed = out.partition('--extra--\n')
    bad = sorted({line.rsplit(': ', 1)[0] for line in failed.splitlines() if line.strip()})
    extra = sorted(set(listed.split()) - set(shipment['files']))
    return bad, extra


def push(out=OUT):
    import remote
    started = time.monotonic()
    shipment = json.loads((Path(out)/'shipment.json').read_text())
    target = remote.load_target()
    bad, extra = remote_state(target, shipment)
    sent = 0
    if extra:
        remove(target, extra, 'remove_unlisted')
    if bad:
        need = sum(os.stat(shipment['sources'][vm]).st_size for vm in bad)
        # DATA may not exist before the first push; its parent holds the volume.
        free = remote.run(target, f'df -B1 --output=avail {os.path.dirname(DATA)} | tail -1', 'national_services_push', 'space', root=True).strip()
        if not free.isdigit():
            raise Refused('could not read free space on the VM data root')
        avail = int(free)
        if avail - need < RESERVE_BYTES:
            raise Refused(f'the VM data root has {avail} B free; sending {need} B would leave less than the {RESERVE_BYTES} B reserve')
        remove(target, bad, 'discard_partial')
        argv = [*remote.ssh_argv(target), f"sudo -n tar -x -f - -C / --no-same-owner --no-same-permissions"]
        with subprocess.Popen(argv, stdin=subprocess.PIPE) as process:
            with tarfile.open(fileobj=process.stdin, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                for vm in bad:
                    info = archive.gettarinfo(shipment['sources'][vm], arcname=vm.lstrip('/'))
                    info.uid = info.gid = 0
                    info.uname = info.gname = 'root'
                    info.mode = 0o644
                    with open(shipment['sources'][vm], 'rb') as handle:
                        archive.addfile(info, handle)
                    sent += info.size
            process.stdin.close()
            if process.wait() != 0:
                raise Refused('the tar stream to the VM failed; run push again to resume')
        remote.run(target, f'chmod -R a+rX {DATA}', 'national_services_push', 'permissions', root=True)
        # Only these again: the running release service refuses its graph from the moment a pinned file is replaced until a
        # deploy restarts it, and the other files were verified a moment ago.
        lines = ''.join(f"{shipment['files'][vm]}  {vm}\n" for vm in bad)
        # Each must be named as OK: a check that could not run says nothing.
        said = remote.run(target, f"sha256sum -c - 2>/dev/null <<'LIST' || true\n{lines}LIST", 'national_services_push', 'verify_sent',
                          timeout=1200, root=True).splitlines()
        differ = {f'{vm}: OK' for vm in bad} - set(said)
        if differ:
            raise Refused(f'{len(differ)} files still differ after the push; run push again')
    send(target, MANIFEST, manifest_text(shipment).encode())
    return dict(operation='national_services_push', files=len(shipment['files']), sent_bytes=sent, removed_unlisted=len(extra),
                elapsed_seconds=round(time.monotonic()-started, 1))


def restore_serving(earlier):
    """For a rollback of the release image: make the serving file and the type-ahead index that its configuration (this text)
    pinned the current ones again, here and in the shipment. The image accepts only the files of its own version. Refuses
    before it changes anything."""
    before, config = json.loads(earlier), load_config(CONFIG)
    then, now = before['routing'], config['routing']
    index, index_now = before['suggest'], config['suggest']
    if (then['serving_sha256'], index['manifest_sha256']) == (now['serving_sha256'], index_now['manifest_sha256']):
        return
    manifest = ROOT/index['directory']/'manifest.json'
    if not manifest.is_file() or sha256_file(manifest) != index['manifest_sha256']:
        raise Refused(f'the type-ahead index of the earlier release image is not at {manifest.parent}')
    if then['build_sha256'] != now['build_sha256']:
        raise Refused('the earlier release image was built for another routing graph')
    serving = ROOT/now['serving_file']
    if then['serving_sha256'] != now['serving_sha256']:
        copy = valhalla_serving.kept(then['serving_sha256'], serving)
        if not copy.is_file() or sha256_file(copy) != then['serving_sha256']:
            raise Refused(f'the serving file of the earlier release image is not at {copy}')
        valhalla_serving.keep(serving)
        serving.write_bytes(copy.read_bytes())
    text = CONFIG.read_text()
    for new, old in ((now['serving_sha256'], then['serving_sha256']), (index_now['manifest_sha256'], index['manifest_sha256']),
                     (index_now['directory'], index['directory'])):
        text = text.replace(new, old)
    CONFIG.write_text(text)
    prepare()


def deliver(target, out=OUT):
    """For a deploy, just before it restarts services: send the files only when the VM's verified list is not this shipment's."""
    import remote
    shipment = json.loads((Path(out)/'shipment.json').read_text())
    if remote.run(target, f'cat {MANIFEST} 2>/dev/null || true', 'national_services_push', 'listed', root=True) == manifest_text(shipment):
        return None
    return push(out)


def check(out=OUT):
    import remote
    shipment = json.loads((Path(out)/'shipment.json').read_text())
    bad, extra = remote_state(remote.load_target(), shipment)
    return dict(operation='national_services_check', files=len(shipment['files']), differ=bad[:20], differ_count=len(bad),
                unlisted=extra[:20], unlisted_count=len(extra), status='passed' if not bad and not extra else 'failed')


SEARCH_MANIFEST = ROOT/'config/deploy/national-search.manifest.json'
SEARCH_MANIFEST_VM = '/opt/maps/data/search/manifest.json'  # national_search.py MANIFEST_VM


def search_config(config, manifest=SEARCH_MANIFEST, engine='http://nominatim:8080'):
    """The sealed national Nominatim build (national_search.py seal) the release service pins, built from this set's OSM source."""
    if not Path(manifest).is_file():
        raise Refused('the national search build is not sealed (scripts/deploy/national_search.py seal)')
    raw = Path(manifest).read_bytes()
    if json.loads(raw)['source_sha256'] != config['osm_source_sha256']:
        raise Refused('the national search build names another OSM source')
    return dict(engine_url=engine, manifest=SEARCH_MANIFEST_VM, manifest_sha256=hashlib.sha256(raw).hexdigest())


REGIONAL_GO = ROOT/'internal/routinggraph/regional.go'
COMPOSE_PRODUCTION = ROOT/'deploy/compose.production.json'


def engine_replicas(regional=REGIONAL_GO, compose=COMPOSE_PRODUCTION):
    """Valhalla replicas the release service can use. Its country pool sends at most CountryEngineSlots operations to the
    engine at once (internal/routinggraph/regional.go) and each replica runs the worker threads its compose command names,
    so more than ceil(slots / threads) replicas only split the same requests and add cold tile caches (P14-T006
    20261221T003557Z against 20261221T010755Z). It is the count compose runs (deploy.replicas)."""
    import re
    slots = re.search(r'^const CountryEngineSlots = (\d+)$', Path(regional).read_text(), re.M)
    command = json.loads(Path(compose).read_text())['services']['valhalla']['command']
    if not slots or len(command) != 2 or not command[1].isdigit() or int(command[1]) < 1:
        raise ValueError('engine_concurrency_unreadable')
    return math.ceil(int(slots.group(1)) / int(command[1]))


def engine_replicas_declared(compose=COMPOSE_PRODUCTION):
    """The Valhalla replicas compose runs (deploy.replicas), or None when it names none."""
    return (json.loads(Path(compose).read_text())['services']['valhalla'].get('deploy') or {}).get('replicas')


def release_config(shipment, config, basemap_release, listen='0.0.0.0:8794', engine='http://valhalla:8002', search_manifest=SEARCH_MANIFEST):
    """The production-mode internal/releasestartup configuration for the shipped files (stack.py configure writes it)."""
    files, routing = shipment['files'], config['routing']
    graph = f'{DATA}/routing/graph'
    national = dict(
        routing=dict(directory=graph, build_sha256=files[f'{graph}/build.json'], serving_file=f'{DATA}/routing/valhalla-serving.json',
                     serving_sha256=files[f'{DATA}/routing/valhalla-serving.json'], access_file=f'{DATA}/routing/access-index.bin',
                     access_sha256=files[f'{DATA}/routing/access-index.bin'], corpus_file=f'{DATA}/routing/corpus.json',
                     corpus_sha256=files[f'{DATA}/routing/corpus.json'], qa_file=f'{DATA}/routing/route-qa.json',
                     qa_sha256=files[f'{DATA}/routing/route-qa.json'], engine_url=engine),
        postal=dict(geometry=dict(source=f'{DATA}/postal/boundaries.geojson', index=f'{DATA}/postal/index.json',
                                  index_sha256=files[f'{DATA}/postal/index.json']),
                    adjacency=f'{DATA}/postal/adjacency.json', adjacency_sha256=files[f'{DATA}/postal/adjacency.json']),
        search=search_config(config, search_manifest),
        suggest=dict(directory=f'{DATA}/suggest', manifest_sha256=files[f'{DATA}/suggest/manifest.json']), overture_notice=config['suggest']['notice'],
        basemap_release=basemap_release, assets_url='http://assets:8793', osm_notice=config['osm_notice'], postal_notice=config['postal']['notice'])
    if routing['build_sha256'] != national['routing']['build_sha256']:
        raise Refused('shipment and configuration disagree on the routing build')
    return dict(version=1, mode='production', listen=listen, national=national)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('prepare', 'push', 'check'))
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args()
    run = stamp()
    try:
        record = prepare(out=args.out) if args.command == 'prepare' else push(args.out) if args.command == 'push' else check(args.out)
        status = record.get('status', 'passed')
    except Refused as refusal:
        record, status = dict(operation=f'national_services_{args.command}', refused=str(refusal)), 'refused'
    record.update(run_id=run, status=status)
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    (RECEIPTS/f'{run}-services-{args.command}.json').write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    print(json.dumps(record, indent=2, sort_keys=True))
    return 0 if status == 'passed' else 1 if status == 'refused' else 2


if __name__ == '__main__':
    sys.exit(main())
