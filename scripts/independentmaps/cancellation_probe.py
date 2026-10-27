#!/usr/bin/env python3
"""Verify real TERM cleanup of the independent client without feature acceptance."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, signal, subprocess, sys, time

ROOT=Path(__file__).resolve().parents[2]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--archive-report',type=Path,required=True);a=parser.parse_args()
    started=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P06/independent-cancellation'/stamp;run.mkdir(parents=True)
    roots=ROOT/'evidence/P06/independent-runs';prior=set(roots.iterdir());errors=[];child=None;fixture=None
    inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/independentmaps/probe.py',ROOT/'scripts/dev/owned_process.py']}
    def docker(*args):return subprocess.check_output(['docker',*args],cwd=ROOT,text=True,timeout=15).splitlines()
    before=docker('ps','--all','--quiet','--no-trunc')
    try:
        argv=[sys.executable,'scripts/independentmaps/probe.py','--archive-report',str(a.archive_report),'--project','chromium-desktop','--grep','bounded viewport']
        with (run/'fixture.stdout').open('w') as out,(run/'fixture.stderr').open('w') as err:
            child=subprocess.Popen(argv,cwd=ROOT,stdout=out,stderr=err,start_new_session=True)
            deadline=time.monotonic()+120
            while time.monotonic()<deadline:
                created=set(roots.iterdir())-prior
                if len(created)==1:fixture=created.pop()
                if fixture and (fixture/'browser.stdout').is_file() and 'Running 1 test' in (fixture/'browser.stdout').read_text():break
                if child.poll() is not None:raise ValueError('fixture_exited_before_browser_barrier')
                time.sleep(.1)
            else:raise ValueError('browser_barrier_deadline')
            child.send_signal(signal.SIGTERM);child.wait(timeout=45)
        if child.returncode==0:raise ValueError('cancelled_fixture_falsely_passed')
        report=json.loads((fixture/'report.json').read_text())
        if report['status']!='failed' or not any('cancelled by signal' in e for e in report['errors']):raise ValueError('missing_cancellation_outcome')
        label='mapsservice.independent.run='+fixture.name
        remaining=docker('ps','--all','--quiet','--filter','label='+label)
        if remaining:raise ValueError('owned_container_remains')
        live=[]
        pids=[c['owned_pid'] for c in report['commands'] if 'owned_pid' in c]
        for pid in pids:
            try:os.kill(pid,0);live.append(pid)
            except ProcessLookupError:pass
        if live:raise ValueError('owned_listener_remains')
        if not set(before).issubset(docker('ps','--all','--quiet','--no-trunc')):raise ValueError('preexisting_container_missing')
    except Exception as exc:errors.append(type(exc).__name__+': '+str(exc))
    finally:
        if child and child.poll() is None:
            child.send_signal(signal.SIGTERM)
            try:child.wait(timeout=45)
            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5);errors.append('forced_parent_exit_requires_owner_audit')
    artifacts={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
    if fixture and (fixture/'report.json').is_file():artifacts[os.path.relpath(fixture/'report.json',run)]=sha(fixture/'report.json')
    result=dict(status='failed' if errors else 'passed',errors=errors,started_at_utc=started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256=inputs,artifacts_sha256=artifacts,fixture_report=str((fixture/'report.json').relative_to(ROOT)) if fixture else None,observed_owned_server_pids=locals().get('pids'),remaining_owned_containers=locals().get('remaining'),scope='Actual TERM during the independent Chromium/Martin fixture; failed child is expected. Owned container labels and host listeners are absent; pre-existing containers preserved. Process-group timeout/cancellation is also covered by existing processes_test.py. No feature/Java/source/operator/production acceptance.',production_ready=False)
    (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)

if __name__=='__main__':raise SystemExit(main())
