#!/usr/bin/env python3
"""Record verified local bootstrap/scaffold packages, preserving incomplete phases."""
from pathlib import Path
import datetime,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 proofpath=ROOT/'evidence/P03/foundation-runs/20261019T103117.086408Z/report.json';proof=json.loads(proofpath.read_text())
 if proof['outcome']!='passed_local_foundation' or proof['errors']:raise ValueError('Actual foundation run must pass')
 for name,value in proof['inputs_sha256'].items():
  if sha(ROOT/name)!=value:raise ValueError('Changed foundation input '+name)
 for name,value in proof['artifacts_sha256'].items():
  if sha(proofpath.parent/name)!=value:raise ValueError('Changed foundation artifact '+name)
 trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());byid={r['id']:r for r in tracker['work_packages']}
 bootpaths=['scripts/dev/bootstrap.py','.gitignore','.editorconfig','.gitattributes','config/toolchain/foundation.json','config/technology/P02-candidates.json','go.mod','apps/web/package.json','apps/web/package-lock.json','tools/api-types/package.json','tools/api-types/package-lock.json','Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']
 for wid in ['P03-W01','P03-W02']:
  for dep in byid[wid]['dependencies']:
   if byid[dep]['status']!='locally_verified':raise ValueError('Unaccepted predecessor '+dep)
  target=ROOT/byid[wid]['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():raise ValueError('Existing canonical proof: preserve/version explicitly before refresh')
  inputs={name:sha(ROOT/name) for name in bootpaths} if wid=='P03-W01' else dict(proof['inputs_sha256'])
  inputs['scripts/implementation/accept_foundation.py']=sha(Path(__file__));inputs[str(proofpath.relative_to(ROOT))]=sha(proofpath)
  manifest={'schema_version':1,'id':wid,'status':'passed','scope':'Local '+('repository/bootstrap/formatting/lock preservation' if wid=='P03-W01' else 'first-party Go HTTP service scaffold and typed React/TypeScript contract/client build')+' acceptance; complete P03/map/source/deployment acceptance remains open','command':['python3','scripts/implementation/run_foundation_checks.py'],'started_at_utc':proof['started_at_utc'],'finished_at_utc':proof['finished_at_utc'],'inputs_sha256':inputs,'artifacts':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in proofpath.parent.iterdir() if p.is_file()],'limitations':['No Compose/DB/cache/migration/CI/deployment acceptance yet; their owning work packages remain open.','Browser interaction attempt blocked by local browser-use setting; built UI is not browser-accepted.','No active postal data release, routing graph, authentication or production-ready map claimed.']}
  issues=evidence_errors(ROOT,manifest,inputs)
  if issues:raise ValueError(str(issues))
  target.write_text(json.dumps(manifest,indent=2)+'\n');byid[wid]['status']='locally_verified';state['work_packages'][wid]={'id':wid,'status':'locally_verified','input_sha256':inputs,'evidence':[str(target.relative_to(ROOT)),str(proofpath.relative_to(ROOT))],'evidence_path':str(target.relative_to(ROOT)),'implementation_completed_at_utc':proof['finished_at_utc']}
  for cid in (['P03-T003'] if wid.endswith('01') else ['P03-T004']):
   dest=ROOT/'evidence/P03/scenarios'/cid/'manifest.json';dest.parent.mkdir(parents=True,exist_ok=True);scenario={**manifest,'id':cid};dest.write_text(json.dumps(scenario,indent=2)+'\n');state['scenarios'][cid]={'status':'passed','scope':'engineering_foundation' if wid.endswith('01') else 'first_party_http_contract','evidence_path':str(dest.relative_to(ROOT)),'run_id':proof['run_id']}
 state.update(active_unit_id='OG04',current_work_package_id='P03-W03',updated_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),application_service_tests_executed=proof['go_test_top_level_methods_passed'],application_http_responses_validated=proof['actual_http_observations']);state['work_packages']['P03-W03']={'id':'P03-W03','status':'in_progress','input_sha256':{},'evidence':[],'evidence_path':None,'implementation_completed_at_utc':None};byid['P03-W03']['status']='in_progress'
 for row in tracker['phases']+tracker['implementation_units']:
  if row['id'] in ['P03','OG04']:row['status']='in_progress'
 trackerpath.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');statepath.write_text(json.dumps(state,indent=2)+'\n');print('P03-W01 and P03-W02 locally verified from actual preserved run; next P03-W03')
if __name__=='__main__':main()
