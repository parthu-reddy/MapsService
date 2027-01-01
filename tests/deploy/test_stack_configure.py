"""Non-secret configuration, public origin and drift checks for the Vault-backed deployment."""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack  # noqa: E402

CONFIG = stack.load_config()
IMAGES = {variable: f'ref-{variable.lower()}' for variable in stack.pins.IMAGES.values() if variable}


class Contracts(unittest.TestCase):
    def test_sent_private_files_are_exactly_what_install_secrets_places(self):
        script = (ROOT/'deploy/install-secrets.sh').read_text().replace('\\\n', ' ')
        placed = set()
        for line in script.splitlines():
            # /identity is mounted only by compose.local-identity.json, which the Maps server no longer runs.
            match = re.match(r'\s*place \S+ /(?!identity\b)\S+ (.+)', line)
            if match:
                placed |= set(match.group(1).split())
        optional = {'areas-config.json', 'areas-dsn', 'routing-config.json', 'routing-dsn', 'routing-source-manifest.json',
                    'release-admin-config.json', 'release-admin-dsn', 'terrain/config.json', 'terrain/manifest.json', 'terrain/raster.f32'}
        self.assertEqual(set(stack.SENT_PRIVATE) - {'database_password'}, placed - optional)

    def test_environment_separates_public_config_from_vault_values(self):
        env = dict(line.split('=', 1) for line in stack.environment(None, CONFIG, IMAGES).splitlines())
        required = stack.required_variables()
        self.assertEqual([n for n, needed in required.items() if needed and n not in stack.SECRET_ENV and not env.get(n)], [])
        self.assertEqual(set(env) - set(required), set())
        self.assertFalse(stack.SECRET_ENV & set(env))
        self.assertEqual(env['MAPS_PROXY_HTTPS_BIND'], '0.0.0.0:443')
        self.assertEqual(env['MAPS_PROXY_HTTP_BIND'], '0.0.0.0:80')
        self.assertEqual(env['MAPS_CLOUDFLARE_RANGES'].split(), CONFIG['cloudflare_ipv4'])
        # The map-data profile runs pinned images; its database password reaches only the VM's secrets.env.
        for variable in ('MAPS_PUBLIC_IMAGE', 'MAPS_ASSETS_IMAGE', 'MAPS_MARTIN_IMAGE'):
            self.assertEqual(env[variable], IMAGES[variable])
        self.assertNotIn('MAPS_MARTIN_DSN', env)
        self.assertIn('MAPS_MARTIN_DSN=postgres://martin_runtime:%s@database:5432/maps?sslmode=verify-full',
                      (ROOT/'scripts/deploy/vault_secrets.sh').read_text())

    def test_public_origin_is_the_canonical_hostname(self):
        self.assertEqual(stack.origin(CONFIG), 'https://maps.labouffe.in')
        adapter = json.loads(stack.adapter(None, CONFIG))
        self.assertEqual(adapter['public_origin'], stack.origin(CONFIG))


class ServicesDoor(unittest.TestCase):
    def test_the_edge_gets_the_door_on_the_server_that_it_signs_in_at(self):
        env = dict(line.split('=', 1) for line in stack.environment(None, CONFIG, IMAGES).splitlines())
        self.assertEqual(env['MAPS_SERVICES_DOOR_URL'], 'https://140.245.234.137:8447')
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertEqual([n for n, s in services.items() if 'MAPS_SERVICES_DOOR_URL' in s.get('environment', {})], ['edge'])
        self.assertIn('identity_egress', services['edge']['networks'])

    def test_a_port_that_cannot_be_the_door_is_refused(self):
        for port in (8446, 443, 0, 70000, '8447', True, None):
            with self.subTest(port), self.assertRaisesRegex(stack.CheckFailed, 'services_door_port_invalid'):
                stack.services_door({**CONFIG, 'services': {'door_port': port}})


class LabouffeIdentity(unittest.TestCase):
    """Phase 10: the edge signs in through labouffe's identity-maps listener, rendered from the `identity` block."""
    PUBLIC = Path('/Users/parthureddy/Documents/Food Delivery.nosync/Deployment/maps-identity/public')

    def test_edge_adapter_is_rendered_from_the_identity_block(self):
        settings = CONFIG['identity']
        adapter = json.loads(stack.adapter(None, CONFIG))['identity']
        self.assertEqual(adapter, {'url': settings['url'], 'authority': settings['authority'], 'audience': settings['audience'],
                                   'ca_file': '/run/maps/identity-ca.pem', 'certificate_file': '/run/maps/edge-client.pem',
                                   'key_file': '/run/maps/edge-client-key.pem'})
        self.assertEqual((adapter['url'], adapter['authority'], adapter['audience']),
                         ('https://140.245.234.137:8446', 'https://labouffe.in/identity/maps', 'maps.labouffe.in'))

    def test_the_labouffe_ca_is_sent_and_the_stand_in_is_not(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as runtime, mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                mock.patch.object(stack, 'release_config', return_value='{}'):
            files = stack.managed(CONFIG, None, IMAGES)
        ca = files[f'{stack.SERVER_RUNTIME}/private/identity-ca.pem']
        self.assertEqual(ca, ((ROOT/CONFIG['identity']['ca_file']).read_bytes(), 0, 0o644))
        self.assertIn(f'{stack.SERVER_RUNTIME}/private/identity-ca.pem', stack.MANAGED_FILES)
        self.assertEqual(json.loads(files[f'{stack.SERVER_RUNTIME}/private/java-adapter.json'][0])['identity']['url'],
                         CONFIG['identity']['url'])
        self.assertFalse([path for path in files if 'local-identity' in path or '/Deployment/' in path])
        env = files[f'{stack.SERVER_RUNTIME}/compose.env'][0].decode()
        self.assertNotIn('MAPS_LOCAL_', env)

    def test_the_ca_hash_is_the_recorded_one_and_a_changed_copy_is_refused(self):
        import hashlib
        import tempfile
        settings = CONFIG['identity']
        self.assertEqual(hashlib.sha256((ROOT/settings['ca_file']).read_bytes()).hexdigest(), settings['ca_sha256'])
        with tempfile.NamedTemporaryFile(suffix='.pem') as other:
            other.write(b'-----BEGIN CERTIFICATE-----\nnot it\n-----END CERTIFICATE-----\n')
            other.flush()
            with self.assertRaisesRegex(stack.CheckFailed, 'identity_ca_hash_differs'):
                stack.identity({'identity': {**settings, 'ca_file': other.name}})
        for url in ('http://140.245.234.137:8446', 'https://140.245.234.137', 'https://140.245.234.137:8446/x',
                    'https://u@140.245.234.137:8446'):
            with self.subTest(url), self.assertRaisesRegex(stack.CheckFailed, 'identity_url_invalid'):
                stack.identity({'identity': {**settings, 'url': url}})

    def test_the_repository_copy_matches_labouffe_public_material(self):
        if not self.PUBLIC.is_dir():
            self.skipTest('the Food Delivery Deployment checkout is not on this machine')
        public = json.loads((self.PUBLIC/'maps.json').read_text())
        settings = CONFIG['identity']
        self.assertEqual((ROOT/settings['ca_file']).read_bytes(), (self.PUBLIC/public['ca_file']).read_bytes())
        for key in ('url', 'authority', 'audience', 'signing_key_id', 'allowed_peer'):
            self.assertEqual(settings[key], public[key], key)
        import hashlib
        self.assertEqual(hashlib.sha256((self.PUBLIC/public['verify_key_file']).read_bytes()).hexdigest(), settings['verify_key_sha256'])

    def test_the_ca_is_public_tracked_and_passes_the_repository_guard(self):
        # An ignored CA would be missing from a fresh checkout and fail identity(). The repository guard refuses every
        # *.pem path (foundation run 47763002756 failed on the first name), so the public certificate is a .crt.
        import importlib.util, subprocess
        path = CONFIG['identity']['ca_file']
        self.assertEqual(subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '-q', '--no-index', path]).returncode, 1)
        text = (ROOT/path).read_text()
        self.assertEqual(re.findall(r'-----BEGIN ([A-Z ]+)-----', text), ['CERTIFICATE'])
        spec = importlib.util.spec_from_file_location('repository_guard', ROOT/'scripts/dev/repository_guard.py')
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        self.assertEqual(guard.scan_paths(ROOT, [path]), [])

    def test_the_edge_client_certificate_names_the_peer_labouffe_trusts(self):
        script = (ROOT/'scripts/deploy/internal_ca.sh').read_text()
        self.assertIn(f"leaf edge-client URI:{CONFIG['identity']['allowed_peer']}", script)
        # identity-ca.pem is labouffe's CA from configure; the VM CA must never overwrite it.
        commands = '\n'.join(line for line in script.splitlines() if not line.lstrip().startswith('#'))
        self.assertNotRegex(commands, r'identity-ca|identity-server|identity-trust|identity-signing|keytool')

    def test_database_password_is_readable_by_the_postgres_user_only(self):
        self.assertEqual(stack.PRIVATE_OWNER['database_password'], (stack.POSTGRES_UID, 0o400))

    def test_every_database_owner_is_the_alpine_postgres_uid(self):
        # 5 December 2026: the Alpine PostGIS image runs postgres as uid 70; the Debian uid 999 left the database unable
        # to read its TLS key on the VM (FATAL: could not load server certificate file ... Permission denied).
        root = stack.ROOT
        base = [line for line in (root/'deploy/Dockerfile.postgis').read_text().splitlines() if line.startswith('FROM ')][-1]
        self.assertRegex(base, r'^FROM docker\.io/library/postgres:[0-9.]+-alpine')
        self.assertEqual(stack.POSTGRES_UID, 70)
        self.assertIn(f'place {stack.POSTGRES_UID} /database database-server.pem database-server-key.pem',
                      (root/'deploy/install-secrets.sh').read_text())
        self.assertIn(f'chown {stack.POSTGRES_UID}:0 "$ROOT/database_password"',
                      (root/'scripts/deploy/vault_secrets.sh').read_text())


class Sending(unittest.TestCase):
    """The real script of place(), run by bash on a temporary server root. A container keeps the files and folders it was
    started with, so what keeps its inode is what restarts nothing."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(os.path.realpath(folder.name))
        runtime, repo, self.log = f'{self.root}/runtime', f'{self.root}/repo', self.root/'calls'
        self.web, swapped = f'{runtime}/web', tuple(f'{runtime}/{tree}' for tree in ('public-maps', 'map-assets', 'release'))
        single = tuple(f'{runtime}/{name}' for name in ('Caddyfile', 'compose.env', 'private/java-adapter.json'))
        self.runtime, self.repo = runtime, repo
        bin_ = self.root/'bin'
        bin_.mkdir()
        # sudo is not wanted here, the owners cannot be set without it, and mv and rm say in which order they ran.
        shims = dict(sudo='shift\nexec "$@"',
                     tar=f'for a; do shift; case $a in --same-owner|--numeric-owner) ;; *) set -- "$@" "$a";; esac; done\n'
                         f'exec {shutil.which("tar")} "$@"',
                     **{name: f'echo "{name} $*" >> "{self.log}"\nexec {shutil.which(name)} "$@"' for name in ('mv', 'rm')})
        for name, body in shims.items():
            (bin_/name).write_text(f'#!/bin/sh\n{body}\n')
            (bin_/name).chmod(0o755)
        patches = [mock.patch.multiple(stack, SERVER_ROOT=str(self.root), SERVER_RUNTIME=runtime, SERVER_REPO=repo,
                                       WEB=self.web, SWAPPED_TREES=swapped, IN_PLACE_TREES=(f'{repo}/deploy', self.web),
                                       MANAGED_TREES=(f'{repo}/deploy', self.web, *swapped), MANAGED_FILES=single),
                   mock.patch.object(stack.remote, 'ssh_argv',
                                     return_value=['env', f'PATH={bin_}{os.pathsep}{os.environ["PATH"]}', 'bash', '-c']),
                   mock.patch.object(stack.remote, 'log')]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.files = {}
        for name in ('Caddyfile', 'compose.env', 'private/java-adapter.json', 'web/index.html', 'web/assets/app-1.js',
                     'public-maps/public.json', 'public-maps/snapshot/manifest.json', 'map-assets/assets.json',
                     'release/config.json'):
            self.put(f'{runtime}/{name}', name)
        for name in ('publicmaps/martin.national.yaml', 'nominatim-serve.sh'):
            self.put(f'{repo}/deploy/{name}', name)
        self.send()

    def put(self, path, text):
        self.files[path] = (text.encode(), 0, 0o644)

    def listing(self, *_):
        paths = [p for tree in stack.MANAGED_TREES for p in Path(tree).rglob('*') if p.is_file()]
        paths += [Path(p) for p in stack.MANAGED_FILES if Path(p).is_file()]
        return {str(p): (0, p.stat().st_mode & 0o777, hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths}

    def send(self):
        differ = stack.differences(stack.expected_listing(self.files), self.listing())
        self.log.write_text('')
        stack.place({}, self.files, differ)
        self.assertEqual(self.listing(), stack.expected_listing(self.files))
        return differ

    def inodes(self):
        """Every file, and every managed folder."""
        folders = [Path(tree) for tree in stack.MANAGED_TREES]
        return {str(p): p.stat().st_ino for p in [*folders, *(Path(path) for path in self.listing())]}

    def test_only_what_differs_is_new_and_only_a_swapped_tree_with_a_change_gets_a_new_folder(self):
        before = self.inodes()
        self.put(f'{self.web}/index.html', 'names the new asset')
        self.put(f'{self.web}/zz-app-2.js', 'new asset')  # sorts after index.html
        del self.files[f'{self.web}/assets/app-1.js']
        self.put(f'{self.runtime}/public-maps/public.json', 'changed')
        self.send()
        after = self.inodes()
        public = f'{self.runtime}/public-maps'
        self.assertEqual({path for path in before if path in after and before[path] != after[path]},
                         {f'{self.web}/index.html', public, f'{public}/public.json', f'{public}/snapshot/manifest.json'})
        self.assertEqual(after[self.web], before[self.web])  # Caddy's folder is the one it was started with
        self.assertFalse(Path(f'{self.web}/assets').exists())  # emptied folders go
        calls = self.log.read_text().splitlines()
        position = lambda command, end: next(i for i, line in enumerate(calls)
                                             if line.startswith(command) and line.endswith(end))
        index = position('mv ', f' {self.web}/index.html')
        self.assertLess(position('mv ', f' {self.web}/zz-app-2.js'), index)
        self.assertLess(index, position('rm ', f'{self.web}/assets/app-1.js'))

    def test_stale_names_with_spaces_and_shell_characters_are_removed_as_names(self):
        stale = Path(f"{self.web}/old dir/a $(touch PWNED); 'b' *.js")
        stale.parent.mkdir()
        stale.write_text('stale')
        with contextlib.chdir(self.root):
            self.assertEqual(self.send(), [str(stale)])
        self.assertFalse(stale.parent.exists())
        self.assertEqual(list(self.root.rglob('PWNED')), [])
        self.assertTrue(Path(f'{self.web}/index.html').is_file())

    def test_configure_sends_nothing_when_nothing_differs(self):
        prepared = dict(release='r', snapshot_sha256='s')
        with mock.patch.object(stack, 'map_data', return_value=prepared), \
                mock.patch.object(stack, 'build_web', return_value=False), \
                mock.patch.object(stack, 'managed', return_value=self.files), \
                mock.patch.object(stack, 'remote_listing', self.listing), \
                mock.patch.object(stack, 'place', wraps=stack.place) as place:
            same = stack.configure({}, {}, {})
            self.put(f'{self.runtime}/Caddyfile', 'changed')
            changed = stack.configure({}, {}, {})
        self.assertEqual((same['paths_changed'], same['bytes_sent'], place.call_count), (0, 0, 1))
        self.assertEqual(changed['changed_paths'], [f'{self.runtime}/Caddyfile'])


class Web(unittest.TestCase):
    """`stack.py web` only builds: ship.py runs it beside the publish run, when no pin of the commit exists yet."""

    def test_web_builds_the_web_app_without_pins_a_target_or_a_receipt(self):
        calls = []

        def build(config):
            calls.append('build_web')
            print('building the web app')
            return True

        def forbidden(*args, **kwargs):
            raise AssertionError('web went past the build')
        with tempfile.TemporaryDirectory() as runtime, mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                mock.patch.object(stack.lis, 'RUNTIME', Path(runtime)), \
                mock.patch.object(stack.sys, 'argv', ['stack.py', 'web']), \
                mock.patch.object(stack, 'map_data', lambda config: calls.append('map_data')), \
                mock.patch.object(stack, 'build_web', build), \
                mock.patch.object(stack.pins, 'compose_images', forbidden), \
                mock.patch.object(stack.remote, 'load_target', forbidden), mock.patch.object(stack, 'receipt', forbidden), \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(stack.main(), 0)
        self.assertEqual(calls, ['map_data', 'build_web'])
        self.assertEqual(out.getvalue(), '{"web_rebuilt": true}\n')


class Drift(unittest.TestCase):
    def test_missing_stale_and_extra_paths_are_reported_by_name(self):
        expected = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'y'), '/c': (999, 0o400, 'z')}
        actual = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'stale'), '/d': (0, 0o600, 'q')}
        self.assertEqual(stack.differences(expected, actual), ['/b', '/c', '/d'])
        self.assertEqual(stack.differences(expected, dict(expected)), [])


if __name__ == '__main__':
    unittest.main()
