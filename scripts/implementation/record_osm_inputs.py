#!/usr/bin/env python3
"""Accept bounded W04 evidence with current native regressions and preserved history."""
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
    path=path.resolve();path.relative_to(ROOT/'evidence');r=json.loads(path.read_text())
    for n,h in r['artifacts_sha256'].items():
        if sha(path.parent/n)!=h:raise ValueError('changed run artifact '+n)
    if current:
        for n,h in r['inputs_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('changed current input '+n)
    return r

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--osm',type=Path,required=True);parser.add_argument('--regressions',type=Path,required=True)
    args=parser.parse_args();paths={'osm':args.osm.resolve(),'regressions':args.regressions.resolve()}
    records={k:read(p) for k,p in paths.items()}
    regression=records['regressions']
    if regression.get('status')!='passed' or regression.get('errors') or len(regression['reports'])!=7:raise ValueError('incomplete regressions')
    for name,path in regression['reports'].items():paths[name]=(ROOT/path).resolve();records[name]=read(paths[name])
    for name,count in [('osm',8),('ingestion',9),('postal',10),('quality',11),('lifecycle',8),('hygiene',5)]:
        r=records[name]
        if r.get('status')!='passed' or r.get('errors') or len(r['cases_passed'])!=count:raise ValueError('incomplete native acceptance '+name)
    if records['database'].get('outcome')!='passed_database_foundation' or records['database'].get('errors') or len(records['database']['integration_cases_passed'])!=6:raise ValueError('database regression failed')
    if records['ci'].get('passed') is not True or records['ci'].get('errors'):raise ValueError('CI failed')
    if any(c['exit_code'] for n in ['osm','regressions','ci'] for c in records[n]['commands']):raise ValueError('failed accepted command/cleanup')
    osm=records['osm'];raw=(paths['osm'].parent/'native-integration.stdout').read_text()
    peak=re.search(r'worker_cgroup_memory_peak=(\d+)',raw);cap=re.search(r'worker_cgroup_memory_max=(\d+)',raw);size=re.search(r'candidate_persistent_and_index_bytes=(\d+)',raw)
    if not peak or not cap or not size or not 0<int(peak[1])<int(cap[1]) or int(cap[1])!=268435456:raise ValueError('missing bounded resource evidence')
    if osm['command_invocations']!=14 or osm['bundle_count']!=4 or osm['originals_preserved'] is not True:raise ValueError('incomplete actual CLI/artifact evidence')
    inputs={};artifacts={}
    for name,r in records.items():
        inputs.update(r['inputs_sha256']);path=paths[name];artifacts[str(path.relative_to(ROOT))]=sha(path)
        for n,h in r['artifacts_sha256'].items():artifacts[str((path.parent/n).relative_to(ROOT))]=h
    for n,h in osm['original_source_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('changed original source '+n)
        inputs[n]=h
    inputs.update({str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),'Makefile':sha(ROOT/'Makefile')})
    historical=[]
    for p in sorted((ROOT/'evidence/P04/osm-input-runs').glob('*/report.json')):
        if p.resolve()==paths['osm']:continue
        r=read(p,current=False);historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for p in (ROOT/'evidence/P04/osm-development-attempts').rglob('*'):
        if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat();stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P04/osm-acceptance'/stamp;audit.mkdir(parents=True)
    state_path=ROOT/'execution/STATE.json';tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state=json.loads(state_path.read_text());tracker=json.loads(tracker_path.read_text());work={w['id']:w for w in tracker['work_packages']}
    for dep in work['P04-W04']['dependencies']:
        if work[dep]['status']!='locally_verified':raise ValueError('unaccepted prerequisite '+dep)
    migration='internal/platform/database/sql/migrations/0004_osm_candidates.sql'
    reuse='Migration 0004 adds inactive OSM candidate tables/indexes and grants only ingestion SELECT/INSERT. Existing Go service/client, acquired-object, postal and QA behavior and migrations 0001–0003 are byte-unchanged. Current six-case database, nine-case acquired-object, ten-case postal, eleven-case QA, eight-case lifecycle, five-case hygiene and CI regressions verify the expanded build. Only two database tests update the frozen expected migration count/future injected version and Makefile appends osm-input-test. Unchanged browser, TLS/readiness, telemetry/resource and P02 native engine behavior reuse prior scoped evidence; no fresh browser, engine build, hosted CI or whole-product acceptance is claimed.'
    limitations=[
      'Tiny self-authored synthetic OSM XML and inactive candidates only. No actual India import, PBF/large-source adapter, data rights/admission, country coverage, engine build/compatibility, exhaustive POI inventory, national capacity or production acceptance.',
      'Bounded plain OSM 0.6 XML adapter: 1 MiB, 1000 elements, 10000 references; config/category/area rules and transform version are hash-pinned. Graph/basemap inputs are the exact complete XML; search input is a tagged owned subset. Positive int64 OSM identifiers are transported as type-qualified strings.',
      'No coordinate snapping, clipping, repair or inferred road edges. Ordered node/member references, access/grade/oneway/turn-restriction evidence remain byte-exact. Relations retain null/unsupported geometry and their original XML members, including nested/cyclic references, without expansion.',
      'PostGIS stores indexed inactive geometries and provenance. Missing references reject before export; malformed/invalid derivatives reject without committed candidate rows. Exports happen before staging, so failed DB staging can retain an inactive complete bundle. Occupied outputs reject; W05 owns checkpoint/idempotency/quota/cleanup behavior.',
      'The first native attempt failed before worker startup because its writable bundle mountpoint was absent under a read-only mount. The fixed eight-case passing run is preserved as superseded; the current eight-case run adds an exact source-manifest export, serving-role read-denial checks and persistent/index sizing. No automatic retries.',
      'All seven regression suites passed on first execution. The initial aggregate collector failed only because lifecycle produced multiple report directories. Corrected explicit-report selection was replayed against the retained seven stdout/stderr outputs with original command times; product suites were not rerun. The collector failure and intermediate replay remain retained.',
      'Actual index plans use enable_seqscan=off only to prove eligibility on tiny data, with independent category-result checks. This is not representative planner/performance evidence. Native arm64 Go worker/test parent and CLI children are capped at 256 MiB; PostGIS runs amd64-emulated. Resource figures are local observations only.',reuse
    ]
    # Version prior proof narrowly. Its owning behavior is unchanged; refresh
    # only inspected drift and add migration/context digests plus current reports.
    allowed={'Makefile','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'}
    prepared=[]
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text())
            drift=[n for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h]
            if not drift:continue
            if not identifier.startswith(('P03-','P04-')) or not set(drift)<=allowed:raise ValueError('unexpected prior proof drift '+identifier+str(drift))
            for a in prior['artifacts']:
                if sha(ROOT/a['path'])!=a['sha256']:raise ValueError('changed historical artifact '+a['path'])
            if 'Makefile' in drift:
                suffix=b'\n.PHONY: osm-input-test\nosm-input-test:\n\t$(PYTHON) scripts/implementation/probe_osm_inputs.py\n'
                body=(ROOT/'Makefile').read_bytes()
                if not body.endswith(suffix) or hashlib.sha256(body[:-len(suffix)]).hexdigest()!=prior['inputs_sha256']['Makefile']:raise ValueError('Makefile changed beyond appended target')
            cp=audit/(identifier+'-refresh.json')
            cp.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs={n:dict(before=prior['inputs_sha256'][n],after=sha(ROOT/n)) for n in drift},added_migration=migration,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},scope=reuse),indent=2)+'\n')
            rel=str(cp.relative_to(ROOT));value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],
              'inputs_sha256':{**prior['inputs_sha256'],**{n:sha(ROOT/n) for n in drift},migration:sha(ROOT/migration),rel:sha(cp)},
              'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(cp)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,value))
    def proof(identifier,scope):
        return dict(schema_version=1,id=identifier,status='passed',scope=scope,command=[sys.executable,'scripts/implementation/probe_osm_inputs.py'],started_at_utc=osm['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    accepted=proof('P04-W04','Native bounded complete OSM graph/basemap/search inputs, unchanged grade-separated topology and release-scoped indexed public feature/POI subset on tiny acquired synthetic sources.')
    if errors:=evidence_errors(ROOT,accepted,inputs):raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='additive_osm_migration_current_native_regressions_and_unchanged_evidence_reuse')
    path=ROOT/work['P04-W04']['evidence_target'];save(path,accepted)
    work['P04-W04'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Tiny synthetic plain OSM XML preparation, complete references, exact topology preservation and indexed type-qualified public subset locally verified. Actual PBF/large sources, rights/admission, engine builds and product release remain separately gated.')
    state['work_packages']['P04-W04']=dict(id='P04-W04',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['osm'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    for n,scope in [(17,'Complete way/node/nested relation checks; missing node, via, way and nested relation reject before build inputs/staging'),(18,'Under-2-metre flyover/service nodes stay distinct; original access/layer/oneway/restriction and node order unchanged'),(19,'Type-qualified node/way/relation IDs, large string IDs, nullable unknown fields, stable source/config mapping across revisions and owned indexes')]:
        cid=f'P04-T{n:03d}';path=ROOT/'evidence/P04/scenarios'/cid/'manifest.json';save(path,proof(cid,scope));state['scenarios'][cid]=dict(status='passed',scope='engineering_osm_preparation',evidence_path=str(path.relative_to(ROOT)),run_id=paths['osm'].parent.name)
    ci=records['ci'];idx=next(i for i,c in enumerate(ci['commands']) if '-json' in c['argv'])
    events=[json.loads(l) for l in (paths['ci'].parent/(str(idx)+'.stdout')).read_text().splitlines() if l.startswith('{')]
    methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='Continue P04-W05 under OG06: read exact job/checkpoint/quota/cancellation/cleanup scenarios and accepted W01/W04 proofs. Implement isolated inactive candidate jobs with stable source/config identity, interruption/retry/idempotency, resource limits and owner-safe failed-inactive cleanup. W06 still waits on W05 and P01-W05. Source follow-up remains parked; preserve originals, uploads, current previews, active resources and failed evidence. No actual India import/admission, national build, paid provisioning or whole-unit lessons; OG04 T008/T010 remain open.'
    state.update(active_unit_id='OG06',current_work_package_id='P04-W05',updated_at_utc=now,osm_input_evidence=str(paths['osm'].relative_to(ROOT)),osm_input_native_cases_passed=8,osm_regression_evidence=str(paths['regressions'].relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),application_service_tests_executed=methods)
    for name,key in [('database','foundation_database_evidence'),('lifecycle','foundation_lifecycle_evidence'),('hygiene','foundation_hygiene_evidence'),('ingestion','ingestion_staging_evidence'),('postal','postal_import_evidence'),('quality','quality_evidence')]:state[key]=str(paths[name].relative_to(ROOT))
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text());checkpoint.update(current_task_id='P04-W05',updated_at_utc=now,next_safe_action=next_action,osm_input_evidence=state['osm_input_evidence'],osm_regression_evidence=state['osm_regression_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'])
    for key in ['foundation_database_evidence','foundation_lifecycle_evidence','foundation_hygiene_evidence','ingestion_staging_evidence','postal_import_evidence','quality_evidence']:checkpoint[key]=state[key]
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(accepted='P04-W04',recorded_at_utc=now,command=sys.argv,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},native_cases=8,go_top_level_methods=methods,worker_cgroup_memory_peak_bytes=int(peak[1]),worker_cgroup_memory_limit_bytes=int(cap[1]),candidate_persistent_and_index_bytes=int(size[1]),exported_bundle_bytes=osm['exported_bundle_bytes'],command_invocations=osm['command_invocations'],historical_attempts=historical,refreshed_prior_manifests=len(prepared),whole_unit_accepted=False,next_work='P04-W05')
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
