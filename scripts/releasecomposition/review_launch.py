#!/usr/bin/env python3
"""Prepare a read-only staging review and preserve the blocked launch state.

This is an evidence review command, not a deployer. It cannot activate a release,
change secrets/DNS, grant deployment authority or certify production telemetry.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import secrets
import time

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def launch_state(gates, staging_accepted, authority, production_observation):
    """Evidence classification only; a staging result never becomes production."""
    reasons = [key for key, value in gates.items() if value != 'passed']
    if staging_accepted is not True:
        reasons.append('staging_acceptance_missing')
    if authority is not True:
        reasons.append('deployment_authority_missing')
    # This preparation command never validates or consumes production results.
    # A claimed HTTP200/latency or staging observation is insufficient evidence.
    if production_observation is not None:
        reasons.append('production_observation_requires_separate_actual_canary_review')
    return dict(state='blocked-launch' if reasons else 'ready-for-authorised-canary-review',
                blockers=sorted(set(reasons)), activation_performed=False,
                staging_accepted=staging_accepted is True, production_validated=False,
                production_ready=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); at = time.monotonic(); run_id = secrets.token_hex(8)
    out = args.output.resolve(); out.relative_to(ROOT/'evidence')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(status='failed', operation='launch_readiness_review', stage='snapshot',
                  run_id=run_id, errors=[], production_ready=False,
                  started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    try:
        names = ['execution/STATE.json','execution/CHECKPOINT.json',
                 'evidence/acceptance/session/20261027T205003.194144Z/ledger.json',
                 'config/acceptance-deployment-target.json','config/operator/production-workload.v1.json',
                 'config/contracts/workloads.v1.json','config/operator/release-retention.v1.json',
                 'config/toolchain/stack-images.json','config/public-release.example.json',
                 'config/regional-release.example.json','deploy/Caddyfile.production.example',
                 'deploy/compose.json','docs/development/CANARY-CORRECTNESS.md',
                 'docs/integration/JAVA-CHANGE-REQUIREMENTS.md',
                 'internal/canary/check.go','internal/canary/check_test.go',
                 'tests/contract/test_launch_review.py',
                 'evidence/P15/scenarios/P15-T028/manifest.json',
                 'evidence/P15/scenarios/P15-T022/manifest.json',
                 'phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/plan.md',
                 'phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md']
        # Mutable execution records are frozen as historical input snapshots.
        inputs = {str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
        documents = {}
        for name in names:
            original = ROOT/name
            data = original.read_bytes()
            frozen = out/'inputs'/(name+'.snapshot')
            frozen.parent.mkdir(parents=True, exist_ok=True); frozen.write_bytes(data)
            inputs[str(frozen.relative_to(ROOT))] = sha(frozen)
            documents[name] = data
        state = json.loads(documents['execution/STATE.json'])
        checkpoint = json.loads(documents['execution/CHECKPOINT.json'])
        ledger = json.loads(documents['evidence/acceptance/session/20261027T205003.194144Z/ledger.json'])
        gates = {key:value['status'] for key,value in state['external_gates'].items()
                 if key != 'G-IMAGERY-RIGHTS-BUDGET'}
        assert gates['G-DEPLOYMENT-AUTHORITY'] != 'passed', 'THIS_BRANCH_REQUIRES_ABSENT_AUTHORITY'
        assert state['production_ready'] is False, 'EXISTING_PRODUCTION_CLAIM_REQUIRES_ACTUAL_REVIEW'
        target = json.loads(documents['config/acceptance-deployment-target.json'])
        workloads = json.loads(documents['config/contracts/workloads.v1.json'])
        assert target['paid_provisioning_authorized'] is False and target['deployment_origin'] is None
        before = launch_state(gates, False, False, None)
        # There is deliberately no activation operation in this review branch.
        after = launch_state(gates, False, False, None)
        assert before == after and before['state'] == 'blocked-launch'
        open_rows = [dict(scenario_id=r['scenario_id'],owner=r['owner'],status=r['status'],
                         original_procedure=r['original_procedure'],
                         exact_dependencies=r['dependencies']) for r in ledger['rows'] if r['status']!='passed']
        dossier = dict(schema_version=1,status='ready_for_review_with_open_staging_gates',
            evidence_kind='staging_preparation_dossier',
            environment='current development machine; no separately accepted staging deployment',
            staged_deployment_accepted=False,production_validated=False,production_ready=False,
            source_counts={k:ledger[k] for k in ['current_passed','new_passed','remaining']},
            original_unfinished_procedures=open_rows,external_gates=gates,
            target=target,active_release_record=checkpoint.get('active_release'),
            concrete_review_artifacts={name:dict(path=str((out/'inputs'/(name+'.snapshot')).relative_to(ROOT)),
                sha256=inputs[str((out/'inputs'/(name+'.snapshot')).relative_to(ROOT))]) for name in names
                if not name.startswith('execution/')},
            existing_local_canary_result='P15-T028 passed its declared local fixture. Its historical exact manifest is retained; no fresh deployment/current-runtime pass inferred.',
            production_release_candidate=None,
            no_secrets_requested_or_recorded=True)
        (out/'staging-dossier.json').write_text(json.dumps(dossier,indent=2)+'\n')
        canary = dict(schema_version=1,status='reviewable_plan_not_activated',
            candidate=None,rollback_set=None,public_origin=None,production_validated=False,
            authority='G-DEPLOYMENT-AUTHORITY plus exact operator-selected environment/release required before any activation',
            prerequisites=['Complete P15-W07 evidence audit and applicable original acceptance',
                'Admitted exact source/release/graph/coverage/profile/metadata manifest set',
                'Exact previous compatible rollback set and current acknowledged user-state backup',
                'Owner-supplied identity/gateway contract and combined protected journeys',
                'Measured adopted workload/resource/retention budgets and funded environment',
                'Actual DNS/TLS/secret references and deployment authority; do not place secret values in the dossier'],
            sequence=['Keep existing release serving; verify candidate exact manifest/object hashes and dependencies',
                'Verify independent frozen expected public and two-actor protected journeys on the authorised canary',
                'Collect canary operation/latency/error/queue/memory and source/release observations on recorded hardware',
                'Veto on any mandatory correctness/ACL/source/release mismatch regardless of HTTP200 or latency',
                'On veto select only the verified compatible prior set; preserve current user edits/grants and failed evidence',
                'Verify readiness and useful public/editor journeys after rollback; require actual operator/telemetry review before production validation'],
            mandatory_correctness_failures_max=0,acknowledged_writes_lost_max=0,
            trigger_latency_targets=workloads['latency_targets'],
            trigger_unexpected_5xx_timeout_fraction_max_exclusive=workloads['additional_targets']['dynamic_5xx_timeout_fraction_max_exclusive'],
            targets_are='Existing engineering targets; no measured guarantee or new capacity rating',
            unadopted_rollout_traffic_and_duration='Remain unadopted until exact measured authorised environment; no fabricated rollout percentages',
            retained_local_faults=['incorrect native path','inserted private field','stale release header'])
        (out/'canary-plan.json').write_text(json.dumps(canary,indent=2)+'\n')
        (out/'go-live-gates.json').write_text(json.dumps(dict(before=before,after=after,
            activation_requested=False,activation_authorised=False,activation_performed=False,
            blocked_branch_executed=True,source_reviews_active=True,long_tests_deferred=True,
            staging_and_production_separately_labelled=True),indent=2)+'\n')
        assert all((ROOT/n).read_bytes()==data for n,data in documents.items()), 'CURRENT_INPUT_CHANGED'
        assert json.loads((ROOT/'execution/CHECKPOINT.json').read_text()).get('active_release')==checkpoint.get('active_release'), 'ACTIVE_RELEASE_CHANGED'
        report.update(status='passed',stage='complete',inputs_sha256=inputs,
            actual_review_result='blocked-launch',activation_performed=False,
            staging_accepted=False,production_validated=False,
            scope='Complete P15-T027 explicitly permitted absent-authority review branch. Staging dossier, concrete retained artifacts, canary triggers and before/after blocked-launch state reviewed. No staging acceptance, actual canary activation, production result or full P15-W06/W07 completion.')
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,AssertionError) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['artifacts'] = [dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in out.rglob('*') if p.is_file() and p.name!='report.json']
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','stage','errors','actual_review_result','elapsed_seconds'] if k in report}))
    return report['status']!='passed'


if __name__=='__main__':
    raise SystemExit(main())
