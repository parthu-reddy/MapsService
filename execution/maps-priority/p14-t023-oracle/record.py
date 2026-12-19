#!/usr/bin/env python3
"""Record P14-T023 from the version B rated run (validation.md in this folder).

    python3 execution/maps-priority/p14-t023-oracle/record.py <B run id> [--check]

B's result is re-derived from its raw rows by P14-T005's own recorder, B's run receipt is judged by the owning
evaluator (scripts/performance/benchmark_evidence.py), as are A's receipt for B and for A's own files (exported from
the commit that recorded A). Writes under evidence/P14/P14-T023/; --check writes nothing. It never touches the ledger,
STATE.json or PROGRESS.md, and never changes P14-T005's receipt or raw evidence.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'scripts/implementation'), str(ROOT/'scripts/performance'), str(ROOT/'scripts/deploy')]
EVIDENCE = 'evidence/P14/P14-T023'
A_RECEIPT = 'evidence/P14/P14-T005/manifest.json'
A_RUN = '20261215T104510Z'
A_COMMIT = '901fa1dbe9efb1688a77980c9c7c561767a2d2c3'  # recorded A; its bound files hash to A's receipt
RUNS = 'evidence/P14/P14-T005/generator-runs'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


evaluator = module('benchmark_evidence', 'scripts/performance/benchmark_evidence.py')
rated = module('p14_t005_record', 'execution/maps-priority/p14-t005-oracle/record.py')


def sha(path, root=ROOT):
    return hashlib.sha256((root/path).read_bytes()).hexdigest()


def index_for(path, root=ROOT):
    return dict(schema_version=1, scope='p14_rated_capacity', receipt=dict(path=path, sha256=sha(path, root)))


def a_against_its_own_files():
    """The unchanged-input case with A's real receipt: the files of the commit that recorded A, in a scratch tree."""
    receipt = json.loads((ROOT/A_RECEIPT).read_text())
    with tempfile.TemporaryDirectory() as temp:
        tree = Path(temp).resolve()
        for name in [*receipt['inputs_sha256'], *(a['path'] for a in receipt['artifacts']), A_RECEIPT]:
            (tree/name).parent.mkdir(parents=True, exist_ok=True)
            blob = subprocess.run(['git', 'show', f'{A_COMMIT}:{name}'], cwd=ROOT, capture_output=True, check=True).stdout
            (tree/name).write_bytes(blob)
        return evaluator.evaluate(tree, index_for(A_RECEIPT, tree))


def judge_b(run):
    report = json.loads((ROOT/RUNS/run/'report.json').read_text())
    try:
        _, derived = rated.check(run)
        return report, derived, None
    except SystemExit as refusal:
        return report, None, str(refusal)


def main(run, *flags):
    if flags not in ((), ('--check',)) or run == A_RUN:
        raise SystemExit('usage: record.py <B run id> [--check]')
    import stack
    report, derived, refusal = judge_b(run)
    passed = refusal is None
    folder = ROOT/RUNS/run
    committed = sorted(str(p.relative_to(ROOT)) for p in folder.iterdir() if not p.name.endswith('-responses.jsonl.gz') and p.name != 'controller.lock')
    response_rows = {str(p.relative_to(ROOT)): sha(p.relative_to(ROOT)) for p in sorted(folder.glob('*-responses.jsonl.gz'))}
    required = sorted(set(evaluator.SERVING_INPUTS + evaluator.WORKLOAD_INPUTS + tuple(rated.INPUTS)))
    stage = report['stages'][report['stage']]
    a_report = json.loads((ROOT/RUNS/A_RUN/'report.json').read_text())
    # The deployed pins just before and just after the run (stack.py images), both equal to the repository's.
    receipts = sorted((ROOT/'evidence/deploy/oracle-staging/images').glob('*-images.json'))
    images = [max(p for p in receipts if p.name < run), min(p for p in receipts if p.name > run)]
    pins_deployed = all(d['pins_sha256'] == stack.pins_digest() and all(d['checks'].values()) for d in (json.loads(p.read_text()) for p in images))
    images = [str(p.relative_to(ROOT)) for p in images]
    # The adopted budgets over the controller's per-endpoint results, so a run that cannot be re-derived still has verdicts.
    budgets = rated.load(rated.BUDGETS_FILE)
    dynamic = [e for e in stage['endpoints'].values() if e['kind'] != 'map']
    verdicts = rated.judge({t['id']: t for t in budgets['latency_targets']}, stage['endpoints'],
                           budgets['additional_targets']['dynamic_5xx_timeout_fraction_max_exclusive'], sum(e['offered'] for e in dynamic),
                           sum(e['classes'].get('5xx', 0) + e['classes'].get('timeout', 0) for e in dynamic))
    b_receipt = dict(
        schema_version=1, id='P14-T005', run_id=run, status='passed' if passed else 'failed', command=['python3', 'scripts/performance/p14_oracle.py', '--procedure', 'P14-T005', '--seconds', '1800'],
        started_at_utc=datetime.strptime(run, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).isoformat(), refusal=refusal,
        inputs_sha256={p: sha(p) for p in required}, artifacts=[dict(path=p, sha256=sha(p)) for p in committed], response_rows_sha256=response_rows,
        rederived=derived is not None, budgets=verdicts,
        endpoints=stage['endpoints'], assertions=report['assertions'], errors=report['errors'], interrupted=report.get('interrupted', []))
    summary = dict(run=run, passed=passed, refusal=refusal, pins_deployed=pins_deployed, images_receipts=images,
                   data_release=dict(a=a_report['readiness']['release'], b=report['readiness']['release']),
                   asset_release=dict(a=a_report['asset_release'], b=report['asset_release']),
                   same_workload=dict(cycle=a_report['cycle_sha256'] == report['cycle_sha256'], seed=a_report['seed'] == report['seed'],
                                      mix=a_report['mix'] == report['mix'], placement=a_report['placement'] == report['placement']),
                   budgets={k: v['verdict'] for k, v in verdicts.items()},
                   endpoints={n: {k: e.get(k) for k in ('offered', 'correct', 'classes', 'p95_ms', 'p99_ms')} for n, e in stage['endpoints'].items()})
    if flags:
        print(json.dumps(summary, indent=2))
        return
    out = ROOT/EVIDENCE
    b_path, manifest_path = f'{EVIDENCE}/b-rated-run-receipt.json', out/'manifest.json'

    def dump(name, value):
        (out/name).parent.mkdir(parents=True, exist_ok=True)
        with (out/name).open('x') as handle:  # never overwrite a retained decision
            handle.write(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

    for name in ('manifest.json', 'observations.json'):  # the 12 Nov contract-only claim: kept, not accepted
        old = out/name
        if old.exists() and json.loads(old.read_text()).get('superseded') is None and 'run_id' not in json.loads(old.read_text()):
            old.rename(out/f'superseded-20261112-{name}')
    dump('b-rated-run-receipt.json', b_receipt)
    dump('b-submitted/index.json', index_for(b_path))
    dump('b-submitted/decision.json', evaluator.evaluate(ROOT, index_for(b_path)))
    dump('a-unchanged-inputs/decision.json', a_against_its_own_files())
    a_for_b = json.loads((out/'a-submitted-for-b/decision.json').read_text())
    b_decision = json.loads((out/'b-submitted/decision.json').read_text())
    a_own = json.loads((out/'a-unchanged-inputs/decision.json').read_text())
    mutations = json.loads((out/'mutations/mutations.json').read_text())
    checks = dict(a_refused_as_stale_for_b='stale_serving_inputs' in a_for_b['reasons'] and not a_for_b['eligible'],
                  unchanged_inputs_not_stale=not any(r.startswith('stale_') for r in a_own['reasons'] + b_decision['reasons']),
                  b_gate_follows_b_run=b_decision['eligible'] == passed, pins_deployed=pins_deployed,
                  same_workload=all(summary['same_workload'].values()),
                  cleanup_left_zero=not any(report['cleanup_after']['cleanup']['remaining'].values()))
    artifacts = [f'{EVIDENCE}/{n}' for n in ('a-submitted-for-b/index.json', 'a-submitted-for-b/decision.json', 'a-unchanged-inputs/decision.json',
                                             'b-rated-run-receipt.json', 'b-submitted/index.json', 'b-submitted/decision.json',
                                             'mutations/mutations.json')] + [A_RECEIPT, *images] + committed
    # 'blocked': every P14-T023 assertion held but B's own run did not pass, so B's gate stays closed (T6).
    status = 'failed' if not all(checks.values()) else 'passed' if passed else 'blocked'
    dump('observations.json', dict(run_id=run, checks=checks, summary=summary))
    artifacts.append(f'{EVIDENCE}/observations.json')
    dump_manifest = dict(
        schema_version=1, id='P14-T023', status=status, started_at_utc=b_receipt['started_at_utc'],
        scope=('A (P14-T005 run ' + A_RUN + ') submitted as proof for B is refused as stale; B was measured by the same rated '
               'workload on Oracle staging and its own receipt judged by the same evaluator. Not a capacity rating and not production acceptance.'),
        command=['python3', 'execution/maps-priority/p14-t023-oracle/record.py', run],
        finished_at_utc=datetime.now(timezone.utc).isoformat(),
        inputs_sha256={p: sha(p) for p in ['scripts/performance/benchmark_evidence.py', 'tests/contract/test_benchmark_evidence.py',
                                           'execution/maps-priority/p14-t023-oracle/record.py', 'execution/maps-priority/p14-t023-oracle/mutations.json',
                                           'execution/maps-priority/p14-t023-oracle/validation.md', 'execution/maps-priority/p14-t005-oracle/record.py']},
        artifacts=[dict(path=p, sha256=sha(p)) for p in artifacts],
        limitations=['One 4-CPU arm64 VM serves and generates; no edge cache; capacity_rated and production_ready stay false.',
                     "A's receipt predates the required input set, so it does not bind the proxy configuration and four other served files "
                     '(unbound_inputs); with A\'s own files it is refused for that alone, not as stale.',
                     'The evaluator compares files on disk; deployment of those pins is shown by the images receipt, and hosted '
                     'files changed by hand on the VM would not be seen.',
                     'Sign-in used https://labouffe.in (Dev OTP lookup and identity), as in P14-T005.'])
    with manifest_path.open('x') as handle:
        handle.write(json.dumps(dump_manifest, indent=2, ensure_ascii=False) + '\n')
    from review_maps_core import Files, audit_manifest
    errors = audit_manifest(Files(ROOT), dump_manifest)
    print(json.dumps(dict(status=status, checks=checks, audit_errors=errors, b_reasons=b_decision['reasons'], a_own_reasons=a_own['reasons']), indent=2))


if __name__ == '__main__':
    main(*sys.argv[1:])
