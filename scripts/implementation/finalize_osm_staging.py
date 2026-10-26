#!/usr/bin/env python3
"""Verify regional inactive PostGIS staging recording, all canonical closures and unchanged original scope."""
from pathlib import Path
import argparse
import datetime as dt
import json
import sys
import time
import subprocess

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/testing'))
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from audit_prerequisites import ObservedFiles
from review_maps_core import audit_manifest, record_errors, supported
from owned_process import run as owned_run, install_cancellation
from fixture_diagnostics import stage_event


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline', type=Path, required=True)
    ap.add_argument('--preservation', type=Path, required=True)
    args = ap.parse_args()
    base = args.baseline.resolve()
    before = json.loads((base / 'baseline.json').read_text())
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P04/osm-staging-final-checks' / rid
    out.mkdir(parents=True)
    files, errors, commands, proofs, preserved = ObservedFiles(ROOT), [], [], {}, {}
    state = json.loads((ROOT / 'execution/STATE.json').read_text())
    cp = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
    state['osm_regional_staging_final_evidence'] = cp['osm_regional_staging_final_evidence'] = str((out / 'report.json').relative_to(ROOT))
    write(ROOT / 'execution/STATE.json', state)
    write(ROOT / 'execution/CHECKPOINT.json', cp)
    paths = [Path(__file__), ROOT / 'scripts/implementation/record_osm_staging.py', ROOT / 'execution/STATE.json', ROOT / 'execution/CHECKPOINT.json', ROOT / 'docs/implementation-plan/PLAN-TRACKER.json', ROOT / 'PROGRESS.md', ROOT / 'phased-plan/README.md', ROOT / 'docs/development/COMMON-PITFALLS.md', ROOT / 'docs/development/OSM-INPUTS.md', ROOT / 'docs/development/TELEMETRY.md', *list((ROOT / 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality').glob('*.md'))]
    inputs = {str(p.relative_to(ROOT)): files.sha(str(p.relative_to(ROOT))) for p in paths}
    install_cancellation()
    write(out / 'report.json', dict(status='running', errors=[], inputs_sha256=inputs))

    def call(name, argv):
        at = time.monotonic()
        stage_event(out, rid, name, 'started', operation='osm_staging_final_verification')
        try:
            result = owned_run(argv, cwd=ROOT, timeout=240, grace=30)
            stdout,stderr,code=result.stdout,result.stderr,result.returncode
        except subprocess.TimeoutExpired as exc:
            stdout,stderr,code=exc.stdout or '',exc.stderr or '',124
            stdout=stdout.decode() if isinstance(stdout,bytes) else stdout
            stderr=stderr.decode() if isinstance(stderr,bytes) else stderr
        (out / (name + '.stdout')).write_text(stdout)
        (out / (name + '.stderr')).write_text(stderr)
        commands.append(dict(name=name, argv=argv, exit_code=code, elapsed_seconds=time.monotonic()-at))
        stage_event(out, rid, name, 'completed', operation='osm_staging_final_verification', exit_code=code, elapsed_seconds=time.monotonic()-at, error_kind='none' if not code else 'deadline_exceeded' if code==124 else 'command_failed')
        if code:
            errors.append(name + ' failed; first output retained')

    try:
        if state['osm_regional_staging']['status'] != 'verified':
            raise ValueError('regional staging not recorded')
        for name, argv in [
            ('syntax', ['python3', '-m', 'py_compile', 'scripts/implementation/probe_osm_staging.py', 'scripts/implementation/preserve_ingestion_sources.py', 'scripts/implementation/record_osm_staging.py', 'scripts/implementation/finalize_osm_staging.py']),
            ('coverage', ['python3', 'phased-plan/tools/build_scenario_coverage.py']),
            ('plan', ['python3', 'phased-plan/tools/validate_plan.py', '--write-report']),
            ('contracts', ['make', 'contracts-check']),
            ('contract-tests', ['make', 'contracts-test']),
            ('execution', ['python3', 'tools/validate_execution.py', '--write-report']),
            ('repository', ['python3', 'scripts/dev/repository_guard.py']),
            ('doctor', ['make', 'doctor']),
        ]:
            call(name, argv)
        stage_event(out, rid, 'canonical_closures', 'started', operation='osm_staging_final_verification')
        for group in ['work_packages', 'scenarios']:
            for wid, row in state[group].items():
                if not supported(row):
                    continue
                name = row['evidence_path']
                m = json.loads((ROOT / name).read_text())
                issues = audit_manifest(files, m) + record_errors(group, row, m)
                if m['id'] != wid:
                    issues.append('Manifest ID mismatch')
                proofs[wid] = dict(path=name, sha256=files.sha(name), status='failed' if issues else 'passed')
                errors.extend(wid + ': ' + issue for issue in issues)
                if len(proofs) % 25 == 0:
                    stage_event(out, rid, 'canonical_closures', 'progress', operation='osm_staging_final_verification', proofs_checked=len(proofs))
        oldstate = json.loads((base / 'sources/execution/STATE.json.snapshot').read_text())
        oldcp = json.loads((base / 'sources/execution/CHECKPOINT.json.snapshot').read_text())
        oldtracker = json.loads((base / 'sources/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        receipt = json.loads(args.preservation.read_text())
        if receipt['status'] != 'passed' or not receipt['files'] or any(not row['preserved'] for row in receipt['files']):
            raise ValueError('unpassed source preservation receipt')
        inputs[str(args.preservation.resolve().relative_to(ROOT))] = files.sha(str(args.preservation.resolve().relative_to(ROOT)))
        preserved = dict(
            scenario_statuses={n:v['status'] for n,v in state['scenarios'].items()} == {n:v['status'] for n,v in oldstate['scenarios'].items()},
            work_statuses={n:v['status'] for n,v in state['work_packages'].items()} == {n:v['status'] for n,v in oldstate['work_packages'].items()},
            tracker_status_dependencies={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']} == {w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},
            active_release_resources=cp['active_release'] == oldcp['active_release'] and cp['active_resources'] == oldcp['active_resources'],
            maps_priority=state['execution_priority'] == oldstate['execution_priority'],
            original_sources=all(files.sha(n) == before['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']),
            application_services_browser_unchanged=all(files.sha(n) == h for n,h in before['inputs_sha256'].items() if n.startswith(('apps/web/', 'internal/')) and not n.startswith(('internal/ingestion/', 'internal/osmstaging/', 'internal/platform/database/'))),
            no_early_lessons=not (ROOT / 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/mistakes_and_improvements.md').exists(),
            production_not_ready=state['production_ready'] is False,
            uploaded_sources_preserved=all(files.sha(row['path']) == row['expected_sha256'] for row in receipt['files']),
        )
        if not all(preserved.values()):
            errors.append('Preservation failed: ' + str([n for n, ok in preserved.items() if not ok]))
        if unstable := files.stable_errors():
            errors.extend(unstable)
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    report = dict(status='failed' if errors else 'passed', errors=errors, commands=commands, preserved=preserved, canonical_proofs=len(proofs), proofs=proofs, inputs_sha256=inputs,
                  scope='Final regional inactive PostGIS staging verification and all supported proof closures. Original source/work/scenario/active-release scope retained. Resumable native build jobs, engine builds, national use/admission and production acceptance remain open.',
                  artifacts_sha256={str(p.relative_to(out)): files.sha(str(p.relative_to(ROOT))) for p in out.rglob('*') if p.is_file() and p != out / 'report.json'})
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=str((out / 'report.json').relative_to(ROOT)), canonical_proofs=len(proofs), errors=errors), indent=2))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
