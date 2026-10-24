#!/usr/bin/env python3
"""Record bounded native breadth with exact, scoped predecessor continuations."""
from pathlib import Path
import argparse
import datetime as dt
import difflib
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/roadnative'))
from record import sha, write, success
sys.path.insert(0, str(ROOT/'tools'))
from phase0_contracts import evidence_errors

CHANGED = {
    'internal/roadnative/bridge.go', 'internal/roadnative/bridge_test.go',
    'internal/roadnative/native_integration_test.go', 'internal/roads/catalog.go',
    'internal/roads/curve_test.go', 'internal/roads/native_bridge_integration_test.go',
    'internal/routinggraph/road_catalog.go', 'scripts/implementation/probe_roads.py',
}
NOTE = ('Verified P10-W02 bounded native catalogue breadth: explicit forward-only/reverse-only '
        'catalogues preserve unique opposite topology without fabricating selected edges; catalogue-only '
        'one-way inspection never changes route legality; actual native one-way partial fractions, '
        'genuine reverse NO_ROUTE and the two-edge source loop pass. Independent Go fixtures cover '
        'single closed physical edges, seam/full/repeated traversal and malformed closure. Combined '
        'native catalogue selections retain canonical bytes and matching across actual database/process '
        'restart. Existing rendered selector proof is historical; its single-closed-edge UI support, '
        'general graph enumeration, downstream saved-path/enrichment/control/release composition and '
        'complete original/source/India/operator/device/identity/production gates remain open.')
CONTEXT = ('Scoped continuation after the native catalogue breadth change. Exact before/after '
           'source diffs are retained. Current native/road-store/restart, independent bounds/legacy '
           'oracle and repository-wide Go race/vet/integration compilation cover the changed inputs. '
           'No SQL migration, product mount, HTTP or web source changed. Previous browser/native/full-CI '
           'inventories retain their historical outcomes and limitations; they were not rerun or '
           'claimed exact-current runtime reuse. Full package and original scenario gates remain open.')
NEXT = ('Continue P10-W04 / OG21 live native selected-path creation and rendered save/reload, '
        'using exact P10-W01/P09-W05 maps prerequisites and the current P10-W02 native catalogue '
        'bridge. Read owner plans, common pitfalls and coverage/reuse/runtime preflight first. '
        'P10-W02 bounded one-way/missing-selected-opposite/loop breadth is verified; general graph '
        'enumeration and single-closed-edge browser support remain open. Keep identity/session and '
        'source/language/corpus follow-up deferred. Preserve original evidence/uploads/resources/releases.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'native', 'roads', 'shared', 'bounds']:
        ap.add_argument('--'+name, type=Path, required=True)
    a = ap.parse_args()
    baseline = a.baseline.resolve()
    out = ROOT/'evidence/P10/native-road-breadth-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    inputs, artifacts, reports = {}, {}, {}

    def accept(path):
        path = path.resolve()
        name = str(path.relative_to(ROOT))
        doc = json.loads(path.read_text())
        if not success(doc): raise ValueError('Unpassed report '+name)
        reports[name] = doc
        artifacts[name] = sha(path)
        for n, h in doc.get('inputs_sha256', {}).items():
            if sha(ROOT/n) != h or n in inputs and inputs[n] != h:
                raise ValueError('Current input drift '+n)
            inputs[n] = h
        for n, h in doc.get('artifacts_sha256', {}).items():
            p = (path.parent/n).resolve()
            p.relative_to(ROOT)
            if sha(p) != h: raise ValueError('Artifact drift '+str(p))
            artifacts[str(p.relative_to(ROOT))] = h
        return doc

    native, roads, shared, bounds = [accept(p) for p in [a.native, a.roads, a.shared, a.bounds]]
    if roads.get('native_bridge_results') != str((a.native.resolve().parent/'results').relative_to(ROOT)):
        raise ValueError('Store used different native results')
    if not roads.get('restart_recovery_passed') or 'NativeBreadthCatalogPersistenceAndExactPathMatch' not in roads.get('integration_cases_passed', []):
        raise ValueError('Missing breadth persistence/restart')
    if len(shared.get('race_methods_passed', [])) < 175: raise ValueError('Missing shared race inventory')
    for n, h in native['candidate_files_sha256'].items():
        p = ROOT/native['runtime_directory']/n
        if sha(p) != h: raise ValueError('Native graph/binary drift '+n)
        artifacts[str(p.relative_to(ROOT))] = h
    for n, h in roads['binary_sha256'].items():
        p = ROOT/'.tools/P10/roads'/roads['run_id']/n
        if sha(p) != h: raise ValueError('Store binary drift '+n)
        artifacts[str(p.relative_to(ROOT))] = h
    base = json.loads((baseline/'report.json').read_text())
    old = json.loads((baseline/'inputs/execution/STATE.json').read_text())
    oldcp = json.loads((baseline/'inputs/execution/CHECKPOINT.json').read_text())
    state = json.loads((ROOT/'execution/STATE.json').read_text())
    cp = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    tracker = json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    if state['scenarios'] != old['scenarios'] or cp['active_release'] != oldcp['active_release'] or cp['active_resources'] != oldcp['active_resources']:
        raise ValueError('Original scenario/resource/release drift')
    for n, h in base['preserved_uploads_supplement'].items():
        if sha(ROOT/n) != h: raise ValueError('Upload/supplement drift '+n)
    for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']:
        if sha(ROOT/n) != base['inputs_sha256'][n]: raise ValueError('Original source drift')

    def previous(n): return baseline/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)

    for n in CHANGED:
        if sha(previous(n)) != base['inputs_sha256'][n] or inputs.get(n) != sha(ROOT/n):
            raise ValueError('Missing exact validated source '+n)
        p = out/'diffs'/(n+'.diff')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(''.join(difflib.unified_diff(previous(n).read_text().splitlines(True), (ROOT/n).read_text().splitlines(True), fromfile=n+' previous', tofile=n+' current')))
        artifacts[str(p.relative_to(ROOT))] = sha(p)

    pending = []
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    prerequisite_hashes = {}
    for group in ['work_packages', 'scenarios']:
        for wid, row in state[group].items():
            if not row.get('evidence_path') or not (row.get('status') in ['passed', 'locally_verified', 'implementation_complete', 'staging_accepted'] or row.get('maps_implementation', {}).get('status') == 'verified'):
                continue
            path = ROOT/row['evidence_path']
            if sha(path) != base['proofs_sha256'][row['evidence_path']]: raise ValueError('Prior proof drift '+wid)
            m = json.loads(path.read_text())
            drift = {n:dict(before=h, after=sha(ROOT/n)) for n, h in m['inputs_sha256'].items() if sha(ROOT/n) != h}
            if set(drift)-CHANGED: raise ValueError('Unreviewed source drift '+wid)
            for n, v in drift.items():
                if sha(previous(n)) != v['before'] or inputs[n] != v['after']: raise ValueError('Unverified diff '+wid+' '+n)
            kept = []
            for artifact in m['artifacts']:
                n, h = artifact['path'], artifact['sha256']
                p = ROOT/n
                if sha(p) != h:
                    if n not in CHANGED or sha(previous(n)) != h: raise ValueError('Historical artifact drift '+n)
                    p = previous(n)
                kept.append(dict(path=str(p.relative_to(ROOT)), sha256=h))
            if wid in ['P10-W01', 'P02-W05', 'P09-W04']:
                prerequisite_hashes[wid] = dict(path=row['evidence_path'], sha256=sha(path))
            if not drift: continue
            backup = out/'previous-proofs'/group/wid/'manifest.json'
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, backup)
            receipt = out/(wid+'-continuation.json')
            write(receipt, dict(previous_manifest=str(backup.relative_to(ROOT)), changed_inputs=drift,
                                scope=CONTEXT, reports=list(reports)))
            updated = {**m, 'finished_at_utc':now,
                       'inputs_sha256':{**m['inputs_sha256'], **{n:v['after'] for n, v in drift.items()}},
                       'artifacts':[*kept, *[dict(path=str(p.relative_to(ROOT)), sha256=sha(p)) for p in [backup, receipt]]],
                       'limitations':[*m['limitations'], CONTEXT]}
            pending.append((group, row, path, updated))
    if set(prerequisite_hashes) != {'P10-W01', 'P02-W05', 'P09-W04'}: raise ValueError('Missing exact prerequisites')
    # Preserve previous selector/native/browser proof as history, without relabelling its runs.
    prior = baseline/'proofs/evidence/P10/P10-W02/manifest.json'
    artifacts[str(prior.relative_to(ROOT))] = sha(prior)
    prior_doc = json.loads(prior.read_text())
    for artifact in prior_doc['artifacts']:
        n, h = artifact['path'], artifact['sha256']
        p = ROOT/n
        if sha(p) != h: p = previous(n)
        if sha(p) != h: raise ValueError('Previous W02 history drift '+n)
        artifacts[str(p.relative_to(ROOT))] = h
    # Retain the first topology/fixture failures and the superseded narrower pass.
    for folder in [baseline, ROOT/'evidence/P10/native-road-runs/20261023T082125.349473Z',
                   ROOT/'evidence/P10/native-road-runs/20261023T082256.765386Z',
                   ROOT/'evidence/P10/road-runs/20261023T082327.140244Z']:
        for p in folder.rglob('*'):
            if p.is_file(): artifacts[str(p.relative_to(ROOT))] = sha(p)
    for n in ['AGENTS.md', 'docs/testing/AUTOMATION.md', 'docs/development/NATIVE-ROAD-BRIDGE.md']:
        inputs[n] = sha(ROOT/n)
    for p in (ROOT/'scripts/roadnative').glob('*.py'): inputs[str(p.relative_to(ROOT))] = sha(p)
    for n in [*CHANGED, 'docs/development/NATIVE-ROAD-BRIDGE.md', 'docs/development/COMMON-PITFALLS.md']:
        p = out/'source'/(n+'.snapshot')
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/n, p)
        artifacts[str(p.relative_to(ROOT))] = sha(p)
    manifest = dict(schema_version=1, id='P10-W02', status='passed', scope=NOTE,
                    command=[sys.executable, *sys.argv], started_at_utc=native['started_at_utc'], finished_at_utc=now,
                    inputs_sha256=inputs, artifacts=[dict(path=n, sha256=h) for n, h in sorted(artifacts.items())],
                    limitations=[NOTE, CONTEXT, 'Tiny self-authored graphs and fixture principals establish no source rights, India coverage or authenticated product readiness. No new browser execution is counted.'])
    if errors := evidence_errors(ROOT, manifest, inputs): raise ValueError(str(errors))
    for group, row, path, m in pending:
        write(path, m)
        if group == 'work_packages' or 'input_sha256' in row: row['input_sha256'] = m['inputs_sha256']
    target = ROOT/'evidence/P10/P10-W02/manifest.json'
    write(target, manifest)
    maps = dict(status='verified', scope=NOTE, evidence_path=str(target.relative_to(ROOT)), verified_at_utc=now)
    state['work_packages']['P10-W02'].update(status='in_progress', scope=NOTE, evidence_path=str(target.relative_to(ROOT)), input_sha256=inputs, maps_implementation=maps)
    row = next(w for w in tracker['work_packages'] if w['id'] == 'P10-W02')
    row.update(status='in_progress', execution_note=NOTE, maps_implementation=maps, last_validated_at_utc=now)
    refs = dict(manifest=str(target.relative_to(ROOT)), native=str(a.native.resolve().relative_to(ROOT)),
                roads=str(a.roads.resolve().relative_to(ROOT)), shared=str(a.shared.resolve().relative_to(ROOT)),
                bounds=str(a.bounds.resolve().relative_to(ROOT)))
    state.update(active_unit_id='OG20', current_work_package_id='P10-W02', updated_at_utc=now, native_road_breadth_evidence=refs)
    cp.update(current_task_id='P10-W02', updated_at_utc=now, next_safe_action=NEXT, native_road_breadth_evidence=refs)
    write(ROOT/'execution/STATE.json', state)
    write(ROOT/'execution/CHECKPOINT.json', cp)
    write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json', tracker)
    write(out/'receipt.json', dict(status='passed', scope=NOTE, refreshed_predecessor_proofs=len(pending),
                                  prerequisites=prerequisite_hashes, reports=list(reports), browser_executions_new=0,
                                  race_methods=len(shared['race_methods_passed'])))
    print(json.dumps(dict(status='passed', receipt=str((out/'receipt.json').relative_to(ROOT)), refreshed=len(pending)), indent=2))


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        out = ROOT/'evidence/P10/native-road-breadth-record-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        write(out/'report.json', dict(status='failed', error=type(exc).__name__+': '+str(exc), command=[sys.executable,*sys.argv]))
        raise
