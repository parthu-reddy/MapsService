#!/usr/bin/env python3
"""Read-only graph integrity and public-source route samples; never admit/serve.

This is contract/source engineering tooling. The Maps application and build
supervisor remain Go; no India import, graph rebuild or release switch occurs.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run, install_cancellation

IMAGE = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']  # the published, scanned pin
DIGEST = re.compile(r'^[a-f0-9]{64}$')
TILE = re.compile(r'^tiles/[012](?:/[0-9]{3}){2,3}\.gph$')
PROFILES = {'auto', 'truck', 'bicycle', 'pedestrian'}


class Refusal(Exception):
    pass


def require(value, code):
    if not value:
        raise Refusal(code)


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def regular(path):
    require(path.is_absolute() and path.resolve() == path and path.is_file()
            and not path.is_symlink(), 'UNSAFE_INPUT')


def document(path, limit, expected=None):
    regular(path)
    require(path.stat().st_size <= limit, 'METADATA_LIMIT')
    raw = path.read_bytes()
    require(len(raw) <= limit, 'METADATA_LIMIT')
    if expected is not None:
        require(DIGEST.fullmatch(expected) and hashlib.sha256(raw).hexdigest() == expected, 'INPUT_IDENTITY_CHANGED')

    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'INVALID_DOCUMENT')
            result[key] = value
        return result

    try:
        return json.loads(raw, object_pairs_hook=unique,
                          parse_constant=lambda _: (_ for _ in ()).throw(Refusal('INVALID_DOCUMENT')))
    except (ValueError, UnicodeError, RecursionError):
        raise Refusal('INVALID_DOCUMENT') from None


def corpus(path, expected, source):
    data = document(path, 65536, expected)
    require(set(data) == {'schema_version', 'scope', 'source_sha256', 'cases'}
            and data['schema_version'] == 1 and data['scope'] == 'public_source_samples'
            and data['source_sha256'] == source, 'INVALID_CORPUS')
    cases = data['cases']
    require(isinstance(cases, list) and 4 <= len(cases) <= 16, 'INVALID_CORPUS')
    ids, profiles = set(), set()
    for case in cases:
        require(isinstance(case, dict) and set(case) == {'id', 'profile', 'locations', 'min_metres', 'max_metres', 'expected_way_ids'}, 'INVALID_CORPUS')
        key = case['id']
        require(isinstance(key, str) and re.fullmatch(r'[a-z0-9_-]{1,48}', key) and key not in ids, 'INVALID_CORPUS')
        ids.add(key)
        require(isinstance(case['profile'], str) and case['profile'] in PROFILES, 'INVALID_CORPUS')
        profiles.add(case['profile'])
        points = case['locations']
        require(isinstance(points, list) and len(points) == 2, 'INVALID_CORPUS')
        for point in points:
            require(isinstance(point, dict) and set(point) == {'lon', 'lat'}, 'INVALID_CORPUS')
            for name, bound in [('lon', 180), ('lat', 85)]:
                value = point[name]
                require(type(value) in (float, int) and math.isfinite(value) and abs(value) <= bound, 'INVALID_CORPUS')
        require(points[0] != points[1], 'INVALID_CORPUS')
        lo, hi = case['min_metres'], case['max_metres']
        require(type(lo) in (int, float) and type(hi) in (int, float)
                and math.isfinite(lo) and math.isfinite(hi) and 0 < lo <= hi <= 1000000, 'INVALID_CORPUS')
        ways = case['expected_way_ids']
        require(isinstance(ways, list) and 1 <= len(ways) <= 256
                and all(isinstance(w, str) and re.fullmatch(r'[1-9][0-9]{0,18}', w) for w in ways)
                and all(a != b for a, b in zip(ways, ways[1:])), 'INVALID_CORPUS')
    require(profiles == PROFILES, 'INVALID_CORPUS')
    return data


def verify_graph(build, expected, policy, policy_sha):
    require(build.is_absolute() and build.resolve() == build and build.is_dir()
            and not build.is_symlink(), 'UNSAFE_INPUT')
    p = document(policy, 65536, policy_sha)
    require(p.get('version') == 'local-country-routing-v1' and p.get('engine_image') == IMAGE
            and p.get('local_development_only') is True, 'INVALID_POLICY')
    require(not (build / 'failure.json').exists(), 'FAILED_BUILD')
    result = document(build / 'build.json', 32 << 20, expected)
    require(isinstance(result, dict) and result.get('status') == 'native_graph_built_pending_route_qa'
            and result.get('activated') is False and result.get('production_admitted') is False
            and result.get('policy_sha256') == policy_sha
            and result.get('source_sha256') == p.get('source_sha256')
            and result.get('recipe_sha256') == p.get('recipe_sha256'), 'BUILD_IDENTITY_CHANGED')
    native = document(build / 'native-exit.json', 4096)
    require(native.get('run_id') == result.get('run_id') and native.get('exit_code') == 0
            and native.get('oom_killed') is False and native.get('running_before_cleanup') is False, 'NATIVE_BUILD_FAILED')
    document(build / 'valhalla.json', 65536, p['recipe_sha256'])
    files = result.get('files')
    require(isinstance(files, list) and 1 <= len(files) <= min(100000, p['max_files']), 'INVALID_GRAPH_MANIFEST')
    paths, total = [], 0
    for file in files:
        require(isinstance(file, dict) and set(file) == {'path', 'bytes', 'sha256'}, 'INVALID_GRAPH_MANIFEST')
        name, size, digest = file['path'], file['bytes'], file['sha256']
        require(isinstance(name, str) and TILE.fullmatch(name)
                and type(size) is int and 16 <= size <= 512 << 20
                and isinstance(digest, str) and DIGEST.fullmatch(digest), 'INVALID_GRAPH_MANIFEST')
        path = build / name
        regular(path)
        require(path.stat().st_size == size and sha(path) == digest, 'GRAPH_IDENTITY_CHANGED')
        total += size
        paths.append(name)
    require(paths == sorted(set(paths)) and total == result.get('graph_bytes')
            and total <= p['disk_bytes'], 'INVALID_GRAPH_MANIFEST')
    encoded = json.dumps(files, separators=(',', ':'), ensure_ascii=False).encode()
    require(hashlib.sha256(encoded).hexdigest() == result.get('graph_manifest_sha256'), 'INVALID_GRAPH_MANIFEST')
    tile_root = build / 'tiles'
    require(tile_root.is_dir() and tile_root.resolve() == tile_root, 'UNSAFE_INPUT')
    actual = []
    for directory, folders, names in os.walk(tile_root, followlinks=False):
        for name in folders:
            require(not (Path(directory) / name).is_symlink(), 'UNSAFE_INPUT')
        for name in names:
            path = Path(directory) / name
            regular(path)
            actual.append(str(path.relative_to(build)))
            require(len(actual) <= len(paths), 'GRAPH_INVENTORY_CHANGED')
    require(sorted(actual) == paths, 'GRAPH_INVENTORY_CHANGED')
    return result


# Native service and client share an isolated namespace. Only the fixed graph
# and public sample corpus are mounted, read-only; there are no published ports.
NATIVE = r'''
import json,math,subprocess,time,urllib.request
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):raise RuntimeError('REDIRECT_REFUSED')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
def fetch(path,data=None):
 request=urllib.request.Request('http://127.0.0.1:8002/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with opener.open(request,timeout=3) as response:
  raw=response.read(2097153)
  if len(raw)>2097152:raise RuntimeError('RESPONSE_LIMIT')
  return json.loads(raw)
def shape(encoded):
 out=[];i=0;lat=lon=0
 while i<len(encoded):
  delta=[]
  for axis in range(2):
   value=shift=0
   while True:
    if i>=len(encoded) or shift>35:raise RuntimeError('INVALID_SHAPE')
    byte=ord(encoded[i])-63;i+=1
    if byte<0 or byte>63:raise RuntimeError('INVALID_SHAPE')
    value|=(byte&31)<<shift;shift+=5
    if byte<32:break
   delta.append(~(value>>1) if value&1 else value>>1)
  lat+=delta[0];lon+=delta[1];out.append([lon/1e6,lat/1e6])
  if len(out)>20000:raise RuntimeError('SHAPE_LIMIT')
 if len(out)<2 or any(abs(x)>180 or abs(y)>85 for x,y in out):raise RuntimeError('INVALID_SHAPE')
 return out
def distance(a,b):
 lon1,lat1=map(math.radians,a);lon2,lat2=map(math.radians,b)
 s=math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
 return 12742008.8*math.asin(math.sqrt(min(1,s)))
engine=subprocess.Popen(['valhalla_service','/output/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for attempt in range(100):
  try:fetch('status');break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('NATIVE_NOT_READY')
 rows=[]
 for case in json.load(open('/qa/corpus.json'))['cases']:
  points=[dict(p,minimum_reachability=0) for p in case['locations']]
  body=fetch('route',{'locations':points,'costing':case['profile'],'units':'kilometers','alternates':0})
  trip=body['trip'];legs=trip['legs'];metres=trip['summary']['length']*1000
  if trip['units']!='kilometers' or len(legs)!=1 or not math.isfinite(metres) or not case['min_metres']<=metres<=case['max_metres']:raise RuntimeError('DISTANCE_OR_LEG_MISMATCH')
  geometry=shape(legs[0]['shape'])
  if any(distance(actual,[point['lon'],point['lat']])>50 for actual,point in zip([geometry[0],geometry[-1]],case['locations'])):raise RuntimeError('ENDPOINT_MISMATCH')
  attributes=fetch('trace_attributes',{'encoded_polyline':legs[0]['shape'],'shape_match':'edge_walk','costing':case['profile'],'filters':{'action':'include','attributes':['edge.way_id']}})
  ways=[]
  for edge in attributes['edges']:
   way=str(edge['way_id'])
   if not ways or ways[-1]!=way:ways.append(way)
  if ways!=case['expected_way_ids']:raise RuntimeError('SOURCE_WAY_MISMATCH')
  rows.append({'id':case['id'],'profile':case['profile'],'metres':metres,'source_way_ids':ways,'vertices':len(geometry)})
 print(json.dumps({'status':'passed','cases':rows,'memory_peak_bytes':int(open('/sys/fs/cgroup/memory.peak').read()),'production_admitted':False}))
except Exception as error:
 code=str(error) if isinstance(error,RuntimeError) else 'NATIVE_QA_UNAVAILABLE'
 print(json.dumps({'status':'failed','cause':code}));raise SystemExit(1)
finally:
 engine.terminate()
 try:engine.wait(timeout=2)
 except subprocess.TimeoutExpired:engine.kill();engine.wait(timeout=2)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['build', 'policy', 'corpus', 'evidence']:
        parser.add_argument('--' + name, required=True, type=Path)
    for name in ['build', 'policy', 'corpus']:
        parser.add_argument('--' + name + '-sha256', required=True)
    args = parser.parse_args()
    started, rid, stage = time.monotonic(), secrets.token_hex(8), 'input_integrity'
    out = args.evidence.absolute()
    require(out.parent.resolve() == out.parent and not out.exists(), 'UNSAFE_EVIDENCE_OUTPUT')
    build, policy, samples = args.build.absolute(), args.policy.absolute(), args.corpus.absolute()
    require(not out.is_relative_to(build) and not build.is_relative_to(out), 'UNSAFE_EVIDENCE_OUTPUT')
    out.mkdir()
    report = {'status': 'running', 'run_id': rid, 'operation': 'country_routing_readonly_qa', 'scope': 'Exact built bytes and sampled public-source routes only; no national coverage, legality or serving admission', 'production_admitted': False}
    name = 'maps-routing-qa-' + rid
    installed = False
    install_cancellation()
    try:
        receipt = verify_graph(build, args.build_sha256, policy, args.policy_sha256)
        corpus(samples, args.corpus_sha256, receipt['source_sha256'])
        report['inputs_sha256'] = {str(build / 'build.json'): args.build_sha256, str(policy): args.policy_sha256, str(samples): args.corpus_sha256, str(Path(__file__).resolve()): sha(Path(__file__).resolve())}
        stage = 'native_source_samples'
        argv = ['docker', 'run', '--name', name, '--label', 'mapsservice.routing.qa=' + name, '--pull', 'never', '--platform', 'linux/arm64', '--network', 'none', '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true', '--memory', '536870912', '--memory-swap', '536870912', '--cpus', '1', '--pids-limit', '128', '--log-driver', 'none', '--tmpfs', '/tmp:rw,size=67108864', '--mount', f'type=bind,src={build},dst=/output,readonly', '--mount', f'type=bind,src={samples},dst=/qa/corpus.json,readonly', '--entrypoint', 'python3', IMAGE, '-c', NATIVE]
        require(not any(',' in str(path) or '\n' in str(path) for path in [build, samples]), 'UNSAFE_INPUT')
        environment = {k: v for k, v in os.environ.items() if k not in ('DOCKER_CONTEXT', 'DOCKER_HOST')}
        context = run(['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'], cwd=ROOT, env=environment, timeout=10)
        require(context.returncode == 0 and context.stdout.strip().startswith('unix://') and not os.environ.get('DOCKER_HOST') and not os.environ.get('DOCKER_CONTEXT'), 'LOCAL_DOCKER_REQUIRED')
        installed = True
        report['native_argv'] = argv
        try:
            native = run(argv, cwd=ROOT, env=environment, timeout=180, grace=5)
        except subprocess.TimeoutExpired as error:
            (out / 'native.stdout').write_text(error.output or '')
            (out / 'native.stderr').write_text(error.stderr or '')
            raise
        (out / 'native.stdout').write_text(native.stdout)
        (out / 'native.stderr').write_text(native.stderr)
        report['native_exit_code'] = native.returncode
        report['native_argv'] = argv
        require(native.returncode == 0, 'NATIVE_SAMPLE_FAILED')
        proof = json.loads(native.stdout)
        require(proof.get('status') == 'passed', 'NATIVE_SAMPLE_FAILED')
        report['native_samples'] = proof['cases']
        report['memory_peak_bytes'] = proof['memory_peak_bytes']
        stage = 'post_native_integrity'
        verify_graph(build, args.build_sha256, policy, args.policy_sha256)
        corpus(samples, args.corpus_sha256, receipt['source_sha256'])
        report.update(status='passed', graph_files=len(receipt['files']), graph_bytes=receipt['graph_bytes'], graph_manifest_sha256=receipt['graph_manifest_sha256'])
    except BaseException as error:
        code = str(error) if isinstance(error, Refusal) else ('CANCELLED_OR_DEADLINE' if isinstance(error, (RuntimeError, subprocess.TimeoutExpired)) else 'QA_UNAVAILABLE')
        report.update(status='failed', stage=stage, cause=code)
    finally:
        if installed:
            try:
                owned = run(['docker', 'inspect', '--format', '{{index .Config.Labels "mapsservice.routing.qa"}}', name], cwd=ROOT, timeout=10)
                if owned.returncode == 0 and owned.stdout.strip() == name:
                    retired = run(['docker', 'rm', '--force', name], cwd=ROOT, timeout=10)
                    require(retired.returncode == 0, 'OWNED_CLEANUP_FAILED')
                elif owned.returncode == 0:
                    raise Refusal('OWNERSHIP_CHANGED')
            except BaseException:
                report.update(status='failed', cause='OWNED_CLEANUP_FAILED', stage='owned_cleanup')
        report.update(elapsed_seconds=time.monotonic() - started, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['status', 'operation', 'run_id', 'stage', 'cause', 'elapsed_seconds'] if k in report}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    at, correlation = time.monotonic(), secrets.token_hex(8)
    try:
        raise SystemExit(main())
    except Refusal as error:
        print(json.dumps({'status': 'failed', 'operation': 'country_routing_readonly_qa', 'run_id': correlation, 'elapsed_seconds': time.monotonic() - at, 'stage': 'evidence_preflight', 'cause': str(error)}))
        raise SystemExit(1)
