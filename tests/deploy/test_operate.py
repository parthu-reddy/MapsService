"""Phase 11: deploy gates, stage reuse, rollback, reconcile, deploy log, prune and restore checks (operate.py)."""
import hashlib
import contextlib
import inspect
import io
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import operate  # noqa: E402
import private_features_check  # noqa: E402
import stack  # noqa: E402

CONFIG = stack.load_config()
IMAGES = {variable: f'ref-{variable.lower()}' for variable in stack.pins.IMAGES.values() if variable}
ENV = dict(line.split('=', 1) for line in stack.environment(None, CONFIG, IMAGES).splitlines())


def setUpModule():
    """These tests are not about the backup switch: it is off for all of them, whatever the committed file says."""
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    path = Path(folder.name)/'backup.json'
    path.write_text(json.dumps(dict(stack.backup_settings(ROOT/'config/deploy/backup.json'), enabled=False)))
    switch = mock.patch.object(stack, 'BACKUP_CONFIG', path)
    switch.start()
    unittest.addModuleCleanup(switch.stop)


def scratch_compose(edit):
    folder = Path(tempfile.mkdtemp())
    for name in operate.COMPOSE_FILES:
        shutil.copy(ROOT/'deploy'/name, folder/name)
    data = json.loads((folder/'compose.production.json').read_text())
    edit(data['services'])
    (folder/'compose.production.json').write_text(json.dumps(data))
    return folder


BASEMAP_BYTES = '3347722240'  # what `stat` answers for the national basemap, so a mocked deploy passes that gate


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
                mock.patch.object(stack.remote, 'run', return_value=BASEMAP_BYTES), \
                mock.patch.object(stack, 'remote_compose', side_effect=compose), \
                mock.patch.object(stack, 'configure', side_effect=lambda *a: order.append('configure') or {'paths_changed': 0}), \
                mock.patch.object(stack, 'secrets_vault', side_effect=lambda *a: order.append('secrets')), \
                mock.patch.object(stack, 'secrets_certificates'), mock.patch.object(stack, 'ca_key_search'):
            with self.assertRaises(Stop):
                stack.deploy(CONFIG, {}, IMAGES)
        self.assertLess(order.index('secrets'), order.index('pull'))

    def test_utc_checks_name_each_container(self):
        results = operate.utc_checks('edge unset\ngateway UTC\nidentity Asia/Kolkata\nhost Etc/UTC\n')
        self.assertEqual(results, {'utc:edge': True, 'utc:gateway': True, 'utc:identity': False, 'utc:host': True})


class SecretsFailure(unittest.TestCase):
    """The generated secrets script, run by bash with fake steps: a failing step is named with its exit code instead of
    surfacing as a bare remote_failed (remote.run keeps no stderr)."""
    def run_with(self, vault_rc, ca_rc, runtime=None, path=None, call=lambda target: stack.maintain_secrets(CONFIG, target)):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'deploy').mkdir()
            for name, rc in (('vault_secrets.sh', vault_rc), ('internal_ca.sh', ca_rc)):
                step = Path(tmp)/'deploy'/name
                step.write_text(f'#!/bin/sh\nexit {rc}\n')
                step.chmod(0o755)

            def run(target, script, *args, **kwargs):
                env = dict(os.environ, PATH=path) if path else None
                done = subprocess.run(['bash', '-c', script], capture_output=True, text=True, timeout=30, env=env)
                if done.returncode:
                    raise stack.remote.RemoteError('remote_failed')
                return done.stdout
            target = dict(maps_vault_ocid='v', maps_compartment_ocid='c', maps_key_ocid='k')
            with mock.patch.object(stack, 'SERVER_REPO', tmp), mock.patch.object(stack, 'SERVER_RUNTIME', runtime or tmp), \
                    mock.patch.object(stack.remote, 'run', side_effect=run):
                try:
                    return call(target)
                except stack.CheckFailed as failure:
                    return str(failure)

    def tree(self, tmp, key='CA KEY BYTES'):
        """A scratch VM filesystem holding the CA key, and a PATH with GNU `stat -c %s` and a logging `sha256sum`."""
        root, fake = Path(tmp)/'root', Path(tmp)/'bin'
        (root/'private/ca').mkdir(parents=True)
        (root/'private/ca/key.pem').write_text(key)
        fake.mkdir()
        (fake/'stat').write_text('#!/bin/sh\nwc -c < "$3" | tr -d " "\n')
        (fake/'sha256sum').write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" >> "{tmp}/hashed"\nexec shasum -a 256 "$@"\n')
        for name in ('stat', 'sha256sum'):
            (fake/name).chmod(0o755)
        return root, f"{fake}:{os.environ['PATH']}"

    def search(self, root, path):
        """The real CA key search script under bash, its `find /` pointed at the scratch tree."""
        def call(target):
            through = stack.remote.run.side_effect

            def scratch(target, script, *args, **kwargs):
                self.assertEqual(script.count('find / -xdev'), 1)
                return through(target, script.replace('find / -xdev', f'find {root} -xdev'), *args, **kwargs)
            with mock.patch.object(stack.remote, 'run', side_effect=scratch):
                return stack.ca_key_search(target)
        return self.run_with(0, 0, runtime=str(root), path=path, call=call)

    def test_the_ca_key_search_counts_every_copy_and_only_hashes_files_of_the_keys_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, path = self.tree(tmp)
            (root/'other').write_text('CA KEY BYTEZ')  # the same size, different bytes
            (root/'longer').write_text('CA KEY BYTES and more')
            self.assertEqual(self.search(root, path), 1)
            hashed = (Path(tmp)/'hashed').read_text()
            self.assertIn(str(root/'other'), hashed)
            self.assertNotIn('longer', hashed)
            (root/'var').mkdir()
            shutil.copy(root/'private/ca/key.pem', root/'var/copy')
            self.assertEqual(self.search(root, path), 'failed: ca_key_not_unique:2')

    def test_an_empty_ca_key_is_refused_before_the_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, path = self.tree(tmp, key='')
            self.assertEqual(self.search(root, path), 'failed: bad_secret:ca_key')

    def test_each_step_is_named_with_its_exit_code(self):
        self.assertEqual(self.run_with(3, 0), 'failed: vault_fetch_rc_3')
        self.assertEqual(self.run_with(0, 5), 'failed: internal_ca_rc_5')

    def test_a_file_vanishing_during_the_ca_key_scan_does_not_fail_the_step(self):
        # find exits 1 when a listed file disappears before it is hashed (configure replaces files during a deploy).
        with tempfile.TemporaryDirectory() as tmp:
            root, path = self.tree(tmp, key='key')
            digest = hashlib.sha256(b'key').hexdigest()
            fake = Path(tmp)/'bin'
            (fake/'find').write_text(f'#!/bin/sh\necho "{digest}  {root}/private/ca/key.pem"\necho "find: gone" >&2\nexit 1\n')
            (fake/'find').chmod(0o755)
            outcome = self.run_with(0, 0, runtime=str(root), path=path, call=stack.ca_key_search)
        self.assertEqual(outcome, 1)  # the count, not a failure of the scan line

    def test_a_later_failing_step_names_its_line(self):
        # Both steps pass but the fake runtime holds none of the files, so the checks name them, and the search (which
        # hashes the missing CA key) names its failing line.
        self.assertRegex(self.run_with(0, 0), r'^failed: bad_secret:store_password .* bad_secret:ca_key$')
        self.assertRegex(self.run_with(0, 0, call=stack.ca_key_search), r'^failed: secrets_line_[0-9]+_rc_[1-9][0-9]*$')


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


class Order(unittest.TestCase):
    """The deploy's one secrets pass: Vault and certificates before the pull, the CA key search beside it and done before
    anything decides on `up`."""
    def deploy(self, search=None, pull=None, states=None, pinned=None, healthy=None, booted=None):
        states = iter(states or [({'inputs:edge': False}, {}), ({}, {})])  # before `up` and after it
        calls, pulling, searching, up_called = [], threading.Event(), threading.Event(), threading.Event()
        record = lambda name, value=None: (lambda *a, **k: calls.append(name) or value)

        def compose(target, script, operation, stage, **kwargs):
            calls.append(stage)
            if stage == 'pull':
                self.assertEqual(script, '__COMPOSE__ pull --quiet --policy missing')  # an old image may be on the server alone
                pulling.set()
                self.assertTrue(searching.wait(5), 'the CA key search does not run beside the pull')
                if pull:
                    raise pull
            return ''

        def searched(target):
            calls.append('search')
            searching.set()
            self.assertTrue(pulling.wait(5), 'the pull does not run beside the CA key search')
            up_called.wait(0.3)  # a deploy that did not wait for this search would reach `up` meanwhile
            calls.append('searched')
            if search:
                raise search
            return 1

        def up(*args):
            calls.append('up')
            up_called.set()
        threads = threading.active_count()
        with mock.patch.object(stack.pins, 'load', return_value=({}, [])), \
                mock.patch.object(stack, 'remote_compose', side_effect=compose), \
                mock.patch.object(stack.remote, 'run', return_value=BASEMAP_BYTES), \
                mock.patch.object(stack, 'configure', record('configure', {'paths_changed': 0})), \
                mock.patch.multiple(stack, secrets_vault=record('vault'), secrets_certificates=record('certificates'),
                                    ca_key_search=searched, deliver_national=record('national')), \
                mock.patch.object(stack, 'running_images', return_value={}), mock.patch.object(stack, 'services', return_value={}), \
                mock.patch.object(stack, 'image_checks', return_value=pinned or {}), \
                mock.patch.object(stack, 'status_checks', return_value=healthy or {}), \
                mock.patch.object(stack, 'boot_checks', return_value=booted or {}), \
                mock.patch.object(stack, 'rollout_state', side_effect=lambda t: next(states)), mock.patch.object(stack, 'up', up), \
                mock.patch.object(stack, 'managed', return_value={}), \
                mock.patch.object(stack, 'mount_checks', return_value=({'mounts:edge': False}, {'edge': ['/opt/maps/x']})), \
                mock.patch.object(stack, 'public_verify', return_value=({}, {})), mock.patch.object(stack, 'map_verify', return_value={}), \
                mock.patch.object(stack, 'features_live', return_value=({}, {})):
            try:
                return calls, stack.deploy(CONFIG, {}, IMAGES)
            except Exception as failure:
                return calls, failure
            finally:
                self.assertEqual(threading.active_count(), threads, 'a thread outlived the deploy')

    def test_secrets_are_refreshed_after_configure_and_before_pull(self):
        calls, outcome = self.deploy()
        self.assertEqual(outcome['ca_key_copies'], 1)
        self.assertLess(calls.index('configure'), calls.index('vault'))
        self.assertLess(calls.index('vault'), calls.index('certificates'))
        self.assertLess(calls.index('certificates'), calls.index('pull'))
        self.assertLess(calls.index('certificates'), calls.index('search'))
        self.assertLess(calls.index('pull'), calls.index('up'))
        self.assertLess(calls.index('searched'), calls.index('up'))
        # The release service refuses its graph while a pinned file is newer than itself: nothing may come between the two.
        self.assertEqual(calls.index('national') + 1, calls.index('up'))

    def test_up_is_skipped_only_when_inputs_migrations_images_health_and_boot_unit_are_current(self):
        current = dict.fromkeys(('inputs:edge', 'migrations_applied'), True)
        cases = {'all current': {}, 'a mounted file changed': dict(states={**current, 'inputs:edge': False}),
                 'a tools pin alone': dict(states={**current, 'migrations_applied': False}),
                 'an old image': dict(pinned={'image:edge': False}), 'unhealthy': dict(healthy={'service:edge': False}),
                 'an old boot unit': dict(booted={'boot_unit_current': False})}
        for name, case in cases.items():
            with self.subTest(name):
                states = [(case.pop('states', current), {}), (current, {})]
                calls, outcome = self.deploy(states=states, **case)
                expected = 'reused' if name == 'all current' else 'done'
                self.assertEqual((outcome['stages']['up'], 'up' in calls), (expected, expected == 'done'))

    def test_the_receipt_says_what_restarted_why_and_what_the_containers_see(self):
        before = dict(edge=dict(now={'definition': 'b'}, started={'definition': 'a', '/run/maps': '1'}))
        after = dict(edge=dict(now={'definition': 'b'}, started={'definition': 'b', '/run/maps': '1'}))
        states = [({'inputs:edge': False, 'migrations_applied': True}, before),
                  ({'inputs:edge': True, 'migrations_applied': False}, after)]
        calls, outcome = self.deploy(states=states)
        self.assertEqual((outcome['inputs_before'], outcome['inputs_after']), (before, after))
        self.assertEqual(outcome['restart_reasons'], {'edge': ['definition']})
        self.assertEqual(outcome['mounts_differ'], {'edge': ['/opt/maps/x']})
        # The checks of the state after `up` and of what the containers see decide whether the deploy passed.
        self.assertEqual({name: outcome['checks'][name] for name in ('inputs:edge', 'migrations_applied', 'mounts:edge')},
                         {'inputs:edge': True, 'migrations_applied': False, 'mounts:edge': False})
        self.assertFalse(outcome['passed'])

    def test_a_failing_ca_key_search_stops_the_deploy_before_up(self):
        calls, failure = self.deploy(search=stack.CheckFailed('failed: ca_key_not_unique:2'))
        self.assertNotIn('up', calls)
        record = failure.deploy_record
        self.assertEqual((record['failed_stage'], record['error']), ('up', 'failed: ca_key_not_unique:2'))
        self.assertIn('ca_key_search', record['beside_ms'])

    def test_a_failing_pull_waits_for_the_search_and_keeps_its_own_error(self):
        for search in (None, stack.CheckFailed('failed: ca_key_not_unique:2')):
            with self.subTest(search=search):
                calls, failure = self.deploy(search=search, pull=stack.remote.RemoteError('timeout'))
                self.assertEqual(calls[-1], 'searched')  # joined before the deploy raised
                self.assertNotIn('up', calls)
                self.assertEqual(failure.deploy_record['error'], 'remote:timeout')
                self.assertIn('ca_key_search', failure.deploy_record['beside_ms'])

    def test_the_up_action_makes_one_secrets_pass_of_its_own(self):
        stages = []

        def run(target, script, operation, stage, **kwargs):
            stages.append(stage)
            return 'ca_key_copies=1\nsecrets_ok' if operation == 'stack_secrets' else 'recreated='
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as patches:
            patches.enter_context(mock.patch.multiple(stack, RUNTIME=Path(tmp)/'runtime', services=mock.DEFAULT,
                                                      status_checks=mock.Mock(return_value={}), receipt=mock.Mock(return_value=''),
                                                      up_script=mock.Mock(return_value='script')))
            patches.enter_context(mock.patch.object(stack, 'rollout_state', return_value=({}, {})))
            patches.enter_context(mock.patch.object(stack.lis, 'RUNTIME'))
            patches.enter_context(mock.patch.object(stack.remote, 'load_target', return_value=dict(
                maps_vault_ocid='v', maps_compartment_ocid='c', maps_key_ocid='k')))
            patches.enter_context(mock.patch.object(stack.remote, 'run', side_effect=run))
            patches.enter_context(mock.patch.object(stack.pins, 'compose_images', return_value={}))
            patches.enter_context(mock.patch.object(stack.pins, 'load', return_value=({'tools': {}}, [])))
            patches.enter_context(mock.patch.object(stack.pins, 'reference', return_value='tools@sha256:0'))
            patches.enter_context(mock.patch.object(sys, 'argv', ['stack.py', 'up']))
            patches.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(stack.main(), 0)
        self.assertEqual(stages, ['vault', 'certificates', 'ca_key_search', 'compose_up'])


class IdentityChecksEverywhere(unittest.TestCase):
    """Phase 10: deploy, verify and reboot-check each carry the labouffe identity checks, and a failing one fails them."""
    FAILED = ({'identity_reachable': False, 'identity_refuses_strangers': True, 'no_standin': True},
              {'identity_probe': {}, 'standin_leftovers': []})

    def common(self):
        return [mock.patch.object(stack, 'identity_verify', return_value=self.FAILED),
                mock.patch.object(stack, 'public_verify', return_value=({'tls_edge': True}, {'pending': ['sign_in_shape']})),
                mock.patch.object(stack, 'features_live', return_value=({'feature:routing': False}, {'features_seconds': 600})),
                mock.patch.object(stack, 'map_verify', return_value={'map:tile': True}),
                mock.patch.object(stack, 'services', return_value={}),
                mock.patch.object(private_features_check, 'run_checks', return_value=({'areas_config': True}, {}))]

    def test_deploy(self):
        with contextlib.ExitStack() as stack_:
            for patch in self.common():
                stack_.enter_context(patch)
            stack_.enter_context(mock.patch.object(stack.pins, 'load', return_value=({}, [])))
            stack_.enter_context(mock.patch.object(stack, 'remote_compose', return_value=''))
            stack_.enter_context(mock.patch.object(stack.remote, 'run', return_value=BASEMAP_BYTES))
            stack_.enter_context(mock.patch.object(stack, 'configure', return_value={'paths_changed': 0}))
            stack_.enter_context(mock.patch.object(stack, 'deliver_national'))
            stack_.enter_context(mock.patch.multiple(stack, secrets_vault=mock.DEFAULT, secrets_certificates=mock.DEFAULT,
                                                     ca_key_search=mock.Mock(return_value=1)))
            stack_.enter_context(mock.patch.object(stack, 'running_images', return_value={}))
            stack_.enter_context(mock.patch.object(stack, 'rollout_state', return_value=({}, {})))
            stack_.enter_context(mock.patch.multiple(stack, managed=mock.Mock(return_value={}),
                                                     mount_checks=mock.Mock(return_value=({}, {}))))
            stack_.enter_context(mock.patch.object(stack, 'status_checks', return_value={}))
            stack_.enter_context(mock.patch.object(stack, 'image_checks', return_value={}))
            stack_.enter_context(mock.patch.object(stack.operate, 'utc_checks', return_value={}))
            stack_.enter_context(mock.patch.object(stack, 'boot_checks', return_value={}))
            outcome = stack.deploy(CONFIG, {}, IMAGES)
        self.assertIs(outcome['checks']['identity_reachable'], False)
        self.assertIs(outcome['checks']['feature:routing'], False)
        self.assertEqual(outcome['features_seconds'], 600)
        self.assertFalse(outcome['passed'])
        self.assertEqual(outcome['pending'], ['sign_in_shape'])

    def test_verify(self):
        with contextlib.ExitStack() as stack_:
            for patch in self.common():
                stack_.enter_context(patch)
            stack_.enter_context(mock.patch.object(stack, 'map_data'))
            results, detail = stack.verify(CONFIG, {}, None)
        self.assertEqual(results, {'tls_edge': True, 'feature:routing': False, 'map:tile': True, 'private:areas_config': True, **self.FAILED[0]})
        self.assertEqual(detail['pending'], ['sign_in_shape'])

    def test_reboot_check(self):
        with contextlib.ExitStack() as stack_:
            for patch in self.common():
                stack_.enter_context(patch)
            stack_.enter_context(mock.patch.object(stack.remote, 'run', side_effect=lambda t, script, op, stage, **k:
                                                   'up' if stage == 'wait' else 'enabled\nactive\n'))
            stack_.enter_context(mock.patch.object(stack.time, 'sleep'))
            stack_.enter_context(mock.patch.object(stack.subprocess, 'run', return_value=mock.Mock(returncode=0)))
            stack_.enter_context(mock.patch.object(stack, 'status_checks', return_value={}))
            checks = stack.reboot_check({}, {})
        self.assertIs(checks['identity_reachable'], False)
        self.assertIs(checks['feature:routing'], False)


class Rollback(unittest.TestCase):
    def repo(self, folder, *versions, name='app'):
        """A repository whose deploy/pins/<name>.env was committed once per text (None deletes it)."""
        run = lambda *a: subprocess.run(['git', '-C', str(folder), *a], check=True, capture_output=True)
        run('init', '-q')
        run('config', 'user.email', 't@example.test')
        run('config', 'user.name', 't')
        path = Path(folder)/f'deploy/pins/{name}.env'
        path.parent.mkdir(parents=True)
        for number, text in enumerate(versions):
            path.parent.mkdir(exist_ok=True)
            path.write_text(text) if text is not None else path.unlink()
            run('add', '-A')
            run('commit', '-q', '-m', str(number))
        return path

    @staticmethod
    def old(digest, tag='t'):
        return f'APP_TAG={tag}\nAPP_DIGEST=sha256:{digest*64}\nAPP_SOURCE=MapsService@x\n'

    @staticmethod
    def complete(digest, built='2026-12-23T10:00:00Z'):
        return (f'APP_TAG=t\nAPP_DIGEST=sha256:{digest*64}\nAPP_SOURCE=MapsService@{"c"*40}\nAPP_COMMIT={"c"*40}\n'
                f'APP_INPUTS={"d"*64}\nAPP_BUILT={built}\n')

    def test_a_release_rollback_restores_its_serving_file_before_anything_else(self):
        for name, restored in (('release', True), ('app', False)):
            calls = []
            with mock.patch.object(operate, 'previous_pin', return_value='pin'), \
                    mock.patch.object(stack.pins, 'parse', return_value=dict(commit='c'*40)), \
                    mock.patch.object(stack.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout='{}')) as shown, \
                    mock.patch.object(stack.national_services, 'restore_serving', side_effect=lambda text: calls.append(text)), \
                    mock.patch.object(stack.pins, 'PINS', mock.MagicMock()) as written, \
                    mock.patch.object(stack.pins, 'compose_images', side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):
                    stack.run_deploy({}, {}, {}, name, {}, 'now')
                self.assertEqual(calls, ['{}'] if restored else [])
                if restored:
                    self.assertIn(f"{'c'*40}:config/deploy/national-services.json", shown.call_args.args[0])
                    written.reset_mock()
                    with mock.patch.object(stack.national_services, 'restore_serving', side_effect=stack.national_services.Refused('no copy')), \
                            self.assertRaisesRegex(stack.CheckFailed, 'rollback_unavailable:release: no copy'):
                        stack.run_deploy({}, {}, {}, name, {}, 'now')
                    written.__truediv__.assert_not_called()

    def test_previous_pin_comes_from_git_history(self):
        with tempfile.TemporaryDirectory() as repo:
            self.repo(repo, self.old('1'), self.old('2'))
            self.assertEqual(operate.previous_pin('app', Path(repo)), self.old('1'))
            with self.assertRaises(operate.GateRefused):
                operate.previous_pin('gateway', Path(repo))

    def test_a_commit_that_keeps_the_digest_is_not_an_earlier_image(self):
        with tempfile.TemporaryDirectory() as repo:
            self.repo(repo, self.old('1'), self.old('2'), self.complete('2'), self.complete('2', '2026-12-24T10:00:00Z'))
            self.assertEqual(operate.previous_pin('app', Path(repo)), self.old('1'))

    def test_the_newest_other_image_is_chosen(self):
        with tempfile.TemporaryDirectory() as repo:
            self.repo(repo, self.old('1'), self.old('2'), None, self.old('3'), self.complete('3'))
            self.assertEqual(operate.previous_pin('app', Path(repo)), self.old('2'))

    def test_only_one_image_in_history_is_refused(self):
        with tempfile.TemporaryDirectory() as repo:
            self.repo(repo, self.old('1'), self.complete('1'))
            with self.assertRaisesRegex(operate.GateRefused, 'rollback_unavailable:app'):
                operate.previous_pin('app', Path(repo))

    def rollback(self, folder, *versions):
        """Run the rollback branch of a deploy against a scratch pin history; it stops right after writing the pin."""
        path = self.repo(folder, *versions)

        class Stop(Exception):
            pass
        with mock.patch.object(stack.pins, 'PINS', path.parent), \
                mock.patch.object(operate, 'previous_pin', lambda name, real=operate.previous_pin: real(name, Path(folder))), \
                mock.patch.object(stack.pins, 'compose_images', side_effect=Stop), \
                mock.patch.object(stack.remote, 'run') as run:
            try:
                stack.run_deploy({}, {}, {}, 'app', {}, 'now')
            except Stop:
                return path.read_text(), None
            except stack.CheckFailed as failure:
                return path.read_text(), str(failure)
            finally:
                run.assert_not_called()
        self.fail('the rollback branch neither wrote the pin nor refused it')

    def test_an_earlier_complete_pin_is_written_back(self):
        with tempfile.TemporaryDirectory() as repo:
            self.assertEqual(self.rollback(repo, self.complete('1'), self.complete('2')), (self.complete('1'), None))

    def test_an_earlier_pin_without_the_new_keys_is_refused_and_the_file_is_untouched(self):
        with tempfile.TemporaryDirectory() as repo:
            text, refusal = self.rollback(repo, self.old('1'), self.old('2'), self.complete('2'))
            self.assertEqual(text, self.complete('2'))
            self.assertRegex(refusal, r'^rollback_unavailable:app: the earlier pin is refused, commit missing')


class Reconcile(unittest.TestCase):
    def test_undeclared_missing_and_drift_are_named(self):
        found = {'edge': {}, 'stray': {}}
        results, undeclared = operate.reconcile(found, {'edge', 'gateway'}, {'image:edge': False})
        self.assertEqual(undeclared, ['stray'])
        self.assertEqual({k for k, v in results.items() if not v}, {'declared:gateway', 'no_undeclared', 'drift:edge'})

    STANDIN = 'standin container identity-cache c1\nstandin volume maps-staging_identity_database\n'

    def test_reconcile_changes_nothing_without_apply(self):
        with mock.patch.object(stack, 'services', return_value={'stray': {}}), \
                mock.patch.object(stack, 'running_images', return_value={}), \
                mock.patch.object(stack.remote, 'run', return_value=self.STANDIN) as run, \
                mock.patch.object(stack, 'remote_compose') as change:
            results, detail = stack.reconcile({}, IMAGES)
        change.assert_not_called()
        self.assertEqual([call.args[2:4] for call in run.call_args_list], [('stack_reconcile', 'standin')])  # read only
        self.assertFalse(results['no_standin'])
        self.assertEqual(detail, dict(undeclared=['stray'], standin_leftovers=['container identity-cache c1',
                                                                             'volume maps-staging_identity_database'], removed=[]))

    def test_apply_removes_stand_in_volumes_and_files_after_its_containers(self):
        order = []
        with mock.patch.object(stack, 'services', return_value={'identity-cache': {}}), \
                mock.patch.object(stack, 'running_images', return_value={}), \
                mock.patch.object(stack.remote, 'run', side_effect=lambda *a, **k: order.append(a[3]) or self.STANDIN), \
                mock.patch.object(stack, 'remote_compose', side_effect=lambda *a, **k: order.append(a[3])):
            _, detail = stack.reconcile({}, IMAGES, apply=True)
        self.assertEqual(order, ['standin', 'apply', 'remove_standin'])
        self.assertEqual(detail['removed'], ['identity-cache', 'container identity-cache c1', 'volume maps-staging_identity_database'])
        script = stack.STANDIN_VOLUMES + stack.STANDIN_PATHS
        self.assertTrue(all(path.startswith(('/opt/maps/', 'maps-staging_identity_')) for path in script))


class DeployLog(unittest.TestCase):
    def test_the_log_has_one_line_per_receipt_including_raising_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            receipts = root/'evidence'
            receipts.mkdir()
            records = {'20261203T000300Z': dict(started='20261203T000200Z', pins_sha256='b' * 64, passed=True),
                       '20261203T000100Z': dict(started='20261203T000000Z', pins_sha256='a' * 64, passed=False,
                                                failed_stage='pull', error='remote:remote_failed')}
            for name, record in records.items():
                (receipts/f'{name}-deploy.json').write_text(json.dumps(record))
            (receipts/'20261203T000400Z-up.json').write_text('{}')
            path = root/'DEPLOY_LOG.md'
            operate.write_log(receipts, root, path)
            operate.write_log(receipts, root, path)  # rewriting is idempotent: no duplicate lines
            rows = [line for line in path.read_text().splitlines() if line.startswith('| 2026')]
        self.assertEqual(rows, ['| 20261203T000000Z | `aaaaaaaaaaaaaaaa` | FAILED at pull | `evidence/20261203T000100Z-deploy.json` |',
                                '| 20261203T000200Z | `bbbbbbbbbbbbbbbb` | ok | `evidence/20261203T000300Z-deploy.json` |'])

    def test_a_raising_deploy_records_where_it_stopped(self):
        # 3 Dec 2026: the first deploy raised at pull and left no receipt and no log line.
        with mock.patch.object(stack.pins, 'load', return_value=({}, [])), mock.patch.object(stack, 'require_basemap_fits'), \
                mock.patch.object(stack, 'environment', return_value='A=1'), mock.patch.object(operate, 'gates', return_value=[]), \
                mock.patch.object(stack, 'remote_compose', side_effect=stack.remote.RemoteError('remote_failed')):
            with self.assertRaises(stack.remote.RemoteError) as caught:
                stack.deploy(stack.load_config(), {}, {})
        record = caught.exception.deploy_record
        self.assertEqual((record['failed_stage'], record['error'], record['passed']), ('configure', 'remote:remote_failed', False))
        self.assertEqual(record['stages'], {'pins': 'checked', 'gates': 'checked'})
        with mock.patch.object(stack, 'run_deploy', side_effect=ValueError('secret=abc')):
            with self.assertRaises(ValueError) as caught:
                stack.deploy(stack.load_config(), {}, {})
        self.assertEqual(caught.exception.deploy_record['error'], 'ValueError')  # never the exception text

    def test_main_writes_the_receipt_and_log_for_a_raising_deploy(self):
        source = (ROOT/'scripts/deploy/stack.py').read_text()
        branch = source[source.index("if args.action == 'deploy':"):source.index("elif args.action == 'reconcile':")]
        self.assertLess(branch.index("receipt('deploy', failure.deploy_record)"), branch.index('raise'))
        self.assertEqual(branch.count('operate.write_log('), 2)


class DeployTimings(unittest.TestCase):
    """The deploy receipt says where the time went: exclusive parts, so their sum never exceeds the whole."""
    SECONDS = dict(gates=2, inventory=3, configure=5, web_build=70, secrets_vault=7, secrets_certificates=17, pull=11,
                   ca_key_search_wait=5, national_files=3, up=13, images=19, utc=23, backups=29, logs=47, search_loaded=43, features=53, public_checks=31, map_checks=37,
                   identity_checks=41)
    LOADED = ({'search_loaded': True}, {'search_files': 'finished'})

    def deploy(self, fail_up=False):
        now, self.secrets_calls = [0.0], []
        # The fake clock is moved by one thread at a time: the search starts, the pull takes its 11 s beside it, and the
        # search's last 5 s pass while the deploy waits for it.
        searching, waiting = threading.Event(), threading.Event()

        class Watched(stack.Timings):
            @contextlib.contextmanager
            def part(self, name):
                with super().part(name):
                    if name == 'ca_key_search_wait':
                        waiting.set()
                    yield

        def takes(seconds, value=None):
            def fake(*args, **kwargs):
                now[0] += seconds
                return value
            return fake

        def compose(target, script, operation, stage, **kwargs):
            if stage == 'pull':
                self.assertTrue(searching.wait(5))
            now[0] += dict(containers=1.5, pull=11, utc=23)[stage]
            return ''

        def run(target, script, operation, stage, **kwargs):
            if stage == 'compose_up':
                now[0] += 13
                if fail_up:
                    raise stack.remote.RemoteError('remote_failed')
                return 'recreated=1'
            if operation == 'stack_secrets':
                self.secrets_calls.append(stage)
                if stage == 'ca_key_search':
                    searching.set()
                    self.assertTrue(waiting.wait(5))
                    now[0] += 5
                    return 'ca_key_copies=1\nsecrets_ok'
                now[0] += dict(vault=7, certificates=17)[stage]
                return 'secrets_ok'
            return BASEMAP_BYTES if stage == 'basemap_size' else ''
        fakes = dict(require_basemap_fits=takes(2), remote_compose=compose, map_data=takes(1, dict(release='r', snapshot_sha256='s')),
                     build_web=takes(70, True), managed=takes(1, {}), remote_listing=takes(1, {}), place=takes(2, 0),
                     differences=takes(0, ['x']), Timings=Watched, area_coverage=takes(0, dict(release_id='r', source_kind='admitted')),
                     deliver_national=takes(3), running_images=takes(0, {}), services=takes(0, {}),
                     image_checks=takes(19 / 2, {}), status_checks=takes(0, {}), mount_checks=takes(0, ({}, {})),
                     rollout_state=takes(0, ({'inputs:edge': False}, {})),
                     up_script=takes(0, 'script'), diagnostics=takes(0, 'd'), boot_checks=takes(0, {}),
                     schedule_backups=takes(29, {}), schedule_logs=takes(47, {}), search_loaded=takes(43, self.LOADED), features_live=takes(53, ({}, {})),
                     public_verify=takes(31, ({}, {})), map_verify=takes(37, {}),
                     identity_verify=takes(41, ({}, {})))
        with contextlib.ExitStack() as patches:
            patches.enter_context(mock.patch.multiple(stack, **fakes))
            patches.enter_context(mock.patch.object(stack.time, 'monotonic', lambda: now[0]))
            patches.enter_context(mock.patch.object(stack.remote, 'run', side_effect=run))
            patches.enter_context(mock.patch.object(stack.pins, 'load', return_value=({'tools': {}}, [])))
            patches.enter_context(mock.patch.object(stack.pins, 'reference', return_value='tools@sha256:0'))
            patches.enter_context(mock.patch.object(stack.operate, 'gates', return_value=[]))
            patches.enter_context(mock.patch.object(stack.operate, 'utc_checks', return_value={}))
            patches.enter_context(mock.patch.object(stack, 'environment', return_value='A=1'))
            patches.enter_context(contextlib.redirect_stderr(io.StringIO()))
            target = dict(maps_vault_ocid='v', maps_compartment_ocid='c', maps_key_ocid='k')
            return stack.deploy(CONFIG, target, IMAGES)

    def test_every_part_is_timed_once_and_they_explain_the_whole_deploy(self):
        outcome = self.deploy()
        expected = {name: seconds * 1000 for name, seconds in self.SECONDS.items()}
        # image_checks runs twice (9.5 s each here): once to decide on `up`, once as the images check, which also renders
        # the managed files (1 s) to compare with what the containers see.
        expected.update(up=22500, images=10500)
        self.assertEqual(outcome['stage_ms'], expected)
        total = sum(outcome['stage_ms'].values())
        self.assertLessEqual(total, outcome['elapsed_ms'])
        self.assertGreaterEqual(total, 0.95 * outcome['elapsed_ms'])
        self.assertEqual(set(outcome['stages']), set(operate.STAGES))
        self.assertEqual((outcome['stages']['configure'], outcome['stages']['up']), ('done', 'done'))
        # One secrets pass for the whole deploy, `up` included; the search's own time is beside the parts, not one of them.
        self.assertEqual(self.secrets_calls, ['vault', 'certificates', 'ca_key_search'])
        self.assertEqual((outcome['secrets_passes'], outcome['ca_key_copies']), (1, 1))
        self.assertEqual(outcome['beside_ms'], dict(ca_key_search=16000))

    def test_a_deploy_failing_in_up_keeps_the_times_so_far(self):
        with self.assertRaises(stack.remote.RemoteError) as caught:
            self.deploy(fail_up=True)
        record = caught.exception.deploy_record
        self.assertEqual(record['failed_stage'], 'up')
        self.assertEqual(list(record['stage_ms']),
                         ['gates', 'inventory', 'configure', 'web_build', 'secrets_vault', 'secrets_certificates', 'pull',
                          'ca_key_search_wait', 'national_files', 'up'])
        self.assertEqual((record['stage_ms']['web_build'], record['stage_ms']['up']), (70000, 22500))
        self.assertEqual((record['beside_ms'], record['secrets_passes']), (dict(ca_key_search=16000), 1))
        self.assertEqual(sum(record['stage_ms'].values()), record['elapsed_ms'])


class SearchLoaded(unittest.TestCase):
    """24 Dec 2026: the public checks ran while search read 11.4 GB; three failed and passed minutes later."""
    DOCKER = """#!/bin/bash
[ "$1" = compose ] && { echo made; exit 0; }
[ "$*" = "exec made cat /tmp/search-files" ] || { echo "unexpected: $*" >&2; exit 9; }
echo asked >> "$FAKE/asked"
n=$(wc -l < "$FAKE/asked"); state=$(sed -n "${n}p" "$FAKE/states"); [ -n "$state" ] || state=$(tail -n 1 "$FAKE/states")
[ "$state" = absent ] && exit 1
echo "$state"
"""

    def ask(self, *states, limit=None):
        """The script the server runs, over a docker that gives these states in turn and then keeps the last."""
        limit = limit or stack.SEARCH_WAIT
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder)
            (fake/'docker').write_text(self.DOCKER)
            (fake/'docker').chmod(0o755)
            (fake/'states').write_text('\n'.join(states) + '\n')
            # A sleep takes no time and moves the script's own clock, so a busy computer cannot use the limit up.
            clock = 'sleep() { SECONDS=$((SECONDS + $1)); }\n'

            def run(target, script, operation, stage, timeout, root):
                self.assertGreater(timeout, limit, 'the call would end before the wait does')
                return subprocess.run(['bash', '-c', clock + script], env=dict(os.environ, FAKE=folder, PATH=f'{folder}:/usr/bin:/bin'),
                                      capture_output=True, text=True, timeout=30, check=True).stdout
            with mock.patch.object(stack.remote, 'run', side_effect=run), mock.patch.object(stack, 'SEARCH_WAIT', limit):
                checks, detail = stack.search_loaded({})
            return checks['search_loaded'], detail['search_files'], len((fake/'asked').read_text().split())

    def test_it_waits_until_the_files_are_loaded(self):
        self.assertEqual(self.ask('absent', 'loading', 'loading', 'finished'), (True, 'finished', 4))

    def test_a_search_that_waits_for_the_release_service_is_waited_for(self):
        self.assertEqual(self.ask('loading', 'waiting', 'waiting', 'loading', 'finished'), (True, 'finished', 5))
        self.assertEqual(self.ask('waiting', limit=60)[:2], (False, 'waiting'))

    def test_the_wait_covers_the_release_wait_and_the_load(self):
        # 11.8 GB at the 48.6 MB/s that the disk gave on 25 December 2026 are 243 s, after the release service at the latest.
        script = (ROOT/'deploy/nominatim-serve.sh').read_text()
        self.assertGreaterEqual(stack.SEARCH_WAIT, int(re.search(r'MAPS_SEARCH_RELEASE_WAIT:-(\d+)', script)[1]) + 243)

    def test_a_search_that_is_loaded_already_is_not_waited_for(self):
        self.assertEqual(self.ask('finished'), (True, 'finished', 1))

    def test_a_failed_load_fails_at_once(self):
        self.assertEqual(self.ask('loading', 'failed'), (False, 'failed', 2))

    def test_a_search_that_dies_while_loading_is_waited_for_until_it_is_back_or_the_time_is_up(self):
        # Docker restarts it, and it reads its files again from the start. Its state is gone meanwhile (/tmp is empty).
        self.assertEqual(self.ask('loading', 'absent', 'absent', 'loading', 'finished'), (True, 'finished', 5))
        self.assertEqual(self.ask('loading', 'absent', limit=60)[:2], (False, 'absent'))

    def test_a_search_that_never_loads_fails_when_the_time_is_up(self):
        for state in ('loading', 'absent'):
            passed, said, _ = self.ask(state, limit=60)
            self.assertEqual((passed, said), (False, state))

    def test_the_deploy_waits_before_the_public_checks_and_a_failure_fails_it(self):
        for name in ('run_deploy', 'reboot_check'):
            source = inspect.getsource(getattr(stack, name))
            self.assertLess(source.index('search_loaded(target)'), source.index('public_verify('), name)

        with mock.patch.object(DeployTimings, 'LOADED', ({'search_loaded': False}, {'search_files': 'loading'})):
            outcome = DeployTimings('deploy').deploy()
        self.assertEqual((outcome['checks']['search_loaded'], outcome['passed'], outcome['search_files']), (False, False, 'loading'))


class FeaturesLive(unittest.TestCase):
    """25 Dec 2026: a reboot check passed 85 s before directions, PIN codes and searches were back. It never asked for them."""
    def ask(self, *answers, wait=30):
        """features_live over a site that gives these answers in turn and then keeps the last; a clock that only sleep moves."""
        now, left, asked = [0.0], list(answers), []

        def urlopen(request, timeout):
            asked.append(request)
            answer = left.pop(0) if len(left) > 1 else left[0]
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(answer if isinstance(answer, bytes) else json.dumps({'features': answer}).encode())

        def sleep(seconds):
            now[0] += seconds
        with mock.patch.object(stack.urllib.request, 'urlopen', side_effect=urlopen), mock.patch.object(stack, 'FEATURE_WAIT', wait), \
                mock.patch.object(stack.time, 'sleep', side_effect=sleep), mock.patch.object(stack.time, 'monotonic', lambda: now[0]), \
                contextlib.redirect_stderr(io.StringIO()):
            checks, detail = stack.features_live(CONFIG)
        self.assertEqual({r.full_url for r in asked}, {f"https://{CONFIG['public_hostname']}/api/v1/capabilities"})
        self.assertFalse(any('urllib' in r.get_header('User-agent').lower() for r in asked), 'Cloudflare refuses the default agent')
        return checks, detail['features_seconds'], len(asked)
    LIVE = {name: {'available': True, 'reason': 'RELEASE_ACTIVE'} for name in ('postal', 'routing', 'search')}
    AWAY = {name: {'available': False, 'reason': 'DATA_RELEASE_UNAVAILABLE'} for name in LIVE}

    def checks(self, **answers):
        return {f'feature:{name}': answers.get(name, True) for name in self.LIVE}

    def test_live_features_are_not_waited_for(self):
        self.assertEqual(self.ask(self.LIVE), (self.checks(), 0, 1))

    def test_it_waits_until_every_feature_is_back(self):
        checks, seconds, asked = self.ask(self.AWAY, {**self.LIVE, 'search': self.AWAY['search']}, self.LIVE)
        self.assertEqual((checks, asked), (self.checks(), 3))
        self.assertGreater(seconds, 0)

    def test_a_feature_that_stays_away_fails_by_name_when_the_time_is_up(self):
        checks, seconds, _ = self.ask({**self.LIVE, 'routing': self.AWAY['routing']})
        self.assertEqual(checks, self.checks(routing=False))
        self.assertLessEqual(seconds, 45)

    def test_an_answer_that_cannot_be_read_is_asked_again_and_never_passes(self):
        broken = (OSError('refused'), TimeoutError(), b'<html>', b'[]', b'{"features": []}', b'{"features": {"postal": true}}')
        self.assertEqual(self.ask(*broken, self.LIVE)[0], self.checks())
        for answer in broken:
            self.assertEqual(self.ask(answer)[0], self.checks(postal=False, routing=False, search=False), answer)

    def test_the_last_answer_counts_not_an_earlier_one(self):
        self.assertEqual(self.ask({**self.LIVE, 'routing': self.AWAY['routing']}, OSError('refused'))[0],
                         self.checks(postal=False, routing=False, search=False))

    def test_a_ship_asks_for_the_same_features(self):
        import ship
        self.assertIs(ship.REQUIRED, stack.FEATURES)


class BasemapFits(unittest.TestCase):
    ARCHIVE = 3347722240  # the national basemap folder on staging, 18 Dec 2026

    def test_the_compose_limit_holds_the_national_basemap(self):
        self.assertIsNone(operate.basemap_refusal(self.ARCHIVE, operate.martin_limit()))

    def test_an_archive_martin_cannot_cache_is_refused_at_the_byte(self):
        limit = self.ARCHIVE + operate.MARTIN_HEADROOM
        self.assertIsNone(operate.basemap_refusal(self.ARCHIVE, limit))
        self.assertIn('basemap_exceeds_martin_memory', operate.basemap_refusal(self.ARCHIVE + 1, limit))
        self.assertIn('basemap_exceeds_martin_memory', operate.basemap_refusal(self.ARCHIVE, 256 << 20))  # the limit before
        for missing in (None, 0):
            self.assertEqual(operate.basemap_refusal(missing, limit), 'basemap_size_unreadable')

    def test_deploy_refuses_before_it_changes_the_host(self):
        for size, kind in (('99999999999\n', 'basemap_exceeds_martin_memory'), ('', 'basemap_size_unreadable')):
            with mock.patch.object(operate, 'gates', return_value=[]), mock.patch.object(stack.pins, 'load', return_value=({}, [])), \
                    mock.patch.object(stack.remote, 'run', return_value=size), mock.patch.object(stack, 'configure') as configure, \
                    mock.patch.object(stack, 'environment', return_value=''):
                with self.assertRaisesRegex(stack.CheckFailed, kind):
                    stack.run_deploy(CONFIG, {}, {}, None, {}, 'now')
                configure.assert_not_called()


class Prune(unittest.TestCase):
    def test_the_previous_release_stays_for_a_rollback(self):
        registry = 'hyd.ocir.io/axboggo7hxqm/maps'
        now, before, older = ('sha256:' + c * 64 for c in '987')

        def previous(name):
            if name == 'assets':
                raise operate.GateRefused('rollback_unavailable')
            return f'APP_TAG=t\nAPP_DIGEST={before}\n'
        listing = ''.join(f'{registry}/app  {d}\n' for d in (now, before, older)) + '---\n'
        self.assertEqual(operate.rollback_digests(['app', 'assets'], previous), {before})
        with mock.patch.object(stack.pins, 'load', return_value=({'app': {'digest': now}}, [])), \
                mock.patch.object(operate, 'previous_pin', previous), \
                mock.patch.object(stack.operate, 'rollback_digests', lambda names, p=previous, real=operate.rollback_digests: real(names, p)), \
                mock.patch.object(stack.remote, 'run', return_value=listing) as run:
            self.assertEqual(stack.prune({'registry': registry}, {}, apply=True)['removed'], [older])
        self.assertEqual(run.call_args.args[1], f'docker image rm {older}')

    def test_only_unreferenced_unused_maps_images(self):
        registry = 'hyd.ocir.io/axboggo7hxqm/maps'
        text = (f'{registry}/app sha256:pinned id1\n{registry}/app sha256:old id2\n{registry}/edge sha256:old2 id3\n'
                'docker.io/library/busybox sha256:x id4\n---\nid3\n')
        self.assertEqual(operate.prune_candidates(text, registry, {'sha256:pinned'}), ['id2'])

    def test_the_containerd_store_listing_observed_on_the_vm(self):
        # `docker images --format '{{.Repository}} {{.Digest}} {{.ID}}'` on Docker 29.10.1 (containerd store): no Digest.
        registry = 'hyd.ocir.io/axboggo7hxqm/maps'
        pinned, old, used = 'sha256:' + '9' * 64, 'sha256:' + '6' * 64, 'sha256:' + '5' * 64
        text = (f'{registry}/app  {pinned}\n{registry}/app  {old}\n{registry}/martin  {used}\ncaddy  sha256:{"8" * 64}\n'
                f'---\n{registry}/app:t@{pinned}\n{used}\n')
        self.assertEqual(operate.prune_candidates(text, registry, {pinned}), [old])
        with self.assertRaises(operate.GateRefused):
            operate.prune_candidates(f'{registry}/app\n---\n', registry, set())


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
        self.assertLess(script.index('fail checksum'), script.index('docker volume create'))

    def test_a_failure_is_reported_as_a_named_line_not_lost(self):
        # remote.run discards stdout on a non-zero exit, so the first live drill (3 Dec 2026) showed only
        # remote_failed. The script must end 0 with the failed:<stage> line that restore_checks judges.
        with tempfile.TemporaryDirectory() as folder:
            stub = Path(folder)/'bin'
            stub.mkdir()
            (stub/'docker').write_text('#!/bin/sh\nexit 0\n')
            (stub/'docker').chmod(0o755)
            empty = Path(folder)/'backups'
            empty.mkdir()
            script = operate.render(operate.RESTORE_SCRIPT, compose='docker compose', project='p', name='latest',
                                    source='local', namespace='-', bucket='-', backups=empty,
                                    version=operate.VERSION_SQL, counts=operate.COUNTS_SQL)
            result = subprocess.run(['bash', '-s'], input=script, text=True, capture_output=True,
                                    env={'PATH': f'{stub}:/usr/bin:/bin'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('failed:missing_local_backup', result.stdout)
        self.assertFalse(operate.restore_checks(result.stdout)['restored'])

    def test_the_scratch_database_runs_no_init_scripts(self):
        # It must hold exactly what the dump restores; the image's PostGIS init script would add its own objects.
        self.assertIn('--tmpfs /docker-entrypoint-initdb.d', operate.RESTORE_SCRIPT)

    def test_scripts_render_completely_and_parse(self):
        values = dict(compose='docker compose', project='p', name='latest', source='local', namespace='n', bucket='b',
                      backups='/opt/maps/backups', version=operate.VERSION_SQL, counts=operate.COUNTS_SQL,
                      volume='maps-staging_security_journal', hourly=48, daily=14, calendar='hourly',
                      run='cnVu', unit='dW5pdA==', timer='dGltZXI=')
        for script in (operate.RESTORE_SCRIPT, operate.BACKUP_LOCAL_SCRIPT, operate.BACKUP_SCRIPT,
                       operate.BACKUP_ON_SCRIPT, operate.BACKUP_OFF_SCRIPT, operate.BACKUP_CHECK_SCRIPT, operate.FETCH_SCRIPT):
            rendered = operate.render(script, **values)
            self.assertEqual(subprocess.run(['bash', '-n'], input=rendered, text=True).returncode, 0)
        for script in (operate.BACKUP_SCRIPT, operate.FETCH_SCRIPT):
            with self.assertRaises(operate.GateRefused):
                operate.render(script, compose='c')

    def test_backup_needs_the_h11a_bucket(self):
        # Switched off (setUpModule): backup refuses before contacting the VM.
        with mock.patch.object(stack.remote, 'run') as run:
            with self.assertRaisesRegex(stack.CheckFailed, 'backups_off'):
                stack.backup({})
        run.assert_not_called()
        # Turned on without H11a: backup, schedule_script and deploy all refuse before contacting the VM.
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder)/'backup.json'
            cfg.write_text(json.dumps(dict(enabled=True, on_calendar='hourly', keep_hourly=48, keep_daily=14)))
            with mock.patch.object(stack, 'BACKUP_CONFIG', cfg), mock.patch.object(stack.remote, 'run') as run:
                with self.assertRaisesRegex(stack.CheckFailed, 'H11a'):
                    stack.backup({})
                with self.assertRaisesRegex(stack.CheckFailed, 'H11a'):
                    stack.schedule_script({}, stack.backup_settings())
                with mock.patch.object(operate, 'gates', return_value=[]), \
                        mock.patch.object(stack.pins, 'load', return_value=({}, [])), \
                        mock.patch.object(stack, 'place') as place:
                    with self.assertRaisesRegex(stack.CheckFailed, 'H11a'):
                        stack.deploy(CONFIG, {}, IMAGES)
                place.assert_not_called()
            run.assert_not_called()
        for bad in ({'maps_backup_bucket': 'b; reboot', 'maps_backup_namespace': 'n'},
                    {'maps_backup_bucket': 'b', 'maps_backup_namespace': 'N$'}):
            with self.subTest(bad), self.assertRaises(stack.CheckFailed):
                stack.backup_bucket(bad)
        # A local drill dump needs no bucket and never reaches the object store.
        with mock.patch.object(stack.remote, 'run', return_value='backup=maps-x.dump') as run:
            stack.backup({}, local=True)
        script = run.call_args[0][1]
        self.assertNotIn('oci os object', script)
        for bad in ('../x', 'maps-1.dump; rm -rf /', 'latest '):
            with self.subTest(bad), self.assertRaises(stack.CheckFailed):
                stack.restore_check({}, bad, local=True)
                stack.fetch_backup({}, bad)


class BackupSchedule(unittest.TestCase):
    def test_committed_settings_match_the_adopted_plan(self):
        settings = stack.backup_settings(ROOT/'config/deploy/backup.json')
        self.assertEqual((settings['enabled'], settings['keep_hourly'], settings['keep_daily']), (True, 48, 14))
        objectives = json.loads(stack.OBJECTIVES.read_text())
        self.assertEqual((objectives['status'], objectives['rpo_s'], objectives['rto_s'], objectives['met_today']),
                         ('adopted', 3900, 14400, False))
        # Nothing installed by the schedule touches repo/deploy, whose files services mount and configure manages.
        for script in (operate.BACKUP_ON_SCRIPT, operate.BACKUP_OFF_SCRIPT):
            self.assertNotIn('repo/deploy', script)
        self.assertIn('/opt/maps/backups/backup.sh', operate.render(operate.BACKUP_UNIT, backups='/opt/maps/backups'))

    def test_backup_settings_refuses_ambiguous_or_invalid_values(self):
        base = dict(enabled=False, on_calendar='hourly', keep_hourly=48, keep_daily=14)
        bad_edits = (dict(enabled='true'), dict(enabled=1), dict(enabled=None),
                     dict(on_calendar='daily'), dict(keep_hourly=0), dict(keep_daily=-1), dict(keep_hourly=True))
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder)/'backup.json'
            for edit in bad_edits:
                with self.subTest(edit):
                    cfg.write_text(json.dumps({**base, **edit}))
                    with self.assertRaisesRegex(stack.CheckFailed, 'backup_config_invalid'):
                        stack.backup_settings(cfg)

    def test_backup_checks_for_off_and_on(self):
        self.assertEqual(operate.backup_checks('timer=inactive\nenabled=absent\n', False, 3900),
                         {'backup_schedule_off': True})
        self.assertEqual(operate.backup_checks('timer=inactive\nenabled=not-found\n', False, 3900),
                         {'backup_schedule_off': True})
        for bad in ('timer=active\nenabled=enabled\n', 'timer=inactive\nenabled=disabled\n', 'timer=inactive\nenabled=enabled\n'):
            with self.subTest(bad):
                self.assertEqual(operate.backup_checks(bad, False, 3900), {'backup_schedule_off': False})
        self.assertEqual(operate.backup_checks('timer=active\nenabled=enabled\nage=3900\n', True, 3900),
                         {'backup_timer': True, 'backup_recent': True})
        self.assertEqual(operate.backup_checks('timer=active\nenabled=enabled\nage=3901\n', True, 3900),
                         {'backup_timer': True, 'backup_recent': False})
        self.assertEqual(operate.backup_checks('timer=active\nenabled=enabled\n', True, 3900),
                         {'backup_timer': True, 'backup_recent': False})
        self.assertEqual(operate.backup_checks('timer=inactive\nenabled=enabled\nage=10\n', True, 3900),
                         {'backup_timer': False, 'backup_recent': True})

    def _run_backup(self, journal_files, existing_dumps, *, omit_new_from_list=False, flock_rc=0, keep_hourly=2, keep_daily=2):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = temp.name
        if True:
            root = Path(folder)
            backups, journal, bucket, stub = root/'backups', root/'journal', root/'bucket', root/'bin'
            backups.mkdir(); journal.mkdir(); bucket.mkdir(); stub.mkdir()
            for name, content in journal_files.items():
                (journal/name).write_bytes(content)
            for name in existing_dumps:
                (bucket/name).write_bytes(b'old')
            log = root/'ops.log'
            (stub/'flock').write_text(f'#!/bin/sh\necho "flock $*" >> "{log}"\nexit {flock_rc}\n')
            (stub/'docker').write_text(f'''#!/bin/sh
echo "docker $*" >> "{log}"
case "$1 $2" in
  "volume inspect") echo "{journal}" ;;
  "compose exec") printf 'fake-pg-dump\\n' ;;
  *) exit 9 ;;
esac
''')
            omit = 'yes' if omit_new_from_list else 'no'
            (stub/'oci').write_text(f'''#!/bin/sh
python3 - "$@" <<'PY'
import json, os, shutil, sys
args = sys.argv[1:]
bucket, log, omit = {str(bucket)!r}, {str(log)!r}, {omit!r}
sub = args[2]
with open(log, 'a') as out:
    out.write('oci ' + sub + ' ' + ' '.join(args) + '\\n')
if sub == 'put':
    name = args[args.index('--name') + 1]
    src = args[args.index('--file') + 1]
    shutil.copy2(src, os.path.join(bucket, name))
elif sub == 'list':
    names = sorted(os.listdir(bucket))
    if omit == 'yes':
        names = [n for n in names if not n.endswith('.dump') or n in {list(existing_dumps)!r}]
    print(json.dumps(names))  # compact JSON as well as indented JSON must parse cleanly
elif sub == 'delete':
    name = args[args.index('--object-name') + 1]
    os.remove(os.path.join(bucket, name))
elif sub == 'get':
    name = args[args.index('--name') + 1]
    dst = args[args.index('--file') + 1]
    shutil.copy2(os.path.join(bucket, name), dst)
PY
''')
            for exe in ('flock', 'docker', 'oci'):
                (stub/exe).chmod(0o755)
            script = operate.render(operate.BACKUP_SCRIPT, compose='docker compose', backups=backups,
                                    namespace='ns', bucket='bk', volume='maps-staging_security_journal',
                                    hourly=keep_hourly, daily=keep_daily)
            done = subprocess.run(['bash', '-s'], input=script, text=True, capture_output=True,
                                  env={'PATH': f'{stub}:{os.path.dirname(sys.executable)}:/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin',
                                       'HOME': str(root)})
            ops = log.read_text().splitlines() if log.exists() else []
            remaining = sorted(os.listdir(bucket))
            left_work = [p.name for p in backups.iterdir() if p.name.startswith('.upload.')]
            last_success = (backups/'last-success').exists()
            saved_tar = None
            tar_files = [p for p in bucket.iterdir() if p.name.startswith('journal-') and p.name.endswith('.tar')
                         and p.name not in existing_dumps]
            if done.returncode == 0 and tar_files:
                extract = root/'extracted'
                extract.mkdir()
                subprocess.run(['tar', '-C', str(extract), '-xpf', str(sorted(tar_files)[-1])], check=True)
                saved_tar = {p.name: p.read_bytes() for p in extract.iterdir()}
            return done, ops, remaining, left_work, last_success, saved_tar, backups, bucket, stub

    def test_backup_uploads_dump_last_trims_torn_line_and_prunes_by_hourly_and_daily(self):
        old_dumps = [
            'maps-20261201T000000Z.dump', 'maps-20261201T000000Z.dump.sha256',
            'journal-20261201T000000Z.tar', 'journal-20261201T000000Z.tar.sha256',
            'maps-20261202T010000Z.dump', 'maps-20261202T010000Z.dump.sha256',
            'journal-20261202T010000Z.tar', 'journal-20261202T010000Z.tar.sha256',
            'maps-20261202T020000Z.dump', 'maps-20261202T020000Z.dump.sha256',
            'journal-20261202T020000Z.tar', 'journal-20261202T020000Z.tar.sha256',
        ]
        journal = {'edge.jsonl': b'{"seq":1}\n{"torn":', 'register.json': b'{"changes":1}\n', 'register.tmp': b'{', 'ignore.txt': b'stray'}
        done, ops, remaining, left_work, last_success, saved_tar, backups, bucket, stub = self._run_backup(
            journal, old_dumps, keep_hourly=2, keep_daily=2)
        self.assertEqual(done.returncode, 0, done.stderr)
        puts = [line.split('--name ')[1].split()[0] for line in ops if line.startswith('oci put ')]
        stamp = puts[-1].removeprefix('maps-').removesuffix('.dump')
        self.assertEqual(puts, [f'journal-{stamp}.tar', f'journal-{stamp}.tar.sha256',
                                f'maps-{stamp}.dump.sha256', f'maps-{stamp}.dump'])
        # Later changes are not in this copy, so it does not carry the register that would say it is whole.
        self.assertEqual(saved_tar, {'edge.jsonl': b'{"seq":1}\n'})
        self.assertLess(operate.BACKUP_SCRIPT.index('fcntl.flock(held, fcntl.LOCK_SH)'), operate.BACKUP_SCRIPT.index('names = sorted(os.listdir(source))'))
        # Keep newest 2 (new stamp + 20261202T020000Z) across 2 days (new day + 20261202):
        # 20261202T010000Z and 20261201T000000Z are pruned together with their journals and checksums.
        expected = sorted([
            f'maps-{stamp}.dump', f'maps-{stamp}.dump.sha256',
            f'journal-{stamp}.tar', f'journal-{stamp}.tar.sha256',
            'maps-20261202T020000Z.dump', 'maps-20261202T020000Z.dump.sha256',
            'journal-20261202T020000Z.tar', 'journal-20261202T020000Z.tar.sha256',
        ])
        self.assertEqual(remaining, expected)
        self.assertEqual(left_work, [])
        self.assertTrue(last_success)
        # Fetch verifies checksums before moving files into backups dir, and rejects corrupted bytes.
        fetch_script = operate.render(operate.FETCH_SCRIPT, backups=backups, namespace='ns', bucket='bk', name='latest')
        env = {'PATH': f'{stub}:{os.path.dirname(sys.executable)}:/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin', 'HOME': str(backups.parent)}
        fetched = subprocess.run(['bash', '-s'], input=fetch_script, text=True, capture_output=True, env=env)
        self.assertEqual(fetched.returncode, 0, fetched.stderr)
        self.assertTrue((backups/f'maps-{stamp}.dump').exists())
        self.assertTrue((backups/f'journal-{stamp}.tar').exists())
        (backups/f'journal-{stamp}.tar').unlink()
        (bucket/f'journal-{stamp}.tar').write_bytes(b'corrupted')
        bad_fetch = subprocess.run(['bash', '-s'], input=fetch_script, text=True, capture_output=True, env=env)
        self.assertNotEqual(bad_fetch.returncode, 0)
        self.assertFalse((backups/f'journal-{stamp}.tar').exists())

    def test_backup_guards_fail_without_deleting_or_marking_success(self):
        # Empty/torn-only journal stops before uploading or writing last-success.
        done, ops, remaining, left_work, last_success, *_ = self._run_backup({'edge.jsonl': b'no-newline'}, [])
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('security_journal_empty', done.stderr)
        self.assertEqual(remaining, [])
        self.assertFalse(any(line.startswith('oci ') for line in ops))
        self.assertFalse(last_success)
        self.assertEqual(left_work, [])
        # Listing that omits the new backup deletes nothing and writes no last-success.
        old = ['maps-20261201T000000Z.dump', 'journal-20261201T000000Z.tar']
        done, ops, remaining, left_work, last_success, *_ = self._run_backup(
            {'edge.jsonl': b'{"seq":1}\n'}, old, omit_new_from_list=True, keep_hourly=1, keep_daily=1)
        self.assertEqual(done.returncode, 5, done.stderr)
        self.assertIn('backup_not_listed', done.stderr)
        self.assertFalse(any(line.startswith('oci delete ') for line in ops))
        self.assertTrue(set(old).issubset(remaining))
        self.assertFalse(last_success)
        # Lock timeout exits 3 before touching docker or oci.
        done, ops, remaining, left_work, last_success, *_ = self._run_backup({'edge.jsonl': b'{"seq":1}\n'}, old, flock_rc=1)
        self.assertEqual(done.returncode, 3, done.stderr)
        self.assertIn('backup_lock_timeout', done.stderr)
        self.assertEqual([line.split()[0] for line in ops], ['flock'])
        self.assertFalse(last_success)


class GatewayCapacity(unittest.TestCase):
    def test_the_gateway_jvm_gets_two_cpus(self):
        """With a 1-CPU cap the JVM picks the single-threaded Serial GC and 2 JIT threads that share that CPU with requests.
        Minutes after a deploy recreated it, the cold gateway hit its cap under the rated 205 requests/s (0.96 cores,
        1.36 s throttled per second) and failed 780 requests in 14 s (P13-T011 run 20261213T120407Z, decision D9)."""
        gateway = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['gateway']
        self.assertGreaterEqual(gateway['cpus'], 2)

    def test_the_tile_path_has_room_for_the_rated_tile_load(self):
        """With 0.5 CPU each, the public tile service sat at its cap (0.48-0.53 cores) for the whole rated 200 tiles/s
        window and the proxy reached 0.49 at the start, while the 4-core VM used about 2 cores. The gateway then waited
        out its 3 s response timeout and returned 504 for about 11,800 tiles in 120 s (P14-T005 runs 20261215T044709Z
        and 20261215T045426Z)."""
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertGreaterEqual(services['public']['cpus'], 2)
        self.assertGreaterEqual(services['proxy']['cpus'], 1)

    def test_the_proxy_keeps_its_memory_under_overload(self):
        """At 2x and 2.5x the rated mix the proxy held about 650 client connections and reached its 160 MiB limit (167 MiB
        current: 127 MiB anon plus 54 MiB of socket buffers). The kernel swapped its memory out (host swap 9 -> 60 MiB)
        and it then took up to 264 major page faults a second, so every request through it stalled and goodput fell to
        124/s (P14-T006 run 20261218T010130Z). The limit is now at least twice that peak, and GOMEMLIMIT keeps the Go
        heap below it with room left for the measured socket buffers."""
        proxy = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['proxy']
        limit_mib = int(re.fullmatch(r'(\d+)m', proxy['mem_limit']).group(1))
        heap_mib = int(re.fullmatch(r'(\d+)MiB', proxy['environment']['GOMEMLIMIT']).group(1))
        self.assertGreaterEqual(limit_mib, 2*167)
        self.assertLessEqual(heap_mib + 64, limit_mib)
        self.assertGreaterEqual(heap_mib, 2*127)

if __name__ == '__main__':
    unittest.main()
