#!/usr/bin/env python3
"""Execute reproducible local HTTP evidence, controlled change and rating vetoes."""
from pathlib import Path
import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/dev'), str(Path(__file__).parent)]
from owned_process import install_cancellation, run as owned_run
from benchmark_evidence import evaluate, digest


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.relative_to(ROOT)
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    install_cancellation()
    sources = ['scripts/performance/probe_benchmark.py', 'scripts/performance/benchmark-client.mjs',
               'scripts/performance/benchmark_evidence.py', 'scripts/performance/open-arrival.mjs',
               'scripts/dev/owned_process.py', 'tests/performance/benchmark.test.mjs',
               'tests/contract/test_benchmark_evidence.py']
    inputs = {name:digest(ROOT / name) for name in sources}
    report = dict(status='running', operation='benchmark_probe', stage='comparison', run_id=out.name,
                  started_at_utc=now(), inputs_sha256=inputs, commands=[], errors=[], production_ready=False)

    def write(path, value):
        with path.open('x') as target:
            target.write(json.dumps(value, indent=2) + '\n')

    def ref(path):
        return dict(path=str(path.relative_to(ROOT)), sha256=digest(path))

    try:
        node = Path(shutil.which('node')).resolve()
        version = subprocess.check_output([str(node), '--version'], text=True).strip()
        if version != 'v24.16.0':
            raise ValueError('node_pin')
        data = out / 'data.json'
        write(data, ['public owned sample %02d' % n for n in range(12)])
        for name in sources:
            target = out / 'sources' / (name + '.snapshot')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        context = dict(git_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            sources=[dict(path=n, sha256=h) for n, h in inputs.items()], data=ref(data),
            environment=dict(node_version=version, node_executable=str(node), node_sha256=digest(node),
                os=platform.system(), release=platform.release(), architecture=platform.machine(),
                host_identifier=hashlib.sha256(platform.node().encode()).hexdigest()),
            host_limits=dict(enforced=False, host_cpu_count=os.cpu_count(),
                client_and_server='same host and sequential worker; OS CPU/RAM quota not imposed',
                command_timeout_seconds=30, node_heap_mib=128))
        write(out / 'context.json', context)
        indexes, decisions = {}, {}
        for name, delay, fault in [('A', 0, 'none'), ('A-repeat', 0, 'none'), ('B', 40, 'none'),
                                   ('incorrect', 0, 'correctness'), ('unsafe', 0, 'security')]:
            config, raw = out / (name + '-config.json'), out / (name + '-raw.json')
            write(config, dict(seed=11, delay_ms=delay, fault=fault))
            argv = [str(node), '--max-old-space-size=128', str(ROOT / 'scripts/performance/benchmark-client.mjs'), str(config), str(data), str(raw)]
            begin = time.monotonic()
            with (out / (name + '.stdout')).open('x') as stdout, (out / (name + '.stderr')).open('x') as stderr:
                result = owned_run(argv, cwd=ROOT, env=dict(os.environ, NODE_OPTIONS=''), stdout=stdout, stderr=stderr, timeout=30)
            report['commands'].append(dict(argv=argv, exit_code=result.returncode, elapsed_seconds=time.monotonic() - begin))
            if result.returncode != (0 if fault == 'none' else 2):
                raise ValueError('unexpected_workload_exit')
            r = json.loads(raw.read_text())
            index = dict(schema_version=1, scope='local_http_diagnostic', context=context,
                config=ref(config), raw=ref(raw), command=argv, summary_p95_ms=r['latency']['p95_ms'], latency_limit_ms=1000)
            write(out / (name + '-index.json'), index)
            indexes[name] = index
            decisions[name] = evaluate(ROOT, index)
            write(out / (name + '-decision.json'), decisions[name])
            expected = 'correctness_failure' if fault == 'correctness' else 'security_failure'
            if fault == 'none' and not decisions[name]['eligible'] or fault != 'none' and (decisions[name]['eligible'] or expected not in decisions[name]['reasons']):
                raise ValueError('decision_contract')
        a, repeated, b = [json.loads((out / (n + '-raw.json')).read_text()) for n in ['A', 'A-repeat', 'B']]
        if not all([r['id'] for r in a['rows']] == [r['id'] for r in x['rows']] for x in [repeated, b]):
            raise ValueError('workload_reproduction')
        # Compare a declared effect, not equality of nondeterministic HTTP timings.
        if b['latency']['p50_ms'] - max(a['latency']['p50_ms'], repeated['latency']['p50_ms']) < 20:
            raise ValueError('controlled_delay_not_observed')
        negative = {}
        for name, mutate in [
            ('missing-context', lambda x:x.pop('context')),
            ('missing-config', lambda x:x.pop('config')),
            ('missing-raw', lambda x:x.pop('raw')),
            ('missing-seed', lambda x:x['context'].pop('data')),
            ('attractive-summary', lambda x:x.update(summary_p95_ms=0)),
        ]:
            candidate = copy.deepcopy(indexes['A'])
            mutate(candidate)
            negative[name] = evaluate(ROOT, candidate)
            if negative[name]['eligible']:
                raise ValueError('negative_evidence_accepted')
        write(out / 'negative-decisions.json', negative)
        report.update(status='passed', comparison=dict(workload_reproduced=True, environment_unchanged=True,
            controlled_change='Only delay_ms changes from0to40 between A and B. Data, seed, sources, tool and host context match.',
            a_p50_ms=a['latency']['p50_ms'], repeat_p50_ms=repeated['latency']['p50_ms'], b_p50_ms=b['latency']['p50_ms']),
            decisions=decisions, negative_decisions=negative,
            scope='Full original local reproducible benchmark evidence procedure; no rated Maps load/soak, Java, source admission, full dependency or production capacity acceptance.')
        if digest(node) != context['environment']['node_sha256']:
            raise ValueError('tool_changed')
    except BaseException as exc:
        report['status'] = 'failed'
        report['errors'].append('cancelled' if isinstance(exc, KeyboardInterrupt) else 'comparison_or_evidence_failed')
    finally:
        for name, expected in inputs.items():
            if digest(ROOT / name) != expected:
                report['status'] = 'failed'
                report['errors'].append('source_changed')
        report.update(finished_at_utc=now(), duration_seconds=time.monotonic() - started,
            error_kind='none' if report['status'] == 'passed' else 'comparison_or_evidence_failed',
            artifacts_sha256={str(p.relative_to(out)):digest(p) for p in out.rglob('*') if p.is_file()})
        write(out / 'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=str(out.relative_to(ROOT)), errors=report['errors'])))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
