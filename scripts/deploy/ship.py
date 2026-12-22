#!/usr/bin/env python3
"""Ship main to staging in one bounded, logged command: wait for foundation-checks on the exact commit, dispatch
publish-images, fast-forward to the pins commit it writes, run `stack.py deploy`, then read the live capabilities.

    python3 scripts/deploy/ship.py                 # ship origin/main
    python3 scripts/deploy/ship.py --skip-publish  # pins already current: no publish, but foundation must still pass

On 5 December 2026 a hand-written shell chain looked up the foundation run with `gh run list -c <short sha>`. gh matches
only the full 40-hex sha, the lookup returned nothing forever and the chain waited four hours with no output. Here every
commit is resolved to its full sha first, every wait has a deadline, and each stage logs one structured line
(operation, stage, run_id, elapsed_ms, error_kind) and fails with a named error_kind instead of waiting silently.
"""
import argparse
import json
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile('[0-9a-f]{40}')
CAPABILITIES = 'https://maps.labouffe.in/api/v1/capabilities'
# Live capabilities a healthy staging deploy reports today. map/editing/terrain stay false until release admin, private
# areas/routing and terrain are composed on staging (see the Oracle staging README gap list).
REQUIRED = ('postal', 'routing', 'search')
POLL = 20
# Measured: foundation-checks 6-8 min, publish-images 6.5-7 min (runs of 5 December 2026). Deadlines are ~3x that.
FOUNDATION_DEADLINE = 25*60
PUBLISH_DEADLINE = 30*60
APPEAR_DEADLINE = 3*60
# Consecutive failed `gh run list` polls tolerated before a wait gives up as unobservable (each is logged with its kept
# stderr). One failure ended a ship on 7 Dec 2026 while the publish run it watched went on to succeed.
POLL_FAILURES = 3


class Failed(Exception):
    def __init__(self, kind, detail=''):
        super().__init__(f'{kind}: {detail}' if detail else kind)
        self.kind = kind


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


def wait(workflow, sha, deadline, after=None, sleep=time.sleep, clock=time.monotonic):
    """Block until the newest `workflow` run for `sha` (created after `after`, an ISO time) completes; return its id.
    Raises Failed('<workflow>_missing'|'<workflow>_timeout'|'<workflow>_failed'|'<workflow>_unobservable')."""
    name = workflow.split('.')[0].replace('-', '_')
    start, failures = clock(), 0
    while True:
        try:
            listed = runs(workflow, sha)
        except Failed as failure:
            failures += 1
            if failure.kind != 'command_failed' or failures > POLL_FAILURES:
                raise Failed(f'{name}_unobservable', f'{failures} failed polls') from failure
            sleep(POLL)
            continue
        failures = 0
        found = [r for r in listed if after is None or r['createdAt'] > after]
        found.sort(key=lambda r: r['createdAt'])
        if found and found[-1]['status'] == 'completed':
            if found[-1]['conclusion'] != 'success':
                raise Failed(f'{name}_failed', str(found[-1]['databaseId']))
            return found[-1]['databaseId']
        elapsed = clock() - start
        if not found and elapsed > APPEAR_DEADLINE:
            raise Failed(f'{name}_missing', sha)
        if elapsed > deadline:
            raise Failed(f'{name}_timeout', str(found[-1]['databaseId']) if found else sha)
        sleep(POLL)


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


def stage(name, fn, *args):
    run_id, started = secrets.token_hex(8), time.monotonic()
    try:
        value = fn(*args)
    except Failed as failure:
        remote.log('ship', name, run_id, started, failure.kind)
        raise
    remote.log('ship', name, run_id, started)
    return value


def ship(skip_publish):
    run(['git', 'fetch', '-q', 'origin'])
    if subprocess.run(['git', 'merge-base', '--is-ancestor', 'HEAD', 'origin/main'], cwd=ROOT).returncode:
        raise Failed('local_ahead_of_origin', 'push first: publish-images builds origin/main only')
    sha = full_sha('origin/main')
    if skip_publish:
        # 7 Dec 2026: a --skip-publish deploy shipped 55db62a5d, whose foundation run would have failed the repository
        # guard; nothing had run it. Deploying now needs foundation to pass on the newest non-pins commit.
        tested = tested_base(sha)
        stage('foundation_run', ensure_foundation, tested, sha)
        stage('foundation', wait, 'foundation.yml', tested, FOUNDATION_DEADLINE)
    else:
        stage('foundation_run', ensure_foundation, sha, sha)
        stage('foundation', wait, 'foundation.yml', sha, FOUNDATION_DEADLINE)
        dispatched = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time()-5))
        stage('dispatch', run, ['gh', 'workflow', 'run', 'publish-images.yml', '--ref', 'main'])
        stage('publish', wait, 'publish-images.yml', sha, PUBLISH_DEADLINE, dispatched)
        run(['git', 'fetch', '-q', 'origin'])
        if full_sha('origin/main') == sha:
            raise Failed('pins_not_committed', 'publish-images succeeded but origin/main did not move')
        # The vulnerability scan used to follow every publish by itself; it is manual now, so ship starts it here, at the
        # same moment. A scan that cannot be started never blocks a deploy: the failure is logged by stage().
        try:
            stage('supply_chain_scan', run, ['gh', 'workflow', 'run', 'supply-chain.yml', '--ref', 'main'])
        except Failed:
            pass
    stage('fast_forward', run, ['git', 'merge', '--ff-only', '-q', 'origin/main'])
    deploy = subprocess.run([sys.executable, 'scripts/deploy/stack.py', 'deploy'], cwd=ROOT)
    if deploy.returncode:
        raise Failed('deploy_failed', f'stack.py exit {deploy.returncode}')
    return stage('capabilities', capabilities)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--skip-publish', action='store_true')
    args = parser.parse_args()
    try:
        doc = ship(args.skip_publish)
    except Failed as failure:
        print(f'ship failed: {failure}', file=sys.stderr)
        return 1
    print(json.dumps({name: feature.get('available') for name, feature in sorted(doc.items())}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
