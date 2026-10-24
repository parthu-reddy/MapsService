#!/usr/bin/env python3
"""Admit scoped W05 engineering evidence; preserve prior proof and all failures."""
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

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path,current=True):
    path=path.resolve();path.relative_to(ROOT/'evidence');value=json.loads(path.read_text())
    for name,digest in value['artifacts_sha256'].items():
        if sha(path.parent/name)!=digest:raise ValueError('changed artifact '+name)
    if current:
        for name,digest in value['inputs_sha256'].items():
            if sha(ROOT/name)!=digest:raise ValueError('changed input '+name)
    return value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=Path,required=True);parser.add_argument('--ci',type=Path,required=True)
    args=parser.parse_args();paths={'jobs':args.jobs.resolve(),'ci':args.ci.resolve()}
    records={name:read(path) for name,path in paths.items()};jobs=records['jobs'];ci=records['ci']
    if jobs.get('status')!='passed' or jobs.get('errors') or len(jobs.get('cases_passed',[]))!=10 or not jobs.get('originals_preserved'):raise ValueError('incomplete native jobs proof')
    if ci.get('passed') is not True or ci.get('errors'):raise ValueError('CI not passed')
    if any(c['exit_code'] for r in records.values() for c in r['commands']):raise ValueError('accepted command/cleanup failure')
    raw=(paths['jobs'].parent/'native-integration.stdout').read_text()
    for marker in ['real_errno=ENOSPC','parse_mtime_unchanged=true','actual committed DB effect reconciled','cancel_mode=signal','cancel_mode=timeout','stages=[hash_verified decoded]','no_orphan_sql=true']:
        if marker not in raw:raise ValueError('missing native observation '+marker)
    peak=re.search(r'worker_cgroup_memory_peak=(\d+)',raw);cap=re.search(r'worker_cgroup_memory_max=(\d+)',raw)
    if not peak or not cap or not 0<int(peak[1])<int(cap[1]) or int(cap[1])!=268435456:raise ValueError('missing bounded worker evidence')
    if jobs['command_invocations']<35 or jobs['retained_candidate_histories']<10:raise ValueError('missing actual command/history evidence')
    inputs={};artifacts={}
    for name,r in records.items():
        inputs.update(r['inputs_sha256']);path=paths[name];artifacts[str(path.relative_to(ROOT))]=sha(path)
        for name,digest in r['artifacts_sha256'].items():artifacts[str((path.parent/name).relative_to(ROOT))]=digest
    for name,digest in jobs['original_source_sha256'].items():
        if sha(ROOT/name)!=digest:raise ValueError('original source changed')
        inputs[name]=digest
    inputs.update({str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),'Makefile':sha(ROOT/'Makefile')})
    historical=[]
    for path in sorted((ROOT/'evidence/P04/job-runs').glob('*/report.json')):
        if path.resolve()==paths['jobs']:continue
        value=read(path,current=False);historical.append(str(path.relative_to(ROOT)));artifacts[str(path.relative_to(ROOT))]=sha(path)
        for name,digest in value['artifacts_sha256'].items():artifacts[str((path.parent/name).relative_to(ROOT))]=digest
    for path in (ROOT/'evidence/P04/jobs-development-attempts').rglob('*'):
        if path.is_file():artifacts[str(path.relative_to(ROOT))]=sha(path)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat();stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P04/jobs-acceptance'/stamp;audit.mkdir(parents=True)
    state_path=ROOT/'execution/STATE.json';tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state=json.loads(state_path.read_text());tracker=json.loads(tracker_path.read_text());work={w['id']:w for w in tracker['work_packages']}
    if work['P04-W01']['status']!='locally_verified':raise ValueError('W01 prerequisite not accepted')
    reuse='Only a new Makefile target and separate jobs package/command were added. Every previously recorded implementation input except the verified appended Makefile target is unchanged. Prior native database/ingestion/postal/quality/OSM/lifecycle/hygiene/browser/engine evidence is reused within its original scope; no fresh native regression or browser run is claimed. Current full local CI covers all Go packages and current HTTP/build/contracts.'
    limitations=[
      'Tiny synthetic acquired GeoJSON adapter only; no actual India import, source/rights admission, PBF/national build, product activation, authentication/RBAC or production readiness.',
      'Jobs checkpoint acquisition, parsed output and atomic PostGIS staging. Integration of postal/OSM/engine-build adapters, admission/promotion and compatible dataset pointers belongs to later work. No active pointer exists in this adapter.',
      'Operator-private local Unix filesystem requires file locks, atomic rename and file/directory fsync. Process-kill recovery was measured; host power-loss/storage-controller guarantees and distributed quota coordination were not established.',
      'Two workers/32 candidate histories per workspace; eight attempts/64 events; 8 MiB default and 16 MiB maximum logical scratch. Outer native worker is one CPU/64 PIDs/256 MiB. Local parser/SQL deadlines and actual 2 MiB tmpfs ENOSPC were tested, not national capacity.',
      'Source checksum/config identity, parsed hashes and every persisted source/canonical feature reconcile a lost database commit without duplicate effects. Completed parser files retain their mtime/hash through actual SIGKILL recovery.',
      'Workspace owner metadata is not product authentication. Failed/cancelled cleanup removes only fixed scratch names and retains immutable histories; no SQL/recursive/source/serving deletion occurs. Candidate/history quota exhaustion needs a separate reviewed archival policy.',
      'Storage metrics count acknowledged logical writes and observed partial failure. Process-killed uncheckpointed writes and filesystem allocation overhead are not recovered counters.',
      'First barrier-observer failure, cancellation error mismatch and overall-deadline/parser-oracle mismatch are preserved. Later passing intermediate proof was superseded after initialization/fsync/object-identity hardening; no automatic retry or combined full-suite claim.',reuse]
    prepared=[]
    suffix=b'\n.PHONY: ingestion-jobs-test\ningestion-jobs-test:\n\t$(PYTHON) scripts/implementation/probe_jobs.py\n'
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text())
            drift=[name for name,digest in prior['inputs_sha256'].items() if sha(ROOT/name)!=digest]
            if not drift:continue
            if not identifier.startswith(('P03-','P04-')) or drift!=['Makefile']:raise ValueError('unexpected prior drift '+identifier+str(drift))
            body=(ROOT/'Makefile').read_bytes()
            if not body.endswith(suffix) or hashlib.sha256(body[:-len(suffix)]).hexdigest()!=prior['inputs_sha256']['Makefile']:raise ValueError('Makefile changed beyond additive target')
            for artifact in prior['artifacts']:
                if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('historical artifact changed')
            context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs={'Makefile':dict(before=prior['inputs_sha256']['Makefile'],after=sha(ROOT/'Makefile'))},current_reports={name:str(p.relative_to(ROOT)) for name,p in paths.items()},scope=reuse),indent=2)+'\n')
            rel=str(context.relative_to(ROOT))
            value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],
              'inputs_sha256':{**prior['inputs_sha256'],'Makefile':sha(ROOT/'Makefile'),rel:sha(context)},
              'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,value))
    def proof(identifier,scope):return dict(schema_version=1,id=identifier,status='passed',scope=scope,command=[sys.executable,'scripts/implementation/probe_jobs.py'],started_at_utc=jobs['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=name,sha256=digest) for name,digest in sorted(artifacts.items())],limitations=limitations)
    accepted=proof('P04-W05','Bounded inactive GeoJSON jobs: durable checkpoints, concurrency/retry/idempotency, parser/SQL cancellation, quotas, actual scratch ENOSPC and owner-safe cleanup on tiny synthetic inputs.')
    if errors:=evidence_errors(ROOT,accepted,inputs):raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='additive_job_target_current_ci_and_unchanged_implementation_evidence_reuse')
    path=ROOT/work['P04-W05']['evidence_target'];save(path,accepted)
    work['P04-W05'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Tiny synthetic acquired-GeoJSON jobs locally verify checkpoints, killed-worker resume, commit reconciliation, quotas, parser/SQL cancellation, actual ENOSPC and owner-safe inactive scratch cleanup. Other adapter integrations, actual-source admission and production release remain separate.')
    state['work_packages']['P04-W05']=dict(id='P04-W05',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['jobs'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    for number,scope in [(20,'Concurrent local and cross-workspace job locking; repeated/lost-response retries preserve exact features and output digest'),(21,'Actual SIGKILL after parsed checkpoint, preserved parser hash/mtime, retained interruption and clean-build output equivalence; actual lost DB commit reconciliation'),(22,'Real 2 MiB tmpfs ENOSPC with partial scratch and explicit failed state; retry succeeds while synthetic live HTTP/serving A stays unchanged'),(23,'Actual SIGTERM and SQL deadline stop worker/locks/backend work; independent parser deadline enters decoded bounded input and never stages'),(26,'Owner/exclusive-lock/status/entry-allowlisted cleanup deletes only failed inactive scratch; original/prior/active/unrelated sentinels and immutable events remain')]:
        identifier=f'P04-T{number:03d}';path=ROOT/'evidence/P04/scenarios'/identifier/'manifest.json';save(path,proof(identifier,scope));state['scenarios'][identifier]=dict(status='passed',scope='engineering_inactive_jobs',evidence_path=str(path.relative_to(ROOT)),run_id=paths['jobs'].parent.name)
    index=next(i for i,c in enumerate(ci['commands']) if '-json' in c['argv'])
    events=[json.loads(line) for line in (paths['ci'].parent/(str(index)+'.stdout')).read_text().splitlines() if line.startswith('{')]
    methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='P04-W06 remains blocked by P01-W05 and source admission/rights gates; source follow-up stays parked. Continue independent P05-W01 under OG05 (OIDC/BFF sessions, privileged MFA and test identities), whose P03-W02/W03 prerequisites are accepted. Read its plan/checklist/validation and actual available prerequisite lessons first. Preserve current previews, original/uploaded resources, failed evidence and serving data; no actual India import, national build, paid provisioning or whole-unit lessons. OG04 T008/T010 remain open until their owning identity/data integrations.'
    state.update(active_unit_id='OG05',current_work_package_id='P05-W01',updated_at_utc=now,ingestion_jobs_evidence=str(paths['jobs'].relative_to(ROOT)),ingestion_jobs_native_cases_passed=10,foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),application_service_tests_executed=methods)
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text());checkpoint.update(current_task_id='P05-W01',updated_at_utc=now,next_safe_action=next_action,ingestion_jobs_evidence=state['ingestion_jobs_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'])
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(accepted='P04-W05',recorded_at_utc=now,command=sys.argv,current_reports={name:str(p.relative_to(ROOT)) for name,p in paths.items()},native_cases=10,go_top_level_methods=methods,worker_memory_peak_bytes=int(peak[1]),worker_memory_limit_bytes=int(cap[1]),command_invocations=jobs['command_invocations'],candidate_histories=jobs['retained_candidate_histories'],historical_attempts=historical,refreshed_prior_manifests=len(prepared),whole_unit_accepted=False,next_work='P05-W01',blocked_work='P04-W06')
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
