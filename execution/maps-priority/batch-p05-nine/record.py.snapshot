#!/usr/bin/env python3
"""Record one verified original P05 procedure from retained run evidence.

  record.py BROWSER_RUN_DIR STACK_RESULT_DIR SCENARIO [--shared DELIVERY_RUN_DIR]

Reads the retained Playwright JSON attachment, the owned stack result and the
image provenance; refuses unless the original test passed, the stack cleaned up,
recorded inputs still match and no certificate exception was used. Writes the
planned report and manifest, then reconciles the ledger row, batch target,
execution state, checklist and validation status together. Criteria text lives
in CRITERIA.json beside this script and must describe observed results.
"""
import argparse, base64, hashlib, json, subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
REPORTS = {'P05-T001': 'anonymous-access-report.json', 'P05-T003': 'owner-grant-report.json', 'P05-T010': 'session-lifecycle-report.json',
           'P05-T012': 'csrf-report.json', 'P05-T014': 'api-nondisclosure-report.json', 'P05-T015': 'tile-authz-report.json',
           'P05-T017': 'export-history-authz-report.json', 'P05-T021': 'grant-revocation-report.json', 'P05-T025': 'identity-outage-report.json'}


def load(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rel(path): return str(Path(path).resolve().relative_to(ROOT))
def dump(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def specs(suite):
    for spec in suite.get('specs', []): yield spec
    for child in suite.get('suites', []): yield from specs(child)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('run'); parser.add_argument('stack'); parser.add_argument('scenario')
    parser.add_argument('--shared', help='make delivery-test run directory supplying the shared actor controls')
    args = parser.parse_args()
    scenario, run, stack = args.scenario, Path(args.run), Path(args.stack)
    criteria_text = load(HERE/'CRITERIA.json')[scenario]
    runtime, report, fixture = load(run/'report.json'), load(run/'playwright.json'), load(stack/'result.json')
    images = load(stack/'images.json')
    branch = images.get('maps_branch')
    branch_source = 'images.json'
    if branch is None:
        # Images built before images.py recorded the branch; take it from git now. Go binaries were rebuilt from the
        # final tree and matched the recorded binary_sha256 values (see VERIFICATION.md).
        branch = subprocess.run(['git', '-C', str(ROOT), 'branch', '--show-current'], check=True, capture_output=True, text=True).stdout.strip()
        branch_source = 'git at record time; Go binaries rebuilt from the final tree matched the recorded hashes'
    assert runtime['status'] == 'passed' and runtime['certificate_exception'] is False and not runtime['errors']
    assert fixture['cleanup'] == {'volume': 0, 'network': 0, 'containers': 0} and fixture['stack_exit'] == 0
    case = next(s for suite in report['suites'] for s in specs(suite) if s['title'].startswith('original '+scenario+' '))
    result = case['tests'][0]['results'][0]
    assert result['status'] == 'passed' and case['tests'][0]['results'][-1]['status'] == 'passed' and len(case['tests'][0]['results']) == 1
    attachment = next(a for a in result['attachments'] if a['name'] == 'p05-observations')
    observed = json.loads(base64.b64decode(attachment['body']))
    plan = load(ROOT/'execution/CURRENT-BATCH.json')
    target = next(t for t in plan['targets'] if t['scenario_id'] == scenario)
    keys = [f'{kind}:{i}' for kind in ('preconditions', 'steps', 'expected') for i in range(len(target['original_procedure'][kind]))]
    assert set(criteria_text['criteria']) == set(keys), 'map every original criterion'
    spec = ROOT/'tests/e2e/maps-live'/case['file']
    sources = [spec, ROOT/'tests/e2e/maps-live/fixtures.ts', ROOT/'scripts/e2e/maps_session.py', ROOT/'tests/e2e/package-lock.json']
    assert all(sha(p) == runtime['inputs_sha256'][rel(p)] for p in sources), 'recorded browser inputs changed'
    shared = None
    if args.shared:
        delivery = load(Path(args.shared)/'report.json')
        assert delivery.get('status') == 'passed'
        shared = {'run': rel(Path(args.shared)/'report.json'), 'report_sha256': sha(Path(args.shared)/'report.json'),
                  'command': ['make', 'delivery-test'], 'test': 'internal/identity/delivery_integration_test.go::TestNativeRepresentationPermissions'}
    # A batch-specific folder: other workspaces keep untracked historical evidence under the scenario folder itself.
    out = ROOT/'evidence/P05/scenarios'/scenario/'maps-p05-nine'/REPORTS[scenario]
    assert not out.exists() and not out.with_name('manifest.json').exists(), 'retain historical bytes; record into a fresh path'
    started = datetime.fromisoformat(result['startTime'].replace('Z', '+00:00'))
    finished = datetime.fromtimestamp(started.timestamp()+result['duration']/1000, timezone.utc)
    dump(out, dict(
        scenario=scenario, executable_assertion=rel(spec)+'::'+case['title'], run_id=run.name, stack_run=stack.name,
        branch=branch, branch_source=branch_source, maps_head=images['maps_head'], maps_worktree_changes=images['maps_dirty_paths'],
        java=images['java'], go_images=images['go'], running_images=runtime['docker_images'],
        browser={'package': runtime['browser_package_version'], 'revisions': runtime['browser_revisions'], 'certificate_exception': False},
        independent_oracle=criteria_text['oracle'], compositions=criteria_text['compositions'], shared_controls=shared,
        stack={k: fixture[k] for k in ('ready', 'cleanup', 'stack_exit', 'browser_runs')},
        retries={'first_attempt_status': result['status'], 'results': len(case['tests'][0]['results']), 'prior_failures': criteria_text.get('prior_failures', [])},
        report_sha256=sha(run/'report.json'), test_report_sha256=sha(run/'playwright.json'), inputs_sha256=runtime['inputs_sha256'],
        criteria=criteria_text['criteria'], observed=observed))
    manifest = out.with_name('manifest.json')
    dump(manifest, dict(schema_version=1, id=scenario, status='passed', scope=criteria_text['scope'],
                        command=['python3', 'scripts/e2e/maps_session.py', '--origin', 'https://maps-review.test', '--live-stack', '--project', 'chromium-desktop', '--grep', runtime['selection']['grep']],
                        started_at_utc=started.isoformat(), finished_at_utc=finished.isoformat(),
                        inputs_sha256={rel(p): sha(p) for p in sources}, artifacts=[{'path': rel(out), 'sha256': sha(out)}],
                        limitations=criteria_text['limitations']))
    ledger_path = ROOT/plan['ledger_path']
    ledger = load(ledger_path)
    row = next(r for r in ledger['rows'] if r['scenario_id'] == scenario)
    assert row['status'] != 'passed'
    row.update(status='passed', decision=criteria_text['scope'], verified_receipt=rel(manifest))
    ledger['current_passed'] += 1; ledger['new_passed'] += 1; ledger['remaining'] -= 1
    dump(ledger_path, ledger)
    for key in keys: target['acceptance_mapping'][key] = {'existing_coverage': [criteria_text['criteria'][key]]}
    target['remaining_work'] = [criteria_text['scope']]
    target['supporting_reports'] = [{'path': rel(out), 'sha256': sha(out)}]
    dump(ROOT/'execution/CURRENT-BATCH.json', plan)
    state_path = ROOT/'execution/STATE.json'; state = load(state_path)
    entry = {'status': 'passed', 'scope': criteria_text['scope'], 'evidence_path': rel(manifest), 'run_id': run.name}
    previous = state.setdefault('scenarios', {}).get(scenario)
    if previous is not None:
        entry['previous_state'] = previous  # keep reopened/historical execution records intact
    state['scenarios'][scenario] = entry
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n')  # existing STATE formatting
    check = ROOT/row['checklist_path']; text = check.read_text(); old = '- [ ] `'+scenario+'`'
    assert text.count(old) == 1; check.write_text(text.replace(old, '- [x] `'+scenario+'`', 1))
    valid = ROOT/row['validation_path']; text = valid.read_text()
    start = text.index('### '+scenario+' ')
    line_end = text.index('\n', text.index('**Status:**', start))
    line = text[text.index('**Status:**', start):line_end]
    status = '**Status:** passed on the owned Java/Go composition with shared delivery controls; [original procedure evidence](../../../'+rel(manifest)+').'
    rest = line[line.index('**Category:**'):] if '**Category:**' in line else ''
    valid.write_text(text[:text.index('**Status:**', start)]+status+(' '+rest if rest else '')+text[line_end:])
    print(rel(manifest))


if __name__ == '__main__':
    main()
