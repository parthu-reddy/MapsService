#!/usr/bin/env python3
"""Record the reviewed 64-job client continuation without rewriting historical results."""
from pathlib import Path
import argparse
import copy
import datetime as dt
import difflib
import hashlib
import json
import os
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/testing'), str(ROOT/'scripts/implementation')]
from audit_prerequisites import ObservedFiles
from review_maps_core import audit_manifest, record_errors, supported
from fixture_diagnostics import stage_event

SCOPE = ('Reviewed 64 small jobs: 60 patch-preparation jobs integrated with primary-review corrections, '
         'J49/J64 resolved through the existing 19-digit discovery contract and safe context decode/identity diagnostics, '
         'J63 example/config correspondence verified and J62 already covered. Current model, synthetic rendered '
         'workspace root/subpath and shared CI/lifecycle/packaging checks are separate from historical native/browser '
         'results. No original scenario, full work package, source/India/device/operator/production or whole-unit acceptance.')
HISTORY = ('Exact previous manifest/source bytes, commands, results and limitations remain preserved. '
           'This reviewed client/document source continuation does not rerun or promote historical native/browser '
           'commands. Current bounded checks are recorded separately; original statuses/dependencies remain unchanged.')
OWNED = {'P13-W03', 'P06-W04', 'P07-W04', 'P09-W05', 'P11-W05', 'P12-W01', 'P12-W05'}
REVIEW = {name: 'Reviewed cumulative assertion/document patch; exact primary corrections are retained in the integration preflight and diff.' for name in [
    'tests/map/release.test.mjs', 'tests/map/postal.test.mjs', 'tests/map/discovery.test.mjs',
    'tests/map/directions.test.mjs', 'tests/map/model.test.mjs', 'tests/map/workflows.test.mjs',
    'tests/map/location.test.mjs', 'docs/development/README.md', 'docs/development/SEARCH-UI.md',
    'docs/development/DIRECTIONS.md', 'docs/testing/AUTOMATION.md', 'docs/development/POSTAL-EXPLORER.md']}
REVIEW.update({
    'apps/web/src/map/model.ts': 'Align public view source/tile IDs with the unchanged 19-digit discovery API/publicReference contract.',
    'apps/web/src/map/discovery.ts': 'Reject 20-digit OSM source IDs consistently with the unchanged discovery OpenAPI and Go query boundary.',
    'apps/web/src/map/release.ts': 'Log finite correlated context decode/identity failures, preserving original errors, callbacks, cancellation and first-pin behavior.',
    'docs/development/TELEMETRY.md': 'Document finite safe context failure stages without raw source data or exception text.',
    'docs/development/COMMON-PITFALLS.md': 'Retain the observed postal Node import-resolution failure and scoped resolver correction under CP-018.',
    'PROGRESS.md': 'Record this bounded reviewed continuation and remaining acceptance without overwriting history.',
    'phased-plan/README.md': 'Index the reviewed continuation without changing milestone or dependency status.'})
OWNER_IDS = {'OG04', 'OG06', 'OG07', 'OG09', 'OG11', 'OG14', 'OG15', 'OG24', 'OG25'}


class Refusal(Exception):
    def __init__(self, code, path=None):
        self.code, self.path = code, path


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name(path.name+'.pending')
    pending.write_text(json.dumps(value, indent=2)+'\n')
    os.replace(pending, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    run = a.run.resolve()
    run.relative_to(ROOT/'evidence/planning/small-agent-64-integration')
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = run/'recording'/rid
    out.mkdir(parents=True)
    (out/'recorder.py.snapshot').write_bytes(Path(__file__).read_bytes())
    files, accepted, inputs, artifacts, errors = ObservedFiles(ROOT), {}, {}, {}, []
    changed, pending, proofs = {}, [], {}
    start = time.monotonic()
    applied = []

    def rel(path): return str(path.resolve().relative_to(ROOT))
    def fail(code, path=None): raise Refusal(code, path)
    def artifact(path, expected=None):
        name = rel(path)
        digest = files.sha(name)
        if expected is not None and digest != expected: fail('artifact_drift', name)
        artifacts[name] = digest
        return digest
    def accept(path):
        name = rel(path)
        if name in accepted: return accepted[name]
        value = json.loads(path.read_text())
        if value.get('errors') or not (value.get('status') == 'passed' or value.get('passed') is True): fail('unpassed_current_report', name)
        accepted[name] = value
        artifact(path)
        for n, h in value.get('inputs_sha256', {}).items():
            if files.sha(n) != h or n in inputs and inputs[n] != h: fail('current_input_drift', n)
            inputs[n] = h
        for n, h in value.get('artifacts_sha256', {}).items(): artifact(path.parent/n, h)
        for child in value.get('reports', {}).values(): accept(ROOT/child)
        if value.get('ci_evidence'): accept(ROOT/value['ci_evidence'])
        return value
    def event(stage, status, **kw):
        if stage_event(out, rid, stage, status, operation='small_agent_jobs_recording', **kw): fail('diagnostic_sink_failed')

    try:
        event('current_checks', 'started')
        before = json.loads((run/'baseline.json').read_text())
        if before['status'] != 'passed' or len(before['proofs_sha256']) != 150: fail('invalid_baseline')
        checks = {}
        for stage in ['models-final', 'browser-root', 'browser-subpath', 'shared']:
            wrapper = accept(run/'checks'/stage/'report.json')
            if wrapper['exit_code'] != 0: fail('failed_wrapper', stage)
            if stage != 'models-final':
                raw = (run/'checks'/stage/'stdout').read_text()
                child = json.loads(raw[raw.rfind('\n{')+1:] if '\n{' in raw else raw)
                checks[stage] = accept(ROOT/child['evidence'])
        model_log = (run/'checks/models-final/stdout').read_text()
        if 'tests 43' not in model_log or 'pass 43' not in model_log or 'fail 0' not in model_log: fail('incomplete_model_inventory')
        for stage, base in [('browser-root', '/'), ('browser-subpath', '/maps-service/')]:
            value = checks[stage]
            if value['selection']['base'] != base or not value['selection']['workspace'] or set(value['selection']['projects']) != {'chromium-desktop', 'firefox-desktop'}: fail('wrong_browser_selection', stage)
            if value['stats']['expected'] != 4 or any(value['stats'].get(k) for k in ['skipped', 'unexpected', 'flaky']): fail('incomplete_browser_inventory', stage)
            if value['raw_ingress_credential_check']['public_credentials'] != 0: fail('public_credentials_observed', stage)
        if set(checks['shared']['reports']) != {'ci', 'lifecycle', 'packaging'}: fail('wrong_shared_selection')
        for name, count in [('lifecycle', 8), ('packaging', 5)]:
            value = accepted[checks['shared']['reports'][name]]
            if len(value['cases_passed']) != count: fail('incomplete_shared_inventory', name)
        event('current_checks', 'completed', reports=len(accepted))
        # Keep all first failures, submitted bytes and primary diffs immutable.
        for p in run.rglob('*'):
            if p.is_file() and out not in p.parents: artifact(p)
        state, cp, tracker = [json.loads((ROOT/n).read_text()) for n in ['execution/STATE.json', 'execution/CHECKPOINT.json', 'docs/implementation-plan/PLAN-TRACKER.json']]
        for n, current in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp), ('docs/implementation-plan/PLAN-TRACKER.json', tracker)]:
            if current != json.loads((run/'baseline/sources'/(n+'.snapshot')).read_text()): fail('coordination_drift', n)
        allowed = dict(REVIEW)
        for unit in tracker['implementation_units']:
            if unit['id'] in OWNER_IDS:
                for fn in ['implementation.md', 'checklist.md', 'validation.md']:
                    allowed[str(Path(unit['directory'])/fn)] = 'Record exact reviewed assertion coverage/results and limits; no original acceptance or scenario change.'
        for n, old in before['inputs_sha256'].items():
            current = files.sha(n)
            if current == old: continue
            if n not in allowed: fail('unreviewed_source_delta', n)
            snapshot = run/'baseline/sources'/(n+'.snapshot')
            artifact(snapshot, old)
            diff = out/'diffs'/(n+'.diff')
            diff.parent.mkdir(parents=True, exist_ok=True)
            diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True), (ROOT/n).read_text().splitlines(True), fromfile=n+' before', tofile=n+' after')))
            artifact(diff)
            changed[n] = dict(before=old, after=current, snapshot=rel(snapshot), diff=rel(diff), review=allowed[n])
        inputs.update({n: files.sha(n) for n in allowed if (ROOT/n).is_file()})
        inputs[rel(Path(__file__))] = files.sha(rel(Path(__file__)))
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row): continue
                name = row['evidence_path']
                if files.sha(name) != before['proofs_sha256'][name]: fail('canonical_drift', name)
                m = copy.deepcopy(json.loads((ROOT/name).read_text()))
                delta = {}
                for n, old in list(m['inputs_sha256'].items()):
                    if files.sha(n) == old: continue
                    if n not in changed or changed[n]['before'] != old: fail('unreviewed_manifest_delta', n)
                    m['inputs_sha256'][n] = changed[n]['after']
                    delta[n] = changed[n]
                relocated = []
                for entry in m['artifacts']:
                    n, old = entry['path'], entry['sha256']
                    if n in before['proofs_sha256']:
                        snapshot = run/'baseline/proofs'/(n+'.snapshot')
                        artifact(snapshot, old)
                        entry['path'] = rel(snapshot)
                        relocated.append(n)
                    elif n in changed and changed[n]['before'] == old:
                        entry['path'] = changed[n]['snapshot']
                        relocated.append(n)
                if delta or relocated or wid in OWNED:
                    previous = run/'baseline/proofs'/(name+'.snapshot')
                    artifact(previous, before['proofs_sha256'][name])
                    receipt = out/(wid+'.json')
                    write(receipt, dict(scope=HISTORY, previous_manifest=rel(previous), source_changes=delta, artifact_relocations=relocated, historical_commands_reexecuted=False))
                    m['limitations'].append(HISTORY)
                    m['inputs_sha256'][rel(Path(__file__))] = files.sha(rel(Path(__file__)))
                    m['artifacts'] += [dict(path=rel(previous), sha256=files.sha(rel(previous))), dict(path=rel(receipt), sha256=files.sha(rel(receipt)))]
                    if wid in OWNED:
                        m['scope'] += ' Current independent continuation: '+SCOPE
                        m['limitations'].append(SCOPE)
                        m['inputs_sha256'].update(inputs)
                        m['artifacts'] += [dict(path=n, sha256=h) for n, h in artifacts.items()]
                    m['artifacts'] = list({x['path']: x for x in m['artifacts']}.values())
                    row['input_sha256'] = m['inputs_sha256']
                    pending.append((ROOT/name, m))
                proofs[wid] = (group, row, m)
        event('prospective_closure', 'started')
        for wid, (group, row, manifest) in proofs.items():
            if audit_manifest(files, manifest) or record_errors(group, row, manifest): fail('invalid_prospective_closure', wid)
        if len(proofs) != 150 or files.stable_errors(): fail('unstable_or_incomplete_closure')
        event('prospective_closure', 'completed', proofs_checked=len(proofs))
        continuation = dict(status='verified_in_scope', scope=SCOPE, receipt=rel(out/'report.json'), models=rel(run/'checks/models-final/report.json'),
                            root=rel(run/'checks/browser-root/report.json'), subpath=rel(run/'checks/browser-subpath/report.json'), shared=rel(run/'checks/shared/report.json'))
        for value in [state, cp]: value['small_agent_64_integration'] = continuation
        if a.apply:
            # Every previous byte is snapshotted. Journal the bounded multi-file write;
            # no atomic transaction spanning all filesystem files is claimed.
            for path, value in pending+[(ROOT/'execution/STATE.json', state), (ROOT/'execution/CHECKPOINT.json', cp)]:
                write(path, value)
                applied.append(rel(path))
                write(out/'write-journal.json', dict(applied=applied))
    except Refusal as error:
        errors.append(dict(code=error.code, path=error.path))
        stage_event(out, rid, 'recording', 'failed', operation='small_agent_jobs_recording', error_kind='verification_refused', elapsed_seconds=time.monotonic()-start)
    except Exception as error:
        errors.append(dict(code='unexpected_failure', error_type=type(error).__name__))
        stage_event(out, rid, 'recording', 'failed', operation='small_agent_jobs_recording', error_kind='unexpected_failure', elapsed_seconds=time.monotonic()-start)
    result = dict(status='failed' if errors else 'passed' if a.apply else 'prepared_without_writes', errors=errors, canonical_proofs=len(proofs), continued_proofs=len(pending),
                  applied=a.apply and not errors, applied_paths=applied, scope=SCOPE, source_review=changed, reports=list(accepted), inputs_sha256=inputs,
                  elapsed_seconds=time.monotonic()-start, command=[sys.executable, *sys.argv], production_ready=False,
                  artifacts_sha256={str(p.relative_to(out)): files.sha(rel(p)) for p in out.rglob('*') if p.is_file() and p.name != 'report.json'})
    write(out/'report.json', result)
    print(json.dumps(dict(status=result['status'], report=rel(out/'report.json'), canonical_proofs=len(proofs), continued_proofs=len(pending), errors=errors)), flush=True)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
