#!/usr/bin/env python3
"""Check current W06 public-client-slice proof/plan/source integrity without repeating passed product tests."""
from pathlib import Path
import datetime as dt,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
    run=ROOT/'evidence/P06/independent-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);reportpath=str((run/'report.json').relative_to(ROOT));started=now();errors=[];commands=[]
    (run/'report.json').write_text(json.dumps(dict(status='in_progress',scope='Integrity checks are running; no pass claimed.'))+'\n')
    for p in [ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json']:shutil.copyfile(p,run/p.name)
    for n in ['STATE','CHECKPOINT']:
        p=ROOT/'execution'/(n+'.json');v=json.loads(p.read_text());v['independent_public_client_final_integrity_evidence']=reportpath;p.write_text(json.dumps(v,indent=2)+'\n')
    owner=ROOT/'phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/implementation.md'
    with owner.open('a') as out:out.write('\n[W06 public-client-slice final integrity checks](../../../'+reportpath+') retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.\n')
    checklist=owner.parent/'checklist.md'
    checklist.write_text(checklist.read_text().replace('- [ ] Finish final evidence/plan/contract/repository integrity checks; product inventories are already passed and must not be repeated without changed inputs or another reason.','- [x] Execute final evidence/plan/contract/repository integrity checks; consult the linked final report for the actual outcome. Product inventories were not repeated.'))
    coveragepath=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json';coverage=json.loads(coveragepath.read_text());preserved={k:v for k,v in coverage.items() if k not in ['source_sha256','execution_summary']};state=json.loads((ROOT/'execution/STATE.json').read_text())
    coverage['source_sha256']={n:sha(ROOT/n) for n in coverage['source_sha256']};coverage['execution_summary']['application_service_tests_executed']=state['application_service_tests_executed'];coveragepath.write_text(json.dumps(coverage,indent=2,ensure_ascii=False)+'\n')
    if preserved!={k:v for k,v in json.loads(coveragepath.read_text()).items() if k not in ['source_sha256','execution_summary']}:errors.append('derived coverage changed beyond hashes/count')
    proof=json.loads((ROOT/'evidence/P06/P06-W06/manifest.json').read_text());sys.path.insert(0,str(ROOT/'tools'));from phase0_contracts import evidence_errors
    errors.extend(evidence_errors(ROOT,proof,proof['inputs_sha256']))
    sequence=[('plan',[sys.executable,'phased-plan/tools/validate_plan.py']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('repository',[sys.executable,'scripts/dev/repository_guard.py']),('python-syntax',[sys.executable,'-m','py_compile','scripts/independentmaps/probe.py','scripts/independentmaps/record.py','scripts/independentmaps/finalize.py']),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
    for n,argv in sequence:
        at=now()
        try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','bounded integrity timeout',124
        (run/(n+'.stdout')).write_text(out);(run/(n+'.stderr')).write_text(err);commands.append(dict(name=n,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=now()))
        if code or (n=='staged' and out.strip()):errors.append(n+' failed')
    baseline=ROOT/'evidence/P06/independent-baseline/20261020T083426.491183Z';old=json.loads((baseline/'execution/STATE.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text());sources=all(sha(ROOT/n)==hashes[n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']);scenarios=state['scenarios']==old['scenarios']
    active=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())['active_release']==json.loads((baseline/'execution/CHECKPOINT.json').read_text())['active_release']
    if not sources or not scenarios or not active:errors.append('original/scenario/active release drift')
    inputs=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'README.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',coveragepath,ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/development/INDEPENDENT-PUBLIC-CLIENT.md',*list(owner.parent.rglob('*.md'))]
    result=dict(status='failed' if errors else 'passed',started_at_utc=started,finished_at_utc=now(),errors=errors,commands=commands,original_sources_preserved=sources,scenario_results_preserved=scenarios,active_release_preserved=active,scope='Current W06 public-client-slice evidence/plan/source/contracts/repository/syntax integrity and doctor only; no repeated product inventories or whole-unit/production acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'})
    (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=reportpath,errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
