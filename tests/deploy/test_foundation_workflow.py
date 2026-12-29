"""foundation-checks runs one job per group of scripts/dev/ci.py, and `verify` passes only when every one succeeded.
ship.py and publish-images judge the run's conclusion, so a group that did not run must never leave it green. A missing
tool or package makes some tests skip instead of fail, so what each job installs is listed here (FasterPipeline P2.5)."""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/dev'), str(ROOT/'scripts/deploy')]
import ci  # noqa: E402
import pipeline_report  # noqa: E402

TOKEN = '${{ secrets.CHECKOUT_TOKEN }}'
SHARD = '${{ matrix.shard }}'
UI = ('.tools/labouffe-ui-source/package-lock.json',)
WEB, API, E2E = 'apps/web/package-lock.json', 'tools/api-types/package-lock.json', 'tests/e2e/package-lock.json'
BUILD_UI = 'python3 scripts/dev/labouffe_ui.py build --source .tools/labouffe-ui-source'
NPM = 'npm install --global npm@11.13.0 --ignore-scripts'
API_CI = 'npm --prefix tools/api-types ci --ignore-scripts'
WEB_CI = 'npm --prefix apps/web ci --ignore-scripts'
E2E_CI = 'npm --prefix tests/e2e ci --ignore-scripts'
TYPECHECK = 'npm --prefix tests/e2e run typecheck'
RELAY = 'export PATH="$(pg_config --bindir):$PATH"\npython3 scripts/testing/relay_admission_native.py\n'
# Per job: does it set up Go and Node's npm cache (and from which lockfiles), and every command before ci.py, in order.
JOBS = {
    'quick': dict(go=True, locks=(WEB, E2E, *UI), commands=(NPM, 'go mod download', BUILD_UI, WEB_CI, E2E_CI)),
    'go': dict(go=True, locks=(WEB, *UI), commands=(NPM, BUILD_UI, WEB_CI, RELAY)),
    'web': dict(go=False, locks=(WEB, API, E2E, *UI), commands=(NPM, API_CI, BUILD_UI, WEB_CI, E2E_CI, TYPECHECK)),
    'performance': dict(go=False, locks=(), commands=()),
    'performance-node': dict(go=False, locks=(), commands=()),
}


def load():
    out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))',
                          str(ROOT/'.github/workflows/foundation.yml')], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def action(step):
    return step.get('uses', '').split('@')[0]


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = load()
        cls.jobs = cls.workflow['jobs']

    def groups_run(self, name):
        """The ci.py groups one job runs, its matrix expanded."""
        job = self.jobs[name]
        found = []
        for step in job['steps']:
            run = step.get('run', '')
            if 'scripts/dev/ci.py' not in run:
                continue
            given = run.removeprefix('python3 scripts/dev/ci.py --group ')
            if given == '"$GROUP"':
                found += [step['env']['GROUP'].replace(SHARD, str(n)) for n in job['strategy']['matrix']['shard']]
            else:
                found.append(given)
        return found

    def test_every_group_has_one_job_and_there_is_no_other(self):
        self.assertEqual(set(self.jobs), set(JOBS) | {'verify'})
        run = [group for name in JOBS for group in self.groups_run(name)]
        self.assertEqual(sorted(run), sorted(ci.GROUPS))
        for name in JOBS:
            if name != 'performance-node':
                self.assertEqual(self.groups_run(name), [name])
        self.assertEqual(self.groups_run('verify'), [])

    def test_the_shards_are_a_matrix_that_reports_every_failure(self):
        job = self.jobs['performance-node']
        self.assertEqual(job['strategy'], {'fail-fast': False, 'matrix': {'shard': [1, 2, 3, 4]}})
        self.assertEqual(job['name'], 'performance-node-' + SHARD)  # the report and GitHub show the group's name
        self.assertEqual([name for name, body in self.jobs.items() if 'strategy' in body], ['performance-node'])

    def test_no_job_waits_for_or_is_skipped_by_another(self):
        for name in JOBS:
            with self.subTest(name):
                self.assertEqual({'needs', 'if', 'continue-on-error'} & set(self.jobs[name]), set())
                for step in self.jobs[name]['steps']:
                    self.assertEqual({'if', 'continue-on-error'} & set(step), set())

    def test_each_job_installs_what_its_group_uses_and_runs_its_checks_once(self):
        for name, expected in JOBS.items():
            with self.subTest(name):
                steps = self.jobs[name]['steps']
                commands = [s['run'] for s in steps if 'run' in s and s.get('id') != 'labouffe-ui']
                self.assertEqual(tuple(commands[:-1]), expected['commands'])
                self.assertIn('scripts/dev/ci.py --group ', commands[-1])
                self.assertEqual(steps[-1]['run'], commands[-1])
                setup_go = [s for s in steps if action(s) == 'actions/setup-go']
                self.assertEqual([s['with'] for s in setup_go],
                                 [{'go-version': '1.27.5', 'cache': False}] if expected['go'] else [])
                node = [s['with'] for s in steps if action(s) == 'actions/setup-node']
                locks = ''.join(f'{lock}\n' for lock in expected['locks'])
                self.assertEqual(node, [{'node-version': '24.16.0', **(
                    {'cache': 'npm', 'cache-dependency-path': locks} if locks else {})}])

    def test_the_sign_in_package_is_fetched_before_it_is_built(self):
        for name, expected in JOBS.items():
            with self.subTest(name):
                steps = self.jobs[name]['steps']
                fetched = [i for i, s in enumerate(steps) if s.get('with', {}).get('repository')]
                if BUILD_UI not in expected['commands']:
                    self.assertEqual(fetched, [])
                    continue
                self.assertEqual(len(fetched), 1)
                checkout = steps[fetched[0]]['with']
                self.assertEqual(checkout, {'repository': 'parthu-reddy/FoodDeliveryAppUI', 'token': TOKEN,
                                            'ref': '${{ steps.labouffe-ui.outputs.commit }}',
                                            'path': '.tools/labouffe-ui-source', 'persist-credentials': False})
                pin = steps[fetched[0] - 1]
                self.assertEqual(pin['id'], 'labouffe-ui')
                self.assertIn("apps/web/labouffe-ui.pin.json'))['commit'])\" >> \"$GITHUB_OUTPUT\"", pin['run'])
                # setup-node hashes the package's lockfile, so the checkout comes before it.
                self.assertLess(fetched[0], next(i for i, s in enumerate(steps) if action(s) == 'actions/setup-node'))

    def test_only_the_go_job_touches_the_go_build_cache(self):
        caches = {name: [s for s in job['steps'] if action(s).startswith('actions/cache')]
                  for name, job in self.jobs.items()}
        self.assertEqual([name for name, found in caches.items() if found], ['go'])
        key = "go-1.27.5-${{ runner.os }}-${{ hashFiles('go.sum', 'tools/go-scanners/go.sum') }}-"
        self.assertEqual([(action(s), s['with']) for s in caches['go']], [('actions/cache', {
            'path': '.tools/go-cache\n.tools/go-path/pkg/mod\n', 'key': key + '${{ github.sha }}',
            'restore-keys': key + '\ngo-1.27.5-${{ runner.os }}-\n'})])

    def test_go_commands_and_ci_share_the_paths_and_the_local_toolchain(self):
        paths = {'GOCACHE': '${{ github.workspace }}/.tools/go-cache', 'GOPATH': '${{ github.workspace }}/.tools/go-path'}
        for name, expected in JOBS.items():
            with self.subTest(name):
                self.assertEqual(self.jobs[name].get('env'), paths if expected['go'] else None)
                for step in self.jobs[name]['steps']:
                    if 'scripts/dev/ci.py' in step.get('run', '') or step.get('run') == RELAY:
                        self.assertEqual((step['env']['GOTOOLCHAIN'], step['env']['GOTELEMETRY']), ('local', 'off'))

    def test_verify_needs_every_group_job_and_always_runs(self):
        verify = self.jobs['verify']
        self.assertEqual(sorted(verify['needs']), sorted(JOBS))
        self.assertEqual(verify['if'], '${{ always() }}')
        self.assertNotIn('continue-on-error', verify)
        self.assertEqual([action(s) for s in verify['steps'] if 'uses' in s], ['actions/checkout'])

    def verdict(self, needs):
        """Run verify's own step, with `needs` standing for the context GitHub would put in NEEDS."""
        steps = [s for s in self.jobs['verify']['steps'] if 'run' in s]
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]['env'], {'NEEDS': '${{ toJSON(needs) }}'})
        self.assertEqual({'if', 'continue-on-error'} & set(steps[0]), set())
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        env.pop('NEEDS', None)
        if needs is not None:
            env['NEEDS'] = needs if isinstance(needs, str) else json.dumps(needs, indent=2)
        return subprocess.run(['bash', '-e', '-c', steps[0]['run']], cwd=ROOT, env=env, capture_output=True,
                              text=True).returncode

    def results(self, **changed):
        return {job: dict(result=changed.get(job, 'success'), outputs={}) for job in self.jobs['verify']['needs']}

    def test_verify_passes_only_when_every_group_succeeded(self):
        self.assertEqual(self.verdict(self.results()), 0)
        for job in JOBS:
            for result in ('failure', 'cancelled', 'skipped', ''):
                with self.subTest(job=job, result=result):
                    self.assertEqual(self.verdict(self.results(**{job: result})), 1)
            with self.subTest(job=job, result='missing'):
                needs = self.results()
                del needs[job]
                self.assertEqual(self.verdict(needs), 1)

    def test_verify_refuses_what_it_cannot_read(self):
        for needs in (None, '', 'null', '[]', '{}', {**self.results(), 'go': 'success'},
                      {**self.results(), 'another': dict(result='success')}):
            with self.subTest(needs=needs):
                self.assertEqual(self.verdict(needs), 1)

    def test_it_starts_only_by_hand_or_by_a_call(self):
        # Ruby reads the key `on` as true.
        self.assertEqual(self.workflow['true'], {
            'workflow_dispatch': None,
            'workflow_call': {'secrets': {'CHECKOUT_TOKEN': {'required': True}}}})

    def test_no_token_is_printed_persisted_or_widened(self):
        self.assertEqual(self.workflow['permissions'], {'contents': 'read'})
        text = (ROOT/'.github/workflows/foundation.yml').read_text()
        self.assertEqual(len(re.findall(r'secrets\.', text)), sum(BUILD_UI in j['commands'] for j in JOBS.values()))
        self.assertNotIn('github.token', text)
        for name, job in self.jobs.items():
            with self.subTest(name):
                self.assertNotIn('permissions', job)
                self.assertIsInstance(job['timeout-minutes'], int)
                self.assertLessEqual(job['timeout-minutes'], 20)
                for step in job['steps']:
                    self.assertNotIn('${{', step.get('run', ''))
                    self.assertNotIn(TOKEN, step.get('env', {}).values())
                    if 'uses' in step:
                        self.assertRegex(step['uses'], r'^[\w/-]+@[0-9a-f]{40}$')
                    if action(step) == 'actions/checkout':
                        self.assertIs(step['with']['persist-credentials'], False)

    def test_the_report_finds_each_jobs_checks(self):
        """pipeline_report reads stages from the ci.py step and counts setup up to the first check, both by name."""
        def shown(step):
            return step.get('name') or 'Run ' + step['run'].split('\n')[0]

        for name in JOBS:
            with self.subTest(name):
                steps = self.jobs[name]['steps']
                checks = [shown(s) for s in steps if s.get('run') in (RELAY, TYPECHECK)]
                self.assertTrue(set(checks) <= set(pipeline_report.CHECK_STEPS), checks)
                self.assertTrue(pipeline_report.is_ci_step(shown(steps[-1])), shown(steps[-1]))
        names = [shown(s) for job in self.jobs.values() for s in job['steps'] if 'run' in s]
        self.assertTrue(set(pipeline_report.CHECK_STEPS) <= set(names))


if __name__ == '__main__':
    unittest.main()
