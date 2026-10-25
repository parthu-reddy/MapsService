#!/usr/bin/env python3
"""Record configured startup with exact historical continuations."""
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

SCOPE = ('Verified configured public startup: a separately compiled maps-release process reads the '
         'durable synthetic admitted active set, verifies local descriptors and actual native graph/'
         'profile/coverage, Martin/assets and Nominatim/search, then serves the ordinary browser build '
         'through runtime discovery. Missing publication and descriptor mismatch refuse without a '
         'listener; real process restart preserves publication. Four Chromium/Firefox root/subpath '
         'journeys retain actual map/search/directions controls, pixels, current revocation and '
         'credential checks. Selected foundation and synthetic helper regressions and current CI/'
         'lifecycle/packaging pass. Production mode/source admission, postal/private/identity, India/'
         'distributed/operator/device/full original/whole-unit acceptance remain open.')
HISTORY = ('Configured startup/runtime-discovery source continuation with exact previous source and '
           'manifest bytes. Current normal-process native/browser and affected regression reports '
           'verify the delta. Historical commands/results, fixture architecture and original scenario '
           'acceptance are not re-executed, expanded or relabelled exact-current runtime reuse.')



def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    tmp.write_text(json.dumps(value, separators=(',', ':') if path.name == 'manifest.json' else None,
                              indent=None if path.name == 'manifest.json' else 2) + '\n')
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'root', 'subpath', 'verification']:
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    base = args.baseline.resolve()
    baseline = json.loads((base / 'report.json').read_text())
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P13/startup-recording' / stamp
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
        stage_event(out, stamp, 'preflight', 'started', operation='public_startup_recording')
        root, subpath = accept(args.root.resolve()), accept(args.subpath.resolve())
        for doc, hosting in [(root, '/'), (subpath, '/maps-service/')]:
            selection = doc['selection']
            if not selection.get('startup') or selection.get('base') != hosting or selection.get('projects') != ['chromium-desktop','firefox-desktop'] or selection.get('automatic_retries') != 0:
                raise ValueError('wrong startup/browser/path selection')
            if doc['stats']['expected'] != 2 or any(doc['stats'].get(k) for k in ['unexpected','skipped','flaky']):
                raise ValueError('incomplete startup browser inventory')
            if doc['cases_passed'] != ['TestNativeReleaseComposition'] or doc['raw_ingress_credential_check']['public_credentials'] != 0:
                raise ValueError('incomplete startup native/credential inventory')
            runtime = ROOT / '.tools/P13/release-composition' / doc['run_id']
            artifact(runtime / 'composition.test', doc['binary_sha256'])
            artifact(runtime / 'maps-release', doc['product_binary_sha256'])
            for name, digest in doc['workspace_build_sha256'].items():
                artifact(runtime / 'assets' / name, digest)
            output = (ROOT / 'evidence/P13/release-composition-runs' / doc['run_id'] / 'native-composition.stdout').read_text()
            for marker in ['startup refusal: missing durable active publication','startup refusal: mismatched local descriptor','normal product process restart and refusal inventory passed']:
                if marker not in output: raise ValueError('missing process inventory ' + marker)
        verification = accept(args.verification.resolve())
        if set(verification['reports']) != {'synthetic','foundation','shared'}:
            raise ValueError('incomplete affected/shared gates')
        control_path = ROOT / 'evidence/P13/startup-control-verification/20261025T082902.045785Z/report.json'
        control = json.loads(control_path.read_text())
        if control['status'] != 'passed' or not all(control['checks'].values()):
            raise ValueError('wrong-path publication control failed')
        artifact(control_path)
        for name, digest in control['artifacts_sha256'].items():
            artifact(control_path.parent / name, digest)
        artifact(ROOT / control['refused_report'], control['refused_report_sha256'])
        state = json.loads((ROOT / 'execution/STATE.json').read_text())
        cp = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        for name, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
            if value != json.loads((base / 'inputs' / name).read_text()):
                raise ValueError('concurrent tracking drift ' + name)
        for name, expected in baseline['preserved_uploads_supplement'].items():
            if files.sha(name) != expected:
                raise ValueError('original/upload/supplement changed ' + name)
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
        for failed in (ROOT / 'evidence/P13/release-composition-runs').glob('*/report.json'):
            doc = json.loads(failed.read_text())
            if doc.get('status') == 'failed' and doc.get('selection', {}).get('startup') and doc.get('run_id','') >= '20261025T080710':
                artifact(failed)
                for n,h in doc['artifacts_sha256'].items(): artifact(failed.parent/n,h)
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
                if 'internal/releasepool/composition_native_integration_test.go' in m['inputs_sha256'] or 'scripts/testing/run.py' in m['inputs_sha256']:
                    names = ['cmd/maps-release/main.go','internal/releasestartup/config.go','internal/releasestartup/start.go','internal/releasestartup/config_test.go','internal/releasepool/composition_startup_integration_test.go']
                    extra = {n:files.sha(n) for n in names if n not in m['inputs_sha256']}
                if not delta and not extra and wid != 'P13-W03':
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
                if wid == 'P13-W03':
                    updated['scope'] += ' ' + SCOPE
                    updated['command'] = report['command']
                    updated['inputs_sha256'].update(inputs)
                    updated['artifacts'] = [dict(path=n, sha256=h) for n, h in sorted({**{r['path']: r['sha256'] for r in updated['artifacts']}, **artifacts}.items())]
                pending.append((group, wid, row, p, updated))
        for number, (_, wid, _, _, m) in enumerate(pending, 1):
            if issues := audit_manifest(files, m):
                raise ValueError(wid + ': ' + str(issues))
            if number % 25 == 0:
                stage_event(out, stamp, 'canonical_closures', 'progress', operation='public_startup_recording', proofs_checked=number, elapsed_seconds=time.monotonic()-clock)
        if issues := files.stable_errors():
            raise ValueError('unstable preflight ' + str(issues))
        stage_event(out, stamp, 'preflight', 'completed', operation='public_startup_recording', elapsed_seconds=time.monotonic()-clock, error_kind='none')
        ref = dict(status='verified', scope=SCOPE, receipt=rel(out / 'report.json'), browser_root=rel(args.root), browser_subpath=rel(args.subpath), verification=rel(args.verification), browser_executions=4)
        if args.apply:
            for _, _, row, p, m in pending:
                originals[p] = p.read_bytes()
                write(p, m)
                published[p] = p.read_bytes()
                if 'input_sha256' in row:
                    row['input_sha256'] = m['inputs_sha256']
            now = dt.datetime.now(dt.timezone.utc).isoformat()
            state['updated_at_utc'] = cp['updated_at_utc'] = now
            next(w for w in tracker['work_packages'] if w['id'] == 'P13-W03')['last_validated_at_utc'] = now
            state['release_startup'] = cp['release_startup'] = ref
            state['work_packages']['P13-W03']['release_startup'] = ref
            next(w for w in tracker['work_packages'] if w['id'] == 'P13-W03')['release_startup'] = ref
            state['active_unit_id'] = 'OG07'
            state['current_work_package_id'] = cp['current_task_id'] = 'P13-W03'
            state['work_packages']['P13-W03']['maps_implementation']['scope'] += ' ' + SCOPE
            state['work_packages']['P13-W03']['maps_implementation']['verified_at_utc'] = now
            cp['next_safe_action'] = ('Continue independent maps work after exact prerequisite review: inspect public postal composition and canonical feature/source references. Configured normal-process public startup/runtime discovery is verified in bounded owned native fixtures. Real source/production admission, build/catalogue/verifier workers, typed-control serving, distributed recovery, identity/device/operator/full original/whole-unit gates remain open; further source/corpus/language stays deferred.')
            for n, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
                p = ROOT / n
                originals[p] = p.read_bytes()
                write(p, value)
                published[p] = p.read_bytes()
        report.update(status='passed' if args.apply else 'prepared_without_writes', continued_proofs=len(pending), reports=list(reports), inputs_sha256=inputs,
                      preserved=dict(reviewed_application_delta=True, original_sources_uploads_supplement=True, historical_manifests_sources=True, scenario_statuses=True, active_resources_release=True))
    except (Exception, KeyboardInterrupt) as exc:
        if isinstance(exc, KeyboardInterrupt) and not published:
            report['status'] = 'cancelled_before_publication'
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        for p in reversed(list(published)):
            if p.read_bytes() == published[p]:
                p.write_bytes(originals[p])
        stage_event(out, stamp, 'recording', 'completed', operation='public_startup_recording', elapsed_seconds=time.monotonic()-clock, error_kind='integrity_refused')
    report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-clock, 3), artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=rel(out / 'report.json'), continued_proofs=report.get('continued_proofs'), errors=report['errors'], elapsed_seconds=report['elapsed_seconds']), indent=2))
    return bool(report['errors'])

if __name__ == '__main__':
    raise SystemExit(main())
