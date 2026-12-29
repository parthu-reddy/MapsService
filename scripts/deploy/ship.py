#!/usr/bin/env python3
"""Ship main to staging in one bounded, logged command: run the local preflight (preflight.py) on the exact commit,
dispatch publish-images for that commit, follow that one run until its `pins` job succeeds (the checks run inside it and
`pins` needs all of them), fast-forward to the pins commit it writes, run `stack.py deploy`, then read the live
capabilities. The first failed job cancels the run. A failed preflight stops the ship before anything is started on GitHub.
The web app is built by `stack.py web` while the publish run works; if that fails, the deploy builds it itself.
A ship that ship_plan.py proves would change nothing ends after the fetch.
One ship runs on this Mac at a time (`ship_running`), and none while a staging measurement does (`measurement_running`;
`measurement_unknown` when that cannot be read). Browser measurements (scripts/testing/ux_baseline.mjs) hold no lock and
are not seen: do not ship while one runs.

    python3 scripts/deploy/ship.py                 # ship origin/main
    python3 scripts/deploy/ship.py --plan          # say what a ship would build, restart and carry; change nothing
    python3 scripts/deploy/ship.py --status        # say what the running or the last ship is doing or did; change nothing
    python3 scripts/deploy/ship.py --skip-publish  # pins already current: no publish, but the checks must have passed

On 5 December 2026 a hand-written shell chain looked up the foundation run with `gh run list -c <short sha>`. gh matches
only the full 40-hex sha, the lookup returned nothing forever and the chain waited four hours with no output. Here every
commit is resolved to its full sha first, every wait has a deadline, and each stage logs one structured line
(operation, stage, run_id, elapsed_ms, error_kind) and fails with a named error_kind instead of waiting silently.
Every ship, however it ends, leaves a receipt of its stages under evidence/deploy/oracle-staging/ship/. Then each stage
over its budget (config/deploy/pipeline-budgets.json) is printed; that warns and never changes the outcome.
"""
import argparse
import calendar
import contextlib
import fcntl
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import time
import types
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_inputs  # noqa: E402
import pins  # noqa: E402
import preflight  # noqa: E402
import remote  # noqa: E402
import ship_plan  # noqa: E402
import stack  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile('[0-9a-f]{40}')
RUN_URL = re.compile(r'/actions/runs/([0-9]+)')  # what `gh workflow run` prints
RECEIPTS = ROOT/'evidence/deploy/oracle-staging/ship'
DEPLOYS = ROOT/'evidence/deploy/oracle-staging/stack'  # where stack.py writes its deploy receipts
BUDGETS = ROOT/'config/deploy/pipeline-budgets.json'
# `checks` is the foundation stage of --skip-publish. A publishing ship's checks run inside publish-images and have no
# stage of their own: dispatch to pins bounds them.
BUDGET_NAMES = ('checks_seconds', 'dispatch_to_pins_seconds', 'app_only_deploy_seconds', 'whole_ship_seconds')
CAPABILITIES = 'https://maps.labouffe.in/api/v1/capabilities'
# Live capabilities a healthy staging deploy reports today. map/editing/terrain stay false until release admin, private
# areas/routing and terrain are composed on staging (see the Oracle staging README gap list).
REQUIRED = stack.FEATURES
POLL = 10
# foundation-checks alone (--skip-publish) took 6-8 min on 5 December 2026. publish-images runs the checks and the builds
# side by side and is followed only up to its pins job: about 5 minutes, an estimate until measured. PUBLISH_DEADLINE
# bounds that wait and was sized for the builds alone, so it is the tighter of the two.
FOUNDATION_DEADLINE = 25*60
PUBLISH_DEADLINE = 30*60
APPEAR_DEADLINE = 3*60
# How long the deploy waits, after the pins, for the web build started at dispatch (4.7 s in the one timed deploy).
WEB_DEADLINE = 5*60
# Consecutive failed `gh run list` or `gh run view` polls tolerated before a wait gives up as unobservable: one minute of
# them (each is logged with its kept stderr). One failure ended a ship on 7 Dec 2026 while the publish run it watched
# went on to succeed.
POLL_FAILURES = 60//POLL
# The descriptor of this process's ship lock (main() takes it). deploy() hands it to the deploy, which a SIGTERM leaves
# running: the lock then lasts as long as that does.
LOCK = None


class Failed(Exception):
    def __init__(self, kind, detail='', run_id=None):
        super().__init__(f'{kind}: {detail}' if detail else kind)
        self.kind = kind
        self.run_id = run_id  # the GitHub run a wait gave up on, for the receipt


def utc():
    return time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())


def keep_receipt(finished, kind, document):
    """Write `<finished>-<kind>.json` beside the other receipts: atomically, never over an earlier one."""
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=RECEIPTS, suffix='.tmp') as partial:
        partial.write(json.dumps(document, indent=2) + '\n')
        partial.flush()
        number = 1
        while True:
            name = f'{finished}-{kind}.json' if number == 1 else f'{finished}-{number}-{kind}.json'
            try:
                os.link(partial.name, RECEIPTS/name)  # unlike a rename, refuses an existing file
                return
            except FileExistsError:
                number += 1


def held(path):
    """Whether a process holds an exclusive flock on `path`. An absent file is not held; any other trouble raises."""
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return False
    try:
        fcntl.flock(descriptor, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    finally:
        os.close(descriptor)
    return False


class Receipt:
    """What one ship did and how long each stage took. Names, numbers and error kinds only: never detail text.
    With `progress`, the same is kept in that folder's progress.json while the ship runs, for --status."""

    def __init__(self, skip_publish, progress=None):
        self.skip_publish, self.commit, self.stages = skip_publish, None, []
        self.nothing_to_ship = False
        self.started, self.clock = utc(), time.monotonic()
        self.running, self.written = None, False
        self.folder, self.run_id, self.ended = progress, None, None
        self.document, self.deploys_before = None, None
        self.progress()

    def progress(self):
        """Replace progress.json in one step. A failure to write is reported and changes nothing else."""
        if not self.folder:
            return
        try:
            running = self.running and dict(name=self.running[0], started=self.running[2])
            document = dict(schema_version=1, started=self.started, commit=self.commit, skip_publish=self.skip_publish,
                            run_id=self.run_id, stages=self.stages, running=running, ended=self.ended)
            self.folder.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile('w', dir=self.folder, suffix='.tmp', delete=False) as partial:
                try:
                    partial.write(json.dumps(document) + '\n')
                    partial.flush()
                    os.replace(partial.name, self.folder/'progress.json')
                finally:
                    Path(partial.name).unlink(missing_ok=True)
        except Exception as failure:
            print(f'ship progress not written: {type(failure).__name__}', file=sys.stderr)

    def open(self, name):
        self.running = (name, time.monotonic(), utc())
        self.progress()

    def close(self, run_id=None, error_kind=None):
        if not self.running:  # write() already closed it
            return
        name, started, _ = self.running
        self.running = None
        self.stages.append(dict(name=name, elapsed_ms=round((time.monotonic()-started)*1000), run_id=run_id,
                                error_kind=error_kind))
        self.progress()

    def write(self, error_kind=None):
        """Once, atomically, never over an earlier receipt. A failure to write is reported and changes nothing else."""
        if self.written:
            return
        try:
            if self.running:
                self.close(error_kind=error_kind)
            finished = utc()
            document = dict(schema_version=1, kind='ship', started=self.started, finished=finished,
                            elapsed_ms=round((time.monotonic()-self.clock)*1000), commit=self.commit,
                            skip_publish=self.skip_publish, nothing_to_ship=self.nothing_to_ship,
                            passed=error_kind is None, error_kind=error_kind,
                            stages=self.stages)
            self.document = document
            keep_receipt(finished, 'ship', document)
            self.written = True
            self.ended = dict(finished=finished, passed=error_kind is None, error_kind=error_kind)
            self.progress()
        except Exception as failure:
            print(f'ship receipt not written: {type(failure).__name__}', file=sys.stderr)


def run(argv, check=True):
    """Run a local git/gh command; return stdout. On failure the stderr tail goes to a 0600 file (remote.keep_stderr) and
    only its path is logged: on 7 Dec 2026 a failed `gh run list` left no cause at all."""
    run_id, started = secrets.token_hex(8), time.monotonic()
    result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
    if check and result.returncode:
        step = '_'.join(argv[:2])
        kept = remote.keep_stderr('ship', step, run_id, result.stderr.encode()) if result.stderr else None
        remote.log('ship', step, run_id, started, 'command_failed', kept)
        raise Failed('command_failed', ' '.join(argv[:3]))
    return result.stdout.strip()


def worktrees():
    """Every checkout of this repository, the main one first."""
    listed = run(['git', 'worktree', 'list', '--porcelain']).splitlines()
    return [Path(line.removeprefix('worktree ')) for line in listed if line.startswith('worktree ')]


def shared_folder():
    """The main checkout's receipt folder: where every checkout's ship takes the one lock and reports its progress."""
    common = run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'])
    return Path(common).parent/RECEIPTS.relative_to(ROOT)


def take_lock(folder):
    """The descriptor holding the one ship lock of this Mac until it is closed by every process that has it."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(folder/'ship.lock', os.O_RDWR | os.O_CREAT, 0o600)
    except OSError as failure:
        raise Failed('ship_lock_unreadable', type(failure).__name__)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(descriptor)
        raise Failed('ship_running', 'see: ship.py --status')
    except OSError as failure:
        os.close(descriptor)
        raise Failed('ship_lock_unreadable', type(failure).__name__)
    return descriptor


def measuring_here():
    """Whether a p14 controller on this Mac, in any checkout, holds the lock of its run folder."""
    sys.path.append(str(ROOT/'scripts/performance'))
    import p14_oracle
    roots = worktrees()
    if not roots:
        raise Failed('command_failed', 'git listed no worktree')
    for procedure in p14_oracle.PROCEDURES.values():
        runs = procedure['runs'].relative_to(p14_oracle.ROOT)
        for root in roots:
            try:
                found = list(os.scandir(root/runs))
            except FileNotFoundError:
                continue
            if any(entry.is_dir() and held(Path(entry.path)/'controller.lock') for entry in found):
                return True
    return False


def measuring_on_the_server():
    """Whether a measurement's container runs on the server: a stage outlives its controller, and p13 takes no lock.
    Nor does a build calibration of p14, whose builders carry the national builds' own label."""
    sys.path.append(str(ROOT/'scripts/performance'))
    import build_drill
    import p13_oracle
    import p14_oracle
    script = ''.join(f'docker ps -q --filter label={label}\n' for label in
                     (p14_oracle.LABEL, p13_oracle.LABEL, build_drill.LABEL))
    answer = remote.run(remote.load_target(), f'set -eu\n{script}echo looked\n', 'ship', 'measurement', timeout=60,
                        root=True).split()
    if answer[-1:] != ['looked']:
        raise ValueError('the answer is cut short')
    return len(answer) > 1


def refuse_measurement():
    """Raise when a staging measurement runs, or when that cannot be read. The server is asked only when this Mac is
    quiet."""
    for side, measuring in (('mac', measuring_here), ('server', measuring_on_the_server)):
        try:
            found = measuring()
        except Exception as failure:
            raise Failed('measurement_unknown', f'{side}: {getattr(failure, "kind", type(failure).__name__)}')
        if found:
            raise Failed('measurement_running', side)


def full_sha(ref):
    sha = run(['git', 'rev-parse', '--verify', f'{ref}^{{commit}}'])
    if not SHA.fullmatch(sha):
        raise Failed('bad_sha', ref)
    return sha


def runs(workflow, sha):
    """[{databaseId, status, conclusion, createdAt}] of `workflow` for exactly `sha` (full sha only: gh ignores a short one)."""
    assert SHA.fullmatch(sha), sha
    return json.loads(run(['gh', 'run', 'list', '-w', workflow, '--commit', sha, '-L', '20',
                           '--json', 'databaseId,status,conclusion,createdAt']) or '[]')


# publish-images commits the pins as this author, touching only these paths (.github/workflows/publish-images.yml, the
# `git add` before "Pin Maps images"). foundation-checks does not run on those commits.
PINS_AUTHOR = 'github-actions[bot]@users.noreply.github.com'
PINS_PATHS = ('config/toolchain/stack-images.json', 'config/deploy/national-search.json',
              'config/technology/P02-candidates.json', 'internal/nationaltiles/planetiler_pin.go',
              'internal/nationaltiles/valhalla_pin.go', 'config/toolchain/native-road-sdk.json', 'deploy/Dockerfile.routing',
              'deploy/Dockerfile.discovery')
PINS_WALK = 20


def is_pins_commit(sha):
    email, parent = (run(['git', 'log', '-1', '--format=%ae %P', sha]).split(' ') + [''])[:2]
    paths = run(['git', 'diff-tree', '--no-commit-id', '--name-only', '-r', sha]).splitlines()
    pins = email == PINS_AUTHOR and paths and all(p.startswith('deploy/pins/') or p in PINS_PATHS for p in paths)
    return pins, parent


def tested_base(sha):
    """The newest commit at or below `sha` that is not a publish-images pins commit: the one foundation-checks ran on."""
    for _ in range(PINS_WALK):
        pins, parent = is_pins_commit(sha)
        if not pins:
            return sha
        if not SHA.fullmatch(parent):
            raise Failed('bad_sha', sha)
        sha = parent
    raise Failed('pins_walk_exceeded', sha)


def passed_preflight(sha):
    if not preflight.preflight(sha):
        raise Failed('preflight_failed', sha)


def nothing_to_ship(sha):
    """The live capabilities when the plan proved that a ship of `sha` would change nothing, else None. A plan that
    fails is logged by name and the ship goes on."""
    run_id, started = secrets.token_hex(8), time.monotonic()
    try:
        answer = ship_plan.plan(sha)
        print('\n'.join(answer['lines']), file=sys.stderr, flush=True)
        return answer['capabilities'] if answer['nothing'] is True else None
    except Exception as failure:
        remote.log('ship', 'plan_unanswered', run_id, started, type(failure).__name__)
        return None


def stale_pins(sha):
    """The images whose pin on origin/main was not built from what `sha` holds."""
    inputs, stale = image_inputs.fingerprints(sha, ROOT), []
    for name in sorted(inputs):
        try:
            pin = pins.parse(name, run(['git', 'show', f'origin/main:deploy/pins/{name}.env']))
        except pins.PinError:
            pin = {}
        if pin.get('inputs') != inputs[name]:
            stale.append(name)
    return stale


def fetch_pins(sha):
    """A publish that had nothing to build leaves main where it was, so the pins themselves are judged."""
    run(['git', 'fetch', '-q', 'origin'])
    stale = stale_pins(sha)
    if stale:
        raise Failed('pins_not_committed', 'the pins job succeeded but these pins are not of this commit: ' + ', '.join(stale))


def ensure_foundation(sha, tip, sleep=time.sleep, clock=time.monotonic):
    """foundation-checks no longer runs on a push (it is manual), so start it for `sha` when it has no run. gh can only
    dispatch a branch, so only the tip of main can be started; any older commit must already have its run."""
    old = runs('foundation.yml', sha)
    if any(r['status'] != 'completed' or r['conclusion'] == 'success' for r in old):
        return 'existing'
    if sha != tip:
        raise Failed('foundation_missing', f'{sha}: not the tip of origin/main, so it cannot be started')
    run(['gh', 'workflow', 'run', 'foundation.yml', '--ref', 'main'])
    # wait() reads the newest run: after a failed one, return only once the new run is listed, or it judges the old.
    seen, start = {r['databaseId'] for r in old}, clock()
    while seen and not any(r['databaseId'] not in seen for r in runs('foundation.yml', sha)):
        if clock() - start > APPEAR_DEADLINE:
            raise Failed('foundation_missing', sha)
        sleep(POLL)
    return 'dispatched'


def wait(workflow, sha, deadline, sleep=time.sleep, clock=time.monotonic):
    """Block until the newest `workflow` run for `sha` completes; return its id.
    Raises Failed('<workflow>_missing'|'<workflow>_timeout'|'<workflow>_failed'|'<workflow>_unobservable')."""
    name = workflow.split('.')[0].replace('-', '_')
    start, failures = clock(), 0
    while True:
        try:
            found = runs(workflow, sha)
        except Failed as failure:
            failures += 1
            if failure.kind != 'command_failed' or failures > POLL_FAILURES:
                raise Failed(f'{name}_unobservable', f'{failures} failed polls') from failure
            sleep(POLL)
            continue
        failures = 0
        found.sort(key=lambda r: r['createdAt'])
        if found and found[-1]['status'] == 'completed':
            if found[-1]['conclusion'] != 'success':
                raise Failed(f'{name}_failed', str(found[-1]['databaseId']), found[-1]['databaseId'])
            return found[-1]['databaseId']
        elapsed = clock() - start
        if not found and elapsed > APPEAR_DEADLINE:
            raise Failed(f'{name}_missing', sha)
        if elapsed > deadline:
            run_id = found[-1]['databaseId'] if found else None
            raise Failed(f'{name}_timeout', str(run_id) if found else sha, run_id)
        sleep(POLL)


def view(run_id):
    """{status, conclusion, jobs} of one run. A job is {name, status, conclusion ('' while running), completedAt, ...}."""
    return json.loads(run(['gh', 'run', 'view', str(run_id), '--json', 'status,conclusion,jobs']))


def pins_passed(jobs):
    """`pins` needs every check and every planned build, so its success proves them all."""
    return any(job['name'] == 'pins' and job['conclusion'] == 'success' for job in jobs)


def dispatch(sha):
    """Start publish-images for exactly `sha` and return the ID of that run, read from the URL gh prints."""
    printed = run(['gh', 'workflow', 'run', 'publish-images.yml', '--ref', 'main', '-f', f'commit={sha}'])
    found = RUN_URL.search(printed)
    if not found:
        raise Failed('publish_images_missing', sha)
    run_id = int(found.group(1))
    # ship_public.py follows the same run to know when it may close the public window.
    print(json.dumps({'operation': 'ship', 'stage': 'publish_run', 'github_run_id': run_id}), flush=True)
    return run_id


def cancel(run_id):
    """A cancel that fails is logged by run() and never replaces the failure that led to it."""
    try:
        run(['gh', 'run', 'cancel', str(run_id)])
    except Failed:
        pass


def follow(run_id, sleep=time.sleep, clock=time.monotonic):
    """Block until the `pins` job of publish run `run_id` succeeds; return the ID. The jobs after it are not waited for.
    A failed or cancelled job, a run that ends without pins, and the deadline cancel the run and raise
    Failed('publish_images_failed'|'publish_images_timeout'). A run that cannot be read is left alone. One that GitHub
    accepted and gave no job within APPEAR_DEADLINE is lost: Failed('publish_images_not_started')."""
    start, failures = clock(), 0
    while True:
        try:
            seen = view(run_id)
        except Failed as failure:
            failures += 1
            if failure.kind != 'command_failed' or failures > POLL_FAILURES:
                raise Failed('publish_images_unobservable', f'{failures} failed polls', run_id) from failure
            sleep(POLL)
            continue
        failures = 0
        jobs = seen['jobs']
        if pins_passed(jobs):
            return run_id
        failed = sorted((j for j in jobs if j['status'] == 'completed' and j['conclusion'] not in ('success', 'skipped')),
                        key=lambda j: j['completedAt'])
        skipped = any(j['name'] == 'pins' and j['conclusion'] == 'skipped' for j in jobs)
        if failed or skipped or seen['status'] == 'completed':
            cancel(run_id)
            raise Failed('publish_images_failed', f"{failed[0]['name'] if failed else 'pins'} in run {run_id}", run_id)
        if not jobs and seen['status'] == 'queued' and clock() - start > APPEAR_DEADLINE:
            cancel(run_id)
            raise Failed('publish_images_not_started', str(run_id), run_id)
        if clock() - start > PUBLISH_DEADLINE:
            cancel(run_id)
            raise Failed('publish_images_timeout', str(run_id), run_id)
        sleep(POLL)


def start_web(sha):
    """Fast-forward to `sha` and start its web build beside the publish run. None when either could not be done."""
    try:
        run(['git', 'merge', '--ff-only', '-q', sha])
        # ship_public.py reads our output until it closes, so the child holds none of it. Its own process group, so
        # that ending a late build ends vite with it.
        return subprocess.Popen([sys.executable, 'scripts/deploy/stack.py', 'web'], cwd=ROOT, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except (Failed, OSError):
        return None


def finish_web(child):
    """Wait for the web build. On return or on Failed nothing is left writing the folder the deploy builds into."""
    if child is None:
        raise Failed('web_build_unstarted')
    try:
        code = child.wait(WEB_DEADLINE)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(child.pid, signal.SIGKILL)
        child.wait()
        (stack.RUNTIME/'web.inputs').unlink(missing_ok=True)  # a half-written build must never look current
        raise Failed('web_build_timeout')
    if code:
        raise Failed('web_build_failed', f'stack.py exit {code}')


def proven_checks(sha, tip):
    """The ID of the run that proves the checks passed for `sha`: a publish-images run of it whose pins job succeeded
    (the run as a whole may have failed later, in cleanup), else a passed foundation-checks run, started if need be."""
    for found in sorted(runs('publish-images.yml', sha), key=lambda r: r['createdAt'], reverse=True):
        if pins_passed(view(found['databaseId'])['jobs']):
            return found['databaseId']
    ensure_foundation(sha, tip)
    return wait('foundation.yml', sha, FOUNDATION_DEADLINE)


# Cloudflare answers Python's default `Python-urllib/x.y` user agent with 403 (observed 6 December 2026, after a
# deploy that passed every check); a named client is served.
USER_AGENT = 'maps-ship/1'


def fetch_capabilities(url=CAPABILITIES):
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    try:
        return urllib.request.urlopen(request, timeout=30).read()
    except urllib.error.HTTPError as error:
        raise Failed('capabilities_http', str(error.code))
    except (urllib.error.URLError, TimeoutError):
        raise Failed('capabilities_unreachable')


def capabilities(fetch=fetch_capabilities):
    features = json.loads(fetch(CAPABILITIES)).get('features') or {}
    missing = [name for name in REQUIRED if not (features.get(name) or {}).get('available')]
    if missing:
        raise Failed('capability_unavailable', ','.join(missing))
    return features


def deploy_receipts():
    return {path.name for path in DEPLOYS.glob('*-deploy.json')}


def deployed_kind(before):
    """no-change, app-only or other: what the one deploy receipt written since `before` says changed, judged by the same
    rule as the phase 5 checks."""
    written = deploy_receipts() - before
    if len(written) != 1:
        raise LookupError('not one new deploy receipt')
    sys.path.append(str(ROOT/'scripts/testing'))
    import pipeline_checks
    services = pipeline_checks.compose_services(types.SimpleNamespace(root=ROOT))
    document = json.loads((DEPLOYS/written.pop()).read_text())
    return pipeline_checks.deploy_kind(document, services, pipeline_checks.rollout(document, services))


def over_budget(receipt):
    """One line for each budget the ship went over, judged on the times its receipt holds."""
    budgets = json.loads(BUDGETS.read_text())
    if not isinstance(budgets, dict) or sorted(budgets) != sorted(BUDGET_NAMES) or \
            any(type(value) is not int or value <= 0 for value in budgets.values()):
        raise ValueError('not the budgets')
    took = {s['name']: s['elapsed_ms'] for s in receipt.document['stages']}
    lines = []

    def judge(label, milliseconds, budget):
        if milliseconds > budgets[budget]*1000:
            lines.append(f'over budget: {label} {milliseconds/1000:.0f} s, budget {budgets[budget]} s')
    if 'foundation' in took:
        judge('checks', took['foundation'], 'checks_seconds')
    if 'publish' in took:
        judge('dispatch to pins', took['dispatch'] + took['publish'], 'dispatch_to_pins_seconds')
    if took.get('deploy', 0) > budgets['app_only_deploy_seconds']*1000:  # only then does its kind matter
        try:
            if deployed_kind(receipt.deploys_before) == 'app-only':
                judge('app-only deploy', took['deploy'], 'app_only_deploy_seconds')
        except Exception as failure:  # a failed deploy's receipt cannot say what kind it was
            lines.append(f'app-only deploy budget not checked: {type(failure).__name__}')
    judge('whole ship', receipt.document['elapsed_ms'], 'whole_ship_seconds')
    return lines


def warn_over_budget(receipt):
    """Print what over_budget() found. It never raises, so a ship ends as it would have."""
    try:
        for line in over_budget(receipt):
            print(line, file=sys.stderr)
    except Exception as failure:
        print(f'budgets not checked: {type(failure).__name__}', file=sys.stderr)


def follow_or_repeat(run_id, sha):
    """follow(run_id), and once more with a new run when GitHub never started this one. Returns the ID that passed.
    29 December 2026: runs 52440883468 and 52448731551 were lost so; a second dispatch started at once both times."""
    try:
        return follow(run_id)
    except Failed as failure:
        if failure.kind != 'publish_images_not_started':
            raise
        return follow(dispatch(sha))


def stage(receipt, name, fn, *args, waits=False):
    """Run one timed stage. `waits`: fn waits for a GitHub run and returns its ID."""
    run_id, started = secrets.token_hex(8), time.monotonic()
    receipt.open(name)
    try:
        value = fn(*args)
    except Failed as failure:
        receipt.close(failure.run_id, failure.kind)
        remote.log('ship', name, run_id, started, failure.kind)
        raise
    except BaseException as failure:
        receipt.close(error_kind=type(failure).__name__)
        raise
    receipt.close(value if waits else None)
    remote.log('ship', name, run_id, started)
    return value


def deploy():
    refuse_measurement()  # again: one can have started during the publish
    result = subprocess.run([sys.executable, 'scripts/deploy/stack.py', 'deploy'], cwd=ROOT,
                            pass_fds=() if LOCK is None else (LOCK,))
    if result.returncode:
        raise Failed('deploy_failed', f'stack.py exit {result.returncode}')


def ship(skip_publish, receipt=None):
    receipt = receipt or Receipt(skip_publish)
    refuse_measurement()
    stage(receipt, 'fetch', run, ['git', 'fetch', '-q', 'origin'])
    if subprocess.run(['git', 'merge-base', '--is-ancestor', 'HEAD', 'origin/main'], cwd=ROOT).returncode:
        raise Failed('local_ahead_of_origin', 'push first: publish-images builds origin/main only')
    sha = receipt.commit = full_sha('origin/main')
    nothing = stage(receipt, 'plan', nothing_to_ship, sha)
    receipt.nothing_to_ship = nothing is not None
    if nothing is not None:
        return nothing
    stage(receipt, 'preflight', passed_preflight, sha)
    if skip_publish:
        # 7 Dec 2026: a --skip-publish deploy shipped 55db62a5d, whose foundation run would have failed the repository
        # guard; nothing had run it. Deploying now needs the checks to have passed on the newest non-pins commit.
        stage(receipt, 'foundation', proven_checks, tested_base(sha), sha, waits=True)
    else:
        run_id = receipt.run_id = stage(receipt, 'dispatch', dispatch, sha)
        web = start_web(sha)
        # a failed publish neither waits for the build nor ends it
        receipt.run_id = stage(receipt, 'publish', follow_or_repeat, run_id, sha, waits=True)
        try:
            stage(receipt, 'web_build', finish_web, web)
        except Failed:
            pass  # stage() logged it; the deploy builds a web app that is not current and reports its own failure
        stage(receipt, 'fetch_pins', fetch_pins, sha)
    stage(receipt, 'fast_forward', run, ['git', 'merge', '--ff-only', '-q', 'origin/main'])
    receipt.deploys_before = deploy_receipts()
    stage(receipt, 'deploy', deploy)
    # The vulnerability scan runs monthly, never after a ship (user, 23 and 29 December 2026); by hand: gh workflow run supply-chain.yml --ref main
    return stage(receipt, 'capabilities', capabilities)


def seconds_since(stamp):
    return max(0, round(time.time() - calendar.timegm(time.strptime(stamp, '%Y%m%dT%H%M%SZ'))))


def stage_line(stages):
    return ', '.join(f"{s['name']} {s['seconds']:.0f} s" + (f" ({s['error_kind']})" if s['error_kind'] else '')
                     for s in stages) or 'none'


def status_lines():
    """What --status prints. Reads only: no network, nothing written, nothing waited for."""
    import pipeline_report
    folder = shared_folder()
    running = held(folder/'ship.lock')
    try:
        progress = json.loads((folder/'progress.json').read_text())
        finished = [dict(name=s['name'], seconds=s['elapsed_ms']/1000, error_kind=s['error_kind'])
                    for s in progress['stages']]
        now = progress['running']
        where = now['name'] if now else finished[-1]['name'] if finished else 'start'
        ran = seconds_since(now['started']) if now else None
        ended, started, commit = progress['ended'], progress['started'], (progress['commit'] or 'unknown')[:12]
        run_id = progress['run_id']
    except FileNotFoundError:
        progress, unreadable = None, False
    except (OSError, ValueError, KeyError, TypeError):
        progress, unreadable = None, True
    else:
        unreadable = False
    if running:
        if progress is None:
            return ['a ship is running; its progress cannot be read' if unreadable else
                    'a ship is running; it has not reported progress']
        if ended:
            return [f"the ship of {commit} ended ({ended['error_kind'] or 'passed'}) in stage {where}, but a process it "
                    'started still holds the lock (its deploy)', f'finished stages: {stage_line(finished)}']
        lines = [f'a ship of {commit} is running' + (' (skip publish)' if progress['skip_publish'] else ''),
                 f'stage: {where}, {ran} s in it' if now else f'between stages, after {where}']
        if run_id:
            lines.append(f'run ID: {run_id}')
        return [*lines, f'finished stages: {stage_line(finished)}']
    receipts = []
    for root in worktrees():
        receipts += pipeline_report.read_receipts(root/RECEIPTS.relative_to(ROOT), '*-ship.json',
                                                  pipeline_report.read_ship)[0]
    last = max(receipts, key=lambda r: r['_'], default=None)
    lines = ['progress.json cannot be read'] if unreadable else []
    if progress and (last is None or last['started'] < started):
        if not ended:
            return [f'the ship of {commit} ended without a receipt in stage {where}',
                    f'finished stages: {stage_line(finished)}']
        # Its receipt went with the checkout that held it.
        return [f"last ship: {commit}, {ended['error_kind'] or 'passed'}, finished {ended['finished']}",
                f'stages: {stage_line(finished)}']
    if last is None:
        return [*lines, 'no ship is recorded']
    result = 'nothing to ship' if last['passed'] and last['nothing_to_ship'] else \
        'passed' if last['passed'] else last['error_kind']
    return [*lines, f"last ship: {(last['commit'] or 'unknown')[:12]}, {result}, started {last['started']}, "
            f"{last['seconds']:.0f} s", f"stages: {stage_line(last['stages'])}"]


def main():
    global LOCK
    parser = argparse.ArgumentParser(
        description=__doc__.split('\n\n')[0],
        epilog='Refuses while a staging measurement runs (p13, p14). Browser measurements (scripts/testing/'
               'ux_baseline.mjs) hold no lock and are not seen: do not ship while one runs.')
    parser.add_argument('--skip-publish', action='store_true')
    only = parser.add_mutually_exclusive_group()
    only.add_argument('--plan', action='store_true', help='print what a ship would do; start and change nothing')
    only.add_argument('--status', action='store_true', help='print what the running or last ship does or did')
    args = parser.parse_args()
    if args.status:
        try:
            print('\n'.join(status_lines()))
        except (Failed, OSError) as failure:
            print(f'ship status unreadable: {getattr(failure, "kind", type(failure).__name__)}', file=sys.stderr)
            return 1
        return 0
    if args.plan:
        try:
            run(['git', 'fetch', '-q', 'origin'])
            answer = ship_plan.plan(full_sha('origin/main'), full=True)
        except Failed as failure:
            print(f'ship plan failed: {failure}', file=sys.stderr)
            return 1
        print('\n'.join(answer['lines']))
        return 0 if answer['answered'] else 1
    try:
        folder = shared_folder()
        LOCK = take_lock(folder)
    except Failed as failure:  # not a ship: it leaves no receipt and no progress over the running one's
        print(f'ship failed: {failure}', file=sys.stderr)
        return 1
    receipt = Receipt(args.skip_publish, progress=folder)

    def terminated(number, _frame):
        # Written here, not by raising: an exception would make subprocess.run kill a deploy that is under way.
        receipt.write('Terminated')
        signal.signal(number, signal.SIG_DFL)
        os.kill(os.getpid(), number)
    previous = signal.signal(signal.SIGTERM, terminated)
    error_kind = None
    try:
        doc = ship(args.skip_publish, receipt)
    except Failed as failure:
        error_kind = failure.kind
        print(f'ship failed: {failure}', file=sys.stderr)
        return 1
    except BaseException as failure:
        error_kind = type(failure).__name__
        raise
    finally:
        receipt.write(error_kind)
        warn_over_budget(receipt)
        signal.signal(signal.SIGTERM, previous)
        os.close(LOCK)
        LOCK = None
    print(json.dumps({name: feature.get('available') for name, feature in sorted(doc.items())}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
