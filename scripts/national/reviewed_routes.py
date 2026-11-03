#!/usr/bin/env python3
"""Pinned independently reviewed India corpus intake and bounded native QA.

This does not admit sources or install a serving certificate. Missing independent
reviews fail closed. --engineering-only retains the legacy <=16-canary scope.
Native QA does not by itself prove first-party coverage or engine queue depth.
"""
from pathlib import Path
import argparse
from collections import Counter
import datetime as dt
import hashlib
import inspect
import json
import math
import os
import re
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/national'), str(ROOT / 'scripts/dev'), str(ROOT / 'tools')]
import verify_routing as legacy
from source_intake import admission_errors
from owned_process import install_cancellation, run

STRATA = {'metro', 'rural', 'mountain', 'coast', 'island', 'border'}
WORKLOADS = {'short', 'long', 'dense', 'unreachable'}
MAX_CASES = 400
MAX_DOCUMENT = 4 << 20


def require(value, code):
    legacy.require(value, code)


def commitment(cases):
    return hashlib.sha256(json.dumps(cases, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def artifact(root, reference):
    require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'}, 'INVALID_REFERENCE')
    name, expected = reference['path'], reference['sha256']
    require(isinstance(name, str) and not Path(name).is_absolute() and '..' not in Path(name).parts,
            'UNSAFE_REFERENCE')
    path = root / name
    require(path.resolve().is_relative_to(root.resolve()), 'UNSAFE_REFERENCE')
    legacy.regular(path.absolute())
    require(isinstance(expected, str) and legacy.DIGEST.fullmatch(expected)
            and legacy.sha(path) == expected, 'REFERENCE_CHANGED')
    return path


def utc(value):
    require(isinstance(value, str), 'INVALID_REVIEW_TIME')
    try:
        stamp = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        require(stamp.utcoffset() == dt.timedelta(0), 'INVALID_REVIEW_TIME')
        require(stamp <= dt.datetime.now(dt.timezone.utc), 'INVALID_REVIEW_TIME')
    except ValueError:
        raise legacy.Refusal('INVALID_REVIEW_TIME') from None


def validate_cases(cases):
    require(isinstance(cases, list) and 200 <= len(cases) <= MAX_CASES, 'REVIEWED_200_CASES_REQUIRED')
    ids, profiles, strata, workloads, identities = set(), set(), set(), set(), set()
    for case in cases:
        required = {'id', 'profile', 'locations', 'stratum', 'workload', 'expected_no_route',
                    'expected_way_ids', 'min_metres', 'max_metres', 'reference'}
        require(isinstance(case, dict) and set(case) == required, 'INVALID_REVIEWED_CASE')
        key = case['id']
        require(isinstance(key, str) and re.fullmatch(r'[a-z0-9_-]{1,64}', key) and key not in ids,
                'DUPLICATE_OR_INVALID_CASE')
        ids.add(key)
        require(case['profile'] in legacy.PROFILES and case['stratum'] in STRATA
                and case['workload'] in WORKLOADS, 'INVALID_REVIEWED_CASE')
        profiles.add(case['profile']); strata.add(case['stratum']); workloads.add(case['workload'])
        points = case['locations']
        require(isinstance(points, list) and len(points) == 2, 'INVALID_CASE_POINTS')
        for point in points:
            require(isinstance(point, dict) and set(point) == {'lon', 'lat'}, 'INVALID_CASE_POINTS')
            for name, bound in [('lon', 180), ('lat', 85)]:
                value = point[name]
                require(type(value) in (int, float) and math.isfinite(value) and abs(value) <= bound,
                        'INVALID_CASE_POINTS')
        require(points[0] != points[1], 'INVALID_CASE_POINTS')
        # An ID rename or repeated identical request is not another reviewed case.
        identity = (case['profile'], tuple((p['lon'], p['lat']) for p in points))
        require(identity not in identities, 'DUPLICATE_CASE_REQUEST'); identities.add(identity)
        require(type(case['expected_no_route']) is bool, 'INVALID_EXPECTATION')
        ways = case['expected_way_ids']
        require(isinstance(ways, list) and len(ways) <= 2048
                and all(isinstance(w, str) and re.fullmatch(r'[1-9][0-9]{0,18}', w) for w in ways)
                and all(a != b for a, b in zip(ways, ways[1:])), 'INVALID_EXPECTATION')
        lo, hi = case['min_metres'], case['max_metres']
        if case['expected_no_route']:
            require(not ways and lo is None and hi is None and case['workload'] == 'unreachable',
                    'INVALID_EXPECTATION')
        else:
            require(ways and type(lo) in (int, float) and type(hi) in (int, float)
                    and math.isfinite(lo) and math.isfinite(hi) and 0 < lo <= hi <= 5_000_000
                    and case['workload'] != 'unreachable', 'INVALID_EXPECTATION')
    require(profiles == legacy.PROFILES and strata == STRATA and workloads == WORKLOADS,
            'REVIEWED_STRATA_PROFILE_OR_WORKLOAD_MISSING')


def load_reviewed(root, path, expected, source, graph):
    data = legacy.document(path, MAX_DOCUMENT, expected)
    require(isinstance(data, dict) and set(data) == {'schema_version', 'scope', 'synthetic',
            'source_sha256', 'graph_manifest_sha256', 'source_manifest', 'review', 'budgets', 'cases'},
            'INVALID_REVIEWED_CORPUS')
    require(type(data['schema_version']) is int and data['schema_version'] == 1
            and data['scope'] == 'independently_reviewed_india_routes' and data['synthetic'] is False
            and data['source_sha256'] == source and data['graph_manifest_sha256'] == graph,
            'REVIEWED_SOURCE_OR_GRAPH_MISMATCH')
    validate_cases(data['cases'])
    references = [data['source_manifest'], data['review'], *[c['reference'] for c in data['cases']]]
    paths = {str(artifact(root, ref)): ref['sha256'] for ref in references}
    source_manifest = legacy.document(artifact(root, data['source_manifest']), 2 << 20)
    require(source_manifest.get('sha256') == source and source_manifest.get('country_iso') == 'IN',
            'SOURCE_MANIFEST_MISMATCH')
    require(not admission_errors(root, source_manifest), 'ACTUAL_SOURCE_ADMISSION_REQUIRED')
    source_refs = [
        {'path': source_manifest['original_object_uri'], 'sha256': source_manifest['sha256']},
        {'path': source_manifest['licence_original_object_uri'], 'sha256': source_manifest['licence_evidence_sha256']},
        *[source_manifest['reviews'][gate]['artifact'] for gate in
          ['authority_gate', 'permission_gate', 'technical_quality_gate']],
    ]
    paths.update({str(artifact(root, ref)): ref['sha256'] for ref in source_refs})
    review = legacy.document(artifact(root, data['review']), MAX_DOCUMENT)
    require(review.get('status') == 'approved_independent_expectations'
            and review.get('source_sha256') == source and review.get('graph_manifest_sha256') == graph
            and review.get('case_set_sha256') == commitment(data['cases'])
            and isinstance(review.get('reviewer'), str) and review['reviewer'].strip()
            and review.get('method') == 'independent_source_reference_review'
            and review.get('expectations_fixed_before_candidate_run') is True,
            'INDEPENDENT_REVIEW_REQUIRED')
    utc(review.get('reviewed_at_utc'))
    budget = data['budgets']
    require(isinstance(budget, dict) and set(budget) == {'max_case_ms', 'p95_route_ms', 'max_memory_bytes',
                                                     'max_run_seconds'}, 'ADOPTED_BUDGET_REQUIRED')
    require(all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in budget.values())
            and budget['max_case_ms'] <= 10_000 and budget['p95_route_ms'] <= budget['max_case_ms']
            and type(budget['max_memory_bytes']) is int and budget['max_memory_bytes'] <= 536870912
            and budget['max_run_seconds'] <= 180, 'INVALID_OR_UNBOUNDED_BUDGET')
    require(review.get('adopted_budgets') == budget, 'ADOPTED_BUDGET_REQUIRED')
    return data, paths


def load_source_references(root, path, expected, source):
    """Separate source-only engineering intake; never awards reviewed acceptance.

    Every shard still passes the unchanged legacy <=16-canary validation.
    Original source admission and full reviewed-corpus intake remain separate.
    """
    index = legacy.document(path, MAX_DOCUMENT, expected)
    require(index.get('schema_version') == 1
            and index.get('scope') == 'stratified_source_reference_engineering'
            and index.get('source_sha256') == source
            and index.get('source_admitted') is False
            and index.get('original_P09_T030_complete') is False,
            'INVALID_SOURCE_REFERENCE_INDEX')
    report_name = index.get('preparation_report')
    require(isinstance(report_name,str) and not Path(report_name).is_absolute()
            and '..' not in Path(report_name).parts, 'UNSAFE_REFERENCE')
    report_path = root/report_name
    legacy.regular(report_path.absolute())
    report = legacy.document(report_path, MAX_DOCUMENT)
    require(report.get('status') == 'passed_stratified_source_reference_preparation'
            and report.get('source_sha256') == source
            and report.get('source_admitted') is False
            and report.get('original_P09_T030_complete') is False,
            'SOURCE_PREPARATION_REQUIRED')
    require({'source-expectations.json','source-excerpts.json'} <= set(report['artifacts_sha256']),
            'SOURCE_EXPECTATIONS_REQUIRED')
    paths = {str(path):legacy.sha(path), str(report_path):legacy.sha(report_path)}
    for name,want in report['inputs_sha256'].items():
        resolved = artifact(root,dict(path=name,sha256=want)); paths[str(resolved)]=want
    for name,want in report['artifacts_sha256'].items():
        resolved = report_path.parent/name
        rel = str(resolved.relative_to(root))
        verified = artifact(root,dict(path=rel,sha256=want)); paths[str(verified)]=want
    shards = index.get('shards')
    require(isinstance(shards,list) and 1<=len(shards)<=25, 'SOURCE_SHARD_BUDGET')
    cases=[]
    for reference in shards:
        part = artifact(root,reference)
        value = legacy.corpus(part,reference['sha256'],source)
        paths[str(part)] = reference['sha256']; cases.extend(value['cases'])
    require(200<=len(cases)<=MAX_CASES and len({c['id'] for c in cases})==len(cases),
            'SOURCE_REFERENCE_CASE_INVENTORY')
    identities={(c['profile'],json.dumps(c['locations'],sort_keys=True)) for c in cases}
    require(len(identities)==len(cases),'DUPLICATE_CASE_REQUEST')
    expectations=legacy.document(report_path.parent/'source-expectations.json',MAX_DOCUMENT)
    require(expectations.get('status')=='source_expectations_fixed_before_native_run'
            and expectations.get('source_sha256')==source
            and expectations.get('source_admitted') is False
            and expectations.get('current_road_law_certified') is False
            and expectations.get('full_workload_coverage') is False
            and [row['case'] for row in expectations['cases']]==cases
            and {row['stratum'] for row in expectations['cases']}==STRATA,
            'SOURCE_EXPECTATIONS_REQUIRED')
    utc(expectations.get('reviewed_at_utc'))
    excerpts = legacy.document(report_path.parent/'source-excerpts.json', MAX_DOCUMENT)
    require(isinstance(excerpts, dict), 'SOURCE_EXPECTATIONS_REQUIRED')
    # These original segments were frozen before the native candidate run.
    # A matching road ID cannot prove that the candidate followed its interior.
    segments = {}
    for row in expectations['cases']:
        case = row['case']; ways = case['expected_way_ids']
        require(len(ways) == 1 and row.get('source_way_id') == ways[0]
                and ways[0] in excerpts, 'SOURCE_EXPECTATIONS_REQUIRED')
        excerpt = excerpts[ways[0]]
        require(isinstance(excerpt, dict) and excerpt.get('region') == row['stratum']
                and row.get('source_node_ids') == excerpt.get('node_ids')
                and isinstance(row.get('source_node_ids'), list)
                and len(row['source_node_ids']) == 2
                and all(isinstance(n, str) and re.fullmatch(r'[1-9][0-9]{0,18}', n)
                        for n in row['source_node_ids']), 'SOURCE_EXPECTATIONS_REQUIRED')
        segment = excerpt.get('segment'); fractions = row.get('segment_fractions')
        require(isinstance(fractions, list) and len(fractions) == 2
                and all(type(t) in (int, float) and math.isfinite(t) and 0 <= t <= 1
                        for t in fractions) and fractions[0] != fractions[1], 'SOURCE_EXPECTATIONS_REQUIRED')
        points = case['locations']
        try:
            source_alignment([[p['lon'], p['lat']] for p in points], segment, points)
        except RuntimeError:
            raise legacy.Refusal('SOURCE_EXPECTATIONS_REQUIRED') from None
        require(all(abs(segment[0][i]+t*(segment[1][i]-segment[0][i])-point[key]) <= 1e-10
                    for t,point in zip(fractions, points) for i,key in enumerate(['lon','lat']))
                and row.get('expected_source_direction') == ('forward' if fractions[1]>fractions[0] else 'reverse'),
                'SOURCE_EXPECTATIONS_REQUIRED')
        segments[case['id']] = segment
    return dict(schema_version=1,scope='stratified_source_reference_engineering',source_sha256=source,
                cases=cases,source_segments=segments,budgets={'max_case_ms':10000,'p95_route_ms':10000,
                    'max_memory_bytes':536870912,'max_run_seconds':60}),paths


def source_alignment(geometry, source_segment, requested):
    """Check a short directed source interval, including every interior vertex.

    The fixed 2m allowance covers polyline6/snap precision. This local tangent
    projection applies only to the retained short straight source references;
    it is not a long-route, surveyed-accuracy or admitted-coverage predicate.
    Distance to a segment is convex, so bounding each polyline vertex also
    bounds every connecting straight segment in this projection.
    """
    def valid(point):
        return (isinstance(point, list) and len(point) == 2
                and all(type(v) in (int, float) and math.isfinite(v) for v in point)
                and abs(point[0]) <= 180 and abs(point[1]) <= 85)
    if (not isinstance(geometry, list) or not 2 <= len(geometry) <= 20000
            or not all(valid(p) for p in geometry)
            or not isinstance(source_segment, list) or len(source_segment) != 2
            or not all(valid(p) for p in source_segment)
            or not isinstance(requested, list) or len(requested) != 2
            or not all(isinstance(p, dict) and set(p) == {'lon','lat'}
                       and valid([p['lon'],p['lat']]) for p in requested)):
        raise RuntimeError('SOURCE_PATH_INVALID')
    origin, end = source_segment
    scale_y = 6371008.8*math.pi/180
    scale_x = scale_y*math.cos(math.radians((origin[1]+end[1])/2))
    def xy(point):return ((point[0]-origin[0])*scale_x, (point[1]-origin[1])*scale_y)
    vx,vy = xy(end); length = math.hypot(vx,vy)
    if not 1 <= length <= 1500 or abs(end[0]-origin[0]) > 1:
        raise RuntimeError('SOURCE_PATH_INVALID')
    start, finish = [xy([p['lon'],p['lat']]) for p in requested]
    # Requested endpoints must themselves lie on the original source segment.
    for x,y in [start,finish]:
        along = (x*vx+y*vy)/length
        if abs(x*vy-y*vx)/length > .01 or not -.01 <= along <= length+.01:
            raise RuntimeError('SOURCE_PATH_INVALID')
    dx,dy = finish[0]-start[0],finish[1]-start[1]
    span = math.hypot(dx,dy)
    if span < 1:
        raise RuntimeError('SOURCE_PATH_INVALID')
    projected = [xy(p) for p in geometry]
    maximum = backtrack = frontier = 0.0
    for x,y in projected:
        along = ((x-start[0])*dx+(y-start[1])*dy)/span
        bounded = max(0.0,min(span,along))
        maximum = max(maximum,math.hypot(x-start[0]-bounded*dx/span,
                                       y-start[1]-bounded*dy/span))
        backtrack = max(backtrack,frontier-along);frontier=max(frontier,along)
    endpoint = max(math.dist(projected[0],start),math.dist(projected[-1],finish))
    if max(maximum,backtrack,endpoint) > 2:
        raise RuntimeError('SOURCE_PATH_MISMATCH')
    return dict(max_source_error_m=maximum,max_backtrack_m=backtrack,max_endpoint_error_m=endpoint)


def classify(status, body):
    """Unknown/malformed/server errors must never become disconnected no-route."""
    if status == 200 and isinstance(body, dict) and isinstance(body.get('trip'), dict):
        return 'route'
    if status == 400 and isinstance(body, dict) and type(body.get('error_code')) is int and body['error_code'] == 442:
        return 'no_route'
    return 'engine_error'


def percentiles(values):
    values = sorted(values)
    return {str(p): values[max(0, math.ceil(len(values) * p / 100) - 1)] if values else None
            for p in [50, 95, 99]}


def alignment_summary(rows):
    """Require actual bounded observations, not merely a successful child exit."""
    keys = {'max_source_error_m','max_backtrack_m','max_endpoint_error_m'}
    require(bool(rows), 'SOURCE_PATH_EVIDENCE_REQUIRED')
    for row in rows:
        metrics = row.get('source_alignment')
        require(isinstance(metrics, dict) and set(metrics) == keys
                and all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 2
                        for v in metrics.values()), 'SOURCE_PATH_EVIDENCE_REQUIRED')
    return dict(cases_checked=len(rows), **{k:max(r['source_alignment'][k] for r in rows) for k in sorted(keys)})


def cleanup_owned(name, call=run):
    owner = call(['docker','inspect','--format','{{index .Config.Labels "mapsservice.routing.qa"}}',name],
                 cwd=ROOT,timeout=10)
    if owner.returncode == 0:
        require(owner.stdout.strip() == name, 'OWNERSHIP_CHANGED')
        require(call(['docker','rm','--force',name],cwd=ROOT,timeout=10).returncode == 0,
                'OWNED_CLEANUP_FAILED')
    else:
        absent = call(['docker','ps','-a','--filter','name=^/'+name+'$','--format','{{.Names}}'],
                      cwd=ROOT,timeout=10)
        require(absent.returncode == 0 and not absent.stdout.strip(), 'OWNED_CLEANUP_UNVERIFIED')
    return 'removed_or_absent'


# Reuse the exact pinned legacy HTTP/polyline/distance helpers, not a second decoder.
# Fail closed if that well-defined embedded helper boundary changes.
require(legacy.NATIVE.count('engine=subprocess.Popen') == 1, 'NATIVE_HELPER_BOUNDARY_CHANGED')
NATIVE = (legacy.NATIVE.split('engine=subprocess.Popen', 1)[0] + '\n'
          + inspect.getsource(source_alignment) + '\n' + inspect.getsource(classify)) + '''
import os,urllib.error
RUN=os.environ['MAPS_QA_RUN_ID']
def response(body):
 request=urllib.request.Request('http://127.0.0.1:8002/route',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 try:
  with opener.open(request,timeout=10) as r:status=r.status;raw=r.read(2097153)
 except urllib.error.HTTPError as r:
  status=r.code;raw=r.read(2097153)
 if len(raw)>2097152:raise RuntimeError('RESPONSE_LIMIT')
 return status,json.loads(raw)
engine=subprocess.Popen(['valhalla_service','/output/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
started=time.monotonic();rows=[];failed=False
try:
 for attempt in range(100):
  try:fetch('status');break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('NATIVE_NOT_READY')
 data=json.load(open('/qa/corpus.json'));budget=data['budgets']
 for case in data['cases']:
  if time.monotonic()-started>budget['max_run_seconds']:raise RuntimeError('RUN_BUDGET_EXCEEDED')
  at=time.monotonic();row={'operation':'reviewed_route_case','stage':'route','run_id':RUN,'case_id':case['id'],'profile':case['profile'],'stratum':case.get('stratum'),'workload':case.get('workload'),'status':'failed','error_kind':'engine_error'}
  try:
   points=[dict(p,minimum_reachability=0) for p in case['locations']]
   status,body=response({'locations':points,'costing':case['profile'],'units':'kilometers','alternates':0})
   row['route_ms']=(time.monotonic()-at)*1000
   kind=classify(status,body)
   row['response_class']=kind
   if kind=='engine_error':raise RuntimeError('ENGINE_ERROR')
   if case.get('expected_no_route',False):
    if kind!='no_route':raise RuntimeError('EXPECTED_NO_ROUTE')
   else:
    if kind!='route':raise RuntimeError('UNEXPECTED_NO_ROUTE')
    trip=body['trip'];legs=trip['legs'];metres=trip['summary']['length']*1000
    if trip['units']!='kilometers' or len(legs)!=1 or not math.isfinite(metres) or not case['min_metres']<=metres<=case['max_metres']:raise RuntimeError('DISTANCE_OR_LEG_MISMATCH')
    geometry=shape(legs[0]['shape'])
    if 'source_segments' in data:
     row['source_alignment']=source_alignment(geometry,data['source_segments'][case['id']],case['locations'])
    endpoint_errors=[distance(actual,[point['lon'],point['lat']]) for actual,point in zip([geometry[0],geometry[-1]],case['locations'])]
    row['endpoint_errors_m']=endpoint_errors
    if any(error>50 for error in endpoint_errors):raise RuntimeError('ENDPOINT_MISMATCH')
    attributes=fetch('trace_attributes',{'encoded_polyline':legs[0]['shape'],'shape_match':'edge_walk','costing':case['profile'],'filters':{'action':'include','attributes':['edge.way_id']}})
    ways=[]
    for edge in attributes['edges']:
     way=str(edge['way_id'])
     if not ways or ways[-1]!=way:ways.append(way)
    if ways!=case['expected_way_ids']:raise RuntimeError('SOURCE_WAY_MISMATCH')
    row.update(metres=metres,source_way_ids=ways,vertices=len(geometry))
   if row['route_ms']>budget['max_case_ms']:raise RuntimeError('CASE_LATENCY_EXCEEDED')
   row.update(status='passed',error_kind='none',stage='complete')
  except Exception as error:
   allowed={'RESPONSE_LIMIT','INVALID_SHAPE','ENGINE_ERROR','EXPECTED_NO_ROUTE','UNEXPECTED_NO_ROUTE','DISTANCE_OR_LEG_MISMATCH','ENDPOINT_MISMATCH','SOURCE_WAY_MISMATCH','CASE_LATENCY_EXCEEDED','SOURCE_PATH_INVALID','SOURCE_PATH_MISMATCH'}
   cause=str(error) if isinstance(error,RuntimeError) and str(error) in allowed else 'NATIVE_RESPONSE_UNAVAILABLE'
   row['error_kind']=cause;failed=True
  row['elapsed_ms']=(time.monotonic()-at)*1000;rows.append(row);print(json.dumps(row),flush=True)
 print(json.dumps({'operation':'reviewed_route_summary','run_id':RUN,'status':'failed' if failed else 'passed_native_cases','cases_observed':len(rows),'memory_peak_bytes':int(open('/sys/fs/cgroup/memory.peak').read()),'client_queue_depth':0,'engine_queue_depth':None,'elapsed_seconds':time.monotonic()-started}),flush=True)
except Exception:
 print(json.dumps({'operation':'reviewed_route_summary','run_id':RUN,'status':'failed','error_kind':'NATIVE_RUN_INCOMPLETE','cases_observed':len(rows)}),flush=True)
finally:
 engine.terminate()
 try:engine.wait(timeout=2)
 except subprocess.TimeoutExpired:engine.kill();engine.wait(timeout=2)
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['build', 'policy', 'corpus', 'output']:
        ap.add_argument('--' + name, type=Path, required=True)
    for name in ['build', 'policy', 'corpus']:
        ap.add_argument('--' + name + '-sha256', required=True)
    ap.add_argument('--execute', action='store_true')
    ap.add_argument('--engineering-only', metavar='REASON')
    ap.add_argument('--source-reference-index', action='store_true',
                    help='Engineering-only: --corpus is a frozen source-reference shard index, never reviewed acceptance')
    args = ap.parse_args(); install_cancellation()
    out = args.output.absolute(); build = args.build.absolute(); corpus = args.corpus.absolute()
    require(out.parent.resolve() == out.parent and not out.exists() and not out.is_relative_to(build)
            and not build.is_relative_to(out), 'UNSAFE_EVIDENCE_OUTPUT')
    out.mkdir(); at = time.monotonic(); rid = secrets.token_hex(8); owned = False
    name = 'maps-routing-qa-' + rid
    report = {'status': 'failed', 'operation': 'reviewed_india_routing', 'stage': 'input_preflight',
              'run_id': rid, 'started_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'original_P09_T030_complete': False, 'production_ready': False, 'inputs_sha256': {}}
    try:
        # Refuse missing/relabelled corpus before any graph traversal or native start.
        require(corpus.is_file(), 'REVIEWED_CORPUS_MISSING')
        require(not args.source_reference_index or args.engineering_only,
                'SOURCE_REFERENCE_ENGINEERING_REASON_REQUIRED')
        if args.engineering_only:
            require(args.engineering_only.strip(), 'ENGINEERING_REASON_REQUIRED')
            policy = legacy.document(args.policy.absolute(), 65536, args.policy_sha256)
            if args.source_reference_index:
                data,references = load_source_references(ROOT,corpus,args.corpus_sha256,policy['source_sha256'])
            else:
                data = legacy.corpus(corpus, args.corpus_sha256, policy['source_sha256'])
                data = dict(data, budgets={'max_case_ms': 10000, 'p95_route_ms': 10000,
                                          'max_memory_bytes': 536870912, 'max_run_seconds': 60})
                references = {}
            report['engineering_only_reason'] = args.engineering_only
        else:
            build_doc = legacy.document(build / 'build.json', 32 << 20, args.build_sha256)
            data, references = load_reviewed(ROOT, corpus, args.corpus_sha256,
                                             build_doc['source_sha256'], build_doc['graph_manifest_sha256'])
        report['inputs_sha256'] = {str(p.relative_to(ROOT)): legacy.sha(p) for p in
            [Path(__file__).resolve(), ROOT/'scripts/national/verify_routing.py', ROOT/'scripts/dev/owned_process.py',
             ROOT/'tools/source_intake.py', ROOT/'tools/phase0_contracts.py', args.policy.absolute(), corpus, build/'build.json']}
        schema = ROOT/'contracts/schemas/source-manifest.schema.json'
        report['inputs_sha256'][str(schema.relative_to(ROOT))] = legacy.sha(schema)
        report['inputs_sha256'].update({str(Path(p).relative_to(ROOT)): digest for p,digest in references.items()})
        report['stage'] = 'graph_integrity'
        graph = legacy.verify_graph(build, args.build_sha256, args.policy.absolute(), args.policy_sha256)
        if not args.execute:
            report.update(status='passed_input_preflight', stage='complete', cases=len(data['cases']))
            return 0
        report['stage'] = 'native_cases'
        prepared = out/'prepared-corpus.json'; prepared.write_text(json.dumps(data, indent=2)+'\n')
        require(not any(',' in str(p) or '\n' in str(p) for p in [build, prepared]), 'UNSAFE_INPUT')
        environment = {k:v for k,v in os.environ.items() if k not in ('DOCKER_HOST','DOCKER_CONTEXT')}
        context = run(['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'],cwd=ROOT,env=environment,timeout=10)
        require(context.returncode == 0 and context.stdout.strip().startswith('unix://')
                and not os.environ.get('DOCKER_HOST') and not os.environ.get('DOCKER_CONTEXT'), 'LOCAL_DOCKER_REQUIRED')
        argv = ['docker','run','--name',name,'--label','mapsservice.routing.qa='+name,'--pull','never',
                '--platform','linux/arm64','--network','none','--read-only','--cap-drop','ALL',
                '--security-opt','no-new-privileges:true','--memory','536870912','--memory-swap','536870912',
                '--cpus','1','--pids-limit','128','--log-driver','none','--tmpfs','/tmp:rw,size=67108864',
                '--env','MAPS_QA_RUN_ID='+rid,'--mount',f'type=bind,src={build},dst=/output,readonly',
                '--mount',f'type=bind,src={prepared},dst=/qa/corpus.json,readonly',
                '--entrypoint','python3',legacy.IMAGE,'-c',NATIVE]
        report['native_argv'] = argv; owned = True
        try:
            native = run(argv,cwd=ROOT,env=environment,timeout=data['budgets']['max_run_seconds']+20,grace=5)
        except subprocess.TimeoutExpired as error:
            (out/'native.stdout').write_text(error.output or ''); (out/'native.stderr').write_text(error.stderr or '')
            raise
        (out/'native.stdout').write_text(native.stdout); (out/'native.stderr').write_text(native.stderr)
        require(native.returncode == 0, 'NATIVE_PROCESS_FAILED')
        events = [json.loads(line) for line in native.stdout.splitlines()]
        rows = [e for e in events if e.get('operation') == 'reviewed_route_case']
        summaries = [e for e in events if e.get('operation') == 'reviewed_route_summary']
        report.update(cases_observed=len(rows),
                      route_ms_percentiles=percentiles([r['route_ms'] for r in rows if 'route_ms' in r]),
                      all_case_elapsed_ms_percentiles=percentiles([r['elapsed_ms'] for r in rows]),
                      response_class_counts=dict(Counter(r.get('response_class', 'unavailable') for r in rows)),
                      native_summaries=summaries,
                      cases_without_route_timing=[r['case_id'] for r in rows if 'route_ms' not in r])
        require(len(summaries) == 1 and summaries[0]['status'] == 'passed_native_cases'
                and [r['case_id'] for r in rows] == [c['id'] for c in data['cases']]
                and all(r['run_id'] == rid and r['status'] == 'passed' for r in rows), 'REVIEWED_CASE_FAILED')
        if 'source_segments' in data:
            report['source_alignment_summary'] = alignment_summary(rows)
        summary = summaries[0]; latency = percentiles([r['route_ms'] for r in rows])
        require(summary['memory_peak_bytes'] <= data['budgets']['max_memory_bytes']
                and latency['95'] <= data['budgets']['p95_route_ms'], 'ADOPTED_RESOURCE_BUDGET_EXCEEDED')
        report['stage'] = 'post_native_integrity'
        legacy.verify_graph(build, args.build_sha256, args.policy.absolute(), args.policy_sha256)
        require(legacy.sha(corpus) == args.corpus_sha256, 'INPUT_IDENTITY_CHANGED')
        require(all(legacy.sha(Path(p)) == digest for p,digest in references.items()), 'REFERENCE_CHANGED')
        report.update(status='passed_native_engineering', stage='complete', cases=len(rows),
                      route_ms_percentiles=latency, native_summary=summary,
                      graph_manifest_sha256=graph['graph_manifest_sha256'],
                      unresolved_original_assertions=['Actual independent corpus/source admission if engineering-only',
                          'First-party whole-path coverage and reviewed legality expectations, beyond native way IDs',
                          'Engine/server queue-depth observation; client serial queue is not server queue',
                          'Original adopted full workload/hardware/resource acceptance and deferred long-stage gates'])
    except BaseException as error:
        report['error_kind'] = str(error) if isinstance(error, legacy.Refusal) else 'REVIEWED_ROUTING_UNAVAILABLE'
    finally:
        if owned:
            try:
                report['owned_cleanup'] = cleanup_owned(name)
            except BaseException:
                report.update(status='failed',error_kind='OWNED_CLEANUP_FAILED',stage='owned_cleanup')
        report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        report['artifacts_sha256'] = {p.name:legacy.sha(p) for p in out.iterdir() if p.is_file() and p.name != 'report.json'}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({k:report[k] for k in ['status','operation','stage','run_id','error_kind','elapsed_seconds'] if k in report}))
    return 0 if report['status'].startswith('passed_') else 1


if __name__ == '__main__':
    started = time.monotonic()
    try:
        raise SystemExit(main())
    except legacy.Refusal as error:
        print(json.dumps({'status': 'failed', 'operation': 'reviewed_india_routing',
                          'stage': 'evidence_preflight', 'run_id': secrets.token_hex(8),
                          'error_kind': str(error), 'elapsed_seconds': time.monotonic()-started}))
        raise SystemExit(1)
