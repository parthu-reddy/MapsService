#!/usr/bin/env python3
"""Record the signed-in and release checks from the runs another worktree kept, and P12-T029, which also needs the
workflow and compatibility suites run here (rerun.py records the other suites run here).

  python3 execution/maps-priority/ux-out-of-date/record_signed_in.py --from WORKTREE [--only ID ...] [--write]

It trusts no results file: it reads every run's own report. A check counts when, for each of its tests in each of its
browsers, a run that passed as a whole (or failed only in tests that later passed so) has it, and no later run of that test failed. An older failure is kept in the
receipt. The newest result being a failure refuses the check, even when an earlier run passed.
The raw reports are copied, never moved. Without --write only the verdicts print.
"""
import argparse
import base64
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rerun import FIVE, LEDGER, ONE, ROOT, STATE, dump, sha  # noqa: E402

SINCE = '20261223T220000'  # the first run on the rebuilt page
KINDS = {'session': 'evidence/integration/java-identity/browser', 'pool': 'evidence/P13/pool-browser', 'composition': 'evidence/P13/release-composition-runs'}
HERE = {'workflow': 'evidence/P12/workflow-browser', 'compatibility': 'evidence/P12/compatibility-browser'}
OVERLAY, FILTERS = ('session', 'original P06-T027'), ('session', 'original P06-T018')
OUTAGE = tuple(('composition', t) for t in ('live MVT search and native directions', 'actual graph and search stops'))
SKEW, POOL = ('composition', 'search release skew'), tuple(('pool', t, base) for base in ('/', '/maps-service/') for t in ('retains old map', 'expiry offers'))
JOURNEYS = tuple(('session', t) for t in ('original P12-T003', 'original P12-T004', 'original P06-T018', 'original P06-T027', 'original P12-T002',
    'real Java sign-in saves and reloads', 'real native directions save exact', 'original P11-T007', 'original P07-T034',
    'original P15-T004 browser refuses', 'real sign-in and sign-out hold', 'original P15-T016'))

WORKFLOWS = tuple(('workflow', t) for t in ('cold warm viewports', 'long session', 'public selection filters', 'PIN boundary and corner filter',
    'selected public tile', 'private saved path', 'denied and late private path', 'hostile oversized duplicate', 'saved area restoration',
    'restored search missing', 'restored search changed', 'restored search malformed', 'repeated saved route selection'))
COMPATIBILITY = tuple(('compatibility', t) for t in ('keyboard public selection', 'high DPR viewport', 'location stale', 'location future', 'location inaccurate',
    'location invalid', 'location clear', 'permission revocation', 'real graphics context loss', 'unsupported graphics', 'reduced motion forced colours',
    'slow network keeps', 'dropped and stalled requests', 'controls, status regions', 'text meets contrast', 'Devanagari and Kannada'))


def own(check, *also, browsers=ONE):
    return tuple(('session', 'original ' + c) for c in (*also, check)), browsers


# check: (its tests as (kind, title beginning[, address the page is served at]), browsers)
CHECKS = {
    'P05-T004': own('P05-T004', 'P05-T011'), 'P05-T024': own('P05-T024'), 'P05-T029': own('P05-T029'), 'P08-T036': own('P05-T029'),
    'P08-T032': own('P08-T032'), 'P08-T033': own('P08-T033'), 'P10-T025': own('P10-T025'), 'P11-T011': own('P11-T011'),
    'XC-T001': own('XC-T001'), 'XC-T022': own('XC-T022'),
    'P06-T018': ((FILTERS,), FIVE), 'P06-T020': ((FILTERS,), FIVE), 'P06-T013': ((FILTERS, OVERLAY), FIVE),
    'P06-T027': ((OVERLAY,), FIVE), 'P06-T028': ((OVERLAY,), FIVE), 'P06-T029': ((OVERLAY,), FIVE),
    'P11-T007': own('P11-T007', browsers=FIVE), 'P12-T002': own('P12-T002', browsers=FIVE), 'P12-T003': own('P12-T003', browsers=FIVE),
    'P12-T004': own('P12-T004', browsers=FIVE), 'P06-T026': own('P12-T004', browsers=FIVE), 'P12-T029': ((*JOURNEYS, *WORKFLOWS, *COMPATIBILITY), FIVE),
    'P06-T030': ((('pool', 'expired workspace', '/'),), FIVE), 'P13-T013': (POOL, FIVE), 'XC-T014': (POOL, FIVE),
    'P11-T025': ((SKEW,), ONE), 'P13-T015': ((SKEW,), ONE), 'P15-T018': (OUTAGE, ONE), 'P15-T019': (OUTAGE, ONE),
}
# Steps that only run when switched on: the run must hold the report they attach.
ATTACHED = {'P06-T020': 'p06-t020-filter-cache-report'}
# Steps that ran in the native half of the composition run: its log must say so, and joins the receipt.
NATIVE = {'P15-T018': 'PASS: TestNativeReleaseComposition', 'P15-T019': 'actual current archive corruption refused, separate prior native set restored with unchanged acknowledged user tables/grants'}
# Half of the procedure is proven by a check that already passed on the rebuilt page here: its receipt becomes part of this one.
REUSED = {'P06-T026': 'P06-T019'}
SECRET = re.compile(r'eyJ[\w-]{10,}\.|PRIVATE KEY|"(?:password|otp|csrf_token|access_token|refresh_token)"\s*:\s*"[^"]', re.I)
LIMITS = ['Owned synthetic fixtures on one Mac, not real India data and not the live site. Emulated phones, not physical devices.']
STAND_INS = {'session': 'The gateway, front door and search images of the signed-in stack are stand-ins built from what was on this Mac: this proves application behaviour, not the published images.',
             'workflow': 'The workflow and compatibility suites use fixed test accounts and stored answers of the search and PIN services.',
             'composition': 'The current pinned Martin image and the graph of a sealed directions run stand in for the original ones, which are gone.'}


def results(suite):
    """(browser, title, passed or failed, names attached, first error line) of every test that ran."""
    for child in suite.get('suites', []):
        yield from results(child)
    for spec in suite.get('specs', []):
        for test in spec['tests']:
            tries = [r for r in test['results'] if r['status'] != 'skipped']
            if tries:
                errors = [e.get('message', '') for r in tries for e in r.get('errors', [])]
                yield (test['projectName'], spec['title'], 'passed' if [r['status'] for r in tries] == ['passed'] else 'failed',
                       {a['name'] for r in tries for a in r.get('attachments', [])}, re.sub(r'\x1b\[[0-9;]*m', '', errors[0]).split('\n')[0][:200] if errors else '')


def specs(suite):
    for child in suite.get('suites', []):
        yield from specs(child)
    for spec in suite.get('specs', []):
        yield spec['file'], spec['title']


def history(source):
    """Every run on the rebuilt page, oldest first."""
    found = []
    for root, kind, folder in [*((source, *k) for k in KINDS.items()), *((ROOT, *k) for k in HERE.items())]:
        for run in (root/folder).iterdir():
            if run.name >= SINCE and (run/'playwright.json').is_file() and (run/'report.json').is_file():
                report = json.loads((run/'report.json').read_text())
                base = (report.get('selection') or {}).get('base', '/') if kind in ('pool', *HERE) else '/'
                found.append({'errors': report.get('errors', []), 'kind': kind, 'root': root, 'run': run, 'base': base, 'whole': report['status'] == 'passed' and not report.get('errors'),
                              'tests': list(results(json.loads((run/'playwright.json').read_text())))})
    return mended(sorted(found, key=lambda r: r['run'].name))


def mended(runs):
    """A run of the suites here also counts when nothing was wrong with it but tests that later passed in a whole run."""
    for i, run in enumerate(runs):
        failed = {(b, t) for b, t, result, *_ in run['tests'] if result == 'failed'}
        later = {(b, t) for r in runs[i+1:] if r['whole'] and (r['kind'], r['base']) == (run['kind'], run['base']) for b, t, *_ in r['tests']}
        if run['kind'] in HERE and not run['whole'] and run['errors'] == ['ValueError: browser inventory failed'] and failed and failed <= later:
            run['whole'] = True
    return runs


def log(run):
    path = run['run']/'native-composition.stdout'
    return path.read_text() if path.is_file() else ''


def judge(needs, browsers, runs, attached=None, native=None):
    """(missing, chosen {(test, browser): run}, earlier failures) for one check."""
    missing, chosen, earlier = [], {}, []
    for need in needs:
        kind, title, base = (*need, '/')[:3]
        for browser in browsers:
            newest = failed = None
            for run in runs:
                if run['kind'] != kind or run['base'] != base:
                    continue
                for b, t, result, names, error in run['tests']:
                    if b != browser or not t.startswith(title):
                        continue
                    if result == 'failed':
                        failed = {'run': run['run'].name, 'browser': b, 'test': t, 'error': error}
                        earlier.append(failed)
                        newest = None
                    elif run['whole'] and (not attached or attached in names) and (not native or native in log(run)):
                        newest, failed = run, None
            if newest:
                chosen[need, browser] = newest
            else:
                missing.append(f'{browser} {base}: "{title}" ' + (f"failed last, in {failed['run']}: {failed['error']}" if failed else 'has no whole passing run'))
    return missing, chosen, earlier


def readable(path):
    """The report's text with its attachments decoded, to look for anything secret before it is copied into Git."""
    text = path.read_text()
    bodies = re.findall(r'"body"\s*:\s*"([A-Za-z0-9+/=]+)"', text)
    return text + ''.join(base64.b64decode(b).decode('utf-8', 'replace') for b in bodies)


def between(old, new, digest):
    """The bytes a run read while a change was only partly made: the old text with some of the new hunks, proven by its hash."""
    hunks = [h for h in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if h[0] != 'equal']
    for chosen in range(1 << len(hunks) if len(hunks) <= 12 else 0):
        text, at = [], 0
        for i, (_, a, b, c, d) in enumerate(hunks):
            text += old[at:a] + (new[c:d] if chosen >> i & 1 else old[a:b])
            at = b
        data = ''.join(text + old[at:]).encode()
        if hashlib.sha256(data).hexdigest() == digest:
            return data
    return None


def as_run(source, name, digest):
    """The bytes of an input as the run read them, from the worktree or its history."""
    if (source/name).is_file() and sha(source/name) == digest:
        return (source/name).read_bytes()
    for commit in subprocess.check_output(['git', 'log', '--format=%H', '-30', '--', name], cwd=source, text=True).split():
        data = subprocess.run(['git', 'show', f'{commit}:{name}'], cwd=source, capture_output=True).stdout
        if hashlib.sha256(data).hexdigest() == digest:
            return data
    commits = subprocess.check_output(['git', 'log', '--format=%H', '-30', '--', name], cwd=source, text=True).split()
    texts = [subprocess.check_output(['git', 'show', f'{commit}:{name}'], cwd=source, text=True).splitlines(True) for commit in commits]
    for new, old in zip(texts, texts[1:]):
        data = between(old, new, digest)
        if data:
            return data
    raise SystemExit(f'the bytes of {name} that the run read are gone')


def receipt(check, needs, browsers, chosen, earlier, previous, commit, reused=None):
    folder, artifacts, inputs, changed, commands, spans, seen = f"evidence/{check.split('-')[0]}/{check}/rebuilt-page", [], {}, {}, [], [], []
    for run in chosen.values():
        if run['run'] in seen:
            continue
        seen.append(run['run'])
        report, raw = json.loads((run['run']/'report.json').read_text()), json.loads((run['run']/'playwright.json').read_text())
        for name in ('report.json', 'playwright.json', *(['native-composition.stdout'] if check in NATIVE else [])):
            if SECRET.search(readable(run['run']/name)):
                raise SystemExit(f"{check}: {run['run'].name}/{name} holds something secret; nothing is copied")
            copy = f"{folder}/runs/{run['kind']}-{run['run'].name}-{name}"
            (ROOT/copy).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(run['run']/name, ROOT/copy)
            artifacts.append({'path': copy, 'sha256': sha(ROOT/copy)})
        used = tuple({'/' + file for file, title in specs(raw) if title.startswith(tuple(n[1] for n in needs))})
        for name, digest in report['inputs_sha256'].items():
            if name.startswith('tests/e2e/') and name.endswith(used):
                snapshot = f'{folder}/inputs/{digest[:12]}-{Path(name).name}.snapshot'
                (ROOT/snapshot).parent.mkdir(parents=True, exist_ok=True)
                (ROOT/snapshot).write_bytes(as_run(run['root'], name, digest))
                inputs[snapshot] = digest
        changed[run['run'].name] = sorted(n for n, digest in report['inputs_sha256'].items() if not (ROOT/n).is_file() or sha(ROOT/n) != digest)
        runner = {'session': 'scripts/e2e/maps_session.py --live-stack', 'pool': 'scripts/releasepool/browser.py',
                  'workflow': 'scripts/implementation/probe_metadata_browser.py --workflows', 'compatibility': 'scripts/implementation/probe_metadata_browser.py --compatibility', 'composition': 'scripts/releasecomposition/probe.py ' + ('--startup --outages --object-rollback --search-recovery' if (report.get('selection') or {}).get('startup') else '--workspace --search-skew')}[run['kind']]
        commands.append(f"python3 {runner}  # {run['run'].name}, selection {json.dumps(report.get('selection'), sort_keys=True)}")
        start = datetime.fromisoformat(raw['stats']['startTime'].replace('Z', '+00:00'))
        spans.append((start, start + timedelta(milliseconds=raw['stats']['duration'])))
    if not inputs:
        raise SystemExit(f'{check}: its reports name no test file among their inputs')
    page = sorted({n.removeprefix('apps/web/src/') for names in changed.values() for n in names if n.startswith('apps/web/src/')})
    limits = [*([f"Some runs used the rebuilt page before the two branches were merged; it differs from this one in {', '.join(page)}."] if page else []), *LIMITS, *(text for kind, text in STAND_INS.items() if any(n[0] == kind for n in needs))]
    passed = [{'test': n[1], **({'served_at': n[2]} if len(n) > 2 else {}), 'browser': b, 'run': r['run'].name} for (n, b), r in chosen.items()]
    result = f'{folder}/browser-steps.json'
    dump(ROOT/result, {'schema_version': 1, 'id': check, 'verdict': 'passed', 'recorded_at_commit': commit, 'passed_tests': passed, 'earlier_failures': earlier,
                       'inputs_that_differ_on_this_branch': changed, 'earlier_receipt': previous, 'limitations': limits})
    scope = 'Original procedure on the rebuilt page: ' + '; '.join(dict.fromkeys(f'"{n[1]}"' + (f' at {n[2]}' if len(n) > 2 else '') for n in needs)) + f" in {len(browsers)} browser{'s' if len(browsers) > 1 else ''}, run on claude/signed-in-checks-e662c9{', the workflow and compatibility suites on this branch' if any(n[0] in HERE for n in needs) else ''}."
    if reused:
        artifacts.append({'path': reused, 'sha256': sha(ROOT/reused)})
        scope += f' The rest is proven by {REUSED[check]}, passed on this branch ({reused}).'
    manifest = {'schema_version': 1, 'id': check, 'status': 'passed', 'scope': scope, 'command': commands, 'started_at_utc': min(s for s, _ in spans).isoformat(),
                'finished_at_utc': max(f for _, f in spans).isoformat(), 'inputs_sha256': inputs, 'artifacts': [{'path': result, 'sha256': sha(ROOT/result)}, *artifacts], 'limitations': limits}
    dump(ROOT/folder/'manifest.json', manifest)
    sys.path.insert(0, str(ROOT/'scripts/implementation'))
    from review_maps_core import Files, audit_manifest
    problems = audit_manifest(Files(ROOT), manifest)
    if problems:
        raise SystemExit(f'{check}: {problems}')
    return f'{folder}/manifest.json', scope, limits, seen[-1].name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--from', dest='source', type=Path, required=True)
    parser.add_argument('--only', nargs='+', choices=sorted(CHECKS))
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    source, runs = args.source.resolve(), history(args.source.resolve())
    ledger, state = json.loads((ROOT/LEDGER).read_text()), json.loads((ROOT/STATE).read_text())
    rows, now = {r['scenario_id']: r for r in ledger['rows']}, datetime.now(timezone.utc).isoformat()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    recorded, refused = [], {}
    for check in args.only or CHECKS:
        row, (needs, browsers) = rows[check], CHECKS[check]
        if row['status'] != 'out_of_date':
            continue
        missing, chosen, earlier = judge(needs, browsers, runs, ATTACHED.get(check), NATIVE.get(check))
        other = rows.get(REUSED.get(check))
        if other and not (other['status'] == 'passed' and '/rebuilt-page/' in (other['verified_receipt'] or '')):
            missing.append(f"{REUSED[check]} has not passed on the rebuilt page")
        if missing:
            refused[check] = missing
            continue
        recorded.append(check)
        if not args.write:
            continue
        path, scope, limits, last = receipt(check, needs, browsers, chosen, earlier, row['out_of_date_receipt'], commit, other and other['verified_receipt'])
        row.update(status='passed', verified_receipt=path, blocked_by=None, next_action=None, decision=f'Passed again on the rebuilt page, {now[:10]}. {scope} ' + ' '.join(limits))
        entry = state['scenarios'].get(check) or {}
        state['scenarios'][check] = {'status': 'passed', 'evidence_path': path, 'scope': scope, 'run_id': last, 'previous_state': {k: v for k, v in entry.items() if k != 'previous_state'}}
        ledger['new_passed'] += 1
        ledger['current_passed'] += 1
        ledger['remaining'] -= 1
    if args.write and recorded:
        ledger['updated_at_utc'] = state['updated_at_utc'] = now
        dump(ROOT/LEDGER, ledger)
        dump(ROOT/STATE, state)
    print(json.dumps({'recorded' if args.write else 'would_record': recorded, 'refused': refused, 'current_passed': ledger['current_passed'], 'remaining': ledger['remaining']}, indent=1))


if __name__ == '__main__':
    main()
