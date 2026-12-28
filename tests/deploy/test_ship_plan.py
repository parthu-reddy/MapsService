"""scripts/deploy/ship_plan.py: a ship ends early only when every question was answered and every answer says nothing
differs (FasterPipeline P6.2). What ship.py does with the answer is in test_ship.py.

`Plans` runs the real plan() over a scratch copy of this repository, whose committed code answers for a made-up server.
`Pending` asks each question of a clean server and of one that differs in one thing. `Restarts` holds the prediction
against the table of the real restart rule (test_service_inputs.SOURCES)."""
import concurrent.futures
import contextlib
import datetime
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rollout_sandbox as sandboxes  # noqa: E402
import test_public_ingress as ingress  # noqa: E402
import test_service_inputs as rule  # noqa: E402
from rollout_sandbox import ROOT, stack  # noqa: E402
import image_inputs  # noqa: E402
import pins  # noqa: E402
import remote  # noqa: E402
import ship  # noqa: E402
import ship_plan  # noqa: E402
import stack_build  # noqa: E402

# Appended to the scratch repository's own modules: the made-up server answers what was recorded for the base commit.
FAKE_REMOTE = '''
import contextlib as _contextlib


@_contextlib.contextmanager
def shared_connection(target):
    yield


def run(target, script, operation, stage, **kwargs):
    folder = Path(os.environ['FAKE_SERVER'])
    if os.environ.get('FAKE_FAIL') == stage:
        raise RemoteError('remote_failed')
    if os.environ.get('FAKE_SLEEP') == stage:
        (folder/'asked').write_text(str(os.getpid()))
        time.sleep(60)
    key = f'{operation}.{stage}'
    if stage == 'definitions':
        key = script.split()[-1].rsplit('/', 1)[-1]
    if os.environ.get('FAKE_RECORD') and not (folder/'stack_configure.listing').exists():
        import pins, stack
        images = pins.compose_images()
        files = stack.managed(stack.load_config(), None, images)
        (folder/key).write_text(''.join(f'{p} {o} {m:o} {d}\\n' for p, (o, m, d) in stack.expected_listing(files).items()))
        for name in ('compose.env', 'compose.production.json', 'compose.cloudflare.json'):
            (folder/name).write_bytes(next(data for path, (data, _, _) in files.items() if path.endswith('/' + name)))
        running = []
        for service, variable in stack.service_variables().items():
            named, digest = images[variable].split('@')
            running.append(f'{service} linux/arm64 {json.dumps([named.rsplit(":", 1)[0] + "@" + digest])}\\n')
        (folder/'stack_images.inspect').write_text(''.join(running))
        names = sorted(stack.expected_services())
        (folder/'stack_status.inspect').write_text(''.join(
            f'{n} exited none 0 0\\n' if n == 'secrets-init' else f'{n} running healthy 0 0\\n' for n in names))
        state = {n: dict(current=True, inputs={}, started={}) for n in names}
        (folder/'stack_deploy.service_inputs').write_text(f'{json.dumps(state)}\\n{stack.tools_image()}\\n')
        (folder/'stack_deploy.mounted_files').write_text(json.dumps({n: [] for n in names}))
    return (folder/key).read_text()
'''
FAKE_SHIP = '''

def capabilities(fetch=None):
    if os.environ.get('FAKE_CAPABILITIES') == 'down':
        raise Failed('capabilities_unreachable')
    return {'search': {'available': True}}
'''
FAKE_STACK = '''

def release_config(config):
    return (national_services.OUT/'shipment.json').read_text()
'''
DRIVER = '''import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import preflight, ship_plan
preflight.ROOT = ship_plan.ROOT = Path(sys.argv[2])
print(json.dumps(ship_plan.plan(sys.argv[3], full=sys.argv[4] == 'full')))
'''
NOT_COPIED = ('evidence/', 'docs/', 'execution/', 'phased-plan/', 'research-report-supplemental-plan/')


class Scratch:
    """This repository's code and configuration as one commit of its own, with pins of exactly its inputs."""

    def __init__(self, folder):
        self.folder = folder
        self.repo, self.server, self.tmp = folder/'repo', folder/'server', folder/'tmp'
        for made in (self.repo, self.server, self.tmp):
            made.mkdir()
        listed = subprocess.run(['git', 'ls-files', '-z', '-co', '--exclude-standard'], cwd=ROOT, capture_output=True,
                                text=True, check=True).stdout.split('\0')
        for name in listed:
            source = ROOT/name
            if name and not name.startswith(NOT_COPIED) and source.is_file() and not source.is_symlink():
                (self.repo/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, self.repo/name)
        for path, text in (('scripts/deploy/remote.py', FAKE_REMOTE), ('scripts/deploy/ship.py', FAKE_SHIP),
                           ('scripts/deploy/stack.py', FAKE_STACK)):
            self.append(path, text)
        fixtures = folder/'fixtures'
        for name, more in ((stack_build.SNAPSHOT, dict(archive_sha256='0' * 64)), (stack_build.BUNDLE, dict(files=dict.fromkeys(stack.page_map_files())))):
            (fixtures/name).parent.mkdir(parents=True)
            (fixtures/name).write_text(json.dumps(dict(synthetic=True, production_admitted=False, **more)))
        config = json.loads((self.repo/'config/deploy/oracle-staging.json').read_text())
        config['map_data'] = dict(fixtures=str(fixtures), snapshot_manifest_sha256=self.digest(fixtures/stack_build.SNAPSHOT),
                                  bundle_manifest_sha256=self.digest(fixtures/stack_build.BUNDLE), archive_sha256='0' * 64)
        (self.repo/'config/deploy/oracle-staging.json').write_text(json.dumps(config))
        # The backup switch is off here, whatever the committed file says: the made-up server has no schedule.
        backup = json.loads((self.repo/'config/deploy/backup.json').read_text())
        (self.repo/'config/deploy/backup.json').write_text(json.dumps(dict(backup, enabled=False)))
        self.git('init', '--quiet')
        first = self.commit('code')
        built = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        for name, value in image_inputs.fingerprints(first, self.repo).items():
            self.pin(name, INPUTS=value, BUILT=built, COMMIT=first)
        self.base = self.commit('pins')
        self.checkout_state(config, fixtures)
        key = folder/'key'
        key.write_text('made up')
        key.chmod(0o600)
        self.target = folder/'target.json'
        self.target.write_text(json.dumps(dict(
            schema_version=1, name='oracle-staging', host='plan-made-up.invalid', user='nobody', ssh_key_path=str(key),
            maps_vault_ocid='v', maps_compartment_ocid='c', maps_key_ocid='k')))
        for name, text in (('stack_secrets.secrets_check', 'secrets_ok\n'), ('stack_secrets.certificates', 'secrets_ok\n'),
                           ('ship_plan.boot_unit', f'enabled\nactive\nretired-unit-absent\n{stack.sha256_text(stack.BOOT_UNIT)}\n'),
                           ('stack_backup.check', 'timer=inactive\nenabled=not-found\n'),
                           ('stack_logs.check', 'timer=active\nenabled=enabled\noldest_days=2 late=0 containers=13\n'),
                           ('ship_plan.log_files', ''.join(f'{stack.sha256_text(text)}  {path}\n' for path, text in stack.log_files(config).items()))):
            (self.server/name).write_text(text)
        (folder/'driver.py').write_text(DRIVER)

    @staticmethod
    def digest(path):
        return stack_build.sha256(path.read_bytes())

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.email=a@b', '-c', 'user.name=a', *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, subject, author='a'):
        self.git('add', '-A')
        self.git('commit', '--quiet', '-m', subject, f'--author=a <{author}>')
        return self.git('rev-parse', 'HEAD')

    def append(self, path, text):
        (self.repo/path).parent.mkdir(parents=True, exist_ok=True)
        with open(self.repo/path, 'a') as file:
            file.write(text)

    def pin(self, name, **values):
        path = self.repo/f'deploy/pins/{name}.env'
        prefix = name.upper().replace('-', '_') + '_'
        text = path.read_text()
        if 'COMMIT' in values:  # a source that names a commit of this repository names that one
            text = re.sub(r'MapsService@\S+', f"MapsService@{values['COMMIT']}", text)
        lines = [line.split('=', 1) for line in text.splitlines()]
        path.write_text(''.join(f'{k}={values.get(k.removeprefix(prefix), v)}\n' for k, v in lines))

    def change(self, path, text, parent=None):
        """A commit on top of `parent` (the base) that appends to one file."""
        self.git('checkout', '--quiet', '--detach', parent or self.base)
        self.append(path, text)
        return self.commit(f'change {path}')

    def checkout_state(self, config, fixtures):
        """What the checkout holds after shipping the base: the web build and its key, the shipment, the ship receipt."""
        held = self.repo/'.tools/deploy/oracle-staging'
        (held/'web/assets').mkdir(parents=True)
        (held/'web/index.html').write_text('<html>')
        (held/'web/assets/app.js').write_text('app')
        prepared = self.folder/'prepared'
        stack_build.prepare(fixtures, prepared, stack.origin(config))
        tree = self.git('ls-tree', '-r', 'HEAD', '--', 'apps/web')
        digest = stack_build.tree_digest(prepared/'public-maps', prepared/'map-assets')
        (held/'web.inputs').write_text(stack.sha256_text(stack.sha256_text(tree) + digest + stack.origin(config)) + '\n')
        (held/'national-services').mkdir()
        (held/'national-services/shipment.json').write_text('{}')
        receipts = self.repo/'evidence/deploy/oracle-staging/ship'
        receipts.mkdir(parents=True)
        # The newer one ended early, so it shipped nothing: what waits is counted from the older one.
        for stamp, commit, early in (('20261223T000000Z', self.base, False), ('20261223T010000Z', '0'*40, True)):
            (receipts/f'{stamp}-ship.json').write_text(json.dumps(dict(
                schema_version=1, kind='ship', started=stamp, finished=stamp, elapsed_ms=1, commit=commit,
                skip_publish=False, nothing_to_ship=early, passed=True, error_kind=None, stages=[])))

    def environment(self, **more):
        env = dict(os.environ, MAPS_DEPLOY_TARGET=str(self.target), FAKE_SERVER=str(self.server), TMPDIR=str(self.tmp),
                   PYTHONDONTWRITEBYTECODE='1')
        env.update(more)
        return env

    def command(self, sha, full=False):
        return [sys.executable, str(self.folder/'driver.py'), str(self.repo/'scripts/deploy'), str(self.repo), sha,
                'full' if full else 'ship']

    def plan(self, sha, full=False, **env):
        done = subprocess.run(self.command(sha, full), env=self.environment(**env), capture_output=True, text=True,
                              timeout=90)
        assert done.returncode == 0, done.stderr
        return dict(json.loads(done.stdout), stderr=done.stderr)

    def copies(self):
        return list(self.tmp.glob('maps-preflight-*/*'))


class Plans(unittest.TestCase):
    """One scratch repository; the plans of its commits run side by side."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        box = cls.box = Scratch(Path(folder.name).resolve())
        cls.recorded = box.plan(box.base, FAKE_RECORD='1')
        document = box.change('docs/made.md', 'words\n')
        box.append('config/technology/P02-candidates.json', '\n')  # a served file that a publish run also writes
        pinned = box.commit('pins of a publish run', author=ship.PINS_AUTHOR)
        commits = dict(
            documents=document,
            caddyfile=box.change('deploy/Caddyfile.cloudflare', '# changed\n', parent=pinned),
            go=box.change('cmd/maps-edge/main.go', '// changed\n'),
            dockerfile=box.change('deploy/Dockerfile.app', '# changed\n'),
            compose=box.change('deploy/compose.cloudflare.json', '\n'),
            web=box.change('apps/web/index.html', '<!-- changed -->\n'),
            config=box.change('deploy/publicmaps/martin.national.yaml', '# changed\n'))
        box.git('checkout', '--quiet', '--detach', box.base)
        box.pin('postgis', BUILT='2026-01-01T00:00:00Z')
        commits['refresh'] = box.commit('an old build of an image with system packages')
        box.git('checkout', '--quiet', '--detach', box.base)
        # Uncommitted and ignored files in the working folder: no plan below may see them.
        box.append('deploy/Caddyfile.cloudflare', '# not committed\n')
        box.append('cmd/maps-edge/main.go', 'this is not Go\n')
        box.append('config/local/ignored.json', '{')
        calls = {name: dict(sha=sha) for name, sha in commits.items()}
        calls['caddyfile']['full'] = True  # the one plan of --plan
        calls.update(server=dict(sha=document, FAKE_FAIL='listing'),
                     capabilities=dict(sha=document, FAKE_CAPABILITIES='down'),
                     target=dict(sha=document, MAPS_DEPLOY_TARGET=str(box.folder/'absent.json')))
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            jobs = {name: pool.submit(box.plan, **call) for name, call in calls.items()}
            cls.answers = {name: job.result() for name, job in jobs.items()}

    def goes_on(self, name, *said):
        answer = self.answers[name]
        text = '\n'.join(answer['lines'])
        self.assertIs(answer['nothing'], False, text)
        for words in said:
            self.assertIn(words, text)
        return text

    def test_a_commit_of_documents_only_is_nothing_to_ship_whatever_the_working_folder_holds(self):
        answer = self.answers['documents']
        self.assertEqual((answer['nothing'], answer['unknown']), (True, []), '\n'.join(answer['lines']))
        self.assertEqual(answer['capabilities'], {'search': {'available': True}})
        self.assertIn('nothing to ship', answer['lines'])
        self.assertIn('the registry was not asked', answer['lines'][0])
        self.assertIs(self.recorded['nothing'], True, self.recorded)
        # The copy is gone, and removing it removed only links to the checkout's build.
        self.assertEqual(self.box.copies(), [])
        self.assertTrue((self.box.repo/'.tools/deploy/oracle-staging/web/assets/app.js').is_file())
        self.assertTrue((self.box.repo/'.tools/deploy/oracle-staging/national-services/shipment.json').is_file())

    def test_one_changed_served_file_of_each_kind_goes_on(self):
        for name, said in (('go', 'images to build: app (inputs changed'), ('dockerfile', 'images to build: app'),
                           ('refresh', 'postgis (refresh due'), ('web', 'web app: needs a build'),
                           ('caddyfile', '/opt/maps/runtime/Caddyfile'), ('compose', '/compose.cloudflare.json'),
                           ('config', '/martin.national.yaml')):
            with self.subTest(name=name):
                text = self.goes_on(name, said)
                self.assertEqual(self.answers[name]['unknown'], [], text)
        for name in ('go', 'dockerfile', 'refresh', 'web'):  # known from the commit alone
            self.assertIn('server: not asked', self.answers[name]['lines'], name)

    def test_an_unanswered_question_goes_on_and_names_it(self):
        for name, reason in (('server', 'server: remote_failed'), ('capabilities', 'capabilities: capabilities_unreachable'),
                             ('target', 'server: target_missing')):
            with self.subTest(name=name):
                self.goes_on(name, f'not "nothing": {reason}')
                self.assertEqual(self.answers[name]['unknown'], [reason])

    def test_the_full_plan_lists_the_served_commits_and_predicts_the_restarts(self):
        text = self.goes_on('caddyfile', f'served commits waiting since {self.box.base[:9]}: 1', 'restarts (a prediction): proxy')
        self.assertIn('change deploy/Caddyfile.cloudflare', text)
        self.assertNotIn('change docs/made.md', text)
        self.assertNotIn('pins of a publish run', text)

    def test_no_copy_or_no_answer_is_never_nothing(self):
        with mock.patch.object(ship_plan.preflight, 'ROOT', self.box.repo), mock.patch.object(ship_plan, 'ROOT', self.box.repo), \
                mock.patch.object(ship_plan.tempfile, 'gettempdir', return_value=str(self.box.tmp)), \
                contextlib.redirect_stderr(io.StringIO()):
            for limit, sha, kind in ((ship_plan.LIMIT, '0'*40, 'plan_copy_failed'), (0, self.box.base, 'plan_timeout')):
                with mock.patch.object(ship_plan, 'LIMIT', limit):
                    found = ship_plan.plan(sha)
                self.assertEqual((found['nothing'], found['answered'], found['unknown']), (False, False, [kind]))

            def clone(body):
                def made_copy(repository, commit, destination):
                    (destination/'scripts/deploy').mkdir(parents=True)
                    (destination/'scripts/deploy/ship_plan.py').write_text(body)
                return made_copy
            answer = ("import json, sys\nPath = __import__('pathlib').Path\n"
                      "Path(sys.argv[sys.argv.index('--out')+1]).write_text(json.dumps(%r))\n")
            good = dict(commit=self.box.base, nothing=True, capabilities={}, unknown=[], lines=[])
            for body, kind in (('raise SystemExit(1)', 'plan_child_failed'),
                               ((answer % good) + 'raise SystemExit(3)', 'plan_child_failed'),
                               ('', 'plan_answer_unreadable'), (answer % dict(good, commit='0'*40), 'plan_answer_unreadable'),
                               (answer % dict(good, capabilities=None), 'plan_answer_unreadable'),
                               (answer % dict(good, nothing='yes'), 'plan_answer_unreadable')):
                with self.subTest(body=body[-60:]), mock.patch.object(ship_plan.clean_group, 'clone', clone(body)):
                    found = ship_plan.plan(self.box.base)
                    self.assertEqual((found['nothing'], found['answered'], found['unknown']), (False, False, [kind]))
        self.assertEqual(self.box.copies(), [])

    def test_sigterm_ends_the_child_and_removes_the_copy(self):
        asked = self.box.server/'asked'
        process = subprocess.Popen(self.box.command(self.box.base), env=self.box.environment(FAKE_SLEEP='listing'),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        deadline = time.monotonic() + 60
        while not (asked.exists() and asked.read_text()) and time.monotonic() < deadline:
            time.sleep(0.05)
        child = int(asked.read_text())
        self.assertEqual(len(self.box.copies()), 1)
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(30), -signal.SIGTERM)
        self.assertEqual(self.box.copies(), [])
        with self.assertRaises(ProcessLookupError):
            os.kill(child, 0)


class Answer(unittest.TestCase):
    """The child's verdict, one question at a time: nothing only when all are answered and none says it differs."""
    SHA = 'a'*40

    def answer(self, build=(), current=True, found=(), full=False, failing=None):
        def question(name, value):
            def ask(*args, **kwargs):
                if name == failing:
                    raise stack.CheckFailed('made_up')
                return value
            return ask
        replaced = (
            (ship, 'full_sha', question('head', self.SHA)), (stack, 'load_config', question('config', {})),
            (ship_plan.publish_plan, 'decide', question('images', dict(build=dict(build)))),
            (ship_plan, 'link_shipment', question('shipment', None)), (ship_plan, 'web_current', question('web', current)),
            (remote, 'load_target', question('target', {})), (pins, 'compose_images', question('pins', {})),
            (remote, 'shared_connection', lambda target: contextlib.nullcontext()),
            (ship_plan, 'pending', question('server', dict(found))), (ship, 'capabilities', question('capabilities', {})))
        with contextlib.ExitStack() as patched:
            for module, name, value in replaced:
                patched.enter_context(mock.patch.object(module, name, value))
            return ship_plan.answer(self.SHA, Path('/no-checkout'), full)

    def test_nothing_needs_every_question_answered_with_no_difference(self):
        self.assertIs(self.answer()['nothing'], True)
        for failing, named in (('images', 'images'), ('web', 'web'), ('target', 'server'), ('pins', 'server'),
                               ('server', 'server'), ('capabilities', 'capabilities')):
            with self.subTest(failing=failing):
                found = self.answer(failing=failing)
                self.assertEqual((found['nothing'], found['unknown']), (False, [f'{named}: made_up']))
        for differs in (dict(build=dict(app=dict(reason='x'))), dict(current=False),
                        dict(found=dict(files=['/opt/maps/x']))):
            for full in (False, True):  # --plan asks the server after a build or web difference; still not nothing
                with self.subTest(differs=differs, full=full):
                    self.assertIs(self.answer(full=full, **differs)['nothing'], False)


class Pending(unittest.TestCase):
    """Each question of `pending`, on a clean server and on one that differs in that one thing. The restart states come
    from the real service_inputs.py over the sandbox server, the secrets answer from the real scripts it sends."""

    @classmethod
    def setUpClass(cls):
        box = sandboxes.Sandbox()
        cls.addClassCleanup(box.close)
        done, _ = box.rollout()
        assert done.returncode == 0, done.stderr
        cls.state = box.service_inputs('state').strip()
        vault = cls.vault = ingress.Vault()
        vault.setUp()
        cls.addClassCleanup(vault.tearDown)
        coverage = stack.area_coverage()
        vault.env.update(MAPS_AREAS_COVERAGE_RELEASE=coverage['release_id'], MAPS_AREAS_COVERAGE_KIND=coverage['source_kind'])
        assert vault.run_fetch().returncode == 0
        config = cls.config = stack.load_config()
        subprocess.run([str(ROOT/'scripts/deploy/internal_ca.sh'), str(vault.private), str(config['certificate_days']),
                        str(config['certificate_renew_days']), str(config['certificate_ca_days'])], env=vault.env,
                       check=True, capture_output=True)
        cls.images = pins.compose_images()
        cls.files = {f'{stack.SERVER_RUNTIME}/Caddyfile': (b'caddy', 0, 0o644)}

    def server(self):
        """(operation, stage) -> the answer of a server that a deploy would not change."""
        running = []
        for service, variable in stack.service_variables().items():
            named, digest = self.images[variable].split('@')
            running.append(f'{service} linux/arm64 {json.dumps([named.rsplit(":", 1)[0] + "@" + digest])}')
        names = sorted(stack.expected_services())
        return {
            ('stack_configure', 'listing'): ''.join(
                f'{p} {o} {m:o} {d}\n' for p, (o, m, d) in stack.expected_listing(self.files).items()),
            ('stack_images', 'inspect'): '\n'.join(running),
            ('stack_status', 'inspect'): '\n'.join(
                f'{n} exited none 0 0' if n == 'secrets-init' else f'{n} running healthy 0 0' for n in names),
            ('stack_deploy', 'service_inputs'): f'{self.state}\n{stack.tools_image()}',
            ('stack_deploy', 'mounted_files'): json.dumps({n: [] for n in names}),
            ('ship_plan', 'boot_unit'): f'enabled\nactive\nretired-unit-absent\n{stack.sha256_text(stack.BOOT_UNIT)}\n',
            ('stack_secrets', 'secrets_check'): None,  # the sent script is run
            ('stack_secrets', 'certificates'): 'secrets_ok\n',
            ('stack_backup', 'check'): 'timer=inactive\nenabled=not-found\n',
            ('stack_logs', 'check'): 'timer=active\nenabled=enabled\noldest_days=2 late=0 containers=13\n',
            ('ship_plan', 'log_files'): ''.join(f'{stack.sha256_text(text)}  {path}\n' for path, text in stack.log_files(self.config).items()),
        }

    def ask(self, answers, password=None, settings=None):
        self.asked, self.output = [], ''

        def run(target, script, operation, stage, **kwargs):
            self.asked.append((operation, stage))
            answer = answers.get((operation, stage))
            if isinstance(answer, Exception):
                raise answer
            if (operation, stage) == ('stack_secrets', 'secrets_check'):
                env = dict(self.vault.env, **({'PASSWORD_VALUE': password} if password else {}))
                done = subprocess.run(['bash', '-c', script.replace(f'{stack.SERVER_RUNTIME}/private',
                                                                    str(self.vault.private))], env=env,
                                      capture_output=True, text=True)
                self.output += done.stdout + done.stderr
                return done.stdout
            return answer
        target = dict(maps_vault_ocid='v', maps_compartment_ocid='c', maps_key_ocid='k', maps_backup_bucket='b',
                      maps_backup_namespace='n')
        with mock.patch.object(remote, 'run', run), \
                mock.patch.object(remote, 'shared_connection', lambda target: contextlib.nullcontext()), \
                mock.patch.object(stack, 'managed', return_value=self.files), \
                mock.patch.object(stack, 'backup_settings', return_value=settings or dict(stack.backup_settings(), enabled=False)), \
                contextlib.redirect_stderr(io.StringIO()):
            return ship_plan.pending(self.config, target, self.images)

    def test_a_clean_server_has_nothing_pending(self):
        self.assertEqual(self.ask(self.server()), {})
        self.assertEqual(set(self.asked), set(self.server()))

    def test_each_difference_is_named_under_its_own_reason_alone(self):
        def edit(key, old, new):
            answers = self.server()
            self.assertIn(old, answers[key])
            answers[key] = answers[key].replace(old, new, 1)
            return answers
        proxy = self.images[stack.service_variables()['proxy']].split('@')[1]
        cases = (
            ('files', edit(('stack_configure', 'listing'), ' 644 ', ' 600 '), [f'{stack.SERVER_RUNTIME}/Caddyfile']),
            ('images', edit(('stack_images', 'inspect'), proxy, 'sha256:' + '0'*64), ['image:proxy']),
            ('services', edit(('stack_status', 'inspect'), 'proxy running healthy', 'proxy running unhealthy'),
             ['service:proxy']),
            ('inputs', edit(('stack_deploy', 'service_inputs'), stack.tools_image(), 'none'), ['migrations_applied']),
            ('mounts', edit(('stack_deploy', 'mounted_files'), '"proxy": []', '"proxy": ["/opt/maps/x"]'), ['mounts:proxy']),
            ('boot', edit(('ship_plan', 'boot_unit'), 'active', 'failed'), ['boot_unit']),
            # 25 Dec 2026: a ship whose only change was this file said "nothing to ship" and left the old one in place.
            ('boot', edit(('ship_plan', 'boot_unit'), stack.sha256_text(stack.BOOT_UNIT), '0'*64), ['boot_unit_current']),
            ('backups', edit(('stack_backup', 'check'), 'timer=inactive', 'timer=active'), ['backup_schedule_off']),
            ('logs', edit(('stack_logs', 'check'), 'late=0', 'late=1'), ['log_age']),
            ('logs', edit(('ship_plan', 'log_files'), 'log_age.py', 'log_age.old'), ['/opt/maps/logs/log_age.py']))
        for reason, answers, names in cases:
            with self.subTest(reason=reason):
                self.assertEqual(self.ask(answers), {reason: names})

    def test_a_secret_that_would_change_is_named_and_its_value_never_shown(self):
        found = self.ask(self.server(), password='f'*64)
        self.assertEqual(list(found), ['secrets'])
        self.assertIn('differs:database_password', found['secrets'])
        for value in ('f'*64, ingress.HEX):
            self.assertNotIn(value, json.dumps(found) + self.output)

    def test_a_certificate_that_a_deploy_would_renew_is_pending(self):
        with mock.patch.dict(self.config, certificate_renew_days=self.config['certificate_days'] + 1):
            self.assertEqual(self.ask(self.server()), {'secrets': ['due']})

    def test_backup_files_that_a_deploy_would_write_are_pending(self):
        answers = self.server()
        answers[('stack_backup', 'check')] = 'timer=active\nenabled=enabled\nage=1\n'
        answers[('ship_plan', 'backup_files')] = ''
        found = self.ask(answers, settings=dict(stack.backup_settings(), enabled=True))
        self.assertEqual(sorted(Path(p).name for p in found['backups']),
                         ['backup.sh', 'maps-backup.service', 'maps-backup.timer'])

    def test_a_question_without_an_answer_raises(self):
        for question in self.server():
            with self.subTest(question=question), self.assertRaises(remote.RemoteError):
                self.ask(self.server() | {question: remote.RemoteError('timeout')})
        for stage, answer in (('secrets_check', 'failed: vault_check_rc_1\n'), ('certificates', '')):
            with self.subTest(stage=stage), self.assertRaises(stack.CheckFailed):
                def run(target, script, operation, asked, **kwargs):
                    return answer if asked == stage else 'secrets_ok\n'
                with mock.patch.object(remote, 'run', run):
                    ship_plan.secrets_due(self.config, dict(maps_vault_ocid='v', maps_compartment_ocid='c',
                                                            maps_key_ocid='k'))


class Restarts(unittest.TestCase):
    """The prediction of --plan. The real rule's table says who restarts for each mounted source."""

    def setUp(self):
        self.config = stack.load_config()
        self.env = dict(line.split('=', 1) for line in
                        stack.environment(None, self.config, sandboxes.IMAGES).splitlines())
        self.services = ship_plan.resolved(ship_plan.compose_documents(), self.env)

    def test_each_mounted_source_is_predicted_as_the_real_rule_restarts_it(self):
        for source, (relative, expected) in [*rule.SOURCES.items(), ('data/national.sha256', rule.NATIONAL_LIST)]:
            with self.subTest(source=source):
                path = f'{stack.SERVER_ROOT}/{relative}'
                found = ship_plan.followed(self.services, ship_plan.readers(self.services, {path}))
                self.assertEqual(found, expected)

    def predict(self, found, build=(), held=None):
        def run(target, script, operation, stage, **kwargs):
            return held[script.split()[-1].rsplit('/', 1)[-1]]
        with mock.patch.object(remote, 'run', run):
            return set(ship_plan.predicted_restarts(self.config, {}, sandboxes.IMAGES, found, dict.fromkeys(build)))

    def test_what_the_server_says_and_what_is_to_be_built(self):
        front = rule.FRONT
        self.assertEqual(self.predict({}), set())
        self.assertEqual(self.predict({'inputs': ['inputs:valhalla', 'migrations_applied']}), rule.VALHALLA)
        self.assertEqual(self.predict({'mounts': ['mounts:assets']}), {'assets'} | front)
        self.assertEqual(self.predict({'services': ['service:spatial', 'engine_replicas']}), {'spatial'} | front)
        self.assertEqual(self.predict({'images': ['image:proxy']}), {'proxy'})
        self.assertEqual(self.predict({}, build=['app']), {'edge', 'spatial', 'routing'} | front)
        self.assertEqual(self.predict({'secrets': ['differs:relay-aes-key']}), rule.INIT | {'edge'} | front)
        self.assertEqual(self.predict({'secrets': ['differs:secrets.env']}), rule.INIT | rule.MARTIN)
        self.assertLessEqual(rule.INIT | rule.DATABASE, self.predict({'secrets': ['due']}))

    def test_a_definition_or_a_variable_it_uses_that_differs_from_the_server(self):
        held = {name: (ROOT/'deploy'/name).read_text() for name in ('compose.production.json', 'compose.cloudflare.json')}
        held['compose.env'] = stack.environment(None, self.config, sandboxes.IMAGES)
        files = {'files': [f'{stack.SERVER_RUNTIME}/compose.env']}
        self.assertEqual(self.predict(files, held=held), set())
        changed = json.loads(held['compose.production.json'])
        changed['services']['assets']['mem_limit'] = '1m'
        self.assertEqual(self.predict(files, held=dict(held, **{'compose.production.json': json.dumps(changed)})),
                         {'assets'} | rule.FRONT)
        env = held['compose.env'].replace(f"MAPS_PUBLIC_ORIGIN={self.env['MAPS_PUBLIC_ORIGIN']}", 'MAPS_PUBLIC_ORIGIN=x')
        self.assertEqual(self.predict(files, held=dict(held, **{'compose.env': env})), rule.FRONT)


if __name__ == '__main__':
    unittest.main()
