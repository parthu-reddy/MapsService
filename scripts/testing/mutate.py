#!/usr/bin/env python3
"""Prove guards red from a JSON mutation spec: in a disposable copy, mutate, run, restore, check the kill.

The spec is a JSON list. Each entry has:
  name      unique mutation name
  file      repository-relative file to mutate
  old, new  exact snippet and its replacement; `old` must occur exactly once
  command   argv run from `cwd` (default the repository root)
  expect    text the failing output must contain, normally the target test's
            name, so a kill counts only when it lands on the intended
            assertion (COMMON-PITFALLS CP-066)
  needs     optional ignored paths the command needs, such as apps/web/node_modules; .tools/go is
            taken from the command itself, and brings its build and module caches
  alone     optional; true for a command that measures real time

The checkout is never edited. Each worker owns a git worktree of HEAD brought to the checkout's state (changed,
deleted and untracked files that git does not ignore), under the system's temporary folder. Ignored tools are linked
into it, never copied; a missing one stops the run by name. A node_modules is a real folder of links, so git ignores
it in the copy too and a new file in it stays there. The Go caches are shared.

Each distinct command first passes unmutated, or nothing is mutated. A unittest command runs `-k <expect>` first: if
that fails and shows `expect`, the defect is killed, as the whole command would say. Anything else is decided by the
whole command, and so is a name that runs no test or a failing one unmutated. Defects run side by side; `node --test` over
tests/performance and `alone` entries then run one at a time with nothing beside them. After each, the original bytes
go back and their hash is checked; a copy whose restore fails is discarded.

The outcome is `killed` (non-zero exit and `expect` present, outside the lines of tests that passed), `killed_elsewhere` (non-zero exit without `expect`) or
`survived`. Each deciding output goes to <out>/<name>.log and the results to <out>/mutations.json; exit 1 unless every
entry was killed. Ctrl-C, SIGTERM and SIGHUP stop the commands and remove the copies; after a kill the next run removes
the copies whose owner has gone.

  python3 scripts/testing/mutate.py SPEC --out DIR [NAME ...]
"""
import argparse
import concurrent.futures
import hashlib
import itertools
import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True  # the cache of the import below would be copied along with the checkout
sys.path.insert(0, str(ROOT/'scripts/lib'))
from files import alive
# A mutant of the same size written in the same second as the file it replaces looks unchanged to Python's bytecode cache,
# so the old code runs and the mutant survives (P14-T020, 20 Dec 2026). Commands here never write that cache.
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
WORKERS = min(4, max(1, (os.cpu_count() or 1) // 2))
TIMEOUT = 1200
PASSED = re.compile(r'\s*(?:\u2714 |--- PASS: |ok \d+ - |test\w* \(.*\) \.\.\. ok$)')
GO_CACHES = ('.tools/go-cache', '.tools/go-path')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def shows(expect, output):
    """Whether the failing output names `expect`. Lines about tests that passed do not count: node prints every title."""
    return any(expect in line for line in output.splitlines() if not PASSED.match(line))


def failure_lines(output, limit=8):
    keep = []
    for line in output.splitlines():
        s = line.strip()
        if s.startswith(('FAIL:', 'ERROR:', '--- FAIL', 'AssertionError', 'Traceback')) or '_test.go:' in s:
            if s not in keep:
                keep.append(s)
    return keep[:limit]


def git(where, *args):
    # No optional locks: a plain `git diff` rewrites the checkout's index.
    proc = subprocess.run(['git', '--no-optional-locks', '-C', str(where), *args], capture_output=True, start_new_session=True)
    if proc.returncode:
        raise SystemExit(f'mutate: git {args[0]} failed: {os.fsdecode(proc.stderr).strip()}')
    return os.fsdecode(proc.stdout)


class Stopped(Exception):
    pass


class BaselineFailed(Exception):
    def __init__(self, command, output):
        super().__init__(command)
        self.command, self.output = command, output


class Copies:
    """The disposable worktrees of one run, each named for the process that owns it."""

    def __init__(self, links):
        self.base = Path(tempfile.gettempdir()).resolve() / ('maps-mutate-' + sha(str(ROOT).encode())[:12])
        self.links, self.made, self.lock, self.numbers = links, set(), threading.Lock(), itertools.count()

    def remove_stale(self):
        listed = git(ROOT, 'worktree', 'list', '--porcelain').splitlines()
        registered = {Path(line.removeprefix('worktree ')) for line in listed if line.startswith('worktree ')}
        for path in {*self.base.glob('*-*'), *(p for p in registered if p.parent == self.base)}:
            pid = path.name.split('-')[0]
            # This process has made none yet, so its own number here is a dead run's.
            if pid.isdigit() and (int(pid) == os.getpid() or not alive(int(pid))):
                self.remove(path)

    def create(self):
        with self.lock:
            self.base.mkdir(exist_ok=True)
            path = self.base / f'{os.getpid()}-{next(self.numbers)}'
            self.made.add(path)
            git(ROOT, 'worktree', 'add', '--quiet', '--detach', '--no-checkout', str(path), 'HEAD')
        # The checkout's own index, so staged and untracked files are the same to git in the copy.
        shutil.copyfile(ROOT / git(ROOT, 'rev-parse', '--git-path', 'index').strip(),
                        path / git(path, 'rev-parse', '--git-path', 'index').strip())
        git(path, 'checkout-index', '--all', '--force')
        self.bring_up_to_date(path)
        for need, source in self.links.items():
            link(path, need, source)
        return path

    def bring_up_to_date(self, path):
        changed = set()
        # What is staged came with the index.
        for args in (('diff', '--name-only', '--no-renames', '-z'), ('ls-files', '--others', '--exclude-standard', '-z')):
            changed.update(n for n in git(ROOT, *args).split('\0') if n and not n.endswith('/'))  # a folder is another repository
        present = [n for n in sorted(changed) if (ROOT / n).is_symlink() or (ROOT / n).is_file()]
        for name in sorted(changed):  # removals first, so a file can become a folder
            target = path / name
            if target.is_symlink() or target.is_file():
                target.unlink()
        for name in present:
            target = path / name
            if target.is_dir():
                shutil.rmtree(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target, follow_symlinks=False)

    def remove(self, path):
        shutil.rmtree(path, ignore_errors=True)  # unlinks links, never follows them
        with self.lock:
            # Twice forced: a run killed during `worktree add` leaves its entry locked.
            subprocess.run(['git', '-C', str(ROOT), 'worktree', 'remove', '--force', '--force', str(path)],
                           capture_output=True, start_new_session=True)
        self.made.discard(path)

    def remove_all(self):
        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:  # thousands of files each: side by side
            list(pool.map(self.remove, list(self.made)))
        try:
            self.base.rmdir()
        except OSError:
            pass  # another run's copies are in it


def link(copy, need, source):
    target = copy / need
    if target.exists() or target.is_symlink():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.parent.resolve().is_relative_to(copy):
        raise SystemExit(f'mutate: {need} lies inside another linked path')
    if target.name == 'node_modules':
        target.mkdir()
        for child in source.iterdir():
            (target / child.name).symlink_to(child)
    else:
        target.symlink_to(source)


def find_links(entries):
    """{path in a copy: what it links to} for everything the entries need."""
    links = {}
    for entry in entries:
        needs = list(entry.get('needs', []))
        if any(arg.removeprefix(f'{ROOT}{os.sep}').startswith('.tools/go/') for arg in entry['command']):
            needs.append('.tools/go')
        if any(Path(n).is_relative_to('.tools/go') for n in needs):
            needs += GO_CACHES
        for need in needs:
            if Path(need).is_absolute() or '..' in Path(need).parts:
                raise SystemExit(f"mutate: {entry['name']}: needs must be repository-relative: {need}")
            # A worktree under .claude/worktrees shares the main checkout's .tools.
            places = [ROOT, *ROOT.parents] if need.startswith('.tools/') else [ROOT]
            source = next((p / need for p in places if (p / need).exists()), None)
            if source:
                links[need] = source
            elif need not in GO_CACHES:  # one that is not there yet is made in the copy
                raise SystemExit(f"mutate: missing {need}, needed by {entry['name']}")
    return dict(sorted(links.items()))


def measures_time(entry):
    command = entry['command']
    return Path(command[0]).name == 'node' and '--test' in command and any('tests/performance' in a for a in command)


def named_test(entry):
    """The command narrowed to the expected test, for a unittest command that does not already name just that one."""
    command = entry['command']
    unittest_at = any(command[i:i + 2] == ['-m', 'unittest'] for i in range(len(command)))
    narrowed = unittest_at and not any(arg.endswith('.' + entry['expect']) for arg in command)
    return [*command, '-k', entry['expect']] if narrowed else None


def ran_and_passed(code, output):
    return code == 0 and re.search(r'^Ran [1-9]\d* tests?\b', output, re.M) is not None


def restore(copy, path, original):
    try:
        if path.is_symlink() or not path.resolve().is_relative_to(copy):
            return False  # writing would follow the link out of the copy
        path.write_bytes(original)
        return sha(path.read_bytes()) == sha(original)
    except OSError:
        return False


class Run:
    def __init__(self, entries, out):
        self.entries, self.out = entries, out
        self.stopping, self.lock, self.running = threading.Event(), threading.RLock(), set()
        self.copies, self.free = Copies(find_links(entries)), queue.Queue()
        self.named_passes = {}

    def halt(self):
        with self.lock:
            self.stopping.set()
            for proc in self.running:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass

    def execute(self, copy, command, cwd):
        """(exit code, output) of the command in the copy; a path into the checkout means the same path in the copy."""
        def moved(text):
            return re.sub(re.escape(str(ROOT)) + r'(?=/|$)', lambda _: str(copy), text)

        with self.lock:
            if self.stopping.is_set():
                raise Stopped
            try:
                proc = subprocess.Popen([moved(a) for a in command], cwd=copy / moved(cwd), env=ENV, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
            except FileNotFoundError as error:
                raise SystemExit(f'mutate: missing {error.filename}')
            self.running.add(proc)
        try:
            stdout, stderr = proc.communicate(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            raise
        finally:
            with self.lock:
                self.running.discard(proc)
        if self.stopping.is_set():
            raise Stopped
        return proc.returncode, stdout + stderr

    def baseline(self, command, cwd):
        copy = self.free.get()
        try:
            code, output = self.execute(copy, list(command), cwd)
        except subprocess.TimeoutExpired:
            raise SystemExit('mutate: timed out unmutated: ' + ' '.join(command))
        finally:
            self.free.put(copy)
        if code != 0:
            # A suite that already fails would count every mutant as killed.
            raise BaselineFailed(list(command), output)
        return {'command': list(command), 'cwd': cwd, 'exit_code': code}

    def named_key(self, entry):
        command = named_test(entry)
        return command and (tuple(command), entry.get('cwd', str(ROOT)))

    def named_baseline(self, command, cwd):
        """Narrowed to a name that runs no test, or to one that fails on its own, the command cannot decide anything."""
        copy = self.free.get()
        try:
            self.named_passes[command, cwd] = ran_and_passed(*self.execute(copy, list(command), cwd))
        except subprocess.TimeoutExpired:
            self.named_passes[command, cwd] = False
        finally:
            self.free.put(copy)

    def decide(self, copy, entry):
        key = self.named_key(entry)
        if key and self.named_passes[key]:
            try:
                code, output = self.execute(copy, list(key[0]), key[1])
                if code != 0 and shows(entry['expect'], output):
                    return 'named_test', code, output
            except subprocess.TimeoutExpired:
                pass
        try:
            return ('whole_command', *self.execute(copy, entry['command'], entry.get('cwd', str(ROOT))))
        except subprocess.TimeoutExpired:
            raise SystemExit(f"mutate: {entry['name']}: timed out")

    def defect(self, entry):
        copy = self.free.get()
        try:
            started = time.monotonic()
            path = copy / entry['file'].removeprefix(f'{ROOT}{os.sep}')
            if not path.resolve().is_relative_to(copy):
                raise SystemExit(f"mutate: {entry['name']}: {entry['file']} is not a file of this repository")
            original = path.read_bytes()
            text = original.decode()
            if text.count(entry['old']) != 1:
                raise SystemExit(f"{entry['name']}: snippet not found exactly once in {entry['file']}")
            try:
                path.write_bytes(text.replace(entry['old'], entry['new']).encode())
                decided_by, code, output = self.decide(copy, entry)
            finally:
                if not restore(copy, path, original):
                    self.copies.remove(copy)
                    if not self.stopping.is_set():
                        copy = self.copies.create()
        finally:
            self.free.put(copy)
        log = self.out / (entry['name'] + '.log')
        log.write_text(output)
        outcome = 'survived' if code == 0 else 'killed' if shows(entry['expect'], output) else 'killed_elsewhere'
        return {'mutation': entry['name'], 'file': entry['file'], 'exit_code': code, 'outcome': outcome,
                'decided_by': decided_by, 'expect': entry['expect'], 'first_failures': failure_lines(output),
                'log': str(log), 'restored_sha256': sha(original), 'elapsed_seconds': round(time.monotonic() - started, 3)}

    def everything(self, pool):
        """(baseline, results): every baseline before a defect, and nothing beside a command that measures time."""
        def side_by_side(function, items):
            futures = [pool.submit(function, *item) for item in items]
            for future in concurrent.futures.as_completed(futures):
                future.result()  # the first failure stops the run
            return [f.result() for f in futures]

        def one_at_a_time(function, items):
            return [pool.submit(function, *item).result() for item in items]

        def commands(entries):
            return list(dict.fromkeys((tuple(e['command']), e.get('cwd', str(ROOT))) for e in entries))

        def named(entries):
            return list(dict.fromkeys(k for k in map(self.named_key, entries) if k))

        alone = [e for e in self.entries if e.get('alone') or measures_time(e)]
        together = [e for e in self.entries if e not in alone]
        self.copies.remove_stale()
        for copy in side_by_side(self.copies.create, [()] * min(WORKERS, len(self.entries))):
            self.free.put(copy)
        baseline = side_by_side(self.baseline, [c for c in commands(together) if c not in commands(alone)])
        baseline += one_at_a_time(self.baseline, commands(alone))
        side_by_side(self.named_baseline, [k for k in named(together) if k not in named(alone)])
        one_at_a_time(self.named_baseline, named(alone))
        results = side_by_side(self.defect, [(e,) for e in together])
        results += one_at_a_time(self.defect, [(e,) for e in alone])
        order = [e['name'] for e in self.entries]
        return baseline, sorted(results, key=lambda r: order.index(r['mutation']))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec', type=Path)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(argv)
    spec = json.loads(args.spec.read_text())
    names = [e['name'] for e in spec]
    if len(set(names)) != len(names):
        raise SystemExit('duplicate mutation names in spec')
    unknown = set(args.names) - set(names)
    if unknown:
        raise SystemExit('unknown mutations: ' + ', '.join(sorted(unknown)))
    args.out.mkdir(parents=True, exist_ok=True)
    run = Run([e for e in spec if not args.names or e['name'] in args.names], args.out)

    def stop(signum, frame):
        if not run.stopping.is_set():  # a second signal must not break off the clean-up
            run.halt()
            raise SystemExit(128 + signum)

    # A caught signal is reset in the commands, so they get SIGINT even if this run was started with it ignored.
    previous = {s: signal.signal(s, stop) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    try:
        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            try:
                baseline, results = run.everything(pool)
            except BaseException:
                run.halt()
                pool.shutdown(cancel_futures=True)
                raise
    except BaselineFailed as failed:
        (args.out / 'baseline.log').write_text(failed.output)
        print(json.dumps({'operation': 'mutate', 'stage': 'baseline', 'error': 'suite_fails_unmutated',
                          'command': failed.command, 'log': str(args.out / 'baseline.log')}, indent=2))
        return 1
    finally:
        run.stopping.set()
        run.copies.remove_all()
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    report = {'operation': 'mutate', 'spec': str(args.spec), 'spec_sha256': sha(args.spec.read_bytes()),
              'baseline': baseline, 'results': results}
    (args.out / 'mutations.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'operation': 'mutate', 'killed': sum(r['outcome'] == 'killed' for r in results),
                      'not_killed': [r['mutation'] for r in results if r['outcome'] != 'killed'],
                      'report': str(args.out / 'mutations.json')}, indent=2))
    return 0 if all(r['outcome'] == 'killed' for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
