#!/usr/bin/env python3
"""Record bounded actual-PBF preparation and reviewed historical continuations."""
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
from review_maps_core import audit_manifest, supported
from fixture_diagnostics import stage_event

SCOPE = ('Verified bounded Go PBF preparation through the existing inactive OSM command/store: '
         'raw/zlib framing, dense/ordinary nodes, checked deltas/nanodegrees, exact references, '
         'original/derived manifest and parent lineage, original PBF plus decoded XML hashes, '
         'correlated safe diagnostics and atomic malformed/reference/hash/invalid-geometry '
         'refusal. Independently encoded synthetic XML/PBF semantics and a retained actual '
         'Bengaluru 21-element/20-reference subset pass. Existing 1 MiB/2 MiB/1000-element/'
         '10000-reference and inactive admission limits remain. National PBF streaming/import, '
         'large build jobs, source rights/quality/admission, engine build/coverage, browser, '
         'operator/device/production and whole-unit acceptance remain open.')
HISTORY = ('PBF adapter source continuation with exact previous source/manifest snapshots and '
           'reviewed diffs. Current bounded XML/PBF native and shared regression reports '
           'support the delta; historical commands, data/engine/browser outcomes and scope '
           'are not re-executed or promoted. Default XML preparation and original input '
           'budgets/store/migrations retain their contracts.')
REVIEW = {
    'internal/ingestion/osm.go': 'Extract unchanged XML validation into a shared helper; PBF-only bundle/source roles and derivative hashes are conditional. Existing XML assertions and native semantics pass.',
    'internal/ingestion/osm_native_integration_test.go': 'Extend the existing owned native fixture with independent PBF/actual-source oracle and atomic failures; old assertions are retained. Split stderr diagnostics from stdout JSON.',
    'cmd/maps-osm-prepare/main.go': 'Explicit optional PBF format with XML default retained; same context, DSN, export and staging contracts. PBF-only safe generated correlation and diagnostics.',
    'cmd/maps-osm-prepare/main_test.go': 'Retain original safe rejection assertions; add distinct PBF diagnostic correlation/privacy check.',
    'scripts/implementation/probe_osm_inputs.py': 'Retain original native inventory and cleanup; add pinned independent PBF fixtures, new dependency hashes, exact counters and shared stage diagnostics.',
    'docs/development/OSM-INPUTS.md': 'Document bounded format, provenance, logging and explicit national/production limitations.',
    'docs/development/TELEMETRY.md': 'Document PBF-safe operation/stage/run/cause diagnostics.',
    'docs/development/COMMON-PITFALLS.md': 'Record observed CP-030 nanodegree rounding failure/fix and retained independent proof.',
    'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md': 'Owning mandatory coverage/runtime preflight and observed evidence; no original scenario promotion.',
    'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/checklist.md': 'Add verified bounded format checks and keep national/whole-unit gates unchecked.',
    'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md': 'Add current bounded continuation with exact original dependencies and acceptance unchanged.',
    'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md': 'Add bounded verification pointer; original scenario procedures/statuses are unchanged.',
    'PROGRESS.md': 'Prepend current bounded PBF evidence, exact limits and remaining national path; all historical checkpoints retained.',
    'phased-plan/README.md': 'Prepend bounded PBF continuation without changing original dependencies or scenario states.',
}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    tmp.write_text(json.dumps(value, separators=(',', ':') if path.name == 'manifest.json' else None,
                              indent=None if path.name == 'manifest.json' else 2) + '\n')
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'native', 'shared', 'preservation']:
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    base = args.baseline.resolve()
    before = json.loads((base / 'baseline.json').read_text())
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P04/pbf-recording' / rid
    out.mkdir(parents=True)
    clock = time.monotonic()
    files = ObservedFiles(ROOT)
    inputs, artifacts, reports, published, originals = {}, {}, {}, {}, {}
    report = dict(status='failed', errors=[], scope=SCOPE, production_ready=False,
                  command=[sys.executable, *sys.argv], started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())

    def rel(p):
        return str(p.resolve().relative_to(ROOT))

    def artifact(p, expected=None):
        name = rel(p)
        actual = files.sha(name)
        if expected is not None and actual != expected:
            raise ValueError('artifact drift ' + name)
        artifacts[name] = actual

    def accept(p):
        name = rel(p)
        if name in reports:
            return reports[name]
        doc = json.loads(p.read_text())
        if doc.get('errors') or not (doc.get('status') == 'passed' or doc.get('passed') is True or str(doc.get('outcome', '')).startswith('passed_')):
            raise ValueError('unpassed current report ' + name)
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
        return doc

    try:
        stage_event(out, rid, 'preflight', 'started', operation='pbf_recording')
        native, shared = accept(args.native.resolve()), accept(args.shared.resolve())
        if len(native['cases_passed']) != 9 or native['command_invocations'] != 20 or not native['originals_preserved']:
            raise ValueError('incomplete native PBF inventory')
        if set(shared['reports']) != {'ci', 'lifecycle', 'packaging'}:
            raise ValueError('wrong shared regression selection')
        for name, count in [('lifecycle', 8), ('packaging', 5)]:
            if len(reports[shared['reports'][name]]['cases_passed']) != count:
                raise ValueError('incomplete shared inventory ' + name)
        for folder in ['internal/nativeosm/pb', 'scripts/implementation']:
            for p in (ROOT / folder).iterdir():
                if p.is_file() and (folder.endswith('/pb') or p.name in ['record_pbf.py', 'finalize_pbf.py']):
                    inputs[rel(p)] = files.sha(rel(p))
        for name in ['scripts/testing/audit_prerequisites.py', 'scripts/implementation/review_maps_core.py']:
            inputs[name] = files.sha(name)
        upstream = json.loads((ROOT / 'internal/nativeosm/pb/upstream.json').read_text())
        for name, digest in upstream['files_sha256'].items():
            if files.sha('internal/nativeosm/pb/' + name) != digest:
                raise ValueError('pinned generated message drift ' + name)
        # Retain every first failure and superseded pass from this continuation.
        for p in (ROOT / 'evidence/P04/osm-input-runs').glob('20261025T*/report.json'):
            if p.parent.name < before['run_id'] or p.resolve() == args.native.resolve():
                continue
            artifact(p)
            for n, h in json.loads(p.read_text())['artifacts_sha256'].items():
                artifact(p.parent / n, h)
        artifact(base / 'baseline.json')
        for p in base.glob('first-*'):
            artifact(p)
        preservation = json.loads(args.preservation.read_text())
        if preservation['status'] != 'passed' or any(not row['preserved'] for row in preservation['files']):
            raise ValueError('unpassed source preservation')
        artifact(args.preservation)
        for name, digest in preservation['inputs_sha256'].items():
            if files.sha(name) != digest:
                raise ValueError('source receipt drift ' + name)
        controls = list((ROOT / 'evidence/P04/pbf-recording-control').glob('*/control.json'))
        if not controls:
            raise ValueError('missing no-write integrity refusal control')
        for p in controls:
            control = json.loads(p.read_text())
            if control['status'] != 'passed' or not control['canonical_unchanged']:
                raise ValueError('failed no-write refusal control')
            for n in ['control.json', 'baseline.json', 'stdout.txt', 'stderr.txt']:
                artifact(p.parent / n)
        for p in (ROOT / 'evidence/P04/pbf-recording').glob('*/report.json'):
            if p.parent == out:
                continue
            prior = json.loads(p.read_text())
            artifact(p)
            for n, h in prior['artifacts_sha256'].items():
                artifact(p.parent / n, h)
        state = json.loads((ROOT / 'execution/STATE.json').read_text())
        cp = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        for name, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
            if value != json.loads((base / 'sources' / (name + '.snapshot')).read_text()):
                raise ValueError('concurrent tracking drift ' + name)
        # Refuse stale/corrupt canonical identities before the expensive
        # full artifact walk, and before any publication can begin.
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if supported(row) and files.sha(row['evidence_path']) != before['proofs_sha256'][row['evidence_path']]:
                    raise ValueError('concurrent canonical drift ' + wid)
        for name in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']:
            if files.sha(name) != before['inputs_sha256'][name]:
                raise ValueError('original source changed ' + name)
        reviewed = {}
        for n, oldhash in before['inputs_sha256'].items():
            if files.sha(n) == oldhash:
                continue
            if n not in REVIEW:
                raise ValueError('unreviewed baseline delta ' + n)
            snapshot = base / 'sources' / (n + '.snapshot')
            artifact(snapshot, oldhash)
            after = files.sha(n)
            diff = out / 'diffs' / (n + '.diff')
            diff.parent.mkdir(parents=True, exist_ok=True)
            diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True), (ROOT / n).read_text().splitlines(True), fromfile=n + '.before', tofile=n)))
            artifact(diff)
            reviewed[n] = dict(before=oldhash, after=after, reason=REVIEW[n], snapshot=rel(snapshot), diff=rel(diff))
        closure = {n: h for n, h in inputs.items() if n.startswith(('internal/ingestion/', 'internal/nativeosm/', 'cmd/maps-osm-prepare/'))}
        pending = []
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row):
                    continue
                p = ROOT / row['evidence_path']
                if files.sha(row['evidence_path']) != before['proofs_sha256'][row['evidence_path']]:
                    raise ValueError('concurrent canonical drift ' + wid)
                m = json.loads(p.read_text())
                delta = {n: dict(before=h, after=files.sha(n)) for n, h in m['inputs_sha256'].items() if files.sha(n) != h}
                for n, d in delta.items():
                    if n not in reviewed or any(reviewed[n][k] != d[k] for k in ['before', 'after']):
                        raise ValueError('unreviewed canonical delta ' + n)
                if not delta and wid != 'P04-W04':
                    continue
                old = base / 'proofs' / (row['evidence_path'] + '.snapshot')
                artifact(old, files.sha(row['evidence_path']))
                receipt = out / (wid + '.json')
                write(receipt, dict(scope=HISTORY, changes=delta, source_review=reviewed, previous_manifest=rel(old), current_reports=list(reports), historical_commands_reexecuted=False))
                artifact(receipt)
                updated = copy.deepcopy(m)
                updated['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
                updated['inputs_sha256'].update({n: d['after'] for n, d in delta.items()})
                updated['inputs_sha256'].update(closure)
                # Some historical records also used live source paths as
                # artifacts. Keep their exact old bytes/hash at the preserved
                # snapshot; a current input refresh must not relabel an old run.
                relocated = []
                for a in updated['artifacts']:
                    if a['path'] in delta:
                        oldref = reviewed[a['path']]
                        if a['sha256'] != oldref['before']:
                            raise ValueError('unreviewed historical source artifact ' + a['path'])
                        relocated.append(dict(path=oldref['snapshot'], sha256=a['sha256']))
                    else:
                        relocated.append(a)
                updated['artifacts'] = relocated
                updated['artifacts'].extend([dict(path=rel(old), sha256=files.sha(rel(old))), dict(path=rel(receipt), sha256=files.sha(rel(receipt)))])
                updated['limitations'].append(HISTORY)
                if wid == 'P04-W04':
                    updated['scope'] += ' ' + SCOPE
                    updated['command'] = report['command']
                    updated['inputs_sha256'].update(inputs)
                    updated['artifacts'] = [dict(path=n, sha256=h) for n, h in sorted({**{a['path']: a['sha256'] for a in updated['artifacts']}, **artifacts}.items())]
                    updated['limitations'].append('Only the PBF format adapter is complete in bounded development scope. National/large-source ingestion and source admission are not complete; no original scenario status changes.')
                pending.append((group, wid, row, p, updated))
        for number, (_, wid, _, _, m) in enumerate(pending, 1):
            if issues := audit_manifest(files, m):
                raise ValueError(wid + ': ' + str(issues))
            if number % 25 == 0:
                stage_event(out, rid, 'canonical_closures', 'progress', operation='pbf_recording', proofs_checked=number, elapsed_seconds=time.monotonic()-clock)
        if issues := files.stable_errors():
            raise ValueError('unstable preflight ' + str(issues))
        ref = dict(status='verified', scope=SCOPE, native=rel(args.native), shared=rel(args.shared), recording=rel(out / 'report.json'))
        if args.apply:
            for _, _, row, p, m in pending:
                originals[p] = p.read_bytes()
                write(p, m)
                published[p] = p.read_bytes()
                if 'input_sha256' in row:
                    row['input_sha256'] = m['inputs_sha256']
            now = dt.datetime.now(dt.timezone.utc).isoformat()
            state['updated_at_utc'] = cp['updated_at_utc'] = now
            state['osm_pbf_preparation'] = cp['osm_pbf_preparation'] = ref
            state['work_packages']['P04-W04']['osm_pbf_preparation'] = ref
            state['work_packages']['P04-W04']['last_validated_at_utc'] = now
            work = next(w for w in tracker['work_packages'] if w['id'] == 'P04-W04')
            work['osm_pbf_preparation'] = ref
            work['last_validated_at_utc'] = now
            state['active_unit_id'] = 'OG06'
            state['current_work_package_id'] = cp['current_task_id'] = 'P04-W04'
            cp['next_safe_action'] = ('Continue the user-directed India-loading path: design and verify disk-backed/streaming large-PBF preparation and resumable build inputs using measured regional budgets. The bounded actual-PBF format adapter is verified; national import/build still requires admitted inputs and the applicable resource/operator gate. Full basemap/coastline, India search/graph artifacts, real publication, original/whole-unit/device/production acceptance remain open. Existing parked source follow-up and deferred identity/private work remain deferred; no new upload requested.')
            for n, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
                p = ROOT / n
                originals[p] = p.read_bytes()
                write(p, value)
                published[p] = p.read_bytes()
        report.update(status='passed' if args.apply else 'prepared_without_writes', continued_proofs=len(pending), reports=list(reports), inputs_sha256=inputs,
                      preserved=dict(original_sources=True, historical_manifests_sources=True, scenario_statuses=True, active_release_resources=True))
    except (Exception, KeyboardInterrupt) as exc:
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        for p in reversed(list(published)):
            if p.read_bytes() == published[p]:
                p.write_bytes(originals[p])
        stage_event(out, rid, 'recording', 'completed', operation='pbf_recording', elapsed_seconds=time.monotonic()-clock, error_kind='integrity_refused')
    report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-clock, 3), artifacts_sha256={str(p.relative_to(out)): files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=rel(out / 'report.json'), continued_proofs=report.get('continued_proofs'), elapsed_seconds=report['elapsed_seconds'], errors=report['errors']), indent=2))
    return bool(report['errors'])


if __name__ == '__main__':
    raise SystemExit(main())
