#!/usr/bin/env python3
"""Record bounded map/editor acceptance from verified browser cells.

Physical touch remains open, so this never accepts W03, T007 or the final lock.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from phase0_contracts import evidence_errors

PROJECTS = {'chromium-desktop', 'firefox-desktop', 'webkit-desktop',
            'chromium-android-emulated', 'webkit-ios-emulated'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tests(suites):
    for suite in suites:
        for spec in suite.get('specs', []):
            for test in spec['tests']:
                yield spec['title'], test
        yield from tests(suite.get('suites', []))


def verify_report(path):
    proof = json.loads(path.read_text())
    if proof.get('errors'):
        raise ValueError('Failed supporting report: ' + str(path))
    for name, digest in proof.get('inputs_sha256', {}).items():
        if sha(ROOT / name) != digest:
            raise ValueError('Changed input: ' + name)
    for name, digest in proof.get('artifacts_sha256', {}).items():
        if sha(path.parent / name) != digest:
            raise ValueError('Changed raw artifact: ' + name)
    for row in proof.get('source_artifacts', []):
        if sha(ROOT / row['path']) != row['sha256']:
            raise ValueError('Changed original source artifact: ' + row['path'])
    return proof


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('report', type=Path)
    args = ap.parse_args()
    path = args.report.resolve()
    path.relative_to(ROOT / 'evidence/P02/e2e')
    proof = verify_report(path)
    combined = proof['outcome'] == 'passed_combined_current_browser_cells'
    if not ((proof['outcome'] == 'passed_selected_browser_e2e'
             and proof['selection']['kind'] == 'full_current_inventory')
            or (combined and proof['selection']['kind'] == 'combined_evidence_after_selective_reruns')):
        raise ValueError('A complete, verified cell matrix is required; selective runs alone are incomplete')
    raw = json.loads((path.parent / proof.get('case_matrix_path', 'playwright.json')).read_text())
    rows = list(tests(raw['suites']))
    if {t['projectName'] for _, t in rows} != PROJECTS:
        raise ValueError('Incomplete browser/project matrix')
    passed, skipped = 0, 0
    for title, test in rows:
        results = test['results']
        if len(results) != 1 or results[0]['retry'] != 0:
            raise ValueError('A missing/retried cell cannot provide this acceptance')
        result = results[0]
        if result['status'] == 'skipped':
            if ('native drag and midpoint editing' not in title
                    or not test['projectName'].endswith('-emulated')):
                raise ValueError('An essential cell was skipped')
            skipped += 1
        elif result['status'] == 'passed' and not result['errors']:
            passed += 1
            if not any(a['name'] == 'browser-diagnostics' for a in result['attachments']):
                raise ValueError('Missing actual browser diagnostics')
        else:
            raise ValueError('Failed/incomplete browser cell: ' + title)
    if skipped != 2 or passed != raw['stats']['expected'] or raw['stats']['unexpected'] or raw['stats']['flaky']:
        raise ValueError('Unexpected full-matrix outcome')
    for project in PROJECTS:
        titles = [title for title, t in rows if t['projectName'] == project]
        for required in ['P02-T004', 'P02-T005', 'P02-T006', 'P02-T002/T003', 'actual Bengaluru']:
            if not any(required in title for title in titles):
                raise ValueError('Missing required feature/project cell: ' + required)

    inputs = {**proof['inputs_sha256'], str(path.relative_to(ROOT)): sha(path),
              str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))}
    supporting = [ROOT / proof['editor_build']['path'],
                  ROOT / proof['cartographic_preparation']['path'],
                  ROOT / proof['cartographic_preparation']['actual_preparation_report']]
    for report in supporting:
        data = verify_report(report)
        inputs.update(data['inputs_sha256'])
        inputs[str(report.relative_to(ROOT))] = sha(report)

    statepath = ROOT / 'execution/STATE.json'
    trackerpath = ROOT / 'docs/implementation-plan/PLAN-TRACKER.json'
    state, tracker = json.loads(statepath.read_text()), json.loads(trackerpath.read_text())
    work = {w['id']: w for w in tracker['work_packages']}
    for dep in work['P02-W02']['dependencies']:
        if work[dep]['status'] != 'locally_verified':
            raise ValueError('Incomplete predecessor: ' + dep)
    target = ROOT / work['P02-W02']['evidence_target']
    if target.exists():
        raise ValueError('Preserve/version existing work acceptance explicitly')
    scope = ('Local engineering feasibility: hash-checked tiny Planetiler/Martin '
             'archives, local fonts/asset network, exact composite area identities, '
             'geometry/history and style lifecycle in five isolated browser projects. '
             f'{passed} passing cells; two desktop-pointer-only cells in emulation are '
             'explicitly not applicable. Physical devices remain open. '
             + ('Combined original unchanged cases and selective regressions; not a fresh full-suite run.'
                if combined else 'One fresh full-current-inventory run.'))
    artifacts = {str(p.relative_to(ROOT)): sha(p) for p in path.parent.rglob('*') if p.is_file()}
    artifacts.update({row['path']: row['sha256'] for row in proof.get('source_artifacts', [])})
    manifest = {
        'schema_version': 1, 'id': 'P02-W02', 'status': 'passed', 'scope': scope,
        'command': proof.get('command', ['python3', 'scripts/e2e/run.py']),
        'started_at_utc': proof['started_at_utc'], 'finished_at_utc': proof['finished_at_utc'],
        'inputs_sha256': inputs,
        'artifacts': [{'path': name, 'sha256': digest} for name, digest in artifacts.items()],
        'limitations': [
            'One self-authored cartographic fixture and one tiny actual Bengaluru sample; no full India streets, source admission or national capacity.',
            'Chromium/Firefox/WebKit are pinned automation engines; Android/iPhone cells are emulation, not physical devices or every released browser.',
            'Rendering/network assertions and limited visual sample review do not certify all Indic text, map styles or product accessibility.',
            'W03/T007 physical-touch acceptance, final W07, product persistence/RBAC and production deployment remain open.',
        ],
    }
    if errors := evidence_errors(ROOT, manifest, inputs):
        raise ValueError(str(errors))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + '\n')
    work['P02-W02'].update(status='locally_verified', execution_note=scope)
    state['work_packages']['P02-W02'].update(
        status='locally_verified', evidence_path=str(target.relative_to(ROOT)),
        input_sha256=inputs, evidence=[str(target.relative_to(ROOT)), str(path.relative_to(ROOT))],
        implementation_completed_at_utc=proof['finished_at_utc'], note=scope)
    for case in ['P02-T002', 'P02-T003', 'P02-T004', 'P02-T005', 'P02-T006']:
        dest = ROOT / 'evidence/P02/scenarios' / case / 'manifest.json'
        if dest.exists():
            history = dest.parent / 'history'
            history.mkdir(exist_ok=True)
            (history / (sha(dest) + '.json')).write_bytes(dest.read_bytes())
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps({**manifest, 'id': case}, indent=2) + '\n')
        state['scenarios'][case] = {'status': 'passed', 'scope': 'engineering_browser_e2e',
                                   'evidence_path': str(dest.relative_to(ROOT)), 'run_id': proof['run_id']}
    state['technology_browser_e2e'] = {'report': str(path.relative_to(ROOT)),
                                      'passed': passed, 'not_applicable': skipped,
                                      'evidence_kind': proof['selection']['kind'],
                                      'physical_device_acceptance': False}
    trackerpath.write_text(json.dumps(tracker, indent=2, ensure_ascii=False) + '\n')
    statepath.write_text(json.dumps(state, indent=2) + '\n')
    print('P02-W02 and T002–T006 locally verified; W03/T007 physical touch remains open')


if __name__ == '__main__':
    main()
