"""Phase 6: images from the publish-images workflow into OCIR maps/, pinned by tag and digest (scripts/deploy/pins.py),
and the running-digest check in scripts/deploy/stack.py. No registry, host or Docker daemon is contacted."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import pins  # noqa: E402
import registry_login  # noqa: E402
import stack  # noqa: E402

WORKFLOW = ROOT/'.github/workflows/publish-images.yml'
DIGEST = 'sha256:' + 'ab' * 32


def load_workflow(path=WORKFLOW):
    """Parsed with a real YAML loader. PyYAML is not installed; Ruby's Psych is. YAML 1.1 reads the `on:` key as true."""
    out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))', str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def pin_text(name, tag='abc123', digest=DIGEST, source='MapsService@abc123'):
    prefix = name.upper().replace('-', '_')
    return f'{prefix}_TAG={tag}\n{prefix}_DIGEST={digest}\n{prefix}_SOURCE={source}\n'


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text()
        cls.workflow = load_workflow()

    def steps(self):
        for job in self.workflow['jobs'].values():
            yield from job['steps']

    def test_manual_dispatch_is_the_only_trigger(self):
        trigger = self.workflow.get('on') or self.workflow.get('true')  # Psych reads the key `on` as true
        self.assertEqual(set(trigger), {'workflow_dispatch'})

    def test_every_action_is_pinned_to_a_commit(self):
        uses = [step['uses'] for step in self.steps() if 'uses' in step]
        self.assertTrue(uses)
        self.assertEqual([u for u in uses if not re.fullmatch(r'[\w.-]+/[\w.-]+@[0-9a-f]{40}', u)], [])

    def test_only_maps_paths_and_never_labouffe_pins(self):
        # The ApiGateway workflow pushes food-delivery/api-gateway and rewrites labouffe's Deployment pin; nothing here may.
        self.assertEqual(self.workflow['env']['REGISTRY'], 'hyd.ocir.io/axboggo7hxqm/maps')
        self.assertEqual(json.loads(pins.CONFIG.read_text())['registry'], self.workflow['env']['REGISTRY'])
        code = '\n'.join(line for line in self.text.splitlines() if not line.lstrip().startswith('#'))
        for forbidden in ('food-delivery/', 'axekmbadoczl', 'env_deployments', 'retention.py'):
            self.assertNotIn(forbidden, code)
        for step in self.steps():
            tags = step.get('with', {}).get('tags')
            if tags:
                self.assertTrue(tags.startswith('${{ env.REGISTRY }}/'), tags)
            if step.get('with', {}).get('repository') == 'parthu-reddy/Deployment':
                self.assertEqual(step['with'].get('persist-credentials'), False)  # read-only use of Deployment

    def test_every_pinned_image_is_built_or_mirrored(self):
        pushed = set(re.findall(r'\$\{\{ env\.REGISTRY \}\}/([a-z-]+):', self.text))
        mirrored = set(re.search(r'for name in ([a-z ]+); do', self.text).group(1).split())
        self.assertEqual(pushed | mirrored, set(pins.IMAGES))
        written = set(re.findall(r'^\s+write ([a-z-]+) ', self.text, re.M))
        self.assertEqual(written, set(pins.IMAGES))

    def test_java_checkouts_use_the_pinned_commits(self):
        refs = {step['with']['repository']: step['with']['ref'] for step in self.steps()
                if step.get('with', {}).get('repository', '').startswith('parthu-reddy/')}
        self.assertEqual(refs['parthu-reddy/ApiGateway'], '${{ needs.gate.outputs.gateway }}')
        self.assertEqual(refs['parthu-reddy/IdentityService'], '${{ needs.gate.outputs.identity }}')
        self.assertEqual(refs['parthu-reddy/Deployment'], '${{ needs.gate.outputs.deployment }}')
        # and the gate reads exactly those three commits from deploy/java-integration.json
        self.assertIn("(('gateway', 'ApiGateway'), ('identity', 'IdentityService'), ('deployment', 'Deployment'))", self.text)

    def test_java_pin_file_names_every_repository_by_full_commit(self):
        pinned = json.loads((ROOT/'deploy/java-integration.json').read_text())
        for name in ('ApiGateway', 'IdentityService', 'Deployment'):
            self.assertRegex(pinned[name], r'^[0-9a-f]{40}$', name)

    def test_only_the_pins_job_can_write(self):
        writers = [name for name, job in self.workflow['jobs'].items() if job.get('permissions', {}).get('contents') == 'write']
        self.assertEqual(writers, ['pins'])
        self.assertEqual(self.workflow['permissions'], {'contents': 'read'})


class Pins(unittest.TestCase):
    def write(self, folder, overrides=None):
        for name in pins.IMAGES:
            (folder/f'{name}.env').write_text((overrides or {}).get(name, pin_text(name)))

    def test_complete_pins_render_digest_references(self):
        with tempfile.TemporaryDirectory() as folder:
            self.write(Path(folder))
            images = pins.compose_images(Path(folder))
        self.assertEqual(set(images), {v for v in pins.IMAGES.values() if v})
        # stack.environment renders a complete pin set (a map-data image given twice would raise TypeError).
        env = stack.environment(None, stack.load_config(), images)
        self.assertIn(f"MAPS_PUBLIC_IMAGE={images['MAPS_PUBLIC_IMAGE']}", env.splitlines())
        for ref in images.values():
            self.assertRegex(ref, r'^hyd\.ocir\.io/axboggo7hxqm/maps/[a-z-]+:abc123@sha256:[0-9a-f]{64}$')

    def test_each_defect_is_refused_by_name(self):
        cases = {
            'missing digest': pin_text('app').replace(f'APP_DIGEST={DIGEST}\n', ''),
            'short digest': pin_text('app', digest='sha256:abc'),
            'mutable tag': pin_text('app', tag='latest'),
            'empty tag': pin_text('app', tag=''),
            'no source': pin_text('app', source=''),
            'extra key': pin_text('app') + 'APP_REPOSITORY=food-delivery/api-gateway\n',
        }
        for label, text in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as folder:
                self.write(Path(folder), {'app': text})
                found, failures = pins.load(Path(folder))
                self.assertEqual(len(failures), 1, failures)
                self.assertTrue(failures[0].startswith('app:'), failures)
                with self.assertRaises(pins.PinError):
                    pins.compose_images(Path(folder))

    def test_missing_and_unknown_pins_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            self.write(Path(folder))
            (Path(folder)/'gateway.env').unlink()
            (Path(folder)/'stray.env').write_text(pin_text('app'))
            _, failures = pins.load(Path(folder))
        self.assertEqual(sorted(f.split(':')[0] for f in failures), ['gateway', 'stray'])

    def test_only_the_maps_tenancy_registry_is_accepted(self):
        # The labouffe tenancy (axekmbadoczl) is refused even under a maps/ path.
        for value in ('hyd.ocir.io/axekmbadoczl/food-delivery', 'hyd.ocir.io/axekmbadoczl/maps',
                      'hyd.ocir.io/axboggo7hxqm/food-delivery', 'hyd.ocir.io/axboggo7hxqm/maps/extra', 'hyd.ocir.io/other/maps'):
            with self.subTest(value), mock.patch.object(pins, 'CONFIG', Path(tempfile.mkdtemp())/'c.json') as config:
                config.write_text(json.dumps({'registry': value}))
                with self.assertRaises(pins.PinError):
                    pins.registry()
        self.assertEqual(pins.registry(), 'hyd.ocir.io/axboggo7hxqm/maps')

    def test_every_compose_image_has_a_pin(self):
        variables = set()
        for name in ('compose.production.json', 'compose.local-identity.json'):
            for spec in json.loads((ROOT/'deploy'/name).read_text())['services'].values():
                if spec.get('image'):
                    variables |= set(re.findall(r'\$\{(MAPS_[A-Z_]+_IMAGE)', spec['image']))
        self.assertEqual(variables, {v for v in pins.IMAGES.values() if v})


class PostgisInputs(unittest.TestCase):
    def test_init_scripts_are_the_bytes_p02_recorded(self):
        expected = {'initdb-postgis.sh': '4d49631c59a1b93edcd0b1b068a5fe019e2b473404ddf7be015a28d4da4fe8a2',
                    'update-postgis.sh': '82856e186ddecaa6a9569203ff7b6e925162436fe211f776b804ccdc977f1a8b'}
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((ROOT/'deploy/postgis'/name).read_bytes()).hexdigest(), digest, name)

    def test_the_init_script_is_sourced_not_executed(self):
        # docker-entrypoint.sh executes an executable init script, which then lacks the sourced `psql` array and fails
        # a fresh initdb with exit 127 (observed on the VM, 3 Dec 2026). The image must install it non-executable.
        text = (ROOT/'deploy/Dockerfile.postgis').read_text()
        mode = re.search(r'COPY --chmod=([0-7]+) deploy/postgis/initdb-postgis\.sh /docker-entrypoint-initdb\.d/', text)
        self.assertIsNotNone(mode)
        self.assertEqual(int(mode.group(1), 8) & 0o111, 0)

    def test_dockerfile_pins_the_recorded_base_and_package(self):
        recorded = json.loads((ROOT/'config/toolchain/postgis-native-arm64.json').read_text())
        text = (ROOT/'deploy/Dockerfile.postgis').read_text()
        self.assertIn(f"FROM {recorded['base_image']}\n", text)
        self.assertIn(f"ARG POSTGIS_VERSION={recorded['postgis_package_version']}\n", text)
        # Both packages are fetched by URL with a checksum, never resolved by apt from whatever the suite serves.
        fetched = re.findall(r'ADD --checksum=sha256:([0-9a-f]{64}) \\\n\s+(\S+)', text)
        self.assertEqual(len(fetched), 2)
        for _, url in fetched:
            self.assertIn(recorded['postgis_package_version'].replace('+', '+'), url)
        self.assertNotIn('postgresql-18-postgis-3=', text)


class RegistryLogin(unittest.TestCase):
    def test_login_is_interactive_root_and_pull_only_with_no_secret_in_argv(self):
        target = dict(host='192.0.2.1', user='ubuntu', ssh_key_path='/k')
        with mock.patch.object(registry_login.remote, 'load_target', return_value=target), \
                mock.patch.object(registry_login.subprocess, 'run', return_value=mock.Mock(returncode=0)) as run:
            self.assertEqual(registry_login.main(), 0)
        argv = run.call_args.args[0]
        self.assertEqual(argv[:2], ['ssh', '-t'])
        self.assertIn('BatchMode=no', argv)
        self.assertNotIn('BatchMode=yes', argv)
        self.assertEqual(argv[-1], 'sudo docker login hyd.ocir.io -u axboggo7hxqm/maps-vm-puller')
        self.assertFalse(any(a.startswith(('-p', '--password')) or 'password' in a for a in argv))


class RunningImages(unittest.TestCase):
    PINNED = {'MAPS_APP_IMAGE': f'hyd.ocir.io/axboggo7hxqm/maps/app:abc@{DIGEST}'}

    def test_matching_digest_and_platform_pass(self):
        found = {'edge': dict(variable='MAPS_APP_IMAGE', digests=[f'hyd.ocir.io/axboggo7hxqm/maps/app@{DIGEST}'], platform='linux/arm64')}
        self.assertEqual(stack.image_checks(found, self.PINNED), {'image:edge': True})

    def test_wrong_digest_or_platform_fails_by_service(self):
        other = 'sha256:' + 'cd' * 32
        for label, item in {
            'digest': dict(variable='MAPS_APP_IMAGE', digests=[f'hyd.ocir.io/axboggo7hxqm/maps/app@{other}'], platform='linux/arm64'),
            'platform': dict(variable='MAPS_APP_IMAGE', digests=[f'hyd.ocir.io/axboggo7hxqm/maps/app@{DIGEST}'], platform='linux/amd64'),
            'unpinned': dict(variable=None, digests=[], platform='linux/arm64'),
        }.items():
            with self.subTest(label):
                self.assertEqual(stack.image_checks({'edge': item}, self.PINNED), {'image:edge': False})


if __name__ == '__main__':
    unittest.main()
