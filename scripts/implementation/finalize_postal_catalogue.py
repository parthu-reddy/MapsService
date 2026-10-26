#!/usr/bin/env python3
"""Final scoped checks for the selected-source and catalogue review continuation."""
from pathlib import Path
import argparse
import datetime as dt
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/dev'), str(ROOT/'scripts/testing'), str(ROOT/'scripts/implementation')]
from owned_process import run as owned_run
from audit_prerequisites import ObservedFiles
from review_maps_core import audit_manifest, record_errors, supported
from fixture_diagnostics import stage_event


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record', type=Path, required=True)
    ap.add_argument('--baseline', type=Path, required=True)
    a = ap.parse_args()
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/P12/postal-catalogue-final'/rid
    out.mkdir(parents=True)
    files = ObservedFiles(ROOT)
    commands, errors, proofs, preserved = [], [], {}, {}
    started = time.monotonic()
    inputs = {str(Path(__file__).relative_to(ROOT)): files.sha(str(Path(__file__).relative_to(ROOT)))}

    def rel(p): return str(p.resolve().relative_to(ROOT))

    def call(stage, argv):
        stage_event(out, rid, stage, 'started', operation='postal_catalogue_final')
        clock = time.monotonic()
        p = owned_run(argv, cwd=ROOT, timeout=240, grace=15)
        (out/(stage+'.stdout')).write_text(p.stdout)
        (out/(stage+'.stderr')).write_text(p.stderr)
        commands.append(dict(stage=stage, argv=argv, exit_code=p.returncode, elapsed_seconds=time.monotonic()-clock))
        stage_event(out, rid, stage, 'completed', operation='postal_catalogue_final', exit_code=p.returncode, elapsed_seconds=time.monotonic()-clock,
                    error_kind='none' if p.returncode == 0 else 'command_failed')
        if p.returncode: errors.append(stage+'_failed')

    try:
        record = json.loads(a.record.read_text())
        if record['status'] != 'passed' or record['canonical_proofs'] != 150 or not record['applied']:
            raise ValueError('unpassed_recording')
        inputs[rel(a.record)] = files.sha(rel(a.record))
        for name, want in record['inputs_sha256'].items():
            if files.sha(name) != want: raise ValueError('recorded_source_drift:'+name)
            inputs[name] = want
        for name, want in record['artifacts_sha256'].items():
            if files.sha(rel(a.record.parent/name)) != want: raise ValueError('recorded_artifact_drift')
        state = json.loads((ROOT/'execution/STATE.json').read_text())
        cp = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
        final_path = rel(out/'report.json')
        for name, value in [('execution/STATE.json', state), ('execution/CHECKPOINT.json', cp)]:
            value['postal_source_catalogue_review_final_evidence'] = final_path
            (ROOT/name).write_text(json.dumps(value, indent=2)+'\n')
        for stage, argv in [
            ('tooling-syntax', ['python3', '-m', 'py_compile', 'scripts/implementation/record_postal_catalogue.py', 'scripts/implementation/finalize_postal_catalogue.py', 'scripts/implementation/probe_postal_source.py']),
            ('coverage', ['python3', 'phased-plan/tools/build_scenario_coverage.py']),
            ('plan', ['python3', 'phased-plan/tools/validate_plan.py', '--write-report']),
            ('contracts', ['make', 'contracts-check']),
            ('contract-tests', ['make', 'contracts-test']),
            ('execution', ['python3', 'tools/validate_execution.py', '--write-report']),
            ('repository', ['python3', 'scripts/dev/repository_guard.py']),
            ('doctor', ['make', 'doctor'])]: call(stage, argv)
        stage_event(out, rid, 'complete_canonical_closure', 'started', operation='postal_catalogue_final')
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row): continue
                manifest = json.loads((ROOT/row['evidence_path']).read_text())
                issues = audit_manifest(files, manifest)+record_errors(group, row, manifest)
                if manifest['id'] != wid: issues.append('manifest_id_mismatch')
                proofs[wid] = dict(path=row['evidence_path'], status='failed' if issues else 'passed')
                errors.extend(wid+':'+x for x in issues)
                if len(proofs) % 25 == 0:
                    stage_event(out, rid, 'complete_canonical_closure', 'progress', operation='postal_catalogue_final', proofs_checked=len(proofs))
        before = json.loads((a.baseline/'baseline.json').read_text())
        oldstate = json.loads((a.baseline/'sources/execution/STATE.json.snapshot').read_text())
        oldcp = json.loads((a.baseline/'sources/execution/CHECKPOINT.json.snapshot').read_text())
        oldtracker = json.loads((a.baseline/'sources/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text())
        tracker = json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        statuses = lambda s: {group: {k: v['status'] for k, v in s[group].items()} for group in ['work_packages', 'scenarios']}
        preserved = dict(original_statuses=statuses(state) == statuses(oldstate),
                         original_dependencies_and_statuses={w['id']: (w['status'], w['dependencies']) for w in tracker['work_packages']} == {w['id']: (w['status'], w['dependencies']) for w in oldtracker['work_packages']},
                         active_resources=cp['active_resources'] == oldcp['active_resources'], active_release=cp['active_release'] == oldcp['active_release'],
                         maps_priority=state['execution_priority'] == oldstate['execution_priority'], production_ready=state['production_ready'] is False,
                         canonical_inventory=len(proofs) == len(before['proofs_sha256']) == 150,
                         original_proofs=all(files.sha(rel(a.baseline/'proofs'/(n+'.snapshot'))) == h for n, h in before['proofs_sha256'].items()),
                         original_documents=all(files.sha(n) == before['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']),
                         no_early_unit_lessons=all(not (ROOT/'phased-plan'/owner/'mistakes_and_improvements.md').exists() for owner in ['03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality', '03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback', '04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration']))
        for name, ok in preserved.items():
            if not ok: errors.append('preservation_failed:'+name)
        if issues := files.stable_errors(): errors.extend(issues)
        stage_event(out, rid, 'complete_canonical_closure', 'completed', operation='postal_catalogue_final', proofs_checked=len(proofs))
    except Exception as error:
        errors.append(type(error).__name__+': '+str(error))
    result = dict(status='failed' if errors else 'passed', errors=errors, commands=commands, canonical_proofs=len(proofs), proofs=proofs,
                  preserved=preserved, inputs_sha256=inputs, elapsed_seconds=time.monotonic()-started, production_ready=False,
                  scope='Final scoped selected-source/catalogue integration integrity and metadata gates. Application/native results retain their declared evidence scope; original/source/national/India/authenticated/operator/device/production/whole-unit gates remain open.',
                  artifacts_sha256={str(p.relative_to(out)): files.sha(rel(p)) for p in out.rglob('*') if p.is_file() and p.name != 'report.json'})
    (out/'report.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(status=result['status'], report=rel(out/'report.json'), canonical_proofs=len(proofs), errors=errors)), flush=True)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
