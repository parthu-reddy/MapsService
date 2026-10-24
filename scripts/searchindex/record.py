#!/usr/bin/env python3
"""Record only verified P11-W01 scope, preserving the concurrent main checkpoint."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    # Each shared read/modify/write happens sequentially and preserves fields
    # owned by other chats. No checkpoint/active pointer is replaced wholesale.
    tmp = p.with_name(p.name+'.p11-tmp')
    tmp.write_text(json.dumps(value, indent=2)+'\n')
    os.replace(tmp, p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', required=True)
    parser.add_argument('--ci', required=True)
    args = parser.parse_args()
    native_path, ci_path = ROOT/args.native, ROOT/args.ci
    native, ci = json.loads(native_path.read_text()), json.loads(ci_path.read_text())
    expected = {
        'FrozenAcquiredSourceAndConfigIdentityNoClobber',
        'NativeNominatimForwardReverseSnapshotAndReadiness',
        'ReadOnlyQueryRoleAndStaleReleaseDenial',
        'RealSnapshotENOSPCPreservesLastGoodCandidate',
        'SourceUpdateAndFreshQARetryStayIndependent',
        'ActualNativeDumpRestoreOnNewDatabaseIdentity',
        'ActualEngineOutageRecoveryAndIndependentLastGood',
        'SnapshotCorruptionIsUnavailableAndRestorationRecovers',
    }
    if native['status'] != 'passed' or set(native['cases_passed']) != expected or not native['inputs_unchanged'] or not ci['passed']:
        raise ValueError('all eight native inventories and CI must pass')
    for report in [native, ci]:
        for name, digest in report['inputs_sha256'].items():
            if sha(ROOT/name) != digest:
                raise ValueError('changed verified input: '+name)
    for name, digest in native['artifacts_sha256'].items():
        if sha(native_path.parent/name) != digest:
            raise ValueError('changed native evidence: '+name)
    runtime = ROOT/native['runtime_directory']
    for name, digest in native['candidate_files_sha256'].items():
        if sha(runtime/name) != digest:
            raise ValueError('changed retained candidate: '+name)
    for name, digest in ci['artifacts_sha256'].items():
        if sha(ci_path.parent/name) != digest:
            raise ValueError('changed CI artifact: '+name)
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    audit = ROOT/'evidence/P11/index-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit.mkdir(parents=True)
    shared = ['execution/STATE.json', 'execution/CHECKPOINT.json', 'docs/implementation-plan/PLAN-TRACKER.json']
    for name in shared:
        shutil.copyfile(ROOT/name, audit/Path(name).name)
    inputs = dict(native['inputs_sha256'])
    for p in [Path(__file__), ROOT/'docs/development/SEARCH-INDEX.md']:
        inputs[str(p.relative_to(ROOT))] = sha(p)
    originals = {'Self-Hosted Maps Server Prompt.md':'ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b', 'maps-deep-research-report.md':'d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82'}
    for name, digest in originals.items():
        if sha(ROOT/name) != digest:
            raise ValueError('original source drift')
        inputs[name] = digest
    scope = ('Verified bounded P11-W01 maps engineering slice: separate native arm64 Nominatim index import/freeze, immutable source/config/engine/snapshot identity, real dump/restore, read-only native queries, mismatch/stale/corruption denial, real snapshot ENOSPC, restart/outage recovery and last-good isolation on tiny owned synthetic sources. Product routes remain unmounted.')
    artifacts = {str(native_path.relative_to(ROOT)):sha(native_path), str(ci_path.relative_to(ROOT)):sha(ci_path)}
    artifacts.update({str((native_path.parent/n).relative_to(ROOT)):h for n,h in native['artifacts_sha256'].items()})
    artifacts.update({str((runtime/n).relative_to(ROOT)):h for n,h in native['candidate_files_sha256'].items()})
    failures = []
    for p in sorted((ROOT/'evidence/P11/index-runs').glob('*/report.json')):
        if p == native_path:
            continue
        d = json.loads(p.read_text())
        if d['status'] != 'failed':
            continue
        failures.append(str(p.relative_to(ROOT)))
        artifacts[str(p.relative_to(ROOT))] = sha(p)
        for n,h in d['artifacts_sha256'].items():
            if sha(p.parent/n) != h:
                raise ValueError('retained first failure drift')
            artifacts[str((p.parent/n).relative_to(ROOT))] = h
    limitations = [
        'P11-W01 and OG15 remain in_progress. G-SEARCH-DATA and original P11-T001/T022/T023/T025 source/product assertions are not passed. No scenario statuses or active release pointers advance. W02-W05 public dispatch, official coverage, POI details/discovery, relevance corpus, privacy, languages and rendered integration remain separate work.',
        'Synthetic XML only: five source nodes and one way; two native forward/reverse canaries. P04 acquired-object hashes, reference validation and projection contracts are reused unchanged. Actual received India inputs, source rights/admission, a reviewed 1000-query corpus, country coverage, exhaustive POI discovery and production readiness remain open. Source follow-up stays parked; no new human action is requested.',
        'The pinned mediagis image contains Nominatim 5.3.2 and bundled auxiliary country data. No runtime network, public Nominatim fallback, external download/replication or production webserver is used. Only linux/arm64 is exercised; amd64/final version locking and production privileges remain open.',
        'A 64 KiB tmpfs produces actual pg_dump ENOSPC, retains its partial snapshot and permits fresh QA retry into empty candidate output with matching marker reconciliation. This does not prove checkpointed mid-import recovery or whole-host disk exhaustion.',
        'Snapshot identity includes actual native dump bytes; separate database imports need not produce identical dumps. A restored database gets a distinct real PostgreSQL system identifier while preserving the source/index/snapshot identities. Restart preserves the same database identifier and skips import/schema refresh.',
        'Eight native inventories and five ordinary Go race methods pass, with full local CI in the attached report. No browser code or product handler changes; historical rendered evidence remains historical and is not counted as a fresh W01 browser result. All first failed inventories are preserved separately: '+', '.join(failures),
        'Observed first failures: insufficient PostgreSQL locks for freeze; the upstream template cluster reused system identifiers; restart performed unnecessary schema refresh and exceeded its short wait; and SIGSTOP injection did not produce the intended native outage. The corrected inventory directly observes database stop/start and recovered canaries; stopped-worker injection remains unproven. OG15 is incomplete, so no whole-unit lessons file is created.',
    ]
    proof = dict(schema_version=1, id='P11-W01', status='passed', scope=scope, command=[sys.executable,*sys.argv], started_at_utc=native['started_at_utc'], finished_at_utc=now, inputs_sha256=inputs, artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())], limitations=limitations)
    if errors := evidence_errors(ROOT,proof,inputs):
        raise ValueError(str(errors))
    target = ROOT/'evidence/P11/P11-W01/manifest.json'
    if target.exists():
        raise ValueError('canonical proof exists; preserve and explicitly version it before refreshing')
    target.parent.mkdir(parents=True)
    write(target, proof)
    slice_record = dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
    # Reload immediately before each shared mutation; other chat-owned work,
    # resources, current task and next safe action remain in place.
    state_path=ROOT/'execution/STATE.json'
    state=json.loads(state_path.read_text())
    state['work_packages']['P11-W01']=dict(id='P11-W01',status='in_progress',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=slice_record,scope=scope)
    state.update(search_index_acceptance=str(target.relative_to(ROOT)),search_index_evidence=dict(native=args.native,ci=args.ci),updated_at_utc=now)
    write(state_path,state)
    tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    tracker=json.loads(tracker_path.read_text())
    work=next(w for w in tracker['work_packages'] if w['id']=='P11-W01')
    work.update(status='in_progress',last_validated_at_utc=now,maps_implementation=slice_record,execution_note=scope+' Full source/product/scenario acceptance remains open.')
    next(u for u in tracker['implementation_units'] if u['id']=='OG15')['status']='in_progress'
    write(tracker_path,tracker)
    cp_path=ROOT/'execution/CHECKPOINT.json'
    cp=json.loads(cp_path.read_text())
    cp.setdefault('parallel_maps_work',{})['P11-W01']=dict(unit_id='OG15',status='maps_slice_verified',evidence_path=str(target.relative_to(ROOT)),next_safe_action='P11-W02 public search dispatch and owned POI/details under maps-first dependencies; coordinate product routing integration with its owning chat. Identity/private work and source admission remain deferred.')
    cp['updated_at_utc']=now
    write(cp_path,cp)
    receipt=dict(status='passed',accepted='P11-W01 inactive synthetic maps engineering slice only',full_work_package_status='in_progress',new_original_scenarios_passed=0,concurrent_checkpoint_preserved=cp['current_task_id'],reports=dict(native=args.native,ci=args.ci),first_failures=failures,source_originals_sha256=originals)
    write(audit/'receipt.json',receipt)
    print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))


if __name__ == '__main__':
    main()
