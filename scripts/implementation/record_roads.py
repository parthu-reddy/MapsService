#!/usr/bin/env python3
"""Record P10-W02 road binding and exact shared authority/migration continuation."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',required=True,type=Path);ap.add_argument('--regressions',required=True,type=Path);ap.add_argument('--baseline',required=True,type=Path);a=ap.parse_args()
 a.native=a.native.resolve();a.regressions=a.regressions.resolve();a.baseline=a.baseline.resolve()
 run=ROOT/'evidence/P10/road-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.native,a.regressions]
 while queue:
  path=queue.pop(0).resolve();key=str(path.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(path.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('Failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Composition skew '+n)
   inputs[n]=h
  artifacts[key]=sha(path)
  for n,h in d['artifacts_sha256'].items():
   p=(path.parent/n).resolve()
   if sha(p)!=h:raise ValueError('Artifact drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  reports[key]=d
  for rel in d.get('reports',{}).values():queue.append(ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'))
 native=reports[str(a.native.resolve().relative_to(ROOT))]
 if native['outcome']!='passed_road_bindings' or len(native['integration_cases_passed'])!=9 or not native['restart_recovery_passed']:raise ValueError('Incomplete W01 native inventory')
 regressions=reports[str(a.regressions.resolve().relative_to(ROOT))]
 if set(regressions['reports'])!={'database','ci','permissions','controls','metadata','areas','lifecycle','packaging'}:raise ValueError('Missing regression gate')
 for name,h in native['binary_sha256'].items():
  p=ROOT/'.tools/P10/roads'/native['run_id']/name
  if sha(p)!=h:raise ValueError('Retained binary mismatch')
  artifacts[str(p.relative_to(ROOT))]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 now=dt.datetime.now(dt.timezone.utc).isoformat()
 context='P10-W02 adds an isolated routing-owned authority/audit/outbox/retry ledger and private road/section/catalog persistence in migration 0016. Migrations 0001–0015 are unchanged. access.NewRouting selects a static routing qualifier; existing spatial construction and domain-effect transactions retain their behavior. Database test catalogues advance 15 to 16 and injected next versions 16 to 17; Makefile only appends roads-test. Exact prior bytes/diffs are retained. Current sixteen-migration database, road/native/restart, metadata/native/restart, permission/control, canonical area, CI, lifecycle and packaging evidence verify the shared composition. Historical browser/scenario/source/device/identity claims keep their scope; no engine catalog import, rendered road journey or production acceptance is inferred.'
 allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','internal/access/access.go','internal/access/mutation.go','internal/access/page.go','Makefile'}
 if not allowed.issubset(base['previous_sources']):raise ValueError('Missing prior catalogues')
 old_test=(ROOT/base['previous_sources']['internal/platform/database/database_test.go']).read_text()
 if (ROOT/'internal/platform/database/database_test.go').read_text()!=old_test.replace('len(migrations) != 15','len(migrations) != 16'):raise ValueError('Unexpected test catalogue change')
 old_native=(ROOT/base['previous_sources']['internal/platform/database/native_integration_test.go']).read_text()
 expected=old_native.replace('migration{16, "0016_', 'migration{17, "0017_').replace('migration 0016 failed','migration 0017 failed').replace("VALUES(16,'0016_unknown.sql'", "VALUES(17,'0017_unknown.sql'").replace('WHERE version=16','WHERE version=17').replace('result.Versions != 15','result.Versions != 16').replace('applied != 15','applied != 16').replace('!= "15"','!= "16"')
 if (ROOT/'internal/platform/database/native_integration_test.go').read_text()!=expected:raise ValueError('Unexpected native catalogue change')
 if (ROOT/'Makefile').read_text()!=(a.baseline/'Makefile').read_text()+'\n.PHONY: roads-test\nroads-test:\n\t$(PYTHON) scripts/implementation/probe_roads.py\n':raise ValueError('Unexpected Makefile edit')
 inputs['Makefile']=sha(ROOT/'Makefile')
 for n in sorted(allowed):
  previous=ROOT/base['previous_sources'][n]
  diff=''.join(difflib.unified_diff(previous.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' prior',tofile=n+' current'))
  p=run/'reviewed-diffs'/(n+'.diff');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(diff);artifacts[str(p.relative_to(ROOT))]=sha(p)

 refresh=[]
 migration='internal/platform/database/sql/migrations/0016_road_sections.sql'
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if any(n.startswith('internal/platform/database/') for n in m['inputs_sha256']) and migration not in m['inputs_sha256']:additions[migration]=sha(ROOT/migration)
   if not drift and not additions:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified predecessor change '+wid)
   previous={}
   for n,v in drift.items():
    p=ROOT/base['previous_sources'][n]
    if sha(p)!=v['before']:raise ValueError('Missing exact prior bytes '+n)
    previous[n]=str(p.relative_to(ROOT));artifacts[str(p.relative_to(ROOT))]=sha(p)
   historical=[];relocated=[]
   for artifact in m['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:
     n=artifact['path']
     if n not in allowed:raise ValueError('Historical artifact drift '+n)
     immutable=ROOT/base['previous_sources'][n]
     if sha(immutable)!=artifact['sha256']:raise ValueError('Historical artifact has no exact previous bytes '+n)
     relocated.append(dict(original_path=n,retained_path=str(immutable.relative_to(ROOT)),sha256=artifact['sha256']))
     artifact=dict(path=str(immutable.relative_to(ROOT)),sha256=artifact['sha256'])
    historical.append(artifact)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,exact_previous_sources=previous,added_dependency_closure=additions,relocated_live_source_artifacts=relocated,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*historical,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 for p in [Path(__file__),ROOT/'scripts/implementation/regress_roads.py',ROOT/'docs/development/ROAD-BINDINGS.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 # Keep every first failure and exact run input snapshot as immutable evidence.
 for folder in [a.baseline,ROOT/'evidence/P10/road-runs',ROOT/'evidence/P10/road-regressions',ROOT/'evidence/P10/road-browser-preservation',ROOT/'evidence/P10/road-record-failures']:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 note='Verified P10-W02 unmounted routing-domain engineering slice: durable explicit road/section identity, exact point/interval/whole-road selection, ordered direction/carriageway/level scopes, lossless string edge IDs and integer fractions; immutable graph/profile/catalog snapshots and current routing-owned authority, audit/outbox/retries. Noisy/anchor-mismatched candidates remain private review-required and cannot match. Partial/reverse/repeated traversal, graph-switch refusal, concurrency, rollback/cancellation, SQL isolation and actual database/process restart pass. Actual-engine catalog import/curved-edge/native fraction compatibility, road selection UI, saved-path annotation persistence, metadata enrichment/publication, graph-rebinding jobs, full original scenarios, authenticated product/private integration, actual sources/India, devices and production remain open.'

 proof=dict(schema_version=1,id='P10-W02',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'No new rendered journey or browser source change. Existing browser functional/visual evidence retains its historical scope; no physical-device claim. No new human resource is required; source/language follow-up stays parked, identity deferred and whole-unit lessons await full OG20 acceptance. Metadata editor/history/publication belongs to W03, saved paths to W04, enrichment to W05 and review/rebinding workflows to W06; private product mutations remain unmounted.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P10/P10-W02/manifest.json';write(target,proof)
 maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W02']=dict(id='P10-W02',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W02');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 unit=next(u for u in tracker['implementation_units'] if u['id']=='OG20');unit['status']='in_progress'
 phase=next(p for p in tracker['phases'] if p['id']=='P10');phase['status']='in_progress'
 state.update(active_unit_id='OG20',current_work_package_id='P10-W02',updated_at_utc=now,road_binding_evidence=dict(native=str(a.native.relative_to(ROOT)),regressions=str(a.regressions.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P10-W02',updated_at_utc=now,next_safe_action='Continue P10-W03 / OG19 metadata editor forms, optional schema builder, history, effective dates and maps-only publication under verified P10-W01/P06-W04 prerequisites. Reuse P10-W02 road domain where relevant; actual-engine road catalog import/selection and full OG20 original assertions remain open. Identity/private/session integration stays deferred, source/corpus/language follow-up stays parked. No next package is started by this continuation.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note))
 print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()
