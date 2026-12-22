#!/usr/bin/env python3
"""Judge P12-T029 from raw browser reports and record a pass: record.py EVIDENCE_ROOT [--check]

EVIDENCE_ROOT is the evidence folder of the checkout that ran the suites. Every engine is recounted from the raw reports named in
RUNS; the last real-account attempt of each journey counts, and earlier failures are kept in the matrix. Refuses to record unless
every engine passed every item. The reports are copied (git-ignored) next to the tracked matrix and manifest.
"""
import hashlib, json, re, shutil, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SID, HERE = 'P12-T029', 'evidence/P12/P12-T029'
LEDGER, STATE = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json', 'execution/STATE.json'
PROFILES = ('chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated')
JOURNEYS = {'P12-T003', 'P12-T004', 'P06-T018', 'P06-T027', 'P12-T002', 'lifecycle-area', 'lifecycle-route', 'P11-T007', 'P07-T034',
            'P15-T004', 'sign-in', 'P15-T016'}
ACCOUNTS = ['20261222T063627.553849Z', '20261222T065047.528188Z', '20261222T065155.396727Z', '20261222T065503.459411Z',
            '20261222T070341.962927Z', '20261222T071057.446359Z', '20261222T072503.107836Z']
# suite: (folder, tests expected per profile, one run per profile in PROFILES order)
SUITES = {
    'workflows': ('P12/workflow-browser', 13, ['20261222T082505.439860Z', '20261222T074444.021111Z', '20261222T074818.185692Z',
                                             '20261222T084254.648068Z', '20261222T080037.997276Z']),
    'compatibility': ('P12/compatibility-browser', 16, ['20261222T080413.979780Z', '20261222T080801.352030Z', '20261222T081027.286316Z',
                                                      '20261222T081249.783886Z', '20261222T081535.647615Z']),
}
MEMORY = {'chromium-android-emulated': '20261222T113959.091870Z', 'chromium-desktop': '20261222T114308.388749Z'}
INPUTS = ['tests/e2e/workflows/flows.spec.ts', 'tests/e2e/workflows/retained.ts', 'tests/e2e/compatibility/client.spec.ts',
          'tests/e2e/maps-live.config.ts', 'scripts/e2e/review_stack.py', 'apps/web/package-lock.json', f'{Path(__file__).resolve().relative_to(ROOT)}']
LIMITS = ['Emulated phones only; no physical device, GPU or performance claim (physical devices are outside the current scope).',
          'Real accounts ran at / on an owned local stack with synthetic data and a stand-in release; not at /maps-service/ and not on maps.labouffe.in.',
          'On 22 December the fixture workflows and compatibility suites ran at /maps-service/ in Chromium desktop only; the other four profiles last passed there on 19 December.',
          'After the graphics-memory check changed, only its own journey was rerun, on Android and desktop Chromium.',
          'WebKit desktop once did not draw a saved area after switching to Dark (20261222T061956.301373Z); it did not recur and has no known cause.']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def tests(suite):
    for child in suite.get('suites', []):
        yield from tests(child)
    for spec in suite.get('specs', []):
        for t in spec['tests']:
            yield t['projectName'], t['status'], spec['title']


def judge(accounts, suites, memory):
    """accounts: [(run, rows)] oldest first; suites: {name: (count, {profile: (run, tests)})}; memory: {profile: (run, tests)}."""
    problems, matrix = [], {p: {} for p in PROFILES}
    for p in PROFILES:
        attempts = {j: [(run, r['result']) for run, rows in accounts for r in rows if (r['profile'], r['journey']) == (p, j)] for j in JOURNEYS}
        for j, seen in attempts.items():
            if not seen or seen[-1][1] != 'passed':
                problems.append(f'{p}: real-account journey {j} is not passed')
        matrix[p]['real_accounts'] = {j: [{'run': a, 'result': b} for a, b in attempts[j]] for j in sorted(attempts)}
        for name, (count, runs) in suites.items():
            run, found = runs[p]
            good = [t for t in found if t[0] == p and t[1] == 'expected']
            if len(good) != count or len(found) != count:
                problems.append(f'{p}: {name} passed {len(good)} of {count} ({len(found)} reported)')
            matrix[p][name] = {'run': run, 'passed': len(good), 'expected': count}
        if p in memory:
            run, found = memory[p]
            if [t[:2] for t in found] != [(p, 'expected')] or 'long session' not in found[0][2]:
                problems.append(f'{p}: the graphics-memory journey did not pass on the final check')
            matrix[p]['graphics_memory_final_check'] = {'run': run}
    titles = {name: {frozenset(t[2] for t in runs[p][1]) for p in PROFILES} for name, (_, runs) in suites.items()}
    problems += [f'{name}: engines did not run the same tests' for name, sets in titles.items() if len(sets) != 1]
    return matrix, problems


def main(source, *flags):
    source, copied = Path(source), {}

    def report(relative):
        copied[relative] = source/relative
        return json.loads((source/relative).read_text())

    def suite(folder, run):
        return run, list(tests(report(f'{folder}/{run}/playwright.json')))
    accounts = [(run, report(f'P12/review-stack/{run}-journeys/summary.json')['rows']) for run in ACCOUNTS]
    suites = {name: (count, dict(zip(PROFILES, (suite(folder, run) for run in runs)))) for name, (folder, count, runs) in SUITES.items()}
    matrix, problems = judge(accounts, suites, {p: suite('P12/workflow-browser', run) for p, run in MEMORY.items()})
    print(json.dumps({'verdict': 'failed' if problems else 'passed', 'problems': problems}, indent=2))
    if problems or flags:
        raise SystemExit(bool(problems))

    ledger, state = json.loads((ROOT/LEDGER).read_text()), json.loads((ROOT/STATE).read_text())
    row = next(r for r in ledger['rows'] if r['scenario_id'] == SID)
    done = sum(r['status'] == 'passed' for r in ledger['rows'])
    assert row['status'] != 'passed', 'already recorded'
    assert ledger['new_passed'] == done and ledger['current_passed'] == ledger['baseline_passed'] + done, 'ledger counts disagree'
    out = ROOT/HERE
    old = [p for p in out.iterdir() if p.is_file()]
    if old:
        (out/'superseded/20261112').mkdir(parents=True)
        for p in old:
            p.rename(out/'superseded/20261112'/p.name)
    artifacts = []
    for relative, path in copied.items():
        target = out/'reports'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        artifacts.append({'path': str(target.relative_to(ROOT)), 'sha256': sha(target)})
    dump(out/'cross-browser-e2e-matrix.json', {'schema_version': 1, 'id': SID, 'verdict': 'passed', 'base': '/', 'profiles': matrix, 'limitations': LIMITS})
    scope = ('Full public and editor workflows (downloads, private overlays, styles, copy link, conditional asset loading) with the same data '
             'and access assertions in five Chromium, Firefox and WebKit profiles: twelve journeys with real accounts on an owned stack, plus the '
             'fixture workflows and compatibility suites.')
    now = datetime.now(timezone.utc).isoformat()
    last = json.loads(copied[f"P12/workflow-browser/{max(MEMORY.values())}/playwright.json"].read_text())['stats']
    finished = datetime.fromisoformat(last['startTime'].replace('Z', '+00:00')) + timedelta(milliseconds=last['duration'])
    stamp = lambda run: datetime.strptime(run, '%Y%m%dT%H%M%S.%fZ').replace(tzinfo=timezone.utc).isoformat()
    manifest = {'schema_version': 1, 'id': SID, 'status': 'passed', 'scope': scope, 'command': ['python3', 'scripts/e2e/review_stack.py', 'all'],
                'started_at_utc': stamp(min(ACCOUNTS)), 'finished_at_utc': finished.isoformat(),
                'inputs_sha256': {p: sha(ROOT/p) for p in INPUTS},
                'artifacts': [{'path': f'{HERE}/cross-browser-e2e-matrix.json', 'sha256': sha(out/'cross-browser-e2e-matrix.json')}] + artifacts,
                'limitations': LIMITS}
    dump(out/'manifest.json', manifest)
    sys.path.insert(0, str(ROOT/'scripts/implementation'))
    from review_maps_core import Files, audit_manifest
    found = audit_manifest(Files(ROOT), manifest)
    assert found == [], found
    receipt = f'{HERE}/manifest.json'
    row.update(status='passed', verified_receipt=receipt, blocked_by=None, next_action=None,
               decision='Passed 22 December 2026. ' + scope + ' Limits: ' + ' '.join(LIMITS))
    ledger['current_passed'] += 1
    ledger['new_passed'] += 1
    ledger['remaining'] -= 1
    ledger['updated_at_utc'] = now
    dump(ROOT/LEDGER, ledger)
    state['scenarios'][SID] = {'status': 'passed', 'evidence_path': receipt, 'scope': scope, 'run_id': max(ACCOUNTS), 'previous_state': state['scenarios'].get(SID)}
    dump(ROOT/STATE, state)
    link = f'[receipt](../../../{receipt})'
    for path, before, after in (
            (row['checklist_path'], r'- \[ \] (`P12-T029` — [^\n]*?execute all variants\.)', rf'- [x] \1 **Passed** — {link}.'),
            (row['validation_path'], r'(### P12-T029 [^\n]*\n\n\*\*Status:\*\*) planned / not run\.', rf'\1 passed within the declared browser profiles ({link}).')):
        text, n = re.subn(before, after, (ROOT/path).read_text())
        assert n == 1, path
        (ROOT/path).write_text(text)
    print(json.dumps({k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}))


if __name__ == '__main__':
    main(*sys.argv[1:])
