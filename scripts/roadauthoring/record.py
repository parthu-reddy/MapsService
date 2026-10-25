#!/usr/bin/env python3
"""Record bounded road authoring with exact historical proof continuations."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import Files,audit_manifest,supported
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from regress import binary_paths
FILES=Files(ROOT)
NOTE=('Verified opt-in P10-W03 road-section metadata create/complete replacement, exact raw values, '
      'immutable history/change reasons and separate publisher approval/withdrawal. The existing generic '
      'editor/transport is shared with spatial records while routing owns road persistence and authority. '
      'Current section revision, durable road access and exact configured native catalogue guard editor '
      'writes/reads; content edits return to private draft. Strong preconditions, exact-command lost-reply '
      'recovery, selection-change fencing and real database/process restart pass in tiny owned fixed-principal '
      'fixtures. Safe correlated dependency/stage diagnostics pass native telemetry privacy and fixture logging checks. '
      'Routing templates remain explicitly unavailable. Product routes remain unmounted. '
      'Full original/authenticated/source/India/device/operator/production acceptance remains open.')
CONTEXT=('Scoped road-authoring continuation with pre-edit source snapshots, current affected selector '
         'and area-editor browser matrices, road/native/restart, database/domain/CI/lifecycle/packaging proof. '
         'Historical shared browser matrices retain their original scope; source continuations are not '
         'new historical executions or full scenario acceptance. Exact unchanged prerequisites alone may '
         'be reused. Original sources, scenario statuses, uploads, active resources/releases and independent '
         'work remain preserved.')
NEXT=('Continue P10-W03 / OG19 road-authoring fault/authority breadth: current-section mutation/revoke '
      'barriers, single-transaction road listing with small-pool/concurrent-list verification, bounded list/history pagination, explicit stale-editor comparison and road '
      'template ownership/admission design. Reuse current native/selector/area editor proof and inspect '
      'coverage/runtime first. Keep product mounts, identity/session and source/corpus/language deferred; '
      'full original/source/India/operator/device/production acceptance remains open.')
def sha(p):return FILES.sha(str(p.resolve().relative_to(ROOT)))
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=True,**(dict(separators=(',',':')) if p.name=='manifest.json' else dict(indent=2)))+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--verification',type=Path)
 ap.add_argument('--telemetry',required=True,type=Path)
 ap.add_argument('--logging',required=True,type=Path,help='Retained logging-gates report; its independent logging-unit command must pass')
 for n in ['baseline','matrix','area-root','area-subpath','regressions','visual']:ap.add_argument('--'+n,required=True,type=Path)
 a=ap.parse_args();base=a.baseline.resolve();out=ROOT/'evidence/P10/road-authoring-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 baseline=json.loads((base/'baseline.json').read_text());inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};artifacts={};reports={};browsers={};writes_started=False
 def accept(path):
  path=path.resolve();rel=str(path.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(path.read_text())
  if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(path)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h or n in inputs and inputs[n]!=h:raise ValueError('Input drift '+rel+' '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   p=(path.parent/n).resolve()
   if sha(p)!=h:raise ValueError('Artifact drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  binaries=binary_paths(path,d)
  if path.parent.parent.name in {'editor-browser-runs','workflow-runs','compatibility-runs'}:
   binaries.update({ROOT/'.tools/P10/editor-browser'/d['run_id']/n:h for n,h in d.get('binary_sha256',{}).items()})
  for p,h in binaries.items():
   if sha(p)!=h:raise ValueError('Binary drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  if 'stats' in d:
   if any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser '+rel)
   browsers[rel]=d['stats']['expected']
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for n in [d.get('browser_report'),d.get('ci_evidence'),*d.get('browser_reports',[]),*nested.values()]:
   if n:accept(ROOT/(n if n.endswith('/report.json') else n+'/report.json'))
  return d
 try:
  matrix=accept(a.matrix);reg=accept(a.regressions);accept(a.telemetry)
  logging=json.loads(a.logging.read_text())
  if not any(c.get('name')=='logging-unit' and c.get('exit_code')==0 for c in logging['commands']):raise ValueError('Logging unit gate did not pass')
  for n in ['scripts/implementation/fixture_diagnostics.py','tests/technology/test_fixture_diagnostics.py']:
   h=logging['inputs_sha256'][n]
   if sha(ROOT/n)!=h:raise ValueError('Logging unit input drift '+n)
   inputs[n]=h
  artifacts[str(a.logging.resolve().relative_to(ROOT))]=sha(a.logging)
  for n,h in logging['artifacts_sha256'].items():
   p=a.logging.parent/n
   if sha(p)!=h:raise ValueError('Logging artifact drift '+n)
   artifacts[str(p.resolve().relative_to(ROOT))]=h
  if a.verification:accept(a.verification)
  if set(matrix['reports'])!={'root','subpath'}:raise ValueError('Missing road prefixes')
  for n in matrix['reports'].values():
   d=reports[n];child=reports[d['browser_report']]
   if not d.get('restart_recovery_passed') or len(d['integration_cases_passed'])<25 or child['stats']['expected']!=40 or len(child['selection']['projects'])!=5:raise ValueError('Missing road/native/browser/restart gate')
  for p in [a.area_root,a.area_subpath]:
   d=accept(p);child=reports[d['browser_report']]
   if child['stats']['expected']!=45 or len(child['selection']['projects'])!=5:raise ValueError('Missing affected area editor matrix')
  for n in ['database','permissions','controls','metadata','roads','areas','saved-native','workflow-root','workflow-subpath','lifecycle','ci','packaging']:
   if n not in reg['reports']:raise ValueError('Missing regression '+n)
  visual=json.loads(a.visual.read_text())
  if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('Missing visual review')
  artifacts[str(a.visual.resolve().relative_to(ROOT))]=sha(a.visual)
  for n,h in visual['artifacts_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Visual drift '+n)
   artifacts[n]=h
  state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());preserved=json.loads((base/'preservation.json').read_text())
  if {k:v['status'] for k,v in state['scenarios'].items()}!=preserved['scenario_statuses'] or cp['active_release']!=preserved['active_release'] or cp['active_resources']!=preserved['active_resources']:raise ValueError('Scenario/resource/release drift')
  for n,h in {**preserved['inputs_sha256'],**preserved['uploads_sha256']}.items():
   if sha(ROOT/n)!=h:raise ValueError('Source/upload drift '+n)
  started=min(reports[n]['started_at_utc'] for n in matrix['reports'].values())
  if dt.datetime.fromisoformat(started).utcoffset()!=dt.timedelta(0):raise ValueError('Non UTC start')
  now=dt.datetime.now(dt.timezone.utc).isoformat();pending=[]
  def previous(n,h):
   p=base/'baseline'/(n+'.snapshot')
   if not p.is_file() or sha(p)!=h:raise ValueError('Missing exact prior source '+n)
   return p
  for group in ['work_packages','scenarios']:
   for wid,row in state[group].items():
    if not supported(row) or not row.get('evidence_path'):continue
    p=ROOT/row['evidence_path'];m=json.loads(p.read_text())
    if sha(p)!=baseline['proofs_sha256'][row['evidence_path']]:raise ValueError('Prior proof changed '+wid)
    drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
    extra={}
    for folder in ['internal/metadata/','internal/roads/','internal/access/','internal/platform/database/','internal/areas/','internal/platform/httpapi/']:
     if 'scripts/dev/ci.py' in m['inputs_sha256'] or any(n.startswith(folder) for n in m['inputs_sha256']):extra.update({n:h for n,h in inputs.items() if n.startswith(folder) and n.endswith(('.go','.sql')) and n not in m['inputs_sha256']})
    if any(n in m['inputs_sha256'] for n in ['scripts/implementation/probe_permissions.py','scripts/implementation/probe_controls.py']):extra['scripts/implementation/fixture_diagnostics.py']=inputs['scripts/implementation/fixture_diagnostics.py']
    if not drift and not extra:continue
    for n,v in drift.items():
     old=previous(n,v['before'])
     if inputs.get(n)!=v['after']:
      if n not in {'AGENTS.md','docs/development/COMMON-PITFALLS.md','docs/development/METADATA-EDITOR.md','scripts/roadselection/matrix.py'}:raise ValueError('Untested changed input '+n)
      inputs[n]=v['after']
     diff=out/'diffs'/(n+'.diff')
     if not diff.exists():diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
    kept=[]
    for item in m['artifacts']:
     q=ROOT/item['path']
     if sha(q)!=item['sha256']:q=previous(item['path'],item['sha256'])
     kept.append(dict(path=str(q.relative_to(ROOT)),sha256=item['sha256']))
    backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,backup)
    receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=extra,scope=CONTEXT,reports=list(reports)))
    updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,*[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]],'limitations':[*m['limitations'],CONTEXT]}
    if errors:=audit_manifest(FILES,updated):raise ValueError(wid+str(errors))
    pending.append((group,row,p,updated))
  prior=base/'proofs/evidence/P10/P10-W03/manifest.json';artifacts[str(prior.relative_to(ROOT))]=sha(prior)
  for item in json.loads(prior.read_text())['artifacts']:
   p=ROOT/item['path']
   if sha(p)!=item['sha256']:p=previous(item['path'],item['sha256'])
   artifacts[str(p.relative_to(ROOT))]=item['sha256']
  retained=json.loads((base/'retained-attempts.json').read_text())
  for n,h in retained['artifacts_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Retained failure drift '+n)
   artifacts[n]=h
  for p in base.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
  for p in [ROOT/'AGENTS.md',ROOT/'docs/testing/AUTOMATION.md',ROOT/'docs/development/METADATA-EDITOR.md',ROOT/'docs/development/COMMON-PITFALLS.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
  if sha(Path(__file__))!=inputs[str(Path(__file__).relative_to(ROOT))]:raise ValueError('Recorder drift')
  manifest=dict(schema_version=1,id='P10-W03',status='passed',scope=NOTE,command=[sys.executable,*sys.argv],started_at_utc=started,finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[NOTE,CONTEXT])
  if errors:=audit_manifest(FILES,manifest):raise ValueError(str(errors))
  writes_started=True
  for group,row,p,m in pending:
   write(p,m)
   if group=='work_packages' or 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
  target=ROOT/'evidence/P10/P10-W03/manifest.json';write(target,manifest);maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
  state['work_packages']['P10-W03'].update(status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),input_sha256=inputs,maps_implementation=maps)
  row=next(w for w in tracker['work_packages'] if w['id']=='P10-W03');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
  refs=dict(manifest=str(target.relative_to(ROOT)),matrix=str(a.matrix.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)),area_root=str(a.area_root.resolve().relative_to(ROOT)),area_subpath=str(a.area_subpath.resolve().relative_to(ROOT)),visual=str(a.visual.resolve().relative_to(ROOT)))
  state.update(active_unit_id='OG19',current_work_package_id='P10-W03',updated_at_utc=now,road_authoring_evidence=refs);cp.update(current_task_id='P10-W03',updated_at_utc=now,next_safe_action=NEXT,road_authoring_evidence=refs)
  state['work_packages']['P10-W03']['road_authoring_continuation']=maps
  row['road_authoring_continuation']=maps
  cp['failed_checks']=[n for n in cp['failed_checks'] if not n.startswith('P10-W03 current acceptance pending:')]
  write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
  write(out/'receipt.json',dict(status='passed',scope=NOTE,reports=list(reports),refreshed_predecessor_proofs=len(pending),browser_executions=sum(browsers.values()),browser_counts=browsers,limitations=CONTEXT));print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),browser_executions=sum(browsers.values()),refreshed=len(pending))))
 except Exception as e:
  shutil.copyfile(__file__,out/'recorder.py.snapshot');write(out/'failure.json',dict(status='failed',error=type(e).__name__+': '+str(e),canonical_writes_started=writes_started));raise
if __name__=='__main__':main()
