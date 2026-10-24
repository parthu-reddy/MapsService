#!/usr/bin/env python3
"""Accept current native W04 evidence and refresh changed CI proof, preserving history."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['database','ci','adverse']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    reports={}
    for name,path in vars(args).items():
        path=path.resolve();path.relative_to(ROOT/'evidence/P03')
        report=json.loads(path.read_text())
        for relative,digest in report['inputs_sha256'].items():
            if sha(ROOT/relative)!=digest:
                raise ValueError('Stale '+name+' input '+relative)
        for relative,digest in report['artifacts_sha256'].items():
            if sha(path.parent/relative)!=digest:
                raise ValueError('Changed '+name+' artifact '+relative)
        if report.get('errors') or (name!='database' and report.get('passed') is not True):
            raise ValueError('Failed '+name+' evidence')
        reports[name]=(path,report)
    native=reports['database'][1]
    expected=['OperatorBootstrapAndDedicatedLogins','P03T011ConcurrentCLIAndRepeat','P03T013DeterministicSeedsAndConflictPreservation','P03T012TransactionalFailureDriftAndRecovery','P03T006ActualServiceCredentialIsolation','LockCancellationAndBootstrapCollision']
    if native.get('outcome')!='passed_database_foundation' or native.get('integration_cases_passed')!=expected or not native.get('original_sources_preserved'):
        raise ValueError('Incomplete native foundation proof')
    ci=reports['ci'][1]
    if not any(row['argv'][1:]==['test','-tags','integration','-run','^$','./...'] and row['exit_code']==0 for row in ci['commands']):
        raise ValueError('Missing actual integration-source compilation in CI')
    adverse=reports['adverse'][1]
    if [row['exit_code'] for row in adverse['commands']]!=[1,1] or not adverse.get('canary_removed'):
        raise ValueError('Missing deliberate CI rejections or canary cleanup')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P03/database-records'/stamp
    audit.mkdir(parents=True)
    tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state_path=ROOT/'execution/STATE.json'
    tracker,state=json.loads(tracker_path.read_text()),json.loads(state_path.read_text())
    work={w['id']:w for w in tracker['work_packages']}
    for wid in ['P03-W04','P03-W05']:
        if any(work[dep]['status']!='locally_verified' for dep in work[wid]['dependencies']):
            raise ValueError('Unaccepted prerequisite '+wid)

    def manifest(identifier,scope,sources,command):
        inputs,artifacts={},{}
        starts,finishes=[],[]
        for name in sources:
            path,report=reports[name]
            inputs.update(report['inputs_sha256'])
            inputs[str(path.relative_to(ROOT))]=sha(path)
            for artifact in path.parent.iterdir():
                if artifact.is_file():artifacts[str(artifact.relative_to(ROOT))]=sha(artifact)
            start=report.get('started_at_utc') or datetime.datetime.strptime(path.parent.name,'%Y%m%dT%H%M%S.%fZ').replace(tzinfo=datetime.timezone.utc).isoformat()
            finish=report.get('finished_at_utc') or datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.timezone.utc).isoformat()
            starts.append(start);finishes.append(finish)
        for path in [Path(__file__),ROOT/'docs/development/DATABASE.md',ROOT/'Makefile']:
            inputs[str(path.relative_to(ROOT))]=sha(path)
        result=dict(schema_version=1,id=identifier,status='passed',scope=scope,command=command,
                    started_at_utc=min(starts),finished_at_utc=max(finishes),inputs_sha256=inputs,
                    artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],
                    limitations=['Dedicated synthetic native database integration; no actual India coverage/rights, product authorization, release readiness or production acceptance.',
                                 'Go integration client runs arm64; PostgreSQL/PostGIS are amd64 emulated. No native amd64 application or capacity claim.',
                                 'W06 full lifecycle, P03-T008 ready data/identity recovery and future P03-T010 authentication redirects remain open. No rendered UI changed.',
                                 'CI/adverse legacy report intervals use UTC run IDs and report filesystem mtimes; hosted CI was not dispatched.'])
        errors=evidence_errors(ROOT,result,inputs)
        if errors:raise ValueError(str(errors))
        return result

    native_command=['python3','scripts/implementation/probe_database.py']
    proofs={'P03-W04':manifest('P03-W04','Forward transactional SQL/checksum history, actual service database capabilities and deterministic non-overwriting synthetic fixtures',['database','ci'],native_command),
            'P03-W05':manifest('P03-W05','Current local CI including integration-source compilation and deliberate secret/schema rejection',['ci','adverse'],['python3','scripts/dev/ci.py'])}
    scenarios={cid:manifest(cid,'Owned isolated native database acceptance: '+description,['database'],native_command) for cid,description in {
        'P03-T006':'actual spatial/routing/Martin credential operations and denied foreign/private/schema privileges',
        'P03-T011':'two overlapping actual migration CLI invocations and safe repeat',
        'P03-T012':'transactional DDL/data failure, checksum/future-history denial and preserved-state forward recovery',
        'P03-T013':'frozen IDs/counts/content, repeated synthetic seed and atomic conflict preservation'}.items()}
    scenarios['P03-T015']={**proofs['P03-W05'],'id':'P03-T015'}
    changed=[]

    def preserve_write(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True)
            (history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
        changed.append(str(path.relative_to(ROOT)))

    for wid,proof in proofs.items():
        target=ROOT/work[wid]['evidence_target']
        preserve_write(target,proof)
        work[wid]['status']='locally_verified'
        work[wid]['execution_note']='Actual current scoped evidence: '+str(target.relative_to(ROOT))+'; whole OG04 remains in progress.'
        previous=state['work_packages'].get(wid,{}).get('evidence',[])
        state['work_packages'][wid]=dict(id=wid,status='locally_verified',input_sha256=proof['inputs_sha256'],evidence=list(dict.fromkeys(previous+[str(target.relative_to(ROOT))]+[str(p.relative_to(ROOT)) for p,_ in reports.values()])),evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=proof['finished_at_utc'])
    for cid,proof in scenarios.items():
        path=ROOT/'evidence/P03/scenarios'/cid/'manifest.json'
        preserve_write(path,proof)
        state['scenarios'][cid]=dict(status='passed',scope='engineering_database' if cid!='P03-T015' else 'engineering_ci_gates',evidence_path=str(path.relative_to(ROOT)),run_id=reports['database' if cid!='P03-T015' else 'ci'][0].parent.name)
    ci_path=reports['ci'][0]
    test_index=next(i for i,row in enumerate(ci['commands']) if '-json' in row['argv'])
    events=[json.loads(line) for line in (ci_path.parent/(str(test_index)+'.stdout')).read_text().splitlines() if line.startswith('{')]
    tests=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    state.update(current_work_package_id='P03-W06',updated_at_utc=now,application_service_tests_executed=tests,
                 application_service_tests_scope='Ordinary top-level Go race tests from current local CI, including HTTP/readiness/database-command logic; six native database subtests are separate integration evidence.',
                 foundation_database_evidence=str(reports['database'][0].relative_to(ROOT)),foundation_current_ci_evidence=str(ci_path.relative_to(ROOT)),foundation_database_integration_cases_passed=6)
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n')
    state_path.write_text(json.dumps(state,indent=2)+'\n')
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text())
    checkpoint.update(current_task_id='P03-W06',updated_at_utc=now,
                      next_safe_action='Read OG04 current plan/checklist/validation and OG01 actual lessons, then implement P03-W06 complete doctor/dev-up/dev-down/migrate/fixtures/validate lifecycle by its accepted W04/W05 prerequisites. Reuse the Go maps-db command and native database/readiness runners. Prove ordinary shutdown preserves acknowledged state, cancellation/resource failures are bounded, and reset is an explicit distinct action; do not operate on current preview resources. Keep domain-release/identity readiness fail closed. Preserve original source documents, uploads, failed runs and data. No new source-info follow-up, national build, paid provisioning or human input is required for independent local work. P02 physical-device/final-lock and real source admission remain separate.',
                      foundation_database_evidence=str(reports['database'][0].relative_to(ROOT)),foundation_ci_evidence=str(ci_path.relative_to(ROOT)))
    checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(recorded_at_utc=now,command=sys.argv,accepted='P03-W04',refreshed_manifests=changed,reports={n:str(p.relative_to(ROOT)) for n,(p,_) in reports.items()},ordinary_top_level_go_tests=tests,native_database_cases=6,whole_implementation_unit_accepted=False)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(audit.relative_to(ROOT)),accepted='P03-W04',next_work='P03-W06',go_tests=tests,native_cases=6),indent=2))


if __name__=='__main__':
    main()
