#!/usr/bin/env python3
"""Front-door admission checkpoint for a P14-T006 run (Phase3_ShipAndRerun/validation.md).

    python3 execution/maps-priority/p14-t006-oracle/front-door-admission/check_run.py RUN [--scaled]

Reads the run's response rows, prints one JSON object, and exits 1 when a checkpoint fails. These are internal
checkpoints for the front door. The frozen gates are judged only by record.py, whose verdict this script reports and
never re-derives."""
import gzip, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUNS = ROOT/'evidence/P14/P14-T006/generator-runs'
PROXY_CODES = {'PROXY_TILE_BUSY', 'PROXY_SESSION_BUSY', 'PROXY_API_BUSY'}
QUIET, OVERLOAD = {0, 1, 5}, {2, 3, 4}  # warm-up, baseline, recovery; 1.5x, 2x, 2.5x
REFUSAL_P95_MS = 300
TILES_BOUND = 96 + 96


def nearest_rank(values, q):
    v = sorted(values)
    return v[max(0, min(len(v) - 1, int(round(q * len(v) + 0.5)) - 1))] if v else None


def main(run, *flags):
    scaled = '--scaled' in flags
    folder = RUNS/run
    prefix = 'bounded' if scaled else 'stress'
    refusals, explicit_quiet, events, codes = {}, 0, [], {}
    for path in sorted(folder.glob(f'{prefix}-*-responses.jsonl.gz')):
        with gzip.open(path, 'rt') as rows:
            for line in rows:
                r = json.loads(line)
                if r.get('unsent') or 'elapsed_ms' not in r:
                    continue
                step, code = r.get('step'), r.get('refusal_code')
                if code:
                    codes[code] = codes.get(code, 0) + 1
                    if step in QUIET:
                        explicit_quiet += 1
                    if code in PROXY_CODES and step in OVERLOAD:
                        refusals.setdefault(step, []).append(r['headers_ms'])
                if r['endpoint'] == 'map':
                    start = r['scheduled_ms'] + r.get('dispatch_lag_ms', 0)
                    events += [(start, 1, step), (start + r['elapsed_ms'], -1, step)]
    if not events:
        raise SystemExit(f'no {prefix} response rows in {folder}')
    events.sort()
    current, peak = 0, {}
    for _, delta, step in events:
        current += delta
        peak[step] = max(peak.get(step, 0), current)
    refusal_p95 = {s: round(nearest_rank(v, 0.95), 1) for s, v in sorted(refusals.items())}
    checks = {
        'proxy_refusals_fast': bool(refusals) and all(p <= REFUSAL_P95_MS for p in refusal_p95.values()),
        'no_explicit_refusal_when_quiet': explicit_quiet == 0,
        # A tile in flight is either in the proxy's bound or already answered and still being read by the client.
        'tiles_in_flight_bounded': all(peak.get(s, 0) <= TILES_BOUND + 64 for s in OVERLOAD),
    }
    flags_check = ['--check', '--scaled'] if scaled else ['--check']
    done = subprocess.run([sys.executable, str(ROOT/'execution/maps-priority/p14-t006-oracle/record.py'), run, *flags_check],
                          capture_output=True, text=True, timeout=1200)
    verdict = None
    if done.returncode == 0 and '{' in done.stdout:
        derived = json.loads(done.stdout[done.stdout.index('{'):])
        verdict = {'verdict': derived['verdict'], 'failing_gates': derived['failing_gates']}
    print(json.dumps({'operation': 'front_door_check', 'run': run, 'scaled': scaled, 'checks': checks,
                      'proxy_refusal_headers_p95_ms': refusal_p95, 'refusal_codes': codes, 'explicit_when_quiet': explicit_quiet,
                      'tiles_in_flight_peak': {s: peak.get(s, 0) for s in sorted(peak)}, 'record_check': verdict}, indent=1))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
