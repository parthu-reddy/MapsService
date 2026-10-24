#!/usr/bin/env python3
"""Accept scoped P04-W01 proof and version foundation proof after migration 0002."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def read(path,current=True):
    path=path.resolve();path.relative_to(ROOT/'evidence')
    record=json.loads(path.read_text())
    for name,h in record['artifacts_sha256'].items():
        if sha(path.parent/name)!=h:raise ValueError('changed artifact '+name)
    if current:
        for name,h in record['inputs_sha256'].items():
            if sha(ROOT/name)!=h:raise ValueError('changed current input '+name)
    return record

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['ingestion','database','lifecycle','hygiene']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    paths={n:getattr(args,n).resolve() for n in ['ingestion','database','lifecycle','hygiene']}
    records={n:read(p) for n,p in paths.items()}
    for name,count in [('ingestion',9),('lifecycle',8),('hygiene',5)]:
        r=records[name]
        if r.get('status')!='passed' or r.get('errors') or len(r['cases_passed'])!=count:raise ValueError('incomplete acceptance '+name)
    if records['database'].get('outcome')!='passed_database_foundation' or records['database'].get('errors') or len(records['database']['integration_cases_passed'])!=6:raise ValueError('incomplete database regression')
    for c in records['ingestion']['commands']:
        if c['exit_code']!=0:raise ValueError('failed ingestion command/cleanup '+c['name'])
    raw=(paths['ingestion'].parent/'native-integration.stdout').read_text()
    match=re.search(r'worker_cgroup_memory_peak_bytes=(\d+) worker_cgroup_memory_limit_bytes=(\d+)',raw)
    if not match or not 0<int(match[1])<int(match[2]) or int(match[2])!=268435456:raise ValueError('missing bounded actual memory measurement')
    paths['ci']=ROOT/records['lifecycle']['ci_evidence'];records['ci']=read(paths['ci'])
    if records['ci'].get('passed') is not True or records['ci'].get('errors'):raise ValueError('CI failed')
    nested={str(p):read(p) for p in [ROOT/n for n in records['lifecycle']['command_evidence']]}
    inputs={};artifacts={}
    for name,r in records.items():
        inputs.update(r['inputs_sha256']);p=paths[name]
        artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for path,r in nested.items():
        p=Path(path);inputs.update(r['inputs_sha256']);artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for name,h in records['ingestion']['original_source_sha256'].items():
        if sha(ROOT/name)!=h:raise ValueError('original source changed')
        inputs[name]=h
    # Preserve initial debugging output and the earlier passed, superseded
    # nine-case run. Their input context remains historical, not current proof.
    historical=[]
    for p in sorted((ROOT/'evidence/P04/ingestion-runs').glob('*/report.json')):
        if p.resolve()==paths['ingestion']:continue
        r=read(p,current=False);historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for p in (ROOT/'evidence/P04/development-attempts').rglob('*.json'):
        artifacts[str(p.relative_to(ROOT))]=sha(p);historical.append(str(p.relative_to(ROOT)))
    inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P04/acceptance-records'/stamp;audit.mkdir(parents=True)
    state_path=ROOT/'execution/STATE.json';tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state=json.loads(state_path.read_text());tracker=json.loads(tracker_path.read_text());work={w['id']:w for w in tracker['work_packages']}
    for dep in work['P04-W01']['dependencies']:
        if work[dep]['status']!='locally_verified':raise ValueError('unaccepted prerequisite '+dep)
    limitations=[
        'Synthetic tiny engineering staging only. The database contains checksum-recorded synthetic serving A rows; it has no admitted active product release. No actual India source, source rights, postal importer, source QA or production admission/activation is accepted.',
        'GeoJSON/gzip and explicit EPSG:4326/3857 are supported; ZIP/TAR and external-reference documents are disabled. Shared T005/T006/T007 pass at the staging boundary; postal normalization, quality/repair, retry/checkpoint/cleanup and compatible production releases remain later work.',
        'The Go integration worker runs native Linux arm64 with capped memory/CPU/PIDs/tmpfs; PostgreSQL/PostGIS run amd64 emulated. Measured memory is the whole worker cgroup, including test parent and sequential CLI children, not a production capacity rating.',
        'Current native database, eight-case lifecycle/CI and five-case hygiene regressions validate forward migration 0002 and the separate ingestion capability. Previous HTTP/readiness/TLS/resource/telemetry/browser implementation bytes are unchanged and their scoped native/browser evidence is reused, not rerun. OG04 T008 ready identity/data and T010 authentication redirects remain open.',
        'The initial unit-fixture permission failure is retained as transcribed exact tool output; its full initial input hash snapshot was not captured. The subsequent two passed harness runs retain raw logs and input/artifact hashes; only the latest unchanged-input run is current acceptance.'
    ]
    prepared=[]
    allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','internal/platform/database/sql/bootstrap.sql','scripts/implementation/record_ingestion.py'}
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if identifier.startswith('P04-'):continue # Rebuild this work's proof below, preserving history.
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text())
            drift=[n for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h]
            if not drift:continue
            if not identifier.startswith('P03-') or not set(drift)<=allowed:raise ValueError('unexpected acceptance drift '+identifier+str(drift))
            for a in prior['artifacts']:
                if sha(ROOT/a['path'])!=a['sha256']:raise ValueError('historical artifact changed '+a['path'])
            context=dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs={n:dict(before=prior['inputs_sha256'][n],after=sha(ROOT/n)) for n in drift},
                         added_migration='internal/platform/database/sql/migrations/0002_ingestion_staging.sql',current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},
                         scope=limitations[3])
            cp=audit/(identifier+'-refresh.json');cp.write_text(json.dumps(context,indent=2)+'\n');relative=str(cp.relative_to(ROOT))
            proof={**prior,'finished_at_utc':now,'command':['python3',*sys.argv],
                   'inputs_sha256':{**prior['inputs_sha256'],**inputs,relative:sha(cp)},
                   'artifacts':[dict(path=n,sha256=h) for n,h in sorted({**{a['path']:a['sha256'] for a in prior['artifacts']},**artifacts,relative:sha(cp)}.items())],
                   'limitations':[*prior['limitations'],limitations[3]]}
            errors=evidence_errors(ROOT,proof,proof['inputs_sha256'])
            if errors:raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,proof))
    def proof(identifier,scope):
        return dict(schema_version=1,id=identifier,status='passed',scope=scope,command=['python3','scripts/implementation/probe_ingestion.py'],
                    started_at_utc=records['ingestion']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,
                    artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    accepted=proof('P04-W01','Bounded acquired-original hash/format/CRS/coordinate validation and atomic release-scoped native PostGIS staging with a separate non-serving capability.')
    errors=evidence_errors(ROOT,accepted,inputs)
    if errors:raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='migration_0002_native_regressions_and_explicit_unchanged_evidence_reuse')
    path=ROOT/work['P04-W01']['evidence_target'];save(path,accepted)
    work['P04-W01'].update(status='locally_verified',execution_note='Tiny synthetic acquired-object and candidate staging accepted; actual-source admission and later import/quality/job/release gates remain open.',implementation_completed_at_utc=now)
    state['work_packages']['P04-W01']=dict(id='P04-W01',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['ingestion'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    descriptions=['Checksum before parsing','Malformed format and native transaction rollback','Acquired/expanded inclusive limits','Disabled archives and zero remote fetch','Explicit CRS and independent canonical/display oracle','Missing/per-record CRS refusal','Nonfinite/range rejection without swap/clamp']
    for n,description in enumerate(descriptions,1):
        cid=f'P04-T{n:03d}';path=ROOT/'evidence/P04/scenarios'/cid/'manifest.json';save(path,proof(cid,'Native synthetic candidate staging: '+description))
        state['scenarios'][cid]=dict(status='passed',scope='engineering_ingestion_staging',evidence_path=str(path.relative_to(ROOT)),run_id=paths['ingestion'].parent.name)
    for unit in tracker['implementation_units']:
        if unit['id']=='OG06':unit['status']='in_progress'
    for phase in tracker['phases']:
        if phase['id']=='P04':phase['status']='in_progress'
    ci=records['ci'];idx=next(i for i,c in enumerate(ci['commands']) if '-json' in c['argv'])
    events=[json.loads(l) for l in (paths['ci'].parent/(str(idx)+'.stdout')).read_text().splitlines() if l.startswith('{')]
    methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='Continue P04-W02 under OG06 after reading its plan/checklist/validation and prerequisite evidence. Implement tiny synthetic distinct postal directory/PIN/part/provenance imports with independent missing/duplicate/hole/island/coverage fixtures. Keep source follow-up parked; no actual-source import/admission or national build is due. P04-W04 and W05 are separately dependency-eligible. OG04 T008 ready identity/data and T010 auth redirects stay open. Preserve originals, uploads, previews, failures and active resources; no whole-unit lessons yet.'
    state.update(active_unit_id='OG06',current_work_package_id='P04-W02',updated_at_utc=now,application_service_tests_executed=methods,
                 foundation_database_evidence=str(paths['database'].relative_to(ROOT)),foundation_database_integration_cases_passed=6,
                 foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_lifecycle_evidence=str(paths['lifecycle'].relative_to(ROOT)),
                 foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)),ingestion_staging_evidence=str(paths['ingestion'].relative_to(ROOT)),ingestion_native_cases_passed=9)
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text())
    checkpoint.update(current_task_id='P04-W02',updated_at_utc=now,next_safe_action=next_action,ingestion_staging_evidence=state['ingestion_staging_evidence'],
                      foundation_database_evidence=state['foundation_database_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'],
                      foundation_lifecycle_evidence=state['foundation_lifecycle_evidence'],foundation_hygiene_evidence=state['foundation_hygiene_evidence'])
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(recorded_at_utc=now,command=sys.argv,accepted='P04-W01',scenarios_accepted=7,native_ingestion_cases=9,refreshed_foundation_manifests=len(prepared),
                 current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},historical_attempts=historical,go_top_level_tests=methods,
                 worker_cgroup_memory_peak_bytes=int(match[1]),worker_cgroup_memory_limit_bytes=int(match[2]),whole_unit_accepted=False)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
