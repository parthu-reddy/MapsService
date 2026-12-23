#!/usr/bin/env python3
"""Ship main to staging in one bounded, logged command: run the local preflight (preflight.py) on the exact commit,
dispatch publish-images for that commit, follow that one run until its `pins` job succeeds (the checks run inside it and
`pins` needs all of them), fast-forward to the pins commit it writes, run `stack.py deploy`, then read the live
capabilities. The first failed job cancels the run. A failed preflight stops the ship before anything is started on GitHub.
The web app is built by `stack.py web` while the publish run works; if that fails, the deploy builds it itself.
A ship that ship_plan.py proves would change nothing ends after the fetch.

    python3 scripts/deploy/ship.py                 # ship origin/main
    python3 scripts/deploy/ship.py --plan          # say what a ship would build, restart and carry; change nothing
    python3 scripts/deploy/ship.py --skip-publish  # pins already current: no publish, but the checks must have passed

On 5 December 2026 a hand-written shell chain looked up the foundation run with `gh run list -c <short sha>`. gh matches
only the full 40-hex sha, the lookup returned nothing forever and the chain waited four hours with no output. Here every
commit is resolved to its full sha first, every wait has a deadline, and each stage logs one structured line
(operation, stage, run_id, elapsed_ms, error_kind) and fails with a named error_kind instead of waiting silently.
Every ship, however it ends, leaves a receipt of its stages under evidence/deploy/oracle-staging/ship/.
"""
import argparse
import contextlib
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import time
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
CAPABILITIES = 'https://maps.labouffe.in/api/v1/capabilities'
# Live capabilities a healthy staging deploy reports today. map/editing/terrain stay false until release admin, private
# areas/routing and terrain are composed on staging (see the Oracle staging README gap list).
REQUIRED = ('postal', 'routing', 'search')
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


class Receipt:
    """What one ship did and how long each stage took. Names, numbers and error kinds only: never detail text."""

    def __init__(self, skip_publish):
        self.skip_publish, self.commit, self.stages = skip_publish, None, []
        self.nothing_to_ship = False
        self.started, self.clock = utc(), time.monotonic()
        self.running, self.written = None, False

    def open(self, name):
        self.running = (name, time.monotonic())

    def close(self, run_id=None, error_kind=None):
        if not self.running:  # write() already closed it
            return
        name, started = self.running
        self.running = None
        self.stages.append(dict(name=name, elapsed_ms=round((time.monotonic()-started)*1000), run_id=run_id,
                                error_kind=error_kind))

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
            keep_receipt(finished, 'ship', document)
            self.written = True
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
    Failed('publish_images_failed'|'publish_images_timeout'). A run that cannot be read is left alone."""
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
    result = subprocess.run([sys.executable, 'scripts/deploy/stack.py', 'deploy'], cwd=ROOT)
    if result.returncode:
        raise Failed('deploy_failed', f'stack.py exit {result.returncode}')


def ship(skip_publish, receipt=None):
    receipt = receipt or Receipt(skip_publish)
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
        run_id = stage(receipt, 'dispatch', dispatch, sha)
        web = start_web(sha)
        stage(receipt, 'publish', follow, run_id, waits=True)  # a failed publish neither waits for the build nor ends it
        try:
            stage(receipt, 'web_build', finish_web, web)
        except Failed:
            pass  # stage() logged it; the deploy builds a web app that is not current and reports its own failure
        stage(receipt, 'fetch_pins', fetch_pins, sha)
    stage(receipt, 'fast_forward', run, ['git', 'merge', '--ff-only', '-q', 'origin/main'])
    stage(receipt, 'deploy', deploy)
    # The vulnerability scan is on hold (user, 23 December 2026); start it by hand: gh workflow run supply-chain.yml --ref main
    return stage(receipt, 'capabilities', capabilities)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--skip-publish', action='store_true')
    parser.add_argument('--plan', action='store_true', help='print what a ship would do; start and change nothing')
    args = parser.parse_args()
    if args.plan:
        try:
            run(['git', 'fetch', '-q', 'origin'])
            answer = ship_plan.plan(full_sha('origin/main'), full=True)
        except Failed as failure:
            print(f'ship plan failed: {failure}', file=sys.stderr)
            return 1
        print('\n'.join(answer['lines']))
        return 0 if answer['answered'] else 1
    receipt = Receipt(args.skip_publish)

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
        signal.signal(signal.SIGTERM, previous)
    print(json.dumps({name: feature.get('available') for name, feature in sorted(doc.items())}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
