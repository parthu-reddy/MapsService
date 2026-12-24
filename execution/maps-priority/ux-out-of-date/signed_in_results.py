#!/usr/bin/env python3
"""Rewrite signed-in-results.json from the retained reports: which browsers each signed-in check passed in, and what is left.

Run it from the worktree that holds the evidence, after new runs. It reads every report under evidence/integration/java-identity/browser
written since the page redesign and keeps, per check and browser, the newest pass. Text a person wrote (notes, why_left,
first_failure) is kept; why_left goes once nothing is left. It never edits a report, a receipt or the ledger.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULTS = Path(__file__).with_name('signed-in-results.json')
SESSIONS = ROOT/'evidence/integration/java-identity/browser'
SINCE = '20261223T220000'
FIVE = ('chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated')
ONE = FIVE[:1]
OVERLAY, FILTERS = ('original P06-T027',), ('original P06-T018',)
JOURNEYS = ('original P12-T003', 'original P12-T004', *FILTERS, *OVERLAY, 'original P12-T002', 'real Java sign-in saves and reloads',
            'real native directions save exact', 'original P11-T007', 'original P07-T034', 'original P15-T004 browser refuses',
            'real sign-in and sign-out hold', 'original P15-T016')
# check -> (the tests that together are its procedure, its original browsers)
CHECKS = {'P05-T004': (('original P05-T011', 'original P05-T004'), ONE), 'P05-T024': (('original P05-T024',), ONE),
          'P05-T029': (('original P05-T029',), ONE), 'P08-T036': (('original P05-T029',), ONE),
          'P08-T032': (('original P08-T032',), ONE), 'P08-T033': (('original P08-T033',), ONE),
          'P06-T013': (FILTERS+OVERLAY, FIVE), 'P06-T027': (OVERLAY, FIVE), 'P06-T028': (OVERLAY, FIVE), 'P06-T029': (OVERLAY, FIVE),
          'P11-T007': (('original P11-T007',), FIVE), 'P12-T002': (('original P12-T002',), FIVE),
          'P12-T003': (('original P12-T003',), FIVE), 'P12-T004': (('original P12-T004',), FIVE), 'P12-T029': (JOURNEYS, FIVE), 'XC-T022': (('original XC-T022',), ONE),
          'P06-T018': (FILTERS, FIVE)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tests(suite):
    for spec in suite.get('specs', []):
        for test in spec['tests']:
            yield spec['title'], test
    for child in suite.get('suites', []):
        yield from tests(child)


def passes():
    """(title prefix, browser) -> the newest report folder, when that newest attempt passed. A pass counts only from a run that
    passed as a whole, on its one attempt; a later failure of the same test in the same browser takes an earlier pass away."""
    found, prefixes = {}, {title for titles, _ in CHECKS.values() for title in titles}
    for folder in sorted(path for path in SESSIONS.iterdir() if path.name >= SINCE and (path/'report.json').is_file() and (path/'playwright.json').is_file()):
        report = json.loads((folder/'report.json').read_text())
        clean = report['status'] == 'passed' and not report['errors']
        for suite in json.loads((folder/'playwright.json').read_text()).get('suites', []):
            for title, test in tests(suite):
                results = [result['status'] for result in test['results']]
                for prefix in (prefix for prefix in prefixes if title.startswith(prefix)):
                    if clean and test['status'] == 'expected' and results == ['passed']:
                        found[prefix, test['projectName']] = folder
                    elif any(result not in ('passed', 'skipped') for result in results):
                        found.pop((prefix, test['projectName']), None)
    return found


def current(name):
    path = ROOT/name
    return sha(path) if path.is_file() else None


def main():
    data, found = json.loads(RESULTS.read_text()), passes()
    for check, (titles, browsers) in CHECKS.items():
        row, evidence, changed = data['checks'][check], {}, set()
        for browser in browsers:
            for folder in dict.fromkeys(found[title, browser] for title in titles if (title, browser) in found):
                report = json.loads((folder/'report.json').read_text())
                changed |= {name for name, digest in report['inputs_sha256'].items() if current(name) != digest}
                evidence.setdefault(browser, []).append({'report': str((folder/'report.json').relative_to(ROOT)), 'report_sha256': sha(folder/'report.json'),
                                                         'inputs': len(report['inputs_sha256']), 'started_at_utc': folder.name})
        missing = [f'{title} in {browser}' for title in titles for browser in browsers if (title, browser) not in found]
        row.update(evidence=evidence, status='left' if missing else 'passed', inputs_changed_since=sorted(changed))
        row.pop('not_passed', None)
        if missing:
            row['not_passed'] = missing
        else:
            row.pop('why_left', None)
    counts = {}
    for row in data['checks'].values():
        counts[row['status']] = counts.get(row['status'], 0)+1
    data['counts'] = counts
    RESULTS.write_text(json.dumps(data, indent=1)+'\n')
    print(counts, *(f'{name}: {row["not_passed"]}' for name, row in data['checks'].items() if row.get('not_passed')), sep='\n')


if __name__ == '__main__':
    main()
