#!/usr/bin/env python3
"""Record the scoped live saved-selection slice and exact predecessor history."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import Files,audit_manifest,supported
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from regress import binary_paths
FILES=Files(ROOT)
def sha(p):return FILES.sha(str(p.resolve().relative_to(ROOT)))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
CHANGED={'tests/e2e/serve-directions.mjs','tests/map/workflows.test.mjs','apps/web/src/map/SavedRoutePanel.tsx','docs/development/SAVED-ROUTES.md','tests/e2e/directions/routes.spec.ts','contracts/openapi/routing-directions-candidate-v1.json','apps/web/src/map/saved-route.ts','apps/web/src/map/directions.ts','internal/routing/directions.go','scripts/directions/probe.py','apps/web/src/map/RoutePanel.tsx','apps/web/src/map/Workspace.tsx','scripts/implementation/probe_saved_routes.py','internal/savedroutes/path_test.go','internal/savedroutes/path.go','scripts/directions/browser.py','internal/routing/directions_native_integration_test.go','docs/development/COMMON-PITFALLS.md'}
NEW={'internal/savedroutes/selection.go','internal/savedroutes/selection_test.go','internal/savedroutes/write_http.go','internal/routing/saved_selection_native_integration_test.go','apps/web/src/map/SaveSelection.tsx'}
NOTE=('Verified P10-W04 live native selected-path creation and rendered save/reload on an opt-in fixed-principal fixture: trusted bounded server-staged alternatives, exact selected geometry/native string IDs/ordered repeated stops/instructions/SI/context/timestamp pins, immutable durable paths and name-only edits, strict current-authority HTTP, disconnected committed-reply and cancelled same-command recovery, exact browser-created bytes after database/process restart with an empty staging store, no duplicate path/annotation/event/receipt rows, and private overlay/style/reload/link protection. Numeric UTC offset parsing is integrated. Product private handlers remain unmounted. Explicit live path replacement/recalculation and annotation editing, independent note ACLs/templates/publication, full original/authenticated/source/India/operator/device/production acceptance remain open.')
CONTEXT=('Scoped continuation for live saved-selection transport/UI and the prepared UTC parser correction. Exact prior bytes, diffs and proofs are retained. Current selected native/browser/restart/model/CI/lifecycle/packaging checks and exact unchanged domain prerequisite reuse cover this change. Historical full browser/scenario/native outcomes keep their original scope; 920 prior shared browser checks are not claimed freshly executed or exact-current runtime reuse. Default product mounts, SQL migrations, private authority rules and original scenario statuses are unchanged. Independently owned tile/search adapter files appear only in the complete shared compilation closure; this receipt does not implement, merge or accept those separately recorded slices. Source/device/operator/identity/full-package gates remain open.')
NEXT=('Continue P10-W04 / OG21 explicit live selected-path replacement/recalculation and path-specific annotation editing, using exact P10-W01/P09-W05 maps prerequisites and the current native/road bridge. Live create/name/save/reload is verified in the owned fixture; new path revisions must never carry prior notes implicitly. Read current common pitfalls, owner records and coverage/reuse/runtime preflight before implementation. Keep identity/session and source/language/corpus work deferred; preserve evidence/uploads/releases/resources.')

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','matrix','regressions','models','visual']:ap.add_argument('--'+n,required=True,type=Path)
 a=ap.parse_args();base=a.baseline.resolve();out=ROOT/'evidence/P10/saved-selection-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 reports={};inputs={};artifacts={};browsers={}
 def accept(path):
  path=path.resolve();rel=str(path.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(path.read_text())
  if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(path)
  for p,h in binary_paths(path,d).items():
   if sha(p)!=h:raise ValueError('Native reuse binary drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h or n in inputs and inputs[n]!=h:raise ValueError('Input drift/skew '+rel+' '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   p=(path.parent/n).resolve();p.relative_to(ROOT)
   if sha(p)!=h:raise ValueError('Artifact drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  if 'stats' in d:
   if any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser '+rel)
   browsers[rel]=d['stats'].get('expected',0)
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for child in [d.get('browser_report'),d.get('ci_evidence'),*d.get('browser_reports',[]),*nested.values()]:
   if child:accept(ROOT/(child if child.endswith('/report.json') else child+'/report.json'))
  return d
 matrix=accept(a.matrix);reg=accept(a.regressions);accept(a.models)
 if not matrix.get('saved_selection_restart_passed') or matrix.get('profile_corpus_cases')!=90 or len(matrix.get('cases_passed',[]))!=4:raise ValueError('Native/restart gate incomplete')
 if len(matrix.get('browser_reports',[]))!=2 or sum(reports[n]['stats']['expected'] for n in matrix['browser_reports'])!=100:raise ValueError('Missing 100-browser native selection matrix')
 required={'database','permissions','controls','metadata','roads','areas','saved-native','workflow-root','workflow-subpath','lifecycle','ci','packaging'}
 if set(reg['reports'])!=required:raise ValueError('Missing scoped required regression '+str(required-set(reg['reports'])))
 saved=reports[reg['reports']['saved-native']]
 if len(saved.get('integration_cases_passed',[]))!=15 or not saved.get('restart_recovery_passed'):raise ValueError('Incomplete saved-route native/restart gate')
 for key in ['workflow-root','workflow-subpath']:
  child=reports[reports[reg['reports'][key]]['browser_report']]
  if child['stats'].get('expected')!=2:raise ValueError('Missing selected workflow read/privacy check')
 for n,h in matrix.get('candidate_files_sha256',{}).items():
  p=ROOT/matrix['runtime_directory']/n
  if sha(p)!=h:raise ValueError('Candidate artifact drift '+n)
  artifacts[str(p.relative_to(ROOT))]=h
 for n,h in matrix.get('binary_sha256',{}).items():
  p=ROOT/matrix['runtime_directory']/n
  if sha(p)!=h:raise ValueError('Native binary drift')
  artifacts[str(p.relative_to(ROOT))]=h
 for n,h in saved['binary_sha256'].items():
  p=ROOT/'.tools/P10/saved-routes'/saved['run_id']/n
  if sha(p)!=h:raise ValueError('Saved binary drift')
  artifacts[str(p.relative_to(ROOT))]=h
 visual=json.loads(a.visual.read_text())
 if visual.get('status')!='passed' or len(visual.get('reviewed_images',[]))<3:raise ValueError('Missing visual review')
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Visual image drift')
  artifacts[n]=h
 artifacts[str(a.visual.resolve().relative_to(ROOT))]=sha(a.visual)
 baseline=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Scenario/release/resource drift')
 for n,h in baseline['preserved_uploads_supplement'].items():
  if sha(ROOT/n)!=h:raise ValueError('Upload/supplement drift '+n)
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 def previous(n):return base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
 for n in CHANGED:
  if n not in baseline['inputs_sha256']:continue
  if sha(previous(n))!=baseline['inputs_sha256'][n]:raise ValueError('Missing prior source '+n)
  # Application/runner changes need a current test input. Documentation is
  # reviewed and hashed here; it is never counted as runtime evidence.
  if n not in {'docs/development/SAVED-ROUTES.md','docs/development/COMMON-PITFALLS.md'} and inputs.get(n)!=sha(ROOT/n):raise ValueError('Untested changed input '+n)
  inputs[n]=sha(ROOT/n)
  q=out/'diffs'/(n+'.diff');q.parent.mkdir(parents=True,exist_ok=True);q.write_text(''.join(difflib.unified_diff(previous(n).read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(q.relative_to(ROOT))]=sha(q)
 for n in NEW:
  if inputs.get(n)!=sha(ROOT/n):raise ValueError('Missing compiled/browser dependency '+n)
 pending=[];prerequisites={};now=dt.datetime.now(dt.timezone.utc).isoformat()
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not supported(row) or not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text())
   if sha(p)!=baseline['proofs_sha256'][row['evidence_path']]:raise ValueError('Prior proof changed '+wid)
   if wid in ['P10-W01','P09-W05','P10-W02']:prerequisites[wid]=dict(path=row['evidence_path'],sha256=sha(p))
   drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-CHANGED:raise ValueError('Unreviewed drift '+wid+str(set(drift)-CHANGED))
   for n,v in drift.items():
    if sha(previous(n))!=v['before'] or inputs.get(n)!=v['after']:raise ValueError('Unverified continuation '+wid+' '+n)
   extra={}
   if any(n.startswith(('internal/savedroutes/','internal/routing/')) or n=='scripts/dev/ci.py' for n in m['inputs_sha256']):extra.update({n:h for n,h in inputs.items() if (n in NEW and n.endswith('.go') or n.startswith(('internal/savedroutes/','internal/access/','internal/metadata/','internal/platform/httpapi/','internal/routinggraph/'))) and n not in m['inputs_sha256']})
   if any(n.startswith('apps/web/src/') for n in m['inputs_sha256']):extra.update({n:inputs[n] for n in NEW if n.endswith('.tsx') and n not in m['inputs_sha256']})
   packages={str(Path(n).parent) for n in m['inputs_sha256'] if n.endswith('.go')}
   extra.update({n:h for n,h in inputs.items() if n.endswith('.go') and n.startswith(('internal/','cmd/')) and n not in m['inputs_sha256'] and ('scripts/dev/ci.py' in m['inputs_sha256'] or str(Path(n).parent) in packages)})
   if not drift and not extra:continue
   kept=[]
   for artifact in m['artifacts']:
    n,h=artifact['path'],artifact['sha256'];q=ROOT/n
    if sha(q)!=h:
     if n not in CHANGED or sha(previous(n))!=h:raise ValueError('Historical artifact drift '+n)
     q=previous(n)
    kept.append(dict(path=str(q.relative_to(ROOT)),sha256=h))
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=extra,scope=CONTEXT,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,*[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]],'limitations':[*m['limitations'],CONTEXT]}
   if errors:=audit_manifest(FILES,updated):raise ValueError(wid+str(errors))
   pending.append((group,row,p,updated))
 if set(prerequisites)!={'P10-W01','P09-W05','P10-W02'}:raise ValueError('Missing prerequisite history')
 prior=base/'proofs/evidence/P10/P10-W04/manifest.json';artifacts[str(prior.relative_to(ROOT))]=sha(prior)
 for artifact in json.loads(prior.read_text())['artifacts']:
  n,h=artifact['path'],artifact['sha256'];p=ROOT/n
  if sha(p)!=h:p=previous(n)
  if sha(p)!=h:raise ValueError('Saved-route prior history drift '+n)
  artifacts[str(p.relative_to(ROOT))]=h
 retained_runs=[p for group in ['directions-runs','directions-browser'] for p in (ROOT/'evidence/P09'/group).iterdir() if p.is_dir() and p.name>='20261023T105933.493048Z']
 for folder in [base,ROOT/'evidence/P10/saved-selection-development',*retained_runs]:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 for n in ['AGENTS.md','docs/testing/AUTOMATION.md','docs/development/SAVED-SELECTION.md','docs/development/SAVED-ROUTES.md',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/savedselection').glob('*.py')]]:inputs[n]=sha(ROOT/n)
 for n in CHANGED|NEW:
  p=out/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=sha(p)
 manifest=dict(schema_version=1,id='P10-W04',status='passed',scope=NOTE,command=[sys.executable,*sys.argv],started_at_utc=matrix['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[NOTE,CONTEXT,'Fixture-only ingress cookie observation establishes current received context; it does not establish real OIDC/session acceptance. Native graph/source fixtures and mobile emulation establish no India data rights, physical devices or production readiness. Pending browser mutations are kept in memory; cross-navigation/session mutation recovery remains open.'])
 if errors:=audit_manifest(FILES,manifest):raise ValueError(str(errors))
 for group,row,p,m in pending:
  write(p,m)
  if group=='work_packages' or 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P10/P10-W04/manifest.json';write(target,manifest)
 maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W04'].update(status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W04');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 refs=dict(manifest=str(target.relative_to(ROOT)),matrix=str(a.matrix.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)),models=str(a.models.resolve().relative_to(ROOT)),visual=str(a.visual.resolve().relative_to(ROOT)))
 state.update(active_unit_id='OG21',current_work_package_id='P10-W04',updated_at_utc=now,saved_selection_evidence=refs);cp.update(current_task_id='P10-W04',updated_at_utc=now,next_safe_action=NEXT,saved_selection_evidence=refs)
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',scope=NOTE,refreshed_predecessor_proofs=len(pending),prerequisites=prerequisites,reports=list(reports),browser_executions=sum(browsers.values()),browser_counts=browsers,limitations=CONTEXT))
 print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending),browser_executions=sum(browsers.values())),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as exc:
  out=ROOT/'evidence/P10/saved-selection-record-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');write(out/'report.json',dict(status='failed',error=type(exc).__name__+': '+str(exc),command=[sys.executable,*sys.argv]));raise
