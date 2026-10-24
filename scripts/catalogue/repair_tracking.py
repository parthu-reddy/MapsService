#!/usr/bin/env python3
"""Repair only OG18 responsibility references and rerun affected final checks."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
sys.path.insert(0,str(ROOT/'scripts/dev'))
from repository_guard import scan_paths

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--previous',type=Path,required=True);a=ap.parse_args();prior=a.previous.resolve();old=json.loads(prior.read_text())
 if old.get('errors')!=['plan failed'] or old.get('status')!='failed':raise ValueError('Unexpected predecessor failure; inspect before repair')
 if any(x['exit_code']!=0 for x in old['commands'] if x['name']!='plan') or not all(old['preserved'].values()):raise ValueError('Unpassed independent predecessor check')
 for n,h in old['inputs_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Unexpected source/state drift before repair '+n)
 for n,h in old['artifacts_sha256'].items():
  if sha(prior.parent/n)!=h:raise ValueError('Prior final-check artifact changed '+n)
 out=ROOT/'evidence/P12/catalogue-tracking-repair'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 canonical={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'evidence').glob('P*/P*-W*/manifest.json')}
 paths=['execution/STATE.json','execution/CHECKPOINT.json','phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md']
 for n in paths:
  p=out/'before'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
 state=json.loads((ROOT/paths[0]).read_text());cp=json.loads((ROOT/paths[1]).read_text());row=next(x for x in state['human_responsibilities'] if x['unit_id']=='OG18')
 owner='phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/HumanResponsibility/'
 if row.get('checklist_path') or row.get('resources_directory'):raise ValueError('Repair already applied; do not duplicate')
 row['checklist_path']=owner+'checklist.md';row['resources_directory']=owner+'resources'
 if not(ROOT/row['checklist_path']).is_file() or not(ROOT/row['resources_directory']).is_dir():raise ValueError('Owning resources missing')
 state['catalogue_final_evidence']=cp['catalogue_final_evidence']=str((out/'report.json').relative_to(ROOT))
 write(ROOT/paths[0],state);write(ROOT/paths[1],cp)
 p=ROOT/paths[2];p.write_text(p.read_text()+"\nFinal plan validation caught missing execution references for the existing OG18\nhuman-responsibility checklist and resources directory. The targeted metadata repair\nadds those two fields, retains the failed final report and reruns plan/execution\nvalidation. All unchanged passing application and final checks are explicitly reused.\n")
 errors=[];commands=[]
 jobs=[('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile','scripts/catalogue/repair_tracking.py'])]
 for name,argv in jobs:
  try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=600);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:stdout,stderr,code='','bounded repair-check timeout',124
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);commands.append(dict(name=name,argv=argv,exit_code=code));print(json.dumps(dict(check=name,exit_code=code)),flush=True)
  if code:errors.append(name+' failed')
 # All application, archive, native, browser and unrelated contract inputs are
 # unchanged. Reuse their already passing recorded final checks explicitly.
 for n,h in old['inputs_sha256'].items():
  if n not in paths and sha(ROOT/n)!=h:errors.append('Unaffected final input changed '+n)
 if canonical!={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'evidence').glob('P*/P*-W*/manifest.json')}:errors.append('Canonical proof changed during tracking repair')
 findings=scan_paths(ROOT,[str(Path(__file__).relative_to(ROOT)),*paths]);errors.extend('new repair helper guard '+x['code'] for x in findings)
 m=json.loads((ROOT/'evidence/P12/P12-W04/manifest.json').read_text());errors.extend(evidence_errors(ROOT,m,m['inputs_sha256']))
 report=dict(status='failed' if errors else 'passed',errors=errors,command=['python3','scripts/catalogue/repair_tracking.py','--previous',str(prior.relative_to(ROOT))],commands=commands,previous_report=str(prior.relative_to(ROOT)),previous_report_sha256=sha(prior),reused_checks=[x for x in old['commands'] if x['name'] not in ['plan','execution']],preserved=old['preserved'],canonical_proofs_verified=old['canonical_proofs_verified'],canonical_manifest_sha256=canonical,inputs_sha256={n:sha(ROOT/n) for n in set(old['inputs_sha256'])|set(paths)|{str(Path(__file__).relative_to(ROOT))}},scope='Targeted correction after final plan validation found missing OG18 checklist/resources execution references. Existing files and original scenario/source/resource states are preserved. The implementation record explains the targeted two-field correction. Plan/execution rerun; unchanged passing runtime/source/contracts/browser/packaging/archive proof is explicitly reused. No new application or full original acceptance.',production_ready=False,artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()})
 write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
