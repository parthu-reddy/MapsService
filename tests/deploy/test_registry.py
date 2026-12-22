"""Phase 6: images from the publish-images workflow into OCIR maps/, pinned by tag and digest (scripts/deploy/pins.py),
and the running-digest check in scripts/deploy/stack.py. No registry, host or Docker daemon is contacted."""
import base64
import contextlib
import hashlib
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import build_provenance  # noqa: E402
import ocir_cleanup  # noqa: E402
import operate  # noqa: E402
import pins  # noqa: E402
import registry_login  # noqa: E402
import stack  # noqa: E402

WORKFLOW = ROOT/'.github/workflows/publish-images.yml'
# Built at runtime so this file does not itself name the image test_no_live_file_runs_the_upstream_valhalla_image bans.
UPSTREAM_VALHALLA = 'ghcr.io/' + 'valhalla/valhalla'
DIGEST = 'sha256:' + 'ab' * 32


def load_workflow(path=WORKFLOW):
    """Parsed with a real YAML loader. PyYAML is not installed; Ruby's Psych is. YAML 1.1 reads the `on:` key as true."""
    out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))', str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


COMMIT = 'c' * 40
INPUTS = 'd' * 64
BUILT = '2026-12-23T10:00:00Z'


def pin_text(name, tag='abc123', digest=DIGEST, source='MapsService@'+COMMIT, commit=COMMIT, inputs=INPUTS, built=BUILT):
    prefix = name.upper().replace('-', '_')
    values = dict(TAG=tag, DIGEST=digest, SOURCE=source, COMMIT=commit, INPUTS=inputs, BUILT=built)
    return ''.join(f'{prefix}_{key}={value}\n' for key, value in values.items())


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
        pushed = set(re.findall(r'\$\{\{ env\.REGISTRY \}\}/([a-z-]+)[:,]', self.text))  # by tag, or by digest (valhalla's halves)
        mirrored = set(re.search(r'for name in ([a-z ]+); do', self.text).group(1).split())
        self.assertEqual(pushed | mirrored, set(pins.IMAGES))
        written = set(re.findall(r'^\s+write ([a-z-]+) ', self.text, re.M))
        self.assertEqual(written, set(pins.IMAGES))

    def test_java_checkouts_use_the_pinned_commits(self):
        refs = {step['with']['repository']: step['with']['ref'] for step in self.steps()
                if step.get('with', {}).get('repository', '').startswith('parthu-reddy/')}
        self.assertEqual(refs['parthu-reddy/ApiGateway'], '${{ needs.gate.outputs.gateway }}')
        self.assertEqual(refs['parthu-reddy/Deployment'], '${{ needs.gate.outputs.deployment }}')
        self.assertEqual(set(refs), {'parthu-reddy/ApiGateway', 'parthu-reddy/Deployment'})  # IdentityService is built locally only
        # and the gate reads exactly those two commits from deploy/java-integration.json
        self.assertIn("(('gateway', 'ApiGateway'), ('deployment', 'Deployment'))", self.text)

    def test_java_pin_file_names_every_repository_by_full_commit(self):
        pinned = json.loads((ROOT/'deploy/java-integration.json').read_text())
        for name in ('ApiGateway', 'Deployment'):
            self.assertRegex(pinned[name], r'^[0-9a-f]{40}$', name)

    def test_only_the_pins_job_can_write(self):
        writers = [name for name, job in self.workflow['jobs'].items() if job.get('permissions', {}).get('contents') == 'write']
        self.assertEqual(writers, ['pins'])
        self.assertEqual(self.workflow['permissions'], {'contents': 'read'})

    def test_cleanup_runs_after_pins_and_deletes_old_ocir_images(self):
        cleanup = self.workflow['jobs']['cleanup']
        self.assertEqual(cleanup['needs'], 'pins')
        checkout = cleanup['steps'][0]
        self.assertEqual(checkout['with'].get('ref'), 'main')
        self.assertEqual(checkout['with'].get('persist-credentials'), False)
        self.assertEqual(checkout['with'].get('fetch-depth'), 0)  # pin history finds re-tagged earlier builds
        delete_step = cleanup['steps'][1]
        self.assertEqual(delete_step['run'], 'python3 scripts/deploy/ocir_cleanup.py --apply')
        self.assertEqual(delete_step['env'], {
            'OCIR_USERNAME': '${{ secrets.OCIR_USERNAME }}',
            'OCIR_TOKEN': '${{ secrets.OCIR_TOKEN }}',
        })


class BuildProvenance(unittest.TestCase):
    """The app job builds every image binary into out/ inside the checkout. Go stamps each binary with the checkout's
    revision and vcs.modified, and untracked files count, so all but the first binary came out +dirty until out/ was
    ignored. build_provenance.py stops the job on such a binary; these tests build real ones the same way."""
    # The pinned local toolchain, or the one setup-go puts on PATH in foundation-checks.
    PINNED_GO = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
    GO = PINNED_GO if PINNED_GO.exists() else Path(shutil.which('go') or PINNED_GO)

    def test_the_app_job_checks_every_binary_after_the_last_build(self):
        job = load_workflow()['jobs']['app']
        run = next(step['run'] for step in job['steps'] if 'go build' in step.get('run', ''))
        lines = [line.strip() for line in run.splitlines() if line.strip() and not line.strip().startswith('#')]
        self.assertEqual(lines[-1], 'python3 scripts/deploy/build_provenance.py --revision "$GITHUB_SHA" out/*/*')
        self.assertTrue(all(line.startswith(('mkdir', 'for name', 'go build')) for line in lines[:-1]), lines)
        self.assertTrue(all(' -o out/' in line or ' -o "out/' in line for line in lines if 'go build' in line))

    def test_the_build_folder_is_ignored(self):
        out = subprocess.run(['git', 'check-ignore', '--no-index', 'out/app/maps-edge'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)

    def build_two(self, ignore):
        if not self.GO.exists():
            self.skipTest('pinned Go toolchain not installed')
        repo = Path(self.enterContext(tempfile.TemporaryDirectory(prefix='provenance-')))
        git = lambda *a: subprocess.run(['git', '-c', 'user.email=t@t', '-c', 'user.name=t', *a], cwd=repo,
                                        check=True, capture_output=True, text=True).stdout.strip()
        git('init', '-q')
        (repo/'go.mod').write_text('module probe\ngo 1.27\n')
        (repo/'main.go').write_text('package main\n\nfunc main() {}\n')
        if ignore:
            (repo/'.gitignore').write_text('/out/\n')
        git('add', '.')
        git('commit', '-qm', 'probe')
        env = {**os.environ, 'GOTOOLCHAIN': 'local', 'GOFLAGS': '-mod=readonly', 'GOTELEMETRY': 'off',
               'GOCACHE': str(ROOT/'.tools/go-cache')}
        (repo/'out/app').mkdir(parents=True)
        for name in ('first', 'second'):
            subprocess.run([str(self.GO), 'build', '-trimpath', '-o', f'out/app/{name}', '.'], cwd=repo, env=env, check=True)
        return git('rev-parse', 'HEAD'), [str(repo/'out/app/first'), str(repo/'out/app/second')]

    def check(self, revision, binaries):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = build_provenance.main(['--go', str(self.GO), '--revision', revision, *binaries])
        return code, output.getvalue()

    def test_ignored_build_folder_gives_clean_binaries_of_the_commit(self):
        revision, binaries = self.build_two(ignore=True)
        self.assertEqual(self.check(revision, binaries)[0], 0)

    def test_untracked_output_marks_later_binaries_dirty_and_fails(self):
        revision, binaries = self.build_two(ignore=False)
        code, output = self.check(revision, binaries)
        self.assertEqual(code, 1)
        self.assertIn('first: clean build', output)  # built before any output existed
        self.assertIn("second: vcs.modified='true'", output)

    def test_another_revision_fails(self):
        _, binaries = self.build_two(ignore=True)
        code, output = self.check('0' * 40, binaries[:1])
        self.assertEqual(code, 1)
        self.assertIn('is not ' + repr('0' * 40), output)

    def test_binary_without_git_info_fails(self):
        self.assertEqual(build_provenance.problems({}, 'a' * 40)[0], 'no git build info')


class Pins(unittest.TestCase):
    def write(self, folder, overrides=None):
        for name in pins.IMAGES:
            (folder/f'{name}.env').write_text((overrides or {}).get(name, pin_text(name)))

    def test_committed_pins_are_exactly_the_images(self):
        # A pin left behind for an image no longer published (or a missing one) fails `pins.py --check` in publish-images.
        found, failures = pins.load()
        self.assertEqual(failures, [])
        self.assertEqual(set(found), set(pins.IMAGES))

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

    def refused(self, text, name='app'):
        with self.assertRaises(pins.PinError) as caught:
            pins.parse(name, text)
        self.assertTrue(str(caught.exception).startswith(f'{name}:'), caught.exception)
        return str(caught.exception)

    def test_a_complete_pin_parses_to_its_six_values(self):
        self.assertEqual(pins.parse('app', pin_text('app')), dict(
            tag='abc123', digest=DIGEST, source='MapsService@'+COMMIT, commit=COMMIT, inputs=INPUTS, built=BUILT))
        # A source that names something else is left as written; one with a Dockerfile after the commit still agrees.
        for source in ('ApiGateway@'+'e'*40, f'ghcr.io/maplibre/martin:2.0.0@{DIGEST}', f'MapsService@{COMMIT} deploy/Dockerfile.proxy'):
            with self.subTest(source):
                self.assertEqual(pins.parse('app', pin_text('app', source=source))['source'], source)
        self.assertEqual(pins.parse('app', pin_text('app', built='2028-02-29T23:59:59Z'))['built'], '2028-02-29T23:59:59Z')

    def test_every_key_is_required_once_and_never_empty(self):
        lines = pin_text('app').splitlines(keepends=True)
        self.assertEqual(len(lines), 6)
        for index, line in enumerate(lines):
            key = line.partition('=')[0]
            cases = {'missing': ''.join(lines[:index] + lines[index+1:]),
                     'empty': ''.join(lines[:index] + [key+'=\n'] + lines[index+1:]),
                     'twice': pin_text('app') + line,
                     'space in the key': ''.join(lines[:index] + [' '+line] + lines[index+1:]),
                     'space after the value': ''.join(lines[:index] + [line[:-1]+' \n'] + lines[index+1:])}
            for label, text in cases.items():
                with self.subTest(key=key, case=label):
                    self.refused(text)
            with self.subTest(key=key, case='twice'):
                self.assertIn('twice', self.refused(cases['twice']))

    def test_the_fingerprint_is_64_lowercase_hex_without_a_prefix(self):
        for value in ('sha256:'+INPUTS, 'd'*63, 'd'*65, 'D'*64, 'g'*64, INPUTS+'\r', INPUTS+'\x0c'):
            with self.subTest(repr(value)):
                self.refused(pin_text('app', inputs=value))

    def test_the_build_time_is_a_real_utc_time_in_one_form(self):
        for value in ('2026-12-23T10:00:00+00:00', '2026-12-23T10:00:00', '2026-02-30T10:00:00Z', '2027-02-29T10:00:00Z',
                      '2026-13-01T10:00:00Z', '2026-12-23T24:00:00Z', '2026-12-23T10:00:60Z', '2026-12-23 10:00:00Z',
                      '2026-12-23t10:00:00z', '2026-1-23T10:00:00Z', '2026-12-23T10:00:00.5Z', BUILT+' ', ' '+BUILT,
                      BUILT+'x', BUILT+'+05:30', BUILT+'\r', BUILT+'\x0c', BUILT+'\u2028', '\uff12026-12-23T10:00:00Z'):
            with self.subTest(repr(value)):
                self.refused(pin_text('app', built=value))

    def test_the_commit_is_full_and_the_one_the_source_names(self):
        for value in ('c'*39, 'c'*41, 'C'*40, 'abc123'):
            with self.subTest(value):
                self.refused(pin_text('app', commit=value, source='ApiGateway@x'))
        for source in ('MapsService@'+'e'*40, 'MapsService@'+COMMIT[:12], f'MapsService@{"e"*40} deploy/Dockerfile.proxy',
                       'MapsService@', f'MapsService@{COMMIT} MapsService@{"e"*40}'):
            with self.subTest(source):
                self.assertIn('another commit', self.refused(pin_text('app', source=source)))

    def test_load_lists_every_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            self.write(Path(folder), {'app': pin_text('app', inputs=''), 'tools': pin_text('tools', built=''),
                                      'caddy': pin_text('caddy', commit='')})
            found, failures = pins.load(Path(folder))
        self.assertEqual(sorted(f.split(':')[0] for f in failures), ['app', 'caddy', 'tools'])
        self.assertEqual(set(found), set(pins.IMAGES) - {'app', 'caddy', 'tools'})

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
        for name in operate.COMPOSE_FILES:  # the Maps server's compose files
            for spec in json.loads((ROOT/'deploy'/name).read_text())['services'].values():
                if spec.get('image'):
                    variables |= set(re.findall(r'\$\{(MAPS_[A-Z_]+_IMAGE)', spec['image']))
        self.assertEqual(variables, {v for v in pins.IMAGES.values() if v})


class PostgisInputs(unittest.TestCase):
    def test_init_scripts_are_the_bytes_p02_recorded(self):
        expected = {'initdb-postgis.sh': '744cb9cb0b66cbc5116f1527db7707df11ef704b936e098ca25af6f936c6310d',
                    'update-postgis.sh': 'c83ace991982ed10f5d40511ee114c66f41718cd193910003438ba349b80cb31'}
        for name, digest in expected.items():
            self.assertEqual(hashlib.sha256((ROOT/'deploy/postgis'/name).read_bytes()).hexdigest(), digest, name)

    def test_the_init_script_is_sourced_not_executed(self):
        # docker-entrypoint.sh executes an executable init script, which then lacks the sourced `psql` array and fails
        # a fresh initdb with exit 127 (observed on the VM, 3 Dec 2026). The image must install it non-executable.
        text = (ROOT/'deploy/Dockerfile.postgis').read_text()
        mode = re.search(r'COPY --chmod=([0-7]+) deploy/postgis/initdb-postgis\.sh /docker-entrypoint-initdb\.d/', text)
        self.assertIsNotNone(mode)
        self.assertEqual(int(mode.group(1), 8) & 0o111, 0)

    def test_dockerfile_builds_the_pinned_postgis_release_and_proves_it_loads(self):
        text = (ROOT/'deploy/Dockerfile.postgis').read_text()
        version = re.search(r'POSTGIS_VERSION=(\d+\.\d+\.\d+)', text).group(1)
        self.assertEqual(version, '3.6.4')
        # The release tarball is fetched by URL with a checksum, never resolved from whatever a package suite serves.
        fetched = re.findall(r'ADD --checksum=sha256:[0-9a-f]{64} \\\n\s+(\S+)', text)
        self.assertEqual(fetched, [f'https://download.osgeo.org/postgis/source/postgis-{version}.tar.gz'])
        # Every extension Maps creates is created in a throwaway cluster, and the loaded library must be that version.
        check = re.search(r"CREATE EXTENSION postgis;.*CREATE EXTENSION postgis_raster;", text)
        self.assertIsNotNone(check)
        self.assertIn('[ "$(gosu postgres psql -Atc \'SELECT postgis_lib_version()\')" = "${POSTGIS_VERSION}" ]', text)
        # The shipped gosu (Go 1.24.6) is replaced by one built from the gosu 1.20 tag with the current Go.
        self.assertIn('ADD --keep-git-dir=false https://github.com/tianon/gosu.git#29b939aa5bd4dc588af765b8248f6e39150d2565 /src', text)
        self.assertIn('COPY --from=gosu /gosu /usr/local/bin/gosu', text)
        self.assertIn('apk del .build-deps', text)


class DerivedImages(unittest.TestCase):
    """Images Maps builds on an upstream base: each base is pinned by digest and the fixed packages are applied."""
    FILES = {'Dockerfile.postgis': 'apk upgrade --no-cache', 'Dockerfile.proxy': 'apk upgrade --no-cache',
             'Dockerfile.cache': 'apk upgrade --no-cache', 'Dockerfile.identity-cache': 'apk upgrade --no-cache',
             'Dockerfile.search': 'apt-get -y --no-install-recommends upgrade',
             'Dockerfile.planetiler': 'apt-get -y --no-install-recommends upgrade',
             'Dockerfile.valhalla': 'apt-get -y --no-install-recommends upgrade'}

    def test_every_base_is_digest_pinned_and_updated(self):
        for name, upgrade in self.FILES.items():
            with self.subTest(name):
                text = (ROOT/'deploy'/name).read_text()
                bases = re.findall(r'^FROM (\S+)', text, re.M)
                self.assertTrue(bases)
                for base in bases:
                    self.assertRegex(base, r'^(docker\.io|ghcr\.io)/[a-z0-9./-]+:[\w.-]+@sha256:[0-9a-f]{64}$')
                self.assertIn(upgrade, text)
                workflow = (ROOT/'.github/workflows/publish-images.yml').read_text()
                self.assertIn(f'file: deploy/{name}\n', workflow)

    def test_valhalla_runtime_is_the_pin_and_its_identity_is_the_upstream_build(self):
        text = (ROOT/'deploy/Dockerfile.valhalla').read_text()
        self.assertEqual(re.findall(r'^FROM (\S+)', text, re.M),
                         [UPSTREAM_VALHALLA+':3.9.3@sha256:cf618ccafdead96829282acc81a70aa00947c2f28ddcf118f0194acf2fbc7e9d'])
        self.assertNotIn('USER', text)  # upstream's runtime user is kept
        # Both platforms are published, each built natively (no QEMU), then joined into the one pinned index.
        workflow = WORKFLOW.read_text()
        self.assertNotIn('setup-qemu-action', workflow)
        for arch, runner in (('arm64', 'ubuntu-24.04-arm'), ('amd64', 'ubuntu-24.04')):
            leg = workflow.split(f'\n  valhalla-{arch}:\n', 1)[1].split('\n  valhalla', 1)[0]
            self.assertIn(f'runs-on: {runner}\n', leg)
            self.assertEqual(leg.count(f'platforms: linux/{arch}\n'), 2, 'build and retry')
            self.assertEqual(leg.count('push-by-digest=true'), 2)
        job = workflow.split('\n  valhalla:\n', 1)[1].split('\n  gateway:\n', 1)[0]
        self.assertIn('needs: [valhalla-arm64, valhalla-amd64]', job)
        self.assertIn('docker buildx imagetools create --tag "$image:$GITHUB_SHA" "$image@$ARM64" "$image@$AMD64"', job)
        self.assertIn('[ "$platforms" = "linux/amd64 linux/arm64" ]', job)
        # The identity graphs, saved routes and road-inventory seals record: one value, upstream 3.9.3, never run.
        identity = re.search(r'^const EngineImage = "([^"]+)"$', (ROOT/'internal/routinggraph/bundle.go').read_text(), re.M)[1]
        sdk = json.loads(pins.NATIVE_ROAD_SDK.read_text())
        self.assertEqual(sdk['engine_identity'], identity)
        self.assertTrue(identity.startswith(UPSTREAM_VALHALLA+':3.9.3@sha256:'))
        # Everything that runs Valhalla runs the pin.
        pinned = pins.reference('valhalla', pins.load()[0]['valhalla'])
        self.assertEqual(sdk['image'], pinned)
        self.assertEqual(json.loads(pins.CANDIDATES.read_text())['images']['valhalla']['platforms'],
                         {'linux/amd64': pinned, 'linux/arm64': pinned})
        self.assertEqual(pins.ROUTING_DOCKERFILE.read_text().splitlines()[0], f'FROM {pinned}')

    def test_no_live_file_runs_the_upstream_valhalla_image(self):
        # Only the identity holders, the pin's own base and the frozen operator policies (which the national routing
        # build now refuses, as it refuses the old basemap policies) may name upstream Valhalla.
        allowed = {'internal/routinggraph/bundle.go', 'config/toolchain/native-road-sdk.json', 'deploy/Dockerfile.valhalla',
                   'config/operator/national-routing.local.policy.json',
                   'config/operator/national-routing.local.stage-isolated.policy.json'}
        historical = ('evidence/', 'execution/', 'docs/', 'phased-plan/', 'PROGRESS.md')
        named = subprocess.run(['git', 'grep', '-l', UPSTREAM_VALHALLA], cwd=ROOT, capture_output=True, text=True).stdout.split()
        self.assertEqual(sorted(path for path in named if not path.startswith(historical) and path not in allowed), [])

    def test_planetiler_takes_the_fixed_parquet_jackson_by_checksum_and_drops_the_old_one(self):
        text = (ROOT/'deploy/Dockerfile.planetiler').read_text()
        self.assertRegex(text, r'ADD --checksum=sha256:[0-9a-f]{64} \\\n\s+https://repo1\.maven\.org/maven2/org/apache/parquet/'
                               r'parquet-jackson/1\.18\.2/parquet-jackson-1\.18\.2\.jar ')
        self.assertIn('rm /app/libs/parquet-jackson-1.18.1.jar', text)
        self.assertIn("! grep -q 'parquet-jackson-1.18.1' /app/jib-classpath-file", text)

    def test_caddy_is_the_pinned_commit_with_its_go_modules_verified(self):
        # The proxy is proxy/cmd/caddy: Caddy at commit 31f9f0cb99 plus the Maps admission handler (P14-T006 front door).
        text = (ROOT/'deploy/Dockerfile.proxy').read_text()
        mod = (ROOT/'proxy/go.mod').read_text()
        self.assertIn('github.com/caddyserver/caddy/v2 v2.11.8-0.20261106223313-31f9f0cb9949', mod)
        self.assertIn('golang.org/x/crypto v0.60.0', mod)
        self.assertIn('golang.org/x/net v0.64.0', mod)
        self.assertNotIn('replace', mod)
        self.assertNotIn('go-jose/go-jose/v3', (ROOT/'proxy/go.sum').read_text())
        self.assertIn('ENV CGO_ENABLED=0 GOTOOLCHAIN=local GOFLAGS=-mod=readonly', text)
        self.assertIn('RUN go mod download && go mod verify', text)
        self.assertIn('go build -trimpath', text)
        self.assertIn('./cmd/caddy', text)
        self.assertIn("/caddy list-modules | grep -qx 'http.handlers.maps_admission'", text)
        self.assertIn("grep -q 'github.com/caddyserver/caddy/v2[[:space:]]*v2.11.8-0.20261106223313-31f9f0cb9949'", text)
        for banned in ('GOFLAGS=-mod=mod', 'GONOSUMDB', 'GOSUMDB=off', 'GOPROXY=direct', 'go get', 'go mod tidy'):
            self.assertNotIn(banned, text)
        main = (ROOT/'proxy/cmd/caddy/main.go').read_text()
        self.assertIn('_ "github.com/caddyserver/caddy/v2/modules/standard"', main)
        self.assertIn('_ "mapsservice.local/proxy/admission"', main)


class SyncReferences(unittest.TestCase):
    def test_local_stack_and_search_build_name_exactly_the_pins(self):
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            (folder/'pins').mkdir()
            for name in pins.IMAGES:
                (folder/'pins'/f'{name}.env').write_text(pin_text(name, digest='sha256:'+hashlib.sha256(name.encode()).hexdigest()))
            paths = {key: folder/path.name for key, path in pins.SYNCED.items()}
            paths['stack'].write_text(json.dumps({'scope': 's', 'postgis': 'old', 'gateway': 'old', 'cache': 'old', 'postgis_platform': 'linux/arm64'}))
            paths['search'].write_text(json.dumps({'engine_image': 'old', 'engine_version': '5.3.2'}))
            paths['candidates'].write_text(json.dumps({'images': {'martin': {'tag_reference': 'm'}, 'planetiler': {
                'tag_reference': 'old', 'source': 's', 'platforms': {'linux/arm64': 'old', 'linux/amd64': 'old'}}, 'valhalla': {
                'tag_reference': 'old', 'source': 'v', 'platforms': {'linux/arm64': 'old'}}}}))
            paths['planetiler_go'].write_text('old')
            paths['valhalla_go'].write_text('old')
            paths['road_sdk'].write_text(json.dumps({'version': 1, 'image': 'old', 'engine_identity': 'id'}))
            paths['routing_dockerfile'].write_text('FROM old\nCOPY a /a\n')
            paths['discovery_dockerfile'].write_text('FROM old\nCOPY b /b\n')
            sync = lambda: pins.sync_references(folder/'pins', paths)
            sync()
            found, _ = pins.load(folder/'pins')
            stack_images, search = json.loads(paths['stack'].read_text()), json.loads(paths['search'].read_text())
            planetiler, valhalla = (pins.reference(name, found[name]) for name in ('planetiler', 'valhalla'))
            self.assertEqual(json.loads(paths['candidates'].read_text()), {'images': {'martin': {'tag_reference': 'm'}, 'planetiler': {
                'tag_reference': planetiler.rsplit('@', 1)[0], 'source': 's', 'platforms': {'linux/arm64': planetiler}}, 'valhalla': {
                'tag_reference': valhalla.rsplit('@', 1)[0], 'source': 'v', 'platforms': {'linux/amd64': valhalla, 'linux/arm64': valhalla}}}})
            self.assertEqual(paths['planetiler_go'].read_text(), pins.generated_go('planetiler', planetiler))
            self.assertIn(f'const PlanetilerImage = "{planetiler}"\n', paths['planetiler_go'].read_text())
            self.assertIn(f'const ValhallaImage = "{valhalla}"\n', paths['valhalla_go'].read_text())
            self.assertEqual(json.loads(paths['road_sdk'].read_text()), {'version': 1, 'image': valhalla, 'engine_identity': 'id'})
            self.assertEqual(paths['routing_dockerfile'].read_text(), f'FROM {valhalla}\nCOPY a /a\n')
            self.assertEqual(paths['discovery_dockerfile'].read_text(), f"FROM {pins.reference('nominatim', found['nominatim'])}\nCOPY b /b\n")
            self.assertEqual({k: stack_images[k] for k in ('postgis', 'gateway', 'cache')},
                             {key: pins.reference(name, found[name]) for key, name in pins.STACK_PINS.items()})
            self.assertEqual(stack_images['gateway'], pins.reference('caddy', found['caddy']))
            self.assertEqual(stack_images['postgis_platform'], 'linux/arm64')
            self.assertEqual(search, {'engine_image': pins.reference('nominatim', found['nominatim']), 'engine_version': '5.3.2'})
            # An incomplete pin set, or a Dockerfile whose first line is not its FROM, changes nothing.
            before = {key: path.read_text() for key, path in paths.items()}
            paths['routing_dockerfile'].write_text('# x\nFROM old\n')
            before['routing_dockerfile'] = paths['routing_dockerfile'].read_text()
            with self.assertRaises(pins.PinError):
                sync()
            self.assertEqual({key: path.read_text() for key, path in paths.items()}, before)
            (folder/'pins'/'cache.env').unlink()
            with self.assertRaises(pins.PinError):
                sync()
            self.assertEqual({key: path.read_text() for key, path in paths.items()}, before)

    def test_checked_in_references_are_exactly_the_current_pins(self):
        # Publishing deletes every unpinned Maps image, so a reference that drifts from deploy/pins names a deleted image.
        with tempfile.TemporaryDirectory() as raw:
            copies = {key: Path(raw)/path.name for key, path in pins.SYNCED.items()}
            for key, path in pins.SYNCED.items():
                copies[key].write_text(path.read_text())
            pins.sync_references(pins.PINS, copies)
            for key, path in pins.SYNCED.items():
                self.assertEqual(copies[key].read_text(), path.read_text(), f'{path.relative_to(ROOT)} is not the current pin; '
                                 'run python3 scripts/deploy/pins.py --sync-references')

    def test_the_pins_job_syncs_and_commits_the_references(self):
        text = (ROOT/'.github/workflows/publish-images.yml').read_text()
        self.assertIn('python3 scripts/deploy/pins.py --check\n            python3 scripts/deploy/pins.py --sync-references\n', text)
        synced = ' '.join(str(path.relative_to(ROOT)) for path in pins.SYNCED.values())
        self.assertIn(f'git add deploy/pins {synced}\n', text)


class PinsJob(unittest.TestCase):
    """The `pins` job's own run script, taken from the workflow and run by bash in a scratch repository with a bare origin.
    pins.py is the real one; image_inputs.py, date and sleep are stubs."""
    OUTPUTS = dict(APP='app', TOOLS='tools', POSTGIS='postgis', GATEWAY='gateway', CADDY='caddy', CACHE='cache', REDIS='redis',
                   PUBLIC='public', ASSETS='assets', MARTIN='martin', RELEASE='release', VALHALLA='valhalla',
                   NOMINATIM='nominatim', PLANETILER='planetiler')
    GATEWAY_COMMIT = 'e' * 40
    MARTIN_SOURCE = 'ghcr.io/maplibre/martin:2.0.0@sha256:' + '9' * 64
    STUB = '''import json, subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
with open(here/'calls', 'a') as log:
    log.write(' '.join(sys.argv[1:]) + '\\n')
assert sys.argv[1] == '--commit' and sys.argv[3:] == ['--json'], sys.argv
subprocess.run(['git', 'cat-file', '-e', sys.argv[2] + '^{commit}'], check=True)
answer = json.loads((here/'answer.json').read_text())
print(json.dumps(answer['fingerprints'], indent=2))
sys.exit(answer['exit'])
'''

    def test_the_checkout_has_the_built_commit(self):
        checkout = load_workflow()['jobs']['pins']['steps'][0]
        self.assertEqual(checkout['with'], {'ref': 'main', 'fetch-depth': 0})

    def test_the_real_fingerprint_output_names_exactly_the_pins(self):
        out = subprocess.run([sys.executable, str(ROOT/'scripts/deploy/image_inputs.py'), '--commit', 'HEAD', '--json'],
                             capture_output=True, text=True, check=True).stdout
        found = json.loads(out)
        self.assertEqual(set(found), set(pins.IMAGES))
        for value in found.values():
            self.assertRegex(value, r'^[0-9a-f]{64}$')

    def run_job(self, raw, fingerprints=None, exit_code=0, reject_first_push=False):
        folder = Path(raw)
        work, origin, tools = folder/'work', folder/'origin.git', folder/'bin'
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')

        def git(*args, cwd=work):
            return subprocess.run(['git', *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(origin)], env=env, check=True)
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(work)], env=env, check=True)
        for path in [pins.CONFIG, *pins.SYNCED.values(), ROOT/'scripts/deploy/pins.py']:
            (work/path.relative_to(ROOT)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, work/path.relative_to(ROOT))
        (work/'scripts/deploy/image_inputs.py').write_text(self.STUB)
        answer = {'fingerprints': fingerprints if fingerprints is not None else self.fingerprints(), 'exit': exit_code}
        (work/'scripts/deploy/answer.json').write_text(json.dumps(answer))
        (work/'.gitignore').write_text('__pycache__/\nscripts/deploy/calls\n')
        git('config', 'user.email', 't@example.invalid')
        git('config', 'user.name', 't')
        git('add', '-A')
        git('commit', '-q', '-m', 'built')
        built_commit = git('rev-parse', 'HEAD')
        git('commit', '-q', '--allow-empty', '-m', 'main moved on')
        git('remote', 'add', 'origin', str(origin))
        git('push', '-q', 'origin', 'main')
        before = git('rev-parse', 'main', cwd=origin)
        if reject_first_push:
            hook = origin/'hooks/pre-receive'
            hook.write_text(f'#!/bin/sh\n[ -e "{folder}/rejected" ] || {{ touch "{folder}/rejected"; exit 1; }}\n')
            hook.chmod(0o755)
        tools.mkdir()
        # Each call of date answers one second later, so a time taken again would differ.
        (tools/'date').write_text(f'''#!/bin/sh
[ "$*" = "-u +%Y-%m-%dT%H:%M:%SZ" ] || exit 9
echo x >> "{folder}/dates"
printf '2026-12-23T10:00:%02dZ\\n' "$(wc -l < "{folder}/dates")"
''')
        (tools/'sleep').write_text('#!/bin/sh\nexit 0\n')
        for tool in tools.iterdir():
            tool.chmod(0o755)
        step = load_workflow()['jobs']['pins']['steps'][-1]
        (folder/'run.sh').write_text(step['run'])
        outputs = {key: 'sha256:' + hashlib.sha256(name.encode()).hexdigest() for key, name in self.OUTPUTS.items()}
        self.assertEqual(set(step['env']), {*outputs, 'SHA', 'GATEWAY_COMMIT', 'MARTIN_TAG', 'MARTIN_SOURCE'})
        env.update(outputs, SHA=built_commit, GATEWAY_COMMIT=self.GATEWAY_COMMIT, MARTIN_TAG='upstream-999999999999',
                   MARTIN_SOURCE=self.MARTIN_SOURCE, GITHUB_RUN_ID='1', PATH=f'{tools}{os.pathsep}{env["PATH"]}')
        proc = subprocess.run(['bash', '-e', str(folder/'run.sh')], cwd=work, env=env, capture_output=True, text=True, timeout=120)
        return dict(proc=proc, output=proc.stdout+proc.stderr, sha=built_commit, before=before,
                    after=git('rev-parse', 'main', cwd=origin), calls=(work/'scripts/deploy/calls').read_text().splitlines(),
                    show=lambda path: git('show', f'main:{path}', cwd=origin) + '\n')

    def fingerprints(self):
        return {name: hashlib.sha256(b'in:'+name.encode()).hexdigest() for name in pins.IMAGES}

    def check_pushed(self, run):
        self.assertEqual(run['proc'].returncode, 0, run['output'])
        self.assertNotEqual(run['after'], run['before'])
        self.assertEqual(run['calls'], [f"--commit {run['sha']} --json"])
        self.assertEqual(len(self.OUTPUTS), 14)
        for name in pins.IMAGES:
            with self.subTest(name):
                pin = pins.parse(name, run['show'](f'deploy/pins/{name}.env'))
                source = {'gateway': 'ApiGateway@'+self.GATEWAY_COMMIT, 'martin': self.MARTIN_SOURCE}.get(name)
                if source:
                    self.assertEqual(pin['source'], source)
                else:
                    self.assertEqual(pin['source'].split()[0], 'MapsService@'+run['sha'])
                self.assertEqual(pin['digest'], 'sha256:' + hashlib.sha256(name.encode()).hexdigest())
                self.assertEqual((pin['commit'], pin['inputs'], pin['built']),
                                 (run['sha'], self.fingerprints()[name], '2026-12-23T10:00:01Z'))

    def test_every_pin_gets_the_six_keys(self):
        with tempfile.TemporaryDirectory() as raw:
            self.check_pushed(self.run_job(raw))

    def test_a_push_retry_keeps_the_fingerprints_and_the_build_time(self):
        with tempfile.TemporaryDirectory() as raw:
            run = self.run_job(raw, reject_first_push=True)
            self.assertTrue((Path(raw)/'rejected').exists(), run['output'])
            self.check_pushed(run)

    def test_a_missing_fingerprint_stops_the_job_with_nothing_pushed(self):
        for name in ('app', 'valhalla', 'planetiler'):
            with self.subTest(name), tempfile.TemporaryDirectory() as raw:
                run = self.run_job(raw, {k: v for k, v in self.fingerprints().items() if k != name})
                self.assertNotEqual(run['proc'].returncode, 0, run['output'])
                self.assertIn(f'{name}: no fingerprint for this image', run['output'])
                self.assertEqual(run['after'], run['before'])

    def test_a_failing_fingerprint_script_stops_the_job_with_nothing_pushed(self):
        with tempfile.TemporaryDirectory() as raw:  # it prints a complete answer and still fails
            run = self.run_job(raw, exit_code=1)
            self.assertNotEqual(run['proc'].returncode, 0, run['output'])
            self.assertEqual(run['after'], run['before'])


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


def _digest(label):
    return 'sha256:' + hashlib.sha256(label.encode()).hexdigest()


REAL_REGISTRY_CLIENT = ocir_cleanup.RegistryClient


class FakeOcirServer:
    """In-process OCIR Docker Registry V2 server with Bearer exchange, Link pagination, and OCI indexes."""

    def __init__(self, repos, username='axboggo7hxqm/github-actions-pusher', password='ocir-secret-token',
                 delete_status=202, cascade_children=True, realm_override=None):
        self.repos = repos
        self.username = username
        self.password = password
        self.bearer = 'bearer-token-value'
        self.delete_status = delete_status
        self.cascade_children = cascade_children
        self.realm_override = realm_override
        self.deletes = []
        self.basic_auth_seen = []

        parent = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def send_json(self, code, payload, extra_headers=None):
                body = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                for key, value in (extra_headers or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def authorized_bearer(self):
                return self.headers.get('Authorization') == f'Bearer {parent.bearer}'

            def do_HEAD(self):
                port = self.server.server_address[1]
                realm = parent.realm_override or f'http://127.0.0.1:{port}/20180419/docker/token'
                self.send_response(401)
                self.send_header('Www-Authenticate', f'Bearer realm="{realm}",service="127.0.0.1"')
                self.end_headers()

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path == '/20180419/docker/token':
                    parent.basic_auth_seen.append(self.headers.get('Authorization', ''))
                    expected = 'Basic ' + base64.b64encode(f'{parent.username}:{parent.password}'.encode()).decode()
                    if self.headers.get('Authorization') != expected:
                        self.send_json(401, {'errors': [{'code': 'UNAUTHORIZED'}]})
                        return
                    qs = urllib.parse.parse_qs(parsed.query)
                    scope = (qs.get('scope') or [''])[0]
                    if 'delete' in scope:
                        self.send_json(400, {'errors': [{'code': 'DENIED'}]})
                        return
                    self.send_json(200, {'token': parent.bearer})
                    return

                if not self.authorized_bearer():
                    self.send_json(401, {'errors': [{'code': 'UNAUTHORIZED'}]})
                    return

                parts = parsed.path.strip('/').split('/')
                if len(parts) < 5 or parts[0] != 'v2' or '/'.join(parts[1:3]) != 'axboggo7hxqm/maps':
                    self.send_json(404, {'errors': [{'code': 'NAME_UNKNOWN'}]})
                    return
                repo, endpoint = parts[3], parts[4]
                state = parent.repos.get(repo)
                if state is None:
                    self.send_json(404, {'errors': [{'code': 'NAME_UNKNOWN'}]})
                    return

                if endpoint == 'tags' and len(parts) == 6 and parts[5] == 'list':
                    tags = list(state['tags'])
                    qs = urllib.parse.parse_qs(parsed.query)
                    page = int((qs.get('page') or ['1'])[0])
                    if page == 1 and len(tags) > 2:
                        next_url = f'/v2/axboggo7hxqm/maps/{repo}/tags/list?page=2&n=1000'
                        self.send_json(200, {'name': f'axboggo7hxqm/maps/{repo}', 'tags': tags[:2]},
                                       {'Link': f'<{next_url}>; rel="next"'})
                    elif page == 2:
                        self.send_json(200, {'name': f'axboggo7hxqm/maps/{repo}', 'tags': tags[2:]})
                    else:
                        self.send_json(200, {'name': f'axboggo7hxqm/maps/{repo}', 'tags': tags})
                    return

                if endpoint == 'manifests' and len(parts) == 6:
                    ref = urllib.parse.unquote(parts[5])
                    digest = state['tags'].get(ref, ref)
                    manifest = state['manifests'].get(digest)
                    if manifest is None:
                        self.send_json(404, {'errors': [{'code': 'MANIFEST_UNKNOWN'}]})
                        return
                    self.send_json(200, manifest, {'Docker-Content-Digest': digest})
                    return

                self.send_json(404, {})

            def do_DELETE(self):
                if not self.authorized_bearer():
                    self.send_json(401, {'errors': [{'code': 'UNAUTHORIZED'}]})
                    return
                parts = urllib.parse.urlparse(self.path).path.strip('/').split('/')
                if len(parts) != 6 or parts[4] != 'manifests':
                    self.send_json(404, {})
                    return
                repo, digest = parts[3], parts[5]
                parent.deletes.append((repo, digest))
                if parent.delete_status != 202:
                    self.send_json(parent.delete_status, {'errors': [{'code': 'DENIED'}]})
                    return
                state = parent.repos[repo]
                manifest = state['manifests'].pop(digest, None)
                if manifest is None:
                    self.send_json(404, {'errors': [{'code': 'MANIFEST_UNKNOWN'}]})
                    return
                for tag in [t for t, d in state['tags'].items() if d == digest]:
                    del state['tags'][tag]
                if parent.cascade_children:
                    referenced = {entry['digest'] for m in state['manifests'].values() for entry in m.get('manifests', [])}
                    for entry in manifest.get('manifests', []):
                        if entry['digest'] not in referenced:
                            state['manifests'].pop(entry['digest'], None)
                self.send_response(202)
                self.end_headers()

        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.httpd.shutdown()
        self.httpd.server_close()

    def client(self, *args, **kwargs):
        port = self.httpd.server_address[1]
        return REAL_REGISTRY_CLIENT(f'http://127.0.0.1:{port}', 'axboggo7hxqm/maps',
                                    self.username, self.password, allow_insecure=True)


def git_pins(folder, versions):
    """Make `folder` a git repository whose `deploy/pins/app.env` was committed once per `(tag, digest)`."""
    run = lambda *a: subprocess.run(['git', '-C', str(folder), *a], check=True, capture_output=True)
    run('init', '-q')
    run('config', 'user.email', 't@example.invalid')
    run('config', 'user.name', 't')
    pins_dir = Path(folder)/'deploy/pins'
    pins_dir.mkdir(parents=True)
    for name in pins.IMAGES:
        (pins_dir/f'{name}.env').write_text(pin_text(name))
    for tag, digest in versions:
        (pins_dir/'app.env').write_text(pin_text('app', tag=tag, digest=digest))
        run('add', '-A')
        run('commit', '-q', '-m', f'pin {digest}')
    return pins_dir


class OcirCleanup(unittest.TestCase):
    def write_pins(self, folder, overrides=None):
        for name in pins.IMAGES:
            (folder/f'{name}.env').write_text((overrides or {}).get(name, pin_text(name)))

    def sample_repos(self):
        d_pinned = _digest('app:pinned')
        d_pinned_child = _digest('app:pinned-arm64')
        d_shared = _digest('app:shared-attestation')
        d_old1 = _digest('app:old1')
        d_old1_child = _digest('app:old1-arm64')
        d_old2 = _digest('app:old2')
        repos = {
            'app': {
                'tags': {
                    'old1': d_old1,
                    'old2': d_old2,
                    'pinned': d_pinned,
                },
                'manifests': {
                    d_pinned: {'mediaType': 'application/vnd.oci.image.index.v1+json',
                               'manifests': [{'digest': d_pinned_child}, {'digest': d_shared}]},
                    d_pinned_child: {'schemaVersion': 2},
                    d_shared: {'schemaVersion': 2},
                    d_old1: {'mediaType': 'application/vnd.oci.image.index.v1+json',
                             'manifests': [{'digest': d_old1_child}, {'digest': d_shared}]},
                    d_old1_child: {'schemaVersion': 2},
                    d_old2: {'schemaVersion': 2},
                },
            }
        }
        return repos, dict(pinned=d_pinned, pinned_child=d_pinned_child, shared=d_shared,
                           old1=d_old1, old1_child=d_old1_child, old2=d_old2)

    def test_repositories_are_cleaned_concurrently_and_reported_in_order(self):
        # publish-images run 49200166781 spent 348 s cleaning 14 repositories one after another.
        state, guard = dict(now=0, peak=0), threading.Lock()

        class Client:
            def __init__(self, *args, **kwargs):
                pass

            def bearer_token(self, repo):
                with guard:
                    state['now'] += 1
                    state['peak'] = max(state['peak'], state['now'])
                time.sleep(0.1 if repo == sorted(pins.IMAGES)[0] else 0.02)  # the first repository finishes last
                with guard:
                    state['now'] -= 1
                if repo == 'tools':
                    raise ocir_cleanup.CleanupError('token_missing:tools')
                return 't'

            def tags(self, repo, token):
                return ['pinned']

            def manifest(self, repo, reference, token):
                return dict(parent=_digest(repo), children=[], digests=[_digest(repo)])

        with tempfile.TemporaryDirectory() as folder:
            self.write_pins(Path(folder), {name: pin_text(name, tag='pinned', digest=_digest(name)) for name in pins.IMAGES})
            summary = ocir_cleanup.run_cleanup(pins_dir=Path(folder), apply=False, client_factory=Client,
                                               env={'OCIR_USERNAME': 'u', 'OCIR_TOKEN': 't'})
        self.assertEqual(state['peak'], min(ocir_cleanup.CLEANUP_WORKERS, len(pins.IMAGES)))
        self.assertEqual([r['repo'] for r in summary['repositories']], [n for n in sorted(pins.IMAGES) if n != 'tools'])
        self.assertEqual(summary['errors'], ['token_missing:tools'])

    def test_dry_run_lists_stale_images_without_deleting(self):
        repos, digests = self.sample_repos()
        with tempfile.TemporaryDirectory() as folder, FakeOcirServer(repos) as server:
            self.write_pins(Path(folder), {'app': pin_text('app', tag='pinned', digest=digests['pinned'])})
            summary = ocir_cleanup.run_cleanup(
                pins_dir=Path(folder), repos=['app'], apply=False,
                client_factory=server.client, env={'OCIR_USERNAME': server.username, 'OCIR_TOKEN': server.password},
            )
        self.assertEqual(server.deletes, [])
        self.assertEqual(summary['errors'], [])
        repo = summary['repositories'][0]
        self.assertEqual(repo['stale_tags'], ['old1', 'old2'])
        self.assertEqual(repo['parents_planned'], 2)
        self.assertEqual(repo['children_planned'], 1)
        self.assertEqual(repo['deleted_digests'], 0)

    def test_apply_deletes_all_old_indexes_and_children_while_protecting_pinned_and_shared(self):
        repos, digests = self.sample_repos()
        for cascade in (True, False):
            with self.subTest(cascade=cascade):
                repos_copy, _ = self.sample_repos()
                with tempfile.TemporaryDirectory() as folder, FakeOcirServer(repos_copy, cascade_children=cascade) as server:
                    self.write_pins(Path(folder), {'app': pin_text('app', tag='pinned', digest=digests['pinned'])})
                    summary = ocir_cleanup.run_cleanup(
                        pins_dir=Path(folder), repos=['app'], apply=True,
                        client_factory=server.client, env={'OCIR_USERNAME': server.username, 'OCIR_TOKEN': server.password},
                    )
                self.assertEqual(summary['errors'], [])
                deleted_digests = [d for _, d in server.deletes]
                # Parent indexes are deleted before children; shared and pinned digests are never deleted.
                self.assertEqual(set(deleted_digests), {digests['old1'], digests['old2'], digests['old1_child']})
                self.assertLess(deleted_digests.index(digests['old1']), deleted_digests.index(digests['old1_child']))
                self.assertNotIn(digests['pinned'], deleted_digests)
                self.assertNotIn(digests['pinned_child'], deleted_digests)
                self.assertNotIn(digests['shared'], deleted_digests)
                self.assertEqual(set(repos_copy['app']['tags']), {'pinned'})
                self.assertIn(digests['pinned'], repos_copy['app']['manifests'])
                self.assertIn(digests['pinned_child'], repos_copy['app']['manifests'])
                self.assertIn(digests['shared'], repos_copy['app']['manifests'])

    def test_refuses_to_delete_when_pinned_tag_or_digest_disagrees_with_registry(self):
        repos, digests = self.sample_repos()
        with tempfile.TemporaryDirectory() as folder, FakeOcirServer(repos) as server:
            self.write_pins(Path(folder), {'app': pin_text('app', tag='missing-tag', digest=digests['pinned'])})
            missing = ocir_cleanup.run_cleanup(
                pins_dir=Path(folder), repos=['app'], apply=True,
                client_factory=server.client, env={'OCIR_USERNAME': server.username, 'OCIR_TOKEN': server.password},
            )
            self.assertEqual(len(missing['errors']), 1)
            self.assertEqual(server.deletes, [])

            wrong_digest = _digest('app:something-else')
            self.write_pins(Path(folder), {'app': pin_text('app', tag='pinned', digest=wrong_digest)})
            mismatch = ocir_cleanup.run_cleanup(
                pins_dir=Path(folder), repos=['app'], apply=True,
                client_factory=server.client, env={'OCIR_USERNAME': server.username, 'OCIR_TOKEN': server.password},
            )
            self.assertEqual(len(mismatch['errors']), 1)
            self.assertIn('pinned_digest_mismatch', mismatch['errors'][0])
            self.assertEqual(server.deletes, [])

    def test_refuses_malformed_pins_or_non_maps_registry(self):
        with tempfile.TemporaryDirectory() as folder:
            self.write_pins(Path(folder), {'app': 'APP_TAG=latest\n'})
            with self.assertRaisesRegex(ocir_cleanup.CleanupError, 'invalid_pins'):
                ocir_cleanup.run_cleanup(pins_dir=Path(folder), apply=True, env={'OCIR_USERNAME': 'u', 'OCIR_TOKEN': 't'})
            self.write_pins(Path(folder))
            with self.assertRaisesRegex(ocir_cleanup.CleanupError, 'refusing untrusted registry'):
                ocir_cleanup.run_cleanup(pins_dir=Path(folder), registry_url='hyd.ocir.io/axekmbadoczl/maps',
                                         apply=True, env={'OCIR_USERNAME': 'u', 'OCIR_TOKEN': 't'})

    def test_untrusted_bearer_realm_never_receives_basic_credentials(self):
        repos, digests = self.sample_repos()
        with tempfile.TemporaryDirectory() as folder, \
                FakeOcirServer(repos, realm_override='https://evil.example/token') as server:
            self.write_pins(Path(folder), {'app': pin_text('app', tag='pinned', digest=digests['pinned'])})
            summary = ocir_cleanup.run_cleanup(
                pins_dir=Path(folder), repos=['app'], apply=True,
                client_factory=server.client, env={'OCIR_USERNAME': server.username, 'OCIR_TOKEN': server.password},
            )
            self.assertEqual(summary['errors'], ['untrusted_auth_realm:app'])
            self.assertEqual(server.basic_auth_seen, [])
            self.assertEqual(server.deletes, [])
        self.assertFalse(ocir_cleanup.trusted_realm('http://hyd.ocir.io/token', 'hyd.ocir.io'))
        self.assertFalse(ocir_cleanup.trusted_realm('https://evil.example/token', 'hyd.ocir.io'))
        self.assertTrue(ocir_cleanup.trusted_realm('https://hyd.ocir.io/20180419/docker/token', 'hyd.ocir.io'))

    def test_reused_tag_leaves_earlier_builds_untagged_and_pin_history_deletes_them(self):
        # gateway is tagged by its Java commit: each rebuild moves the tag, so the earlier
        # manifest is untagged and tags/list never shows it. Only pin history can find it.
        repos, digests = self.sample_repos()
        d_retagged = _digest('app:same-tag-earlier-build')
        d_retagged_child = _digest('app:same-tag-earlier-build-arm64')
        repos['app']['manifests'][d_retagged] = {'mediaType': 'application/vnd.oci.image.index.v1+json',
                                                 'manifests': [{'digest': d_retagged_child},
                                                               {'digest': digests['shared']}]}
        repos['app']['manifests'][d_retagged_child] = {'schemaVersion': 2}
        gone = _digest('app:pinned-long-ago-already-deleted')
        with tempfile.TemporaryDirectory() as folder, FakeOcirServer(repos) as server:
            pins_dir = git_pins(folder, [('pinned', gone), ('pinned', d_retagged), ('pinned', digests['pinned'])])
            history = ocir_cleanup.pin_history(pins_dir, ['app'])
            self.assertEqual(history['app'], {gone, d_retagged, digests['pinned']})
            summary = ocir_cleanup.run_cleanup(
                pins_dir=pins_dir, repos=['app'], apply=True, history=history,
                client_factory=server.client, env={'OCIR_USERNAME': server.username, 'OCIR_TOKEN': server.password},
            )
        self.assertEqual(summary['errors'], [])
        self.assertEqual(summary['repositories'][0]['untagged_pinned_earlier'], 1)
        deleted = {d for _, d in server.deletes}
        self.assertTrue({d_retagged, d_retagged_child} <= deleted)
        self.assertNotIn(gone, deleted)
        self.assertTrue({digests['pinned'], digests['pinned_child'], digests['shared']}.isdisjoint(deleted))
        self.assertEqual(set(repos['app']['manifests']), {digests['pinned'], digests['pinned_child'], digests['shared']})

    def test_pin_history_refuses_a_shallow_or_missing_history(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ocir_cleanup.CleanupError, 'pin_history_unavailable'):
                ocir_cleanup.pin_history(folder, ['app'])
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as target:
            git_pins(source, [('t1', _digest('one')), ('t2', _digest('two'))])
            subprocess.run(['git', 'clone', '-q', '--depth', '1', f'file://{source}', target + '/c'], check=True,
                           capture_output=True)
            with self.assertRaisesRegex(ocir_cleanup.CleanupError, 'pin_history_shallow'):
                ocir_cleanup.pin_history(Path(target)/'c/deploy/pins', ['app'])

    def test_delete_failure_exits_nonzero_without_leaking_credentials(self):
        repos, digests = self.sample_repos()
        secret = 'super-secret-ocir-token-value'
        with tempfile.TemporaryDirectory() as folder, FakeOcirServer(repos, password=secret, delete_status=403) as server:
            folder = git_pins(folder, [('pinned', digests['pinned'])])
            out, err = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, {'OCIR_USERNAME': server.username, 'OCIR_TOKEN': secret}, clear=True), \
                    mock.patch.object(ocir_cleanup, 'RegistryClient', side_effect=server.client), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = ocir_cleanup.main(['--apply', '--pins-dir', str(folder), '--repo', 'app'])
        self.assertEqual(code, 1)
        self.assertIn('delete_failed:app:403', err.getvalue())
        self.assertNotIn(secret, out.getvalue() + err.getvalue())

    def test_credentials_fall_back_to_docker_config_auths(self):
        with tempfile.TemporaryDirectory() as folder:
            encoded = base64.b64encode(b'axboggo7hxqm/user:tok-123').decode()
            (Path(folder)/'config.json').write_text(json.dumps({'auths': {'hyd.ocir.io': {'auth': encoded}}}))
            self.assertEqual(ocir_cleanup.credentials('hyd.ocir.io', env={'DOCKER_CONFIG': folder}),
                             ('axboggo7hxqm/user', 'tok-123'))


if __name__ == '__main__':
    unittest.main()
