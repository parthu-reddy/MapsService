#!/usr/bin/env python3
"""Record regional staging while preserving historical source/proof semantics."""
from pathlib import Path
import argparse,copy,datetime as dt,difflib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'));sys.path.insert(0,str(ROOT/'scripts/implementation'))
from audit_prerequisites import ObservedFiles
from review_maps_core import audit_manifest,supported
from fixture_diagnostics import stage_event
SCOPE='Regional inactive PostGIS staging verified: exact prepared/projection pins, bounded SQL chunks and atomic row/offset/prefix checkpoints, process-kill resume, fresh equivalence, completed retry reconciliation using the database checkpoint, incomplete-row isolation, input/storage quotas, invalid-geometry rollback, lock timeout and cancellation including completion, actual Bengaluru coordinates, exact database-restart payload/geometry and least-privilege checks under 256 MiB/one CPU. This is engineering candidate staging; original small-store limits remain. Native engine jobs/builds, source/national/operator admission, cartography/publication, India/device/production/full original/whole-unit gates remain open.'
HISTORY='Regional staging source continuation preserves exact prior manifests, source snapshots and reviewed diffs. Historical commands/results/architectures/scopes are retained, not re-executed or promoted; current scoped runtime/shared reports justify this continuation. Original scenario/work statuses and source/production gates remain unchanged.'
REVIEW={
'tools/phase0_contracts.py':'Preserve all evidence schema/path/digest checks while permitting the existing stat-keyed streaming hash observer.',
 'tools/validate_execution.py':'Reuse the existing ObservedFiles cache across proofs and enforce final stability; retain state/dependency/admission checks and the 240-second owner deadline.',
 'tests/contract/test_phase0_contracts.py':'Extend existing P00-T012 with cached/default invalid-proof equivalence, shared-byte hashing and changed-file refusal; retain original assertions.',
 'scripts/implementation/record_osm_staging.py':'Extend explicit reviewed-source inventory and retain current contract-tooling proof without rerunning unchanged application tests.',
 'scripts/implementation/finalize_osm_staging.py':'Retain timed-out command outputs and continue independent checks at the same 240-second bound.',
 'Makefile':'Add separate reusable regional PostGIS staging command; existing targets unchanged.',
'internal/platform/database/database_test.go':'Update independent installed forward-migration count from 26 to 27.',
'internal/platform/database/native_integration_test.go':'Update exact installed-migration expectations for additive migration 0027; retain transactional/cancellation/authority assertions.',
'docs/development/TELEMETRY.md':'Document regional staging safe finite stages, run correlation and classifications.',
'docs/development/COMMON-PITFALLS.md':'Record observed tiny fixture-count oracle recurrence and retained first failure.',
'PROGRESS.md':'Prepend verified regional staging checkpoint and next engine-job work without replacing prior results.',
'phased-plan/README.md':'Record regional staging continuation and preserve exact dependencies and limits.',
**{'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/'+n:'Record owning coverage/reuse/runtime decision, scoped verified results and remaining original acceptance.' for n in ['plan.md','checklist.md','validation.md','implementation.md']}}

def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','native','osm','shared','preservation']:ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--apply',action='store_true');a=ap.parse_args();base=a.baseline.resolve();before=json.loads((base/'baseline.json').read_text())
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P04/osm-staging-recording'/rid;out.mkdir(parents=True);files=ObservedFiles(ROOT);clock=time.monotonic();inputs={};artifacts={};reports={};originals={};published={}
 report=dict(status='failed',errors=[],scope=SCOPE,command=[sys.executable,*sys.argv],started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),production_ready=False,inputs_sha256={str(Path(__file__).relative_to(ROOT)):files.sha(str(Path(__file__).relative_to(ROOT)))})
 (out/'recorder.py.snapshot').write_bytes(Path(__file__).read_bytes())
 def rel(p):return str(p.resolve().relative_to(ROOT))
 def artifact(p,want=None):
  name=rel(p);h=files.sha(name)
  if want is not None and h!=want:raise ValueError('artifact drift '+name)
  artifacts[name]=h
 def accept(p):
  name=rel(p)
  if name in reports:return reports[name]
  d=json.loads(p.read_text())
  if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')):raise ValueError('unpassed report '+name)
  reports[name]=d;artifact(p)
  for n,h in d['inputs_sha256'].items():
   if files.sha(n)!=h or n in inputs and inputs[n]!=h:raise ValueError('current report input drift '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():artifact(p.parent/n,h)
  for child in d.get('reports',{}).values():accept(ROOT/child)
  if d.get('ci_evidence'):accept(ROOT/d['ci_evidence'])
  return d
 try:
  # Refuse changed baseline/originals and concurrent canonical edits before
  # walking expensive current reports, and before any writes.
  for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
   if files.sha(name)!=before['inputs_sha256'][name]:raise ValueError('original source changed '+name)
  state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
  for n,value in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:
   if value!=json.loads((base/'sources'/(n+'.snapshot')).read_text()):raise ValueError('concurrent tracking drift '+n)
  for group in ['work_packages','scenarios']:
   for row in state[group].values():
    if supported(row) and files.sha(row['evidence_path'])!=before['proofs_sha256'][row['evidence_path']]:raise ValueError('concurrent canonical drift')
  native,osm,shared=accept(a.native.resolve()),accept(a.osm.resolve()),accept(a.shared.resolve())
  if len(native['cases_passed'])!=7 or native['worker_memory_peak_bytes']>256<<20:raise ValueError('incomplete native staging inventory')
  if len(osm['cases_passed'])!=9 or osm['command_invocations']!=20:raise ValueError('incomplete small input regression')
  if set(shared['reports'])!={'database','ci','lifecycle','packaging'}:raise ValueError('wrong shared selection')
  if len(reports[shared['reports']['database']]['integration_cases_passed'])!=6:raise ValueError('incomplete migration native inventory')
  for name,count in [('lifecycle',8),('packaging',5)]:
   if len(reports[shared['reports'][name]]['cases_passed'])!=count:raise ValueError('incomplete shared inventory '+name)
  tooling_paths=sorted((ROOT/'evidence/P04/osm-stage-development/validation-tooling').glob('*/report.json'))
  if tooling_paths:
   tooling=accept(tooling_paths[-1])
   if len(tooling['commands'])!=2 or any(v['exit_code'] for v in tooling['commands']):raise ValueError('incomplete current validation-tooling contracts')
  preservation=accept(a.preservation.resolve())
  if not preservation['files'] or any(not r['preserved'] for r in preservation['files']):raise ValueError('source preservation refused')
  for name in [rel(Path(__file__)),'scripts/implementation/finalize_osm_staging.py','scripts/testing/audit_prerequisites.py','scripts/implementation/review_maps_core.py']:
   inputs[name]=files.sha(name)
  for folder in ['phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/HumanResponsibility']:
   for p in (ROOT/folder).rglob('*'):
    if p.is_file():inputs[rel(p)]=files.sha(rel(p))
  artifact(base/'baseline.json')
  for folder in ['osm-stage-development','osm-staging-runs']:
   for p in (ROOT/'evidence/P04'/folder).rglob('*'):
    if p.is_file() and a.native.resolve().parent not in p.parents:artifact(p)
  for p in (ROOT/'evidence/P04/osm-input-runs').glob('*/report.json'):
   if p.parent.name < before['run_id'] or p.resolve()==a.osm.resolve():continue
   old=json.loads(p.read_text());artifact(p)
   for n,h in old['artifacts_sha256'].items():artifact(p.parent/n,h)
  for p in (ROOT/'evidence/P04/osm-staging-recording').glob('*/report.json'):
   if p.parent==out:continue
   previous=json.loads(p.read_text());artifact(p)
   for n,h in previous.get('artifacts_sha256',{}).items():artifact(p.parent/n,h)
  for p in (ROOT/'evidence/P04/osm-staging-final-checks/20261025T133550.427183Z').rglob('*'):
   if p.is_file():artifact(p)
  reviewed={}
  for n,oldhash in before['inputs_sha256'].items():
   current=files.sha(n)
   if current==oldhash:continue
   if n not in REVIEW:raise ValueError('unreviewed baseline delta '+n)
   snapshot=base/'sources'/(n+'.snapshot');artifact(snapshot,oldhash)
   diff=out/'diffs'/(n+'.diff');diff.parent.mkdir(parents=True,exist_ok=True)
   diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' before',tofile=n+' after')));artifact(diff)
   reviewed[n]=dict(before=oldhash,after=current,snapshot=rel(snapshot),review=REVIEW[n],diff=rel(diff))
  historic={}
  name='docs/development/COMMON-PITFALLS.md'
  variants=[
   ('4742566696890a76c4ca0efbdc8fd4b7a4bce85e64812bf762c8c406d4b4c1a2','COMMON-PITFALLS.md.snapshot','Preserve the exact preceding canonical common-index version before the separate city-preview CP-010 note.'),
   ('9a47bd9e328731da118b45d4af0b86408f056ffbef94b83f726f302140d155ef','COMMON-PITFALLS-9a47.md.snapshot','Preserve the first staging recording common-index version before the separate OG03 address-preview CP-009 note present in the integrity baseline.')]
  for oldhash,filename,reason in variants:
   snapshot=ROOT/'evidence/P04/osm-stage-development/historical-common'/filename;artifact(snapshot,oldhash)
   diff=out/'diffs'/('historical-COMMON-'+oldhash[:8]+'.md.diff');diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True),(ROOT/name).read_text().splitlines(True),fromfile='exact prior canonical',tofile='current common index')));artifact(diff)
   historic[(name,oldhash)]=dict(before=oldhash,after=files.sha(name),snapshot=rel(snapshot),diff=rel(diff),review=reason+' Exact old bytes are reconstructed only from immutable snapshots and recorded diffs, requiring their declared SHA-256. Current notes and historical runtime/scenario meanings remain unchanged.')
  closure={**inputs,**{n:v['after'] for n,v in reviewed.items()}}
  pending=[]
  for group in ['work_packages','scenarios']:
   for wid,row in state[group].items():
    if not supported(row):continue
    p=ROOT/row['evidence_path'];m=json.loads(p.read_text());delta={n:dict(before=h,after=files.sha(n)) for n,h in m['inputs_sha256'].items() if files.sha(n)!=h}
    chosen={}
    for n,d in delta.items():
     review=reviewed.get(n)
     if review is None or review['before']!=d['before']:review=historic.get((n,d['before']))
     if review is None or review['after']!=d['after']:raise ValueError('unreviewed canonical delta '+n)
     chosen[n]=review
    if not delta and wid not in ['P04-W04','P04-W05']:continue
    old=base/'proofs'/row['evidence_path'];artifact(old,files.sha(row['evidence_path']))
    receipt=out/(wid+'.json');write(receipt,dict(scope=HISTORY,changes=delta,source_review=chosen,previous_manifest=rel(old),current_reports=list(reports),historical_commands_reexecuted=False));artifact(receipt)
    updated=copy.deepcopy(m);updated['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();updated['inputs_sha256'].update(closure)
    updated['artifacts']=[dict(path=chosen[v['path']]['snapshot'],sha256=v['sha256']) if v['path'] in delta and v['sha256']==chosen[v['path']]['before'] else v for v in updated['artifacts']]
    updated['artifacts'].extend([dict(path=r['snapshot'],sha256=r['before']) for r in chosen.values()]);updated['artifacts'].extend([dict(path=rel(old),sha256=files.sha(rel(old))),dict(path=rel(receipt),sha256=files.sha(rel(receipt)))]);updated['limitations'].append(HISTORY)
    if wid in ['P04-W04','P04-W05']:
     updated['scope']=updated['scope'] if SCOPE in updated['scope'] else updated['scope']+' '+SCOPE;updated['command']=report['command'];updated['inputs_sha256'].update(inputs);updated['artifacts']=[dict(path=n,sha256=h) for n,h in sorted({**{v['path']:v['sha256'] for v in updated['artifacts']},**artifacts}.items())];updated['limitations'].append(SCOPE)
    pending.append((group,wid,row,p,updated))
  for number,(_,wid,_,_,m) in enumerate(pending,1):
   if issues:=audit_manifest(files,m):raise ValueError(wid+': '+str(issues))
   if number%25==0:stage_event(out,rid,'canonical_closures','progress',operation='osm_staging_recording',proofs_checked=number,elapsed_seconds=time.monotonic()-clock)
  if issues:=files.stable_errors():raise ValueError('unstable preflight '+str(issues))
  ref=dict(status='verified',scope=SCOPE,native=rel(a.native),osm=rel(a.osm),shared=rel(a.shared),preservation=rel(a.preservation),recording=rel(out/'report.json'))
  if a.apply:
   for _,_,row,p,m in pending:
    originals[p]=p.read_bytes();write(p,m);published[p]=p.read_bytes()
    if 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
   now=dt.datetime.now(dt.timezone.utc).isoformat();state['updated_at_utc']=cp['updated_at_utc']=now
   state['osm_regional_staging']=cp['osm_regional_staging']=ref
   for wid in ['P04-W04','P04-W05']:
    state['work_packages'][wid]['osm_regional_staging']=ref;state['work_packages'][wid]['last_validated_at_utc']=now
    work=next(w for w in tracker['work_packages'] if w['id']==wid);work['osm_regional_staging']=ref;work['last_validated_at_utc']=now
   cp['next_safe_action']='Continue P04-W04/W05 with resumable native engine build jobs under measured regional budgets. Regional reference-complete PBF preparation, disk-backed owned-feature projection and inactive PostGIS staging are verified in bounded engineering scope. National source use/build requires admission and the measured operator gate. Coastline/full basemap, national tiles/search/graphs, publication, India/device/production/full original/whole-unit acceptance remain open. Source follow-up and identity/private work remain deferred; no immediate upload required.'
   for n,value in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:
    p=ROOT/n;originals[p]=p.read_bytes();write(p,value);published[p]=p.read_bytes()
  report.update(status='passed' if a.apply else 'prepared_without_writes',continued_proofs=len(pending),reports=list(reports),inputs_sha256=inputs)
 except (Exception,KeyboardInterrupt) as e:
  report['errors'].append(type(e).__name__+': '+str(e))
  for p in reversed(list(published)):
   if p.read_bytes()==published[p]:p.write_bytes(originals[p])
 report.update(elapsed_seconds=time.monotonic()-clock,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
 write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=rel(out/'report.json'),continued_proofs=report.get('continued_proofs'),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
