#!/usr/bin/env python3
"""Record XC-T020 from the recovery branch's committed code and the runs its worktree kept.

  python3 execution/maps-priority/ux-out-of-date/record_recovery.py --from WORKTREE [--write]

It refuses unless the database run hashes exactly the committed code, the same case failed before the change, and both
drills passed within the adopted limits with nothing open before the approval. Raw reports are copied, never moved.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_signed_in import SECRET, readable  # noqa: E402
from rerun import LEDGER, ROOT, STATE, dump, sha  # noqa: E402

CHECK, COMMIT = 'XC-T020', 'f54dff82f'
FAILED, CONTROLS = (f'evidence/P05/controls-runs/{n}' for n in ('20261224T042427.088199Z', '20261224T045043.369935Z'))
FENCE, REBUILD = (f'evidence/P15/isolated-recovery/{n}/receipt.json' for n in ('20261224T045330Z-fence', '20261224T050026Z-rebuild'))
CASE = 'ASignedApprovalStandsInForLostHistory'
CODE = ('cmd/maps-edge/recovery.go', 'internal/securityjournal/journal.go', 'internal/securityjournal/register.go', 'internal/securityrecovery/reapprove.go',
        'internal/securityrecovery/reconcile.go', 'internal/identity/controls_integration_test.go', 'scripts/recovery/staging_restore.py',
        'scripts/recovery/reapprove.py', 'scripts/recovery/isolated_drill.py', 'scripts/deploy/operate.py')
SCOPE = ('Restore of an earlier backup, on an isolated two-edge stack with real sign-in, after an acknowledged revoke and two withdrawals: with the journal gone, and '
         'with only the hourly backup after everything was removed, all 14 protected paths stayed closed; the whole journal reopened them with the lost changes applied, '
         'and otherwise only the administrator\'s signed list did. Owner, editor, revoked-person and saved-road-note journeys followed, and loss and recovery time were inside the adopted limits.')
LIMITS = [f'It holds for the code of {COMMIT} on claude/recovery-drills-466f27, which is not merged into this branch.',
          'Synthetic records on one Mac, not the live server. The gateway, proxy and sign-in cache images are earlier published ones, as the receipts say.',
          'The drills ran on the working tree just before the commit. The database run hashes exactly the committed Go code; the drills do not hash the edge program they ran.',
          'The restore procedure starts the edge fenced, as the guide says. A copy of the journal off the database host stays an obligation of P15-T031.']


def judge(failed, controls, fence, rebuild, committed):
    """What speaks against the check. failed and controls: (report, the test's log); committed(path) is that file's hash in COMMIT."""
    wrong = []
    if failed[0]['status'] != 'failed' or f'--- FAIL: TestNativeMutationControls/{CASE}' not in failed[1]:
        wrong.append('the case was not seen failing first')
    if controls[0]['status'] != 'passed' or controls[0]['errors'] or len(controls[0]['cases_passed']) != 12 or f'--- PASS: TestNativeMutationControls/{CASE}' not in controls[1]:
        wrong.append('the database run did not pass')
    wrong += [f'the database run read another {name}' for name, digest in controls[0]['inputs_sha256'].items() if name.startswith('internal/security') and committed(name) != digest]
    for name, drill, closed in (('fence', fence, [fence.get('variant_b'), fence.get('lost_file_restart')]), ('rebuild', rebuild, [rebuild.get('backup_alone')])):
        if drill['passed'] is not True or drill['drill'] != name:
            wrong.append(f'{name} did not pass')
        if not all(c and c['cause'] == 'journal_coverage' and c['refusals'] > 0 and c['protected_paths'] == 14 for c in closed):
            wrong.append(f'{name}: something opened without its history')
        approval = drill['reapproval']
        if approval['incomplete_list'] != 'refused: approval_incomplete' or approval['closed'] != 3 or approval['opened']['scopes_opened'] != 8:
            wrong.append(f'{name}: the approval')
        if any(approval['answers'][k] != 404 for k in ('viewer_area', 'viewer_export', 'viewer_job', 'public_area_note')) or approval['answers']['owner_area'] != 200:
            wrong.append(f'{name}: an answer after the approval')
    if (fence['journal']['whole'], rebuild['journal']['whole']) != ('yes', 'no'):
        wrong.append('the wrong kind of journal copy came back')
    for name, loss, took, limits in (('fence', fence['timeline']['data_loss_window_s'], fence['timeline']['useful_recovery_s'], fence['objectives']),
                                     ('rebuild', rebuild['data_loss_window_s'], rebuild['rto_s'], rebuild['objectives'])):
        if loss > limits['rpo_s'] or took > limits['rto_s']:
            wrong.append(f'{name}: outside the adopted limits')
    return wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--from', dest='source', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    source = args.source.resolve()
    content = lambda name: subprocess.check_output(['git', 'show', f'{COMMIT}:{name}'], cwd=ROOT)  # noqa: E731
    load = lambda name: json.loads((source/name).read_text())  # noqa: E731
    runs = [(load(f'{run}/report.json'), (source/run/'native.stdout').read_text()) for run in (FAILED, CONTROLS)]
    drills = [load(FENCE), load(REBUILD)]
    wrong = judge(*runs, *drills, lambda name: hashlib.sha256(content(name)).hexdigest())
    ledger, state = json.loads((ROOT/LEDGER).read_text()), json.loads((ROOT/STATE).read_text())
    row = next(r for r in ledger['rows'] if r['scenario_id'] == CHECK)
    if row['status'] == 'passed':
        wrong.append('it is recorded already')
    if args.write and not wrong:
        folder, artifacts, inputs = f'evidence/P15/scenarios/{CHECK}', [], {}
        for name in (*(f'{run}/{file}' for run in (FAILED, CONTROLS) for file in ('report.json', 'native.stdout')), FENCE, REBUILD):
            if SECRET.search(readable(source/name)):
                raise SystemExit(f'{name} holds something secret; nothing is recorded')
            copy = f'{folder}/runs/' + re.sub(r'[^\w.-]', '-', '-'.join(Path(name).parts[2:]))
            (ROOT/copy).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source/name, ROOT/copy)
            artifacts.append({'path': copy, 'sha256': sha(ROOT/copy)})
        for name in CODE:
            data = content(name)
            digest = hashlib.sha256(data).hexdigest()
            snapshot = f'{folder}/inputs/{digest[:12]}-{Path(name).name}.snapshot'
            (ROOT/snapshot).parent.mkdir(parents=True, exist_ok=True)
            (ROOT/snapshot).write_bytes(data)
            inputs[snapshot] = digest
        begun = runs[0][0]['started_at_utc']
        ended = datetime.fromtimestamp((source/REBUILD).stat().st_mtime, timezone.utc).isoformat()
        manifest = {'schema_version': 1, 'id': CHECK, 'status': 'passed', 'scope': SCOPE, 'command': ['make controls-test', 'python3 scripts/recovery/isolated_drill.py fence', 'python3 scripts/recovery/isolated_drill.py rebuild'],
                    'started_at_utc': begun, 'finished_at_utc': ended, 'inputs_sha256': inputs, 'artifacts': artifacts, 'limitations': LIMITS}
        dump(ROOT/folder/'manifest.json', manifest)
        sys.path.insert(0, str(ROOT/'scripts/implementation'))
        from review_maps_core import Files, audit_manifest
        problems = audit_manifest(Files(ROOT), manifest)
        if problems:
            raise SystemExit(f'{CHECK}: {problems}')
        now = datetime.now(timezone.utc).isoformat()
        row.update(status='passed', verified_receipt=f'{folder}/manifest.json', blocked_by=None, next_action=None, decision=f'Passed, {now[:10]}. {SCOPE} ' + ' '.join(LIMITS))
        entry = state['scenarios'].get(CHECK) or {}
        state['scenarios'][CHECK] = {'status': 'passed', 'evidence_path': f'{folder}/manifest.json', 'scope': SCOPE, 'run_id': Path(REBUILD).parent.name, 'previous_state': {k: v for k, v in entry.items() if k != 'previous_state'}}
        ledger['new_passed'] += 1
        ledger['current_passed'] += 1
        ledger['remaining'] -= 1
        ledger['updated_at_utc'] = state['updated_at_utc'] = now
        dump(ROOT/LEDGER, ledger)
        dump(ROOT/STATE, state)
    print(json.dumps({'refused': wrong, 'recorded': bool(args.write and not wrong), 'current_passed': ledger['current_passed'], 'remaining': ledger['remaining']}, indent=1))
    return bool(wrong)


if __name__ == '__main__':
    raise SystemExit(main())
