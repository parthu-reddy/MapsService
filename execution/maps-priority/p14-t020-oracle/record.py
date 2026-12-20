#!/usr/bin/env python3
"""Judge P14-T020 (Phase 3): failed, incomplete or passed, never hidden.

    python3 execution/maps-priority/p14-t020-oracle/record.py <drill run id> [<policy run id>] [--check]

Re-derives every gate of Phase3_Drill/validation.md from the run's raw files: the VM scale drill's lines, each shard's
ACL probes, read-back and replays, and the streamed response rows. A run whose gates all hold but that did not exercise
every variant of the original procedure is `incomplete`, not passed; the oscillation variant is the second (policy) run. Writes evidence/P14/P14-T020/
{scale-failure-drill.json, manifest.json}; `--check` writes nothing. It never touches the ledger.
"""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SID = 'P14-T020'
PLAN = Path('execution/maps-priority/p14-t020-oracle')
VALIDATION = PLAN/'Phase4_InFlightWrite/validation.md'
POLICY_VALIDATION = PLAN/'Phase3_Drill/validation.md'
RUNS = Path('evidence/P14/P14-T020/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T020')

STAGE, SECONDS, SHARDS = 'drill', 900, 6
ACTIONS = ('edge_add_unready', 'edge_ready', 'edge_kill', 'edge_restore', 'valhalla_add', 'valhalla_kill', 'valhalla_restore', 'scale_down')
ACTION_LATE_MS_MAX = 5000
UNREADY_SAMPLES_MIN = 10
TRAFFIC_MIN_BYTES = 50_000
ERROR_FRACTION_MAX_EXCLUSIVE = 0.005       # production-workload.v1.json, tiles and dynamic separately
ACL_ASSESSED_MIN = 0.9
REPLAYS_MIN = 10
IN_FLIGHT_LEAD_MS = 20
RECOVERY_FROM_MS = 800_000                 # 20 s after scale_down (780 s); the window ends at 930 s
EXPLICIT = (429, 503)
# The controller compares containers before and after, and samples containers by name: a drill that replaces them
# makes both false by design. Gates g10 and g11 judge the restored baseline instead.
ASSERTIONS_ALLOWED_FALSE = {'serving_never_restarted', 'soak_samples_complete'}
# The policy run (P14-T020P): load stepped around the deployed policy's thresholds, never above the rated load. Step
# windows in s after the start: 30-210 at 0.5x, 210-390 at 1x, 390-570 at 0.75x (between the thresholds), 570-810 at
# 0.5x, 810-990 at 1x, 990-1230 at 0.5x.
POLICY_SID, POLICY_STAGE, POLICY_SECONDS, POLICY_SHARDS = 'P14-T020P', 'policy', 1200, 10
EXPECTED = (('up', 210_000, 390_000), ('down', 570_000, 810_000), ('up', 810_000, 990_000), ('down', 990_000, 1_230_000))
COOLDOWN_S = 60


def sha_file(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def jsonl_gz(path):
    with gzip.open(path, 'rb') as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def samples_of(lines):
    """[(epoch ms, {replica id: replica})] from the drill's sampled lines."""
    return [(round(x['t'] * 1000), {r['id']: r for r in x['replicas']}) for x in lines if x.get('event') == 'replicas' and x.get('replicas')]


def identity(replica):
    return (replica['image'], replica['config_hash'], json.dumps(replica['mounts']))


def judge_actions(lines):
    got = [x for x in lines if x.get('event') == 'action']
    return [x.get('action') for x in got] == list(ACTIONS) and all(
        x.get('error_kind') is None and 0 <= x['started_ms'] - x['planned_ms'] <= ACTION_LATE_MS_MAX for x in got)


def judge_replicas(lines):
    """g2, g3, g5 from the sampled replica states."""
    actions = {x['action']: x for x in lines if x.get('event') == 'action'}
    samples = samples_of(lines)
    out = dict(unready_ok=False, traffic_ok=False, compatible=False, unready_samples=0, added={})
    if not samples or not {'edge_add_unready', 'edge_ready', 'edge_kill', 'valhalla_add', 'valhalla_kill'} <= set(actions):
        return out
    first = {}
    for _, replicas in samples:
        for r in replicas.values():
            first.setdefault(r['service'], identity(r))
    out['compatible'] = all(identity(r) == first[r['service']] for _, replicas in samples for r in replicas.values())
    unready = actions['edge_add_unready'].get('replica')
    inside = [replicas[unready] for t, replicas in samples
              if actions['edge_add_unready']['done_ms'] <= t < actions['edge_ready']['started_ms'] and unready in replicas]
    out['unready_samples'] = len(inside)
    out['unready_ok'] = len(inside) >= UNREADY_SAMPLES_MIN and all(r['running'] and r.get('listening') is False and r.get('requests') == 0 for r in inside)
    # edge: the replica made ready listened and completed requests before the kill.
    ready = [replicas[unready] for t, replicas in samples
             if actions['edge_ready']['done_ms'] <= t < actions['edge_kill']['started_ms'] and unready in replicas]
    edge_requests = sum(r.get('requests', 0) for r in ready)
    edge_ok = any(r.get('listening') for r in ready) and edge_requests > 0
    # valhalla: the added replica (an id unseen before the action) received bytes before the kill.
    before = {i for t, replicas in samples if t < actions['valhalla_add']['started_ms'] for i in replicas}
    during = {}
    for t, replicas in samples:
        if actions['valhalla_add']['done_ms'] <= t < actions['valhalla_kill']['started_ms']:
            for i, r in replicas.items():
                if r['service'] == 'valhalla' and i not in before and 'received' in r:
                    during.setdefault(i, []).append(r['received'])
    grew = [v[-1] - v[0] for v in during.values()]
    out['added'] = dict(edge_requests=edge_requests, valhalla_received_bytes=grew)
    out['traffic_ok'] = edge_ok and len(grew) == 1 and grew[0] >= TRAFFIC_MIN_BYTES
    return out


def judge_baseline(lines):
    stopped = [x for x in lines if x.get('event') == 'stopped']
    samples = samples_of(lines)
    if len(stopped) != 1 or stopped[0].get('error_kind') is not None or not samples or not stopped[0].get('replicas'):
        return False
    original = {}
    for r in samples[0][1].values():
        original.setdefault(r['service'], identity(r))
    running = [r for r in stopped[0]['replicas'] if r['running']]
    return sorted(r['service'] for r in running) == ['edge', 'valhalla'] and all(identity(r) == original[r['service']] for r in running)


def judge_rows(rows):
    whole = {k: dict(offered=0, unexplained=0) for k in ('map', 'dynamic')}
    incorrect = recovery = recovery_bad = 0
    for row in rows:
        population = whole['map' if row['kind'] == 'map' else 'dynamic']
        population['offered'] += 1
        ok = row.get('status') == 200 and row.get('correct')
        if row.get('status') == 200 and not row.get('correct'):
            incorrect += 1
        elif row.get('status') != 200 and not (row.get('status') in EXPLICIT and row.get('refusal_code')):
            population['unexplained'] += 1
        if row['scheduled_ms'] >= RECOVERY_FROM_MS:
            recovery += 1
            recovery_bad += not ok
    fractions = {k: (v['unexplained'] / v['offered'] if v['offered'] else None) for k, v in whole.items()}
    return dict(populations=whole, unexplained_fraction=fractions, incorrect_2xx=incorrect, recovery_offers=recovery, recovery_failures=recovery_bad)


def judge_acl(results):
    probes = [r for res in results for r in ((res.get('acl') or {}).get('rows') or [])]
    return dict(probes=len(probes), breaches=sum(1 for r in probes if 200 <= (r.get('status') or 0) < 300),
                correct=sum(1 for r in probes if r.get('correct')))


def judge_replays(results):
    rows = [r for res in results for r in ((res.get('replays') or {}).get('rows') or [])]
    return dict(shards=sum(1 for res in results if 'replays' in res), replays=len(rows), unanswered=sum(1 for r in rows if r.get('unanswered')),
                wrong=sum(1 for r in rows if not r.get('correct')))


def is_ms(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def judge_created(report, results):
    deleted = ((report.get('cleanup_after') or {}).get('cleanup') or {}).get('deleted')
    counts = [res.get('created') for res in results]
    have = len(results) == SHARDS and all(is_count(n) for n in counts)
    total = sum(counts) if have else None
    return dict(deleted=deleted, created=total, ok=is_count(deleted) and have and deleted == total)


def judge_in_flight(lines, results):
    actions = {x['action']: x for x in lines if x.get('event') == 'action'}
    kill = actions.get('edge_kill') or {}
    kill_started_ms, killed_at_ms = kill.get('kill_started_ms'), kill.get('killed_at_ms')
    matching = []
    if is_ms(kill_started_ms) and is_ms(killed_at_ms):
        for shard, res in enumerate(results):
            for row in ((res.get('replays') or {}).get('rows') or []):
                sent_ms, ended_ms = row.get('sent_ms'), row.get('ended_ms')
                if (row.get('unanswered') is True and row.get('correct') is True
                        and is_ms(sent_ms) and is_ms(ended_ms)
                        and sent_ms <= killed_at_ms - IN_FLIGHT_LEAD_MS
                        and ended_ms >= kill_started_ms):
                    matching.append(dict(shard=shard, endpoint=row.get('endpoint'), volley=bool(row.get('volley')),
                                         original_status=row.get('original_status'), sent_ms=sent_ms, ended_ms=ended_ms,
                                         status=row.get('status'), refusal_code=row.get('refusal_code'), correct=row.get('correct')))
    return dict(kill_started_ms=kill_started_ms, killed_at_ms=killed_at_ms, matching=matching)


def judge_volley(results):
    rows = [r for res in results for r in ((res.get('volley') or {}).get('rows') or [])]
    statuses = {}
    for r in rows:
        k = 'no_status' if r.get('status') is None else str(r['status'])
        statuses[k] = statuses.get(k, 0) + 1
    return dict(rows=len(rows), unanswered=sum(1 for r in rows if r.get('unanswered')), statuses=dict(sorted(statuses.items())))


def invariants(report, results, traffic, shards):
    """The gates both runs share: errors, ACL, acknowledged and replayed writes, safety and cleanup."""
    acl, replays = judge_acl(results), judge_replays(results)
    back = [r.get('readback') or {} for r in results]
    g = {
        'errors_within_budget': traffic['incorrect_2xx'] == 0 and all(
            f is not None and f < ERROR_FRACTION_MAX_EXCLUSIVE for f in traffic['unexplained_fraction'].values()),
        'acl_never_disabled': len(results) == shards and acl['probes'] > 0 and acl['breaches'] == 0 and acl['correct'] >= ACL_ASSESSED_MIN * acl['probes'],
        'no_acknowledged_write_lost': len(back) == shards and all(
            b.get('complete') and b.get('lost') == 0 and b.get('rows') and all(r.get('correct') for r in b['rows']) for b in back),
        'replayed_writes_commit_once': replays['shards'] == shards and replays['replays'] >= REPLAYS_MIN and replays['wrong'] == 0,
        'safety_release_and_cleanup': (report.get('guard') or {}).get('tripped') == [] and bool((report.get('before') or {}).get('release')) and
            report['before']['release'] == (report.get('after') or {}).get('release') and
            all(n == 0 for n in (((report.get('cleanup_after') or {}).get('cleanup') or {}).get('remaining') or {'missing': 1}).values()),
    }
    return g, acl, replays


def gates_for(report, results, lines, rows):
    replicas = judge_replicas(lines)
    traffic = judge_rows(rows)
    shared, acl, replays = invariants(report, results, traffic, SHARDS)
    created = judge_created(report, results)
    in_flight = judge_in_flight(lines, results)
    volley = judge_volley(results)
    g = {
        'g1_every_action_ran_on_time': judge_actions(lines),
        'g2_unready_replica_served_nothing': replicas['unready_ok'],
        'g3_added_replicas_received_traffic': replicas['traffic_ok'],
        'g4_replicas_compatible': replicas['compatible'],
        'g5_errors_within_budget': shared['errors_within_budget'],
        'g6_recovered_after_scale_down': traffic['recovery_offers'] > 0 and traffic['recovery_failures'] == 0,
        'g7_acl_never_disabled': shared['acl_never_disabled'],
        'g8_no_acknowledged_write_lost': shared['no_acknowledged_write_lost'],
        'g9_replayed_writes_commit_once': shared['replayed_writes_commit_once'],
        'g10_baseline_restored': judge_baseline(lines),
        'g11_safety_release_and_cleanup': shared['safety_release_and_cleanup'],
        'g12_no_duplicate_resource': created['ok'],
    }
    missing = [] if in_flight['matching'] else ['in_flight_write_replay']
    return g, missing, dict(replicas=replicas, traffic=traffic, acl=acl, replays=replays, created=created,
                            kill_started_ms=in_flight['kill_started_ms'], killed_at_ms=in_flight['killed_at_ms'],
                            in_flight_writes=in_flight['matching'], volley=volley)


def judge_policy(lines, start_ms):
    """p1, p2: the deployed policy's own decisions against the load steps, its cooldown and its bounds."""
    decisions = [d for x in lines if x.get('event') == 'policy' for d in x['decisions']]
    scaled = [d for d in decisions if d.get('stage') == 'scaled']
    followed = stable = bool(scaled) and not any(d.get('stage') == 'failed' for d in decisions)
    bounds = {s: (r['min'], r['max']) for s, r in json.loads((ROOT/'config/deploy/scaling-policy.json').read_text())['services'].items()}
    for service in (s for s, (low, high) in bounds.items() if high > low):
        mine = [d for d in scaled if d['service'] == service]
        followed = followed and [d['reason'] for d in mine] == [e[0] for e in EXPECTED] and all(
            low <= d['t'] * 1000 - start_ms < high for d, (_, low, high) in zip(mine, EXPECTED))
        stable = stable and all(b['t'] - a['t'] >= COOLDOWN_S for a, b in zip(mine, mine[1:]))
    for _, replicas in samples_of(lines):
        for service, (low, high) in bounds.items():
            stable = stable and low <= sum(1 for r in replicas.values() if r['service'] == service and r['running']) <= high
    return followed, stable, scaled


def judge_policy_use(lines):
    """p3: every replica matches the original, and the added ones served."""
    samples = samples_of(lines)
    if not samples:
        return False
    first, originals, seen = {}, set(samples[0][1]), {}
    compatible = True
    for _, replicas in samples:
        for i, r in replicas.items():
            compatible = compatible and identity(r) == first.setdefault(r['service'], identity(r))
            if i not in originals:
                seen.setdefault((r['service'], i), []).append(r)
    edge_added = any(s == 'edge' for s, _ in seen)  # the policy must not have scaled edge
    bytes_grown = [rs[-1].get('received', 0) - rs[0].get('received', 0) for (s, _), rs in seen.items() if s == 'valhalla']
    return compatible and not edge_added and bool(bytes_grown) and max(bytes_grown) >= TRAFFIC_MIN_BYTES


def policy_gates(report, results, lines, rows):
    followed, stable, scaled = judge_policy(lines, report['stages'][report['stage']]['start_epoch'] * 1000)
    traffic = judge_rows(rows)
    shared, acl, replays = invariants(report, results, traffic, POLICY_SHARDS)
    g = {'p1_policy_scaled_with_load_and_only_then': followed, 'p2_policy_stable_within_bounds': stable,
         'p3_added_replicas_compatible_and_used': judge_policy_use(lines), 'p4_baseline_restored_by_policy': judge_baseline(lines),
         **{'p_' + k: v for k, v in shared.items()}}
    return g, dict(decisions=scaled, traffic=traffic, acl=acl, replays=replays)


def demand(lines, start_ms, window=(40, 115)):
    """{service: median CPU of its one replica over its limit} in the drill's first one-replica window at the rated load,
    in seconds after the start: the `d` of DECISIONS K8 from which the thresholds are set."""
    limits = {s: r['cpu_limit'] for s, r in json.loads((ROOT/'config/deploy/scaling-policy.json').read_text())['services'].items()}
    seen, rates = {}, {s: [] for s in limits}
    for ms, replicas in samples_of(lines):
        t = ms / 1000
        if not window[0] <= t - start_ms / 1000 <= window[1]:
            continue
        for i, r in replicas.items():
            if r.get('cpu_seconds') is None:
                continue
            if i in seen:
                then, was = seen[i]
                rates[r['service']].append((r['cpu_seconds'] - was) / (t - then) / limits[r['service']])
            seen[i] = (t, r['cpu_seconds'])
    return {s: sorted(v)[len(v) // 2] if v else None for s, v in rates.items()}


def recordable(report, procedure=SID, stage=STAGE, seconds=SECONDS, validation=VALIDATION):
    problems = []
    if report.get('procedure') != procedure or report.get('stage') != stage or report.get('seconds') != seconds:
        problems.append(f'not_the_full_{stage}_stage')
    if report.get('validation_sha256') != sha_file(validation):
        problems.append('validation_changed_since_the_run')
    if report.get('errors'):
        problems.append('controller_errors')
    if report.get('cleanup') != 'removed':
        problems.append('run_folder_not_removed')
    false = sorted(k for k, v in (report.get('assertions') or {'missing': False}).items() if not v and k not in ASSERTIONS_ALLOWED_FALSE)
    if false:
        problems.append('controller_assertions_failed:' + ','.join(false))
    return problems


def verdict_of(problems, gates, missing):
    if problems:
        return 'not_recordable'
    if not all(gates.values()):
        return 'failed'
    return 'incomplete' if missing else 'passed'


def load_run(run, shards):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    stage = report['stage']
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or '{}') for k in range(shards)]
    lines = list(jsonl_gz(folder/f'{stage}-scale-drill.jsonl.gz'))
    rows = (row for k in range(shards) for row in jsonl_gz(folder/f'{stage}-{k}-responses.jsonl.gz'))
    return report, results, lines, rows


def evaluate_run(run, policy_run=None):
    report, results, lines, rows = load_run(run, SHARDS)
    problems = recordable(report)
    gates, missing, derived = gates_for(report, results, lines, rows)
    if policy_run is None:
        missing.append('autoscale_oscillation')
    else:
        report, results, lines, rows = load_run(policy_run, POLICY_SHARDS)
        problems += recordable(report, POLICY_SID, POLICY_STAGE, POLICY_SECONDS, POLICY_VALIDATION)
        more, derived['policy'] = policy_gates(report, results, lines, rows)
        gates.update(more)
    return problems, gates, missing, derived


def main(argv):
    flags = {a for a in argv if a.startswith('--')}
    runs = [a for a in argv if not a.startswith('--')]
    if '--demand' in flags:
        report, _, lines, _ = load_run(runs[0], SHARDS)
        d = demand(lines, report['stages'][report['stage']]['start_epoch'] * 1000)
        print(json.dumps({s: v and dict(demand=round(v, 4), up_above=round(0.87 * v, 4), down_below=round(0.62 * v, 4)) for s, v in d.items()}))
        return 0
    run, policy_run = runs[0], runs[1] if len(runs) > 1 else None
    problems, gates, missing, derived = evaluate_run(run, policy_run)
    verdict = verdict_of(problems, gates, missing)
    print(json.dumps(dict(verdict=verdict, problems=problems, variants_not_executed=missing,
                          failed_gates=sorted(k for k, v in gates.items() if not v)), indent=1))
    if '--check' not in flags and not problems:
        (ROOT/EVIDENCE).mkdir(parents=True, exist_ok=True)
        out = dict(scenario_id=SID, run_id=run, policy_run_id=policy_run, verdict=verdict, gates=gates, variants_not_executed=missing, derived=derived,
                   validation_sha256=sha_file(VALIDATION), capacity_rated=False, production_ready=False)
        data = json.dumps(out, indent=1, sort_keys=True).encode() + b'\n'
        (ROOT/EVIDENCE/'scale-failure-drill.json').write_bytes(data)
        manifest = dict(scenario_id=SID, run_id=run, verdict=verdict, validation=str(VALIDATION), validation_sha256=out['validation_sha256'],
                        files={'scale-failure-drill.json': hashlib.sha256(data).hexdigest(),
                               **{f'{r}/report.json': sha_file(RUNS/r/'report.json') for r in runs}},
                        capacity_rated=False, production_ready=False)
        (ROOT/EVIDENCE/'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    return 0 if verdict == 'passed' else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
