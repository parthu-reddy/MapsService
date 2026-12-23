#!/usr/bin/env python3
"""Saved places against a real, disposable PostGIS: authority, database guards, generic routes, cleanup, restart."""
from pathlib import Path
import datetime
import json
import os
import re
import secrets
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
sys.path.insert(0, str(ROOT/'scripts/performance'))
from owned_process import run as owned_run, install_cancellation  # noqa: E402
import load_users_vm as vm  # noqa: E402

LABEL = 'mapsservice.p07ux.savedplaces.run'
# The load user loadUserCleanup provisions, and whose cleanup SQL is generated here.
LOAD_ISSUER, LOAD_SUBJECT = 'https://maps.test/identity', '50000000-0000-4000-8000-000000000001'
RUNS = [  # (process, -test.run, subtests that must pass)
    ('authority', 'TestNativeSavedPlaces', [
        'OwnerScope', 'UnknownForeignArchivedIDsAnswerAlike', 'RevocationStopsReadsWritesAndReplays',
        'AnySignedInAccountSavesItsOwn', 'SessionChangeNeverCarriesAnOwner', 'CacheIdentityBindsCallerRevisionAndEpoch', 'OneActiveHomeAndWorkPerOwner',
        'FiveHundredActivePlacesPerOwner', 'RevisionsReplaysAndExactValues']),
    ('platform', 'TestNativeSavedPlacesPlatform', [
        'DatabaseGuards', 'GenericResourceRoutesNeverShowAPlace', 'LoadUserCleanup', 'RestartSeed']),
    ('recovery', 'TestNativeSavedPlacesPlatformRecovery', ['RestartKeepsPlaces']),
]


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P07UX/saved-places-runs'/rid
    runtime = ROOT/'.tools/P07UX/saved-places'/rid
    private, fixtures = runtime/'private', runtime/'fixtures'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    fixtures.mkdir()
    project = 'maps-savedplaces-' + secrets.token_hex(5)
    label = LABEL + '=' + rid
    passwords = {name: secrets.token_hex(32) for name in ['operator', 'spatial']}
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOPATH=str(ROOT/'.tools/go-path'),
               GOCACHE=str(ROOT/'.tools/go-cache'), GOFLAGS='-mod=readonly -p=2', GOMAXPROCS='2',
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64')
    commands, errors, cases, clients = [], [], [], []
    started = False
    report = dict(run_id=rid, compose_project=project, commands=commands, errors=errors, cases=cases, id_parity=None,
                  scope='Saved places store and HTTP adapter against the real migrations and least-privilege role on a '
                        'disposable PostGIS. No Java identity, gateway, browser or deployed acceptance.')
    install_cancellation()

    def call(name, argv, *, required=True, timeout=90):
        try:
            done = owned_run(argv, cwd=ROOT, env=env, timeout=timeout)
            out, err, code = done.stdout, done.stderr, done.returncode
        except subprocess.TimeoutExpired as expired:
            out = expired.stdout.decode() if isinstance(expired.stdout, bytes) else expired.stdout or ''
            err, code = 'Timed out', 124
        for password in passwords.values():
            out, err = out.replace(password, '[REDACTED]'), err.replace(password, '[REDACTED]')
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name, argv=argv, exit_code=code))
        if required and code:
            raise RuntimeError(name + ' failed; see ' + str((run/(name+'.stderr')).relative_to(ROOT)))
        return out, code

    def owned(kind, name, template):
        owner, _ = call(kind + '-owner-' + name, ['docker', *kind.split(), 'inspect', '--format', template, name], required=False)
        return owner.strip() == rid

    def remove_client(name):
        if not owned('container', name, '{{index .Config.Labels "%s"}}' % LABEL):
            errors.append('Client owner mismatch; retained ' + name)
            return
        _, code = call('remove-' + name, ['docker', 'rm', '--force', name], required=False)
        if code:
            errors.append('Client cleanup failed ' + name)
        else:
            clients.remove(name)

    base = ['docker', 'compose', '--project-name', project, '--file', str(run/'compose.json'), '--env-file', str(runtime/'compose.env')]
    try:
        endpoint, _ = call('local-docker', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise ValueError('Local Unix Docker required')
        postgis = json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
        client_image = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        for name, image in [('database-image', postgis), ('client-image', client_image)]:
            _, code = call(name, ['docker', 'image', 'inspect', '--format', '{{.Id}}', image], required=False)
            if code:
                raise ValueError('Image is not on this machine and this probe never pulls: ' + image)

        # DSNs and the operator password exist only in the private folder, removed at the end.
        (private/'database_password').write_text(passwords['operator'] + '\n')
        (private/'database_password').chmod(0o444)
        for name, password in passwords.items():
            user = 'maps_bootstrap' if name == 'operator' else 'fixture_' + name
            (private/(name+'_dsn')).write_text('postgres://' + user + ':' + password + '@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        (fixtures/'cleanup.sql').write_text(vm.cleanup_sql(LOAD_ISSUER, [LOAD_SUBJECT]))
        (fixtures/'closure.sql').write_text(vm.FK_CLOSURE_SQL)
        (fixtures/'cleanup_tables.json').write_text(json.dumps([table for table, _ in vm.CLEANUP_STEPS]))

        compose = json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services'] = {'database': compose['services']['database']}
        compose['services']['database']['labels'] = {LABEL: rid}
        compose['secrets'] = {'database_password': compose['secrets']['database_password']}
        compose['networks'] = {'data': {'internal': True, 'labels': {LABEL: rid}}}
        compose['volumes'] = {'database': dict(compose['volumes']['database'] or {}, labels={LABEL: rid})}
        (run/'compose.json').write_text(json.dumps(compose, indent=2) + '\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR=' + str(runtime) + '\nMAPS_POSTGIS_IMAGE=' + postgis + '\n')

        call('build-integration', [go, 'test', '-tags', 'integration', '-c', '-o', str(runtime/'savedplaces.test'), './internal/savedplaces'], timeout=400)
        started = True
        up = base + ['up', '--detach', '--pull', 'never', '--wait', '--wait-timeout', '90']
        call('start-database', up, timeout=120)

        for process, test, expected in RUNS:
            if process == 'recovery':
                call('database-stop', base + ['stop', 'database'])
                call('database-restart', up, timeout=120)
            client = project + '-' + process
            clients.append(client)
            out, code = call(process, [
                'docker', 'run', '--pull', 'never', '--name', client, '--label', label, '--network', project + '_data',
                '--platform', 'linux/arm64', '--memory', '256m', '--cpus', '1', '--pids-limit', '96', '--read-only',
                '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true', '--env', 'MAPS_DATABASE_FIXTURE=owned-disposable',
                '--mount', 'type=bind,src=' + str(runtime/'savedplaces.test') + ',dst=/savedplaces.test,readonly',
                '--mount', 'type=bind,src=' + str(fixtures) + ',dst=/fixtures,readonly',
                '--mount', 'type=bind,src=' + str(private) + ',dst=/secrets,readonly',
                client_image, '/savedplaces.test', '-test.v', '-test.run', '^' + test + '$', '-test.timeout', '140s'],
                required=False, timeout=200)
            remove_client(client)
            for parity in re.findall(r'ID_PARITY (\{.*\})$', out, re.M):
                report['id_parity'] = json.loads(parity)
            missing = [name for name in expected if '--- PASS: ' + test + '/' + name + ' (' not in out]
            cases.extend(test + '/' + name for name in expected if name not in missing)
            if code or missing:
                raise ValueError(process + ' failed (exit %d); missing cases %s' % (code, missing))
        if not report['id_parity']:
            raise ValueError('The run printed no ID parity answers')
        report['outcome'] = 'passed'
    except Exception as failure:
        errors.append(type(failure).__name__ + ': ' + str(failure))
        report['outcome'] = 'failed'
    finally:
        for client in list(clients):
            remove_client(client)
        if started:
            call('database-logs', base + ['logs', '--no-color', '--tail', '100'], required=False)
            if owned('volume', project + '_database', '{{index .Labels "%s"}}' % LABEL):
                _, code = call('cleanup-owned-stack', base + ['down', '--volumes'], required=False, timeout=120)
                if code:
                    errors.append('Owned stack cleanup failed')
            else:
                errors.append('Volume owner mismatch; retained ' + project)
        shutil.rmtree(runtime, ignore_errors=True)
        if errors:
            report['outcome'] = 'failed'
        (run/'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)), outcome=report['outcome'], cases=len(cases), errors=errors), indent=2))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
