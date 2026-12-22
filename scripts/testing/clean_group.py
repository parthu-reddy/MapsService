#!/usr/bin/env python3
"""Run one job of .github/workflows/foundation.yml, its own steps in order, in a clean copy of HEAD (CP-110).

    python3 scripts/testing/clean_group.py quick --out <folder> --ui <FoodDeliveryAppUI checkout>
    python3 scripts/testing/clean_group.py performance-node --shard 2 --out <folder>
    python3 scripts/testing/clean_group.py go --out <folder> --ui <checkout> --skip-step 'Verify ... PostgreSQL'

Only the tools the job itself sets up are on PATH, besides the system folders, python3 and openssl of the caller: a tool
a job forgets to set up is missing here too. Setup actions use local copies: the sign-in package from --ui at the pinned
commit, Go and its caches from --tools, Node, npm and npx from the caller's PATH. The job's own commands still reach the
network where they do on GitHub.

<folder>/<job> keeps one log per step, ci.py's run folders (with every outcome file) and job.json, which names each
step's exit code, the steps left out by --skip-step and every skipped test per suite. The copy is removed afterwards,
also when a step fails or the run is interrupted. Exit 1 when a step failed or the run did not finish.
"""
import argparse
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/dev'), str(ROOT/'scripts/maintenance')]
import ci  # noqa: E402
from clone_retire import remove_tree  # noqa: E402

WORKFLOW = '.github/workflows/foundation.yml'
CI_RUNS = 'evidence/P03/ci-runs'
SYSTEM_PATH = ('/usr/bin', '/bin', '/usr/sbin', '/sbin')
NODE_TOOLS = ('node', 'npm', 'npx')
CACHES = (('go-cache', '.tools/go-cache'), ('go-path/pkg/mod', '.tools/go-path/pkg/mod'))


class Refused(Exception):
    """The job cannot be run as asked; nothing is left behind."""


def git(*args, cwd):
    done = subprocess.run(['git', *map(str, args)], cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise Refused(f'git {args[0]} failed in {cwd}: {done.stderr.strip()}')
    return done.stdout.strip()


def clone(repository, commit, destination):
    git('clone', '--quiet', '--shared', '--no-checkout', repository, destination, cwd=repository)
    git('checkout', '--quiet', '--detach', commit, cwd=destination)


def copy_tree(source, destination):
    """A copy-on-write copy where the file system has one; a build cache is several gigabytes."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    option = '-cR' if sys.platform == 'darwin' else '-a'
    if subprocess.run(['cp', option, str(source), str(destination)], capture_output=True).returncode:
        raise Refused(f'{source} could not be copied')


def step_name(step):
    return step.get('name') or step.get('run', '').split('\n')[0] or step.get('uses', '').split('@')[0]


def fill(text, context):
    def value(match):
        if match[1] not in context:
            raise Refused(f'clean_group does not know the expression {match[1]}')
        return context[match[1]]
    return re.sub(r'\$\{\{\s*(.*?)\s*\}\}', value, str(text))


class Job:
    def __init__(self, args, work, out):
        self.args, self.work, self.out = args, work.resolve(), out
        self.tree = self.work/'tree'
        self.bins, self.npm = self.work/'bin', self.work/'npm/bin'
        self.path = [self.npm, self.bins, *map(Path, SYSTEM_PATH)]
        self.context = {'github.workspace': str(self.tree), 'matrix.shard': args.shard or ''}
        self.steps, self.env = [], {}

    def prepare(self, commit):
        clone(self.args.repo, commit, self.tree)
        self.bins.mkdir()
        self.npm.mkdir(parents=True)
        self.link('python3')
        self.link('openssl')  # the hosted runner's own; macOS's LibreSSL fails a certificate test
        ruby = 'puts JSON.dump(YAML.load_file(ARGV[0]))'
        done = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', ruby, str(self.tree/WORKFLOW)], capture_output=True,
                              text=True)
        if done.returncode:
            raise Refused(f'{WORKFLOW} cannot be read with ruby')
        jobs = json.loads(done.stdout)['jobs']
        if self.args.job not in jobs:
            raise Refused(f'no job {self.args.job}; the workflow has {", ".join(jobs)}')
        job = jobs[self.args.job]
        if 'needs' in job:
            raise Refused(f'job {self.args.job} judges other jobs and cannot run alone')
        shards = [str(n) for n in job.get('strategy', {}).get('matrix', {}).get('shard', [])]
        if (self.args.shard is None) != (not shards) or (shards and self.args.shard not in shards):
            raise Refused(f'--shard must be one of {", ".join(shards)}' if shards else f'job {self.args.job} has no shards')
        runs = {step_name(s) for s in job['steps'] if 'run' in s}
        unknown = sorted(set(self.args.skip_step) - runs)
        if unknown:
            raise Refused(f'--skip-step names no run step of this job: {", ".join(unknown)}; they are {sorted(runs)}')
        self.env = {key: os.environ[key] for key in ('HOME', 'TMPDIR', 'LANG', 'USER') if key in os.environ}
        self.env['NPM_CONFIG_PREFIX'] = str(self.work/'npm')
        self.env.update({k: fill(v, self.context) for k, v in (job.get('env') or {}).items()})
        for step in job['steps']:
            if 'uses' in step:
                self.require(step)
        return job['steps']

    def link(self, tool):
        found = shutil.which(tool)
        if not found:
            raise Refused(f'{tool} is not on PATH')
        (self.bins/tool).symlink_to(Path(found).resolve())

    def require(self, step):
        """Refuse before any step runs what a `uses` step would need and this machine or the options do not give."""
        action, given = step['uses'].split('@')[0], step.get('with') or {}
        if action == 'actions/checkout':
            if given.get('repository') and not (self.args.ui and (self.args.ui/'.git').exists()):
                raise Refused(f'this job checks out {given["repository"]}: give its local checkout with --ui')
        elif action == 'actions/setup-go':
            if not (self.go_home(given)/'go').is_file():
                raise Refused(f'no Go {given["go-version"]} at {self.go_home(given)}; give the pinned tools with --tools')
        elif action == 'actions/setup-node':
            missing = [tool for tool in NODE_TOOLS if not shutil.which(tool)]
            if missing:
                raise Refused(f'not on PATH: {", ".join(missing)}')
        elif action == 'actions/cache':
            missing = [source for source, _ in CACHES if not (self.args.tools/source).is_dir()]
            if missing:
                raise Refused(f'no {", ".join(missing)} under --tools ({self.args.tools})')
        else:
            raise Refused(f'clean_group does not know the action {action}')

    def go_home(self, given):
        arch = {'x86_64': 'amd64', 'aarch64': 'arm64'}.get(platform.machine(), platform.machine())
        return self.args.tools/f'go/go{given["go-version"]}-{platform.system().lower()}-{arch}/go/bin'

    def set_up(self, step):
        """A `uses` step, done from what is on this machine."""
        action, given = step['uses'].split('@')[0], step.get('with') or {}
        if action == 'actions/checkout':
            if not given.get('repository'):
                return ''
            commit = fill(given['ref'], self.context)
            if subprocess.run(['git', 'cat-file', '-e', commit + '^{commit}'], cwd=self.args.ui,
                              capture_output=True).returncode:
                raise Refused(f'--ui does not have commit {commit}; fetch it there')
            clone(self.args.ui.resolve(), commit, self.tree/given['path'])
            return f'from --ui at {commit[:9]}'
        if action == 'actions/setup-go':
            self.path.insert(1, self.go_home(given))
            return 'from --tools'
        if action == 'actions/setup-node':
            for tool in NODE_TOOLS:
                self.link(tool)
            return "the caller's Node"
        for source, destination in CACHES:
            copy_tree(self.args.tools/source, self.tree/destination)
        return 'copied from --tools'

    def run_step(self, step, log):
        """The step's commands in their own process group, so that an interrupt ends everything they started."""
        output = self.work/'github_output'
        output.write_text('')
        env = dict(self.env, PATH=os.pathsep.join(map(str, self.path)), GITHUB_OUTPUT=str(output),
                   **{k: fill(v, self.context) for k, v in (step.get('env') or {}).items()})
        with open(log, 'wb') as sink:
            process = subprocess.Popen(['bash', '-e', '-c', fill(step['run'], self.context)], cwd=self.tree, env=env,
                                       stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                code = process.wait()
            finally:
                end_group(process)
        for line in output.read_text().splitlines():
            name, mark, value = line.partition('=')
            if mark and step.get('id'):
                self.context[f'steps.{step["id"]}.outputs.{name}'] = value
        return code

    def run(self, steps):
        """True when every step ran and succeeded, except those left out by name."""
        for number, step in enumerate(steps):
            started, code, note = time.monotonic(), 0, ''
            if 'uses' in step:
                note = self.set_up(step)
            elif step_name(step) in self.args.skip_step:
                note = 'left out by --skip-step'
            else:
                code = self.run_step(step, self.out/f'step{number}.log')
            record = dict(step=step_name(step), seconds=round(time.monotonic() - started, 1), exit_code=code, note=note)
            self.steps.append(record)
            print(json.dumps(record), flush=True)
            if code:
                return False
        return True


def end_group(process):
    """Nothing the step started outlives it, whether it finished or was interrupted."""
    for signum, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 10)):
        try:
            os.killpg(process.pid, signum)
        except (ProcessLookupError, PermissionError):
            break
        try:
            process.wait(timeout=wait)
        except subprocess.TimeoutExpired:
            continue
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            try:
                os.killpg(process.pid, 0)
            except (ProcessLookupError, PermissionError):
                return
            time.sleep(0.05)
    process.wait()


def keep_runs(job):
    """ci.py's run folders, copied to --out; returns {suite: skipped tests} read from them, one entry per suite that ran."""
    skipped = {}
    runs = job.tree/CI_RUNS
    for run in sorted(runs.iterdir()) if runs.is_dir() else []:
        if run.name in job.existing:
            continue
        shutil.copytree(run, job.out/run.name)
        for stage in ci.UNITTEST_STAGES:
            times = ci.python_times(run/f'{stage}-outcomes.json')
            if times:
                skipped[stage] = times['skipped']
        for stage in ci.TIMED_NODE_STAGES:
            times = ci.node_times(run/f'{stage}-times.jsonl', job.tree)
            if times:
                skipped[stage] = times['skipped']
    return skipped


def run_job(args):
    args.repo = Path(args.repo).resolve()
    args.tools = Path(args.tools or args.repo/'.tools').resolve()
    changed = git('status', '--porcelain', '--untracked-files=no', cwd=args.repo)
    if changed:
        raise Refused(f'tracked files differ from HEAD, so the copy would not be what is here:\n{changed}')
    commit = git('rev-parse', 'HEAD', cwd=args.repo)
    label = args.job + (f'-{args.shard}' if args.shard else '')
    out = Path(args.out).resolve()/label
    if out.exists():
        raise Refused(f'{out} exists; give an empty --out')
    work = Path(tempfile.mkdtemp(prefix=f'clean-group-{label}-'))
    passed, job = False, None
    try:
        out.mkdir(parents=True)
        job = Job(args, work, out)
        try:
            steps = job.prepare(commit)
        except Refused:
            out.rmdir()
            job = None
            raise
        runs = job.tree/CI_RUNS
        job.existing = {p.name for p in runs.iterdir()} if runs.is_dir() else set()
        passed = job.run(steps)
    finally:
        try:
            if job:
                skipped = keep_runs(job) if hasattr(job, 'existing') else {}
                result = dict(job=label, commit=commit, passed=passed, finished=len(job.steps), steps=job.steps,
                              skipped_steps=args.skip_step, skipped_tests=skipped)
                (out/'job.json').write_text(json.dumps(result, indent=1) + '\n')
                print(json.dumps(dict(job=label, commit=commit, passed=passed, skipped_steps=args.skip_step,
                                      skipped_tests=skipped, out=str(out))), flush=True)
        finally:
            remove_tree(work)
    return 0 if passed else 1


def stop_on_signal(signum, frame):
    raise SystemExit(128 + signum)  # as an exception, so the copy and the step's processes are cleaned up


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('job', help='a job of foundation.yml')
    parser.add_argument('--shard', help='the matrix value of a sharded job')
    parser.add_argument('--out', type=Path, required=True, help='where logs and outcomes are kept')
    parser.add_argument('--ui', type=Path, help='a local FoodDeliveryAppUI checkout holding the pinned commit')
    parser.add_argument('--tools', type=Path, help='pinned Go and its caches (default: .tools of the repository)')
    parser.add_argument('--skip-step', action='append', default=[], metavar='NAME',
                        help='leave out one run step, by its whole name; recorded in job.json')
    parser.add_argument('--repo', type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        return run_job(args)
    except Refused as refused:
        print(f'clean_group: {refused}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    # SIGINT too: a background shell starts its commands with it ignored.
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, stop_on_signal)
    sys.exit(main())
