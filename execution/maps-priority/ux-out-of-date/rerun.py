#!/usr/bin/env python3
"""Record the out-of-date passes whose browser steps pass again on the present page.

  python3 execution/maps-priority/ux-out-of-date/rerun.py SUITE=RUN [SUITE=RUN ...] [--write]

RUN is a browser evidence folder holding playwright.json; give a suite more than once when its browsers ran apart. Every
result is recounted from those raw reports: a check counts only when each of its tests is present and passed in every one of
its browsers. A failure in any given run stops the check, so a later pass never hides an earlier failure of the same input.
Name a first failure that was fixed with --earlier SUITE=RUN: it is kept in the receipt and does not count.
The steps that need no page keep their earlier receipt, which stays where it is. Without --write only the verdicts print.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEDGER, STATE = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json', 'execution/STATE.json'
FIVE = ('chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated')
ONE = ('chromium-desktop',)
# The page these receipts speak for, and their folder. An older page's receipts (rebuilt-page) stay where they are.
PAGE, FOLDER = 'the page of 28 December 2026 (MapExperience, with its three fixes)', 'map-experience-page'
SPECS = {
    'map': ('tests/e2e/mapexperience/workspace.spec.ts', 'scripts/mapexperience/probe.py'),
    'inspector': ('tests/e2e/mapexperience/workspace.spec.ts', 'scripts/mapexperience/probe.py --inspector'),
    'assets': ('tests/e2e/assets/assets.spec.ts', 'scripts/mapassets/probe.py'),
    'terrain': ('tests/e2e/terrain/terrain.spec.ts', 'scripts/mapexperience/probe.py --terrain'),
    'postal': ('tests/e2e/postalexplorer/explorer.spec.ts', 'scripts/postalexplorer/probe.py'),
    'saved': ('tests/e2e/savedareas/saved.spec.ts', 'scripts/areasaved/probe.py'),
    'studio': ('tests/e2e/areas/studio.spec.ts', 'scripts/areaeditor/probe.py'),
    'search': ('tests/e2e/search/search.spec.ts', 'scripts/searchui/probe.py'),
    'directions': ('tests/e2e/directions/routes.spec.ts', 'scripts/directions/probe.py --saved-selection'),
    'compatibility': ('tests/e2e/compatibility/client.spec.ts', 'scripts/implementation/probe_metadata_browser.py --compatibility'),
    'roads': ('tests/e2e/roads/selection.spec.ts', 'scripts/implementation/probe_roads.py --browser --closed-loop'),
    'publication': ('tests/e2e/areapublication/publication.spec.ts', 'scripts/arearevisions/probe.py --browser'),
}
LINKS = ('public view link restores', 'public view link rejects')
LOCATION = ('location has no request before action', 'location denied', 'location timeout', 'location unavailable', 'location silent',
            'location unsupported', 'location insecure')
SAVED = ('save reload and canonical', 'two editor pages', 'lost committed', 'keyboard-only', 'declared 551', 'live approximate',
         'targeted saved', 'canonical saved transfer', 'lost uncommitted')
ROUTES = ('three intermediate', 'late success and failure', 'cancel aborts', 'strict input truck')
SEARCH = ('submit suggestions', 'stale success failure', 'cancel reaches', 'PIN and coordinate', 'map reverse picking')
GRAPHICS = ('keyboard public', 'real graphics', 'unsupported graphics')
# check: {suite: (test title beginnings, browsers)}. The tests are those of the original command, by title.
CHECKS = {
    'P06-T015': {'assets': (('streets and dark render',), FIVE)},
    'P06-T016': {'assets': (('missing ',), FIVE)},
    'P13-T003': {'assets': (('streets and dark render',), ONE)},
    'P06-T017': {'terrain': (('elevation renders', 'known DEM pixels'), ONE), 'map': (('inspector preserves',), FIVE)},
    'P12-T006': {'terrain': (('elevation renders', 'known DEM pixels'), ONE), 'map': (('inspector preserves',), FIVE)},
    'P12-T007': {'terrain': (('elevation renders', 'known DEM pixels'), ONE)},
    'P06-T019': {'map': (LINKS, FIVE)},
    'P06-T021': {'inspector': (('canonical inspector clears', 'canonical inspector ignores', 'canonical inspector keeps', 'canonical inspector distinguishes',
                              'canonical inspector gives explicit'), ONE), 'map': (('inspector preserves',), FIVE)},
    'P06-T022': {'map': (('inspector preserves', 'coordinate precision', 'superseded resource', 'late tile'), FIVE)},
    'P06-T023': {'map': (('inspector preserves', 'coordinate precision', 'superseded resource', 'late tile'), FIVE)},
    'P06-T024': {'map': (LOCATION, FIVE)},
    'P06-T025': {'map': (LOCATION, FIVE)},
    'P12-T001': {'map': (('public map renders', 'coordinate precision', *LINKS), FIVE), 'assets': (('streets and dark render',), FIVE)},
    'P12-T005': {'map': (('coordinate precision', *LINKS), FIVE)},
    'P12-T008': {'map': (('public view link rejects satellite', 'public view link rejects hybrid', 'inspector preserves'), FIVE)},
    'P12-T027': {'map': (('coordinate precision', *LINKS), FIVE)},
    'P12-T026': {'map': (LOCATION, FIVE), 'compatibility': (('location ', 'permission revocation'), FIVE)},
    'P07-T004': {'postal': (('malformed unknown', 'real point lookup'), FIVE)},
    'P07-T027': {'postal': (('search pages exact', 'map polygon clicks'), FIVE)},
    'P07-T028': {'postal': (('late selection', 'changed release'), FIVE)},
    'P07-T029': {'postal': (('keyboard controls', 'malformed unknown', 'canonical selection survives'), FIVE)},
    'P08-T008': {'saved': (('drawn hole', 'save reload and canonical', 'live approximate preview'), FIVE),
                 'studio': (('explicit canonical import', 'invalid CRS', 'native desktop vertex drag'), FIVE)},
    'P08-T009': {'saved': (SAVED, FIVE)}, 'P08-T010': {'saved': (SAVED, FIVE)}, 'P08-T037': {'saved': (SAVED, FIVE)},
    'P08-T038': {'saved': (SAVED, FIVE)}, 'P08-T039': {'saved': (SAVED, FIVE)}, 'P08-T040': {'saved': (SAVED, FIVE)},
    'P08-T031': {'publication': (('reviewed area publication',), FIVE)},
    'P09-T005': {'directions': (('second alternative survives', 'native alternatives switch'), FIVE)},
    'P09-T019': {'directions': (('second alternative survives', 'native alternatives switch'), FIVE)},
    'P09-T018': {'directions': (ROUTES, FIVE)}, 'P09-T021': {'directions': (ROUTES, FIVE)}, 'P09-T022': {'directions': (ROUTES, FIVE)},
    'P12-T031': {'directions': (ROUTES, FIVE)},
    'P10-T016': {'roads': (('single closed physical edge', 'keyboard controls'), FIVE)},
    'P10-T018': {'roads': (('single closed physical edge', 'keyboard controls'), FIVE)},
    'P10-T024': {'roads': (('single closed physical edge', 'keyboard controls'), FIVE)},
    'P11-T001': {'search': (('same-name state', 'country membership', 'PIN and coordinate'), FIVE)},
    'P11-T004': {'search': (('same-name state', 'submit suggestions'), FIVE)},
    'P11-T010': {'search': (('same-name state',), FIVE)},
    'XC-T015': {'search': (('country membership',), FIVE)},
    'P11-T013': {'search': (SEARCH, FIVE)}, 'P11-T019': {'search': (SEARCH, FIVE)}, 'P11-T020': {'search': (SEARCH, FIVE)},
    'P11-T021': {'search': ((*SEARCH, 'reverse and category'), FIVE)},
    'P11-T026': {'search': (('each location failure',), FIVE)},
    'P12-T024': {'compatibility': (GRAPHICS, FIVE)}, 'P12-T028': {'compatibility': (GRAPHICS, FIVE)},
    'XC-T028': {'studio': (('unadmitted extension',), FIVE)},
}
LIMITS = [f'The page steps ran again on {PAGE}. Steps that need no page (database, engine, import and API checks) keep the earlier receipt named here; they were not repeated.',
          'Owned fixtures, not real India data. Emulated phones, not physical devices. Chromium drew on the Mac\'s graphics chip.',
          ]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def tests(suite):
    for child in suite.get('suites', []):
        yield from tests(child)
    for spec in suite.get('specs', []):
        for t in spec['tests']:
            if t['status'] != 'skipped' and t['results']:
                yield t['projectName'], spec['title'], 'passed' if t['status'] == 'expected' else 'failed'


def judge(needs, runs):
    """What is missing for one check. needs: {suite: (titles, browsers)}; runs: {suite: [(browser, title, result)]}."""
    missing = []
    for suite, (titles, browsers) in needs.items():
        for browser in browsers:
            for title in titles:
                found = [r for b, t, r in runs.get(suite, []) if b == browser and t.startswith(title)]
                if not found:
                    missing.append(f'{suite} {browser}: "{title}" did not run')
                elif set(found) != {'passed'}:
                    missing.append(f'{suite} {browser}: "{title}" failed')
    return missing


def retried(rows, retries):
    """Put each retry (suite, run, reason, its rows) in place of the same test's failure; returns what was replaced.
    A retry may not add a test that had no failure, and one that failed again changes nothing."""
    replaced = []
    for suite, run, reason, again in retries:
        for browser, title, result in again:
            before = [i for i, (b, t, r) in enumerate(rows.get(suite, [])) if (b, t, r) == (browser, title, 'failed')]
            if not before:
                raise SystemExit(f'nothing to retry: {suite} {browser}: "{title}"')
            if result == 'passed':
                for i in before:
                    rows[suite][i] = (browser, title, 'passed')
                replaced.append({'suite': suite, 'browser': browser, 'test': title, 'retry': run, 'why_the_first_run_failed': reason})
    return replaced


def unclean(run):
    """Whether the runner reported that its hashed inputs changed under it, which proves nothing about either version."""
    report = run/'report.json'
    return report.is_file() and any('changed during' in e for e in json.loads(report.read_text()).get('errors', []))


def named(pairs):
    found = {}
    for pair in pairs:
        suite, _, run = pair.partition('=')
        if suite not in SPECS or not (ROOT/run/'playwright.json').is_file():
            raise SystemExit(f'unknown suite or no playwright.json: {pair}')
        if unclean(ROOT/run):
            raise SystemExit(f'its inputs changed while it ran: {pair}')
        found.setdefault(suite, []).append(run)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('runs', nargs='+')
    parser.add_argument('--earlier', action='append', default=[])
    parser.add_argument('--retry', action='append', default=[], metavar='SUITE=RUN:REASON', help='a rerun of failed tests alone; the first failure stays in the receipt')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    runs, earlier = named(args.runs), named(args.earlier)
    raw = {suite: [json.loads((ROOT/run/'playwright.json').read_text()) for run in paths] for suite, paths in runs.items()}
    rows = {suite: [row for report in reports for row in tests(report)] for suite, reports in raw.items()}
    retries = []
    for text in args.retry:
        pair, _, reason = text.partition(':')
        if not reason.strip():
            raise SystemExit('a retry needs the reason its first run failed')
        for suite, (run,) in named([pair]).items():
            report = json.loads((ROOT/run/'playwright.json').read_text())
            retries.append((suite, run, reason.strip(), list(tests(report))))
            runs[suite].append(run)
            raw[suite].append(report)
    replaced = retried(rows, retries)
    ledger, state = json.loads((ROOT/LEDGER).read_text()), json.loads((ROOT/STATE).read_text())
    by_id, commit = {r['scenario_id']: r for r in ledger['rows']}, subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    recorded, open_, now = [], {}, datetime.now(timezone.utc).isoformat()
    for check, needs in CHECKS.items():
        row = by_id[check]
        if row['status'] != 'out_of_date' or not set(needs) & set(runs):
            continue
        missing = judge(needs, rows)
        if missing:
            open_[check] = missing
            continue
        recorded.append(check)
        if not args.write:
            continue
        folder, artifacts, matrix = f"evidence/{check.split('-')[0]}/{check}/{FOLDER}", [], {}
        for suite, (titles, browsers) in needs.items():
            for kind, paths in (('runs', runs[suite]), ('earlier', earlier.get(suite, []))):
                for run in paths:
                    copy = f'{folder}/{kind}/{suite}-{Path(run).name}.json'
                    (ROOT/copy).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT/run/'playwright.json', ROOT/copy)
                    artifacts.append({'path': copy, 'sha256': sha(ROOT/copy)})
            matrix[suite] = {b: sorted({t for browser, t, _ in rows[suite] if browser == b and t.startswith(tuple(titles))}) for b in browsers}
        result = f'{folder}/browser-steps.json'
        again = [r for r in replaced if r['suite'] in needs and r['test'].startswith(tuple(needs[r['suite']][0]))]
        dump(ROOT/result, {'schema_version': 1, 'id': check, 'verdict': 'passed', 'commit': commit, 'passed_tests': matrix, 'selective_retries': again, 'earlier_receipt': row['out_of_date_receipt'], 'limitations': LIMITS})
        spans = [(datetime.fromisoformat(r['stats']['startTime'].replace('Z', '+00:00')), r['stats']['duration']) for s in needs for r in raw[s]]
        scope = f'Browser steps of the original procedure on {PAGE}: ' + '; '.join(
            f"{suite} tests ({', '.join(t.strip() for t in titles)}) in {len(browsers)} browser{'s' if len(browsers) > 1 else ''}" for suite, (titles, browsers) in needs.items()) + '.'
        inputs = ['tests/e2e/shell.ts', 'tests/e2e/playwright.config.ts', str(Path(__file__).resolve().relative_to(ROOT)), *[SPECS[s][0] for s in needs]]
        manifest = {'schema_version': 1, 'id': check, 'status': 'passed', 'scope': scope, 'command': [f'python3 {SPECS[s][1]}' for s in needs],
                    'started_at_utc': min(s for s, _ in spans).isoformat(), 'finished_at_utc': max(s + timedelta(milliseconds=d) for s, d in spans).isoformat(),
                    'inputs_sha256': {p: sha(ROOT/p) for p in inputs}, 'artifacts': [{'path': result, 'sha256': sha(ROOT/result)}, *artifacts], 'limitations': LIMITS}
        receipt = f'{folder}/manifest.json'
        dump(ROOT/receipt, manifest)
        sys.path.insert(0, str(ROOT/'scripts/implementation'))
        from review_maps_core import Files, audit_manifest
        problems = audit_manifest(Files(ROOT), manifest)
        if problems:
            raise SystemExit(f'{check}: {problems}')
        row.update(status='passed', verified_receipt=receipt, blocked_by=None, next_action=None,
                   decision=f'Passed again on {PAGE}, {now[:10]}. {scope} ' + ' '.join(LIMITS))
        entry = state['scenarios'].get(check) or {}
        state['scenarios'][check] = {'status': 'passed', 'evidence_path': receipt, 'scope': scope, 'run_id': Path(runs[next(iter(needs))][-1]).name,
                                     'previous_state': {k: v for k, v in entry.items() if k != 'previous_state'}}
        ledger['new_passed'] += 1
        ledger['current_passed'] += 1
        ledger['remaining'] -= 1
    if args.write and recorded:
        ledger['updated_at_utc'] = state['updated_at_utc'] = now
        dump(ROOT/LEDGER, ledger)
        dump(ROOT/STATE, state)
    print(json.dumps({'recorded' if args.write else 'would_record': recorded, 'open': open_, 'current_passed': ledger['current_passed'], 'remaining': ledger['remaining']}, indent=1))


if __name__ == '__main__':
    main()
