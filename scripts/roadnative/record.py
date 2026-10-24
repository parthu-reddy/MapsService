#!/usr/bin/env python3
"""Compose current native-road proof with versioned, exact predecessor continuations."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
CACHE={}
def sha(p):
 p=p.resolve();s=p.stat();key=(str(p),s.st_size,s.st_mtime_ns)
 if key not in CACHE:CACHE[key]=hashlib.sha256(p.read_bytes()).hexdigest()
 return CACHE[key]
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
NOTE='Verified P10-W02 native-road bridge supporting maps slice: bounded full curved native polylines and explicit opposite-edge/durable-road groups; exact graph/profile/source/way/direction pins; strict JSON/protobuf path and geometry agreement; native float32 partial fractions converted to canonical millionths with collapsed-interval refusal; reverse and large-ID preservation. Real routing-owned native-catalogue storage, exact interval matching and database/process restart pass. Legacy straight catalogues keep their bytes. Rendered explicit road selection, general catalogue enumeration/one-way/loop forms, saved-path UI/native enrichment/control/release composition, full original/source/India/operator/device/production acceptance remain open.'
CONTEXT='P10-W02 adds an unmounted native-road adapter, optional bounded curve geometry, locked generated Valhalla 3.9.1 protobuf bindings and the already pinned protobuf Go dependency. Legacy nil-shape canonical bytes/matching remain unchanged. The native-road fixture hook adds real-engine catalogue/fraction persistence and restart proof without changing installed migrations or service mounts. Current focused native/road/restart and required database/CI/permission/control/metadata/area/lifecycle/packaging regressions verify the changed compiled inputs. Previous proof bytes and exact source diffs remain versioned; browser assertions retain their original historical scope and are not newly accepted.'
NEXT='Continue P10-W02 / OG20 rendered explicit road selection on the verified native catalogue/fraction bridge, using exact P10-W01/P02-W05/P09-W04 maps prerequisites and existing maps UI automation. Native bridge engineering is verified; full OG20/original scenarios and general source/native topology acceptance stay open. Keep identity/session and source/language/corpus follow-up deferred. Preserve native/proof history, uploads and active resources/releases. At idle work/phase boundaries use scripts/maintenance/cleanup.py --docker when needed under the recorded allowlist; no global prune.'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','native','roads','regressions','bounds']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();base=a.baseline.resolve();out=ROOT/'evidence/P10/native-road-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 inputs={};artifacts={};reports={}
 def accept(p):
  p=p.resolve();rel=str(p.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(p.read_text())
  if not success(d):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(p)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Current-input drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Input skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   q=(p.parent/n).resolve();q.relative_to(ROOT)
   if sha(q)!=h:raise ValueError('Artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  for child in d.get('reports',{}).values():accept(ROOT/child)
  return d
 native=accept(a.native);roads=accept(a.roads);reg=accept(a.regressions);accept(a.bounds)
 if roads.get('native_bridge_results')!=str((a.native.resolve().parent/'results').relative_to(ROOT)):raise ValueError('Durable proof consumes another native run')
 if 'NativeCurvedCatalogPersistenceAndExactPathMatch' not in roads.get('integration_cases_passed',[]) or not roads.get('restart_recovery_passed'):raise ValueError('Missing actual native catalogue persistence/restart')
 if set(reg['reports'])!={'database','ci','permissions','controls','metadata','areas','lifecycle','packaging'}:raise ValueError('Missing affected regression inventory')
 for n,h in native['candidate_files_sha256'].items():
  q=ROOT/native['runtime_directory']/n
  if sha(q)!=h:raise ValueError('Native candidate drift '+n)
  artifacts[str(q.relative_to(ROOT))]=h
 for n,h in roads['binary_sha256'].items():
  q=ROOT/'.tools/P10/roads'/roads['run_id']/n
  if sha(q)!=h:raise ValueError('Road binary drift')
  artifacts[str(q.relative_to(ROOT))]=h
 now=dt.datetime.now(dt.timezone.utc).isoformat();state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());baseline=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource change')
 for n,h in baseline['preserved_uploads_supplement'].items():
  if sha(ROOT/n)!=h:raise ValueError('Upload/supplement drift '+n)
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 changed={'go.mod','go.sum','internal/roads/catalog.go','internal/roads/native_integration_test.go','scripts/implementation/probe_roads.py'}
 def previous(n):return base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
 for n in changed:
  if sha(previous(n))!=baseline['inputs_sha256'][n]:raise ValueError('Wrong baseline '+n)
  p=out/'diffs'/(n+'.diff');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(difflib.unified_diff(previous(n).read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(p.relative_to(ROOT))]=sha(p)
 additions={
  'internal/roads/':['internal/roads/curve_test.go','internal/roads/native_bridge_integration_test.go'],
  'internal/routinggraph/':['internal/routinggraph/road_catalog.go','internal/routinggraph/road_catalog_test.go',*[str(p.relative_to(ROOT)) for p in (ROOT/'internal/nativevalhalla').rglob('*') if p.is_file()]],
 }
 pending=[]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-changed:raise ValueError('Unreviewed change '+wid+str(set(drift)-changed))
   extra={n:sha(ROOT/n) for prefix,names in additions.items() if any(k.startswith(prefix) for k in m['inputs_sha256']) for n in names if n not in m['inputs_sha256']}
   if not drift and not extra:continue
   for n,v in drift.items():
    if sha(previous(n))!=v['before'] or inputs.get(n)!=v['after']:raise ValueError('Unverified exact source change '+wid+' '+n)
   for n,h in extra.items():
    if inputs.get(n)!=h:raise ValueError('Missing compiled dependency evidence '+n)
   kept=[]
   for v in m['artifacts']:
    if sha(ROOT/v['path'])!=v['sha256']:
     n=v['path']
     if n not in changed or sha(previous(n))!=v['sha256']:raise ValueError('Historical artifact changed '+n)
     v=dict(path=str(previous(n).relative_to(ROOT)),sha256=v['sha256'])
    kept.append(v)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_compiled_closure=extra,scope=CONTEXT,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,*[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]],'limitations':[*m['limitations'],CONTEXT]}
   pending.append((row,p,updated))
 # Include every previous W02 artifact/scope in the new proof as history.
 prior=base/'proofs/evidence/P10/P10-W02/manifest.json';prior_doc=json.loads(prior.read_text())
 for v in prior_doc['artifacts']:
  q=ROOT/v['path']
  if sha(q)!=v['sha256']:
   if v['path'] not in changed or sha(previous(v['path']))!=v['sha256']:raise ValueError('Old W02 artifact drift')
   q=previous(v['path'])
  artifacts[str(q.relative_to(ROOT))]=v['sha256']
 for folder in ['scripts/roadnative','scripts/maintenance','tests/maintenance']:
  for p in (ROOT/folder).glob('*.py'):inputs[str(p.relative_to(ROOT))]=sha(p)
 for n in ['AGENTS.md','docs/development/CLEANUP.md','docs/development/NATIVE-ROAD-BRIDGE.md']:inputs[n]=sha(ROOT/n)
 for n,h in inputs.items():
  if n.startswith(('internal/roads/','internal/roadnative/','internal/routinggraph/','internal/nativevalhalla/','scripts/roadnative/','scripts/maintenance/')):
   q=out/'source'/(n+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,q);artifacts[str(q.relative_to(ROOT))]=h
 for folder in [base,ROOT/'evidence/P10/native-road-runs',ROOT/'evidence/P10/road-regressions',ROOT/'evidence/P10/native-road-ci-diagnostics',ROOT/'evidence/P03/ci-runs/20261023T020757.333722Z',ROOT/'evidence/P05/permission-runs/20261023T021757.664004Z',ROOT/'evidence/P03/lifecycle-commands/20261023T022323.840555Z',ROOT/'evidence/P03/lifecycle-commands/20261023T022327.886586Z',ROOT/'evidence/maintenance/cleanup-audit',ROOT/'evidence/maintenance/cleanup-runs']:
  for p in folder.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 # First failed durable seed remains distinct from current native success.
 failed=ROOT/'evidence/P10/road-runs/20261023T020011.315047Z'
 for p in failed.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 manifest=dict(schema_version=1,id='P10-W02',status='passed',scope=NOTE,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[NOTE,CONTEXT,'The observed native graph is tiny self-authored OSM. Explicit grouping is engineering operator configuration, not an admitted source identity or rendered selection. Historical 920 browser checks retain their scope; no browser flow changed or was freshly accepted. Original scenarios and whole-unit lessons remain open.'])
 if errors:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(errors))
 for row,p,m in pending:write(p,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P10/P10-W02/manifest.json';write(target,manifest)
 maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W02'].update(status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W02');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 refs=dict(manifest=str(target.relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),roads=str(a.roads.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)))
 state.update(active_unit_id='OG20',current_work_package_id='P10-W02',updated_at_utc=now,native_road_bridge_evidence=refs)
 cp.update(current_task_id='P10-W02',updated_at_utc=now,next_safe_action=NEXT,native_road_bridge_evidence=refs)
 for d in [state,cp]:d['maintenance_cleanup']=dict(command='python3 scripts/maintenance/cleanup.py --docker',apply_command='python3 scripts/maintenance/cleanup.py --apply --docker',receipt='evidence/maintenance/cleanup-runs/20261023T014716.513580Z/report.json',latest_audit='evidence/maintenance/cleanup-runs/20261023T023220.781709Z/report.json',policy='On-demand at idle work/phase boundaries when needed; evidence/source/active resources/pinned tools/other projects preserved; no global prune. Fresh 1.2 GB Go cache remains useful after verification; no old eligible Docker fixture remained at the final audit.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(pending),reports=list(reports),scope=NOTE));print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  out=ROOT/'evidence/P10/native-road-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');write(out/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise
