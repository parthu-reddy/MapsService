#!/usr/bin/env python3
"""Record the P14-T018 build drill of record (Phase 3): passed or failed, never hidden.

    python3 execution/maps-priority/p14-t018-oracle/record.py <run id> [--check]
    python3 execution/maps-priority/p14-t018-oracle/record.py <run id> --check --scaled   # bounded dry run (Phase 2)

Re-derives every gate of Phase3_Build/validation.md from the run's raw files: the build drill's lines, the response rows,
the per-second sampler, each shard's ACL and read-back blocks, the guards and the capacity facts. Every bound is restated
here and was fixed in validation.md (and build-plan.json) before the run; the report carries both SHA-256s and a run whose
files changed since is not recordable.

Writes evidence/P14/P14-T018/{build-serving-interference.json, manifest.json}. `--check` writes nothing; `--scaled` judges a
bounded run and never records. The session that records updates the ledger, STATE and checklist from the verdict.
"""
import gzip
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts/performance'))
SID = 'P14-T018'
PLAN = Path('execution/maps-priority/p14-t018-oracle')
VALIDATION = PLAN/'Phase3_Build/validation.md'
FROZEN = PLAN/'build-plan.json'
RUNS = Path('evidence/P14/P14-T018/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T018')
BUDGETS_FILE = 'config/contracts/workloads.v1.json'


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


DRILL = module('execution/maps-priority/p14-t017-oracle/record.py', 'p14_t017_record')  # row windows, ACL and IO helpers

# ---- restated bounds (Phase3_Build/validation.md; production-workload.v1.json build_isolation)
STAGE, WARMUP_S, SHARDS, CPUS = 'build', 30, 6, 4
P95_INCREASE_MAX = 0.2                       # gate 3: p95 under the build at most 20% above the baseline's
LATENCY_MIN_SAMPLES = 20
ERROR_FRACTION_MAX_EXCLUSIVE = 0.005
SERVING_UTILISATION_MAX = 0.7                # gate 1: serving cores (generator and builder excluded) / 4 in the baseline
FREE_FRACTION_MIN = 0.2                      # gate 1: share free at the start, workspace volume and data volume
FREE_BYTES_MIN = (20 << 30) + (8 << 30)      # gate 1: the workspace cap plus the 8 GiB reserve, on its volume
CAPS = dict(cpu_max='100000 100000', cpu_weight='1', memory_max=str(4 << 30), workspace=20 << 30)   # gate 2: 1 CPU at the lowest weight, 4 GiB, 20 GiB
PEAK_MAX = (4 << 30) + (16 << 20)            # gate 2: memory.peak counts file cache and may pass the limit by a page (F1)
EXPECT_CODE = dict(memory=('ENGINE_MEMORY_LIMIT',), disk=('JOB_DISK_QUOTA', 'HOST_RESERVE_REACHED'))
AT_LIMIT, AT_LIMIT_FRACTION_MIN = 0.95, 0.9  # gate 4: held at its memory limit (B12): 90% of samples at 95% of the proved limit
NOT_SERVING = ('generator', 'other')         # the builder's container is `other` (oracle_load.role)


def seconds_of(frozen):
    if not frozen.get('candidate_timeout_s'):
        return None
    return frozen['baseline_s'] + frozen['candidate_timeout_s'] + frozen['candidate_slack_s'] + sum(x['window_s'] for x in frozen['exhaust']) + frozen['recovery_s']


def job_windows(lines):
    """{job: (start ms, end ms)} in epoch ms from the drill's start and exit lines."""
    starts = {x['job']: x['started_ms'] for x in lines if x.get('event') == 'start'}
    ends = {x['job']: x['t'] * 1000 for x in lines if x.get('event') == 'exit'}
    return {job: (starts[job], ends[job]) for job in starts if job in ends}


def judge_rows(rows, wins):
    """Per window: offered, incorrect 2xx, unexplained fractions, normal-traffic 429s and each endpoint's p95."""
    t = {name: dict(map=[0, 0], dynamic=[0, 0], incorrect=0, r429=0, latency={}) for name in wins}
    for row in rows:
        name = next((n for n, (lo, hi) in wins.items() if lo <= row['scheduled_ms'] < hi), None)
        if name is None:
            continue
        w = t[name]
        pop = w['map' if row['kind'] == 'map' else 'dynamic']
        pop[0] += 1
        if row.get('status') == 429:
            w['r429'] += 1
        if row.get('status') == 200:
            if row.get('correct'):
                w['latency'].setdefault(row['endpoint'], []).append(row['offered_elapsed_ms'])
            else:
                w['incorrect'] += 1
        else:
            pop[1] += 1
    return {name: dict(offered=dict(map=w['map'][0], dynamic=w['dynamic'][0]), incorrect_2xx=w['incorrect'], normal_429=w['r429'],
                       unexplained_fraction={k: (w[k][1] / w[k][0] if w[k][0] else None) for k in ('map', 'dynamic')},
                       p95={e: (DRILL.p95(v), len(v)) for e, v in w['latency'].items()}) for name, w in t.items()}


def interference(base, window, targets):
    """Gate 3 for one window against the baseline: every endpoint with enough samples in both stays within 20% of its
    baseline p95 and within its absolute target; no incorrect answer, no 429, unexplained below the budget."""
    out, ok = {}, window['incorrect_2xx'] == 0 and window['normal_429'] == 0 and all(
        f is not None and f < ERROR_FRACTION_MAX_EXCLUSIVE for f in window['unexplained_fraction'].values())
    judged = 0
    for endpoint, (value, n) in sorted(window['p95'].items()):
        before = base['p95'].get(endpoint)
        tid = DRILL.TARGET_OF.get(endpoint)
        if not before or tid not in targets or n < LATENCY_MIN_SAMPLES or before[1] < LATENCY_MIN_SAMPLES:
            continue
        judged += 1
        met = value <= (1 + P95_INCREASE_MAX) * before[0] and value <= targets[tid]['p95_ms']
        out[endpoint] = dict(p95_ms=value, baseline_p95_ms=before[0], target_p95_ms=targets[tid]['p95_ms'], met=met)
        ok = ok and met
    return ok and judged > 0, out


def serving_utilisation(samples_text, start_s, end_s):
    import oracle_load
    summary = oracle_load.resources(samples_text, dict(window=(start_s, end_s)))['window'] or {}
    roles = summary.get('roles') or {}
    return round(sum(v['cores']['mean'] for k, v in roles.items() if k not in NOT_SERVING and v.get('cores')) / CPUS, 4) if roles else None


def capacity_report(report, candidate):
    """B9: the capacity/cost report the procedure names: scratch peak, indexes, replicas and retained rollback artefacts.
    Price is not recorded for this host (P14-T021 owns the cost envelope); it is stated as missing, never invented."""
    c = report.get('capacity') or {}
    if 'error_kind' in c or not c:
        return None
    return dict(scratch_peak_bytes=(candidate.get('exit') or {}).get('workspace_peak'), candidate_archive_bytes=((candidate.get('exit') or {}).get('result') or {}).get('archive_bytes'),
                builder_memory_peak_bytes=(candidate.get('exit') or {}).get('memory_peak'), builder_cpus=1, builder_seconds=(candidate.get('exit') or {}).get('seconds'),
                indexes=dict(maps_database=c.get('maps_database'), search_database=c.get('search_database')), replicas=c.get('replicas'),
                retained_rollback_artefacts=dict(images_retained=c.get('images_retained'), images_retained_bytes=c.get('images_retained_bytes')),
                images_in_use_bytes=c.get('images_in_use_bytes'), data_folders=c.get('data_folders'),
                price=None, price_reason='no price is recorded for the staging host; P14-T021 owns the cost envelope')


def gates_for(report, results, drill_lines, rows, samples_text, targets, frozen):
    start_ms = report['stages'][report['stage']]['start_epoch'] * 1000
    jobs = {}
    for x in drill_lines:
        if x.get('job'):
            j = jobs.setdefault(x['job'], dict(starts=0, exit=None, removed=None, caps=set(), memory=[]))
            if x['event'] == 'start':
                j['starts'] += 1
            elif x['event'] == 'exit':
                j['exit'] = x
            elif x['event'] == 'removed':
                j['removed'] = x.get('remaining') is False
            elif x['event'] == 'sample' and x.get('builder'):
                j['caps'].add((x['builder'].get('cpu_max'), x['builder'].get('memory_max'), x['builder'].get('cpu_weight')))
                j['memory'].append(x['builder'].get('memory_current') or 0)
    spans = job_windows(drill_lines)
    candidate = jobs.get('candidate') or {}
    wins = {'baseline': (WARMUP_S * 1000, spans.get('candidate', (start_ms + 1e18,))[0] - start_ms)}
    for job, (lo, hi) in spans.items():
        wins[job] = (lo - start_ms, hi - start_ms)
    measured = judge_rows(rows, wins)
    verdicts = {job: interference(measured['baseline'], measured[job], targets) for job in spans}
    pre = report.get('build_preflight') or {}
    base_util = serving_utilisation(samples_text, (start_ms + WARMUP_S * 1000) / 1000, spans['candidate'][0] / 1000) if 'candidate' in spans else None
    cx = candidate.get('exit') or {}
    variants = [x for x in frozen['exhaust']]
    acl = DRILL.judge_acl(results, [])
    back = [r.get('readback') or {} for r in results]
    cap = capacity_report(report, dict(exit=cx))
    g = {
        'g1_eligible_at_start': pre.get('work_on_its_own_volume') is True and pre.get('data_free_fraction', 0) >= FREE_FRACTION_MIN and
            pre.get('work_free_fraction', 0) >= FREE_FRACTION_MIN and pre.get('work_free', 0) >= FREE_BYTES_MIN and
            base_util is not None and base_util <= SERVING_UTILISATION_MAX,
        'g2_candidate_built_within_caps': candidate.get('starts') == 1 and cx.get('exit_code') == 0 and (cx.get('result') or {}).get('status') == 'built' and
            (cx.get('result') or {}).get('activated') is False and (cx.get('workspace_peak') or math.inf) <= CAPS['workspace'] and
            (cx.get('memory_peak') or math.inf) <= PEAK_MAX and cx.get('oom_kills') == 0 and candidate.get('caps') == {(CAPS['cpu_max'], CAPS['memory_max'], CAPS['cpu_weight'])},
        'g3_serving_interference_bounded_during_candidate': 'candidate' in verdicts and verdicts['candidate'][0],
        'g4_exhaustion_contained': all(
            (jobs.get(v['name']) or {}).get('exit') is not None and (jobs[v['name']]['exit'].get('exit_code') or 0) != 0 and
            exhausted(v, jobs[v['name']]) and
            (jobs[v['name']]['exit'].get('result') or {}).get('activated') is not True and v['name'] in verdicts and verdicts[v['name']][0] for v in variants),
        'g5_active_release_intact': bool((report.get('before') or {}).get('release')) and report['before']['release'] == (report.get('after') or {}).get('release') and
            report['before'].get('containers') == report['after'].get('containers') and acl['breaches'] == 0 and len(back) == SHARDS and
            all(b.get('complete') and b.get('lost') == 0 and b.get('rows') for b in back),
        'g6_no_automatic_retry_and_cleaned': all(j['starts'] == 1 and j['removed'] is True for j in jobs.values()) and len(jobs) == 1 + len(variants) and
            (report.get('build_cleanup') or {}) == dict(folder=0, containers=0) and
            all(n == 0 for n in (((report.get('cleanup_after') or {}).get('cleanup') or {}).get('remaining') or {'missing': 1}).values()),
        'g7_guards_held': (report.get('guard') or {}).get('tripped') == [] and (report.get('build_guard') or {}).get('tripped') == [],
        'g8_capacity_report_complete': cap is not None and all(cap[k] is not None for k in ('scratch_peak_bytes', 'indexes', 'replicas', 'retained_rollback_artefacts')) and
            all(cap['indexes'][k] and cap['indexes'][k].get('indexes') is not None for k in ('maps_database', 'search_database')),
    }
    derived = dict(windows={k: v for k, v in measured.items()}, interference={k: v[1] for k, v in verdicts.items()}, baseline_serving_utilisation=base_util,
                   jobs={k: dict(starts=v['starts'], removed=v['removed'], caps=sorted(map(list, v['caps'])), exit={x: (v['exit'] or {}).get(x) for x in
                         ('exit_code', 'result', 'memory_peak', 'oom_kills', 'workspace_peak', 'seconds')}) for k, v in jobs.items()},
                   preflight=pre, capacity_report=cap)
    return g, derived


def exhausted(variant, job):
    """Gate 4: the variant ended on the resource it lacked. The basemap build works through files, so short memory holds it
    at its limit until its deadline instead of killing it (B12): that counts only with the variant's own limit proved."""
    ended = job.get('exit') or {}
    code = (ended.get('result') or {}).get('code')
    if code in EXPECT_CODE[variant['expect']]:
        return True
    if variant['expect'] != 'memory':
        return False
    limit, seen = variant['memory_bytes'], job['memory']
    held = bool(seen) and sum(m >= AT_LIMIT * limit for m in seen) >= AT_LIMIT_FRACTION_MIN * len(seen) and \
        {c[1] for c in job['caps']} == {str(limit)}
    return (ended.get('oom_kills') or 0) > 0 or code == 'CANCELLED_OR_DEADLINE' and held


def recordable(report, frozen, scaled):
    problems = []
    seconds = seconds_of(frozen)
    if scaled:
        if report.get('stage') != 'bounded':
            problems.append('scaled_is_for_bounded_runs')
    elif seconds is None or report.get('stage') != STAGE or report.get('seconds') != seconds:
        problems.append('not_the_full_build_stage')
    if report.get('validation_sha256') != DRILL.sha_file(VALIDATION):
        problems.append('validation_changed_since_the_run')
    if (report.get('build_plan') or {}).get('frozen_sha256') != DRILL.sha_file(FROZEN):
        problems.append('build_plan_changed_since_the_run')
    if report.get('errors'):
        problems.append('controller_errors')
    if not report.get('assertions') or not all(report['assertions'].values()):
        problems.append('controller_assertions_failed:' + ','.join(sorted(k for k, v in (report.get('assertions') or {}).items() if not v)))
    return problems


def evaluate_run(run, scaled=False):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    stage = report['stage']
    frozen = json.loads((ROOT/FROZEN).read_text())
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or '{}') for k in range(SHARDS)]
    drill_lines = list(DRILL.jsonl_gz(folder/f'{stage}-build-drill.jsonl.gz'))
    samples = gzip.decompress((folder/f'{stage}-samples.txt.gz').read_bytes()).decode()
    targets = {t['id']: t for t in json.loads((ROOT/BUDGETS_FILE).read_text())['latency_targets']}
    rows = (row for k in range(SHARDS) for row in DRILL.jsonl_gz(folder/f'{stage}-{k}-responses.jsonl.gz'))
    problems = recordable(report, frozen, scaled)
    gates, derived = gates_for(report, results, drill_lines, rows, samples, targets, frozen)
    return report, problems, gates, derived


def main(argv):
    run, flags = argv[0], set(argv[1:])
    scaled = '--scaled' in flags
    if scaled and '--check' not in flags:
        raise SystemExit('--scaled is a dry run: use it with --check')
    report, problems, gates, derived = evaluate_run(run, scaled)
    verdict = 'not_recordable' if problems else ('passed' if all(gates.values()) else 'failed')
    print(json.dumps(dict(verdict=verdict, problems=problems, failed_gates=sorted(k for k, v in gates.items() if not v)), indent=1))
    if '--check' in flags or problems:
        return 0 if verdict == 'passed' else 2
    out = dict(scenario_id=SID, run_id=run, verdict=verdict, gates=gates, derived=derived, validation_sha256=DRILL.sha_file(VALIDATION),
               build_plan_sha256=DRILL.sha_file(FROZEN), capacity_rated=False, production_ready=False)
    (ROOT/EVIDENCE).mkdir(parents=True, exist_ok=True)
    data = json.dumps(out, indent=1, sort_keys=True, default=list).encode() + b'\n'
    (ROOT/EVIDENCE/'build-serving-interference.json').write_bytes(data)
    manifest = dict(scenario_id=SID, run_id=run, verdict=verdict, files={'build-serving-interference.json': hashlib.sha256(data).hexdigest(),
                                                                         'report.json': DRILL.sha_file(RUNS/run/'report.json')},
                    validation=str(VALIDATION), validation_sha256=out['validation_sha256'], capacity_rated=False, production_ready=False)
    (ROOT/EVIDENCE/'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    return 0 if verdict == 'passed' else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
