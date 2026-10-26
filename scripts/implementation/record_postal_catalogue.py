#!/usr/bin/env python3
"""Preserve historical proofs and record selected-source/review integration."""
from pathlib import Path
import argparse
import copy
import datetime as dt
import difflib
import json
import os
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/testing'), str(ROOT/'scripts/implementation')]
from audit_prerequisites import ObservedFiles
from review_maps_core import audit_manifest, record_errors, supported
from fixture_diagnostics import stage_event

SCOPE = ('Verified bounded selected postal CSV/sample adapter and actual catalogue/graph-upgrade review bridge. '
         'Nine retained source boundaries/14 parts and 81 matching offices stage inactive with exact derived-parent '
         'manifests, geometry/properties, unknown status and unchanged serving data. No held polygon source is parsed. '
         'Completed graph queues feed exact candidate/target/proof/decision pins; current subject access and release '
         'admission guard effects and receipt replay, locks span catalogue commit and exact catalogue state survives '
         'database/process restart. Current focused/native and shared CI/lifecycle/packaging pass. Source admission, '
         'complete directory QA, approved coverage, national/coastline/cartography/India acceptance, authenticated '
         'publisher UI, worker dispatch, operator/device/production/full original/whole-unit gates remain open.')
HISTORY = ('Reviewed source continuation only: original manifest/source bytes, commands, outcomes and limitations '
           'remain preserved. Historical commands were not re-executed or promoted; the current postal/catalogue '
           'integration is separate. Original dependency graphs and acceptance statuses remain unchanged.')
OWNERS = ['03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality',
          '03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback',
          '04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration']
REVIEW = {
    'Makefile': 'Add independently reusable source and catalogue-upgrade commands; preserve existing targets.',
    'PROGRESS.md': 'Record the current bounded integration and actual remaining gates.',
    'phased-plan/README.md': 'Index the verified continuation without changing dependencies or acceptance.',
    'docs/development/COMMON-PITFALLS.md': 'Record observed fixture/oracle/wrapper/reuse mistakes and their retained first failures.',
    'docs/development/POSTAL-IMPORT.md': 'Document explicit derived-source opt-in and safe stderr diagnostics; default original-only limits remain.',
    'docs/development/LAYER-CATALOGUE.md': 'Document the actual graph-review bridge, current fences and connection ownership.',
    'docs/development/TELEMETRY.md': 'Document safe operation/stage/correlation/elapsed/cause records without private values.',
    'scripts/implementation/probe_postal_import.py': 'Extend the existing owned native fixture with derived parent inputs and a distinct actual-source case.',
    'scripts/graphupgrade/probe.py': 'Require the catalogue bridge inventory in the existing native graph suite.',
    'internal/ingestion/postal_native_integration_test.go': 'Retain all existing assertions; add actual selected-source provenance/geometry/isolation and capture diagnostics separately.',
    'cmd/maps-postal-import/main.go': 'Add explicit derivative validation without changing the default; emit safe correlated failure diagnostics.',
    'cmd/maps-postal-import/main_test.go': 'Extend existing safe-rejection assertions to structured diagnostic privacy.'}
for owner in OWNERS:
    for name in ['plan.md', 'checklist.md', 'validation.md', 'implementation.md']:
        REVIEW['phased-plan/'+owner+'/'+name] = 'Record actual scoped work, preflight, commands and remaining gates without changing original scenario acceptance.'
REVIEW['internal/graphupgrade/native_integration_test.go'] = 'Extend the existing queue fixture with the actual catalogue consumer, adversarial/replay/lock checks and exact catalogue restart snapshot.'


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    temporary = p.with_name(p.name+'.pending')
    temporary.write_text(json.dumps(value, indent=2)+'\n')
    os.replace(temporary, p)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['baseline', 'postal', 'upgrade', 'shared', 'preservation']:
        ap.add_argument('--'+name, type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    base = a.baseline.resolve()
    before = json.loads((base/'baseline.json').read_text())
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/P12/postal-catalogue-recording'/rid
    out.mkdir(parents=True)
    (out/'recorder.py.snapshot').write_bytes(Path(__file__).read_bytes())
    files = ObservedFiles(ROOT)
    inputs, artifacts, reports, changed, pending, proofs = {}, {}, {}, {}, [], {}
    errors = []
    document_continuations={}
    started = time.monotonic()

    def rel(p): return str(p.resolve().relative_to(ROOT))

    def artifact(p, want=None):
        name = rel(p)
        h = files.sha(name)
        if want is not None and want != h: raise ValueError('artifact_drift:'+name)
        artifacts[name] = h

    def accept(p):
        p = p.resolve()
        name = rel(p)
        if name in reports: return reports[name]
        d = json.loads(p.read_text())
        if d.get('errors') or not (d.get('status') == 'passed' or d.get('passed') is True or str(d.get('outcome', '')).startswith('passed_')):
            raise ValueError('unpassed_report:'+name)
        reports[name] = d
        artifact(p)
        for n, h in d.get('inputs_sha256', {}).items():
            current=files.sha(n)
            if current != h:
                if not (n.endswith('.md') and n in REVIEW and before['inputs_sha256'].get(n)==h):
                    raise ValueError('current_source_drift:'+n)
                snapshot=base/'sources'/(n+'.snapshot')
                artifact(snapshot,h)
                document_continuations[n]=dict(before=h,after=current,snapshot=rel(snapshot),review=REVIEW[n],historical_report=name,runtime_reexecuted=False)
            if n in inputs and inputs[n] != current:raise ValueError('mixed_source_closure:'+n)
            inputs[n] = current
        for n, h in d.get('artifacts_sha256', {}).items(): artifact(p.parent/n, h)
        for n, h in d.get('native_files_sha256', {}).items(): artifact(ROOT/n, h)
        runtime = ROOT/d['runtime_directory'] if 'runtime_directory' in d else ROOT/'.tools/P04/postal-import'/p.parent.name
        for n, h in d.get('binary_sha256', {}).items(): artifact(ROOT/n if n.startswith('.tools/') else runtime/n, h)
        for n, h in d.get('fixture_sha256', {}).items(): artifact(runtime/'fixtures'/n, h)
        for child in d.get('reports', {}).values(): accept(ROOT/child)
        if d.get('ci_evidence'): accept(ROOT/d['ci_evidence'])
        return d

    try:
        # Refuse stale reports before any canonical or coordination write.
        postal, upgrade, shared, preservation = [accept(p) for p in [a.postal, a.upgrade, a.shared, a.preservation]]
        if postal['independent_oracle']['offices'] != 81 or postal['independent_oracle']['boundaries'] != 9 or postal['sample_reuse']['held_sources_parsed']:
            raise ValueError('incomplete_selected_source_oracle')
        native = reports[postal['reports']['native_postal']]
        if len(native['cases_passed']) != 11 or 'SelectedActualSourceCandidate' not in native['cases_passed']:
            raise ValueError('incomplete_postal_inventory')
        if len(upgrade['integration_cases_passed']) != 18 or 'CatalogueConsumesActualReviewedQueue' not in upgrade['integration_cases_passed'] or not upgrade['restart_recovery_passed'] or not upgrade['native_restart_and_source_retirement_passed']:
            raise ValueError('incomplete_graph_catalogue_inventory')
        old = re.search(r'catalogue_bridge_before_restart_sha256=([a-f0-9]{64})', (a.upgrade.parent/'native-integration.stdout').read_text())
        new = re.search(r'catalogue_bridge_after_restart_sha256=([a-f0-9]{64})', (a.upgrade.parent/'native-restart-recovery.stdout').read_text())
        if old is None or new is None or old[1] != new[1]: raise ValueError('catalogue_restart_hash_mismatch')
        if set(shared['reports']) != {'ci', 'lifecycle', 'packaging'}: raise ValueError('wrong_shared_selection')
        for name, count in [('lifecycle', 8), ('packaging', 5)]:
            if len(reports[shared['reports'][name]]['cases_passed']) != count: raise ValueError('incomplete_shared_inventory')
        if len(preservation['files']) != 18 or any(not x['preserved'] for x in preservation['files']): raise ValueError('source_preservation_failed')
        state, cp, tracker = [json.loads((ROOT/n).read_text()) for n in ['execution/STATE.json', 'execution/CHECKPOINT.json', 'docs/implementation-plan/PLAN-TRACKER.json']]
        for n, d in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
            if d != json.loads((base/'sources'/(n+'.snapshot')).read_text()): raise ValueError('concurrent_coordination_drift')
        for n, want in before['inputs_sha256'].items():
            current = files.sha(n)
            if current == want: continue
            if n not in REVIEW: raise ValueError('unreviewed_source_delta:'+n)
            snapshot = base/'sources'/(n+'.snapshot')
            artifact(snapshot, want)
            diff = out/'diffs'/(n+'.diff')
            diff.parent.mkdir(parents=True, exist_ok=True)
            diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True), (ROOT/n).read_text().splitlines(True), fromfile=n+' before', tofile=n+' after')))
            artifact(diff)
            changed[n] = dict(before=want, after=current, snapshot=rel(snapshot), diff=rel(diff), review=REVIEW[n])
        # New sources and current documentation also belong to the continuation.
        extra = [Path(__file__), ROOT/'docs/development/POSTAL-SOURCE.md']
        extra += [ROOT/n for n in REVIEW if (ROOT/n).is_file()]
        for p in extra: inputs[rel(p)] = files.sha(rel(p))
        artifact(base/'baseline.json')
        # Preserve all retained first/partial/failed runs as historical evidence.
        for folder in ['evidence/P12/review-source-development', 'evidence/P04/postal-source-runs',
                       'evidence/P04/postal-import-runs', 'evidence/P13/rebinding-native', 'evidence/maintenance/cleanup-runs']:
            for p in (ROOT/folder).rglob('*'):
                if p.is_file() and p.relative_to(ROOT/folder).parts[0] >= before['run_id']: artifact(p)
        for p in (ROOT/'evidence/P12/postal-catalogue-recording').rglob('*'):
            if p.is_file() and out not in p.parents:artifact(p)
        owned = {'P04-W02', 'P12-W04', 'P13-W04'}
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row): continue
                name = row['evidence_path']
                if files.sha(name) != before['proofs_sha256'][name]: raise ValueError('concurrent_canonical_drift:'+name)
                m = copy.deepcopy(json.loads((ROOT/name).read_text()))
                delta = {}
                for n, want in list(m['inputs_sha256'].items()):
                    if files.sha(n) == want: continue
                    if n not in changed or changed[n]['before'] != want: raise ValueError('unreviewed_proof_delta:'+n)
                    m['inputs_sha256'][n] = changed[n]['after']
                    delta[n] = changed[n]
                relocated = []
                for entry in m['artifacts']:
                    n, want = entry['path'], entry['sha256']
                    if n in before['proofs_sha256']:
                        snapshot = base/'proofs'/(n+'.snapshot')
                        artifact(snapshot, want)
                        entry['path'] = rel(snapshot)
                        relocated.append(n)
                    elif n in delta and delta[n]['before'] == want:
                        entry['path'] = delta[n]['snapshot']
                        relocated.append(n)
                if not delta and not relocated and wid not in owned:
                    proofs[wid] = (group, row, m)
                    continue
                previous = base/'proofs'/(name+'.snapshot')
                artifact(previous, before['proofs_sha256'][name])
                receipt = out/(wid+'.json')
                write(receipt, dict(scope=HISTORY, previous_manifest=rel(previous), source_changes=delta, artifact_relocations=relocated, historical_commands_reexecuted=False))
                m['finished_at_utc'] = now
                m['limitations'].append(HISTORY)
                m['inputs_sha256'][rel(Path(__file__))] = files.sha(rel(Path(__file__)))
                m['artifacts'] += [dict(path=rel(previous), sha256=files.sha(rel(previous))), dict(path=rel(receipt), sha256=files.sha(rel(receipt)))]
                if wid in owned:
                    m['scope'] += ' Current independent continuation: '+SCOPE
                    m['limitations'].append(SCOPE)
                    m['inputs_sha256'].update(inputs)
                    m['artifacts'] += [dict(path=n, sha256=h) for n, h in artifacts.items()]
                m['artifacts'] = list({x['path']: x for x in m['artifacts']}.values())
                row['input_sha256'] = m['inputs_sha256']
                if row.get('maps_implementation'): row['maps_implementation']['evidence_path'] = name
                pending.append((ROOT/name, m))
                proofs[wid] = (group, row, m)
        # Audit every complete prospective closure before publication.
        stage_event(out, rid, 'canonical_prewrite', 'started', operation='postal_catalogue_recording')
        for wid, (group, row, m) in proofs.items():
            if issues := audit_manifest(files, m)+record_errors(group, row, m): raise ValueError(wid+':'+str(issues))
        if issues := files.stable_errors(): raise ValueError(str(issues))
        if len(proofs) != 150: raise ValueError('canonical_inventory_changed')
        continuation = dict(status='verified', scope=SCOPE, postal=rel(a.postal), upgrade=rel(a.upgrade), shared=rel(a.shared),
                            preservation=rel(a.preservation), receipt=rel(out/'report.json'))
        for d in [state, cp]: d['postal_source_catalogue_review'] = continuation
        for row in tracker['work_packages']:
            if row['id'] in owned:
                row.setdefault('continuations', {})['postal_source_catalogue_review'] = dict(scope=SCOPE, evidence_path=row['evidence_target'])
        if a.apply:
            for path, m in pending: write(path, m)
            for n, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]: write(ROOT/n, value)
        stage_event(out, rid, 'canonical_prewrite', 'completed', operation='postal_catalogue_recording', proofs_checked=len(proofs))
    except Exception as error:
        errors.append(type(error).__name__+': '+str(error))
    result = dict(status='failed' if errors else 'passed' if a.apply else 'prepared_without_writes', errors=errors, scope=SCOPE,
                  canonical_proofs=len(proofs), continued_proofs=len(pending), applied=a.apply and not errors,
                  source_review=changed, document_continuations=document_continuations, reports=list(reports), inputs_sha256=inputs, command=[sys.executable, *sys.argv],
                  elapsed_seconds=time.monotonic()-started, production_ready=False,
                  artifacts_sha256={str(p.relative_to(out)): files.sha(rel(p)) for p in out.rglob('*') if p.is_file() and p.name != 'report.json'})
    write(out/'report.json', result)
    print(json.dumps(dict(status=result['status'], report=rel(out/'report.json'), canonical_proofs=len(proofs), continued_proofs=len(pending), errors=errors)), flush=True)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
