#!/usr/bin/env python3
"""The 41-minute Valhalla test on Oracle staging: does closing two busy connections still make the engine stall or jump?

    caffeinate -i python3 scripts/performance/valhalla_burst.py --user-approved "<the user's words, date>"
    python3 scripts/performance/valhalla_burst.py --collect RUN_ID     # after a run whose results were left on the server

It puts load on the live site, so it needs the user's own yes for this run; without --user-approved it exits before
contacting the server. 115,000 small /locate requests at 50 a second go straight to the engine (valhalla_burst_vm.py, on
the server), then the connections close and it watches for 2 minutes. Visitors' directions may be slower meanwhile.

It stops at once when: the engine passes 2,304 MiB, its limit is hit, any service restarts or stops, a request fails,
directions fail or take over 3 s, the server has under 4 GiB of memory (or 5 GiB of disk) left, a reading is missing, 45
minutes pass, or this controller has not been heard for 60 s. Every way it ends, the sending ends and the run folder is
removed; if the results cannot be fetched they stay for --collect, and the folder removes itself after 6 hours.
Results: evidence/P14/P14-T007/valhalla-burst/<run>/ (Git-ignored). What each verdict decides:
execution/maps-priority/p14-t007-oracle/HANDOVER.md. Exit 0 only for fix_holds.
"""
import argparse
import json
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/performance'), str(ROOT/'scripts/deploy')]
import oracle_load as load  # noqa: E402
import remote  # noqa: E402

OUT = ROOT/'evidence/P14/P14-T007/valhalla-burst'
VM_ROOT = '/opt/maps/p14-t007/burst'
FILES = ('valhalla_burst_vm.py', 'stress_guard.py')
SPEC = dict(requests=115_000, connections=2, rate=50, idle_seconds=120, tick_seconds=1, probe_seconds=10, hard_seconds=2700)
POLL_SECONDS, GIVE_UP_SECONDS, KEEP_SECONDS = 15, 600, 6*3600
# Fixed before any run. Scaled from the unfixed engine on the Mac (505,000 requests: 409 MiB and 3.4 s), 115,000 should
# cost about 90 MiB and 0.8 s; the live engine's own swings reach 40 MiB. Freed memory can hide the jump, not the wait.
HOLDS, SEEN = dict(jump_mib=40, first_answer_seconds=0.25), dict(jump_mib=80, first_answer_seconds=0.5)
BURST_STOPS = {'directions_slow', 'memory_above_2304_mib', 'limit_hit'}

WRAPPER = f'''cd "$1" || exit 1
python3 valhalla_burst_vm.py "$1" > /dev/null 2>&1 &
echo $! > pid
wait
end=$(( $(date +%s) + ${{2:-{KEEP_SECONDS}}} ))
while [ -d "$1" ] && [ "$(date +%s)" -lt "$end" ]; do sleep 5; done
rm -rf "$1"
'''


def launch(folder):
    return f'touch {folder}/heartbeat && setsid -f sh {folder}/run.sh {folder} > /dev/null 2>&1 < /dev/null'


def heartbeat(folder):
    """Say the controller is here, and read how the run is going."""
    return f'''set -e
touch {folder}/heartbeat
alive=false; if [ ! -e {folder}/pid ] || kill -0 "$(cat {folder}/pid)" 2>/dev/null; then alive=true; fi
if [ -e {folder}/status.json ]; then cat {folder}/status.json; else echo '{{"state": "starting"}}'; fi
echo; echo "{{\\"alive\\": $alive}}"
'''


def verify(folder):
    return f'''for i in $(seq 10); do
  if [ ! -e {folder} ] && ! pgrep -f "valhalla_burst_vm.py {folder}" > /dev/null; then exit 0; fi
  sleep 1
done
exit 1
'''


def judge(result):
    """fix_holds, burst_seen, unclear, or stopped_early (which answers nothing about the fix)."""
    stopped, facts = result.get('stopped') or [], {k: result.get(k) for k in HOLDS}
    if stopped:
        verdict = 'burst_seen' if result.get('phase') == 'closing' and BURST_STOPS & set(stopped) else 'stopped_early'
    elif result.get('phase') != 'done' or result.get('sent') != SPEC['requests'] or None in facts.values():
        verdict = 'stopped_early'
    elif any(facts[k] >= SEEN[k] for k in SEEN):
        verdict = 'burst_seen'
    else:
        verdict = 'fix_holds' if all(facts[k] < HOLDS[k] for k in HOLDS) else 'unclear'
    return dict(result, verdict=verdict)


def kind(error):
    """A finite name for an error. Its text can hold the server's address, so it is never shown."""
    return 'interrupted' if isinstance(error, KeyboardInterrupt) else getattr(error, 'kind', None) or type(error).__name__


def wait(run, sleep, clock):
    """Poll until the sender ends. Each poll is the heartbeat. Returns an error kind or None."""
    began = heard = clock()
    while clock() - began < SPEC['hard_seconds'] + 300:
        try:
            lines = [json.loads(line) for line in run.sh(heartbeat(run.dir), 'heartbeat', timeout=20).splitlines() if line.strip()]
            status, heard = {k: v for line in lines for k, v in line.items()}, clock()
            print(json.dumps(status, sort_keys=True), flush=True)
            if status['state'] == 'ended':
                return None
            if not status['alive']:
                return 'sender_died'
        except Exception as error:
            print(json.dumps(dict(state='no_contact', error_kind=kind(error))), flush=True)
            if clock() - heard > GIVE_UP_SECONDS:
                return 'contact_lost'
        sleep(POLL_SECONDS)
    return 'did_not_end'


def collect(run, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ('result.json', 'samples.jsonl'):
        data = run.fetch(name, 'burst', missing_ok=True)
        if data is not None:
            (out/name).write_bytes(data)


def finish(run, out, error, approval):
    """Fetch, then remove the run folder. What could not be fetched is left for --collect."""
    cleanup = 'removed'
    try:
        if error == 'contact_lost':
            raise RuntimeError
        collect(run, out)
    except Exception:
        error, cleanup = error or 'fetch_failed', 'left_for_collect'
        print(f'Results are still on the server for up to 6 hours: python3 scripts/performance/valhalla_burst.py --collect {run.id}', flush=True)
    else:
        try:
            run.remove()
            run.sh(verify(run.dir), 'verify_removed', timeout=60)
        except Exception:
            cleanup = 'not_confirmed'
    path = out/'result.json'
    result = judge(json.loads(path.read_text()) if path.exists() else {})
    result.update(run_id=run.id, error_kind=error, cleanup=cleanup, user_approval=approval, holds=HOLDS, seen=SEEN)
    out.mkdir(parents=True, exist_ok=True)
    (out/'verdict.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result, indent=2, sort_keys=True), flush=True)
    return result


def drive(run, out, approval, sleep=time.sleep, clock=time.monotonic):
    """Start the sender, stay in contact, and clean up however it ends."""
    error = None
    try:
        files = {name: (ROOT/'scripts/performance'/name, 0o400) for name in FILES}
        run.upload({**files, 'run.sh': (WRAPPER.encode(), 0o400), 'spec.json': (json.dumps(dict(SPEC, host=load.public_hostname())).encode(), 0o400)}, 'burst')
        run.sh(launch(run.dir), 'launch', timeout=60)
        error = wait(run, sleep, clock)
    except (Exception, KeyboardInterrupt) as caught:
        error = kind(caught)
        try:
            run.sh(f'touch {run.dir}/stop', 'stop', timeout=30)
            wait(run, sleep, clock)
        except (Exception, KeyboardInterrupt):
            pass  # the sender stops by itself without a heartbeat, or when its folder goes
    return finish(run, out, error, approval)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--user-approved', metavar='WORDS', default='', help="the user's own yes to this run, with its date; recorded with the result")
    parser.add_argument('--collect', metavar='RUN_ID', help='fetch and remove a finished run left on the server; sends no load')
    args = parser.parse_args(argv)
    if not args.collect and not args.user_approved.strip():
        print('Refused: this puts load on the live site and needs the user\'s own yes. Pass --user-approved "<their words, date>".', file=sys.stderr)
        return 2
    if args.collect and not (args.collect.isalnum() and args.collect.isascii()):
        print('Refused: that is not a run id.', file=sys.stderr)
        return 2

    def interrupted(*_):
        raise KeyboardInterrupt
    for name in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(name, interrupted)
    try:
        run = load.Run(args.collect or load.stamp(), VM_ROOT, 'valhalla_burst', 'maps.valhalla-burst')
        if args.collect:
            result = finish(run, OUT/run.id, None, None)
        else:
            result = drive(run, OUT/run.id, args.user_approved.strip())
    except (Exception, KeyboardInterrupt) as error:
        print(json.dumps(dict(error_kind=kind(error))), file=sys.stderr)
        return 1
    return 0 if result['verdict'] == 'fix_holds' and result['cleanup'] == 'removed' and not result['error_kind'] else 1


if __name__ == '__main__':
    sys.exit(main())
