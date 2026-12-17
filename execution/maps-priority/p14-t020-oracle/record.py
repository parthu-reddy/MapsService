#!/usr/bin/env python3
"""Judge the P14-T020 scale drill (Phase 3): failed, incomplete or passed, never hidden.

    python3 execution/maps-priority/p14-t020-oracle/record.py <run id> [--check]

Re-derives every gate of Phase3_Drill/validation.md from the run's raw files: the VM scale drill's lines, each shard's
ACL probes, read-back and replays, and the streamed response rows. A run whose gates all hold but that did not exercise
every variant of the original procedure is `incomplete`, not passed. Writes evidence/P14/P14-T020/
{scale-failure-drill.json, manifest.json}; `--check` writes nothing. It never touches the ledger.
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SID = 'P14-T020'
PLAN = Path('execution/maps-priority/p14-t020-oracle')
VALIDATION = PLAN/'Phase3_Drill/validation.md'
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
RECOVERY_FROM_MS = 800_000                 # 20 s after scale_down (780 s); the window ends at 930 s
EXPLICIT = (429, 503)
# The controller compares containers before and after, and samples containers by name: a drill that replaces them
# makes both false by design. Gates g10 and g11 judge the restored baseline instead.
ASSERTIONS_ALLOWED_FALSE = {'serving_never_restarted', 'soak_samples_complete'}
# The original procedure also requires load varied around a scaling threshold and stabilisation within policy. No scaling
# policy is adopted (DECISIONS U1), so no run can exercise it yet.
OSCILLATION_POLICY = None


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


def gates_for(report, results, lines, rows):
    replicas = judge_replicas(lines)
    traffic = judge_rows(rows)
    acl, replays = judge_acl(results), judge_replays(results)
    back = [r.get('readback') or {} for r in results]
    g = {
        'g1_every_action_ran_on_time': judge_actions(lines),
        'g2_unready_replica_served_nothing': replicas['unready_ok'],
        'g3_added_replicas_received_traffic': replicas['traffic_ok'],
        'g4_replicas_compatible': replicas['compatible'],
        'g5_errors_within_budget': traffic['incorrect_2xx'] == 0 and all(
            f is not None and f < ERROR_FRACTION_MAX_EXCLUSIVE for f in traffic['unexplained_fraction'].values()),
        'g6_recovered_after_scale_down': traffic['recovery_offers'] > 0 and traffic['recovery_failures'] == 0,
        'g7_acl_never_disabled': len(results) == SHARDS and acl['probes'] > 0 and acl['breaches'] == 0 and acl['correct'] >= ACL_ASSESSED_MIN * acl['probes'],
        'g8_no_acknowledged_write_lost': len(back) == SHARDS and all(
            b.get('complete') and b.get('lost') == 0 and b.get('rows') and all(r.get('correct') for r in b['rows']) for b in back),
        'g9_replayed_writes_commit_once': replays['shards'] == SHARDS and replays['replays'] >= REPLAYS_MIN and replays['wrong'] == 0,
        'g10_baseline_restored': judge_baseline(lines),
        'g11_safety_release_and_cleanup': (report.get('guard') or {}).get('tripped') == [] and bool((report.get('before') or {}).get('release')) and
            report['before']['release'] == (report.get('after') or {}).get('release') and
            all(n == 0 for n in (((report.get('cleanup_after') or {}).get('cleanup') or {}).get('remaining') or {'missing': 1}).values()),
    }
    missing = []
    if not replays['unanswered']:
        missing.append('in_flight_write_replay')
    if OSCILLATION_POLICY is None:
        missing.append('autoscale_oscillation')
    return g, missing, dict(replicas=replicas, traffic=traffic, acl=acl, replays=replays)


def recordable(report):
    problems = []
    if report.get('procedure') != SID or report.get('stage') != STAGE or report.get('seconds') != SECONDS:
        problems.append('not_the_full_drill_stage')
    if report.get('validation_sha256') != sha_file(VALIDATION):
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


def evaluate_run(run):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    stage = report['stage']
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or '{}') for k in range(SHARDS)]
    lines = list(jsonl_gz(folder/f'{stage}-scale-drill.jsonl.gz'))
    rows = (row for k in range(SHARDS) for row in jsonl_gz(folder/f'{stage}-{k}-responses.jsonl.gz'))
    gates, missing, derived = gates_for(report, results, lines, rows)
    return report, recordable(report), gates, missing, derived


def main(argv):
    run, flags = argv[0], set(argv[1:])
    report, problems, gates, missing, derived = evaluate_run(run)
    verdict = verdict_of(problems, gates, missing)
    print(json.dumps(dict(verdict=verdict, problems=problems, variants_not_executed=missing,
                          failed_gates=sorted(k for k, v in gates.items() if not v)), indent=1))
    if '--check' not in flags and not problems:
        (ROOT/EVIDENCE).mkdir(parents=True, exist_ok=True)
        out = dict(scenario_id=SID, run_id=run, verdict=verdict, gates=gates, variants_not_executed=missing, derived=derived,
                   validation_sha256=sha_file(VALIDATION), capacity_rated=False, production_ready=False)
        data = json.dumps(out, indent=1, sort_keys=True).encode() + b'\n'
        (ROOT/EVIDENCE/'scale-failure-drill.json').write_bytes(data)
        manifest = dict(scenario_id=SID, run_id=run, verdict=verdict, validation=str(VALIDATION), validation_sha256=out['validation_sha256'],
                        files={'scale-failure-drill.json': hashlib.sha256(data).hexdigest(), 'report.json': sha_file(RUNS/run/'report.json')},
                        capacity_rated=False, production_ready=False)
        (ROOT/EVIDENCE/'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    return 0 if verdict == 'passed' else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
