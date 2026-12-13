#!/usr/bin/env python3
"""Record a passing P13-T011 Oracle run as the original acceptance (Phase 2).

    python3 execution/maps-priority/p13-t011-oracle/record.py <run id> [--check]

Re-derives the result from the run's own raw rows before recording anything: every response row correct and counted,
the latency percentiles and the interference bound recomputed by nearest rank after the warm-up, and the controller's
25 assertions all true (Phase2_RatedRun/validation.md). Then writes the planned evidence
(evidence/P13/P13-T011/{manifest.json, build-isolation-metrics.json}), audits the manifest, marks the ledger row passed
with consistent counts, and updates execution/STATE.json, the OG07 checklist entry and validation status.
--check runs only the re-derivation and prints it.

P13-T011 was taken by the user's instruction outside the staging-nine batch, so this does not edit that batch's plan.
"""
import gzip
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
sys.path.insert(0, str(ROOT/'scripts/performance'))
from review_maps_core import Files, audit_manifest  # noqa: E402
import p13_oracle  # noqa: E402

SID = 'P13-T011'
RUNS = 'evidence/P13/P13-T011/oracle-runs'
EVIDENCE = Path('evidence/P13/P13-T011')
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
STAGES = ('readiness', 'baseline', 'healthy', 'exhausted', 'recovery')
INPUTS = ['scripts/performance/p13_oracle.py', 'tests/performance/test_p13_oracle.py', 'scripts/performance/mixed-public-load.mjs',
          'scripts/performance/open-arrival.mjs', 'tests/performance/mixed-public-load.test.mjs',
          'evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json',
          'execution/maps-priority/p13-t011-oracle/DECISIONS.md', 'execution/maps-priority/p13-t011-oracle/record.py',
          'deploy/compose.production.json', 'config/deploy/national-services.json', 'internal/countryrouting/country.go'] + \
         [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public')]
LIMITATIONS = [
    'Oracle staging (maps.labouffe.in), one 4-CPU arm64 VM: the frozen v8 workload and budgets with the VM placement '
    '(D1) and 5 load clients partitioning the single 205/s schedule from one start instant (D3, D7). Not a production '
    'capacity rating; capacity_rated and production_ready stay false.',
    'The candidate is the P04 engine fixture with its pinned Valhalla image, not a national build.',
    'Each stage measures latency after a 10 s warm-up (D6); every warm-up request still had to be correct.',
    'Response rows (33 MB) are retained locally and bound by SHA-256 in build-isolation-metrics.json; the committed run '
    'files are the controller report, per-shard summaries, candidate proof and resource samples.',
]


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def load(path):
    return json.loads((ROOT/path).read_text())


def dump(path, value):
    (ROOT/path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT/path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def rederive(run):
    """The run's result from its raw rows, independent of the controller's summary. Raises on any disagreement."""
    folder = Path(RUNS)/run
    report = load(folder/'report.json')
    policy = load(report['policy'])
    problems = []
    for key, want in (('passed', True), ('engineering_only', False), ('errors', []), ('cleanup', 'removed')):
        if report.get(key) != want:
            problems.append(f'report {key}={report.get(key)!r}')
    if len(report.get('assertions', {})) != 25 or not all(report['assertions'].values()):
        problems.append('not all 25 assertions true')
    warmup = report['placement']['warmup_seconds'] * 1000
    derived, rows_sha = {}, {}
    for stage in STAGES:
        rows = []
        for k in range(report['placement']['shards']):
            name = folder/f'{stage}-{k}-responses.jsonl.gz'
            rows_sha[str(name)] = sha(name)
            rows += [json.loads(line) for line in gzip.decompress((ROOT/name).read_bytes()).splitlines() if line]
        summary = report['stages'][stage]
        bad = sum(not r['correct'] for r in rows)
        latency = {kind: [r['offered_elapsed_ms'] for r in rows if r['kind'] == kind and r['scheduled_ms'] >= warmup] for kind in ('map', 'route')}
        p95 = {kind: p13_oracle.rank(v, .95) for kind, v in latency.items()}
        p99 = {kind: p13_oracle.rank(v, .99) for kind, v in latency.items()}
        derived[stage] = dict(rows=len(rows), incorrect=bad, actors=len({r['logical_actor'] for r in rows}), p95_ms=p95, p99_ms=p99,
                              offered=summary['offered'], elapsed_seconds=summary['elapsed_seconds'])
        if len(rows) != summary['offered'] or bad or summary['failed'] or summary['unsent']:
            problems.append(f'{stage}: rows {len(rows)} offered {summary["offered"]} incorrect {bad}')
        if p95 != summary['p95_ms'] or p99 != summary['p99_ms']:
            problems.append(f'{stage}: recomputed percentiles differ from the report')
        if stage != 'readiness' and any(p95[k] > policy['absolute_p95_ms'][k] or p99[k] > policy['absolute_p99_ms'][k] for k in p95):
            problems.append(f'{stage}: absolute budget exceeded')
    base = derived['baseline']
    expected_offers = policy['logical_tile_rps'] + policy['route_rps']
    if base['offered'] != expected_offers * (policy['baseline_seconds'] + report['placement']['warmup_seconds']) \
            or base['elapsed_seconds'] < policy['baseline_seconds'] or base['actors'] != policy['logical_actors']:
        problems.append('baseline duration, offers or actors short of the policy')
    for stage in ('healthy', 'exhausted'):
        for kind in ('map', 'route'):
            if derived[stage]['p95_ms'][kind] > (1 + policy['max_p95_increase_fraction']) * base['p95_ms'][kind]:
                problems.append(f'{stage} {kind} interference over the bound')
        derived[stage]['p95_increase'] = {k: round(derived[stage]['p95_ms'][k] / base['p95_ms'][k] - 1, 4) for k in ('map', 'route')}
        if derived[stage]['elapsed_seconds'] < policy['loaded_minimum_seconds']:
            problems.append(f'{stage} window shorter than the minimum')
    if problems:
        raise SystemExit('not recordable: ' + '; '.join(problems))
    return report, policy, derived, rows_sha


def main(run, *flags):
    assert flags in ((), ('--check',)), 'unknown flag'
    report, policy, derived, rows_sha = rederive(run)
    if flags:
        print(json.dumps(derived, indent=2))
        return
    folder = Path(RUNS)/run
    ledger = load(LEDGER)
    passed = sum(r['status'] == 'passed' for r in ledger['rows'])
    assert ledger['new_passed'] == passed and ledger['current_passed'] == ledger['baseline_passed'] + passed, 'ledger counts disagree'
    row = next(r for r in ledger['rows'] if r['scenario_id'] == SID)
    assert row['status'] != 'passed', 'already recorded'

    metrics_path = EVIDENCE/'build-isolation-metrics.json'
    dump(metrics_path, dict(
        schema_version=1, id=SID, run_id=run, policy=report['policy'], policy_sha256=report['policy_sha256'],
        placement=report['placement'], expected=report['expected'], derived_from_rows=derived, candidate=report['candidate'],
        resources={stage: (report['resources'][stage] or {}).get('measured') for stage in STAGES},
        active_data_unchanged=report['before'] == report['after'], response_rows_sha256=rows_sha,
        capacity_rated=False, production_ready=False))
    committed = sorted(p for p in (ROOT/folder).iterdir() if not p.name.endswith('-responses.jsonl.gz'))
    start = datetime.strptime(run, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    manifest_path = EVIDENCE/'manifest.json'
    manifest = {
        'schema_version': 1, 'id': SID, 'status': 'passed',
        'scope': ('Original procedure executed on Oracle staging (maps.labouffe.in): heavy candidate builds with explicit CPU, '
                  'memory, process and scratch quotas, healthy and exhausted, during concurrent rated public browsing and '
                  'routing at the frozen v8 workload, with an 1800 s baseline and recovery. Not production acceptance.'),
        'command': ['python3', 'scripts/performance/p13_oracle.py'],
        'started_at_utc': start.isoformat(), 'finished_at_utc': (start + timedelta(seconds=report['elapsed_seconds'])).isoformat(),
        'inputs_sha256': {p: sha(p) for p in INPUTS + [report['decisions']]},
        'artifacts': [{'path': str(metrics_path), 'sha256': sha(metrics_path)}] +
                     [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p.relative_to(ROOT))} for p in committed],
        'limitations': LIMITATIONS,
    }
    dump(manifest_path, manifest)
    errors = audit_manifest(Files(ROOT), manifest)
    assert not errors, errors

    base, healthy, exhausted = derived['baseline'], derived['healthy'], derived['exhausted']
    row.update(status='passed', verified_receipt=str(manifest_path), decision=(
        f'Oracle staging run {run}: all 25 assertions pass and re-derive from raw rows. Readiness 8200 and baseline '
        f'{base["offered"]} offers ({base["elapsed_seconds"]:.0f} s) all correct; route/map p95 baseline '
        f'{base["p95_ms"]["route"]:.1f}/{base["p95_ms"]["map"]:.1f} ms, healthy +{healthy["p95_increase"]["route"]:.0%}/'
        f'+{healthy["p95_increase"]["map"]:.0%}, exhausted +{exhausted["p95_increase"]["route"]:.0%}/'
        f'+{exhausted["p95_increase"]["map"]:.0%} (bound +20%). Healthy candidate built within quota; exhausted refused '
        f'{report["candidate"]["exhausted"]["first_code"]} with 0 scratch, exits 1 1, retry rejected, nothing sealed; active '
        'release and user tables unchanged; no serving restart. Fixed on the way: Valhalla crash, cache budget and memory '
        'churn, gateway cold start (D5, D8, D9).'))
    ledger['current_passed'] += 1
    ledger['new_passed'] += 1
    ledger['remaining'] -= 1
    ledger['updated_at_utc'] = datetime.now(timezone.utc).isoformat()
    dump(LEDGER, ledger)

    state = load('execution/STATE.json')
    state['scenarios'][SID] = dict(status='passed', evidence_path=str(manifest_path), scope=manifest['scope'], run_id=run,
                                   previous_state=state['scenarios'].get(SID))
    dump('execution/STATE.json', state)

    checklist, validation = ROOT/row['checklist_path'], ROOT/row['validation_path']
    old = '- [ ] `' + SID + '` —'
    text = checklist.read_text()
    assert text.count(old) == 1, 'checklist entry not found once'
    line = next(item for item in text.splitlines() if item.startswith(old))
    checklist.write_text(text.replace(line, line.replace('- [ ]', '- [x]', 1) + ' **Passed on staging** — [receipt](../../../' + str(manifest_path) + ').'))
    text = validation.read_text()
    head = '### ' + SID + ' '
    section = text[text.index(head):]
    status_line = next(item for item in section.splitlines() if item.startswith('**Status:**'))
    assert status_line.startswith('**Status:** planned / not run.'), 'unexpected validation status'
    validation.write_text(text[:text.index(head)] + section.replace(status_line, status_line.replace(
        '**Status:** planned / not run.', '**Status:** passed on staging, run ' + run + ' ([receipt](../../../' + str(manifest_path) + ')).', 1), 1))
    print(json.dumps({'recorded': SID, 'receipt': str(manifest_path), 'counts': {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}}))


if __name__ == '__main__':
    main(*sys.argv[1:])
