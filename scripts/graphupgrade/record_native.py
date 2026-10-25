#!/usr/bin/env python3
"""Record native graph-upgrade integration with exact historical continuations."""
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
sys.path.insert(0, str(ROOT / 'scripts/testing'))
from audit_prerequisites import ObservedFiles
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from review_maps_core import audit_manifest, supported
from fixture_diagnostics import stage_event

SCOPE = ('Verified bounded native graph-upgrade integration: two actual tiny engine-built graphs '
         'feed immutable native catalogue/profile descriptor bindings to the existing durable queue. '
         'Compatible split review, realigned-interior refusal/quarantine, exact source catalogue and '
         'related-authority checks before effects/replay, private-draft metadata correction, immutable '
         'native saved-path/section/metadata history and actual database/process restart after physical '
         'source-engine retirement pass. Existing sixteen queue inventories and current CI/lifecycle/'
         'packaging pass. Other component/coverage/source admission remains synthetic. General graph '
         'enumeration, old-engine replay, product/authenticated review, distributed workers/catalogue '
         'verifier/retention, full original/source/India/operator/device/production and whole-unit '
         'acceptance remain open.')
HISTORY = ('Native graph-upgrade binding/replay-guard source continuation with exact old source and '
           'manifest bytes. Current two-engine native/restart and shared CI/lifecycle/packaging verify '
           'the bounded delta. Historical commands/results, fixture architecture and original-scenario '
           'acceptance are not re-executed, expanded or relabelled exact-current runtime reuse.')


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    tmp.write_text(json.dumps(value, separators=(',', ':') if path.name == 'manifest.json' else None,
                              indent=None if path.name == 'manifest.json' else 2) + '\n')
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'native', 'regressions']:
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    base = args.baseline.resolve()
    baseline = json.loads((base / 'report.json').read_text())
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P13/native-upgrade-recording' / stamp
    out.mkdir(parents=True)
    clock = time.monotonic()
    files = ObservedFiles(ROOT)
    inputs, artifacts, reports, originals, published = {}, {}, {}, {}, {}
    report = dict(status='failed', errors=[], production_ready=False, scope=SCOPE,
                  command=[sys.executable, *sys.argv], started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())

    def rel(p):
        return str(p.resolve().relative_to(ROOT))

    def artifact(p, expected=None):
        name = rel(p)
        actual = files.sha(name)
        if expected is not None and expected != actual:
            raise ValueError('artifact drift ' + name)
        artifacts[name] = actual

    def accept(p):
        name = rel(p)
        if name in reports:
            return reports[name]
        doc = json.loads(p.read_text())
        if doc.get('errors') or not (doc.get('status') == 'passed' or doc.get('passed') is True or str(doc.get('outcome', '')).startswith('passed_')):
            raise ValueError('unpassed report ' + name)
        reports[name] = doc
        artifact(p)
        for n, h in doc['inputs_sha256'].items():
            if files.sha(n) != h or n in inputs and inputs[n] != h:
                raise ValueError('current report input drift ' + n)
            inputs[n] = h
        for n, h in doc['artifacts_sha256'].items():
            artifact(p.parent / n, h)
        if doc.get('browser_report'):
            accept(ROOT / doc['browser_report'])
        if doc.get('binary_sha256') and isinstance(doc['binary_sha256'], dict) and p.parent.parent.name == 'road-runs':
            for n, h in doc['binary_sha256'].items():
                artifact(ROOT / '.tools/P10/roads' / doc['run_id'] / n, h)
        for child in doc.get('reports', {}).values():
            accept(ROOT / child)
        if doc.get('ci_evidence'):
            accept(ROOT / doc['ci_evidence'])
        return doc

    try:
        stage_event(out, stamp, 'preflight', 'started', operation='native_upgrade_recording')
        native = accept(args.native.resolve())
        if len(native.get('integration_cases_passed', [])) != 17 or not native.get('native_graphs') or not native.get('native_restart_and_source_retirement_passed'):
            raise ValueError('incomplete actual native graph/restart/retirement inventory')
        for n, h in native['native_files_sha256'].items():
            artifact(ROOT / n, h)
        for n, h in native['binary_sha256'].items():
            artifact(ROOT / native['runtime_directory'] / n, h)
        artifact(ROOT / 'evidence/P13/native-upgrade-verification/20261025T063641.546048Z/report.json')
        shared = accept(args.regressions.resolve())
        if set(shared['reports']) != {'ci', 'lifecycle', 'packaging'}:
            raise ValueError('incomplete required shared gates')
        state = json.loads((ROOT / 'execution/STATE.json').read_text())
        cp = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        for name, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
            if value != json.loads((base / 'inputs' / name).read_text()):
                raise ValueError('concurrent tracking drift ' + name)
        for name, expected in baseline['preserved_uploads_supplement'].items():
            if files.sha(name) != expected:
                raise ValueError('original/upload/supplement changed ' + name)
        for name, expected in baseline['inputs_sha256'].items():
            if name.startswith(('internal/', 'cmd/', 'apps/web/src/')) and not name.endswith('_test.go') and files.sha(name) != expected and name != 'internal/graphupgrade/store.go':
                raise ValueError('unrelated application runtime changed ' + name)
        for name in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']:
            if files.sha(name) != baseline['inputs_sha256'][name]:
                raise ValueError('original source changed ' + name)
        for p in Path(__file__).parent.glob('*.py'):
            inputs[rel(p)] = files.sha(rel(p))
        for name in ['scripts/implementation/review_maps_core.py', 'scripts/testing/audit_prerequisites.py']:
            inputs[name] = files.sha(name)
        reviewed = {}
        for n, before in baseline['inputs_sha256'].items():
            if files.sha(n) == before:
                continue
            old = base / 'inputs' / (n + '.snapshot' if n.endswith('.go') else n)
            artifact(old, before)
            after = files.sha(n)
            diff = out / 'diffs' / (n + '.diff')
            diff.parent.mkdir(parents=True, exist_ok=True)
            diff.write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True), (ROOT / n).read_text().splitlines(True), fromfile=n + ' previous', tofile=n + ' current')))
            artifact(diff)
            reviewed[n] = dict(before=before, after=after, previous=rel(old), reason=HISTORY)
        inputs.update({n: row['after'] for n, row in reviewed.items()})
        for p in base.rglob('*'):
            if p.is_file():
                artifact(p)
        for failed in (ROOT / 'evidence/P13/rebinding-native').glob('*/report.json'):
            doc = json.loads(failed.read_text())
            if doc.get('outcome') == 'failed' and doc.get('run_id', '') >= '20261025T063351':
                artifact(failed)
                for n, h in doc['artifacts_sha256'].items():
                    artifact(failed.parent / n, h)
        pending = []
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row):
                    continue
                p = ROOT / row['evidence_path']
                if files.sha(row['evidence_path']) != baseline['proofs_sha256'][row['evidence_path']]:
                    raise ValueError('concurrent canonical drift ' + wid)
                m = json.loads(p.read_text())
                delta = {n: dict(before=h, after=files.sha(n)) for n, h in m['inputs_sha256'].items() if files.sha(n) != h}
                for n, d in delta.items():
                    if n not in reviewed or any(reviewed[n][k] != d[k] for k in ['before', 'after']):
                        raise ValueError('unreviewed canonical delta ' + n)
                extra = {}
                if 'internal/graphupgrade/store.go' in m['inputs_sha256']:
                    names = ['internal/graphupgrade/native.go', 'internal/roadnative/bridge.go']
                    if any(n.startswith('internal/graphupgrade/') and n.endswith('_test.go') for n in m['inputs_sha256']):
                        names += ['internal/graphupgrade/native_test.go', 'internal/graphupgrade/engine_native_integration_test.go']
                    extra = {n:files.sha(n) for n in names if n not in m['inputs_sha256']}
                if not delta and not extra and wid != 'P13-W04':
                    continue
                old = base / 'proofs' / row['evidence_path']
                artifact(old, files.sha(row['evidence_path']))
                continuation = out / (wid + '.json')
                write(continuation, dict(scope=HISTORY, changes=delta, added_dependency_closure=extra, source_review=reviewed, previous_manifest=rel(old), historical_commands_reexecuted=False, current_reports=list(reports)))
                artifact(continuation)
                updated = copy.deepcopy(m)
                updated['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
                updated['inputs_sha256'].update({n: d['after'] for n, d in delta.items()})
                updated['inputs_sha256'].update(extra)
                updated['artifacts'].extend([dict(path=rel(old), sha256=files.sha(rel(old))), dict(path=rel(continuation), sha256=files.sha(rel(continuation)))])
                updated['limitations'].append(HISTORY)
                if wid == 'P13-W04':
                    updated['scope'] += ' ' + SCOPE
                    updated['command'] = report['command']
                    updated['inputs_sha256'].update(inputs)
                    updated['artifacts'] = [dict(path=n, sha256=h) for n, h in sorted({**{r['path']: r['sha256'] for r in updated['artifacts']}, **artifacts}.items())]
                pending.append((group, wid, row, p, updated))
        for number, (_, wid, _, _, m) in enumerate(pending, 1):
            if issues := audit_manifest(files, m):
                raise ValueError(wid + ': ' + str(issues))
            if number % 25 == 0:
                stage_event(out, stamp, 'canonical_closures', 'progress', operation='native_upgrade_recording', proofs_checked=number, elapsed_seconds=time.monotonic()-clock)
        if issues := files.stable_errors():
            raise ValueError('unstable preflight ' + str(issues))
        stage_event(out, stamp, 'preflight', 'completed', operation='native_upgrade_recording', elapsed_seconds=time.monotonic()-clock, error_kind='none')
        ref = dict(status='verified', scope=SCOPE, receipt=rel(out / 'report.json'), native=rel(args.native), regressions=rel(args.regressions), browser_executions=0)
        if args.apply:
            for _, _, row, p, m in pending:
                originals[p] = p.read_bytes()
                write(p, m)
                published[p] = p.read_bytes()
                if 'input_sha256' in row:
                    row['input_sha256'] = m['inputs_sha256']
            now = dt.datetime.now(dt.timezone.utc).isoformat()
            state['updated_at_utc'] = cp['updated_at_utc'] = now
            next(w for w in tracker['work_packages'] if w['id'] == 'P13-W04')['last_validated_at_utc'] = now
            state['native_graph_upgrade'] = cp['native_graph_upgrade'] = ref
            state['work_packages']['P13-W04']['native_graph_upgrade'] = ref
            next(w for w in tracker['work_packages'] if w['id'] == 'P13-W04')['native_graph_upgrade'] = ref
            state['active_unit_id'] = 'OG07'
            state['current_work_package_id'] = cp['current_task_id'] = 'P13-W04'
            state['work_packages']['P13-W04']['maps_implementation']['scope'] += ' ' + SCOPE
            state['work_packages']['P13-W04']['maps_implementation']['verified_at_utc'] = now
            cp['next_safe_action'] = ('Continue maps product startup/public release activation after exact prerequisite review. Native two-graph catalogue/review/history integration is verified in bounded owned fixtures. General graph enumeration, catalogue worker/verifier, distributed recovery, source/India/identity/device/operator/production/full original/whole-unit gates remain open; further source/corpus/language stays deferred.')
            for n, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
                p = ROOT / n
                originals[p] = p.read_bytes()
                write(p, value)
                published[p] = p.read_bytes()
        report.update(status='passed' if args.apply else 'prepared_without_writes', continued_proofs=len(pending), reports=list(reports), inputs_sha256=inputs,
                      preserved=dict(unrelated_application_runtime=True, original_sources_uploads_supplement=True, historical_manifests_sources=True, scenario_statuses=True, active_resources_release=True))
    except (Exception, KeyboardInterrupt) as exc:
        if isinstance(exc, KeyboardInterrupt) and not published:
            report['status'] = 'cancelled_before_publication'
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        for p in reversed(list(published)):
            if p.read_bytes() == published[p]:
                p.write_bytes(originals[p])
        stage_event(out, stamp, 'recording', 'completed', operation='native_upgrade_recording', elapsed_seconds=time.monotonic()-clock, error_kind='integrity_refused')
    report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-clock, 3), artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=rel(out / 'report.json'), continued_proofs=report.get('continued_proofs'), errors=report['errors'], elapsed_seconds=report['elapsed_seconds']), indent=2))
    return bool(report['errors'])

if __name__ == '__main__':
    raise SystemExit(main())
