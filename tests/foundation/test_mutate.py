import contextlib
import importlib.util
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

MUTATE = Path(__file__).resolve().parents[2] / 'scripts/testing/mutate.py'
spec = importlib.util.spec_from_file_location('mutate', MUTATE)
mutate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mutate)

CHECK = "import sys; v=open('guarded.py').read(); print('FAIL: test_guard' if 'GOOD' not in v else 'ok'); sys.exit('GOOD' not in v)"
OTHER = "import sys; v=open('guarded.py').read(); print('FAIL: test_other'); sys.exit('GOOD' not in v)"
# Once mutated, writes its pid to argv[1] and waits.
WAIT = ("import os,sys,time; v=open('guarded.py').read()\n"
        "if 'BAD' in v: open(sys.argv[1]+'.part','w').write(str(os.getpid())); os.rename(sys.argv[1]+'.part', sys.argv[1]); time.sleep(60)")
GUARDS = '''import unittest
from guarded import x


class Guards(unittest.TestCase):
    def test_guard(self):
        self.assertEqual(x, 'GOOD', 'the guard message')

    def test_other(self):
        self.assertEqual(x[0], 'G')
'''
ORDERED = '''import unittest
from guarded import x

SEEN = []


class Ordered(unittest.TestCase):
    def test_a(self):
        SEEN.append(x)

    def test_b(self):
        self.assertTrue(SEEN)
'''
# Under the mutant, importing this prints a text a kill could be looked for in, whatever -k selects.
NOISY = '''import unittest
from guarded import x

if x != 'GOOD':
    print('the guard message', flush=True)


class Noisy(unittest.TestCase):
    def test_nothing(self):
        pass
'''


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), '-c', 'user.name=t', '-c', 'user.email=t@t.invalid', '-c', 'commit.gpgsign=false',
                           '-c', 'core.hooksPath=/dev/null', *args], check=True, capture_output=True, text=True).stdout


class Repository(unittest.TestCase):
    """A small repository that stands for the checkout, with its own temporary folder for the copies."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.root, self.outside, self.temporary = self.tmp / 'repo', self.tmp / 'outside', self.tmp / 'temporary'
        for folder in (self.root, self.outside, self.temporary):
            folder.mkdir()
        self.write('guarded.py', "x = 'GOOD'\n")
        self.write('.gitignore', 'ignored/\nnode_modules/\n.tools/\n')
        self.write('scripts/testing/mutate.py', MUTATE.read_text())
        self.write('scripts/lib/files.py', (MUTATE.parents[1] / 'lib/files.py').read_text())
        git(self.root, 'init', '--quiet')
        self.commit()
        for patch in (unittest.mock.patch.object(mutate, 'ROOT', self.root),
                      unittest.mock.patch.object(tempfile, 'tempdir', str(self.temporary))):
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, name, text, root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def commit(self):
        git(self.root, 'add', '--all')
        git(self.root, 'commit', '--quiet', '-m', 'state')

    def state(self):
        """Every byte of the checkout, its index, and the worktrees git knows."""
        files = {str(p.relative_to(self.root)): os.readlink(p) if p.is_symlink() else p.read_bytes()
                 for p in sorted(self.root.rglob('*'))
                 if (p.is_symlink() or p.is_file()) and p.relative_to(self.root).parts[0] != '.git'}
        return files, (self.root / '.git/index').read_bytes(), git(self.root, 'worktree', 'list')

    def copies(self):
        return sorted(self.temporary.glob('maps-mutate-*/*'))

    def entry(self, name='planted', old="'GOOD'", new="'BAD'", code=CHECK, expect='test_guard', args=(), **more):
        return {'name': name, 'file': 'guarded.py', 'old': old, 'new': new, 'expect': expect,
                'command': [sys.executable, '-c', code, *args], **more}

    def suite(self, name='planted', expect='test_guard', module='guards', **more):
        return self.entry(name=name, expect=expect, **more) | {'command': [sys.executable, '-m', 'unittest', module]}

    def spec(self, entries, name='spec.json'):
        return self.write(name, json.dumps(entries), self.outside)

    def run_spec(self, entries, *names, out='out'):
        """(exit code, {name: result})"""
        with contextlib.redirect_stdout(io.StringIO()):
            code = mutate.main([str(self.spec(entries)), *names, '--out', str(self.outside / out)])
        report = self.outside / out / 'mutations.json'
        return code, {r['mutation']: r for r in json.loads(report.read_text())['results']} if report.is_file() else {}

    def outcomes(self, results):
        return {name: (r['outcome'], r['decided_by']) for name, r in results.items()}


class Verdicts(Repository):
    def test_outcomes_report_and_exit_leave_the_checkout_as_it_was(self):
        entries = [self.entry('killed'), self.entry('elsewhere', code=OTHER), self.entry('survived', old='x =', new='y =')]
        before = self.state()
        self.assertEqual(self.run_spec(entries, 'killed', out='a')[0], 0)
        code, results = self.run_spec(entries, out='b')
        self.assertEqual(code, 1)
        self.assertEqual({n: r['outcome'] for n, r in results.items()},
                         {'killed': 'killed', 'elsewhere': 'killed_elsewhere', 'survived': 'survived'})
        self.assertEqual(list(results), ['killed', 'elsewhere', 'survived'])
        self.assertEqual(self.state(), before)
        self.assertEqual(self.copies(), [])
        report = json.loads((self.outside / 'b/mutations.json').read_text())
        self.assertEqual([b['exit_code'] for b in report['baseline']], [0, 0])
        self.assertEqual(results['killed']['restored_sha256'], mutate.sha(b"x = 'GOOD'\n"))
        self.assertIn('FAIL: test_guard', (self.outside / 'b/killed.log').read_text())

    def test_the_title_of_a_test_that_passed_is_no_kill(self):
        says = "import guarded, sys\nprint(sys.argv[1]); print(sys.argv[2])\nsys.exit(guarded.x != 'GOOD')"
        for passed, failed in (('\u2714 test_guard (1.2ms)', '\u2716 other (1.2ms)'), ('--- PASS: test_guard (0.00s)', '--- FAIL: other'),
                               ('test_guard (guards.C.test_guard) ... ok', 'other (guards.C.other) ... FAIL')):
            with self.subTest(passed):
                _, results = self.run_spec([self.entry('elsewhere', code=says, args=[passed, failed]),
                                            self.entry('killed', code=says, args=[passed, failed.replace('other', 'test_guard')])])
                self.assertEqual({n: r['outcome'] for n, r in results.items()}, {'elsewhere': 'killed_elsewhere', 'killed': 'killed'})

    def test_a_command_that_fails_unmutated_stops_the_run(self):
        self.write('guarded.py', "x = 'BROKEN'\n")
        ran = self.outside / 'ran'
        code, results = self.run_spec([self.entry(old='BROKEN', new='BAD'),
                                       self.entry('second', old='x =', new='y =', code="open(__import__('sys').argv[1],'a').write('x')",
                                                  args=[str(ran)])])
        self.assertEqual((code, results), (1, {}))
        self.assertTrue((self.outside / 'out/baseline.log').is_file())
        self.assertLessEqual(ran.stat().st_size if ran.exists() else 0, 1, 'a defect was run after a failed baseline')
        self.assertEqual(self.copies(), [])

    def test_a_snippet_that_is_not_there_exactly_once_is_refused(self):
        before = self.state()
        with self.assertRaisesRegex(SystemExit, 'exactly once'):
            self.run_spec([self.entry(old="'")])
        self.assertEqual((self.state(), self.copies()), (before, []))

    def test_two_defects_of_one_name_are_refused(self):
        with self.assertRaisesRegex(SystemExit, 'duplicate'):
            self.run_spec([self.entry(), self.entry()])

    def test_results_keep_the_order_of_the_spec(self):
        entries = [self.entry('first', alone=True), self.entry('second'), self.entry('third', alone=True)]
        self.assertEqual(list(self.run_spec(entries)[1]), ['first', 'second', 'third'])

    def test_a_command_that_times_out_on_a_defect_stops_the_run_and_kills_nothing(self):
        hangs = "import guarded, sys, time\nif guarded.x != 'GOOD': print('test_guard', flush=True); time.sleep(60)"
        with unittest.mock.patch.object(mutate, 'TIMEOUT', 3), self.assertRaisesRegex(SystemExit, 'planted: timed out'):
            self.run_spec([self.entry(code=hangs)])
        self.assertFalse((self.outside / 'out/mutations.json').exists())
        self.assertEqual(self.copies(), [])

    def test_a_file_outside_the_copy_is_refused(self):
        other = self.write('other.py', "x = 'GOOD'\n", self.outside)
        for name in (str(other), '../../../outside/other.py'):
            with self.subTest(name), self.assertRaisesRegex(SystemExit, 'not a file of this repository'):
                self.run_spec([self.entry() | {'file': name}])
        self.assertEqual(other.read_text(), "x = 'GOOD'\n")

    def test_absolute_paths_into_the_checkout_mean_the_copy(self):
        self.write('sub/check.py', "import sys; v=open(sys.argv[1]).read()\nif 'GOOD' not in v: sys.exit('test_guard')\n")
        entry = self.entry() | {'file': str(self.root / 'guarded.py'), 'cwd': str(self.root / 'sub'),
                                'command': [sys.executable, str(self.root / 'sub/check.py'), str(self.root / 'guarded.py')]}
        self.assertEqual(self.run_spec([entry])[1]['planted']['outcome'], 'killed')

    def test_commands_write_no_bytecode_a_mutant_could_be_mistaken_for(self):
        check = "import sys, guarded, pathlib; bad = list(pathlib.Path().rglob('*.pyc')); sys.exit('test_guard' if bad or guarded.x != 'GOOD' else 0)"
        spec_path = self.spec([self.entry('same-size', new="'EVIL'", code=check)])
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONDONTWRITEBYTECODE', 'PYTHONPYCACHEPREFIX')}  # however this suite was started
        run = subprocess.run([sys.executable, str(self.root / 'scripts/testing/mutate.py'), str(spec_path), '--out', str(self.outside / 'out')],
                             env=env | {'TMPDIR': str(self.temporary)}, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class NamedTestFirst(Repository):
    def setUp(self):
        super().setUp()
        self.write('guards.py', GUARDS)
        self.write('ordered.py', ORDERED)
        self.write('noisy.py', NOISY)

    def test_the_named_test_decides_a_kill(self):
        code, results = self.run_spec([self.suite()])
        self.assertEqual((code, self.outcomes(results)), (0, {'planted': ('killed', 'named_test')}))
        self.assertIn('Ran 1 test', (self.outside / 'out/planted.log').read_text())

    def test_a_command_that_dies_saying_nothing_is_not_a_quick_kill(self):
        _, results = self.run_spec([self.suite('dies', old="x = 'GOOD'", new='import os; os._exit(3)')])
        self.assertEqual(self.outcomes(results), {'dies': ('killed_elsewhere', 'whole_command')})

    def test_only_a_run_of_at_least_one_passing_test_lets_a_name_decide(self):
        self.assertTrue(mutate.ran_and_passed(0, 'Ran 1 test in 0.1s\n\nOK\n'))
        self.assertFalse(mutate.ran_and_passed(0, 'Ran 0 tests in 0.0s\n\nOK\n'))  # before Python 3.12
        self.assertFalse(mutate.ran_and_passed(5, 'Ran 0 tests in 0.0s\n\nNO TESTS RAN\n'))
        self.assertFalse(mutate.ran_and_passed(1, 'Ran 2 tests in 0.1s\n\nFAILED\n'))

    def test_an_expect_that_names_no_test_falls_back_to_the_whole_command(self):
        code, results = self.run_spec([self.suite('message', 'the guard message'),
                                       self.suite('survivor', 'the guard message', old='x =', new="x = 'GOOD' or")])
        self.assertEqual(self.outcomes(results),
                         {'message': ('killed', 'whole_command'), 'survivor': ('survived', 'whole_command')})
        self.assertEqual(code, 1)

    def test_a_run_of_no_test_is_no_verdict_even_when_it_shows_the_text(self):
        _, results = self.run_spec([self.suite(expect='the guard message', module='noisy')])
        self.assertEqual(self.outcomes(results), {'planted': ('survived', 'whole_command')})

    def test_a_named_test_that_times_out_leaves_the_verdict_to_the_whole_command(self):
        # The defect makes only the narrowed command hang.
        hangs = "import sys, time; x = 'BAD'; '-k' in sys.argv and time.sleep(60)"
        with unittest.mock.patch.object(mutate, 'TIMEOUT', 3):
            _, results = self.run_spec([self.suite(old="x = 'GOOD'", new=hangs)])
        self.assertEqual(self.outcomes(results), {'planted': ('killed', 'whole_command')})

    def test_a_failure_that_does_not_show_expect_is_not_a_quick_kill(self):
        _, results = self.run_spec([self.suite('unseen', 'test_other', new="'Gone'")])
        self.assertEqual(self.outcomes(results), {'unseen': ('killed_elsewhere', 'whole_command')})

    def test_a_named_test_that_fails_on_its_own_unmutated_decides_nothing(self):
        _, results = self.run_spec([self.suite('order', 'test_b', 'ordered', old='x =', new="x = 'GOOD' or")])
        self.assertEqual(self.outcomes(results), {'order': ('survived', 'whole_command')})

    def test_only_unittest_commands_are_narrowed(self):
        self.assertIsNone(mutate.named_test({'command': ['go', 'test', './...'], 'expect': 'T'}))
        self.assertEqual(mutate.named_test({'command': ['timeout', '60', 'python3', '-m', 'unittest', 'a'], 'expect': 'T'}),
                         ['timeout', '60', 'python3', '-m', 'unittest', 'a', '-k', 'T'])
        self.assertIsNone(mutate.named_test({'command': ['python3', '-m', 'unittest', 'a.B.test_c'], 'expect': 'test_c'}))


class CopiesOfTheCheckout(Repository):
    def test_a_copy_is_the_checkout_as_it_stands(self):
        for name in ('changed', 'deleted', 'staged', 'staged-deleted', 'unstaged-back', 'folder', 'becomes-folder'):
            self.write(name, 'committed\n')
        self.commit()
        self.write('changed', 'edited\n')
        (self.root / 'deleted').unlink()
        self.write('staged', 'staged\n')
        self.write('added', 'added\n')
        git(self.root, 'add', 'staged', 'added')
        git(self.root, 'rm', '--quiet', 'staged-deleted')
        self.write('unstaged-back', 'other\n')
        git(self.root, 'add', 'unstaged-back')
        self.write('unstaged-back', 'committed\n')
        (self.root / 'becomes-folder').unlink()
        self.write('becomes-folder/inside', 'untracked\n')
        self.write('new folder/untracked', 'untracked\n')
        os.symlink('changed', self.root / 'link')
        self.write('ignored/secret', 'ignored\n')
        seen = self.outside / 'seen.json'
        look = ("import json,os,subprocess,sys\n"
                "git=lambda *a: subprocess.run(['git',*a],capture_output=True,text=True,check=True).stdout\n"
                "files={os.path.join(d,f)[2:]:open(os.path.join(d,f)).read() for d,_,fs in os.walk('.') for f in fs if f!='.git'}\n"
                "json.dump([files,git('status','--porcelain'),git('ls-files','-s'),os.readlink('link'),os.getcwd()],open(sys.argv[1],'w'))\n")
        before = self.state()
        here = (git(self.root, 'status', '--porcelain'), git(self.root, 'ls-files', '-s'))
        self.run_spec([self.entry(code=look, args=[str(seen)])])
        files, status, index, link, cwd = json.loads(seen.read_text())
        self.assertNotEqual(Path(cwd), self.root)
        expected = {str(p.relative_to(self.root)): p.read_text() for p in self.root.rglob('*')
                    if p.is_file() and p.relative_to(self.root).parts[0] not in ('.git', 'ignored')}
        expected['guarded.py'] = files['guarded.py']  # the last look was at the mutant
        self.assertEqual((files, status.replace(' M guarded.py\n', ''), index, link), (expected, *here, 'changed'))
        self.assertEqual(self.state(), before)

    def test_needs_are_linked_and_removing_a_copy_leaves_them(self):
        self.write('ignored/data/keep', 'data\n')
        self.write('web/node_modules/package/index.js', 'package\n')
        self.write('web/app', 'app\n')
        self.commit()
        check = ("import os,sys,subprocess\n"
                 "assert os.path.islink('ignored/data') and open('ignored/data/keep').read()=='data\\n'\n"
                 "assert not os.path.islink('web/node_modules') and os.path.islink('web/node_modules/package')\n"
                 "os.makedirs('web/node_modules/.cache',exist_ok=True); open('web/node_modules/.cache/new','w').write('x')\n"
                 "assert subprocess.run(['git','status','--porcelain','web','ignored'],capture_output=True).stdout in (b'', b' M guarded.py\\n')\n"
                 "if 'GOOD' not in open('guarded.py').read(): sys.exit('test_guard')\n")
        before = self.state()
        entry = self.entry(code=check, needs=['ignored/data', 'web/node_modules'])
        code, results = self.run_spec([entry])
        self.assertEqual((code, self.copies()), (0, []), results)
        self.assertEqual(self.state(), before)  # the links were neither followed nor written through

    def test_a_missing_need_is_named_and_nothing_runs(self):
        ran = self.outside / 'ran'
        for need, entry in (('apps/web/node_modules', self.entry(code="open('x','w')", needs=['apps/web/node_modules'])),
                            ('.tools/go', self.entry() | {'command': ['.tools/go/none/bin/go', 'test']})):
            with self.subTest(need), self.assertRaisesRegex(SystemExit, f'missing {need}, needed by planted'):
                self.run_spec([entry])
        self.assertEqual((self.copies(), ran.exists()), ([], False))

    def test_a_go_command_gets_the_toolchain_of_the_checkout_or_of_the_one_around_it(self):
        inner = self.root / '.claude/worktrees/inner'
        git(self.root, 'worktree', 'add', '--quiet', '--detach', str(inner), 'HEAD')
        tool = self.write('.tools/go/v/bin/go', "#!/bin/sh\ngrep -q GOOD guarded.py || { echo test_guard; exit 1; }\n")
        tool.chmod(0o755)
        relative = ['.tools/go/v/bin/go']
        for root, command in ((self.root, relative), (self.root, [str(tool)]), (inner, relative)):
            with self.subTest(root=root.name, command=command), unittest.mock.patch.object(mutate, 'ROOT', root):
                self.assertEqual(self.run_spec([self.entry() | {'command': command}])[0], 0)

    def test_a_copy_whose_restore_fails_is_thrown_away(self):
        other = self.write('other.py', 'outside\n', self.outside)
        seen = self.outside / 'seen'
        note = "import os,sys; open(sys.argv[1],'a').write(os.getcwd()+chr(10)); v=open('guarded.py').read()\n"
        for name, spoil in (('unwritable', "os.chmod('guarded.py',0o400)"),
                            ('replaced by a link', "os.remove('guarded.py'); os.symlink(sys.argv[2],'guarded.py')")):
            with self.subTest(name), unittest.mock.patch.object(mutate, 'WORKERS', 1):
                seen.unlink(missing_ok=True)
                spoiling = note + f"if 'BAD' in v: {spoil}; sys.exit('test_guard')"
                sound = note + "if 'BAD' in v: sys.exit('test_guard')"
                code, _ = self.run_spec([self.entry('spoils', code=spoiling, args=[str(seen), str(other)]),
                                         self.entry('next', code=sound, args=[str(seen)])])
                folders = seen.read_text().split()
                self.assertEqual((code, len(folders)), (0, 4))
                self.assertNotEqual(folders[-1], folders[-2])
                self.assertEqual((other.read_text(), self.copies()), ('outside\n', []))


class OneAtATime(Repository):
    def test_timed_and_alone_entries_never_overlap_anything(self):
        log = self.outside / 'log'
        code = ("import sys,time; start=time.monotonic(); time.sleep(0.4)\n"
                "open(sys.argv[1],'a').write(f'{sys.argv[2]} {start} {time.monotonic()}\\n')\n"
                "if 'GOOD' not in open('guarded.py').read(): sys.exit('test_guard')\n")
        entries = [self.entry(name, code=code, args=[str(log), name], alone=name.startswith('alone'))
                   for name in ('alone-1', 'a', 'b', 'c', 'd', 'alone-2')]
        with unittest.mock.patch.object(mutate, 'WORKERS', 4):
            self.assertEqual(self.run_spec(entries)[0], 0)
        runs = [(name, float(start), float(end)) for name, start, end in map(str.split, log.read_text().splitlines())]
        overlapping = {(a[0], b[0]) for a in runs for b in runs if a is not b and a[1] < b[2] and b[1] < a[2]}
        self.assertTrue(overlapping, 'nothing ran side by side, so this shows nothing')
        self.assertEqual([p for p in overlapping if p[0].startswith('alone')], [])
        self.assertEqual(len(runs), 12)  # a baseline and a defect each

    def test_defects_that_run_side_by_side_never_share_a_copy(self):
        for name in ('one.py', 'two.py'):
            self.write(name, "x = 'GOOD'\n")
        self.commit()
        # A mutated run waits for the other defect to be planted too, then looks: the other file must be unmutated.
        code = ("import sys, time; from pathlib import Path\n"
                "mine, other, shared = sys.argv[1], sys.argv[2], Path(sys.argv[3])\n"
                "if 'BAD' not in Path(mine).read_text(): sys.exit(0)\n"
                "(shared/mine).touch(); end = time.monotonic() + 20\n"
                "while not (shared/other).exists() and time.monotonic() < end: time.sleep(0.02)\n"
                "time.sleep(0.2)\n"
                "sys.exit('test_other_mutated' if 'BAD' in Path(other).read_text() else 'test_guard')\n")
        entries = [self.entry(mine, code=code, args=[mine, other, str(self.outside)]) | {'file': mine}
                   for mine, other in (('one.py', 'two.py'), ('two.py', 'one.py'))]
        with unittest.mock.patch.object(mutate, 'WORKERS', 2):
            _, results = self.run_spec(entries)
        self.assertEqual({r['outcome'] for r in results.values()}, {'killed'})

    def test_node_tests_over_performance_measure_time(self):
        self.assertTrue(mutate.measures_time({'command': ['node', '--test', 'tests/performance/p14-load.test.mjs']}))
        self.assertFalse(mutate.measures_time({'command': ['node', '--test', 'tests/map/capabilities.test.mjs']}))
        self.assertFalse(mutate.measures_time({'command': ['python3', '-m', 'unittest', 'tests.performance.test_load_users']}))


class Interruption(Repository):
    def start(self, marker, **popen):
        """This repository's mutate.py in its own process, returned once its command holds a mutant."""
        entry = self.entry(code=WAIT, args=[str(marker)])
        process = subprocess.Popen([sys.executable, str(self.root / 'scripts/testing/mutate.py'), str(self.spec([entry], marker.name + '.json')),
                                    '--out', str(self.outside / (marker.name + '-out'))], env=dict(os.environ, TMPDIR=str(self.temporary)), **popen)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        deadline = time.monotonic() + 30
        while not marker.exists():
            self.assertLess(time.monotonic(), deadline, 'never mutated')
            time.sleep(0.05)
        self.addCleanup(self.stop, int(marker.read_text()))
        return process, int(marker.read_text())

    def stop(self, pid):
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGKILL)

    def gone(self, pid):
        deadline = time.monotonic() + 10
        while mutate.alive(pid):
            self.assertLess(time.monotonic(), deadline, 'the command is still running')
            time.sleep(0.05)

    def test_a_signal_stops_the_commands_and_removes_the_copies(self):
        before = self.state()
        # The last one starts with SIGINT ignored, as a shell's `&` leaves it.
        ignore = dict(preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_IGN))
        for number, (signum, popen) in enumerate([(signal.SIGINT, {}), (signal.SIGTERM, {}), (signal.SIGHUP, {}), (signal.SIGINT, ignore)]):
            with self.subTest(signum=signum, popen=bool(popen)):
                process, command = self.start(self.outside / f'marker-{number}', **popen)
                self.assertEqual(len(self.copies()), 1)
                process.send_signal(signum)
                self.assertEqual(process.wait(timeout=30), 128 + signum)
                self.gone(command)
                self.assertEqual(self.copies(), [])
                self.assertEqual(self.state(), before)

    def test_commands_get_sigint_even_when_the_run_was_started_ignoring_it(self):
        previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
        self.addCleanup(signal.signal, signal.SIGINT, previous)
        code = "import signal,sys; assert signal.getsignal(signal.SIGINT) is signal.default_int_handler\nif 'GOOD' not in open('guarded.py').read(): sys.exit('test_guard')"
        self.assertEqual(self.run_spec([self.entry(code=code)])[0], 0)
        self.assertIs(signal.getsignal(signal.SIGINT), signal.SIG_IGN)

    def test_after_a_kill_the_next_run_removes_only_the_dead_runs_copies(self):
        before = self.state()
        process, _ = self.start(self.outside / 'dead')
        dead = self.copies()
        process.kill()
        process.wait(timeout=30)
        self.assertEqual(self.copies(), dead)
        self.assertEqual(self.state()[0], before[0])  # nothing to restore
        live, _ = self.start(self.outside / 'live')
        [held] = self.copies()  # the second run removed the dead one's and made its own
        self.assertNotIn(held, dead)
        unrelated = self.tmp / 'mine'
        git(self.root, 'worktree', 'add', '--quiet', '--detach', str(unrelated), 'HEAD')
        shutil.rmtree(unrelated)  # a worktree of the user's whose folder is gone is not ours to prune
        self.assertEqual(self.run_spec([self.entry()])[0], 0)
        self.assertEqual(self.copies(), [held])
        listed = git(self.root, 'worktree', 'list')
        self.assertIn(str(held), listed)
        self.assertIn(str(unrelated), listed)
        self.assertNotIn(str(dead[0]), listed)
        live.terminate()
        live.wait(timeout=30)

    def test_a_dead_runs_copy_that_has_vanished_is_forgotten(self):
        process, _ = self.start(self.outside / 'dead')
        [dead] = self.copies()
        process.kill()
        process.wait(timeout=30)
        shutil.rmtree(dead)  # as the system's clean-up of its temporary folder would
        self.assertEqual(self.run_spec([self.entry()])[0], 0)
        self.assertNotIn(str(dead), git(self.root, 'worktree', 'list'))


if __name__ == '__main__':
    unittest.main()
