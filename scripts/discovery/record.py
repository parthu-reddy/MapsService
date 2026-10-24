#!/usr/bin/env python3
"""Record bounded public P11-W02 proof without advancing the routing checkpoint."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):
    temp=p.with_name(p.name+'.discovery-tmp')
    temp.write_text(json.dumps(value,indent=2)+'\n')
    os.replace(temp,p)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['native','ci','database','lifecycle','hygiene']:parser.add_argument('--'+name,required=True)
    parser.add_argument('--frozen',required=True)
    args=parser.parse_args()
    report_paths={k:ROOT/getattr(args,k) for k in ['native','ci','database','lifecycle','hygiene']}
    reports={k:json.loads(p.read_text()) for k,p in report_paths.items()}
    frozen_path=ROOT/args.frozen;frozen=json.loads(frozen_path.read_text())
    if frozen['status']!='passed' or not frozen['current_discovery_database_inputs_match'] or not frozen.get('shared_dependencies_preserved'):raise ValueError('frozen-source verification/isolation failed')
    for name in ['ci','lifecycle','hygiene']:
        if frozen['reports'][name]!=str(report_paths[name].relative_to(ROOT)):raise ValueError('different frozen report '+name)
    native,ci,db=(reports[k] for k in ['native','ci','database'])
    if native['status']!='passed' or len(native['cases_passed'])!=8 or not native['inputs_unchanged'] or not native.get('native_log_privacy_passed') or not ci['passed'] or db['outcome']!='passed_database_foundation' or len(db['integration_cases_passed'])!=6:raise ValueError('required native/privacy/CI/database gates did not pass')
    if reports['lifecycle'].get('status')!='passed' or len(reports['lifecycle']['cases_passed'])!=8 or reports['hygiene'].get('status')!='passed' or len(reports['hygiene']['cases_passed'])!=5:raise ValueError('lifecycle/packaging gates failed')
    artifacts={}
    artifacts[args.frozen]=sha(frozen_path)
    for name,h in frozen['frozen_source_sha256'].items():
        if name.startswith(('internal/discovery/','internal/searchindex/','internal/postal/','internal/ingestion/','internal/platform/database/','internal/platform/httpapi/')) and sha(ROOT/name)!=h:raise ValueError('current discovery/database differs from verified frozen source '+name)
    for name,h in frozen['artifacts_sha256'].items():
        if Path(name).name=='.DS_Store':continue # macOS directory metadata is not test evidence
        if sha(frozen_path.parent/name)!=h:raise ValueError('frozen run evidence changed')
        artifacts[str((frozen_path.parent/name).relative_to(ROOT))]=h
    for kind,r in reports.items():
        for name,h in r['inputs_sha256'].items():
            if sha(ROOT/name)!=h:raise ValueError('changed verified input '+name)
            if name.startswith(frozen['source_directory']+'/'):artifacts[name]=h
        if relocation:=r.get('source_relocation'):
            if sha(ROOT/relocation['original_report'])!=relocation['original_report_sha256']:raise ValueError('original frozen report changed')
            artifacts[relocation['original_report']]=relocation['original_report_sha256']
        artifacts[str(report_paths[kind].relative_to(ROOT))]=sha(report_paths[kind])
        for name,h in r['artifacts_sha256'].items():
            if Path(name).name=='.DS_Store':continue
            p=report_paths[kind].parent/name
            if sha(p)!=h:raise ValueError('changed retained evidence '+str(p))
            artifacts[str(p.relative_to(ROOT))]=h
    runtime=ROOT/native['runtime_directory']
    for name,h in native['retained_files_sha256'].items():
        p=runtime/name
        if sha(p)!=h:raise ValueError('changed native artifact '+name)
        artifacts[str(p.relative_to(ROOT))]=h
    failed=[]
    for folder in ['dependency-isolation-repair','frozen-regressions']:
        for p in sorted((ROOT/'evidence/P11'/folder).glob('*/report.json')):
            if p==frozen_path:continue
            artifacts[str(p.relative_to(ROOT))]=sha(p)
            for name,h in json.loads(p.read_text()).get('artifacts_sha256',{}).items():
                if Path(name).name=='.DS_Store':continue
                if sha(p.parent/name)!=h:raise ValueError('historical verification output changed')
                artifacts[str((p.parent/name).relative_to(ROOT))]=h
    for p in sorted((ROOT/'evidence/P11/dispatch-log-review').glob('*/report.json')):
        artifacts[str(p.relative_to(ROOT))]=sha(p)
        for name,h in json.loads(p.read_text())['artifacts_sha256'].items():
            if sha(ROOT/name)!=h:raise ValueError('historical log review changed')
            artifacts[name]=h
    for p in sorted((ROOT/'evidence/P11/dispatch-runs').glob('*/report.json')):
        r=json.loads(p.read_text())
        if r['status']!='failed':continue
        failed.append(str(p.relative_to(ROOT)))
        artifacts[str(p.relative_to(ROOT))]=sha(p)
        for name,h in r['artifacts_sha256'].items():
            if sha(p.parent/name)!=h:raise ValueError('first failure changed')
            artifacts[str((p.parent/name).relative_to(ROOT))]=h
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    audit=ROOT/'evidence/P11/dispatch-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit.mkdir(parents=True)
    for name in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json']:shutil.copyfile(ROOT/name,audit/Path(name).name)
    inputs=dict(native['inputs_sha256'])
    for p in [Path(__file__),ROOT/'scripts/discovery/frozen_regressions.py',ROOT/'tests/testing/test_discovery_isolation.py',ROOT/'docs/development/DISCOVERY-CANDIDATE.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
    originals={'Self-Hosted Maps Server Prompt.md':'ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b','maps-deep-research-report.md':'d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82'}
    for name,h in originals.items():
        if sha(ROOT/name)!=h:raise ValueError('original source changed')
        inputs[name]=h
    state=json.loads((ROOT/'execution/STATE.json').read_text())
    tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    shared_before={p:(ROOT/p).read_bytes() for p in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json']}
    work_by_id={w['id']:w for w in tracker['work_packages']}
    # Independently reconstruct and hash the exact previous catalogue bytes.
    # Only the expected count and next injected migration version may change.
    names=['internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go']
    previous={names[0]:(ROOT/names[0]).read_text().replace('len(migrations) != 12','len(migrations) != 11')}
    previous[names[1]]=(ROOT/names[1]).read_text().replace('result.Versions != 12','result.Versions != 11').replace('applied != 12','applied != 11').replace('!= "12"','!= "11"').replace('migration{13, "0013_injected_failure.sql"','migration{12, "0012_injected_failure.sql"').replace('intentional migration 0013 failed','intentional migration 0011 failed').replace("VALUES(13,'0013_unknown.sql'","VALUES(12,'0012_unknown.sql'").replace('WHERE version=13','WHERE version=12').replace('migration{13, "0013_cancel.sql"','migration{12, "0012_cancel.sql"')
    expected=json.loads((ROOT/state['work_packages']['P03-W04']['evidence_path']).read_text())['inputs_sha256']
    for name,raw in previous.items():
        if hashlib.sha256(raw.encode()).hexdigest()!=expected[name]:raise ValueError('database catalogue changed beyond reviewed counters')
        p=audit/'previous-catalogues'/(Path(name).name+'.snapshot');p.parent.mkdir(exist_ok=True);p.write_text(raw)
    reuse=('Additive migration 0012 creates isolated public discovery candidate tables and indexes, grants maps_spatial SELECT and adds no activation, existing-table mutation or private grant. Existing migrations 0001-0011 and previously accepted application/native/browser inputs are unchanged. '
           'The only existing-source differences are two database test catalogues: count 11 advances to 12 and injected version 12 advances to 13, with a corrected diagnostic label. Reconstructed previous bytes match their recorded hashes. '
           'Fresh six-inventory PostgreSQL 18/PostGIS 3.6 database tests, eight discovery native inventories on PostgreSQL 16/PostGIS 3.4 and 30 schema-checked HTTPS observations validate current discovery inputs. Full CI/lifecycle/packaging pass in an archived frozen source copy, whose discovery/database inputs match the current workspace. Foreign in-progress routing profile code is preserved at that snapshot; no current whole-workspace pass is claimed. '
           'Prior domain-native/browser evidence is reused in its original scope after all other inputs/artifacts are verified unchanged; no new prior-suite invocation, rendered result, scenario pass, admitted source or production acceptance is claimed.')
    prepared=[]
    migration='internal/platform/database/sql/migrations/0012_public_discovery.sql'
    for group in ['work_packages','scenarios']:
        for key,row in state[group].items():
            accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
            if not accepted or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text())
            drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
            relevant=any(n.startswith('internal/platform/database/') for n in prior['inputs_sha256'])
            if not drift and not relevant:continue
            if set(drift)-set(names) or any(hashlib.sha256(previous[n].encode()).hexdigest()!=v['before'] for n,v in drift.items()):raise ValueError('unexpected predecessor drift '+key)
            for item in prior['artifacts']:
                if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('prior artifact changed '+item['path'])
            backup=audit/'previous-proofs'/group/key/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
            context=audit/(key+'-refresh.json');write(context,dict(id=key,changed_inputs=drift,previous_manifest=str(backup.relative_to(ROOT)),previous_manifest_sha256=sha(backup),reports={k:str(p.relative_to(ROOT)) for k,p in report_paths.items()},scope=reuse))
            rel=str(context.relative_to(ROOT))
            value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},migration:sha(ROOT/migration),rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in report_paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError('refresh invalid '+key+str(errors))
            prepared.append((group,key,path,value))
    scope='Verified inactive public P11-W02 maps slice: exact coordinate/PIN dispatch; sealed native Nominatim/P04 source intersection; typed feature details; coverage-filtered indexed category/bbox/metric-radius POIs; bounded encrypted release/query cursors; HTTPS/privacy/read-only/cancellation/capacity checks. Product and private-content routes remain unmounted; full work-package/source/scenario acceptance stays open.'
    target=ROOT/'evidence/P11/P11-W02/manifest.json'
    if target.exists():raise ValueError('preserve existing canonical proof explicitly before refresh')
    limitations=[
        'Inactive public maps engineering only. P11-W02/OG15 remain in_progress; no original scenarios advance. Private-content/ACL/product composition remains deferred under maps-first. The main routing checkpoint/current task, active resources and releases are preserved.',
        'Actual native arm64 Nominatim 5.3.2 and PostgreSQL 16/PostGIS 3.4 exercise tiny authored acquired OSM. Postal tables/coverage are explicitly structural fixtures, not a new P04 source-intake proof. The independent standard DB regression exercises all 12 migrations and six inventories on PostgreSQL 18/PostGIS 3.6. No actual India source/rights/coverage, exhaustive POIs, 1000-query relevance, language/confidence, amd64, physical device or production acceptance.',
        'Known unsupported relation geometry stays null and unsupported; no invented location. Effective source date stays null if absent. Native results are relevance candidates intersected with the exact owned source/release projection. Advanced prefix/autocomplete is not enabled.',
        'Metric membership is inclusive with an explicit 1 mm numerical allowance; unaltered native spheroidal distances agree with independent GeographicLib within 1 mm at the tested latitude. The second-India-latitude and full coverage/confidence/language corpus remain W03/original scenario obligations.',
        'PIN/coordinate dispatch independence is tested with a missing native adapter; no new physical native-engine outage is claimed here. Real W01 outage/recovery proof remains in its original historical scope. No browser input changed; no fresh rendered journey or route selection is claimed.',
        'Four nonqueued handler slots, finite response/query/POI bounds, native timeout and SQL cancellation/blocked-lock recovery are checked; no national throughput/whole-host-capacity claim. Test-only Unix trust is confined to a disposable network-disabled container with separate index/application DBs; it is not a deployment setting.',
        'First failed runs retained separately: '+', '.join(failed)+'. Authored fixture ordering, radius-boundary numerical difference, and integration-test compilation are engineering/harness observations; they are not source defects. An earlier functional pass logged synthetic queries/coordinates in upstream native access logs; its separate failed privacy review and original bytes remain retained. The current native server disables access logging before first request and raw logs pass explicit canary checks. No whole-unit lessons file is due.',
    ]
    proof=dict(schema_version=1,id='P11-W02',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
    if any((ROOT/p).read_bytes()!=raw for p,raw in shared_before.items()):raise ValueError('shared checkpoint changed during acceptance; no mutation applied')
    for group,key,path,value in prepared:
        write(path,value)
        if group=='work_packages':state['work_packages'][key]['input_sha256']=value['inputs_sha256'];work_by_id[key]['last_validated_at_utc']=now
    target.parent.mkdir(parents=True);write(target,proof)
    slice_record=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
    state_path=ROOT/'execution/STATE.json'
    state['work_packages']['P11-W02']=dict(id='P11-W02',status='in_progress',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=slice_record,scope=scope)
    events=[json.loads(line) for line in (report_paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
    count=sum(x.get('Action')=='pass' and 'Test' in x and '/' not in x['Test'] for x in events)
    state.update(search_discovery_acceptance=str(target.relative_to(ROOT)),search_discovery_evidence={**{k:str(p.relative_to(ROOT)) for k,p in report_paths.items()},'frozen_source':args.frozen},search_discovery_frozen_ci_methods_passed=count,updated_at_utc=now);write(state_path,state)
    tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    work=next(w for w in tracker['work_packages'] if w['id']=='P11-W02');work.update(status='in_progress',last_validated_at_utc=now,maps_implementation=slice_record,execution_note=scope)
    next(u for u in tracker['implementation_units'] if u['id']=='OG15')['status']='in_progress';write(tracker_path,tracker)
    cp_path=ROOT/'execution/CHECKPOINT.json';cp=json.loads(cp_path.read_text())
    cp.setdefault('parallel_maps_work',{})['P11-W02']=dict(unit_id='OG15',status='maps_slice_verified',evidence_path=str(target.relative_to(ROOT)),next_safe_action='P11-W03 synthetic coverage/language/confidence engineering using the verified public discovery slice; preserve private/session deferral and source gates.')
    cp['updated_at_utc']=now;write(cp_path,cp)
    write(audit/'receipt.json',dict(status='passed',scope=scope,full_work_package_status='in_progress',main_checkpoint_preserved=cp['current_task_id'],reports={k:str(p.relative_to(ROOT)) for k,p in report_paths.items()},prior_proofs_refreshed=[key for _,key,_,_ in prepared],refresh_scope=reuse,first_failures=failed,new_original_scenarios_passed=0,source_originals_sha256=originals))
    print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))

if __name__=='__main__':main()
