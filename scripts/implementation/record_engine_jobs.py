#!/usr/bin/env python3
"""Record native engine jobs and reviewed source continuations without promoting historical results."""
from pathlib import Path
import argparse
import copy
import datetime as dt
import difflib
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from audit_prerequisites import ObservedFiles
from review_maps_core import supported,audit_manifest
from fixture_diagnostics import stage_event

SCOPE=('Bounded inactive Valhalla jobs from verified regional PBF inputs: exact input/policy/executable pins, '
       'durable numbered events and native-output seals, actual native-child/cgroup kill, retained failed attempt '
       'and fresh-attempt rebuild, completed-build/retry reuse, policy/engine/corruption/no-clobber refusal, '
       'independently bounded 1735 m native route, actual 8 KiB tmpfs exhaustion and measured tiny-fixture resources. '
       'Recovery is at job boundaries, not Valhalla internal stages. Regional-size/native search/tile jobs, '
       'national/source/operator admission, cartography/publication, India/device/production/full original/whole-unit gates remain open.')
REGIONAL_SCOPE=('Four-item regional synthetic engine batch: independently encoded connected 224-by-224 grid, '
                'measured bounded native build, actual native-child/cgroup kill with retained attempt and fresh-attempt rebuild, '
                'exact fresh/resumed graph bytes and completed retry, native deadline/disk-quota refusal with strict immutable-policy retries, '
                'and independently bounded east/north/diagonal native routes. Partial internal Valhalla stages are rebuilt. '
                'This measures one synthetic workload, not actual regional/national capacity or source/India coverage. '
                'Native tile/search jobs, source/national/operator admission, cartography/publication, India/device/production/full original/whole-unit gates remain open.')
TILE_SCOPE=('Four-item inactive native Planetiler batch: hash-pinned fixed Java/profile/schema/classpath recipe from verified regional PBF input; actual Java/cgroup kill with immutable failed-attempt retention and fresh-attempt rebuild; sealed-output and completed retry, identity/corruption/deadline/quota refusals; every decoded tile and semantic fresh/recovered equality through existing independent basemap identity/Unicode/zoom/hole/seam oracles. Tiny synthetic only. Native output sealing does not establish source/cartographic/publication admission. Search jobs, measured larger tile builds, source/national/operator/India/device/production/full original/whole-unit gates remain open.')
COMBINED_SCOPE=('Combined user-requested search jobs and larger builds: durable pinned inactive Nominatim jobs with separately owned and jointly accounted PostgreSQL scratch, actual import/cgroup kill and fresh-attempt rebuild, immutable retries/failures, native source canaries and fresh-cluster sealed-dump restore; larger synthetic routing, tile and search builds under measured budgets. Tiny shared-runner regressions and one current shared CI/lifecycle/packaging selection are retained. Measurements establish only the declared synthetic workloads; actual regional/national capacity, source/cartographic/publication/India/operator/device/production/full original/whole-unit acceptance remain open.')
TILE_REVIEW={
 'docs/development/CLEANUP.md':'User-requested cleanup: document exact additional old generated-binary roots and narrow preview/pinned-tool classification; retain every ownership/hash/mount/open-file/metadata/rollback gate.',
 'scripts/maintenance/reclaim_builds.py':'Extend exact generated binary paths and share the inspected non-build process classifier without changing atomic clone, identity, open-file/mount or rollback checks.',
 'scripts/maintenance/cleanup.py':'Distinguish only exact P02 loopback previews and hash-pinned bundled tool runtimes from active build jobs; preserve all cache/image/volume/source protection.',
 'tests/maintenance/test_reclaim_builds.py':'Extend the existing path-refusal test with the newly observed generated binary roots and independent forbidden paths.',
 'tests/maintenance/test_cleanup.py':'Add distinct exact preview/runtime hash and unknown/project-job refusal assertions; existing deletion/ownership/privacy tests remain.',
 'scripts/implementation/probe_engine_jobs.py':'Extend the existing native job harness with a separate pinned Planetiler workload and retain every original Valhalla assertion.',
 'scripts/basemap/probe.py':'Extract the exact existing identity/geometry oracle into one shared function; retain all original density/invalid-polygon assertions and independent expectations.',
 'internal/enginejobs/store.go':'Add a strict typed tile policy and versioned checkpoints while preserving Valhalla policy fields and limits.',
 'internal/enginejobs/run.go':'Reuse immutable attempt/checkpoint/lock/quota/cancellation machinery for a fixed Planetiler backend; preserve exact Valhalla recipe and manifest bytes.',
 'internal/enginejobs/store_test.go':'Extend existing policy/checkpoint tests for tile identity; add a distinct fixed recipe/resources/source/output contract with independent expectations.',
 'cmd/maps-engine-build/main.go':'Add an explicit read-only tile engine resource root; keep correlated safe logs and existing worker defaults.',
 'scripts/implementation/record_engine_jobs.py':'Validate the separate complete tile selection and current Valhalla regression before reviewed canonical continuation.',
 'scripts/implementation/finalize_engine_jobs.py':'Audit tile-specific state and precisely reviewed existing application source changes; preserve all unchanged inputs and full final gates.',
 'docs/development/NATIVE-ENGINE-JOBS.md':'Document fixed Planetiler recipe, immutable pins, sealed-output scope, retry/resource behavior and measured engineering limits.'}
HISTORY=('Reviewed native-job source continuation preserves exact previous manifests and source artifact bytes. '
         'Historical commands/results/scopes remain unchanged and are not re-executed or promoted. '
         'All original work/scenario statuses, source/production gates, active releases and independent-plan scope remain.')
REVIEW={
 'Makefile':'Add a separate reusable engine-jobs-test target; preserve every existing command.',
 'PROGRESS.md':'Prepend the verified bounded native job checkpoint with measured tiny-only limits and next regional build work.',
 'phased-plan/README.md':'Index the bounded native job continuation without changing dependency/scenario scope.',
 'docs/development/COMMON-PITFALLS.md':'Retain observed quota-oracle, fixture teardown and process-lock synchronization failures and their corrections.',
 'docs/development/TELEMETRY.md':'Document finite native-job stages, run correlation and safe error classifications.',
 **{'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/'+n:'Record owning coverage/reuse/preflight, executed native/shared evidence and remaining acceptance.' for n in ['plan.md','checklist.md','validation.md','implementation.md']}}
REGIONAL_REVIEW={
 'scripts/implementation/probe_engine_jobs.py':'Extend the existing nine native inventories to a connected regional workload, native deadline/quota faults and independent routes; verify chained exact-current focused reuse.',
 'scripts/implementation/record_engine_jobs.py':'Add a strictly validated regional four-item inventory and separate state key while preserving the tiny recorder mode and historical closures.',
 'scripts/implementation/finalize_engine_jobs.py':'Check the regional batch state key and sources using the existing unchanged final integrity gates.',
 'docs/development/NATIVE-ENGINE-JOBS.md':'Document measured synthetic regional scope, the four-item reusable command, shared prerequisites and unchanged admission limits.'}
COMBINED_REVIEW={**TILE_REVIEW,**REGIONAL_REVIEW,
 'internal/enginejobs/run.go':'Add the typed Nominatim backend using the existing durable attempts, input pins, locks, process-group cancellation and completion controls; keep routing and tile semantics.',
 'internal/enginejobs/store.go':'Add strict separately typed Nominatim policy/checkpoint version without broadening existing engine limits.',
 'internal/enginejobs/tiles.go':'Require search snapshot and native QA artifacts in its separate output branch; preserve all tile/graph assertions.',
 'internal/enginejobs/store_test.go':'Extend policy/events for search and independently verify separate database aggregate quotas, resource pins and required output.',
 'cmd/maps-engine-build/main.go':'Add an explicit private native database root, retaining safe correlated worker diagnostics.',
 'scripts/implementation/engine_job_fixtures.py':'Parameterize the existing independent connected grid under explicit bounded sides; preserve default workload and independent route oracles.',
 'scripts/implementation/probe_engine_jobs.py':'Add bounded larger routing and tile selections, exact-current compiled reuse and prebuilt immutable bad-resource roots; preserve all existing native assertions.',
 'scripts/implementation/record_engine_jobs.py':'Validate all six tiny/larger component runs before composing the four-item batch; preserve original canonical outcomes and reviewed source closures.',
 'scripts/implementation/finalize_engine_jobs.py':'Verify the combined state, current sources, all canonical closures and original dependency/status/resource preservation with the full existing final gates.'}

def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','native','shared','preservation']:ap.add_argument('--'+n,type=Path,required=True)
 mode=ap.add_mutually_exclusive_group();mode.add_argument('--regional',action='store_true');mode.add_argument('--tiles',action='store_true');mode.add_argument('--combined',action='store_true')
 ap.add_argument('--valhalla',type=Path)
 ap.add_argument('--retained-failure',type=Path,action='append',default=[])
 ap.add_argument('--maintenance',type=Path,action='append',default=[])
 ap.add_argument('--apply',action='store_true');a=ap.parse_args()
 scope=COMBINED_SCOPE if a.combined else TILE_SCOPE if a.tiles else REGIONAL_SCOPE if a.regional else SCOPE;review={**REVIEW,**COMBINED_REVIEW} if a.combined else {**REVIEW,**TILE_REVIEW} if a.tiles else {**REVIEW,**REGIONAL_REVIEW} if a.regional else REVIEW
 key='native_search_scale_batch' if a.combined else 'native_tile_jobs' if a.tiles else 'native_engine_regional_batch' if a.regional else 'native_engine_jobs'
 base=a.baseline.resolve();before=json.loads((base/'baseline.json').read_text());rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/('evidence/P04/search-scale-recording' if a.combined else 'evidence/P04/tile-job-recording' if a.tiles else 'evidence/P04/engine-regional-recording' if a.regional else 'evidence/P04/engine-job-recording')/rid;out.mkdir(parents=True)
 files=ObservedFiles(ROOT);clock=time.monotonic();originals={};published={};inputs={};artifacts={};accepted={}
 report=dict(status='failed',errors=[],scope=scope,production_ready=False,command=[sys.executable,*sys.argv],inputs_sha256={},historical_maintenance_reports=[])
 (out/'recorder.py.snapshot').write_bytes(Path(__file__).read_bytes())
 def rel(p):return str(p.resolve().relative_to(ROOT))
 def artifact(p,want=None):
  n=rel(p);h=files.sha(n)
  if want is not None and h!=want:raise ValueError('artifact mismatch '+n)
  artifacts[n]=h
 def accept(p):
  p=p.resolve();n=rel(p)
  if n in accepted:return accepted[n]
  d=json.loads(p.read_text())
  if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')):raise ValueError('unpassed report '+n)
  accepted[n]=d;artifact(p)
  for name,h in d.get('inputs_sha256',{}).items():
   if files.sha(name)!=h or name in inputs and inputs[name]!=h:raise ValueError('current source drift '+name)
   inputs[name]=h
  for name,h in d.get('artifacts_sha256',{}).items():artifact(p.parent/name,h)
  for name in ['source_audit','approved_report']:
   if d.get(name) and d.get(name+'_sha256'):artifact(ROOT/d[name],d[name+'_sha256'])
  for child in d.get('reports',{}).values():accept(ROOT/child)
  if d.get('ci_evidence'):accept(ROOT/d['ci_evidence'])
  return d
 try:
  for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
   if files.sha(n)!=before['inputs_sha256'][n]:raise ValueError('original source changed')
  state=json.load(open(ROOT/'execution/STATE.json'));cp=json.load(open(ROOT/'execution/CHECKPOINT.json'));tracker=json.load(open(ROOT/'docs/implementation-plan/PLAN-TRACKER.json'))
  for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:
   if d!=json.loads((base/'sources'/(n+'.snapshot')).read_text()):raise ValueError('concurrent tracking change '+n)
  for n,h in before['proofs_sha256'].items():
   if files.sha(n)!=h:raise ValueError('concurrent canonical change '+n)
  for p in a.retained_failure:
   d=json.loads(p.read_text())
   if not d.get('errors') and d.get('passed') is not False and d.get('status')!='failed':raise ValueError('retained failure has no failed outcome')
   artifact(p)
   for name,h in d.get('artifacts_sha256',{}).items():artifact(p.parent/name,h)
  for p in a.maintenance:
   # These are historical operation receipts, not application prerequisites.
   # Audited inactive binaries must remain eligible for later cleanup.
   d=json.loads(p.read_text())
   if d.get('status')!='passed' or d.get('errors'):raise ValueError('unpassed maintenance receipt')
   artifact(p)
   for name,h in d.get('inputs_sha256',{}).items():
    if name.startswith(('scripts/maintenance/','tests/maintenance/')):
     if files.sha(name)!=h:raise ValueError('maintenance implementation drift '+name)
     inputs[name]=h
    elif not name.startswith('.tools/'):raise ValueError('unexpected historical maintenance input '+name)
   for name,h in d.get('artifacts_sha256',{}).items():artifact(p.parent/name,h)
   for name in ['source_audit','approved_report']:
    if d.get(name) and d.get(name+'_sha256'):artifact(ROOT/d[name],d[name+'_sha256'])
   report['historical_maintenance_reports'].append(rel(p))
  native=accept(a.native);shared=accept(a.shared);preservation=accept(a.preservation)
  if a.combined:
   if set(native['reports'])!={'tile_tiny','routing_tiny','routing_large','tile_large','search_tiny','search_large'} or len(native.get('batch_items_passed',[]))!=4:raise ValueError('incomplete combined batch')
   children={n:accepted[p] for n,p in native['reports'].items()}
   if len(children['tile_tiny']['cases_passed'])!=11 or len(children['routing_tiny']['cases_passed'])!=9:raise ValueError('incomplete current tiny regressions')
   if children['routing_large']['workload_oracle']['side']<300 or len(children['routing_large']['cases_passed'])!=11:raise ValueError('incomplete larger routing')
   if children['tile_large']['tile_oracle']['fresh']['independent_copies']!=16 or len(children['tile_large']['cases_passed'])!=11:raise ValueError('incomplete larger tiles')
   for n,places in [('search_tiny',2),('search_large',12100)]:
    if children[n]['places']!=places or len(children[n]['cases_passed'])!=9 or max(children[n]['memory_peak_bytes'].values())>2<<30:raise ValueError('incomplete search job lifecycle/resources')
  elif a.tiles:
   if native.get('workload')!='tiles' or len(native['cases_passed'])!=11 or len(native.get('batch_items_passed',[]))!=4:raise ValueError('incomplete tile batch')
   if native['native_faults']['deadline']['code']!='TIMEOUT' or native['native_faults']['disk-quota']['code']!='JOB_DISK_QUOTA' or max(native['memory_peak_bytes'].values())>1536<<20:raise ValueError('incomplete tile faults/resources')
   if native['tile_oracle']['fresh']['tiles']!=29 or native['tile_oracle']['resumed']['tiles']!=29:raise ValueError('incomplete tile oracle')
   if a.valhalla is None:raise ValueError('current shared-runner Valhalla regression required')
   valhalla=accept(a.valhalla)
   if valhalla['workload']!='tiny' or len(valhalla['cases_passed'])!=9 or valhalla['route_oracle']['metres']!=1735:raise ValueError('incomplete current Valhalla regression')
  elif a.regional:
   if native.get('workload')!='regional' or len(native['cases_passed'])!=11 or len(native.get('batch_items_passed',[]))!=4:raise ValueError('incomplete regional batch')
   oracle=native['workload_oracle']
   if oracle['nodes']!=50176 or oracle['ways']!=99904 or oracle['references']!=199808 or oracle['bytes']<=1<<20:raise ValueError('incomplete regional workload')
   routes=native['route_oracle']['routes']
   if {r['name'] for r in routes}!={'east','north','diagonal'} or len(routes)!=3 or any(not r['expected_min']<=r['metres']<=r['expected_max'] for r in routes):raise ValueError('incomplete regional routing oracle')
   if native['native_faults']['deadline']['code']!='TIMEOUT' or native['native_faults']['disk-quota']['code']!='JOB_DISK_QUOTA':raise ValueError('incomplete regional native faults')
   if max(native['memory_peak_bytes'].values())>768<<20:raise ValueError('regional memory cap exceeded')
  elif len(native['cases_passed'])!=9 or native['route_oracle']['metres']!=1735 or max(native['memory_peak_bytes'].values())>768<<20:raise ValueError('incomplete native inventory')
  if set(shared['reports'])!={'ci','lifecycle','packaging'}:raise ValueError('wrong shared selection')
  for n,count in [('lifecycle',8),('packaging',5)]:
   if len(accepted[shared['reports'][n]]['cases_passed'])!=count:raise ValueError('incomplete shared '+n)
  if not preservation['files'] or any(not r['preserved'] for r in preservation['files']):raise ValueError('source preservation refused')
  for p in [Path(__file__),ROOT/'scripts/implementation/finalize_engine_jobs.py',ROOT/'docs/development/NATIVE-ENGINE-JOBS.md']:
   inputs[rel(p)]=files.sha(rel(p))
  for n in review:inputs[n]=files.sha(n)
  for folder in ['phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/HumanResponsibility']:
   for p in (ROOT/folder).rglob('*'):
    if p.is_file():inputs[rel(p)]=files.sha(rel(p))
  artifact(base/'baseline.json')
  # Failed attempts remain artifacts with their original result and exact source
  # snapshots. They never enter the accepted-current-report inventory.
  for folder in (['search-scale-development','search-scale-recording-controls'] if a.combined else ['tile-job-runs','tile-job-development','tile-job-recording-controls'] if a.tiles else ['engine-regional-runs','engine-regional-development','engine-regional-recording-controls'] if a.regional else ['engine-job-runs','engine-job-development','engine-job-recording-controls']):
   for p in (ROOT/'evidence/P04'/folder).rglob('*'):
    if p.is_file() and a.native.resolve().parent not in p.parents:artifact(p)
  for p in (ROOT/'evidence/maintenance/cleanup-runs').glob('*/report.json'):
   if p.parent.name>=before['run_id']:
    artifact(p)
    d=json.loads(p.read_text())
    for n,h in d.get('artifacts_sha256',{}).items():artifact(p.parent/n,h)
  reviewed={}
  for n,old in before['inputs_sha256'].items():
   now=files.sha(n)
   if now==old:continue
   if n not in review:raise ValueError('unreviewed source delta '+n)
   snapshot=base/'sources'/(n+'.snapshot');artifact(snapshot,old)
   diff=out/'diffs'/(n+'.diff');diff.parent.mkdir(parents=True,exist_ok=True)
   diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' before',tofile=n+' after')));artifact(diff)
   reviewed[n]=dict(before=old,after=now,snapshot=rel(snapshot),diff=rel(diff),review=review[n])
  pending=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
  for group in ['work_packages','scenarios']:
   for wid,row in state[group].items():
    if not supported(row):continue
    path=ROOT/row['evidence_path'];old=json.loads(path.read_text());m=copy.deepcopy(old);delta={};moves=[]
    for n,h in old['inputs_sha256'].items():
     current=files.sha(n)
     if current==h:continue
     if n not in reviewed or reviewed[n]['before']!=h:raise ValueError('unreviewed proof delta '+n)
     delta[n]=reviewed[n];m['inputs_sha256'][n]=current
    # Detach parent artifacts from mutable canonical child paths before group
    # publication, preserving their exact old bytes (CP-006).
    for v in m['artifacts']:
     name=v['path'];want=v['sha256']
     if name in before['proofs_sha256']:
      snapshot=base/'proofs'/(name+'.snapshot')
      if files.sha(rel(snapshot))!=want:raise ValueError('historical child unavailable '+name)
      v['path']=rel(snapshot);moves.append(dict(previous=name,retained=v['path'],sha256=want))
     elif name in delta:
      if delta[name]['before']!=want:raise ValueError('historical source hash mismatch')
      v['path']=delta[name]['snapshot']
    owning=group=='work_packages' and wid in ['P04-W04','P04-W05']
    if not delta and not moves and not owning:continue
    previous=base/'proofs'/(row['evidence_path']+'.snapshot');artifact(previous,before['proofs_sha256'][row['evidence_path']])
    receipt=out/(wid+'.json');write(receipt,dict(scope=HISTORY,previous_manifest=rel(previous),previous_sha256=files.sha(rel(previous)),source_changes=delta,artifact_relocations=moves,historical_commands_reexecuted=False));artifact(receipt)
    m['finished_at_utc']=now;m['limitations'].append(HISTORY)
    m['inputs_sha256'][rel(Path(__file__))]=files.sha(rel(Path(__file__)))
    m['artifacts'] += [dict(path=rel(previous),sha256=files.sha(rel(previous))),dict(path=rel(receipt),sha256=files.sha(rel(receipt)))]
    m['artifacts'] += [dict(path=v['snapshot'],sha256=v['before']) for v in delta.values()]
    if owning:
     # The preceding scope is retained in the immutable previous manifest.
     m['scope']='Existing original bounded ingestion/job proof retained; current continuation: '+scope
     m['command']=[sys.executable,*sys.argv];m['limitations'].append(scope);m['inputs_sha256'].update(inputs)
     m['artifacts'] += [dict(path=n,sha256=h) for n,h in artifacts.items()]
    m['artifacts']=list({v['path']:v for v in m['artifacts']}.values())
    pending.append((wid,row,path,m))
  for i,(wid,_,_,m) in enumerate(pending,1):
   if errors:=audit_manifest(files,m):raise ValueError(wid+': '+str(errors))
   if i%25==0:stage_event(out,rid,'canonical_closures','progress',operation='engine_job_recording',proofs_checked=i)
  if errors:=files.stable_errors():raise ValueError('unstable input '+str(errors))
  if a.apply:
   for _,row,p,m in pending:
    originals[p]=p.read_bytes();write(p,m);published[p]=p.read_bytes()
    if 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
   ref=dict(status='verified',scope=scope,native=rel(a.native),shared=rel(a.shared),preservation=rel(a.preservation),recording=rel(out/'report.json'))
   state[key]=cp[key]=ref
   if a.maintenance:
    maintenance=dict(status='verified',scope='Historical user-requested cleanup receipts: exact generated-file contents/metadata and source/evidence/preview preservation verified at execution. Audited inactive binaries are not permanent application prerequisites.',reports=[rel(p) for p in a.maintenance])
    for target in [state,cp]:target.setdefault('maintenance_cleanup',{})['native_tile_batch']=maintenance
   for wid in ['P04-W04','P04-W05']:
    state['work_packages'][wid][key]=ref;state['work_packages'][wid]['last_validated_at_utc']=now
    w=next(w for w in tracker['work_packages'] if w['id']==wid);w[key]=ref;w['last_validated_at_utc']=now
   cp['next_safe_action']='Measure bounded regional-size Valhalla builds through the verified native-job worker, then inspect native tile/search job adapters. Tiny native recovery/output integrity/route proof is complete; regional/national capacity, source/operator admission, cartography/publication, India/device/production/full original/whole-unit acceptance remain open. Identity/private work and source follow-up stay deferred; no immediate upload required.'
   if a.regional:cp['next_safe_action']='Inspect the native tile and search build-job adapters and group the next four dependency-ready items before shared validation. The four-item synthetic regional Valhalla batch is verified; actual regional/national capacity, source/operator admission, cartography/publication, India/device/production/full original/whole-unit acceptance remain open. Identity/private work and source follow-up stay deferred; no new upload required.'
   if a.tiles:cp['next_safe_action']='Implement the next bounded search-index job batch using the existing separately owned Nominatim/PostgreSQL lifecycle. Native tile build/recovery/retry/decoded-output batch is verified on a tiny synthetic fixture; larger tile/search capacity, source/national/operator/cartography/publication/India/device/production/full original/whole-unit gates remain open. Identity/private work and source follow-up stay deferred; no upload required.'
   if a.combined:cp['next_safe_action']='Inspect dependency-ready public postal/canonical-feature product composition against exact current prerequisites. Combined durable search jobs and larger synthetic routing/tile/search workloads are verified within their measured budgets. Actual regional/national capacity, source/cartographic/publication/India/operator/device/production/full original/whole-unit acceptance remain open. Identity/private work and source follow-up stay deferred; no upload required.'
   for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:
    p=ROOT/n;originals[p]=p.read_bytes();write(p,d);published[p]=p.read_bytes()
  report.update(status='passed' if a.apply else 'prepared_without_writes',continued_proofs=len(pending),source_review=reviewed,current_reports=list(accepted),inputs_sha256=inputs)
 except (Exception,KeyboardInterrupt) as e:
  report['errors'].append(type(e).__name__+': '+str(e))
  for p in reversed(list(published)):
   if p.read_bytes()==published[p]:p.write_bytes(originals[p])
 report.update(elapsed_seconds=time.monotonic()-clock,artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
 write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=rel(out/'report.json'),continued_proofs=report.get('continued_proofs'),errors=report['errors']),indent=2));return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())
