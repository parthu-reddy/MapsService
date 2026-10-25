#!/usr/bin/env python3
"""Record regional disk-backed PBF preparation with preserved historical continuations."""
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

SCOPE = 'Verified regional Go disk-backed PBF native build-input preparation: sorted disk ID indices, forward/cyclic complete references, byte-exact original/derived source and parent, pinned policy/manifest, fsynced block checkpoints, real process-kill resume, exact fresh/retry artifacts, current-prefix corruption/ownership/quota/cancellation refusals and actual tmpfs ENOSPC. A 3,326,383-byte independently encoded synthetic workload has 120,002 elements/80,004 references; retained actual Bengaluru subset has 21 elements/20 references. Worker measured under 256 MiB/one CPU. Original small adapter/store limits remain. Large owned feature projection/staging, engine builds, national source use/admission, coastline/cartography, publication, India/device/operator/production/full original/whole-unit acceptance remain open.'
HISTORY = 'Regional PBF source continuation with exact old source/proof snapshots and reviewed diffs, current owning native and shared gates. Historical commands/outcomes/scopes remain preserved and are not re-executed or promoted. Original small preparation/store, serving, browser, migrations and scenario statuses retain their contracts.'
REVIEW = {'internal/ingestion/pbf.go': 'Extract the unchanged primitive block decoder; original XML/PBF wire, projection and SQL assertions pass at unchanged small budgets.', 'Makefile': 'Add an explicit regional streaming native test target without changing existing targets.', 'docs/development/OSM-INPUTS.md': 'Link the separate regional command; existing small adapter contracts stay intact.', 'docs/development/TELEMETRY.md': 'Document finite regional failure stages, generated correlation, safe cause and duration.', 'docs/development/COMMON-PITFALLS.md': 'Record observed CP-001/002 corruption-control fixture recurrence without changing its contract.', 'PROGRESS.md': 'Prepend measured regional completion and precise remaining India/build gates; retain historical checkpoints.', 'phased-plan/README.md': 'Add regional continuation with original dependencies and scenario scope unchanged.', 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md': 'Record owning coverage/runtime decision, current bounded outcomes and limitations without promoting original scenarios.', 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/checklist.md': 'Record owning coverage/runtime decision, current bounded outcomes and limitations without promoting original scenarios.', 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md': 'Record owning coverage/runtime decision, current bounded outcomes and limitations without promoting original scenarios.', 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md': 'Record owning coverage/runtime decision, current bounded outcomes and limitations without promoting original scenarios.'}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    tmp.write_text(json.dumps(value, separators=(',', ':') if path.name == 'manifest.json' else None,
                              indent=None if path.name == 'manifest.json' else 2) + '\n')
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'native', 'osm', 'shared', 'preservation']:
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    base = args.baseline.resolve()
    before = json.loads((base / 'baseline.json').read_text())
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P04/pbf-stream-recording' / rid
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
        stage_event(out, rid, 'preflight', 'started', operation='pbf_stream_recording')
        native, osm, shared = accept(args.native.resolve()), accept(args.osm.resolve()), accept(args.shared.resolve())
        if len(native['cases_passed']) != 7 or native['oracle']['regional_elements'] != 120002 or not native['commands']:
            raise ValueError('incomplete regional native inventory')
        if len(osm['cases_passed']) != 9 or osm['command_invocations'] != 20 or not osm['originals_preserved']:
            raise ValueError('incomplete bounded XML/PBF regression')
        if set(shared['reports']) != {'ci', 'lifecycle', 'packaging'}:
            raise ValueError('wrong shared regression selection')
        for name, count in [('lifecycle', 8), ('packaging', 5)]:
            if len(reports[shared['reports'][name]]['cases_passed']) != count:
                raise ValueError('incomplete shared inventory ' + name)
        for folder in ['internal/nativeosm/pb', 'scripts/implementation']:
            for p in (ROOT / folder).iterdir():
                if p.is_file() and (folder.endswith('/pb') or p.name in ['record_pbf_stream.py', 'finalize_pbf_stream.py']):
                    inputs[rel(p)] = files.sha(rel(p))
        for p in [ROOT / 'docs/development/OSM-STREAMING.md', *list((ROOT / 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/HumanResponsibility').rglob('*'))]:
            if p.is_file():
                inputs[rel(p)] = files.sha(rel(p))
        for name in ['scripts/testing/audit_prerequisites.py', 'scripts/implementation/review_maps_core.py']:
            inputs[name] = files.sha(name)
        upstream = json.loads((ROOT / 'internal/nativeosm/pb/upstream.json').read_text())
        for name, digest in upstream['files_sha256'].items():
            if files.sha('internal/nativeosm/pb/' + name) != digest:
                raise ValueError('pinned generated message drift ' + name)
        # Preserve executed attempts and source failures without relabelling old runs.
        for folder in ['osm-input-runs', 'pbf-stream-runs']:
            for p in (ROOT / 'evidence/P04' / folder).glob('*/report.json'):
                if p.parent.name < before['run_id'] or p.resolve() in {args.native.resolve(), args.osm.resolve()}:
                    continue
                artifact(p)
                for n, h in json.loads(p.read_text())['artifacts_sha256'].items():
                    artifact(p.parent / n, h)
        for p in (ROOT / 'evidence/P04/pbf-stream-development').iterdir():
            if p.is_file():
                artifact(p)
        artifact(base / 'baseline.json')
        # The corrected inventory points to the original pre-work snapshot;
        # retain its exact identity as well as the derived supported set.
        if correction := before.get('correction'):
            artifact(ROOT / correction['original_baseline'] / 'baseline.json', correction['original_baseline_sha256'])
        for p in base.glob('first-*'):
            artifact(p)
        preservation = json.loads(args.preservation.read_text())
        if preservation['status'] != 'passed' or any(not row['preserved'] for row in preservation['files']):
            raise ValueError('unpassed source preservation')
        artifact(args.preservation)
        for name, digest in preservation['inputs_sha256'].items():
            if files.sha(name) != digest:
                raise ValueError('source receipt drift ' + name)
        for p in (ROOT / 'evidence/P04/pbf-stream-recording').glob('*/report.json'):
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
        controls = list((ROOT / 'evidence/P04/pbf-stream-recording-control').glob('*/control.json'))
        if not controls:
            raise ValueError('missing no-write integrity refusal control')
        for p in controls:
            control = json.loads(p.read_text())
            if control['status'] != 'passed' or not control['canonical_unchanged']:
                raise ValueError('failed no-write refusal control')
            for n in ['control.json', 'baseline.json', 'stdout.txt', 'stderr.txt']:
                artifact(p.parent / n)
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
        closure = {n: h for n, h in inputs.items() if n.startswith(('internal/ingestion/', 'internal/nativeosm/', 'cmd/maps-osm-prepare/', 'cmd/maps-osm-stream/'))}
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
                    updated['limitations'].append('Only regional reference-complete native build inputs are complete. Owned feature projection/staging, engine builds and national/source admission remain open; no original scenario status changes.')
                pending.append((group, wid, row, p, updated))
        for number, (_, wid, _, _, m) in enumerate(pending, 1):
            if issues := audit_manifest(files, m):
                raise ValueError(wid + ': ' + str(issues))
            if number % 25 == 0:
                stage_event(out, rid, 'canonical_closures', 'progress', operation='pbf_stream_recording', proofs_checked=number, elapsed_seconds=time.monotonic()-clock)
        if issues := files.stable_errors():
            raise ValueError('unstable preflight ' + str(issues))
        ref = dict(status='verified', scope=SCOPE, native=rel(args.native), osm=rel(args.osm), shared=rel(args.shared), preservation=rel(args.preservation), recording=rel(out / 'report.json'))
        if args.apply:
            for _, _, row, p, m in pending:
                originals[p] = p.read_bytes()
                write(p, m)
                published[p] = p.read_bytes()
                if 'input_sha256' in row:
                    row['input_sha256'] = m['inputs_sha256']
            now = dt.datetime.now(dt.timezone.utc).isoformat()
            state['updated_at_utc'] = cp['updated_at_utc'] = now
            state['osm_pbf_stream_preparation'] = cp['osm_pbf_stream_preparation'] = ref
            state['work_packages']['P04-W04']['osm_pbf_stream_preparation'] = ref
            state['work_packages']['P04-W04']['last_validated_at_utc'] = now
            work = next(w for w in tracker['work_packages'] if w['id'] == 'P04-W04')
            work['osm_pbf_stream_preparation'] = ref
            work['last_validated_at_utc'] = now
            state['active_unit_id'] = 'OG06'
            state['current_work_package_id'] = cp['current_task_id'] = 'P04-W04'
            cp['next_safe_action'] = ('Continue regional India-loading engineering: integrate disk-backed owned feature projection/staging and resumable native engine build jobs using the measured regional policy. Regional reference-complete PBF preparation is verified; no national source use/build is permitted before source admission and the measured operator gate. Coastline/full basemap, national tiles/search/graphs, publication, device/production/full original/whole-unit acceptance remain open. Parked source follow-up and identity/private work stay deferred; no immediate upload required.')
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
        stage_event(out, rid, 'recording', 'completed', operation='pbf_stream_recording', elapsed_seconds=time.monotonic()-clock, error_kind='integrity_refused')
    report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-clock, 3), artifacts_sha256={str(p.relative_to(out)): files.sha(rel(p)) for p in out.rglob('*') if p.is_file()})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=rel(out / 'report.json'), continued_proofs=report.get('continued_proofs'), elapsed_seconds=report['elapsed_seconds'], errors=report['errors']), indent=2))
    return bool(report['errors'])


if __name__ == '__main__':
    raise SystemExit(main())
