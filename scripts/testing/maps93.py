#!/usr/bin/env python3
"""One serial local verification campaign for the frozen 93-row Maps queue.

Original acceptance remains separate from local engineering. No data admission,
Java integration, remote load, provisioning or scenario promotion is performed.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0, str(ROOT / 'scripts/testing'))
from acceptance_batch import check as check_batch, read as read_batch

# Existing owners retain native/browser fixtures, isolation, pinning, cleanup and
# failure artifacts. Shared CI is run once, after all product/test edits settle.
SUITES = {
    'models': (['node', '--test', *[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/map').glob('*.test.mjs'))]], 120),
    'national-models': ([str(ROOT/'.tools/pyosmium/bin/python'), '-m', 'unittest', 'discover', '-s', 'tests/national', '-v'], 30),
    'releases': ([sys.executable, 'scripts/releases/probe.py'], 360),
    'pools': ([sys.executable, 'scripts/releasepool/native.py'], 240),
    'map-root': ([sys.executable, 'scripts/mapexperience/probe.py'], 900),
    'map-subpath': ([sys.executable, 'scripts/mapexperience/probe.py', '--base', '/maps-service/'], 900),
    'workflow-root': ([sys.executable, 'scripts/workflows/probe.py'], 900),
    'workflow-subpath': ([sys.executable, 'scripts/workflows/probe.py', '--base', '/maps-service/'], 900),
    'overlays-root': ([sys.executable, 'scripts/areasaved/probe.py', '--private-overlays'], 600),
    'overlays-subpath': ([sys.executable, 'scripts/areasaved/probe.py', '--private-overlays', '--base', '/maps-service/'], 600),
    'country-workspace': ([sys.executable, 'scripts/regional/verify.py', '--stage', 'browser-root', '--stage', 'browser-subpath'], 600),
    'ci': ([sys.executable, 'scripts/dev/ci.py'], 900),
    'contracts': (['make', 'contracts-test', 'contracts-check', 'doctor'], 180),
}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def delivery_preflight(root, plan_name, engineering_reason=None):
    if engineering_reason is not None:
        if not engineering_reason.strip():
            raise ValueError('engineering-only selection requires a concrete reason')
        return dict(status='engineering_only', batch_complete=False,
                    reason=engineering_reason, targets=[])
    result, _ = check_batch(root, read_batch(root, plan_name))
    return result


def campaign_selection(selected, all_reason, run):
    if all_reason is not None and not all_reason.strip():
        raise ValueError('full campaign requires a concrete risk/acceptance reason')
    if run and not selected and all_reason is None:
        raise ValueError('select affected --suite values or explicit --all-suites REASON')
    return selected or list(SUITES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue', type=Path, required=True, help='immutable maps93-baseline.json')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--archive-report',type=Path,default=Path('evidence/P06/archive-runs/20261027T075945.870167Z/build-a/report.json'))
    parser.add_argument('--workflow-grep',help='explicit affected workflow browser selection')
    parser.add_argument('--map-grep',help='explicit affected map browser selection after a retained failure')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--suite', action='append', choices=SUITES, help='affected required suite; repeat for distinct risks')
    selection.add_argument('--all-suites', metavar='REASON', help='explicit required full campaign with risk/acceptance reason')
    delivery = parser.add_mutually_exclusive_group()
    delivery.add_argument('--batch-plan', default='execution/CURRENT-BATCH.json', help='original acceptance procedure delivery targets')
    delivery.add_argument('--engineering-only', metavar='REASON', help='explicit investigation/retry only; never completes delivery targets')
    args = parser.parse_args()
    started = time.monotonic()
    run_id = secrets.token_hex(16)
    stage = 'suite_selection'
    try:
        selected = campaign_selection(args.suite, args.all_suites, args.run)
        stage = 'acceptance_target'
        batch = delivery_preflight(ROOT, args.batch_plan, args.engineering_only)
    except (ValueError, KeyError, TypeError, OSError):
        print(json.dumps(dict(status='refused', batch_complete=False, operation='maps93_preflight',
                              stage=stage, run_id=run_id, duration_seconds=time.monotonic()-started,
                              error_kind='invalid_delivery_selection')))
        return 1
    queue = args.queue.resolve()
    queue.relative_to(ROOT/'evidence/acceptance')
    frozen = json.loads(queue.read_text())
    rows = frozen['rows']
    ids = [r['scenario_id'] for r in rows]
    if len(ids) != 93 or len(set(ids)) != 93 or any(r['group']=='java_combined' for r in rows):
        raise ValueError('expected_exact_frozen_93_maps_rows')
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/acceptance/maps93'/stamp
    out.mkdir(parents=True)
    archive=args.archive_report.resolve()
    archive.relative_to(ROOT/'evidence/P06/archive-runs')
    receipt=json.loads(archive.read_text())
    archive_file=archive.parent/'archive/basemap.mbtiles'
    if receipt.get('status')!='passed' or digest(archive_file)!=receipt['archive']['sha256'] or any(digest(ROOT/n)!=h for n,h in receipt['inputs_sha256'].items()):
        raise ValueError('stale_or_changed_archive_prerequisite')
    commands={s:(SUITES[s][0]+(['--grep',args.workflow_grep] if s.startswith('workflow-') and args.workflow_grep else [])+(['--grep',args.map_grep] if s.startswith('map-') and args.map_grep else [])+(['--archive-report',str(archive)] if s.startswith(('map-','workflow-','overlays-')) else []),SUITES[s][1]) for s in selected}
    (out/'maps93.py.snapshot').write_bytes(Path(__file__).read_bytes())
    if len(set(selected)) != len(selected):
        raise ValueError('duplicate_suite')
    plan = dict(scope='Local engineering verification only; original scenario prerequisites remain mandatory',
                delivery=batch, full_campaign_reason=args.all_suites,
                queue_path=str(queue.relative_to(ROOT)), queue_sha256=digest(queue),
                archive_report=str(archive.relative_to(ROOT)),archive_sha256=receipt['archive']['sha256'],
                scenarios=rows, scenario_count=93, selection=selected,
                commands=[dict(suite=s,argv=commands[s][0],timeout_seconds=commands[s][1]) for s in selected],
                concurrency=1, automatic_retries=False, production_ready=False,
                expected_runtime='Unmeasured full combination; prior owning native suites ~20-35s each, browser campaigns several minutes. All waits remain cancellable.',
                acceptance_gates=['admitted sources and DEM','Java/session combined boundaries','approved staging workload and resource envelope','actual eight-hour soak','backup/PITR/failover and canary','final security/privacy/operator reviews'],
                reuse='Existing helpers, native output and pinned archives are reused by owning runners with their exact input/artifact guards; no unchanged application result is relabelled current.')
    (out/'preflight.json').write_text(json.dumps(plan,indent=2)+'\n')
    if not args.run:
        print(json.dumps(dict(status='planned',report=str((out/'preflight.json').relative_to(ROOT)),scenario_count=93)))
        return 0
    install_cancellation()
    report = dict(status='running',scope=plan['scope'],queue_sha256=plan['queue_sha256'],
                  delivery=batch, batch_complete=False,
                  selection=selected,commands=[],local_checks_passed=False,
                  scenario_passes_added=0,original_acceptance_complete=False,production_ready=False,
                  inputs_sha256={str(Path(__file__).relative_to(ROOT)):digest(Path(__file__)),str(queue.relative_to(ROOT)):digest(queue),str(archive.relative_to(ROOT)):digest(archive),str(archive_file.relative_to(ROOT)):digest(archive_file)},
                  started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    controls = [ROOT/'scripts/testing/acceptance_batch.py']
    if args.engineering_only is None:
        contract = read_batch(ROOT, args.batch_plan)
        controls += [ROOT/args.batch_plan, ROOT/contract['ledger_path'], ROOT/contract['tracker_path'], ROOT/contract['baseline_ledger']['path']]
    for control in controls:
        relative = str(control.relative_to(ROOT))
        snapshot = out/'control-inputs'/(relative+'.snapshot')
        snapshot.parent.mkdir(parents=True,exist_ok=True)
        snapshot.write_bytes(control.read_bytes())
        report['inputs_sha256'][str(snapshot.relative_to(ROOT))] = digest(snapshot)
    def save():
        report['artifacts_sha256']={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',
             GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'))
    try:
        for suite in selected:
            argv,timeout=commands[suite]
            at=time.monotonic()
            print(json.dumps(dict(stage='suite_started',suite=suite,report=str((out/'report.json').relative_to(ROOT)))),flush=True)
            with (out/(suite+'.stdout')).open('w') as stdout,(out/(suite+'.stderr')).open('w') as stderr:
                try:
                    result=owned_run(argv,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,timeout=timeout,grace=30)
                    code=result.returncode
                except subprocess.TimeoutExpired:
                    code=124
            report['commands'].append(dict(suite=suite,argv=argv,exit_code=code,elapsed_seconds=time.monotonic()-at))
            save()
            print(json.dumps(dict(stage='suite_finished',suite=suite,exit_code=code,elapsed_seconds=round(time.monotonic()-at,3))),flush=True)
            if code:
                report['stopped_after_failure']=suite
                break
        report['local_checks_passed']=len(report['commands'])==len(selected) and all(c['exit_code']==0 for c in report['commands'])
        report['status']='local_checks_passed_acceptance_unfinished' if report['local_checks_passed'] else 'local_checks_failed'
    finally:
        if report['status']=='running':report['status']='interrupted'
        report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        save()
    print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),scenario_passes_added=0,batch_complete=False,delivery_targets=[r['scenario_id'] for r in batch['targets']])),flush=True)
    return 0 if report['local_checks_passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
