#!/usr/bin/env python3
"""Admit hygiene/UI evidence and narrowly refresh CI-only guard changes."""
from pathlib import Path
import argparse,datetime,hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify(path,passed):
    path=path.resolve();path.relative_to(ROOT/'evidence/P03')
    record=json.loads(path.read_text())
    if record.get('errors') or not passed(record):raise ValueError('Unsuccessful evidence '+str(path))
    for name,digest in record['inputs_sha256'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Changed evidence input '+name)
    for name,digest in record['artifacts_sha256'].items():
        if sha(path.parent/name)!=digest:raise ValueError('Changed evidence artifact '+name)
    return record

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['hygiene','browser','ci','rejections']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--prior-failure',type=Path,action='append',default=[],help='Retain failed artifact hashes; historical source drift is expected')
    args=parser.parse_args()
    records={
        'hygiene':verify(args.hygiene,lambda d:d.get('status')=='passed'),
        'browser':verify(args.browser,lambda d:d.get('outcome')=='passed_foundation_browser_e2e'),
        'ci':verify(args.ci,lambda d:d.get('passed') is True),
        'rejections':verify(args.rejections,lambda d:d.get('passed') is True)}
    required=['ActualRawAndSecretInputsExcludedFromGitCandidates','RealGitAddAndArchiveKeepSmallChecksumManifestOnly',
              'ForcedRawAndSecretStagingRejectedWithoutContentEcho','ActualDockerUploadAndExportContainOnlyApplicationBinaries',
              'OriginalSpecificationsLocksAndIndependentVolumePreserved']
    if records['hygiene']['cases_passed']!=required or not records['hygiene']['independent_volume_preserved']:
        raise ValueError('Incomplete hygiene acceptance')
    browser=records['browser']
    if browser['selection']['kind']!='full_foundation_inventory' or browser['stats']['expected']!=60 or any(browser['stats'][k] for k in ['unexpected','skipped','flaky']):
        raise ValueError('Require fresh complete 60-cell foundation matrix')
    if len(records['rejections']['commands'])!=2 or any(not c['exit_code'] for c in records['rejections']['commands']):
        raise ValueError('Both deliberate CI defects must reject')
    # Refresh only the CI guard/test and the raw-browser-report ignore rule.
    # The database/lifecycle/HTTP implementations and their native assertions
    # must remain byte identical; their previous native runs are reused openly.
    allowed={'scripts/dev/repository_guard.py','tests/foundation/test_repository_guard.py','.gitignore','scripts/implementation/record_foundation_acceptance.py'}
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit=ROOT/'evidence/P03/foundation-acceptance-records'/stamp;audit.mkdir(parents=True)
    state_path=ROOT/'execution/STATE.json';state=json.loads(state_path.read_text())
    tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';tracker=json.loads(tracker_path.read_text())
    work={w['id']:w for w in tracker['work_packages']}
    additions={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};artifacts={}
    for name,record in records.items():
        path=getattr(args,name).resolve();relative=str(path.relative_to(ROOT))
        additions.update(record['inputs_sha256']);additions[relative]=sha(path);artifacts[relative]=sha(path)
        for name,digest in record['artifacts_sha256'].items():artifacts[str((path.parent/name).relative_to(ROOT))]=digest
    for path in args.prior_failure:
        path=path.resolve();path.relative_to(ROOT/'evidence/P03')
        prior=json.loads(path.read_text())
        if not prior.get('errors') and prior.get('passed') is not False:raise ValueError('Expected an original failed run')
        artifacts[str(path.relative_to(ROOT))]=sha(path)
        for name,digest in prior['artifacts_sha256'].items():
            child=path.parent/name
            if sha(child)!=digest:raise ValueError('Changed original failure artifact')
            artifacts[str(child.relative_to(ROOT))]=digest
    changed=[];prepared=[]
    for group in ['work_packages','scenarios']:
        for cid,row in state[group].items():
            if cid=='P03-T016':continue  # Rebuilt below from current native proof.
            if row.get('status') not in ['locally_verified','passed'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];manifest=json.loads(path.read_text())
            drift={name for name,digest in manifest['inputs_sha256'].items() if sha(ROOT/name)!=digest}
            if not drift:continue
            if not drift<=allowed:raise ValueError('Unrelated changed acceptance inputs: '+str(sorted(drift)))
            if not cid.startswith('P03-'):raise ValueError('Guard-only refresh must stay in P03')
            for item in manifest['artifacts']:
                if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('Changed prior artifact '+item['path'])
            previous=sha(path)
            context_path=audit/(cid+'-refresh.json')
            context=dict(command=['python3',*sys.argv],previous_manifest_sha256=previous,
                       changed_inputs={p:dict(before=manifest['inputs_sha256'][p],after=sha(ROOT/p)) for p in sorted(drift)},
                       current_ci=str(args.ci),native_database_and_lifecycle_evidence='Reused unchanged previous native runs; no new native database/lifecycle execution claimed.',
                       reason='Repository guard/test and raw-browser-report Git ignore changed; current CI/rejection results and a rerun native hygiene build verify the affected boundaries. Application/database/readiness/lifecycle implementations are unchanged.')
            context_path.write_text(json.dumps(context,indent=2)+'\n')
            context_relative=str(context_path.relative_to(ROOT))
            proof={**manifest,'finished_at_utc':now,'command':['python3',*sys.argv],
                   'inputs_sha256':{**manifest['inputs_sha256'],**additions,context_relative:sha(context_path)},
                   'artifacts':[{'path':p,'sha256':digest} for p,digest in sorted({**{a['path']:a['sha256'] for a in manifest['artifacts']},**artifacts,context_relative:sha(context_path)}.items())],
                   'limitations':[*manifest['limitations'],'Current repository-policy refresh reuses unchanged application/database/readiness/lifecycle runs. Current CI/rejection proof and rerun native hygiene verify the affected boundaries; the separate foundation UI proof covers 60 unavailable-release browser cells.']}
            issues=evidence_errors(ROOT,proof,proof['inputs_sha256'])
            if issues:raise ValueError(str(issues))
            prepared.append((group,cid,row,path,proof))
            changed.append(dict(id=cid,path=str(path.relative_to(ROOT)),previous_sha256=previous,changed_inputs=sorted(drift)))
    hygiene=records['hygiene'];target=ROOT/'evidence/P03/scenarios/P03-T016/manifest.json'
    proof=dict(schema_version=1,id='P03-T016',status='passed',scope='Synthetic raw/local-secret Git exclusion, forced-index denial, actual source archive and native application Docker context/image exclusion; originals and independent volume preserved.',
               command=['python3','scripts/implementation/probe_repository_hygiene.py'],started_at_utc=hygiene['started_at_utc'],finished_at_utc=hygiene['finished_at_utc'],
               inputs_sha256=additions,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],
               limitations=['Tiny synthetic inputs, local native application image; no source rights, production credential audit or national build.',
                            'Original guard failure and subsequent export-oracle failure remain in immutable evidence. Docker empty dev/console placeholder is explicitly allowed.',
                            'Rendered UI covers unavailable-release foundation only; identity/data integration and physical devices remain open.'])
    issues=evidence_errors(ROOT,proof,proof['inputs_sha256'])
    if issues:raise ValueError(str(issues))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True)
            (history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,cid,row,path,proof_row in prepared:
        save(path,proof_row)
        if group=='work_packages':
            row['input_sha256']=proof_row['inputs_sha256'];row['last_validated_at_utc']=now
            work[cid]['last_validated_at_utc']=now
    save(target,proof)
    state['scenarios']['P03-T016']=dict(status='passed',scope='engineering_repository_hygiene',evidence_path=str(target.relative_to(ROOT)),run_id=args.hygiene.parent.name)
    go_events=[json.loads(line) for line in (args.ci.parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
    top_level=sum(e.get('Action')=='pass' and 'Test' in e and '/' not in e['Test'] for e in go_events)
    state.update(updated_at_utc=now,current_work_package_id='P03-W05',foundation_hygiene_evidence=str(args.hygiene),
                 foundation_current_ci_evidence=str(args.ci),application_service_tests_executed=top_level,
                 application_http_responses_validated=len((args.ci.parent/'http-observations.jsonl').read_text().splitlines()),
                 foundation_browser_e2e=dict(report=str(args.browser),passed=60,kind='fresh_full_foundation_inventory',physical_device_acceptance=False,application_state_injection=False))
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text())
    checkpoint.update(updated_at_utc=now,current_task_id='P03-W05',foundation_hygiene_evidence=str(args.hygiene),foundation_browser_evidence=str(args.browser),foundation_ci_evidence=str(args.ci),
                      next_safe_action='Continue OG04 P03-T018 request telemetry with safe correlation and synthetic privacy canaries. Hygiene T016 and the 60-cell rendered unavailable-release foundation matrix are verified. Keep T008 ready identity/data recovery, T010 auth redirects and physical T019 resource variants open. P04-W01/P05-W01 remain eligible by exact dependencies. Preserve source follow-up deferral, originals, current previews and all failures; no whole-unit lessons file is due.')
    checkpoint['failed_checks']=[x for x in checkpoint['failed_checks'] if not x.startswith('OG04 whole-unit acceptance')]
    checkpoint['failed_checks'].append('OG04 whole-unit acceptance remains open: T018 request telemetry, T008 ready identity/data integration, T010 auth redirects and physical constrained-resource T019 variants.')
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(recorded_at_utc=now,command=sys.argv,accepted_scenario='P03-T016',browser_cells_passed=60,refreshes=changed,
                 reused_native_database_cases=6,reused_native_lifecycle_cases=8,native_runs_repeated=False,whole_unit_accepted=False)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(audit.relative_to(ROOT)),accepted='P03-T016',browser_cells=60,refreshed=len(changed),whole_unit_accepted=False),indent=2))
if __name__=='__main__':main()
