"""CI scan faults that tests/contract/test_supply_chain.py (the shared evaluate gate) does not reach: which images the
inventory must cover, how an image's identity is proven from the registry read, scanner checksum pins, and that a
partial run can never pass."""
from pathlib import Path
import contextlib
import hashlib
import importlib.util
import io
import json
import tarfile
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ci_scan', ROOT/'scripts/security/ci_scan.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
BASE = 'hyd.ocir.io/axboggo7hxqm/maps'
A, B, C = 'sha256:'+'a'*64, 'sha256:'+'b'*64, 'sha256:'+'c'*64


def write_pin(directory, name, digest, source):
    prefix = name.upper()
    (directory/f'{name}.env').write_text(f'{prefix}_TAG=t1\n{prefix}_DIGEST={digest}\n{prefix}_SOURCE={source}\n'
                                         f'{prefix}_COMMIT={"c"*40}\n{prefix}_INPUTS={"d"*64}\n{prefix}_BUILT=2026-12-23T10:00:00Z\n')


class Inventory(unittest.TestCase):
    def test_every_pin_is_a_subject_and_a_missing_or_malformed_pin_blocks(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            write_pin(directory, 'app', A, 'MapsService@'+'c'*40)
            (directory/'tools.env').write_text('TOOLS_TAG=latest\n')
            rows, _ = module.image_inventory(directory, {}, BASE)
        self.assertEqual({row['id'] for row in rows}, {'image:'+name for name in module.pins.IMAGES})
        by_id = {row['id']: row for row in rows}
        self.assertEqual(by_id['image:app']['reference'], f'{BASE}/app:t1@{A}')
        self.assertEqual(by_id['image:tools']['error'], 'pin_malformed')
        self.assertEqual(by_id['image:release']['error'], 'pin_missing')
        missing = [dict(id=row['id'], kind='image', reference='') for row in rows if not row['reference']]
        scans = [dict(subject=row['id'], status='unavailable') for row in missing]
        self.assertFalse(module.decide(missing, scans, [])['launch_eligible'])

    def test_only_published_pins_and_mirrored_digests_are_left_to_their_pins(self):
        # stack-images.json names published pins (scripts/deploy/pins.py --sync-references); those are scanned as images.
        upstream = {'gateway': f'{BASE}/caddy:t1@{A}', 'martin': f'ghcr.io/maplibre/martin:2@{B}',
                    'cache': f'docker.io/valkey/valkey:9@{C}', 'postgis': f'mapsservice/postgis:18@{A}',
                    'stale': f'{BASE}/caddy:t0@sha256:{"d" * 64}'}
        with tempfile.TemporaryDirectory() as raw:
            write_pin(Path(raw), 'caddy', A, f'MapsService@{"c"*40} deploy/Dockerfile.proxy')
            write_pin(Path(raw), 'martin', C, f'ghcr.io/maplibre/martin:2@{B}')
            rows, covered = module.image_inventory(Path(raw), upstream, BASE)
        self.assertEqual({row['id']: row['reason'] for row in covered},
                         {'upstream:gateway': 'the published pin image:caddy, scanned there',
                          'upstream:martin': 'mirrored by a deploy/pins image, scanned there'})
        # An unpublished upstream image, an earlier pin of a Maps image and a local-only build are scanned (a local-only
        # tag cannot be read, so it blocks).
        self.assertEqual({row['id'] for row in rows if row['id'].startswith('upstream:')}, {'upstream:cache', 'upstream:postgis', 'upstream:stale'})
        # The same digest under a different upstream name is still scanned unless a pin mirrors it.
        with tempfile.TemporaryDirectory() as raw:
            rows, covered = module.image_inventory(Path(raw), {'gateway': f'docker.io/caddy:2@{B}'}, BASE)
        self.assertEqual(covered, [])
        self.assertIn('upstream:gateway', {row['id'] for row in rows})


class Identity(unittest.TestCase):
    reference = f'{BASE}/app:t1@{A}'
    metadata = dict(imageID=C, manifestDigest=A, repoDigests=[], os='linux', architecture='arm64')

    def test_pinned_digest_on_the_deploy_platform_is_the_identity(self):
        self.assertEqual(module.image_identity(self.reference, self.metadata, 'linux/arm64')['sha256'], C)
        index = {**self.metadata, 'manifestDigest': B, 'repoDigests': [f'{BASE}/app@{A}']}
        self.assertEqual(module.image_identity(self.reference, index, 'linux/arm64')['sha256'], C)

    def test_another_digest_or_platform_is_unverified_and_blocks(self):
        for metadata in [{**self.metadata, 'manifestDigest': B}, {**self.metadata, 'architecture': 'amd64'}, {}]:
            identity = module.image_identity(self.reference, metadata, 'linux/arm64')
            subject = dict(id='image:app', kind='image', reference=self.reference, packages=3, **identity)
            scan = dict(subject='image:app', subject_sha256=identity['sha256'], status='complete', evidence_sha256='e'*64, vulnerabilities=[])
            self.assertIsNone(identity['sha256'])
            self.assertFalse(module.decide([subject], [scan], [])['launch_eligible'])


class Decision(unittest.TestCase):
    def test_a_selected_subset_never_passes_and_a_full_clean_one_does(self):
        subject = dict(id='npm:web', kind='npm', sha256='d'*64, packages=2)
        scan = dict(subject='npm:web', subject_sha256='d'*64, status='complete', evidence_sha256='e'*64, vulnerabilities=[])
        self.assertTrue(module.decide([subject], [scan], [])['launch_eligible'])
        decision = module.decide([subject], [scan], ['npm:web'])
        self.assertFalse(decision['launch_eligible'])
        self.assertEqual(decision['reasons'], ['partial_selection'])

    def test_grype_severity_feeds_the_gate_unchanged(self):
        result = dict(matches=[dict(vulnerability=dict(id='CVE-1', severity='Critical'), artifact=dict(name='p', version='1'))])
        found = module.supply_chain.grype_vulnerabilities(result)
        self.assertEqual(found[0]['severity'], 'critical')
        subject = dict(id='npm:web', kind='npm', sha256='d'*64, packages=2)
        scan = dict(subject='npm:web', subject_sha256='d'*64, status='complete', evidence_sha256='e'*64, vulnerabilities=found)
        self.assertEqual(module.decide([subject], [scan], [])['reasons'], ['mandatory_vulnerability:npm:web:CVE-1'])


class ScannerPins(unittest.TestCase):
    def archive(self, binary):
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w:gz') as bundle:
            info = tarfile.TarInfo('syft')
            info.size = len(binary)
            bundle.addfile(info, io.BytesIO(binary))
        return buffer.getvalue()

    def config(self, archive, binary):
        return dict(tools=dict(syft=dict(version='9.9.9', url='https://example.invalid/syft_{version}_{platform}.tar.gz',
                                         platforms={module.host_platform(): dict(archive_sha256=hashlib.sha256(archive).hexdigest(),
                                                                                 binary_sha256=hashlib.sha256(binary).hexdigest())})))

    def test_archive_and_binary_must_match_their_pins(self):
        archive = self.archive(b'scanner')
        with tempfile.TemporaryDirectory() as raw:
            path, receipt = module.ensure_tool('syft', self.config(archive, b'scanner'), Path(raw), fetch=lambda url: archive)
            self.assertEqual(path.read_bytes(), b'scanner')
            self.assertFalse(receipt['archive_reused'])
            # A verified archive already on disk is reused, never fetched again.
            _, receipt = module.ensure_tool('syft', self.config(archive, b'scanner'), Path(raw), fetch=mock.Mock(side_effect=AssertionError))
            self.assertTrue(receipt['archive_reused'])
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaisesRegex(ValueError, 'syft_archive_checksum_mismatch'):
                module.ensure_tool('syft', self.config(archive, b'scanner'), Path(raw), fetch=lambda url: self.archive(b'other'))
            self.assertEqual(list(Path(raw).iterdir()), [])
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaisesRegex(ValueError, 'syft_binary_checksum_mismatch'):
                module.ensure_tool('syft', self.config(archive, b'different'), Path(raw), fetch=lambda url: archive)

    def test_repository_pins_cover_the_ci_runner_and_name_exact_versions(self):
        config = json.loads(module.CONFIG.read_text())
        self.assertEqual(config['platform'], 'linux/arm64')
        for name in ['syft', 'grype']:
            tool = config['tools'][name]
            self.assertRegex(tool['version'], r'^\d+\.\d+\.\d+$')
            for pin in [tool['platforms']['linux_arm64'], *tool['platforms'].values()]:
                self.assertRegex(pin['archive_sha256'], r'^[0-9a-f]{64}$')
                self.assertRegex(pin['binary_sha256'], r'^[0-9a-f]{64}$')


class Workflow(unittest.TestCase):
    def test_workflow_pins_actions_runs_the_gate_on_arm64_and_always_uploads(self):
        text = (ROOT/'.github/workflows/supply-chain.yml').read_text()
        uses = [line.split('uses:', 1)[1].strip() for line in text.splitlines() if 'uses:' in line]
        self.assertTrue(uses)
        for action in uses:
            self.assertRegex(action, r'^[\w.-]+/[\w.-]+@[0-9a-f]{40}$')
        self.assertIn('runs-on: ubuntu-24.04-arm', text)
        self.assertIn('python3 scripts/security/ci_scan.py --tools', text)
        self.assertNotIn('--select', text)
        self.assertNotIn('continue-on-error', text)
        upload = text.index('actions/upload-artifact@')
        self.assertIn('if: always()', text[text.rindex('- ', 0, upload):upload])


class Concurrency(unittest.TestCase):
    def test_images_are_scanned_four_at_a_time_and_reported_in_inventory_order(self):
        # Run 49202142561 spent about 200 s pulling 15 image SBOMs one after another; main() now scans SCAN_WORKERS
        # subjects at once. The report must still list every subject in the inventory's order with its own scan.
        import shutil
        import threading
        import time
        platform = json.loads(module.CONFIG.read_text())['platform']
        os_name, arch = platform.split('/')
        images = [dict(id=f'image:n{i}', origin='o', reference=f'{BASE}/n{i}:t@sha256:{i:064x}') for i in range(8)]
        state = dict(now=0, peak=0)
        guard = threading.Lock()

        def fake_run(argv, cwd, env, timeout, grace):
            if argv[1:3] == ['db', 'update']:
                return module.subprocess.CompletedProcess(argv, 0, '', '')
            if argv[1:3] == ['db', 'status']:
                return module.subprocess.CompletedProcess(argv, 0, json.dumps(dict(valid=True, built='x')), '')
            if argv[1] == 'scan':
                with guard:
                    state['now'] += 1
                    state['peak'] = max(state['peak'], state['now'])
                time.sleep(0.2 if argv[2].endswith('n0:t@sha256:' + '0' * 64) else 0.05)  # the first finishes last
                digest = argv[2].rsplit('@', 1)[-1]
                Path(argv[-1].split('=', 1)[1]).write_text(json.dumps(dict(artifacts=[], source=dict(metadata=dict(
                    manifestDigest=digest, os=os_name, architecture=arch, imageID='sha256:' + 'f' * 64)))))
                with guard:
                    state['now'] -= 1
                return module.subprocess.CompletedProcess(argv, 0, '', '')
            return module.subprocess.CompletedProcess(argv, 0, json.dumps(dict(matches=[dict(
                vulnerability=dict(id='CVE-2026-99999', severity='Critical'), artifact=dict(name='leaky', version='1'))])), '')

        out = ROOT/'evidence'/'ci-security'/'unit-concurrency'
        shutil.rmtree(out, ignore_errors=True)
        self.addCleanup(shutil.rmtree, out, True)
        with tempfile.TemporaryDirectory() as tools, mock.patch.object(module, 'run', fake_run), \
                mock.patch.object(module, 'install_cancellation'), mock.patch.object(module, 'SOURCES', {}), \
                mock.patch.object(module, 'ensure_tool', lambda name, config, dest: (Path('/bin/' + name), {})), \
                mock.patch.object(module, 'image_inventory', lambda *a: (images, [])), \
                contextlib.redirect_stdout(io.StringIO()) as log:
            module.main(['--tools', tools, '--output', str(out)])
        report = json.loads((out/'report.json').read_text())
        self.assertEqual(state['peak'], module.SCAN_WORKERS, 'four scans in flight at once')
        self.assertEqual([s['id'] for s in report['subjects']], [i['id'] for i in images])
        self.assertEqual([s['subject'] for s in report['scans']], [i['id'] for i in images])
        self.assertTrue(all(s['status'] == 'complete' for s in report['scans']))
        self.assertTrue(all(s['sha256'] == 'sha256:' + 'f' * 64 for s in report['subjects']), 'each subject kept its own identity')
        # The log of a run in a public repository is public: it must not say what was found, nor how much.
        self.assertIn('CVE-2026-99999', json.dumps(report['gate']))
        self.assertFalse(json.loads(log.getvalue().splitlines()[-1])['launch_eligible'])
        for secret in ('CVE', 'critical', 'Critical', 'leaky', 'reasons', 'severity'):
            self.assertNotIn(secret, log.getvalue())


if __name__ == '__main__':
    unittest.main()
