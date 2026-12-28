#!/usr/bin/env python3
"""Does the database still work with the few rights deploy/compose.production.json leaves it? On an owned, disposable fixture.

  python3 scripts/deploy/database_rights_drill.py [--without SERVICE:CAPABILITY]...

It runs the real `secrets-init` and `database` services of that file, with throw-away keys, on this machine's Docker (the
pinned database image must be here). First with full rights, as the live volume was made, then with the file's own rights on
that same volume and on an empty one: start, TLS, the deploy's own step that copies a tool to /tmp and runs it, a kill and
restart, a dump and its restore. --without takes a capability away again, to see that it is needed. Exit 1 on a failure.
Everything it makes carries its own project name and is removed at the end.
"""
import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT/'deploy/compose.production.json'
RIGHTS = ('security_opt', 'cap_drop', 'cap_add', 'read_only', 'tmpfs')
FILES = ('java-adapter.json', 'identity-ca.pem', 'edge-client.pem', 'edge-client-key.pem', 'relay-dsn', 'relay-aes-key', 'edge-server.pem',
         'edge-server-key.pem', 'gateway-ca.pem', 'database-ca.pem', 'security-journal-key', 'gateway-client.p12', 'edge-ca.pem')
PSQL = ('exec', '-T', 'database', 'psql', '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap', '-d', 'maps')


class Failed(Exception):
    pass


def docker(*argv, stdin=None, env=None, ok=(0,)):
    done = subprocess.run(['docker', *map(str, argv)], input=stdin, capture_output=True, env=env, timeout=300)
    if done.returncode not in ok:
        raise Failed(f'docker {" ".join(map(str, argv[-6:]))[:160]}: {done.stderr.decode(errors="replace").strip()[-600:]}')
    return done.stdout


def services(without=(), full=False):
    """The two services as the file has them; `full` gives them back every right, `without` takes capabilities away."""
    found = json.loads(COMPOSE.read_text())['services']
    result = {}
    for name in ('secrets-init', 'database'):
        spec = dict(found[name])
        if full:
            spec = {key: value for key, value in spec.items() if key not in RIGHTS}
        else:
            spec['cap_add'] = [cap for cap in spec['cap_add'] if f'{name}:{cap}' not in without]
        result[name] = spec
    return result


class Fixture:
    def __init__(self, folder):
        self.folder, self.project = Path(folder), 'maps-rights-' + secrets.token_hex(4)
        private = self.folder/'private'
        private.mkdir(mode=0o700)
        for name in FILES:
            (private/name).write_text(secrets.token_hex(16))
        self.password = secrets.token_hex(32)
        (private/'database_password').write_text(self.password)
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-subj', '/CN=database', '-keyout',
                        private/'database-server-key.pem', '-out', private/'database-server.pem'], check=True, capture_output=True)
        for path in private.iterdir():
            path.chmod(0o600)
        # config/toolchain/stack-images.json follows the server's pins (scripts/deploy/pins.py --sync-references).
        self.image = json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
        whole = json.loads(COMPOSE.read_text())
        self.rest = {key: whole[key] for key in ('volumes', 'networks', 'secrets') if key in whole}
        names = set(re.findall(r'\$\{(\w+)', COMPOSE.read_text()))
        self.env = {**os.environ, **{name: 'unused' for name in names}, 'MAPS_REPO_ROOT': str(ROOT), 'MAPS_RUNTIME_DIR': str(self.folder),
                    'MAPS_POSTGIS_IMAGE': self.image}

    def compose(self, *argv, **options):
        return docker('compose', '--project-name', self.project, '-f', self.folder/'compose.json', *argv, env=self.env, **options)

    def start(self, wanted):
        (self.folder/'compose.json').write_text(json.dumps({'services': wanted, **self.rest}))
        self.compose('up', '--detach', '--pull', 'never', '--force-recreate', '--wait', '--wait-timeout', '120', 'database')

    def sql(self, text):
        return self.compose(*PSQL, stdin=text.encode()).decode().strip()

    def wait(self):
        for _ in range(60):
            try:
                return self.sql('SELECT 1')
            except Failed:
                time.sleep(1)
        raise Failed('the database did not come back')

    def remove(self):
        docker('compose', '--project-name', self.project, '-f', self.folder/'compose.json', 'down', '--volumes', '--timeout', '5', env=self.env, ok=range(256))
        left = docker('ps', '-aq', '--filter', f'label=com.docker.compose.project={self.project}').split()
        if left:
            raise Failed('the fixture was not removed')


def works(fixture, rows):
    """Everything that the deploy, the backup and the restore do with this container."""
    assert_equal(fixture.sql('SELECT count(*) FROM kept'), str(rows), 'the rows of the volume')
    address = f'postgres://maps_bootstrap:{fixture.password}@127.0.0.1:5432/maps?sslmode=require'
    assert_equal(fixture.compose('exec', '-T', 'database', 'psql', '-X', '-At', address, '-c', 'SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()').decode().strip(),
                 't', 'a TLS connection with the password')
    fixture.compose('exec', '-T', 'database', 'sh', '-c', 'umask 077; cat > /tmp/tool && chmod 0700 /tmp/tool', stdin=b'#!/bin/sh\necho ran\n')
    assert_equal(fixture.compose('exec', '-T', 'database', '/tmp/tool').decode().strip(), 'ran', 'a tool copied to /tmp')
    fixture.compose('exec', '-T', 'database', 'rm', '-f', '/tmp/tool')
    dump = fixture.compose('exec', '-T', 'database', 'pg_dump', '-U', 'maps_bootstrap', '-d', 'maps', '-Fc')
    fixture.sql('DROP DATABASE IF EXISTS again')
    fixture.compose('exec', '-T', 'database', 'createdb', '-U', 'maps_bootstrap', 'again')
    fixture.compose('exec', '-T', 'database', 'pg_restore', '-U', 'maps_bootstrap', '-d', 'again', '--exit-on-error', stdin=dump)
    again = [*PSQL[:-1], 'again', '-c', 'SELECT count(*), postgis_lib_version() <> \'\' FROM kept']
    assert_equal(fixture.compose(*again).decode().strip(), f'{rows}|t', 'the rows of the restored dump')
    held = docker('inspect', '--format', '{{.HostConfig.ReadonlyRootfs}} {{.HostConfig.CapDrop}} {{.HostConfig.SecurityOpt}}',
                  fixture.compose('ps', '-q', 'database').decode().strip()).decode().strip()
    assert_equal(held, 'true [ALL] [no-new-privileges:true]', 'the rights of the container')
    own = fixture.compose('exec', '-T', 'database', 'sh', '-c', "cat /proc/1/status | grep -E 'CapEff|^Uid'").decode().split()
    assert_equal(own[1:2] + own[-1:], ['70', '0' * 16], 'the server runs as postgres with no capability')


def assert_equal(found, wanted, what):
    if found != wanted:
        raise Failed(f'{what}: {found!r}, not {wanted!r}')
    print(f'  ok  {what}', flush=True)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--without', action='append', default=[])
    without = parser.parse_args(argv).without
    known = [f'{name}:{cap}' for name, spec in services().items() for cap in spec['cap_add']]
    if set(without) - set(known):
        parser.error('the file gives only ' + ', '.join(known))
    steps = []
    with tempfile.TemporaryDirectory(prefix='maps-rights-') as folder:
        fixture = Fixture(folder)
        try:
            for volume in ('existing', 'empty'):
                step = f'{volume} volume'
                print(step, flush=True)
                if volume == 'existing':
                    fixture.start(services(full=True))
                    fixture.sql('CREATE TABLE kept AS SELECT generate_series(1, 1000) AS id')
                    fixture.start(services(without))
                else:
                    fixture.remove()
                    fixture.start(services(without))
                    fixture.sql('CREATE TABLE kept AS SELECT generate_series(1, 1000) AS id')
                works(fixture, 1000)
                fixture.compose('kill', 'database')
                fixture.compose('start', 'database')
                fixture.wait()
                fixture.sql('INSERT INTO kept VALUES (1001)')
                works(fixture, 1001)
                steps.append(step)
        except Failed as failed:
            print(f'FAILED {failed}')
            try:
                print(fixture.compose('logs', '--tail', '15').decode(errors='replace')[-1800:])
            except Failed:
                pass
            return 1
        finally:
            fixture.remove()
    print(json.dumps(dict(passed=steps, image=fixture.image, without=without)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
