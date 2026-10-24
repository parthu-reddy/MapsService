#!/usr/bin/env python3
"""Record P10-W04 saved routes and exact shared migration continuation."""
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
 run=ROOT/'evidence/P10/saved-route-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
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
 if native['outcome']!='passed_saved_routes' or len(native['integration_cases_passed'])!=12 or not native['restart_recovery_passed']:raise ValueError('Incomplete W04 native inventory')
 regressions=reports[str(a.regressions.resolve().relative_to(ROOT))]
 if set(regressions['reports'])!={'database','ci','permissions','controls','metadata','roads','areas','lifecycle','packaging'}:raise ValueError('Missing regression gate')
 for name,h in native['binary_sha256'].items():
  p=ROOT/'.tools/P10/saved-routes'/native['run_id']/name
  if sha(p)!=h:raise ValueError('Retained binary mismatch')
  artifacts[str(p.relative_to(ROOT))]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 # Existing rendered journeys are reused only with exact unchanged browser inputs.
 browser_proof=json.loads((ROOT/'evidence/P10/P10-W03/manifest.json').read_text())
 browser={n:h for n,h in browser_proof['inputs_sha256'].items() if n.startswith(('apps/web/','tests/e2e/'))}
 if not browser or any(sha(ROOT/n)!=h for n,h in browser.items()):raise ValueError('Browser source drift; rendered regression required')
 audit=run/'browser-preservation.json';write(audit,dict(status='passed',inputs_verified=len(browser),inputs_sha256=browser,scope='Exact unchanged browser inputs; historical 720 rendered cells retain their existing scope. No new rendered saving journey.'));artifacts[str(audit.relative_to(ROOT))]=sha(audit)
 inputs.update(browser)
 provenance=json.loads((ROOT/'tests/fixtures/savedroutes/provenance.json').read_text())
 source=ROOT/provenance['source']
 if sha(source)!=provenance['sha256'] or sha(ROOT/'tests/fixtures/savedroutes/native-directions.json')!=provenance['sha256']:raise ValueError('Native replay provenance mismatch')
 artifacts[str(source.relative_to(ROOT))]=sha(source)
 now=dt.datetime.now(dt.timezone.utc).isoformat()
 context='P10-W04 adds only private routing-owned saved-route/path/annotation snapshots in migration 0018. Migrations 0001–0017, existing authority code, browser sources and service routes are unchanged. Two database test catalogues advance 17 to 18 and injected versions 18 to 19; Makefile appends saved-routes-test. Exact prior bytes/diffs and new compiled dependency closure are retained. Current eighteen-migration database, saved-route/native/restart, roads/native/restart, metadata/native/restart, permission/control, canonical area, CI, lifecycle and packaging verify the composition. Retained browser proof keeps its scope, with unchanged-source hashes. Full original/authenticated/rendered-save/source/device/production acceptance remains open.'
 allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','Makefile'}
 if not allowed.issubset(base['previous_sources']):raise ValueError('Missing prior catalogues')
 old_test=(ROOT/base['previous_sources']['internal/platform/database/database_test.go']).read_text()
 if (ROOT/'internal/platform/database/database_test.go').read_text()!=old_test.replace('len(migrations) != 17','len(migrations) != 18'):raise ValueError('Unexpected test catalogue change')
 old_native=(ROOT/base['previous_sources']['internal/platform/database/native_integration_test.go']).read_text()
 expected=old_native.replace('migration{18, "0018_', 'migration{19, "0019_').replace('migration 0018 failed','migration 0019 failed').replace("VALUES(18,'0018_unknown.sql'", "VALUES(19,'0019_unknown.sql'").replace('WHERE version=18','WHERE version=19').replace('result.Versions != 17','result.Versions != 18').replace('applied != 17','applied != 18').replace('!= "17"','!= "18"')
 if (ROOT/'internal/platform/database/native_integration_test.go').read_text()!=expected:raise ValueError('Unexpected native catalogue change')
 if (ROOT/'Makefile').read_text()!=(a.baseline/'Makefile').read_text()+'\n.PHONY: saved-routes-test\nsaved-routes-test:\n\t$(PYTHON) scripts/implementation/probe_saved_routes.py\n':raise ValueError('Unexpected Makefile edit')
 inputs['Makefile']=sha(ROOT/'Makefile')
 for n in sorted(allowed):
  previous=ROOT/base['previous_sources'][n]
  diff=''.join(difflib.unified_diff(previous.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' prior',tofile=n+' current'))
  p=run/'reviewed-diffs'/(n+'.diff');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(diff);artifacts[str(p.relative_to(ROOT))]=sha(p)

 refresh=[]
 migration='internal/platform/database/sql/migrations/0018_saved_routes.sql'
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if any(n.startswith('internal/platform/database/') for n in m['inputs_sha256']) and migration not in m['inputs_sha256']:additions[migration]=sha(ROOT/migration)
   if 'scripts/dev/ci.py' in m['inputs_sha256']:additions.update({str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'internal/savedroutes').glob('*.go') if str(p.relative_to(ROOT)) not in m['inputs_sha256']})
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
 for p in [Path(__file__),ROOT/'scripts/implementation/regress_saved_routes.py',ROOT/'docs/development/SAVED-ROUTES.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for p in [ROOT/'tests/fixtures/savedroutes/native-directions.json',ROOT/'tests/fixtures/savedroutes/provenance.json']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 # Keep every first failure and exact run input snapshot as immutable evidence.
 for folder in [a.baseline,ROOT/'evidence/P10/saved-route-runs',ROOT/'evidence/P10/saved-route-regressions',ROOT/'evidence/P10/saved-route-browser-preservation',ROOT/'evidence/P10/saved-route-development']:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 note='Verified P10-W04 unmounted saved-route domain engineering: stable owner/operation/key identities, immutable selected paths with exact alternative, ordered/repeated stops, geometry, SI summaries/narratives and engine/graph/profile/coverage/source/time pins; bounded whole-route/point/segment arbitrary JSON annotations with exact path geometry fractions. Name/annotation changes cannot replace paths. Explicit reverse/graph/waypoint/identical recalculation revisions inherit no notes; old path and note history is retained. Current route authority protects history/retries; preconditions, concurrency, revocation, atomic audit/outbox, rollback/cancellation, archive/restore and SQL domain isolation pass. Five race methods, twelve native inventories and actual database/process restart pass, including six retained native directions response replays. Required database/CI/permission/control/metadata/roads/area/lifecycle/packaging regressions pass. Product saved-route HTTP remains unmounted; rendered save/reload, actual authenticated/private integration, independent annotation ACLs, approved routing templates/publication, enrichment/rebinding, full original scenarios, actual source/India, physical devices and production remain open.'


 proof=dict(schema_version=1,id='P10-W04',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'No rendered saving or actual HTTP disconnect journey is claimed; committed receipt loss and recovery are domain/native evidence. Retained native response replay is persistence compatibility, not a fresh engine invocation. Path geometry fractions are not native edge fractions. Notes inherit route grants; unresolved routing templates remain unavailable. No new human resource; source/language work stays parked and identity deferred. Full original scenarios and whole-unit acceptance remain open.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P10/P10-W04/manifest.json';write(target,proof)
 maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W04']=dict(id='P10-W04',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W04');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 unit=next(u for u in tracker['implementation_units'] if u['id']=='OG21');unit['status']='in_progress'
 phase=next(p for p in tracker['phases'] if p['id']=='P10');phase['status']='in_progress'
 state.update(active_unit_id='OG21',current_work_package_id='P10-W04',updated_at_utc=now,saved_route_evidence=dict(native=str(a.native.relative_to(ROOT)),regressions=str(a.regressions.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P10-W04',updated_at_utc=now,next_safe_action='Continue P10-W05 / OG22 permitted metadata enrichment of route/map responses and generic inspection after reading its owning plan/checklist/validation and P10-W02/W03/W04 engineering prerequisites. Full original saving/identity/private/source/device/production acceptance remains open. Source/corpus/language follow-up stays parked, identity/session integration deferred. This continuation starts no next package.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note))
 print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()
