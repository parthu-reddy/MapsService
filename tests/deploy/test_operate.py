"""Phase 11: deploy gates, stage reuse, rollback, reconcile, deploy log, prune and restore checks (operate.py)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import operate  # noqa: E402
import stack  # noqa: E402

CONFIG = stack.load_config()
IMAGES = {variable: f'ref-{variable.lower()}' for variable in stack.pins.IMAGES.values() if variable}
ENV = dict(line.split('=', 1) for line in stack.environment(None, CONFIG, IMAGES).splitlines())


def scratch_compose(edit):
    folder = Path(tempfile.mkdtemp())
    for name in operate.COMPOSE_FILES:
        shutil.copy(ROOT/'deploy'/name, folder/name)
    data = json.loads((folder/'compose.production.json').read_text())
    edit(data['services'])
    (folder/'compose.production.json').write_text(json.dumps(data))
    return folder


class Gates(unittest.TestCase):
    def test_the_production_compose_set_passes(self):
        self.assertEqual(operate.gates(ENV), [])

    def test_each_defect_is_refused_by_name(self):
        cases = {
            'published_port:database:0.0.0.0:5432->5432': lambda s: s['database'].__setitem__('ports', ['0.0.0.0:5432:5432']),
            'published_port:gateway:0.0.0.0:8080->8080': lambda s: s['gateway'].__setitem__('ports', ['8080:8080']),
            'published_port:proxy:0.0.0.0:2019->2019': lambda s: s['proxy']['ports'].append('2019:2019'),
            'no_memory_limit:edge': lambda s: s['edge'].pop('mem_limit'),
            'timezone_not_utc:spatial': lambda s: s['spatial'].setdefault('environment', {}).__setitem__('TZ', 'Asia/Kolkata'),
        }
        for name, edit in cases.items():
            with self.subTest(name):
                folder = scratch_compose(edit)
                self.assertEqual(operate.gates(ENV, folder), [name])
                shutil.rmtree(folder)

    def test_loopback_binds_are_allowed_as_food_delivery_allows_them(self):
        folder = scratch_compose(lambda s: s['gateway'].__setitem__('ports', ['127.0.0.1:8080:8080']))
        self.assertEqual(operate.gates(ENV, folder), [])
        shutil.rmtree(folder)

    def test_a_proxy_bind_to_another_host_port_is_refused(self):
        self.assertEqual(operate.gates(dict(ENV, MAPS_PROXY_HTTPS_BIND='0.0.0.0:8443')),
                         ['published_port:proxy:0.0.0.0:8443->443'])

    def test_deploy_refuses_on_a_gate_before_contacting_the_vm(self):
        with mock.patch.object(operate, 'gates', return_value=['published_port:database:0.0.0.0:5432->5432']), \
                mock.patch.object(stack.pins, 'load', return_value=({}, [])), \
                mock.patch.object(stack.remote, 'run') as run, mock.patch.object(stack, 'place') as place:
            with self.assertRaises(stack.CheckFailed) as caught:
                stack.deploy(CONFIG, {}, IMAGES)
        self.assertIn('published_port:database', str(caught.exception))
        run.assert_not_called()
        place.assert_not_called()

    def test_deploy_reads_vault_before_any_compose_pull(self):
        # Compose interpolates every service's variables, so a newly required secret (MAPS_MARTIN_DSN) must be written
        # by the Vault refresh before `pull`. On 3 Dec 2026 the first Phase 9 deploy failed at `pull` this way.
        order = []

        class Stop(Exception):
            pass

        def compose(target, script, operation, stage, **kwargs):
            order.append(stage)
            if stage == 'pull':
                raise Stop
            return ''
        with mock.patch.object(operate, 'gates', return_value=[]), \
                mock.patch.object(stack.pins, 'load', return_value=({}, [])), \
                mock.patch.object(stack.remote, 'run', return_value=''), \
                mock.patch.object(stack, 'remote_compose', side_effect=compose), \
                mock.patch.object(stack, 'configure', side_effect=lambda *a: order.append('configure') or {'paths_changed': 0}), \
                mock.patch.object(stack, 'maintain_secrets', side_effect=lambda *a: order.append('secrets')):
            with self.assertRaises(Stop):
                stack.deploy(CONFIG, {}, IMAGES)
        self.assertLess(order.index('secrets'), order.index('pull'))

    def test_utc_checks_name_each_container(self):
        results = operate.utc_checks('edge unset\ngateway UTC\nidentity Asia/Kolkata\nhost Etc/UTC\n')
        self.assertEqual(results, {'utc:edge': True, 'utc:gateway': True, 'utc:identity': False, 'utc:host': True})


class Reuse(unittest.TestCase):
    def receipt(self, **overrides):
        value = dict(stages=dict.fromkeys(operate.STAGES, 'checked'), pulled=0, containers_before={'a': '1'},
                     containers_after={'a': '1'}, passed=True)
        value['stages'].update(dict.fromkeys(operate.MUTATING, 'reused'))
        value.update(overrides)
        return value

    def test_expect_noop_requires_every_changing_stage_reused(self):
        self.assertTrue(operate.expect_noop(self.receipt()))
        for stage in operate.MUTATING:
            with self.subTest(stage):
                receipt = self.receipt()
                receipt['stages'][stage] = 'done'
                self.assertFalse(operate.expect_noop(receipt))
        self.assertFalse(operate.expect_noop(self.receipt(pulled=1)))
        self.assertFalse(operate.expect_noop(self.receipt(containers_after={'a': '2'})))
        self.assertFalse(operate.expect_noop(self.receipt(passed=False)))

    def test_up_is_skipped_only_when_generation_images_and_health_are_current(self):
        script = stack.GENERATION_CHECK
        self.assertIn('generation=current', script)
        self.assertEqual(subprocess.run(['bash', '-n'], input=script, text=True).returncode, 0)
        self.assertIn(stack.GENERATION.strip().splitlines()[0], stack.up_script('t@sha256:' + '0' * 64))


class Rollback(unittest.TestCase):
    def test_previous_pin_comes_from_git_history(self):
        with tempfile.TemporaryDirectory() as repo:
            run = lambda *a: subprocess.run(['git', '-C', repo, *a], check=True, capture_output=True)
            run('init', '-q')
            run('config', 'user.email', 't@example.test')
            run('config', 'user.name', 't')
            (Path(repo)/'deploy/pins').mkdir(parents=True)
            for tag in ('one', 'two'):
                (Path(repo)/'deploy/pins/app.env').write_text(f'APP_TAG={tag}\n')
                run('add', '.')
                run('commit', '-q', '-m', tag)
            self.assertEqual(operate.previous_pin('app', Path(repo)), 'APP_TAG=one\n')
            with self.assertRaises(operate.GateRefused):
                operate.previous_pin('gateway', Path(repo))


class Reconcile(unittest.TestCase):
    def test_undeclared_missing_and_drift_are_named(self):
        found = {'edge': {}, 'stray': {}}
        results, undeclared = operate.reconcile(found, {'edge', 'gateway'}, {'image:edge': False})
        self.assertEqual(undeclared, ['stray'])
        self.assertEqual({k for k, v in results.items() if not v}, {'declared:gateway', 'no_undeclared', 'drift:edge'})

    def test_reconcile_changes_nothing_without_apply(self):
        with mock.patch.object(stack, 'services', return_value={'stray': {}}), \
                mock.patch.object(stack, 'running_images', return_value={}), \
                mock.patch.object(stack, 'remote_compose') as change:
            _, detail = stack.reconcile({}, IMAGES)
        change.assert_not_called()
        self.assertEqual(detail, dict(undeclared=['stray'], removed=[]))


class DeployLog(unittest.TestCase):
    def test_one_line_per_deploy(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'DEPLOY_LOG.md'
            operate.append_log('20261203T000000Z', 'a' * 64, 'ok', 'evidence/x.json', path)
            operate.append_log('20261203T000100Z', 'b' * 64, 'FAILED', 'evidence/y.json', path)
            rows = [line for line in path.read_text().splitlines() if line.startswith('| 2026')]
        self.assertEqual(rows, ['| 20261203T000000Z | `aaaaaaaaaaaaaaaa` | ok | `evidence/x.json` |',
                                '| 20261203T000100Z | `bbbbbbbbbbbbbbbb` | FAILED | `evidence/y.json` |'])


class Prune(unittest.TestCase):
    def test_only_unreferenced_unused_maps_images(self):
        registry = 'hyd.ocir.io/axboggo7hxqm/maps'
        text = (f'{registry}/app sha256:pinned id1\n{registry}/app sha256:old id2\n{registry}/edge sha256:old2 id3\n'
                'docker.io/library/busybox sha256:x id4\n---\nid3\n')
        self.assertEqual(operate.prune_candidates(text, registry, {'sha256:pinned'}), ['id2'])


class Restore(unittest.TestCase):
    GOOD = 'backup=maps-20261203T000000Z.dump\nlive_version=42\nscratch_version=42\ntables=30\ncounts=equal\nleft_containers=0\nleft_volumes=0\n'

    def test_all_named_checks_pass_on_a_clean_restore(self):
        self.assertTrue(all(operate.restore_checks(self.GOOD).values()))

    def test_each_failure_is_named(self):
        cases = {
            'checksum_verified': 'backup=maps-x.dump\nfailed:checksum\n',
            'schema_version_equal': self.GOOD.replace('scratch_version=42', 'scratch_version=41'),
            'row_counts_equal': self.GOOD.replace('counts=equal', 'counts=differ\ndiffers:public.t'),
            'scratch_removed': self.GOOD.replace('left_volumes=0', 'left_volumes=1'),
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertFalse(operate.restore_checks(text)[name])

    def test_checksum_is_verified_before_restoring(self):
        script = operate.RESTORE_SCRIPT
        self.assertLess(script.index('sha256sum -c'), script.index('pg_restore'))
        self.assertLess(script.index('failed:checksum'), script.index('docker volume create'))

    def test_scripts_render_completely_and_parse(self):
        values = dict(compose='docker compose', project='p', name='latest', source='local', namespace='n', bucket='b',
                      backups='/opt/maps/backups', version=operate.VERSION_SQL, counts=operate.COUNTS_SQL, keep=14)
        for script in (operate.RESTORE_SCRIPT, operate.BACKUP_SCRIPT):
            rendered = operate.render(script, **values)
            self.assertEqual(subprocess.run(['bash', '-n'], input=rendered, text=True).returncode, 0)
        with self.assertRaises(operate.GateRefused):
            operate.render(operate.BACKUP_SCRIPT, compose='c')

    def test_backup_needs_the_h11a_bucket(self):
        with self.assertRaises(stack.CheckFailed) as caught:
            stack.backup({})
        self.assertIn('H11a', str(caught.exception))
        for bad in ({'maps_backup_bucket': 'b; reboot', 'maps_backup_namespace': 'n'},
                    {'maps_backup_bucket': 'b', 'maps_backup_namespace': 'N$'}):
            with self.subTest(bad), self.assertRaises(stack.CheckFailed):
                stack.backup_bucket(bad)
        for bad in ('../x', 'maps-1.dump; rm -rf /', 'latest '):
            with self.subTest(bad), self.assertRaises(stack.CheckFailed):
                stack.restore_check({}, bad, local=True)


if __name__ == '__main__':
    unittest.main()
