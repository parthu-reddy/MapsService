#!/usr/bin/env python3
"""Capped regional PBF worker, real killed-process resume and ENOSPC proof."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from fixture_diagnostics import stage_event

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(65536),b''):h.update(b)
    return h.hexdigest()

def main():
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P04/pbf-stream-runs'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P04/pbf-stream'/rid;runtime.mkdir(parents=True);state=runtime/'state';state.mkdir();metrics=run/'metrics';metrics.mkdir()
    fixture=run/'fixtures';fixture.mkdir();go=str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go')
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    inputs=[Path(__file__),ROOT/'scripts/implementation/pbf_stream_fixtures.py',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'config/osm-regional-budget.json',ROOT/'config/toolchain/stack-images.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock',ROOT/'.tools/P01/20261019T090525.437721Z/fixture.osm.pbf']
    inputs += [p for d in ['internal/ingestion','internal/nativeosm','cmd/maps-osm-stream','cmd/maps-osm-prepare'] for p in (ROOT/d).rglob('*') if p.is_file()]
    report=dict(status='running',errors=[],commands=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},production_ready=False,scope='Explicit regional disk-backed reference-complete PBF native build inputs. No owned feature projection, engine build, source admission, national load, database staging, browser or production acceptance.')
    containers=[];started=time.monotonic();label='mapsservice.pbf-stream.run'
    def save():
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p!=run/'report.json'};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    def call(name,argv,expected=0,timeout=180,custom=None):
        clock=time.monotonic();stage_event(run,rid,name,'started',operation='pbf_stream_verification')
        try:p=subprocess.run(argv,cwd=ROOT,env=custom or env,capture_output=True,text=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:out=e.stdout or b'';err=e.stderr or b'';out=out.decode() if isinstance(out,bytes) else out;err=err.decode() if isinstance(err,bytes) else err;code=124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);elapsed=time.monotonic()-clock
        report['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=elapsed));stage_event(run,rid,name,'completed',operation='pbf_stream_verification',elapsed_seconds=elapsed,exit_code=code,error_kind='none' if code==expected else 'command_failed');save()
        if code!=expected:raise ValueError(name+' unexpected exit; retained output')
        return out,err
    def worker(name,manifest,release,extra=(),tmpfs=False):
        container='maps-pbf-stream-'+secrets.token_hex(5);containers.append(container)
        argv=['docker','run','--rm','--name',container,'--label',label+'='+rid,'--platform','linux/arm64','--network','none','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','-e','GOMEMLIMIT=192MiB','--tmpfs','/tmp:rw,size=8m','-v',str(fixture)+':/fixture:ro','-v',str(metrics)+':/metrics:rw','-v',str(runtime/'maps-osm-stream')+':/maps-osm-stream:ro']
        argv += ['--tmpfs','/state:rw,size=1m'] if tmpfs else ['-v',str(state)+':/state:rw']
        argv += ['--entrypoint','/bin/sh',image,'/fixture/worker.sh',name,'--root','/fixture','--manifest',manifest+'-manifest.json','--budget','budget.json','--output-root','/state','--release',release,*extra]
        return container,argv
    def assert_result(text,expected,elements,refs):
        value=json.loads(text);r=value['result']
        if r['status']!=expected or r['production_admitted'] or r['elements']!=elements or r['references']!=refs:raise ValueError('unexpected regional result')
        return value
    try:
        endpoint,_=call('local-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('owned local Docker context required')
        image=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/ingestion','./cmd/maps-osm-stream','./cmd/maps-osm-prepare'])
        call('vet',[go,'vet','./internal/ingestion','./cmd/maps-osm-stream','./cmd/maps-osm-prepare'])
        call('build-linux',[go,'build','-trimpath','-o',str(runtime/'maps-osm-stream'),'./cmd/maps-osm-stream'],custom=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0'))
        report['binary_sha256']=sha(runtime/'maps-osm-stream')
        call('independent-fixtures',[str(ROOT/'.tools/pyosmium/bin/python'),str(ROOT/'scripts/implementation/pbf_stream_fixtures.py'),'--output',str(fixture)])
        shutil.copyfile(ROOT/'config/osm-regional-budget.json',fixture/'budget.json')
        (fixture/'worker.sh').write_text('''#!/bin/sh
metric="$1"
shift
/maps-osm-stream "$@"
result=$?
cat /sys/fs/cgroup/memory.peak > "/metrics/$metric.peak"
find /state -name build-inputs.json > "/metrics/$metric.completed"
exit "$result"
''')
        oracle=json.loads((fixture/'oracle.json').read_text());report['oracle']=oracle
        release='00000000-0000-4000-8000-000000000441'
        container,argv=worker('killed','regional',release)
        clock=time.monotonic();p=subprocess.Popen(argv,cwd=ROOT,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        # Native JSON stages let the parent stop a real process after a durable
        # block, without sleeps, private data or a production-only test hook.
        lines=[];killed=False
        try:
            import selectors
            selector=selectors.DefaultSelector();selector.register(p.stderr,selectors.EVENT_READ)
            deadline=time.monotonic()+120
            while time.monotonic()<deadline:
                if not selector.select(timeout=1):
                    if p.poll() is not None:break
                    continue
                line=p.stderr.readline()
                if not line:break
                lines.append(line)
                try:event=json.loads(line)
                except ValueError:continue
                if event.get('stage')=='checkpoint' and event.get('blocks',0)>=2:
                    observed,_=call('verify-kill-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',container])
                    if observed.strip()!=rid:raise ValueError('kill ownership mismatch')
                    call('kill-owned-worker',['docker','kill','--signal','KILL',container]);killed=True;break
            if not killed:raise ValueError('no durable checkpoint observed before kill')
            out,err=p.communicate(timeout=30)
        finally:
            if p.poll() is None:p.terminate();p.wait(timeout=30)
        (run/'killed.stdout').write_text(out);(run/'killed.stderr').write_text(''.join(lines)+err);report['commands'].append(dict(name='killed',argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock,expected_kill=True))
        if p.returncode!=137 or (state/release/'build-inputs.json').exists():raise ValueError('killed process completed unexpectedly')
        checkpoint=json.loads((state/release/'checkpoint.json').read_text());report['killed_checkpoint']=checkpoint
        container,argv=worker('resumed','regional',release,['--resume']);out,err=call('resumed',argv)
        assert_result(out,'prepared',oracle['regional_elements'],oracle['regional_references'])
        report['cases_passed'].append('actual_process_kill_and_reference_complete_resume')
        final=(state/release/'build-inputs.json').read_bytes()
        container,argv=worker('reconciled','regional',release,['--resume']);out,err=call('reconciled',argv)
        assert_result(out,'prepared',oracle['regional_elements'],oracle['regional_references'])
        if final!=(state/release/'build-inputs.json').read_bytes():raise ValueError('completed output replaced')
        report['cases_passed'].append('exact_completed_retry_reconciliation')
        # Independently prepared equivalent candidate has the same source/index
        # hashes even though release identity differs.
        fresh='00000000-0000-4000-8000-000000000442';container,argv=worker('fresh','regional',fresh);out,err=call('fresh',argv)
        assert_result(out,'prepared',oracle['regional_elements'],oracle['regional_references'])
        if json.loads(final)['artifacts_sha256']!=json.loads((state/fresh/'build-inputs.json').read_text())['artifacts_sha256']:raise ValueError('resumed/fresh mismatch')
        report['cases_passed'].append('fresh_and_resumed_exact_artifacts')
        actual='00000000-0000-4000-8000-000000000443';container,argv=worker('actual','actual',actual);out,err=call('actual',argv)
        assert_result(out,'prepared',oracle['actual_elements'],oracle['actual_references']);report['cases_passed'].append('actual_bengaluru_source_and_parent')
        container,argv=worker('disk-full','regional','00000000-0000-4000-8000-000000000444',tmpfs=True);out,err=call('disk-full',argv,expected=1)
        if json.loads(out)['code']!='ARTIFACT_UNAVAILABLE' or not any(json.loads(line).get('error_kind')=='disk_full' for line in err.splitlines() if line.startswith('{')) or (metrics/'disk-full.completed').read_text().strip():raise ValueError('ENOSPC contract')
        report['cases_passed'].append('actual_tmpfs_enospc_safe_refusal')
        for release_id in [release,fresh,actual]:
            bundle=state/release_id;doc=json.loads((bundle/'build-inputs.json').read_text())
            if doc['production_admitted'] or not doc['reference_complete']:raise ValueError('incorrect admission')
            for name,h in doc['artifacts_sha256'].items():
                if sha(bundle/name)!=h:raise ValueError('output integrity '+name)
            shutil.copytree(bundle,run/'bundles'/release_id,ignore=shutil.ignore_patterns('worker.lock'))
        report['cases_passed'].append('all_final_artifact_hashes_and_inert_roles')
        report['memory_peak_bytes']={p.stem:int(p.read_text()) for p in metrics.glob('*.peak')}
        if not report['memory_peak_bytes'] or max(report['memory_peak_bytes'].values())>256<<20:raise ValueError('worker memory cap')
        report['cases_passed'].append('measured_256MiB_one_cpu_regional_budget')
        if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):raise ValueError('source drift during verification')
    except Exception as e:report['errors'].append(str(e))
    finally:
        for container in containers:
            inspect=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',container],capture_output=True,text=True)
            if inspect.returncode==0:
                if inspect.stdout.strip()==rid:call('cleanup-'+container,['docker','rm','--force',container])
                else:report['errors'].append('cleanup ownership mismatch')
        report.update(status='failed' if report['errors'] else 'passed',elapsed_seconds=time.monotonic()-started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());save()
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())
