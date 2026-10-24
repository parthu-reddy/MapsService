#!/usr/bin/env python3
"""Accept scoped P04-W02 and refresh affected W01/foundation proof after migration 0003."""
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
    for name in ['ingestion','postal','database','lifecycle','hygiene']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    paths={n:getattr(args,n).resolve() for n in ['ingestion','postal','database','lifecycle','hygiene']}
    records={n:read(p,current=n!='postal') for n,p in paths.items()}
    postal_drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in records['postal']['inputs_sha256'].items() if sha(ROOT/n)!=h}
    if set(postal_drift)-{'internal/platform/database/native_integration_test.go'}:raise ValueError('changed postal application/harness inputs')
    for name,count in [('ingestion',9),('postal',10),('lifecycle',8),('hygiene',5)]:
        r=records[name]
        if r.get('status')!='passed' or r.get('errors') or len(r['cases_passed'])!=count:raise ValueError('incomplete acceptance '+name)
    if records['database'].get('outcome')!='passed_database_foundation' or records['database'].get('errors') or len(records['database']['integration_cases_passed'])!=6:raise ValueError('incomplete database regression')
    for c in [*records['ingestion']['commands'], *records['postal']['commands']]:
        if c['exit_code']!=0:raise ValueError('failed ingestion command/cleanup '+c['name'])
    raw=(paths['ingestion'].parent/'native-integration.stdout').read_text()
    match=re.search(r'worker_cgroup_memory_peak_bytes=(\d+) worker_cgroup_memory_limit_bytes=(\d+)',raw)
    if not match or not 0<int(match[1])<int(match[2]) or int(match[2])!=268435456:raise ValueError('missing bounded actual memory measurement')
    postal_raw=(paths['postal'].parent/'native-integration.stdout').read_text()
    postal_memory=re.search(r'worker_cgroup_memory_peak_bytes=(\d+) worker_cgroup_memory_limit_bytes=(\d+)',postal_raw)
    if not postal_memory or not 0<int(postal_memory[1])<int(postal_memory[2]) or int(postal_memory[2])!=268435456:raise ValueError('missing postal memory measurement')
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
    for p in sorted([*(ROOT/'evidence/P04/ingestion-runs').glob('*/report.json'),*(ROOT/'evidence/P04/postal-import-runs').glob('*/report.json')]):
        if p.resolve() in [paths['ingestion'],paths['postal']]:continue
        r=read(p,current=False);historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    # Preserve the failed migration regression with its untouched raw logs.
    for p in sorted((ROOT/'evidence/P03/database-runs').glob('*/report.json')):
        failed=json.loads(p.read_text())
        if failed.get('outcome')!='failed':continue
        failed=read(p,current=False);historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in failed['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for p in (ROOT/'evidence/P04/development-attempts').rglob('*.json'):
        artifacts[str(p.relative_to(ROOT))]=sha(p);historical.append(str(p.relative_to(ROOT)))
    inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
    inputs['Makefile']=sha(ROOT/'Makefile')
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P04/acceptance-records'/stamp;audit.mkdir(parents=True)
    reconciliation=audit/'postal-unchanged-application-reuse.json'
    reconciliation.write_text(json.dumps(dict(previous_report=str(paths['postal'].relative_to(ROOT)),changed_test_inputs=postal_drift,
        explanation='Only the separate database native regression oracle changed: two remaining migration-count assertions now expect the three reviewed migrations. This database test file is not compiled by postal unit/CLI/native tests. Postal application, own tests, fixture, migration SQL and runner hashes are unchanged; its ten-case result is reused. The new six-case database regression and lifecycle CI verify the corrected oracle.',
        current_database_regression=str(paths['database'].relative_to(ROOT))),indent=2)+'\n')
    artifacts[str(reconciliation.relative_to(ROOT))]=sha(reconciliation)
    inputs[str(reconciliation.relative_to(ROOT))]=sha(reconciliation)
    state_path=ROOT/'execution/STATE.json';tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state=json.loads(state_path.read_text());tracker=json.loads(tracker_path.read_text());work={w['id']:w for w in tracker['work_packages']}
    for dep in work['P04-W01']['dependencies']:
        if work[dep]['status']!='locally_verified':raise ValueError('unaccepted prerequisite '+dep)
    limitations=[
        'Tiny synthetic inactive candidates only. Checksum-recorded synthetic serving A rows are preserved; there is no admitted active product release. Actual India sources, provenance/rights/coverage and production capacity/admission remain unaccepted.',
        'W01 GeoJSON/gzip and explicit EPSG:4326/3857 validation are current. W02 uses an explicit plain directory JSON adapter and polygon GeoJSON, preserving source manifests/records and component identities. No implicit actual CSV mapping, geometry repair, source QA, job checkpoint/cleanup or activation is implemented by W02.',
        'Go integration workers are native Linux arm64 with capped memory/CPU/PIDs/tmpfs; PostgreSQL/PostGIS are amd64 emulated. Memory peaks cover the whole worker/test parent and sequential command children, not a production rating.',
        'Current native database, nine-case W01, ten-case postal, eight-case lifecycle/CI and five-case hygiene regressions validate migration 0003 and the shared acquired-object refactor. Makefile only adds postal-import-test. HTTP/readiness/TLS/resource/telemetry/browser implementation bytes are unchanged; their prior scoped proof is reused explicitly, not rerun. OG04 T008 ready identity/data and T010 auth redirects remain open.',
        'Earlier failures and superseded passing runs are retained as historical evidence. The first eight-case postal pass preceded independent input-boundary/P01-provenance tests; the nine-case follow-up preceded measured memory/coverage-union assertions. The ten-case result is accepted with explicit unchanged-application reconciliation for the separate database-test oracle correction. There were no automatic retries.',
        'Covers includes outer/island/hole-ring boundaries and excludes hole interiors. Whole canonical shapes use the union of product-supported regions; political display, dataset completeness and road reachability remain separate. Shared W03 scenarios are accepted only at the unmodified valid-import boundary; quality/repair-review remains open.'
    ]
    prepared=[]
    allowed={'Makefile','internal/ingestion/validate.go','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','internal/platform/database/sql/bootstrap.sql','scripts/implementation/record_ingestion.py'}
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
                         added_migration='internal/platform/database/sql/migrations/0003_postal_candidates.sql',current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},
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
        else:row.update(run_id=stamp,evidence_kind='migration_0003_postal_native_regressions_and_explicit_unchanged_evidence_reuse')
    path=ROOT/work['P04-W01']['evidence_target'];save(path,accepted)
    work['P04-W01'].update(status='locally_verified',execution_note='Tiny synthetic acquired-object and candidate staging accepted; actual-source admission and later import/quality/job/release gates remain open.',implementation_completed_at_utc=now)
    state['work_packages']['P04-W01']=dict(id='P04-W01',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['ingestion'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    descriptions=['Checksum before parsing','Malformed format and native transaction rollback','Acquired/expanded inclusive limits','Disabled archives and zero remote fetch','Explicit CRS and independent canonical/display oracle','Missing/per-record CRS refusal','Nonfinite/range rejection without swap/clamp']
    for n,description in enumerate(descriptions,1):
        cid=f'P04-T{n:03d}';path=ROOT/'evidence/P04/scenarios'/cid/'manifest.json';save(path,proof(cid,'Native synthetic candidate staging: '+description))
        state['scenarios'][cid]=dict(status='passed',scope='engineering_ingestion_staging',evidence_path=str(path.relative_to(ROOT)),run_id=paths['ingestion'].parent.name)
    # W02 depends exactly on the accepted W01; no future source gate is closed.
    if work['P04-W01']['status']!='locally_verified':raise ValueError('W01 prerequisite not accepted')
    postal=proof('P04-W02','Inactive native postal office/PIN/feature/part/provenance imports with explicit missing/conflicting data, unmodified valid holes/islands and complete product-coverage queries.')
    postal['command']=['make','postal-import-test']
    postal['started_at_utc']=records['postal']['started_at_utc']
    errors=evidence_errors(ROOT,postal,inputs)
    if errors:raise ValueError(str(errors))
    path=ROOT/work['P04-W02']['evidence_target'];save(path,postal)
    work['P04-W02'].update(status='locally_verified',execution_note='Tiny synthetic native postal/domain staging and full-geometry coverage accepted; actual-source, quality/repair and production gates stay open.',implementation_completed_at_utc=now)
    state['work_packages']['P04-W02']=dict(id='P04-W02',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['postal'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    for n,description in [(8,'Distinct office/code/feature/part counts, retired/missing states and exact provenance'),(9,'Conflicting duplicate source IDs reject deterministically; legitimate same-code parts remain distinct'),(12,'Valid source holes and island components remain unaltered in import; W03 repair work open'),(15,'Whole canonical shape coverage and no clipping; W03 quality/repair open'),(16,'Outer, island and hole-ring boundaries covered; hole interiors and political-only regions excluded')]:
        cid=f'P04-T{n:03d}';path=ROOT/'evidence/P04/scenarios'/cid/'manifest.json';value={**postal,'id':cid,'scope':description};save(path,value)
        state['scenarios'][cid]=dict(status='passed',scope='engineering_postal_candidate_import',evidence_path=str(path.relative_to(ROOT)),run_id=paths['postal'].parent.name)
    for unit in tracker['implementation_units']:
        if unit['id']=='OG06':unit['status']='in_progress'
    for phase in tracker['phases']:
        if phase['id']=='P04':phase['status']='in_progress'
    ci=records['ci'];idx=next(i for i,c in enumerate(ci['commands']) if '-json' in c['argv'])
    events=[json.loads(l) for l in (paths['ci'].parent/(str(idx)+'.stdout')).read_text().splitlines() if l.startswith('{')]
    methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='Continue P04-W03 under OG06: read its exact plan/validation and accepted W02 proof, then implement tiny synthetic quality findings, unchanged-invalid-source quarantine, explicit repair review, metric/precision and stratified drift reports. Actual-source follow-up stays parked. No actual India import/admission, national build, paid provisioning or whole-unit lessons are due. P04-W04/W05 remain separately eligible. Preserve originals, uploads, previews, failures and unrelated resources; OG04 T008/T010 remain open.'
    state.update(active_unit_id='OG06',current_work_package_id='P04-W03',updated_at_utc=now,application_service_tests_executed=methods,
                 foundation_database_evidence=str(paths['database'].relative_to(ROOT)),foundation_database_integration_cases_passed=6,
                 foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_lifecycle_evidence=str(paths['lifecycle'].relative_to(ROOT)),
                 foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)),ingestion_staging_evidence=str(paths['ingestion'].relative_to(ROOT)),ingestion_native_cases_passed=9,postal_import_evidence=str(paths['postal'].relative_to(ROOT)),postal_import_native_cases_passed=10)
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text())
    checkpoint.update(current_task_id='P04-W03',updated_at_utc=now,next_safe_action=next_action,ingestion_staging_evidence=state['ingestion_staging_evidence'],
                      foundation_database_evidence=state['foundation_database_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'],
                      foundation_lifecycle_evidence=state['foundation_lifecycle_evidence'],foundation_hygiene_evidence=state['foundation_hygiene_evidence'],postal_import_evidence=state['postal_import_evidence'])
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(recorded_at_utc=now,command=sys.argv,accepted='P04-W02',refreshed_work='P04-W01',new_scenarios_accepted=5,native_ingestion_cases=9,native_postal_cases=10,refreshed_foundation_manifests=len(prepared),
                 current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},historical_attempts=historical,go_top_level_tests=methods,
                 worker_cgroup_memory_peak_bytes=int(match[1]),worker_cgroup_memory_limit_bytes=int(match[2]),postal_worker_cgroup_memory_peak_bytes=int(postal_memory[1]),whole_unit_accepted=False)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
