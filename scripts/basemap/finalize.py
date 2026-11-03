#!/usr/bin/env python3
"""Retain final P06-W01 document/evidence checks without repeating product tests."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P06/archive-final-checks'/stamp;run.mkdir(parents=True)
    reportpath=str((run/'report.json').relative_to(ROOT));commands=[];errors=[];started=now()
    def call(name,argv,expected=0,timeout=180):
        at=now()
        try:
            p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=timeout)
            out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','Bounded integrity check timed out',124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name,argv=argv,expected_exit=expected,exit_code=code,started_at_utc=at,finished_at_utc=now()))
        if expected is not None and code!=expected:errors.append(name+' unexpected exit')
        return out
    coveragepath=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json'
    shutil.copyfile(coveragepath,run/'previous-scenario-coverage.json')
    if (ROOT/'execution/VALIDATION.json').exists():shutil.copyfile(ROOT/'execution/VALIDATION.json',run/'previous-execution-validation.json')
    # The first plan check found only a stale derived source-hash index after
    # updating actual state. Preserve a concrete failed check before its repair.
    before=json.loads(call('before-index-refresh',[sys.executable,'phased-plan/tools/validate_plan.py'],expected=None))
    if [r['check'] for r in before.get('failed',[])] not in [[],['scenario_coverage_report_source_hashes_current']]:
        errors.append('unexpected pre-refresh plan failure')
    # Links must resolve during plan validation, without advertising a pass
    # before the checks finish. This placeholder is excluded from its own hash.
    (run/'report.json').write_text(json.dumps(dict(status='in_progress',scope='Final checks are still running; no pass claimed.'))+'\n')
    for name in ['STATE','CHECKPOINT']:
        p=ROOT/'execution'/(name+'.json');value=json.loads(p.read_text());value['basemap_archive_final_integrity_evidence']=reportpath
        p.write_text(json.dumps(value,indent=2)+'\n')
    owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/implementation.md'
    with owner.open('a') as out:out.write('\n[Final integrity evidence](../../../'+reportpath+') records current proof, plan, source, format and contract checks. This does not rerun the product inventories.\n')
    with (ROOT/'PROGRESS.md').open('a') as out:out.write('\n[W01 final integrity checks]('+reportpath+') retain the stale derived-index check and its repair, current proof/plan/contract results and preserved sources.\n')
    coverage=json.loads(coveragepath.read_text());preserved={k:v for k,v in coverage.items() if k!='source_sha256'}
    coverage['source_sha256']={name:sha(ROOT/name) for name in coverage['source_sha256']}
    coveragepath.write_text(json.dumps(coverage,indent=2,ensure_ascii=False)+'\n')
    if preserved!={k:v for k,v in json.loads(coveragepath.read_text()).items() if k!='source_sha256'}:errors.append('derived index changed beyond hashes')
    call('plan',[sys.executable,'phased-plan/tools/validate_plan.py'])
    call('contracts',['make','contracts-check'])
    call('execution',[sys.executable,'tools/validate_execution.py','--write-report'])
    fmt=call('gofmt',[str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/gofmt'),'-l','cmd/maps-basemap-prepare'])
    staged=call('staged',['git','diff','--cached','--name-only'])
    if fmt.strip() or staged.strip():errors.append('unexpected format/staging output')
    baseline=ROOT/'evidence/P06/baseline/20261020T043450.867958Z'
    previous=json.loads((baseline/'execution/STATE.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text())
    originals=json.loads((baseline/'hashes.json').read_text())
    preserved_sources=all(sha(ROOT/name)==originals[name] for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','Makefile'])
    if not preserved_sources or previous['scenarios']!=state['scenarios']:errors.append('original/scenario preservation failed')
    inputs=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'README.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',
            ROOT/'docs/implementation-plan/PLAN-TRACKER.json',coveragepath,ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',
            *list(owner.parent.glob('*.md')),ROOT/'docs/development/BASEMAP-ARCHIVES.md']
    report=dict(status='failed' if errors else 'passed',started_at_utc=started,finished_at_utc=now(),commands=commands,errors=errors,
                scope='Final scoped archive proof/plan/contract/document/source/staging/format integrity. No product inventory rerun, scenario pass or production acceptance.',
                originals_and_makefile_preserved=preserved_sources,scenario_states_preserved=previous['scenarios']==state['scenarios'],
                inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=reportpath,errors=errors),indent=2))
    return bool(errors)

if __name__=='__main__':sys.exit(main())
