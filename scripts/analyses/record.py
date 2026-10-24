#!/usr/bin/env python3
"""Record scoped P12-W03 proof; preserve prior manifests and original scenarios."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ['baseline','native','oracles','regressions']:ap.add_argument('--'+name,type=Path,required=True)
 a=ap.parse_args();baseline=a.baseline.resolve();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P12/analysis-acceptance'/rid;run.mkdir(parents=True)
 inputs={};artifacts={};reports={}
 def accept(path):
  path=path.resolve();rel=str(path.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(path.read_text())
  if not success(d):raise ValueError('Unpassed current report '+rel)
  reports[rel]=d;artifacts[rel]=sha(path)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Current source drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Proof composition skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   if sha((path.parent/n).resolve())!=h:raise ValueError('Report artifact drift '+n)
  for n in d.get('reports',{}).values():accept(ROOT/n)
  return d
 native=accept(a.native);oracles=accept(a.oracles);reg=accept(a.regressions)
 if native.get('analysis_cases')!=18 or native.get('corpus_cases')!=90 or native.get('https_observations')!=120:raise ValueError('Incomplete native inventory')
 if len(oracles.get('checks',[]))!=2 or not any(x['distinct_source_points']==25 for x in oracles['measurements']):raise ValueError('Incomplete independent oracle inventory')
 if set(reg.get('reports',{}))!={'ci','directions-native','foundation','lifecycle','packaging'}:raise ValueError('Missing required current regressions')
 foundation=reports[reg['reports']['foundation']]
 if foundation.get('stats',{}).get('expected')!=70:raise ValueError('Missing 70-cell foundation inventory')
 for k in ['unexpected','skipped','flaky']:
  if foundation['stats'].get(k):raise ValueError('Incomplete foundation matrix')
 runtime=ROOT/native['runtime_directory']
 for n,h in native['candidate_files_sha256'].items():
  if sha(runtime/n)!=h:raise ValueError('Native graph/source/config drift '+n)
 for n,h in native['binary_sha256'].items():
  p=runtime/n
  if sha(p)!=h:raise ValueError('Native binary drift '+n)
  artifacts[str(p.relative_to(ROOT))]=h
 # The unchanged feature UI retains its historical scope. A new compiled Go
 # closure is supported by fresh native/CI/foundation gates, not called new UI.
 old=json.loads((baseline/'STATE.json').read_text());oldcp=json.loads((baseline/'CHECKPOINT.json').read_text());base=json.loads((baseline/'report.json').read_text())
 previous=json.loads((ROOT/'evidence/P12/P12-W01/manifest.json').read_text())
 web={n:h for n,h in previous['inputs_sha256'].items() if n.startswith(('apps/web/','tests/e2e/','tests/map/'))}
 for n,h in web.items():
  if sha(ROOT/n)!=h:raise ValueError('Rendered predecessor input changed '+n)
 reuse=run/'browser-preservation.json';write(reuse,dict(status='passed',inputs_sha256=web,scope='740 unchanged non-foundation browser cells retain P12-W01 historical scope. Fresh 70-cell foundation inventory validates current build. No new rendered analysis UI or physical-device proof.',production_ready=False));artifacts[str(reuse.relative_to(ROOT))]=sha(reuse)
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenarios or active resources changed')
 # Exact predecessor bytes are already retained by W01. Keep a fresh copy and
 # readable diff here, then require all old digests to match that exact snapshot.
 changes=['internal/routinggraph/profile_candidate.go','internal/routinggraph/profile_access.go'];before={}
 for n in changes:
  p=ROOT/'evidence/P12/workflow-acceptance/20261022T011741.883588Z/source'/(n+'.snapshot')
  before[n]=p;copy=run/'previous-source'/(n+'.snapshot');copy.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,copy);artifacts[str(copy.relative_to(ROOT))]=sha(copy)
  diff=run/(Path(n).name+'.diff');diff.write_text(''.join(difflib.unified_diff(p.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' before',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 closure=[p for folder in ['internal/routing','internal/routinggraph','internal/routinganalysis','internal/platform/httpapi'] for p in (ROOT/folder).glob('*.go')]
 closure_hashes={str(p.relative_to(ROOT)):sha(p) for p in closure}
 context='P12-W03 adds unmounted bounded analysis APIs and one per-request native readiness session. Ordinary profile/edge-walk entry points retain readiness checking by default; every native reply still verifies its immutable sealed graph. Exact previous code and wrapper/helper diffs are preserved. Current 90-case native profile gate, ordinary native directions, 156 Go race methods, 70 foundation browser cells, lifecycle and packaging support this shared closure. 740 unchanged non-foundation UI cells retain historical scope. Original scenario outcomes and prior failures remain unchanged; no source/India/DEM admission, authenticated product, new rendered analysis journey, physical-device, pilot latency or production acceptance is granted.'
 refresh=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-set(changes):raise ValueError('Unverified predecessor drift '+wid+' '+str(set(drift)-set(changes)))
   add={n:h for n,h in closure_hashes.items() if n not in m['inputs_sha256']} if any(n.startswith(('internal/routing/','internal/routinggraph/')) for n in m['inputs_sha256']) else {}
   if not drift and not add:continue
   for n,v in drift.items():
    if sha(before[n])!=v['before']:raise ValueError('Wrong previous source '+wid+' '+n)
   for x in m['artifacts']:
    if sha(ROOT/x['path'])!=x['sha256']:raise ValueError('Historical artifact drift '+wid+' '+x['path'])
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=run/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=add,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**add},'artifacts':[*m['artifacts'],*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if issues:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(issues))
   refresh.append((row,path,updated))
 for p in [Path(__file__),*list((ROOT/'scripts/analyses').glob('*.*')),ROOT/'contracts/openapi/routing-analysis-candidate-v1.json',ROOT/'docs/development/ROUTING-ANALYSES.md']:
  if p.is_file():inputs[str(p.relative_to(ROOT))]=sha(p)
 inputs.update(closure_hashes)
 # Snapshot implementation inputs without duplicating nested report trees.
 for n,h in inputs.items():
  if n.startswith(('internal/','cmd/','scripts/analyses/','contracts/')):
   p=run/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 for folder in ['analysis-unit','analysis-runs','analysis-regressions']:
  for p in (ROOT/'evidence/P12'/folder).glob('*/report.json'):
   artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in baseline.iterdir():
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in (ROOT/'evidence/P03/foundation-e2e').glob('*/report.json'):
  if p.parent.name>=baseline.name:artifacts[str(p.relative_to(ROOT))]=sha(p)
 history=ROOT/'evidence/P12/analysis-development/observed-events.json';artifacts[str(history.relative_to(ROOT))]=sha(history)
 note='Verified P12-W03 unmounted maps/API engineering: bounded path-proved SI matrices, exact additive static stop ordering, full source-guarded Dijkstra expansion coverage before native isochrone polygons, approximate non-authoritative trace matching and immutable synthetic/data-gated elevation profiles. Eighteen native inventories, 120 TLS observations, the 90-case profile prerequisite, independent oracles and current required regressions pass. Distinct 25-by-25 matrix takes 16.4 s within the 20 s engineering deadline; the 3 s pilot target remains unmet. Real DEM/source/India, product identity/mounting, full original scenarios, physical devices and production remain open.'
 limits=[context,'Actual DEM is absent; the supplied elevation raster is explicitly synthetic. Real raster loader/admission remains OG16/G-DEM-SOURCE.','Cancellation evidence covers bounded propagated HTTP work and recovered request slots, plus separate actual worker stop/restart. Arbitrary native CPU preemption and distributed capacity remain open.','Isochrones are native raster contour estimates, not pointwise reachability or exact geometry boundaries. HMM output is approximate and cannot authorise a road binding.','Distinct 25-by-25 fixture measured 16.4 s; no 3-second pilot performance or India-scale compatibility/capacity acceptance.','Default product routes are unmounted. Full original scenarios, actual source/India, authenticated/private integration, physical devices and production remain open.']
 manifest=dict(schema_version=1,id='P12-W03',status='passed',scope=note,command=['python3','scripts/analyses/record.py',*sys.argv[1:]],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if issues:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(issues))
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P12/P12-W03/manifest.json';write(target,manifest)
 maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P12-W03']=dict(id='P12-W03',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(x for x in tracker['work_packages'] if x['id']=='P12-W03');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 next(x for x in tracker['implementation_units'] if x['id']=='OG17')['status']='in_progress'
 state.update(active_unit_id='OG17',current_work_package_id='P12-W03',updated_at_utc=now,analysis_evidence=dict(manifest=str(target.relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),oracles=str(a.oracles.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT))))
 cp.update(current_task_id='P12-W03',updated_at_utc=now,next_safe_action='Continue P12-W04 / OG18 source/layer/style catalogue, candidate preview and release/job domain logic under the verified P10-W06 maps prerequisite, after reading its owning plan/checklist/validation and actual prerequisite evidence. Keep privileged publisher/session integration deferred. P12-W02 and actual elevation remain source/DEM gated. Preserve pilot performance, original/source/India/device/production gates; no next package is started.')
 responsibility='phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/HumanResponsibility/human-responsibility.md'
 if not any(x.get('unit_id')=='OG17' for x in state['human_responsibilities']):state['human_responsibilities'].append(dict(unit_id='OG17',status='open',path=responsibility,note='No immediate new upload action. Existing actual DEM source/admission gate remains deferred and missing.'))
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  failure=ROOT/'evidence/P12/analysis-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');failure.mkdir(parents=True);write(failure/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise
