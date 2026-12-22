"""scripts/testing/clean_group.py over a tiny repository and workflow made here: no network, npm or Go."""
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT/'scripts/testing/clean_group.py'
PIN = 'apps/web/labouffe-ui.pin.json'


def git(folder, *args):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false', *args],
                   cwd=folder, capture_output=True, check=True)


def repository(folder, files):
    folder.mkdir()
    git(folder, 'init', '--quiet')
    for name, text in files.items():
        (folder/name).parent.mkdir(parents=True, exist_ok=True)
        (folder/name).write_text(text)
    git(folder, 'add', '.')
    git(folder, 'commit', '--quiet', '-m', 'made')
    return folder


def workflow(*steps, **job):
    # JSON is YAML, so ruby reads it as it reads the real file.
    return json.dumps(dict(jobs=dict(one=dict(steps=list(steps), **job), verify=dict(needs=['one'], steps=[]))))


class CleanGroup(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()
        (self.tmp/'work').mkdir()
        self.out = self.tmp/'out'
        self.env = dict(os.environ, TMPDIR=str(self.tmp/'work'), PYTHONDONTWRITEBYTECODE='1')

    def repo(self, text, **files):
        return repository(self.tmp/'repo', {'.github/workflows/foundation.yml': text, **files})

    def command(self, *argv):
        return [sys.executable, str(TOOL), *argv, '--repo', str(self.tmp/'repo'), '--out', str(self.out)]

    def run_tool(self, *argv, job='one'):
        return subprocess.run(self.command(job, *argv), env=self.env, capture_output=True, text=True, timeout=60)

    def result(self, label='one'):
        return json.loads((self.out/label/'job.json').read_text())

    def nothing_left(self):
        self.assertEqual(list((self.tmp/'work').iterdir()), [])

    def refused(self, done, text):
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn(text, done.stderr)
        self.nothing_left()

    def test_the_steps_run_in_order_in_a_clean_copy_with_the_callers_python_and_openssl_only(self):
        self.repo(workflow(
            {'run': 'test -f tracked && test ! -e untracked && echo "$GOCACHE"', 'env': {'X': 'y'}},
            {'run': 'readlink "$(command -v openssl)"; readlink "$(command -v python3)"; command -v node || echo no-node'},
            env={'GOCACHE': '${{ github.workspace }}/.tools/go-cache'}), tracked='')
        (self.tmp/'repo/untracked').write_text('')
        done = self.run_tool()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue((self.out/'one/step0.log').read_text().strip().endswith('/tree/.tools/go-cache'))
        openssl, python, node = (self.out/'one/step1.log').read_text().split()
        self.assertEqual(openssl, str(Path(shutil.which('openssl')).resolve()))
        self.assertEqual(python, str(Path(shutil.which('python3')).resolve()))
        if not Path('/usr/bin/node').exists():
            self.assertEqual(node, 'no-node')
        self.assertEqual((self.result()['passed'], [s['exit_code'] for s in self.result()['steps']]), (True, [0, 0]))
        self.nothing_left()

    def test_a_failed_step_stops_the_job_and_the_copy_is_removed(self):
        self.repo(workflow({'run': 'mkdir -p locked/in && touch locked/in/x && chmod 500 locked/in locked; exit 3'},
                           {'run': 'echo never'}))
        done = self.run_tool()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual((self.result()['passed'], [s['exit_code'] for s in self.result()['steps']]), (False, [3]))
        self.nothing_left()  # also the read-only folders, as Go's module cache has them (CP-096)

    def test_tracked_files_that_differ_from_head_are_refused(self):
        self.repo(workflow({'run': 'true'}), tracked='one')
        (self.tmp/'repo/tracked').write_text('two')
        self.refused(self.run_tool(), 'tracked files differ from HEAD')
        self.assertFalse(self.out.exists())

    def test_a_job_that_cannot_run_alone_or_is_not_there_is_refused(self):
        self.repo(workflow({'run': 'true'}))
        self.refused(self.run_tool(job='verify'), 'cannot run alone')
        self.refused(self.run_tool(job='two'), 'no job two')
        self.refused(self.run_tool('--shard', '1'), 'has no shards')

    def test_a_step_left_out_by_name_is_recorded_and_another_name_is_refused(self):
        self.repo(workflow({'name': 'Slow one', 'run': 'exit 1'}, {'run': 'true'}))
        self.refused(self.run_tool('--skip-step', 'Slow'), 'names no run step')
        done = self.run_tool('--skip-step', 'Slow one')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.result()['skipped_steps'], ['Slow one'])
        self.assertEqual(self.result()['steps'][0]['note'], 'left out by --skip-step')

    def test_a_shard_is_filled_into_the_step(self):
        self.repo(workflow({'run': 'echo "$GROUP"', 'env': {'GROUP': 'n-${{ matrix.shard }}'}},
                           strategy={'matrix': {'shard': [1, 2]}}))
        self.refused(self.run_tool(), '--shard must be one of 1, 2')
        done = self.run_tool('--shard', '2')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.out/'one-2/step0.log').read_text(), 'n-2\n')

    def test_the_skipped_tests_of_each_suite_are_reported_from_cis_outcome_files(self):
        outcomes = json.dumps({'tests': {'t.C.test_ran': {'outcome': 'ok', 'seconds': 1},
                                         't.C.test_left': {'outcome': 'skipped', 'seconds': 0}}, 'fixtures': {}})
        times = 'import json,os;print(json.dumps(dict(file=os.getcwd()+"/tests/map/a.test.mjs",line=2,seconds=0,skipped=True)))'
        self.repo(workflow({'run': 'd=evidence/P03/ci-runs/r; mkdir -p $d\n'
                                   f"echo '{outcomes}' > $d/deploy-outcomes.json\n"
                                   f"python3 -c '{times}' > $d/map-contracts-times.jsonl"}),
                  **{'tests/map/a.test.mjs': ''})
        done = self.run_tool()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.result()['skipped_tests'],
                         {'deploy': ['t.C.test_left'], 'map-contracts': [['tests/map/a.test.mjs', 2]]})
        self.assertTrue((self.out/'one/r/deploy-outcomes.json').is_file())

    def test_the_sign_in_package_comes_from_ui_at_the_pinned_commit(self):
        ui = repository(self.tmp/'ui', {'package.json': 'pinned'})
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ui, capture_output=True, text=True).stdout.strip()
        (ui/'package.json').write_text('newer')
        git(ui, 'commit', '--quiet', '-am', 'newer')
        steps = ({'id': 'pin', 'run': "python3 -c \"import json;print('commit='+json.load(open('%s'))['commit'])\""
                  ' >> "$GITHUB_OUTPUT"' % PIN},
                 {'uses': 'actions/checkout@x', 'with': {'repository': 'o/ui', 'ref': '${{ steps.pin.outputs.commit }}',
                                                         'path': '.tools/ui'}},
                 {'run': 'cat .tools/ui/package.json'})
        self.repo(workflow(*steps), **{PIN: json.dumps(dict(commit=commit))})
        self.refused(self.run_tool(), 'give its local checkout with --ui')
        done = self.run_tool('--ui', str(ui))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.out/'one/step2.log').read_text(), 'pinned')

    def test_go_and_its_read_only_module_cache_come_from_tools(self):
        arch = {'x86_64': 'amd64', 'aarch64': 'arm64'}.get(platform.machine(), platform.machine())
        tools = self.tmp/'tools'
        go = tools/f'go/go9.9-{platform.system().lower()}-{arch}/go/bin/go'
        self.repo(workflow({'uses': 'actions/setup-go@x', 'with': {'go-version': '9.9'}},
                           {'uses': 'actions/cache@x'}, {'run': 'go; cat .tools/go-path/pkg/mod/m/file'}))
        self.refused(self.run_tool('--tools', str(tools)), 'no Go 9.9')
        for path, text in ((go, '#!/bin/sh\necho fake-go\n'), (tools/'go-cache/entry', ''),
                           (tools/'go-path/pkg/mod/m/file', 'module\n')):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        go.chmod(0o755)
        module = tools/'go-path/pkg/mod/m'
        module.chmod(0o500)
        self.addCleanup(module.chmod, 0o700)
        done = self.run_tool('--tools', str(tools))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.out/'one/step2.log').read_text(), 'fake-go\nmodule\n')
        self.nothing_left()
        self.assertTrue((module/'file').is_file())

    def test_an_unknown_action_is_refused_before_any_step_runs(self):
        self.repo(workflow({'run': 'echo never'}, {'uses': 'someone/else@x'}))
        self.refused(self.run_tool(), 'does not know the action someone/else')
        self.assertFalse((self.out/'one').exists())

    def test_ctrl_c_and_sigterm_end_the_step_and_remove_the_copy(self):
        ready, alive = self.tmp/'ready', self.tmp/'alive'
        self.repo(workflow({'run': f"(sleep 3; touch '{alive}') & touch '{ready}'; wait"}))
        for signum in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=signum.name):
                shutil.rmtree(self.out, ignore_errors=True)
                ready.unlink(missing_ok=True)
                process = subprocess.Popen(self.command('one'), env=self.env, stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL)
                self.addCleanup(process.kill)
                deadline = time.monotonic() + 30
                while not ready.exists() and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertTrue(ready.exists())
                process.send_signal(signum)
                self.assertNotEqual(process.wait(timeout=30), 0)
                self.assertFalse(self.result()['passed'])
                self.nothing_left()
        time.sleep(3.5)
        self.assertFalse(alive.exists(), 'a process the step started outlived the run')


if __name__ == '__main__':
    unittest.main()
