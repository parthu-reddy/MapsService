#!/usr/bin/env python3
"""Accept only current, complete search maps evidence; preserve prior proofs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',required=True,type=Path);ap.add_argument('--report',action='append',type=Path,default=[]);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--visual',required=True,type=Path);a=ap.parse_args()
 run=ROOT/'evidence/P11/ui-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.native,*a.report];browsers=[]
 while queue:
  p=queue.pop(0).resolve();key=str(p.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(p.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('input drift '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('inconsistent composition '+n)
   inputs[n]=h
  artifacts[key]=sha(p)
  for n,h in d['artifacts_sha256'].items():
   q=(p.parent/n).resolve()
   if sha(q)!=h:raise ValueError('artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  reports[key]=d
  if 'selection'in d and 'stats'in d:
   if any(d['stats'].get(n) for n in ['unexpected','skipped','flaky']):raise ValueError('incomplete browser '+key)
   browsers.append((key,d))
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for rel in [d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if rel:queue.append(ROOT/rel)
 native=reports[str(a.native.resolve().relative_to(ROOT))]
 if len(native['cases_passed'])!=15 or native['https_observations']<43:raise ValueError('native search inventory incomplete')
 search=[d for n,d in browsers if n.startswith('evidence/P11/search-browser/')]
 if len(search)!=2 or {d['selection']['base'] for d in search}!={'/','/maps-service/'} or any(d['stats']['expected']!=40 or d['selection']['kind']!='fresh_current_inventory' for d in search):raise ValueError('search matrix incomplete')
 for prefix,expected,count in [('evidence/P09/directions-browser/',40,2),('evidence/P06/map-runs/',60,2)]:
  found=[d for n,d in browsers if n.startswith(prefix)]
  if len(found)!=count or any(d['stats']['expected']!=expected for d in found):raise ValueError('missing affected browser matrix '+prefix)
 # Other required rendered inventories have independently pinned source reports.
 if not any(d.get('selection',{}).get('kind')=='full_foundation_inventory' and d.get('stats',{}).get('expected')==70 for d in reports.values()):raise ValueError('foundation inventory missing')
 if sum(d.get('stats',{}).get('expected',0) for n,d in browsers if n.startswith('evidence/P07/explorer-runs/'))!=80:raise ValueError('postal matrix missing')
 visual=json.loads(a.visual.read_text());artifacts[str(a.visual.resolve().relative_to(ROOT))]=sha(a.visual)
 if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('visual review missing')
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('visual artifact drift')
  artifacts[n]=h
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/release/resource drift')
 for n,h in json.loads((a.baseline/'hashes.json').read_text()).items():
  if n.endswith('.md') and sha(ROOT/n)!=h:raise ValueError('source original changed')
 note='Verified inactive English search maps UI slice: submit name/address/PIN/coordinate search, source-backed result/details selection, reverse and bounded POI discovery, checked release/geometry identity, exact chosen route endpoints, requested-versus-routed coordinates, cancellation/stale response fencing, style/retry reconstruction and explicit unavailable advanced autocomplete. Tiny self-authored fixtures only; source/full original scenario/private/physical-device/production acceptance remains open.'
 now=dt.datetime.now(dt.timezone.utc).isoformat();refresh=[]
 allowed={'apps/web/src/map/Workspace.tsx','apps/web/src/map/RoutePanel.tsx','apps/web/src/map/workspace.css','internal/discovery/native_integration_test.go','internal/discovery/handler.go','internal/discovery/store.go','internal/platform/database/native_integration_test.go','internal/platform/database/database_test.go','scripts/directions/browser.py','scripts/directions/probe.py','tests/e2e/serve-directions.mjs','tests/e2e/directions/routes.spec.ts'}
 context='Fresh search native/API/expanded-corpus inventories, 90 routing legality cases, search/directions/map/postal/foundation rendered matrices, database inventory and current CI/lifecycle/packaging verify this changed composition. Source originals and historical evidence remain preserved. UI additions and integration-only fixture hooks do not create new historical native, identity, source or production acceptance. The directions observer now captures after requestfinished/body download and waits for the next recorded response; original assertions and application budgets are unchanged. Both observer failures and exact source snapshots remain retained. Earlier routing proofs also retain and refresh the separately verified additive area migration test catalogue and English discovery composition; current database/native discovery and CI check those exact inputs.'
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()):raise ValueError('unverified predecessor drift '+wid+' '+str(set(drift)-allowed))
   for item in m['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('previous proof artifact changed')
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True);shutil.copyfile(p,backup)
   receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()}},'artifacts':[*m['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,p,updated))
 # Keep actual sources, fixture runtime bytes, failures and all commands reviewable.
 for n,h in list(inputs.items()):
  p=run/'source'/n
  if p.suffix=='.go':p=p.with_suffix('.go.snapshot')
  p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=sha(p)
 failed_route_dirs=[p for p in (ROOT/'evidence/P09/directions-browser').iterdir() if p.is_dir() and p.name>=a.baseline.name]
 for folder in [a.baseline,ROOT/'evidence/P11/ui-runs',ROOT/'evidence/P11/search-browser',ROOT/'evidence/P11/ui-capture-review',*failed_route_dirs]:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 for n,h in native['retained_files_sha256'].items():
  p=ROOT/native['runtime_directory']/n
  if sha(p)!=h:raise ValueError('retained native source changed')
  artifacts[str(p.relative_to(ROOT))]=h
 inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
 proof=dict(schema_version=1,id='P11-W05',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'Browser cancellation observes the owned HTTP boundary; existing native tests separately exercise database cancellation. Emulated mobile is not physical-device acceptance. No full original scenario passes, active release, public product mount or new human source request.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,p,m in refresh:write(p,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 dest=ROOT/'evidence/P11/P11-W05/manifest.json';write(dest,proof)
 for p,d in [(ROOT/'execution/STATE.json',state),(ROOT/'execution/CHECKPOINT.json',cp),(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)]:shutil.copyfile(p,run/p.name)
 row=state['work_packages']['P11-W05'];row.update(status='in_progress',note=note,evidence_path=str(dest.relative_to(ROOT)),evidence=[str(dest.relative_to(ROOT))],input_sha256=inputs,maps_implementation=dict(status='verified',scope=note,evidence_path=str(dest.relative_to(ROOT)),verified_at_utc=now),last_validated_at_utc=now)
 w=next(w for w in tracker['work_packages'] if w['id']=='P11-W05');w.update(status='in_progress',execution_note=note,maps_implementation=row['maps_implementation'],last_validated_at_utc=now)
 state['updated_at_utc']=now;cp['next_safe_action']='Continue P08-W02 canonical area geometry/coverage/geodesic validation, using the verified P08-W01 maps/schema slice and P04-W02 prerequisites. Search W05 maps UI is verified; full source/relevance/private/scenario/device/production acceptance remains open. Additional languages/source follow-up stay parked; identity remains deferred.'
 if state['work_packages'].get('P08-W02',{}).get('maps_implementation',{}).get('status')=='verified':
  cp['next_safe_action']='Continue P08-W03 drawing/editing/import/export and explicit repair preview after reading its exact prerequisites. P08-W02 and P11-W05 maps slices are verified; full original/source/device/private/production acceptance remains open. Source/language follow-up stays parked; identity remains deferred.'
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',proof=str(dest.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',evidence=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()
