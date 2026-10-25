#!/usr/bin/env python3
"""Reconcile reviewed source continuations; never replay historical acceptance."""
from pathlib import Path
import argparse
import copy
import datetime as dt
import difflib
import json
import os
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from review_maps_core import audit_manifest, supported
from fixture_diagnostics import stage_event
sys.path.insert(0, str(ROOT / 'scripts/testing'))
from audit_prerequisites import ObservedFiles

HISTORY = ('Reviewed P13-W03 graph-adapter source continuation. Original manifest, '
           'executed source bytes and outcomes remain immutable artifacts. Current '
           'scoped graph/native/shared verification supports the reviewed runtime '
           'delta. Historical browser/native commands, fixture architecture and '
           'original-scenario acceptance are not re-executed or expanded.')
NOTE = ('Historical proof closures reconciled against exact prior snapshots and '
        'reviewed diffs, with current graph correction/native/shared evidence. '
        'This is evidence integrity only; live workspace rendering, default '
        'activation and original/source/India/device/operator/distributed/'
        'production/whole-unit acceptance remain open.')


def write(path, value, *, atomic=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    target = path.with_name(path.name + '.pending') if atomic else path
    options = dict(separators=(',', ':')) if path.name == 'manifest.json' else dict(indent=2)
    target.write_text(json.dumps(value, **options) + '\n')
    if atomic:
        os.replace(target, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'review', 'verification']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P13/graph-integrity-recording' / rid
    out.mkdir(parents=True)
    files, reports, inputs, artifacts = ObservedFiles(ROOT), {}, {}, {}
    report = dict(status='running', run_id=rid, command=[sys.executable, *sys.argv],
                  started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  scope=NOTE, production_ready=False, errors=[],
                  canonical_writes_started=False, application_tests_executed=0)
    started = time.monotonic()
    stage = 'preflight'
    changed, originals, published = [], {}, {}

    def event(stage, kind, **fields):
        if stage_event(out, rid, stage, kind, operation='graph_proof_reconciliation', **fields):
            raise ValueError('Diagnostic sink unavailable')

    def rel(path):
        return str(path.resolve().relative_to(ROOT))

    def digest(path):
        return files.sha(rel(path))

    def add_artifact(path, expected=None):
        name, actual = rel(path), digest(path)
        if expected is not None and actual != expected:
            raise ValueError('Artifact drift: ' + name)
        artifacts[name] = actual

    def accept(path):
        name = rel(path)
        if name in reports:
            return reports[name]
        doc = json.loads(path.read_text())
        if doc.get('errors') or not (doc.get('status') == 'passed' or doc.get('passed') is True):
            raise ValueError('Unpassed current report: ' + name)
        reports[name] = doc
        add_artifact(path)
        for n, h in doc['inputs_sha256'].items():
            if files.sha(n) != h or n in inputs and inputs[n] != h:
                raise ValueError('Current report source drift: ' + n)
            inputs[n] = h
        for n, h in doc['artifacts_sha256'].items():
            add_artifact(path.parent / n, h)
        children = dict(doc.get('reports', {}))
        if doc.get('ci_evidence'):
            children['ci'] = doc['ci_evidence']
        for key, child in children.items():
            child = ROOT / child
            expected = doc.get('reports_sha256', {}).get(key)
            if expected is not None:
                add_artifact(child, expected)
            accept(child)
        if path.parent.parent.name == 'release-composition-runs':
            binary = ROOT / '.tools/P13/release-composition' / doc['run_id'] / 'composition.test'
            add_artifact(binary, doc['binary_sha256'])
        return doc

    try:
        event(stage, 'started')
        base, review_path = args.baseline.resolve(), args.review.resolve()
        baseline = json.loads((base / 'baseline.json').read_text())
        review = json.loads(review_path.read_text())
        for snapshot in base.rglob('*'):
            if snapshot.is_file():
                add_artifact(snapshot)
        add_artifact(review_path)
        for n, h in review.get('retained_attempts_sha256', {}).items():
            add_artifact(ROOT / n, h)
        verification = accept(args.verification.resolve())
        if verification['selection'] != dict(native=True, shared=True, automatic_retries=0, browser_executions=0):
            raise ValueError('Wrong graph verification selection')
        if {c['name'] for c in verification['commands'] if c['exit_code'] == 0} != {'focused-race', 'integration-compile', 'vet', 'native', 'shared'}:
            raise ValueError('Incomplete graph verification inventory')
        shared = reports[verification['reports']['shared']]
        if set(shared['reports']) != {'lifecycle', 'ci', 'packaging'}:
            raise ValueError('Incomplete shared verification inventory')
        for n in [rel(Path(__file__)), 'scripts/implementation/review_maps_core.py',
                  'scripts/implementation/fixture_diagnostics.py',
                  'scripts/testing/audit_prerequisites.py', 'AGENTS.md',
                  'docs/testing/AUTOMATION.md']:
            inputs[n] = files.sha(n)
        record_hashes = {n: files.sha(n) for n in ['execution/STATE.json', 'execution/CHECKPOINT.json',
                                                  'docs/implementation-plan/PLAN-TRACKER.json']}
        state = json.loads((ROOT / 'execution/STATE.json').read_text())
        checkpoint = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        prior_state = json.loads((base / 'before/execution/STATE.json.snapshot').read_text())
        prior_cp = json.loads((base / 'before/execution/CHECKPOINT.json.snapshot').read_text())
        prior_tracker = json.loads((base / 'before/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text())
        if state != prior_state or checkpoint != prior_cp or tracker != prior_tracker:
            raise ValueError('Concurrent execution/tracker drift since baseline')
        for snapshot in (base / 'before').rglob('*.snapshot'):
            add_artifact(snapshot)
        for n, h in baseline['protected_sha256'].items():
            if files.sha(n) != h:
                raise ValueError('Protected original/upload/supplement drift: ' + n)
        # Review pins every intended source delta, including documentation and
        # source-only harness changes with explicitly historical execution scope.
        for n, row in review['changed_inputs'].items():
            if not row['reason'] or files.sha(n) != row['after']:
                raise ValueError('Unreviewed current source: ' + n)
            old = base / 'previous' / (n + '.snapshot')
            add_artifact(old, row['before'])
            diff = out / 'diffs' / (n + '.diff')
            diff.parent.mkdir(parents=True, exist_ok=True)
            diff.write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True),
                            (ROOT / n).read_text().splitlines(True), fromfile=n + ' previous', tofile=n + ' current')))
            add_artifact(diff)
            if n.endswith('.go') and inputs.get(n) != row['after']:
                raise ValueError('Runtime delta lacks current verification: ' + n)
            inputs[n] = row['after']
        event(stage, 'completed', exit_code=0, elapsed_seconds=time.monotonic() - started, error_kind='none')
        stage = 'prepare_canonical'
        event(stage, 'started')
        pending, count = [], 0
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row) or not row.get('evidence_path'):
                    continue
                path = ROOT / row['evidence_path']
                expected = baseline['canonical_sha256'][row['evidence_path']]
                if digest(path) != expected:
                    raise ValueError('Concurrent canonical drift: ' + wid)
                manifest = json.loads(path.read_text())
                drift = {n: dict(before=h, after=files.sha(n)) for n, h in manifest['inputs_sha256'].items() if files.sha(n) != h}
                for n, delta in drift.items():
                    reviewed = review['changed_inputs'].get(n, {})
                    if {k: reviewed.get(k) for k in ['before', 'after']} != delta:
                        raise ValueError('Unexpected canonical delta: ' + n)
                extra = {}
                if 'scripts/dev/ci.py' in manifest['inputs_sha256'] or any(n.startswith('internal/releasepool/') or n == 'internal/routing/profile_http_native_integration_test.go' for n in manifest['inputs_sha256']):
                    extra = {n: h for n, h in inputs.items() if n.startswith(('internal/releasegraph/', 'internal/releasepool/')) and n.endswith('.go') and n not in manifest['inputs_sha256']}
                if not drift and not extra and wid != 'P13-W03':
                    if issues := audit_manifest(files, manifest):
                        raise ValueError('Unchanged canonical integrity: ' + str(issues))
                    continue
                backup = base / 'proofs' / row['evidence_path']
                add_artifact(backup, expected)
                receipt = out / (wid + '-continuation.json')
                write(receipt, dict(scope=HISTORY, previous_manifest=rel(backup),
                      previous_sha256=expected, changed_inputs=drift,
                      added_dependency_closure=extra, review=rel(review_path),
                      current_scoped_reports=list(reports), historical_commands_reexecuted=False))
                add_artifact(receipt)
                updated = copy.deepcopy(manifest)
                updated['inputs_sha256'].update({n: v['after'] for n, v in drift.items()})
                updated['inputs_sha256'].update(extra)
                updated['limitations'].append(HISTORY)
                updated['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
                # Historical output references keep their original bytes/digests.
                # Refuse changed artifacts; do not substitute current source bytes.
                updated['artifacts'].extend([dict(path=rel(backup), sha256=expected),
                                            dict(path=rel(receipt), sha256=digest(receipt))])
                pending.append((group, wid, row, path, updated))
                count += len(drift)
                if len(pending) % 25 == 0:
                    event(stage, 'progress', prepared_proofs=len(pending), elapsed_seconds=time.monotonic() - started)
        owner = next(m for _, wid, _, _, m in pending if wid == 'P13-W03')
        owner['scope'] += ' ' + NOTE
        owner['command'] = report['command']
        owner['inputs_sha256'].update(inputs)
        # Bind reviewed documentation/harness sources without relabelling their
        # historical execution as an exact-current product test.
        owner['inputs_sha256'].update({n: r['after'] for n, r in review['changed_inputs'].items()})
        owner['artifacts'] = [dict(path=n, sha256=h) for n, h in sorted({**{r['path']: r['sha256'] for r in owner['artifacts']}, **artifacts}.items())]
        for _, wid, _, _, manifest in pending:
            if issues := audit_manifest(files, manifest):
                raise ValueError(wid + ': ' + str(issues))
        report.update(prepared_proofs=len(pending), reconciled_input_references=count,
                      reports_sha256={n: digest(ROOT / n) for n in reports}, inputs_sha256=inputs)
        for n, h in inputs.items():
            if files.sha(n) != h:
                raise ValueError('Final verification source drift: ' + n)
        for n, h in baseline['canonical_sha256'].items():
            if files.sha(n) != h:
                raise ValueError('Final canonical drift: ' + n)
        for n, h in record_hashes.items():
            if files.sha(n) != h:
                raise ValueError('Final execution/tracker drift: ' + n)
        if issues := files.stable_errors():
            raise ValueError('Final declared closure drift: ' + str(issues))
        event(stage, 'completed', exit_code=0, prepared_proofs=len(pending),
              elapsed_seconds=time.monotonic() - started, error_kind='none')
        report['preserved'] = dict(originals_uploads_supplement=True, scenario_statuses=True,
                                   work_statuses=True, active_release_and_resources=True,
                                   original_manifests_and_executed_sources=True)
        if args.apply:
            stage = 'publish_canonical'
            event(stage, 'started', prepared_proofs=len(pending))
            report['canonical_writes_started'] = True
            for group, wid, row, path, manifest in pending:
                originals[path] = path.read_bytes()
                write(path, manifest, atomic=True)
                changed.append(path)
                published[path] = path.read_bytes()
                if group == 'work_packages' or 'input_sha256' in row:
                    row['input_sha256'] = manifest['inputs_sha256']
            ref = dict(status='verified', scope=NOTE, receipt=rel(out / 'report.json'),
                       verification=rel(args.verification), reconciled_input_references=count,
                       canonical_proofs=len(pending), browser_executions=0)
            state['release_graph_integrity'] = checkpoint['release_graph_integrity'] = ref
            state['work_packages']['P13-W03']['release_graph_integrity'] = ref
            next(w for w in tracker['work_packages'] if w['id'] == 'P13-W03')['release_graph_integrity'] = ref
            checkpoint['next_safe_action'] = ('Continue P13-W03 live graph/tile/search rendering through the opt-in workspace using exact prerequisites. '
                'Historical source closures are reconciled; prior planning-guard timeout remains separate and unverified. '
                'Default activation, postal/private/identity, source/India/distributed/operator/device/production and whole-unit gates remain open; further source/corpus/language stays deferred.')
            for n, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', checkpoint),
                             ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
                path = ROOT / n
                originals[path] = path.read_bytes()
                write(path, value, atomic=True)
                changed.append(path)
                published[path] = path.read_bytes()
            event(stage, 'completed', exit_code=0, elapsed_seconds=time.monotonic() - started, error_kind='none')
        report['status'] = 'passed' if args.apply else 'prepared_without_canonical_writes'
    except Exception as exc:
        report['status'] = 'failed'
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        if changed:
            for path in reversed(changed):
                if path.read_bytes() == published[path]:
                    path.write_bytes(originals[path])
                else:
                    report['errors'].append('Rollback refused concurrent change: ' + rel(path))
            report['rollback'] = 'Restored pre-write bytes only where this attempt still owned the published version'
        stage_event(out, rid, stage, 'completed', operation='graph_proof_reconciliation',
                    exit_code=1, elapsed_seconds=time.monotonic() - started, error_kind='integrity_refused')
    report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  elapsed_seconds=round(time.monotonic() - started, 3),
                  artifacts_sha256={str(p.relative_to(out)): digest(p) for p in out.rglob('*') if p.is_file()})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=rel(out / 'report.json'),
                         prepared_proofs=report.get('prepared_proofs'), errors=report['errors'],
                         elapsed_seconds=report['elapsed_seconds']), indent=2))
    return report['status'] == 'failed'


if __name__ == '__main__':
    raise SystemExit(main())
