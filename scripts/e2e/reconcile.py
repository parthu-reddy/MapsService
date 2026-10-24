#!/usr/bin/env python3
"""Reconcile unchanged passing cells and explicit selective reruns, never a fresh full run.

The only permitted historical test-source difference is the new-hole fixture
and its test body. All application, runner, browser and other test inputs must
match. Recovered historical source must match its original recorded SHA-256.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
HOLE = 'P02-T004 draw a targeted new hole, undo redo and reload exact component identities'
PROJECTS = {'chromium-desktop', 'firefox-desktop', 'webkit-desktop',
            'chromium-android-emulated', 'webkit-ios-emulated'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cells(suites):
    for suite in suites:
        for spec in suite.get('specs', []):
            for test in spec['tests']:
                yield spec['title'], test
        yield from cells(suite.get('suites', []))


def bodies(text):
    matches = list(re.finditer(r"^test\('([^']+)'", text, re.M))
    if not matches:
        raise ValueError('Missing explicit top-level test bodies')
    return text[:matches[0].start()], {
        match.group(1): text[match.start():matches[i + 1].start() if i + 1 < len(matches) else len(text)]
        for i, match in enumerate(matches)
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline', type=Path, required=True)
    ap.add_argument('--recovered-sources', type=Path, required=True)
    ap.add_argument('reruns', type=Path, nargs='+')
    args = ap.parse_args()
    baseline_path = args.baseline.resolve()
    baseline_path.relative_to(ROOT / 'evidence/P02/e2e')
    baseline = json.loads(baseline_path.read_text())
    olddir = args.recovered_sources.resolve()
    olddir.relative_to(ROOT / 'evidence/P02/e2e-source-snapshots')
    allowed = {'tests/e2e/specs/fixtures.ts', 'tests/e2e/specs/editor.spec.ts'}
    for rel in allowed:
        if sha(olddir / Path(rel).name) != baseline['inputs_sha256'][rel]:
            raise ValueError('Historical source does not match the original run hash')
    oldfixture = (olddir / 'fixtures.ts').read_text()
    newfixture = (ROOT / 'tests/e2e/specs/fixtures.ts').read_text()
    pattern = r'^export const newHole=.*\n'
    if (len(re.findall(pattern, oldfixture, re.M)) != 1
            or re.sub(pattern, '<new-hole-fixture>\n', oldfixture, flags=re.M)
            != re.sub(pattern, '<new-hole-fixture>\n', newfixture, flags=re.M)):
        raise ValueError('A shared helper changed; rerun its affected cells instead')
    oldprefix, oldbodies = bodies((olddir / 'editor.spec.ts').read_text())
    newprefix, newbodies = bodies((ROOT / 'tests/e2e/specs/editor.spec.ts').read_text())
    if oldprefix != newprefix or oldbodies.keys() != newbodies.keys():
        raise ValueError('Test imports/inventory changed')
    if any(oldbodies[t] != newbodies[t] for t in oldbodies if t != HOLE):
        raise ValueError('A different test changed; selective hole reconciliation is invalid')
    if 'newHole' in re.sub(pattern, '', oldfixture, flags=re.M):
        raise ValueError('Changed fixture has additional shared consumers')
    if any('newHole' in body for title, body in oldbodies.items() if title != HOLE):
        raise ValueError('Another test uses the changed fixture')

    selected, source_artifacts, inputs, sources = {}, {}, {}, []

    def inspect(path, historical=False):
        path = path.resolve()
        path.relative_to(ROOT / 'evidence/P02/e2e')
        data = json.loads(path.read_text())
        if historical:
            if data['selection']['kind'] != 'full_current_inventory' or data['stats']['unexpected'] != 1 or data['stats']['flaky']:
                raise ValueError('Baseline must retain its one original hole failure')
        elif data['errors'] or data['outcome'] != 'passed_selected_browser_e2e':
            raise ValueError('Selective rerun must pass its actual selected scope')
        for rel, digest in data['inputs_sha256'].items():
            source = olddir / Path(rel).name if historical and rel in allowed else ROOT / rel
            if sha(source) != digest:
                raise ValueError('Changed execution input: ' + rel)
            inputs[rel] = sha(ROOT / rel)
        inputs[str(path.relative_to(ROOT))] = sha(path)
        source_artifacts[str(path.relative_to(ROOT))] = sha(path)
        for rel, digest in data['artifacts_sha256'].items():
            artifact = path.parent / rel
            if sha(artifact) != digest:
                raise ValueError('Changed original raw artifact: ' + rel)
            source_artifacts[str(artifact.relative_to(ROOT))] = digest
        raw = json.loads((path.parent / 'playwright.json').read_text())
        rawcells = list(cells(raw['suites']))
        for title, test in rawcells:
            key = (title, test['projectName'])
            results = test['results']
            if len(results) != 1 or results[0]['retry']:
                continue
            result = results[0]
            if result['status'] == 'passed' and not result['errors']:
                if historical and title == HOLE:
                    continue
            elif (result['status'] == 'skipped' and 'native drag and midpoint' in title
                  and test['projectName'].endswith('-emulated')
                  and any('Pointer drag cell' in a.get('description', '')
                          for a in test.get('annotations', []) + result.get('annotations', []))):
                pass
            else:
                if historical and result['status'] == 'failed' and title != HOLE:
                    raise ValueError('Historical failure outside the changed hole case')
                continue
            selected[key] = {'title': title, 'test': test, 'source_report': str(path.relative_to(ROOT)),
                             'historical_unchanged_case': historical}
        sources.append({'path': str(path.relative_to(ROOT)), 'sha256': sha(path),
                        'outcome': data['outcome'], 'stats': data['stats'],
                        'kind': 'original_partial_full_attempt' if historical else 'selective_rerun'})
        return data, rawcells

    _, expected = inspect(baseline_path, True)
    latest = None
    for path in args.reruns:
        latest, _ = inspect(path)
    expected_keys = {(title, test['projectName']) for title, test in expected}
    if set(selected) != expected_keys or {p for _, p in selected} != PROJECTS:
        raise ValueError('Missing current/unchanged cells: ' + str(sorted(expected_keys - set(selected))))
    passed = sum(row['test']['results'][0]['status'] == 'passed' for row in selected.values())
    skipped = len(selected) - passed
    if passed != 58 or skipped != 2 or any(selected[(HOLE, project)]['historical_unchanged_case'] for project in PROJECTS):
        raise ValueError('Unexpected complete cell inventory or unrefreshed changed test')
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ') + '-combined'
    out = ROOT / 'evidence/P02/e2e' / rid
    out.mkdir(parents=True)
    for p in olddir.iterdir():
        if p.is_file():
            inputs[str(p.relative_to(ROOT))] = sha(p)
    inputs[str(Path(__file__).relative_to(ROOT))] = sha(Path(__file__))
    def thin(test):
        # The original raw reports retain inline screenshots/text. This derived
        # index references them rather than duplicating megabytes of media.
        return {**test, 'results': [{**result, 'attachments': [
            {k: v for k, v in attachment.items() if k != 'body'}
            for attachment in result.get('attachments', [])]} for result in test['results']]}

    matrix = {'evidence_kind': 'combined_after_selective_reruns_not_fresh_full',
              'stats': {'expected': passed, 'skipped': skipped, 'unexpected': 0, 'flaky': 0},
              'suites': [{'title': 'Combined current/unchanged browser cells', 'specs': [
                  {'title': row['title'], 'tests': [thin(row['test'])]} for row in selected.values()]}]}
    (out / 'case-matrix.json').write_text(json.dumps(matrix, indent=2) + '\n')
    (out / 'source-context.json').write_text(json.dumps({'sources': sources, 'cells': [
        {k: v for k, v in row.items() if k != 'test'} | {'project': key[1]}
        for key, row in selected.items()],
        'verified_change_boundary': 'Only the newHole constant and its single test body changed; all other inputs and test bodies match original recorded hashes.'}, indent=2) + '\n')
    report = {'run_id': rid, 'started_at_utc': baseline['started_at_utc'],
              'finished_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'outcome': 'passed_combined_current_browser_cells', 'errors': [],
              'selection': {'kind': 'combined_evidence_after_selective_reruns'},
              'scope': '58 current/unchanged passing cells and two explicitly inapplicable emulated pointer cells. Original full attempts remain failed/partial; this is not a fresh full-suite pass.',
              'command': ['python3', str(Path(__file__).relative_to(ROOT)), *[str(a) for a in __import__('sys').argv[1:]]],
              'case_matrix_path': 'case-matrix.json', 'stats': matrix['stats'],
              'inputs_sha256': inputs, 'source_artifacts': [{'path': n, 'sha256': v} for n, v in source_artifacts.items()],
              'editor_build': latest['editor_build'], 'cartographic_preparation': latest['cartographic_preparation'],
              'production_ready': False,
              'artifacts_sha256': {p.name: sha(p) for p in out.iterdir() if p.is_file()}}
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'evidence': str(out.relative_to(ROOT)), 'outcome': report['outcome'],
                      'stats': matrix['stats'], 'fresh_full_suite': False}, indent=2))


if __name__ == '__main__':
    main()
