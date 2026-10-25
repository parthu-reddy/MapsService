#!/usr/bin/env python3
"""Record exact live-workspace evidence and test-only historical continuations."""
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

SCOPE = ('Verified opt-in workspace rendering live tiny Martin MVT/glyph/sprite/assets, '
         'restored Nominatim/PostGIS search/detail and profile-certified Valhalla directions '
         'under one immutable release pin. Four Chromium/Firefox root/subpath journeys '
         'cover pixels, actual controls, style/retry, whole-set revocation and recovery; '
         'server ingress independently verifies credential omission. All data/descriptors '
         'remain bounded synthetic engineering fixtures. Default activation, source '
         'admission/cross-source compatibility, postal/private/identity, India/distributed/'
         'operator/device/production and full original/whole-unit acceptance remain open.')
HISTORY = ('Test-only live-workspace and documentation continuation: optional owned native listener and '
           'shared browser audit/control helpers; existing native and synthetic assertions '
           'are retained. Original source/manifest bytes, commands and outcomes are preserved. '
           'Historical acceptance is not re-executed or expanded by this continuation.')


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    tmp.write_text(json.dumps(value, separators=(',', ':') if path.name == 'manifest.json' else None,
                              indent=None if path.name == 'manifest.json' else 2) + '\n')
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'root', 'subpath', 'regressions', 'synthetic']:
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    base = args.baseline.resolve()
    baseline = json.loads((base / 'baseline.json').read_text())
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P13/live-workspace-recording' / stamp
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
        if doc.get('errors') or not (doc.get('status') == 'passed' or doc.get('passed') is True):
            raise ValueError('unpassed report ' + name)
        reports[name] = doc
        artifact(p)
        for n, h in doc['inputs_sha256'].items():
            if files.sha(n) != h or n in inputs and inputs[n] != h:
                raise ValueError('current report input drift ' + n)
            inputs[n] = h
        for n, h in doc['artifacts_sha256'].items():
            artifact(p.parent / n, h)
        for child in doc.get('reports', {}).values():
            accept(ROOT / child)
        if doc.get('ci_evidence'):
            accept(ROOT / doc['ci_evidence'])
        if doc.get('workspace_build_sha256'):
            runtime = ROOT / '.tools/P13/release-composition' / doc['run_id']
            artifact(runtime / 'composition.test', doc['binary_sha256'])
            for n, h in doc['workspace_build_sha256'].items():
                artifact(runtime / 'assets' / n, h)
        return doc

    try:
        stage_event(out, stamp, 'preflight', 'started', operation='live_workspace_recording')
        root, sub = accept(args.root.resolve()), accept(args.subpath.resolve())
        for doc, hosting in [(root, '/'), (sub, '/maps-service/')]:
            s = doc['selection']
            if s.get('base') != hosting or s.get('projects') != ['chromium-desktop', 'firefox-desktop'] or s.get('browser_executions') != 2 or s.get('automatic_retries') != 0:
                raise ValueError('wrong browser/path selection')
            if doc['stats']['expected'] != 2 or any(doc['stats'].get(k) for k in ['unexpected', 'skipped', 'flaky']):
                raise ValueError('incomplete browser inventory')
            if doc['cases_passed'] != ['TestNativeReleaseComposition'] or doc['raw_ingress_credential_check']['public_credentials'] != 0:
                raise ValueError('incomplete native/ingress inventory')
        shared, synthetic = accept(args.regressions.resolve()), accept(args.synthetic.resolve())
        if set(shared['reports']) != {'ci', 'lifecycle', 'packaging'}:
            raise ValueError('incomplete required shared gates')
        if not synthetic['selection']['workspace'] or synthetic['selection']['projects'] != ['chromium-desktop'] or synthetic['stats']['expected'] != 2:
            raise ValueError('wrong synthetic helper regression')
        state = json.loads((ROOT / 'execution/STATE.json').read_text())
        cp = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        for name, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
            if value != json.loads((base / 'before' / (name + '.snapshot')).read_text()):
                raise ValueError('concurrent tracking drift ' + name)
        for name, expected in {**baseline['runtime_sha256'], **baseline['protected_sha256']}.items():
            if files.sha(name) != expected:
                raise ValueError('runtime/original/upload/supplement changed ' + name)
        for name in [rel(Path(__file__)), 'scripts/implementation/review_maps_core.py', 'scripts/testing/audit_prerequisites.py']:
            inputs[name] = files.sha(name)
        reviewed = {}
        for n, before in baseline['inputs_sha256'].items():
            old = base / 'sources' / (n + '.snapshot')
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
        pending = []
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row):
                    continue
                p = ROOT / row['evidence_path']
                if files.sha(row['evidence_path']) != baseline['canonical_sha256'][row['evidence_path']]:
                    raise ValueError('concurrent canonical drift ' + wid)
                m = json.loads(p.read_text())
                delta = {n: dict(before=h, after=files.sha(n)) for n, h in m['inputs_sha256'].items() if files.sha(n) != h}
                for n, d in delta.items():
                    if n not in reviewed or any(reviewed[n][k] != d[k] for k in ['before', 'after']):
                        raise ValueError('unreviewed canonical delta ' + n)
                if not delta and wid != 'P13-W03':
                    continue
                old = base / 'proofs' / row['evidence_path']
                artifact(old, files.sha(row['evidence_path']))
                continuation = out / (wid + '.json')
                write(continuation, dict(scope=HISTORY, changes=delta, source_review=reviewed, previous_manifest=rel(old), historical_commands_reexecuted=False, current_reports=list(reports)))
                artifact(continuation)
                updated = copy.deepcopy(m)
                updated['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
                updated['inputs_sha256'].update({n: d['after'] for n, d in delta.items()})
                updated['inputs_sha256']['internal/releasepool/composition_workspace_integration_test.go'] = inputs['internal/releasepool/composition_workspace_integration_test.go']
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
                stage_event(out, stamp, 'canonical_closures', 'progress', operation='live_workspace_recording', proofs_checked=number, elapsed_seconds=time.monotonic()-clock)
        if issues := files.stable_errors():
            raise ValueError('unstable preflight ' + str(issues))
        stage_event(out, stamp, 'preflight', 'completed', operation='live_workspace_recording', elapsed_seconds=time.monotonic()-clock, error_kind='none')
        ref = dict(status='verified', scope=SCOPE, receipt=rel(out / 'report.json'), browser_root=rel(args.root), browser_subpath=rel(args.subpath), regressions=rel(args.regressions), synthetic_helper_regression=rel(args.synthetic), browser_executions=4)
        if args.apply:
            for _, _, row, p, m in pending:
                originals[p] = p.read_bytes()
                write(p, m)
                published[p] = p.read_bytes()
                if 'input_sha256' in row:
                    row['input_sha256'] = m['inputs_sha256']
            state['release_workspace_live'] = cp['release_workspace_live'] = ref
            state['work_packages']['P13-W03']['release_workspace_live'] = ref
            next(w for w in tracker['work_packages'] if w['id'] == 'P13-W03')['release_workspace_live'] = ref
            cp['next_safe_action'] = ('Continue independent unfinished maps work after exact prerequisite review: inspect oldest saved-path history-page restart recovery and native catalogue/correction breadth. Live opt-in graph/tile/search workspace rendering is verified. Default activation, postal/private/identity, source/India/distributed/operator/device/production and whole-unit gates remain open; further source/corpus/language stays deferred.')
            for n, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
                p = ROOT / n
                originals[p] = p.read_bytes()
                write(p, value)
                published[p] = p.read_bytes()
        report.update(status='passed' if args.apply else 'prepared_without_writes', continued_proofs=len(pending), reports=list(reports), inputs_sha256=inputs,
                      preserved=dict(application_runtime=True, original_sources_uploads_supplement=True, historical_manifests_sources=True, scenario_statuses=True, active_resources_release=True))
    except (Exception, KeyboardInterrupt) as exc:
        if isinstance(exc, KeyboardInterrupt) and not published:
            report['status'] = 'cancelled_before_publication'
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        for p in reversed(list(published)):
            if p.read_bytes() == published[p]:
                p.write_bytes(originals[p])
        stage_event(out, stamp, 'recording', 'completed', operation='live_workspace_recording', elapsed_seconds=time.monotonic()-clock, error_kind='integrity_refused')
    report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-clock, 3), artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=rel(out / 'report.json'), continued_proofs=report.get('continued_proofs'), errors=report['errors'], elapsed_seconds=report['elapsed_seconds']), indent=2))
    return bool(report['errors'])

if __name__ == '__main__':
    raise SystemExit(main())
