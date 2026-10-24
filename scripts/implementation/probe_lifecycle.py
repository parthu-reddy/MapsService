#!/usr/bin/env python3
"""Exercise actual W06 commands against a uniquely owned disposable local stack."""
from pathlib import Path
import datetime
import importlib.util
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('lifecycle',ROOT/'scripts/dev/lifecycle.py')
dev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dev)


def main():
    runner = dev.Runner('W06-native-acceptance')
    runner.report['inputs_sha256'][str(Path(__file__).relative_to(ROOT))] = dev.sha(Path(__file__))
    # Runner checks its common input set; the harness adds its own check below.
    common = dev.inputs
    dev.inputs = lambda: {**common(),str(Path(__file__).relative_to(ROOT)):dev.sha(Path(__file__))}
    runner.report['inputs_sha256'] = dev.inputs()
    name = 'test-'+secrets.token_hex(5)
    runtime = ROOT/'.tools/dev'/name
    cli = [sys.executable,'scripts/dev/lifecycle.py']
    project = 'maps-dev-'+dev.hashlib.sha256(str(ROOT).encode()).hexdigest()[:10]+'-'+name
    owner = None
    cases = []
    runner.report['cases_passed'] = cases
    originals = {p:dev.sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    locks = {p:dev.sha(ROOT/p) for p in ['go.mod','go.sum','apps/web/package-lock.json','tools/api-types/package-lock.json']}
    sentinel = 'maps-dev-sentinel-'+secrets.token_hex(6)
    sentinel_created = False
    barrier = None
    marker = secrets.token_hex(16)
    before_resources, _ = runner.call('unrelated-containers-before',['docker','ps','--all','--format','{{.ID}}'])
    outcome = 'failed'

    def command(action, *flags, expected=0, env=None):
        # Let validate use its existing inner CI deadline, then retain time for
        # its bounded process cleanup and final evidence write.
        allowance = dev.VALIDATE_CI_TIMEOUT_SECONDS + 30 if action == 'validate' else 210
        output, code = runner.call('cli-'+action,cli+[action,'--name',name,*flags],timeout=allowance,required=False,env=env)
        value = json.loads(output)
        if code != expected or value['status'] != ('passed' if expected==0 else 'interrupted' if expected==130 else 'failed'):
            raise ValueError('Unexpected '+action+' result '+str(code))
        report = json.loads((ROOT/value['evidence']/'report.json').read_text())
        runner.report.setdefault('command_evidence',[]).append(value['evidence']+'/report.json')
        return value, report

    def sql(label, query):
        return runner.call(label,dev.compose_base(runtime,project)+['exec','--no-TTY','database','psql','-X','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps','-At','-c',query],timeout=10)[0]

    try:
        client = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        runner.report['client_image_pin'] = client
        runner.call('create-independent-sentinel',['docker','volume','create','--label',dev.LABEL+'='+name,sentinel])
        sentinel_created = True
        def sentinel_call(label, script):
            return runner.call(label,['docker','run','--rm','--network','none','--read-only','--memory','64m','--cpus','.5','--cap-drop','ALL',
                                      '--mount','type=volume,src='+sentinel+',dst=/sentinel',client,'python3','-c',script])[0]
        sentinel_call('write-independent-sentinel',"from pathlib import Path;Path('/sentinel/value').write_text('"+marker+"')")
        # Fresh isolated command path with one pinned required executable removed.
        with tempfile.TemporaryDirectory(dir=ROOT/'.tools',prefix='doctor-path-') as temporary:
            for tool in ['node','git','docker']:
                target = shutil.which(tool)
                if target:
                    (Path(temporary)/tool).symlink_to(target)
            _, report = command('doctor',expected=1,env=dict(runner.env,PATH=temporary))
            if report['doctor']['npm']['ok'] or report['doctor']['npm']['observed']:
                raise ValueError('Doctor did not identify missing npm')
            if runtime.exists():
                raise ValueError('Doctor created a runtime')
        cases.append('DoctorMissingToolNonzeroAndRemediation')
        _, disk = command('up','--min-disk-bytes',str(shutil.disk_usage(ROOT).free+1_000_000_000),expected=1)
        _, memory = command('up','--min-memory-bytes',str(1<<60),expected=1)
        if disk['doctor']['disk']['ok'] or memory['doctor']['memory']['ok'] or runtime.exists():
            raise ValueError('Resource admission created runtime despite unavailable requirements')
        cases.append('MeasuredResourceAdmissionBeforeMutation')
        # Claim a free port only for our stack; existing preview ports remain untouched.
        with socket.socket() as available:
            available.bind(('127.0.0.1',0))
            port = available.getsockname()[1]
        value, boot = command('up','--port',str(port),'--base','/lifecycle/')
        owner = value['owner']
        if len(boot.get('resolved_images',{})) != 6:
            raise ValueError('Missing pinned service resolution')
        runner.report['resolved_images'] = boot['resolved_images']
        cases.append('FreshLockedBootWithConcreteImages')
        status, status_report = command('status')
        if len(status_report['services']) != 6:
            raise ValueError('Expected six services')
        # These are native HTTP observations, never labelled rendered-browser E2E.
        base_url = 'http://127.0.0.1:'+str(port)+'/lifecycle/'
        http = {}
        for suffix, expected in [('healthz',200),('readyz',503),('api/v1/capabilities',200)]:
            try:
                response = urllib.request.urlopen(base_url+suffix,timeout=6)
            except urllib.error.HTTPError as error:
                response = error
            body = json.loads(response.read(65536))
            if response.code != expected:
                raise ValueError('Unexpected '+suffix+' state')
            if suffix.endswith('capabilities') and (body['release'] is not None or any(f['available'] for f in body['features'].values())):
                raise ValueError('Infrastructure advertised unavailable product data')
            http[suffix] = dict(status=response.code,body=body)
        dev.write_json(runner.path/'http-state.json',http)
        command('migrate')
        _, repeated = command('migrate')
        if repeated['database_result']['applied'] != []:
            raise ValueError('Repeated migrate applied versions')
        command('fixtures',expected=1)
        _, first = command('fixtures','--synthetic')
        _, second = command('fixtures','--synthetic')
        if first['database_result']['fixture_sha256']!='d7202be034f5d3246f338d7d2d943e74e4c02d494b7a7067e12751abd6a7c7b7' or first['database_result']!=second['database_result']:
            raise ValueError('Unexpected synthetic fixture projection')
        cases.append('ExplicitMigrationAndSyntheticIdempotence')
        query = "SELECT label||'|'||revision||'|'||public.ST_AsEWKT(geom) FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000199'"
        sql('acknowledged-area',"INSERT INTO spatial.engineering_fixtures VALUES ('00000000-0000-4000-8000-000000000199','synthetic','Acknowledged lifecycle sentinel',7,public.ST_GeomFromText('POLYGON((3 3,4 3,4 4,3 4,3 3))',4326),'{\"fixture\":\"lifecycle\"}')")
        expected_area = 'Acknowledged lifecycle sentinel|7|SRID=4326;POLYGON((3 3,4 3,4 4,3 4,3 3))'
        if sql('sentinel-before-down',query)!=expected_area:
            raise ValueError('Sentinel acknowledgement not confirmed')
        secrets_before = {p.name:dev.sha(p) for p in (runtime/'private').iterdir() if p.is_file()}
        command('down')
        runner.call('retained-database-volume',['docker','volume','inspect',project+'_database'])
        command('reset',expected=1)
        runner.call('volume-after-denied-reset',['docker','volume','inspect',project+'_database'])
        command('up','--port',str(port),'--base','/lifecycle/')
        if sql('sentinel-after-restart',query)!=expected_area or secrets_before!={p.name:dev.sha(p) for p in (runtime/'private').iterdir() if p.is_file()}:
            raise ValueError('Acknowledged state or secret changed across ordinary down/up')
        cases.append('OrdinaryShutdownPreservesRevisionGeometryAndSecrets')
        cases.append('DestructiveResetRequiresExactOwner')
        # Hold the real migration lock; interrupt the actual documented fixture command at its DB wait.
        lock_key = int('4d41505344420001',16)
        barrier = subprocess.Popen(dev.compose_base(runtime,project)+['exec','--no-TTY','database','psql','-X','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps','-At','-c',f'SELECT pg_advisory_lock({lock_key}); SELECT pg_sleep(12);'],cwd=ROOT,env=runner.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
        end = time.monotonic()+5
        while sql('lock-holder',"SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND granted") != '1':
            if time.monotonic()>end:
                raise ValueError('Lock barrier was not reached')
            time.sleep(.1)
        with (runner.path/'cancel.stdout').open('w') as out, (runner.path/'cancel.stderr').open('w') as err:
            process = subprocess.Popen(cli+['fixtures','--name',name,'--synthetic'],cwd=ROOT,env=runner.env,stdout=out,stderr=err,start_new_session=True,text=True)
            end = time.monotonic()+5
            try:
                while sql('fixture-waiter',"SELECT count(*) FROM pg_stat_activity WHERE application_name='maps-db' AND wait_event='advisory'") != '1':
                    if time.monotonic()>end:
                        raise ValueError('Fixture command did not reach controlled lock wait')
                    time.sleep(.1)
                started = time.monotonic()
                process.send_signal(signal.SIGTERM)
                exit_code = process.wait(timeout=10)
                elapsed = time.monotonic()-started
            finally:
                if process.poll() is None:
                    process.send_signal(signal.SIGTERM)
                    process.wait(timeout=10)
        cancellation = json.loads((runner.path/'cancel.stdout').read_text())
        runner.report['commands'].append(dict(name='signal-documented-fixtures',argv=cli+['fixtures','--name',name,'--synthetic'],exit_code=exit_code,signal='SIGTERM',elapsed_seconds=elapsed))
        runner.report['command_evidence'].append(cancellation['evidence']+'/report.json')
        if exit_code!=130 or cancellation['status']!='interrupted':
            raise ValueError('Cancellation status missing')
        state = json.loads((runtime/'last-command.json').read_text())
        if state['status']!='interrupted':
            raise ValueError('Interrupted staging status not retained')
        job, _ = runner.call('no-orphan-job',['docker','ps','--all','--quiet','--filter','name=^/'+project+'-job$'])
        if job:
            raise ValueError('Cancellation left an operator container')
        # A disconnected PostgreSQL backend may observe cancellation at its lock timeout.
        # Require actual connection release within the adopted 10-second total cancellation budget.
        while sql('no-orphan-connection',"SELECT count(*) FROM pg_stat_activity WHERE application_name='maps-db'")!='0':
            if time.monotonic()-started > 10:
                raise ValueError('Cancellation exceeded the adopted connection-release deadline')
            time.sleep(.1)
        connection_release_seconds = time.monotonic()-started
        if sql('sentinel-after-cancel',query)!=expected_area:
            raise ValueError('Cancellation changed acknowledged state')
        # Release only our barrier session. No shared backend cancellation or database restart.
        sql('release-owned-barrier',"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid<>pg_backend_pid() AND query LIKE 'SELECT pg_advisory_lock(%' AND query LIKE '%pg_sleep(12)%'")
        barrier.communicate(timeout=5)
        barrier = None
        command('fixtures','--synthetic')
        cases.append('SignalCancellationRemovesJobConnectionAndPreservesRevision')
        # Actual validate command runs current CI; its result is reused rather than repeating checks.
        _, validated = command('validate')
        ci_command = next(c for c in validated['commands'] if c['name']=='validate-ci')
        step_index = validated['commands'].index(ci_command)
        last_report = ROOT/runner.report['command_evidence'][-1]
        ci_result = json.loads((last_report.parent/(str(step_index)+'.stdout')).read_text())
        runner.report['ci_evidence'] = ci_result['evidence']+'/report.json'
        cases.append('DocumentedValidateRunsCurrentCI')
        # All unrelated containers present before the run must still exist.
        after_resources, _ = runner.call('unrelated-containers-after',['docker','ps','--all','--format','{{.ID}}'])
        if not set(before_resources.splitlines()) <= set(after_resources.splitlines()):
            raise ValueError('Unrelated container disappeared')
        if sentinel_call('read-independent-sentinel',"from pathlib import Path;print(Path('/sentinel/value').read_text())")!=marker:
            raise ValueError('Independent volume changed')
        if originals!={p:dev.sha(ROOT/p) for p in originals} or locks!={p:dev.sha(ROOT/p) for p in locks}:
            raise ValueError('Original documents or lockfiles changed')
        runner.report.update(original_sources_preserved=True, lockfiles_preserved=True, independent_volume_preserved=True,
                             source_sha256=originals, cancellation_seconds=elapsed, connection_release_seconds=connection_release_seconds,
                             limitations=['Measured resource admission uses deliberately raised requirements; no physical RAM exhaustion or disk filling was performed.',
                                          'Database fixture writes are native integration setup, not rendered user journeys.',
                                          'Ready identity/data recovery, future auth redirects, physical devices and production acceptance remain open.'])
        outcome = 'passed'
    except Exception as exc:
        runner.report['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        if barrier is not None:
            try:
                barrier.communicate(timeout=15)
            except subprocess.TimeoutExpired:
                barrier.kill()
                barrier.communicate(timeout=3)
        if owner:
            try:
                command('reset','--confirm-owner',owner)
            except Exception as exc:
                runner.report['errors'].append('Owned fixture cleanup failed: '+str(exc))
        if sentinel_created:
            actual, _ = runner.call('independent-sentinel-owner',['docker','volume','inspect','--format','{{index .Labels "'+dev.LABEL+'"}}',sentinel],required=False)
            if actual == name:
                runner.call('remove-owned-independent-sentinel',['docker','volume','rm',sentinel],required=False)
            else:
                runner.report['errors'].append('Independent fixture owner mismatch; retained')
        if runner.report['errors']:
            outcome = 'failed'
        status = runner.finish(outcome)
    print(json.dumps(dict(status=status,evidence=str(runner.path.relative_to(ROOT)),cases_passed=cases,errors=runner.report['errors']),indent=2))
    return status!='passed'


if __name__=='__main__':
    raise SystemExit(main())
