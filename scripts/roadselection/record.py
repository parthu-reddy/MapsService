#!/usr/bin/env python3
"""Compose verified road selector and exact predecessor continuations."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
CACHE={}
def sha(p):
 p=p.resolve();st=p.stat();k=(str(p),st.st_size,st.st_mtime_ns)
 if k not in CACHE:CACHE[k]=hashlib.sha256(p.read_bytes()).hexdigest()
 return CACHE[k]
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
NOTE='Verified P10-W02 supporting maps slice adds rendered explicit road/section selection on the retained tiny native curved catalogue: exact directed string IDs, integer partial/point/ordered/whole-road scope, both-direction physical-segment isolation, curve-clipped visible overlays/style recovery, private durable create/read and same-operation lost-reply recovery. Current authority/strict HTTP, browser-created canonical bytes and real database/process restart pass. Default product handlers remain unmounted; general native enumeration/missing-opposite/loop forms, downstream composition, complete original/source/India/operator/device/identity/production gates remain open.'
CONTEXT='P10-W02 adds a separate unmounted road HTTP adapter, bounded strict road-body decoder and rendered workspace selector; existing road matching, native bridge, authority, installed migrations and default product service mounts are unchanged. Only the existing road native fixture/runner and workspace browser runner/ingress change to exercise this slice. Current road/browser and required shared native/CI/lifecycle/packaging/browser regressions verify the changed application closure. During validation the user required mandatory coverage/reuse/runtime preflight in AGENTS.md and docs/testing/AUTOMATION.md for all future phases/sessions. A continuation that changes only those governing documents records policy evolution, not fresh execution of its historical scenarios. Exact prior source/proof bytes and first failures stay retained. Historical original scenario claims are not expanded or converted to authenticated/source/device/production acceptance.'
NEXT='Continue P10-W02 / OG20 general trusted native catalogue breadth: inspect one-way/missing-opposite and closed-loop forms on tiny owned graphs under exact P10-W01/P02-W05/P09-W04 maps prerequisites, the current native/selector proof and common pitfalls. The bounded native bridge and rendered explicit selection are verified; full original and downstream saved-path/enrichment/control/release integration stay open. Keep identity/session and source/language/corpus follow-up deferred. Preserve source uploads, historical proof, active resources/releases; audit allowlisted cleanup at an idle boundary when needed.'

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','matrix','regressions','visual']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();base=a.baseline.resolve();out=ROOT/'evidence/P10/road-selection-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 reports={};inputs={};artifacts={};browsers={}
 def accept(path):
  path=path.resolve();rel=str(path.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(path.read_text())
  if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(path)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Current input drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Input skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   q=(path.parent/n).resolve();q.relative_to(ROOT)
   if sha(q)!=h:raise ValueError('Artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for child in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if child:accept(ROOT/(child if child.endswith('/report.json') else child+'/report.json'))
  if 'stats' in d:
   if any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser '+rel)
   browsers[rel]=d['stats'].get('expected',0)
  return d
 matrix=accept(a.matrix);reg=accept(a.regressions)
 if set(matrix['reports'])!={'root','subpath'}:raise ValueError('Missing both road bases')
 for n in matrix['reports'].values():
  d=reports[n];b=reports[d['browser_report']]
  if len(d.get('integration_cases_passed',[]))!=25 or not d.get('restart_recovery_passed') or b['stats'].get('expected')!=30:raise ValueError('Missing native/browser/restart road gate')
 if set(reg['reports'])!={'road-matrix','native-regressions','compatibility','workflows','shared-regressions'}:raise ValueError('Missing shared gates')
 native=reports[reg['reports']['native-regressions']]
 if set(native['reports'])!={'database','ci','permissions','controls','metadata','areas','lifecycle','packaging'}:raise ValueError('Missing native regression inventory')
 shared=reports[reg['reports']['shared-regressions']]
 expected={'saved-native','area-native','map-root','map-subpath','postal-root','postal-subpath','search-directions','editor-root','editor-subpath','saved-root','saved-subpath','metadata-root','metadata-subpath','foundation','lifecycle','packaging'}
 if set(shared['reports'])!=expected:raise ValueError('Missing shared workspace inventory')
 for name,want in [('compatibility',110),('workflows',70)]:
  children=reports[reg['reports'][name]]['reports'];count=0
  for n in children.values():count+=reports[reports[n]['browser_report']]['stats']['expected']
  if count!=want:raise ValueError('Missing '+name+' full matrix')
 visual=json.loads(a.visual.read_text())
 if visual.get('status')!='passed' or len(visual.get('reviewed_images',[]))<3:raise ValueError('Visual review missing')
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Visual image drift')
  artifacts[n]=h
 artifacts[str(a.visual.resolve().relative_to(ROOT))]=sha(a.visual)
 baseline=json.loads((base/'report.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_resources']!=oldcp['active_resources'] or cp['active_release']!=oldcp['active_release']:raise ValueError('Original scenario/resource/release drift')
 for n,h in baseline['preserved_uploads_supplement'].items():
  if sha(ROOT/n)!=h:raise ValueError('Upload/supplement drift '+n)
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 policy={'AGENTS.md','docs/testing/AUTOMATION.md'}
 allowed={'apps/web/src/map/Workspace.tsx','internal/roads/native_integration_test.go','scripts/implementation/probe_roads.py','scripts/mapexperience/probe.py','tests/e2e/serve-workspace.mjs'}|policy
 # Governing documentation changed by the user during validation. Preserve its
 # exact baseline separately; it does not alter an in-flight application input.
 inputs.update({n:sha(ROOT/n) for n in policy})
 def previous(n):return base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
 for n in allowed:
  if sha(previous(n))!=baseline['inputs_sha256'][n]:raise ValueError('Missing prior bytes '+n)
  q=out/'diffs'/(n+'.diff');q.parent.mkdir(parents=True,exist_ok=True);q.write_text(''.join(difflib.unified_diff(previous(n).read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' prior',tofile=n+' current')));artifacts[str(q.relative_to(ROOT))]=sha(q)
 additions={
  'internal/roads/':['internal/roads/http.go','internal/roads/selection_http_integration_test.go','internal/platform/httpapi/road.go'],
  'internal/platform/httpapi/':['internal/platform/httpapi/road.go'],
  'apps/web/src/map/Workspace.tsx':[str(p.relative_to(ROOT)) for p in (ROOT/'apps/web/src/roads').glob('*') if p.is_file()],
 }
 pending=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   extra={n:sha(ROOT/n) for prefix,names in additions.items() if any(k.startswith(prefix) for k in m['inputs_sha256']) for n in names if n not in m['inputs_sha256']}
   if not drift and not extra:continue
   if set(drift)-allowed:raise ValueError('Unreviewed change '+wid+str(set(drift)-allowed))
   for n,v in drift.items():
    if sha(previous(n))!=v['before'] or inputs.get(n)!=v['after']:raise ValueError('Unverified changed closure '+wid+' '+n)
   for n,h in extra.items():
    if inputs.get(n)!=h:raise ValueError('Missing new dependency proof '+wid+' '+n)
   historic=[]
   for item in m['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:
     if item['path'] not in allowed or sha(previous(item['path']))!=item['sha256']:raise ValueError('Historical artifact drift '+item['path'])
     item=dict(path=str(previous(item['path']).relative_to(ROOT)),sha256=item['sha256'])
    historic.append(item)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,governing_policy_changes={n:v for n,v in drift.items() if n in policy},application_source_changes={n:v for n,v in drift.items() if n not in policy},added_compiled_closure=extra,scope=CONTEXT,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*historic,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],CONTEXT]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   pending.append((row,path,updated))
 # Preserve every original W02 artifact and scope as versioned history.
 prior=base/'proofs/evidence/P10/P10-W02/manifest.json';prior_doc=json.loads(prior.read_text())
 for v in prior_doc['artifacts']:
  if sha(ROOT/v['path'])!=v['sha256']:raise ValueError('Prior W02 artifact drift '+v['path'])
  artifacts[v['path']]=v['sha256']
 artifacts[str(prior.relative_to(ROOT))]=sha(prior)
 for folder in ['scripts/roadselection','tests/roads','apps/web/src/roads']:
  for p in (ROOT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n in ['docs/development/ROAD-SELECTION.md','docs/development/ROAD-BINDINGS.md']:inputs[n]=sha(ROOT/n)
 for n,h in inputs.items():
  if n.startswith(('internal/roads/','internal/platform/httpapi/road.go','apps/web/src/roads/','scripts/roadselection/','tests/e2e/roads/','tests/roads/')) or n in allowed:
   q=out/'source'/(n+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,q);artifacts[str(q.relative_to(ROOT))]=h
 for folder in [base,ROOT/'evidence/P10/road-selection-development',ROOT/'evidence/P10/road-selection-browser',ROOT/'evidence/P10/road-selection-matrix']:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Retain earlier shared attempts and their nested browser traces without
 # promoting their statuses or accepting them as current product evidence.
 retained_runs=set()
 def retain_run(path):
  path=path.resolve()
  if path in retained_runs or not path.exists():return
  retained_runs.add(path)
  for q in path.parent.rglob('*'):
   if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
  try:d=json.loads(path.read_text())
  except (ValueError,OSError):return
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for child in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if child:retain_run(ROOT/(child if child.endswith('/report.json') else child+'/report.json'))
 for p in (ROOT/'evidence/P10/road-selection-regressions').glob('*/report.json'):retain_run(p)
 for p in (ROOT/'evidence/P10/road-selection-development').glob('*/report.json'):retain_run(p)
 # Failed wrappers/native attempts remain separate from passing acceptance.
 for p in (ROOT/'evidence/P10/road-runs').glob('*/report.json'):
  if p.parent.name>'20261023T025829':
   for q in p.parent.rglob('*'):
    if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
 manifest=dict(schema_version=1,id='P10-W02',status='passed',scope=NOTE,command=[sys.executable,*sys.argv],started_at_utc=now,finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[NOTE,CONTEXT,'The browser native catalogue is retained and hash-checked; it is not a new native route calculation per click. Current UI/storage/fault/emulated-client checks do not execute complete original or authenticated/physical-device/actual-source/production acceptance. Whole-unit lessons remain open.'])
 if errors:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(errors))
 for row,path,m in pending:
  write(path,m)
  if 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P10/P10-W02/manifest.json';write(target,manifest)
 maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W02'].update(status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W02');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 refs=dict(manifest=str(target.relative_to(ROOT)),matrix=str(a.matrix.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)),visual=str(a.visual.resolve().relative_to(ROOT)),browser_cells=sum(browsers.values()),road_browser_cells=60)
 for d in [state,cp]:d['road_selection_progress']={**refs,'status':'verified_in_scope'}
 state.update(active_unit_id='OG20',current_work_package_id='P10-W02',updated_at_utc=now,road_selection_evidence=refs)
 cp.update(current_task_id='P10-W02',next_safe_action=NEXT,updated_at_utc=now,road_selection_evidence=refs)
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(pending),reports=list(reports),browser_reports=browsers,browser_cells=sum(browsers.values()),scope=NOTE));print(json.dumps(dict(status='passed',evidence=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending),browser_cells=sum(browsers.values())),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  out=ROOT/'evidence/P10/road-selection-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');write(out/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise
