#!/usr/bin/env python3
"""Accept bounded P04-W03 quality evidence and version affected prior proof."""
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
    r=json.loads(path.read_text())
    for n,h in r['artifacts_sha256'].items():
        if sha(path.parent/n)!=h:raise ValueError('changed run artifact '+n)
    if current:
        for n,h in r['inputs_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('changed current input '+n)
    return r

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quality',type=Path,required=True);parser.add_argument('--ci',type=Path,required=True)
    args=parser.parse_args();paths={'quality':args.quality.resolve(),'ci':args.ci.resolve()}
    records={k:read(p) for k,p in paths.items()};q=records['quality'];ci=records['ci']
    if q.get('status')!='passed' or q.get('errors') or len(q.get('cases_passed',[]))!=11:raise ValueError('incomplete native quality run')
    if ci.get('passed') is not True or ci.get('errors'):raise ValueError('CI failed')
    if any(c['exit_code'] for c in q['commands']+ci['commands']):raise ValueError('failed command/cleanup')
    raw=(paths['quality'].parent/'native-integration.stdout').read_text()
    peak=re.search(r'worker_cgroup_memory_peak=(\d+)',raw);limit=re.search(r'worker_cgroup_memory_max=(\d+)',raw)
    if not peak or not limit or not 0<int(peak[1])<int(limit[1]) or int(limit[1])!=268435456:raise ValueError('missing actual worker resource proof')
    # Reports/decisions are actual retained artifacts, not a zero-case green.
    report_paths=list((paths['quality'].parent/'review-artifacts').glob('*.quality.json'))
    decision_paths=list((paths['quality'].parent/'review-artifacts').glob('*.decision.json'))
    if len(report_paths)<12 or len(decision_paths)<6:raise ValueError('missing retained quality artifacts')
    for p in report_paths+decision_paths:
        r=json.loads(p.read_text())
        if r['production_admitted'] is not False:raise ValueError('fixture admission confusion')
    inputs={};artifacts={}
    for name,r in records.items():
        inputs.update(r['inputs_sha256']);p=paths[name];artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for n,h in q['original_source_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('original source changed')
        inputs[n]=h
    inputs['Makefile']=sha(ROOT/'Makefile');inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
    historical=[]
    for p in sorted((ROOT/'evidence/P04/quality-runs').glob('*/report.json')):
        if p.resolve()==paths['quality']:continue
        r=read(p,current=False);historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in r['artifacts_sha256'].items():artifacts[str((p.parent/n).relative_to(ROOT))]=h
    for p in (ROOT/'evidence/P04/quality-development-attempts').rglob('*.json'):
        historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat();stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P04/quality-acceptance'/stamp;audit.mkdir(parents=True)
    state_path=ROOT/'execution/STATE.json';tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state=json.loads(state_path.read_text());tracker=json.loads(tracker_path.read_text());work={w['id']:w for w in tracker['work_packages']}
    for dep in work['P04-W03']['dependencies']:
        if work[dep]['status']!='locally_verified':raise ValueError('unaccepted prerequisite '+dep)
    reuse='Existing application, migration/roles, lifecycle/readiness/HTTP/TLS, browser, ingestion and postal implementations are byte-unchanged. Makefile only appends quality-test. Prior scoped native/browser results are reused explicitly; current CI compiles integration sources and runs all ordinary race/HTTP/type/build/contract checks. No fresh browser, prior native suite, hosted CI or whole-product acceptance is claimed.'
    limitations=[
        'Tiny synthetic acquired sources only. Official-labelled fixtures are self-authored, not official sources. There is no admitted active product release or actual-source baseline/review, rights, coverage, national capacity or production admission.',
        'The Go operator tool uses read-only PostGIS transactions and immutable local files. Invalid source geometry stays quarantined and repairs stay previews; even explicit review approval has production_admitted=false. Authenticated product review roles and admitted derivative releases remain their owning later integrations.',
        'Collapsed/GeometryCollection repairs remain visible and cannot be approved as polygon repairs. Invalid originals have null area/perimeter/delta; absolute preview structure and metrics are explicit. Valid holes/islands remain unmodified. All reports require review.',
        'WGS84 metric oracles use separately invoked checksum-pinned GeographicLib 2.1 polygon accumulation at 10 and 30 degrees latitude. Tolerance is 0.002 square metres and 0.000002 metres. Very broad or invalid shapes have unavailable metrics; this is not survey accuracy or full-source visual acceptance.',
        'Canonical EWKB/lexical source JSON are independent of the labelled display simplification/grid. Near-gap diagnostics measure WGS84 length between planar closest endpoints; they are not a global geodesic-minimum claim. Exact disjoint topology and shared-edge classification never use a proximity tolerance.',
        'The first native nine-case run failed: geography distance tolerance returned zero for a tiny disjoint gap. It is retained unchanged. The corrected nine-case pass preceded the final 11-case budget/coordinate/metadata/lexical tests and is retained as superseded evidence. No automatic retries.',
        'Go worker is native Linux arm64; pinned PostGIS is amd64 emulated. Memory peak covers test parent and CLI children under a 256 MiB cap, not production capacity. The 32-feature/496-pair, 8 MiB report and time budgets are tiny engineering limits.',reuse
    ]
    prepared=[]
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text())
            drift=[n for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h]
            if not drift:continue
            if set(drift)!={'Makefile'} or not identifier.startswith(('P03-','P04-')):raise ValueError('unexpected existing proof drift '+identifier+str(drift))
            for a in prior['artifacts']:
                if sha(ROOT/a['path'])!=a['sha256']:raise ValueError('changed historical artifact '+a['path'])
            # Verify this really is just the appended target rather than blanket hash replacement.
            prior_body=(ROOT/'Makefile').read_bytes();suffix=b'\n.PHONY: quality-test\nquality-test:\n\t$(PYTHON) scripts/implementation/probe_quality.py\n'
            if not prior_body.endswith(suffix) or hashlib.sha256(prior_body[:-len(suffix)]).hexdigest()!=prior['inputs_sha256']['Makefile']:raise ValueError('Makefile changed beyond appended target')
            cp=audit/(identifier+'-unchanged-implementation.json')
            cp.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(path),changed_input='Makefile',before=prior['inputs_sha256']['Makefile'],after=sha(ROOT/'Makefile'),scope=reuse,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()}),indent=2)+'\n')
            rel=str(cp.relative_to(ROOT));value={**prior,'finished_at_utc':now,'command':['python3',*sys.argv],
                'inputs_sha256':{**prior['inputs_sha256'],'Makefile':sha(ROOT/'Makefile'),rel:sha(cp)},
                'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(cp)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,value))
    def proof(identifier,scope):
        return dict(schema_version=1,id=identifier,status='passed',scope=scope,command=['make','quality-test'],started_at_utc=q['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    accepted=proof('P04-W03','Native inactive quality/quarantine, explicitly reviewed repair previews, full-precision lineage, independently checked geodesic metrics and stratified drift reports on tiny acquired synthetic sources.')
    if errors:=evidence_errors(ROOT,accepted,inputs):raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='explicit_unchanged_implementation_reuse_after_appended_quality_make_target')
    path=ROOT/work['P04-W03']['evidence_target'];save(path,accepted)
    work['P04-W03'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Tiny synthetic native quality/quarantine/explicit-review, canonical/display precision, WGS84 metrics and stratified drift accepted. Actual-source review/admission and downstream production releases remain open.')
    state['work_packages']['P04-W03']=dict(id='P04-W03',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['quality'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    descriptions={7:'QA coordinate rejection without clamping; inherited W01 acquisition and coordinate rules',10:'Invalid official-labelled synthetic polygon quarantined unchanged; no silent repair/publication',11:'Split/collapse/collection previews, explicit hash-bound review, decline/stale/collision and no admission',12:'Quality preserves valid canonical holes/islands and source precision; W02 import proof retained',13:'Tiny positive common canonical edge survives display collapse; canonical hash and lineage independent',14:'Spheroidal area/perimeter match independent two-latitude WGS84 polygon oracle',27:'Record/geography-specific state/PIN/count/missing-island drift with explicit decline; actual admitted-source comparison remains W06'}
    for n,desc in descriptions.items():
        cid=f'P04-T{n:03d}';path=ROOT/'evidence/P04/scenarios'/cid/'manifest.json';value=proof(cid,desc)
        # Preserve shared W01/W02 evidence inside the extended scenario too.
        if path.exists():
            old=json.loads(path.read_text());value['artifacts']+=old['artifacts'];value['limitations']+=['Prior W01/W02 scenario proof is retained cumulatively; this adds the W03 quality boundary.']
        save(path,value);state['scenarios'][cid]=dict(status='passed',scope='engineering_source_quality',evidence_path=str(path.relative_to(ROOT)),run_id=paths['quality'].parent.name)
    next_action='Continue P04-W04 under OG06: read exact plan/validation and accepted W01/P02-W04 proof, then implement bounded reference-complete synthetic OSM graph/basemap/search inputs and stable type-qualified public feature/POI subset. P04-W05 remains separately eligible. Actual-source follow-up stays parked; W06 waits on W04/W05/P01-W05. Preserve originals, uploads, previews and failures. No actual India import/admission, national build, paid provisioning or whole-unit lessons; OG04 T008/T010 remain open.'
    idx=next(i for i,c in enumerate(ci['commands']) if '-json' in c['argv'])
    events=[json.loads(l) for l in (paths['ci'].parent/(str(idx)+'.stdout')).read_text().splitlines() if l.startswith('{')]
    methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    state.update(active_unit_id='OG06',current_work_package_id='P04-W04',updated_at_utc=now,quality_evidence=str(paths['quality'].relative_to(ROOT)),quality_native_cases_passed=11,foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),application_service_tests_executed=methods)
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text())
    checkpoint.update(current_task_id='P04-W04',updated_at_utc=now,next_safe_action=next_action,quality_evidence=state['quality_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'])
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(accepted='P04-W03',recorded_at_utc=now,command=sys.argv,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},native_cases=11,go_top_level_methods=methods,worker_cgroup_memory_peak_bytes=int(peak[1]),worker_cgroup_memory_limit_bytes=int(limit[1]),retained_reports=len(report_paths),retained_decisions=len(decision_paths),historical_attempts=historical,refreshed_prior_manifests=len(prepared),whole_unit_accepted=False,next_work='P04-W04')
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
