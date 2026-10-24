#!/usr/bin/env python3
"""Admit an equivalent OpenAPI envelope repair with retained native captures."""
from pathlib import Path
import argparse,copy,datetime as dt,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'));from phase0_contracts import evidence_errors
sys.path.insert(0,str(ROOT/'scripts/dev'));from repository_guard import scan_paths

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--review',type=Path,required=True);ap.add_argument('--previous-final',type=Path,required=True);a=ap.parse_args();out=a.review.resolve();prior=a.previous_final.resolve()
 full=json.loads(prior.read_text())
 if full.get('status')!='passed' or full.get('errors'):raise ValueError('Prior full integrity pass required')
 target=ROOT/'evidence/P12/P12-W03/manifest.json';m=json.loads(target.read_text());original=copy.deepcopy(m)
 changes=['contracts/openapi/routing-analysis-candidate-v1.json','scripts/analyses/check-schema.mjs']
 for n,h in m['inputs_sha256'].items():
  if n in changes:
   if sha(out/'before'/n)!=h:raise ValueError('Previous exact contract/checker not retained')
  elif sha(ROOT/n)!=h:raise ValueError('Unrelated accepted input changed '+n)
 old=json.loads((out/'before'/changes[0]).read_text());current=json.loads((ROOT/changes[0]).read_text());normalized=copy.deepcopy(current)
 normalized['$defs']=normalized.pop('components')['schemas']
 def normalize_refs(x):
  if isinstance(x,dict):
   for k,v in x.items():
    if k=='$ref' and isinstance(v,str):x[k]=v.replace('#/components/schemas/','#/$defs/',1)
    else:normalize_refs(v)
  elif isinstance(x,list):
   for v in x:normalize_refs(v)
 normalize_refs(normalized)
 if normalized!=old:raise ValueError('Payload schema changed beyond definitions container/references')
 oldchecker=(out/'before'/changes[1]).read_text();expected=oldchecker.replace("{$defs:doc.$defs,$ref:'#/$defs/'+name}","{components:doc.components,$ref:'#/components/schemas/'+name}")
 if (ROOT/changes[1]).read_text()!=expected:raise ValueError('Capture assertions changed')
 previous=out/'previous-manifest.json';shutil.copyfile(target,previous)
 runtime=ROOT/'.tools/P12/analyses/20261022T015844.570590Z/schema/package.json';official=out/'official-openapi-3.1-schema.json';capture=ROOT/'evidence/P12/analysis-runs/20261022T015844.570590Z/results/http.jsonl'
 commands=[]
 def call(name,argv,want=0,timeout=120):
  p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=timeout);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=[str(x) for x in argv],exit_code=p.returncode,expected_exit_code=want))
  if p.returncode!=want:raise ValueError(name+' unexpected outcome')
  return p.stdout
 argv=['node','scripts/analyses/check-openapi.mjs',str(official),str(runtime)]
 before=json.loads(call('retained-invalid-document',[*argv,str(out/'before'/changes[0])],want=1))
 if not any(e.get('params',{}).get('unevaluatedProperty')=='$defs' for e in before.get('errors',[])):raise ValueError('Original structure failure not established')
 after=json.loads(call('valid-current-document',argv));captured=json.loads(call('valid-current-native-captures',['node','scripts/analyses/check-schema.mjs',str(capture),str(runtime)]))
 if after.get('passed')!=True or captured.get('successful_analysis_observations')!=22:raise ValueError('Incomplete current schema validation')
 additions=[Path(__file__),ROOT/'scripts/analyses/check-openapi.mjs',official]
 format_inputs={n:sha(ROOT/n) for n in changes};format_inputs.update({str(p.relative_to(ROOT)):sha(p) for p in [*additions,capture,runtime,runtime.with_name('package-lock.json')]})
 packet=out/'format-validation.json'
 write(packet,dict(status='passed',commands=commands,inputs_sha256=format_inputs,previous_manifest_sha256=sha(previous),payload_schemas_semantically_identical=True,capture_assertions_identical_except_reference_path=True,successful_native_capture_schema_checks=22,source_url='https://spec.openapis.org/oas/3.1/schema/2022-10-07',scope='OpenAPI envelope/definition-reference correction only. Official document structure is evaluated with its schema-object dynamic reference bound to the declared default target; optional string format annotations are not checked. The original native run and every runtime/browser result retain their original source/data/device scopes. Fresh schema checks replay retained native captures, not new live engine or browser execution. Initial relative-createRequire invocation and unbound-AJV diagnostic failures remain retained.'))
 context='A later OpenAPI document-format review moved top-level JSON Schema $defs into standard components/schemas and rewrote only definition references. Reverse normalization proves the payload schemas identical; capture assertions change only their reference prefix. The current document passes official 3.1 structure checks with the declared default schema-object binding, and the same retained native payloads pass fresh schema validation. Original native reports retain their former contract hashes. Application/Go/browser sources and prior runtime outcomes are unchanged; this adds no product/source/device/performance acceptance.'
 now=dt.datetime.now(dt.timezone.utc).isoformat()
 m['inputs_sha256'].update(format_inputs);m['finished_at_utc']=now;m['limitations'].append(context)
 for p in [previous,packet,*[p for p in out.rglob('*') if p.is_file() and p not in [previous,packet] and p.suffix in ['.stdout','.stderr','.json','.mjs']]]:
  m['artifacts'].append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p)))
 if problems:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError(str(problems))
 write(target,m)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
 state['work_packages']['P12-W03']['input_sha256']=m['inputs_sha256']
 state['analysis_final_evidence']=cp['analysis_final_evidence']=str((out/'report.json').relative_to(ROOT))
 state['analysis_contract_format_evidence']=str(packet.relative_to(ROOT))
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/implementation.md'
 with owner.open('a') as f:f.write('\n## OpenAPI envelope correction\n\nA final contract-format review moved definitions into standard OpenAPI\n`components/schemas`. Payload schemas and capture assertions remain equivalent;\nthe corrected document passes the official 3.1 structural gate and all 22 retained\nsuccessful native captures pass fresh schema checks. The native/CI/browser runs\nretain their original scopes and are not counted as new live executions. Exact\nbefore files, diagnostics and the previous manifest are preserved in\n`evidence/P12/analysis-contract-review/20261022T025400Z/format-validation.json`.\n')
 errors=[]
 for name,argv in [('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile','scripts/analyses/accept_contract_format.py'])]:
  try:call(name,argv,timeout=600)
  except ValueError as e:errors.append(str(e))
  print(json.dumps(dict(check=name,passed=not errors)),flush=True)
 # Every application input still has the exact accepted native/CI/browser hash.
 for n,h in original['inputs_sha256'].items():
  if n not in changes and sha(ROOT/n)!=h:errors.append('Unchanged native/CI input drift '+n)
 for n,h in m['inputs_sha256'].items():
  if sha(ROOT/n)!=h:errors.append('Current amended proof input drift '+n)
 findings=scan_paths(ROOT,[str(p.relative_to(ROOT)) for p in additions if p!=official]+changes);errors.extend('Source guard '+x['code'] for x in findings)
 if not all(full['preserved'].values()):errors.append('Prior preservation failure')
 state_now=json.loads((ROOT/'execution/STATE.json').read_text())
 if state_now['scenarios']!=state['scenarios'] or cp['current_task_id']!='P12-W03':errors.append('Execution scope changed')
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,previous_full_integrity_report=str(prior.relative_to(ROOT)),previous_full_integrity_report_sha256=sha(prior),format_validation=str(packet.relative_to(ROOT)),reused_runtime_and_integrity_scope=full['scope'],preserved=full['preserved'],canonical_proofs_verified=full['canonical_proofs_verified'],inputs_sha256={**format_inputs,'execution/STATE.json':sha(ROOT/'execution/STATE.json'),'execution/CHECKPOINT.json':sha(ROOT/'execution/CHECKPOINT.json'),str(owner.relative_to(ROOT)):sha(owner)},scope=context,artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()},production_ready=False)
 write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
