#!/usr/bin/env python3
"""Record P11-T017 from one run of scripts/e2e/staging.py on the live site.

  python3 execution/maps-priority/ux-out-of-date/record_live.py RUN [--earlier "RUN:why it failed" ...] [--write]

RUN is a folder name under evidence/deploy/oracle-staging/e2e. It must hold the final test in five browsers, all passed, and each
browser's own record of the café must show one source object in the list, in the detail and on the tile. Failed earlier runs stay named.
"""
import argparse
import base64
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_signed_in import SECRET, readable  # noqa: E402
from rerun import FOLDER, LEDGER, PAGE, ROOT, STATE, dump, sha  # noqa: E402

CHECK, RUNS, SPEC = 'P11-T017', 'evidence/deploy/oracle-staging/e2e', 'tests/e2e/staging/place.spec.ts'
BROWSERS = {'chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated'}
SCOPE = ('On the live site, reading only: a café chosen on the map has the same source id, type, name and place among the places the map shows, in its detail '
         'and in the bytes of the map tile, from the pinned source; the answer holds only the asked group and says how many there are in all. Five browser profiles.')
LIMITS = ['The live page has no source-detail button on a place picked from the map, because its map and its search are separate releases. The detail is the one the place card reads for the same id.',
          'One café in Bengaluru. Emulated phones, not physical devices.']


def links(report):
    """browser -> (status, its tile-poi-detail-link record)"""
    found = {}

    def walk(suite):
        for child in suite.get('suites', []):
            walk(child)
        for spec in suite.get('specs', []):
            for test in spec['tests']:
                last = test['results'][-1]
                body = next((a['body'] for a in last.get('attachments', []) if a['name'] == 'tile-poi-detail-link'), None)
                found[test['projectName']] = (last['status'], json.loads(base64.b64decode(body)) if body else None)
    walk(report)
    return found


def judge(report, found, spec_sha):
    wrong = []
    if report['passed'] is not True or report['exit_code'] != 0:
        wrong.append('the run did not pass')
    if report['inputs_sha256'].get(SPEC) != spec_sha:
        wrong.append('the test changed since')
    if set(found) != BROWSERS:
        wrong.append(f'browsers: {sorted(found)}')
    for browser, (status, link) in sorted(found.items()):
        if status != 'passed' or not link:
            wrong.append(f'{browser}: {status}, record {bool(link)}')
            continue
        drawn, detail = link['tile']['properties'], link['detail']
        if not (link['id'] == link['listed']['id'] == detail['id'] == drawn['feature_ref'] and detail['geometry']['type'] == 'Point' and link['listed']['label'] == detail['name']
                and all(abs(a - b) < 1e-6 for a, b in zip(link['listed']['point'], detail['geometry']['coordinates'], strict=True))
                and all(drawn[k] == detail[k] for k in ('osm_type', 'osm_id', 'name'))
                and all(abs(a - b) <= 1 for a, b in zip(link['tile']['at'], link['tile']['expected'], strict=True))):
            wrong.append(f'{browser}: not one source object')
    return wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('run')
    parser.add_argument('--earlier', action='append', default=[])
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    run = ROOT/RUNS/args.run
    report, raw = json.loads((run/'report.json').read_text()), json.loads((run/'playwright.json').read_text())
    found = links(raw)
    wrong = judge(report, found, sha(ROOT/SPEC))
    ledger, state = json.loads((ROOT/LEDGER).read_text()), json.loads((ROOT/STATE).read_text())
    row = next(r for r in ledger['rows'] if r['scenario_id'] == CHECK)
    if row['status'] != 'out_of_date':
        wrong.append(f"its status is {row['status']}")
    if args.write and not wrong:
        folder, artifacts = f'evidence/P11/{CHECK}/{FOLDER}', []
        sources = [(run/'report.json', 'report.json'), (run/'playwright.json', 'playwright.json')]
        earlier = [e.split(':', 1) for e in args.earlier]
        sources += [(ROOT/RUNS/name/file, f'earlier/{name}-{file}') for name, _ in earlier for file in ('report.json', 'playwright.json')]
        for source, name in sources:
            if SECRET.search(readable(source)):
                raise SystemExit(f'{source} holds something secret; nothing is recorded')
            (ROOT/folder/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, ROOT/folder/name)
        dump(ROOT/folder/'tile-poi-detail-link.json', {browser: link for browser, (_, link) in sorted(found.items())})
        for name in [n for _, n in sources] + ['tile-poi-detail-link.json']:
            artifacts.append({'path': f'{folder}/{name}', 'sha256': sha(ROOT/folder/name)})
        begun = datetime.fromisoformat(raw['stats']['startTime'].replace('Z', '+00:00'))
        limits = [*LIMITS, *(f'Earlier run {name} failed: {why.strip()}' for name, why in earlier)]
        manifest = {'schema_version': 1, 'id': CHECK, 'status': 'passed', 'scope': SCOPE, 'command': report['command'], 'started_at_utc': begun.isoformat(),
                    'finished_at_utc': (begun + timedelta(milliseconds=raw['stats']['duration'])).isoformat(), 'inputs_sha256': report['inputs_sha256'],
                    'artifacts': artifacts, 'limitations': limits}
        dump(ROOT/folder/'manifest.json', manifest)
        sys.path.insert(0, str(ROOT/'scripts/implementation'))
        from review_maps_core import Files, audit_manifest
        problems = audit_manifest(Files(ROOT), manifest)
        if problems:
            raise SystemExit(f'{CHECK}: {problems}')
        now, path = datetime.now(timezone.utc).isoformat(), f'{folder}/manifest.json'
        row.update(status='passed', verified_receipt=path, blocked_by=None, next_action=None, decision=f'Passed again on {PAGE}, {now[:10]}. {SCOPE} ' + ' '.join(limits))
        entry = state['scenarios'].get(CHECK) or {}
        state['scenarios'][CHECK] = {'status': 'passed', 'evidence_path': path, 'scope': SCOPE, 'run_id': args.run, 'previous_state': {k: v for k, v in entry.items() if k != 'previous_state'}}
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
