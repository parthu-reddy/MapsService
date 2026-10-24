#!/usr/bin/env python3
"""Bind new imported dependencies and audit scoped proof and preserved state."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);a=ap.parse_args()
 run=ROOT/'evidence/P11/ui-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());proof=json.loads((ROOT/'evidence/P11/P11-W05/manifest.json').read_text());errors=[];bound=[]
 if failures:=evidence_errors(ROOT,proof,proof['inputs_sha256']):raise ValueError(str(failures))
 # Historical UI compositions now import these files. Bind the closure to the
 # fresh W05 source proof; this is no additional historical native acceptance.
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];d=json.loads(p.read_text());names=[]
   if any(n in d['inputs_sha256'] for n in ['apps/web/src/map/Workspace.tsx','apps/web/src/map/RoutePanel.tsx']):names+=['apps/web/src/map/SearchPanel.tsx','apps/web/src/map/discovery.ts']
   if 'internal/discovery/native_integration_test.go'in d['inputs_sha256']:names+=['internal/discovery/browser_native_integration_test.go']
   additions={n:sha(ROOT/n) for n in names if n not in d['inputs_sha256']}
   if not additions:continue
   if any(proof['inputs_sha256'].get(n)!=h for n,h in additions.items()):raise ValueError('dependency not covered by W05 '+wid)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True);shutil.copyfile(p,backup)
   receipt=run/(wid+'-dependencies.json');write(receipt,dict(added_inputs_sha256=additions,previous_manifest=str(backup.relative_to(ROOT)),current_scope_proof='evidence/P11/P11-W05/manifest.json',scope='Imported UI and test-fixture dependency closure is bound to the fresh W05 native/browser/regression composition. Preserve original historical scope and artifacts; no new historical engine, identity, source or production pass.'))
   d['inputs_sha256'].update(additions);d['artifacts'] += [dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]
   if failures:=evidence_errors(ROOT,d,d['inputs_sha256']):raise ValueError(wid+str(failures))
   write(p,d);row['input_sha256']=d['inputs_sha256'];bound.append(wid)
 for p in [ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json']:shutil.copyfile(p,run/p.name)
 if state['work_packages'].get('P08-W02',{}).get('maps_implementation',{}).get('status')=='verified':
  cp['next_safe_action']='Continue P08-W03 area drawing/editing/import/export and explicit repair preview, after its owning prerequisites and validation are read. The independent P08-W02 maps geometry slice and P11-W05 search maps UI are verified. Source/language follow-up stays parked; identity remains deferred; original full acceptance stays open.'
 state['search_ui_final_integrity_evidence']=cp['search_ui_final_integrity_evidence']=str((run/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 commands=[]
 for name,argv in [('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:
  at=dt.datetime.now(dt.timezone.utc).isoformat();p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180)
  (run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode,started_at_utc=at))
  if p.returncode:errors.append(name+' failed; retained output')
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 preserved=dict(scenario_statuses=all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],source_originals=all(sha(ROOT/n)==h for n,h in json.loads((a.baseline/'hashes.json').read_text()).items() if n.endswith('.md')))
 if not all(preserved.values()):errors.append('preservation check failed')
 for wid in ['P11-W02','P11-W03','P11-W04','P11-W05','P08-W01','P08-W02']:
  p=ROOT/'evidence'/wid[:3]/wid/'manifest.json';d=json.loads(p.read_text());errors += [wid+': '+v for v in evidence_errors(ROOT,d,d['inputs_sha256'])]
 inputs=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',*list((ROOT/'phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs').glob('*.md'))]
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,dependency_closure_bound=bound,inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
 write(run/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
