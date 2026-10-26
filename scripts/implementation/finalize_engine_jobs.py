#!/usr/bin/env python3
"""Verify bounded native engine job recording, all canonical closures and unchanged original scope."""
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
    mode=ap.add_mutually_exclusive_group();mode.add_argument('--regional',action='store_true');mode.add_argument('--tiles',action='store_true');mode.add_argument('--combined',action='store_true')
    args = ap.parse_args()
    base = args.baseline.resolve()
    before = json.loads((base / 'baseline.json').read_text())
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / ('evidence/P04/search-scale-final-checks' if args.combined else 'evidence/P04/tile-job-final-checks' if args.tiles else 'evidence/P04/engine-regional-final-checks' if args.regional else 'evidence/P04/engine-job-final-checks') / rid
    out.mkdir(parents=True)
    files, errors, commands, proofs, preserved = ObservedFiles(ROOT), [], [], {}, {}
    state = json.loads((ROOT / 'execution/STATE.json').read_text())
    cp = json.loads((ROOT / 'execution/CHECKPOINT.json').read_text())
    key='native_search_scale_batch' if args.combined else 'native_tile_jobs' if args.tiles else 'native_engine_regional_batch' if args.regional else 'native_engine_jobs'
    state[key+'_final_evidence'] = cp[key+'_final_evidence'] = str((out / 'report.json').relative_to(ROOT))
    write(ROOT / 'execution/STATE.json', state)
    write(ROOT / 'execution/CHECKPOINT.json', cp)
    paths = [Path(__file__), ROOT / 'scripts/implementation/record_engine_jobs.py', ROOT / 'execution/STATE.json', ROOT / 'execution/CHECKPOINT.json', ROOT / 'docs/implementation-plan/PLAN-TRACKER.json', ROOT / 'PROGRESS.md', ROOT / 'phased-plan/README.md', ROOT / 'docs/development/COMMON-PITFALLS.md', ROOT / 'docs/development/NATIVE-ENGINE-JOBS.md', ROOT / 'docs/development/TELEMETRY.md', *list((ROOT / 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality').glob('*.md'))]
    if args.regional:paths += [ROOT/'scripts/implementation/engine_job_fixtures.py',ROOT/'scripts/implementation/probe_engine_jobs.py']
    if args.tiles:paths += [ROOT/n for n in ['scripts/implementation/probe_engine_jobs.py','scripts/implementation/tile_job_fixtures.py','scripts/basemap/oracle.py','scripts/basemap/probe.py']]
    if args.combined:paths += [ROOT/n for n in ['scripts/implementation/probe_engine_jobs.py','scripts/implementation/probe_search_jobs.py','scripts/implementation/probe_search_scale.py','scripts/implementation/scale_job_fixtures.py','scripts/searchindex/job-native.sh','scripts/searchindex/job-check.py']]
    inputs = {str(p.relative_to(ROOT)): files.sha(str(p.relative_to(ROOT))) for p in paths}
    install_cancellation()
    write(out / 'report.json', dict(status='running', errors=[], inputs_sha256=inputs))

    def call(name, argv):
        at = time.monotonic()
        stage_event(out, rid, name, 'started', operation='engine_job_final_verification')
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
        stage_event(out, rid, name, 'completed', operation='engine_job_final_verification', exit_code=code, elapsed_seconds=time.monotonic()-at, error_kind='none' if not code else 'deadline_exceeded' if code==124 else 'command_failed')
        if code:
            errors.append(name + ' failed; first output retained')

    try:
        if state[key]['status'] != 'verified':
            raise ValueError('native engine jobs not recorded')
        if args.combined:
            call('search-syntax',['python3','-m','py_compile','scripts/implementation/probe_search_jobs.py','scripts/implementation/probe_search_scale.py','scripts/implementation/scale_job_fixtures.py','scripts/searchindex/job-check.py'])
            call('native-recipe-syntax',['bash','-n','scripts/searchindex/job-native.sh'])
        for name, argv in [
            ('syntax', ['python3', '-m', 'py_compile', 'scripts/implementation/probe_engine_jobs.py', 'scripts/implementation/engine_job_fixtures.py', 'scripts/implementation/preserve_ingestion_sources.py', 'scripts/implementation/record_engine_jobs.py', 'scripts/implementation/finalize_engine_jobs.py', 'scripts/implementation/tile_job_fixtures.py', 'scripts/basemap/oracle.py', 'scripts/basemap/probe.py']),
            ('coverage', ['python3', 'phased-plan/tools/build_scenario_coverage.py']),
            ('plan', ['python3', 'phased-plan/tools/validate_plan.py', '--write-report']),
            ('contracts', ['make', 'contracts-check']),
            ('contract-tests', ['make', 'contracts-test']),
            ('execution', ['python3', 'tools/validate_execution.py', '--write-report']),
            ('repository', ['python3', 'scripts/dev/repository_guard.py']),
            ('doctor', ['make', 'doctor']),
        ]:
            call(name, argv)
        stage_event(out, rid, 'canonical_closures', 'started', operation='engine_job_final_verification')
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
                    stage_event(out, rid, 'canonical_closures', 'progress', operation='engine_job_final_verification', proofs_checked=len(proofs))
        oldstate = json.loads((base / 'sources/execution/STATE.json.snapshot').read_text())
        oldcp = json.loads((base / 'sources/execution/CHECKPOINT.json.snapshot').read_text())
        oldtracker = json.loads((base / 'sources/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text())
        tracker = json.loads((ROOT / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        receipt = json.loads(args.preservation.read_text())
        if receipt['status'] != 'passed' or not receipt['files'] or any(not row['preserved'] for row in receipt['files']):
            raise ValueError('unpassed source preservation receipt')
        inputs[str(args.preservation.resolve().relative_to(ROOT))] = files.sha(str(args.preservation.resolve().relative_to(ROOT)))
        existing_sources = {}
        for n in before['proofs_sha256']:
            old = json.loads((base/'proofs'/(n+'.snapshot')).read_text())
            for source,h in old['inputs_sha256'].items():
                if source.startswith(('apps/web/','internal/','cmd/')):
                    if source in existing_sources and existing_sources[source]!=h:
                        raise ValueError('inconsistent baseline application source '+source)
                    existing_sources[source]=h
        reviewed_sources={}
        if args.tiles or args.combined:
            recording=json.loads((ROOT/state[key]['recording']).read_text())
            current_native=json.loads((ROOT/state[key]['native']).read_text())
            for n,h in existing_sources.items():
                if files.sha(n)==h:continue
                delta=recording['source_review'].get(n,{})
                if delta.get('before')!=h or delta.get('after')!=files.sha(n) or current_native['inputs_sha256'].get(n)!=files.sha(n):raise ValueError('unreviewed existing application delta '+n)
                reviewed_sources[n]=files.sha(n)
        preserved = dict(
            scenario_statuses={n:v['status'] for n,v in state['scenarios'].items()} == {n:v['status'] for n,v in oldstate['scenarios'].items()},
            work_statuses={n:v['status'] for n,v in state['work_packages'].items()} == {n:v['status'] for n,v in oldstate['work_packages'].items()},
            tracker_status_dependencies={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']} == {w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},
            active_release_resources=cp['active_release'] == oldcp['active_release'] and cp['active_resources'] == oldcp['active_resources'],
            maps_priority=state['execution_priority'] == oldstate['execution_priority'],
            original_sources=all(files.sha(n) == before['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']),
            existing_application_inputs_unchanged=bool(existing_sources) and all(files.sha(n)==reviewed_sources.get(n,h) for n,h in existing_sources.items()),
            no_early_lessons=not (ROOT / 'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/mistakes_and_improvements.md').exists(),
            production_not_ready=state['production_ready'] is False,
            uploaded_sources_preserved=all(files.sha(row['path']) == row['expected_sha256'] for row in receipt['files']),
        )
        if args.tiles or args.combined:
            preserved['existing_application_inputs_reviewed']=preserved.pop('existing_application_inputs_unchanged')
        if not all(preserved.values()):
            errors.append('Preservation failed: ' + str([n for n, ok in preserved.items() if not ok]))
        if unstable := files.stable_errors():
            errors.extend(unstable)
    except Exception as exc:
        errors.append(type(exc).__name__ + ': ' + str(exc))
    report = dict(status='failed' if errors else 'passed', errors=errors, commands=commands, preserved=preserved, canonical_proofs=len(proofs), proofs=proofs, inputs_sha256=inputs, reviewed_application_sources=reviewed_sources,
                  scope='Final bounded native engine job verification and all supported proof closures. Original source/work/scenario/active-release scope retained. Regional-size builds, native tile/search jobs, national/source/operator/publication/India/device/production/whole-unit acceptance remain open.',
                  artifacts_sha256={str(p.relative_to(out)): files.sha(str(p.relative_to(ROOT))) for p in out.rglob('*') if p.is_file() and p != out / 'report.json'})
    if args.regional:report['scope']='Final four-item regional synthetic engine batch verification, all supported canonical closures and preservation. Native tile/search adapters, actual regional/national capacity, source/operator/publication/India/device/production/full original/whole-unit acceptance remain open.'
    if args.tiles:report['scope']='Final four-item inactive native tile batch, exact reviewed shared-runner continuation, all canonical closures and preserved original work/scenario/source scope. Search/larger builds, national/source/operator/publication/India/device/production/full original/whole-unit acceptance remain open.'
    if args.combined:report['scope']='Final combined search jobs and larger synthetic routing/tile/search batch: current shared gates, reviewed source continuations and all canonical closures. Actual regional/national capacity, source/cartographic/publication/India/operator/device/production/full original/whole-unit acceptance remain open.'
    write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=str((out / 'report.json').relative_to(ROOT)), canonical_proofs=len(proofs), errors=errors), indent=2))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
