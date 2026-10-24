#!/usr/bin/env python3
"""Verify owned area proof, documents and preserved state; report foreign gaps."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P08/schema-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 errors=[];commands=[]
 preflight=max((ROOT/'evidence/P08/schema-preflight').glob('*/report.json'))
 pre=json.loads(preflight.read_text())
 tested_text=(preflight.parent/'contract-tests.stdout').read_text();tested=json.loads(tested_text[tested_text.find('{'):])
 prior=json.loads((ROOT/tested['run']/'run.json').read_text())
 if not pre['passed'] or not tested['passed'] or any(sha(ROOT/n)!=h for n,h in prior['inputs_sha256'].items()):errors.append('Previously passing contract tests are stale')
 schema_code="const fs=require('fs');const Ajv=require('./apps/web/node_modules/ajv/dist/2020.js');const s=JSON.parse(fs.readFileSync('contracts/schemas/area-draft.schema.json'));const v=new Ajv({strict:false}).compile(s);const d={name:'x',attributes:{},geometry:{type:'Polygon',coordinates:[]}};if(!v(d)||v({...d,owner:'forged'})||v({...d,address:{postal_code:1}}))process.exit(1);process.stdout.write('Structural draft schema compiles; valid envelope and denied owner/address probes pass. Geometry validity is separate.\\n');"
 sequence=[('schema',['node','--eval',schema_code]),('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('syntax',['python3','-m','py_compile','scripts/implementation/probe_areas.py','scripts/implementation/freeze_area_regressions.py','scripts/implementation/continue_area_regressions.py','scripts/implementation/record_area_drafts.py','scripts/implementation/finalize_area_drafts.py']),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
 for name,argv in sequence:
  start=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=120);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','Bounded final check timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  if code or name=='staged' and out.strip():errors.append(name+' failed')
 proof_path=ROOT/'evidence/P08/P08-W01/manifest.json';proof=json.loads(proof_path.read_text());errors.extend(evidence_errors(ROOT,proof,proof['inputs_sha256']))
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());baseline=ROOT/'evidence/P08/schema-baseline/20261020T234951.301810Z';old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text())
 preserved=dict(original_sources=all(sha(ROOT/n)==sha(baseline/n) for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),area_scenario_states={k:v for k,v in state['scenarios'].items() if k.startswith('P08-')}=={k:v for k,v in old['scenarios'].items() if k.startswith('P08-')},active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'])
 if not all(preserved.values()):errors.append('Original/area scenario/active release/resource preservation failed')
 gaps=[]
 for k,r in state['work_packages'].items():
  if k=='P08-W01' or r.get('maps_implementation',{}).get('status')!='verified':continue
  path=ROOT/r['evidence_path'];m=json.loads(path.read_text());e=evidence_errors(ROOT,m,m['inputs_sha256'])
  if e:gaps.append(dict(id=k,errors=e))
 report=dict(status='failed' if errors else 'passed_owned_area_scope',errors=errors,commands=commands,preserved=preserved,concurrent_maps_proof_gaps=gaps,scope='Current P08-W01 canonical source/artifact and document integrity. Foreign in-progress proof gaps remain owned by the other chat; formal execution validation is not a whole-workspace or production acceptance claim.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),proof_path,ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',*list((ROOT/'phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas').glob('*.md'))]},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors,concurrent_maps_proof_gaps=[r['id'] for r in gaps]),indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
