"""P13-T011 Oracle controller (scripts/performance/p13_oracle.py): every original assertion is evaluated from the run's
own numbers, and the VM scripts carry the placement quotas."""
import copy
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('p13_oracle', ROOT/'scripts/performance/p13_oracle.py')
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
import oracle_load as shared  # noqa: E402  (p13_oracle put scripts/performance on the path)
POLICY = json.loads((ROOT/'evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json').read_text())


def stage(seconds, map_p95=10.0, route_p95=60.0, **extra):
    offered = 205 * seconds
    return dict(status='passed', offered=offered, completed=offered, failed=0, unsent=0, elapsed_seconds=seconds,
                p95_ms=dict(map=map_p95, route=route_p95), p99_ms=dict(map=map_p95 * 2, route=route_p95 * 2),
                logical_tiles=200 * seconds, native_routes=5 * seconds, logical_actors=25, **extra)


def passing():
    stages = dict(readiness=stage(30), baseline=stage(1800), healthy=stage(120, 11.0, 70.0), exhausted=stage(120, 11.5, 70.0), recovery=stage(60))
    candidate = dict(healthy=dict(exit=0, result_status='built', memory_peak_bytes=400 << 20, memory_limit_bytes=768 << 20, within_loaded_window=True),
                     exhausted=dict(first_status='rejected', first_code='ENGINE_DISK_FULL', retry_status='rejected', exits=[1, 1], sealed=False,
                                    scratch_available_bytes_min=0, memory_peak_bytes=100 << 20, memory_limit_bytes=768 << 20, within_loaded_window=True))
    data = dict(release='r1', tables={'public.saved_routes': '3'}, containers={'valhalla': '0:2026-12-13T06:12:00Z', 'release': '0:2026-12-13T06:12:00Z'})
    return stages, candidate, data, copy.deepcopy(data)


class Evaluate(unittest.TestCase):
    def test_a_complete_run_passes_every_named_assertion(self):
        ok, assertions = oracle.evaluate(POLICY, *passing())
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])
        for name in ('baseline_duration', 'healthy_interference_within_bound', 'exhaustion_actually_reached', 'no_unbounded_retry',
                     'failed_candidate_never_sealed', 'active_release_unchanged', 'user_tables_unchanged'):
            self.assertIn(name, assertions)

    def test_each_original_failure_fails_its_own_assertion(self):
        cases = {
            'baseline_all_offered_work_correct': lambda s, c, b, a: s['baseline'].update(unsent=1),
            'baseline_absolute_latency': lambda s, c, b, a: s['baseline']['p95_ms'].update(route=301.0),
            'baseline_duration': lambda s, c, b, a: s['baseline'].update(elapsed_seconds=1799.0),
            'healthy_interference_within_bound': lambda s, c, b, a: s['healthy']['p95_ms'].update(map=12.1),
            'exhausted_interference_within_bound': lambda s, c, b, a: s['exhausted']['p95_ms'].update(route=72.1),
            'exhausted_window_at_least_minimum': lambda s, c, b, a: s['exhausted'].update(elapsed_seconds=59.0),
            'recovery_all_offered_work_correct': lambda s, c, b, a: s['recovery'].update(failed=1),
            'healthy_candidate_built_within_quota': lambda s, c, b, a: c['healthy'].update(memory_peak_bytes=769 << 20),
            'exhausted_candidate_refused_visibly': lambda s, c, b, a: c['exhausted'].update(first_status='built'),
            'exhaustion_actually_reached': lambda s, c, b, a: c['exhausted'].update(scratch_available_bytes_min=4096),
            'no_unbounded_retry': lambda s, c, b, a: c['exhausted'].update(exits=[1, 0]),
            'failed_candidate_never_sealed': lambda s, c, b, a: c['exhausted'].update(sealed=True),
            'active_release_unchanged': lambda s, c, b, a: a.update(release='r2'),
            'user_tables_unchanged': lambda s, c, b, a: a['tables'].update({'public.saved_routes': '4'}),
            'serving_never_restarted': lambda s, c, b, a: a['containers'].update(valhalla='1:2026-12-13T06:15:51Z'),
        }
        for name, change in cases.items():
            run = passing()
            change(*run)
            ok, assertions = oracle.evaluate(POLICY, *run)
            self.assertFalse(ok, name)
            self.assertFalse(assertions[name], name)

    def test_a_missing_stage_or_empty_data_never_passes(self):
        stages, candidate, before, after = passing()
        del stages['recovery']
        self.assertFalse(oracle.evaluate(POLICY, stages, candidate, before, after)[0])
        stages, candidate, _, _ = passing()
        self.assertFalse(oracle.evaluate(POLICY, stages, candidate, dict(release='', tables={}), dict(release='', tables={}))[0])


class Scripts(unittest.TestCase):
    def setUp(self):
        self.run = type('R', (), dict(id='20261213T050000Z', dir='/opt/maps/p13-t011/20261213T050000Z', label=oracle.LABEL))()

    def test_each_generator_shard_is_a_capped_client_on_the_ingress_network(self):
        names, script = shared.generator_script(self.run, 'baseline', 1800, oracle.PLACEMENT, 'p13-gen', shared.node_command)
        self.assertEqual(len(names), 5)
        self.assertEqual(script.count('docker run '), 5)
        self.assertEqual(script.count('--network maps-staging_ingress'), 5)
        self.assertNotIn('--network host', script)
        for part in ('--cpus 0.2', '--memory 128m', '--memory-swap 128m', '--pids-limit 64', '--read-only', '--cap-drop ALL',
                     oracle.GENERATOR_IMAGE, f'--label {oracle.LABEL}={self.run.id}'):
            self.assertEqual(script.count(part), 5, part)
        for k in range(5):
            self.assertIn(f'config-baseline-{k}.json', script)
        self.assertLess(script.index('\nwait\n'), script.index('docker inspect'))

    def test_candidate_is_quota_bound_offline_and_exhaustion_uses_a_small_scratch_and_one_resume(self):
        _, healthy = oracle.candidate_script(self.run, 'healthy', False, 'img@sha256:x')
        _, exhausted = oracle.candidate_script(self.run, 'exhausted', True, 'img@sha256:x')
        for script in (healthy, exhausted):
            for part in ('--network none', '--cpus 1', '--memory 768m', '--memory-swap 768m', '--pids-limit 128', '--read-only'):
                self.assertIn(part, script)
        self.assertIn('--tmpfs /jobs:rw,size=16m', exhausted)
        for script in (healthy, exhausted):  # serving always wins the CPU and disk over the candidate
            self.assertIn('--cpu-shares 2 ', script)
            self.assertIn('--blkio-weight 10 ', script)
        self.assertNotIn('size=16m', healthy)
        self.assertEqual(exhausted.count('--resume'), 1)
        self.assertNotIn('--resume', healthy)

    def test_generator_config_keeps_the_frozen_workload(self):
        ready = dict(tiles=[dict(path='/public/' + 'a' * 64 + f'/tiles/14/{i}/0.mvt', sha256='b' * 64, xyz=[14, i, 0]) for i in range(29)],
                     route_path='/api/v1/release/v1/sets/x/graph/directions', route_body={}, expected_route={}, route_release='r', tile_release=None)
        cfg = oracle.config(POLICY, ready, 'baseline-0', 1800, 'run', '-----BEGIN CERTIFICATE-----', 1765600000000)
        shards = oracle.PLACEMENT['shards']
        self.assertEqual((cfg['profile'], cfg['rps'], cfg['actors'], cfg['timeoutMs'], cfg['maxLagMs']), ('p13-t011', 205, 25, 2000, 250))
        self.assertLessEqual(cfg['maxInFlight'] * shards, 512)
        self.assertLessEqual(cfg['rps'] / shards, 100, 'one shard must stay inside the gateway per-client budget')
        self.assertEqual(cfg['cycle'], ['route'] + ['map'] * 40)
        self.assertEqual(cfg['rps'] % len(cfg['cycle']), 0)
        self.assertEqual([c['check']['sha256'] for c in cfg['cases']['map']], ['b' * 64] * 29)
        self.assertEqual(cfg['cases']['route'][0]['check']['type'], 'route_equal')
        self.assertEqual(cfg['connect']['address'], 'proxy')
        self.assertEqual((cfg['stage'], cfg['shard']), ('baseline', dict(index=0, count=5, startAtEpochMs=1765600000000)))

    def test_the_generator_accepts_every_shard_configuration_the_controller_writes(self):
        """The generator validates its own workload; a shard it refuses would fail on the VM before any request."""
        ready = dict(tiles=[dict(path='/public/' + 'a' * 64 + f'/tiles/14/{i}/0.mvt', sha256='b' * 64, xyz=[14, i, 0]) for i in range(29)],
                     route_path='/api/v1/release/v1/sets/x/graph/directions', route_body={}, expected_route={}, route_release='r', tile_release=None)
        # each stage at the length the controller runs it: the policy's own duration plus the warm-up
        seconds = dict(readiness=oracle.PLACEMENT['readiness_seconds'], baseline=POLICY['baseline_seconds'], healthy=oracle.PLACEMENT['loaded_seconds'],
                       exhausted=oracle.PLACEMENT['loaded_seconds'], recovery=POLICY['recovery_seconds'])
        configs = [oracle.config(POLICY, ready, f'{stage}-{k}', seconds[stage] + oracle.PLACEMENT['warmup_seconds'], 'run', '-----BEGIN CERTIFICATE-----x', 1765600000000)
                   for stage in seconds for k in range(oracle.PLACEMENT['shards'])]
        # configs go on stdin: Linux caps one argument at 128 KiB (foundation-checks run 49230866846)
        script = ("import {mixedLoad} from %s;import {readFileSync} from 'node:fs';const configs=JSON.parse(readFileSync(0,'utf8'));let refused=0;"
                  "for(const c of configs){try{await mixedLoad(c,{signal:AbortSignal.abort()});}catch(e){if(/invalid/.test(e.message)){refused++;console.log(e.message);}}}"
                  "console.log('refused='+refused);") % json.dumps((ROOT/'scripts/performance/mixed-public-load.mjs').as_uri())
        done = subprocess.run(['node', '--input-type=module', '-e', script], input=json.dumps(configs), capture_output=True, text=True, timeout=120)
        self.assertIn('refused=0', done.stdout, done.stdout + done.stderr)


class Merge(unittest.TestCase):
    """oracle_load.merge, shared by P13-T011 and P14-T005."""
    def shard(self, offered, failed=0, status='passed'):
        return dict(status=status, offered=offered, completed=offered, failed=failed, unsent=0, elapsed_seconds=120.0 + offered % 3,
                    logical_tiles=offered - offered // 41, native_routes=offered // 41, logical_actors=5, max_in_flight=4, error_kind='none')

    def test_percentiles_come_from_all_rows_and_counts_add(self):
        rows = [dict(kind='map', scheduled_ms=0.0, offered_elapsed_ms=float(v), logical_actor=v % 25) for v in range(1, 101)] + \
            [dict(kind='route', scheduled_ms=0.0, offered_elapsed_ms=float(v), logical_actor=0) for v in (5, 9)]
        summaries = [self.shard(20)] * 4 + [self.shard(22)]
        merged = shared.merge(summaries, rows, 5)
        self.assertEqual((merged['offered'], merged['completed'], merged['rows'], merged['logical_actors']), (102, 102, 102, 25))
        self.assertEqual(merged['p95_ms'], dict(map=95.0, route=9.0))
        self.assertEqual(merged['p99_ms'], dict(map=99.0, route=9.0))
        self.assertEqual(merged['elapsed_seconds'], 121.0, 'the shortest shard')
        self.assertEqual(merged['status'], 'passed')

    def test_warm_up_is_left_out_of_latency_but_not_out_of_correctness(self):
        rows = [dict(kind='map', scheduled_ms=float(i), offered_elapsed_ms=2000.0, logical_actor=0) for i in range(0, 10000, 100)] + \
               [dict(kind='map', scheduled_ms=10000.0 + i, offered_elapsed_ms=5.0, logical_actor=0) for i in range(100)]
        summaries = [self.shard(40)] * 5
        merged = shared.merge(summaries, rows, 5, warmup_ms=10000)
        self.assertEqual((merged['p95_ms']['map'], merged['p99_ms']['map']), (5.0, 5.0))
        self.assertEqual(merged['elapsed_seconds'], 120.0 + 40 % 3 - 10)
        self.assertEqual(shared.merge(summaries, rows, 5)['p95_ms']['map'], 2000.0)
        self.assertEqual(merged['endpoints']['map']['measured'], 100, 'per-endpoint latency also leaves out the warm-up')
        self.assertEqual(merged['endpoints']['map']['offered'], 200)
        failed = shared.merge([self.shard(40, failed=1, status='failed')] + [self.shard(40)] * 4, rows, 5, warmup_ms=10000)
        self.assertEqual((failed['status'], failed['failed']), ('failed', 1), 'a warm-up failure still fails the stage')

    def test_a_failed_missing_or_short_shard_fails_the_stage(self):
        rows = [dict(kind='map', scheduled_ms=0.0, offered_elapsed_ms=1.0, logical_actor=0)] * 100
        self.assertEqual(shared.merge([self.shard(20)] * 4 + [self.shard(20, status='failed')], rows, 5)['status'], 'failed')
        self.assertEqual(shared.merge([self.shard(25)] * 4, rows, 5)['status'], 'failed')
        self.assertEqual(shared.merge([self.shard(20)] * 4 + [None], rows[:80], 5)['status'], 'failed')
        self.assertEqual(shared.merge([self.shard(20)] * 5, rows[:99], 5)['status'], 'failed', 'a lost response row')
        self.assertEqual(shared.merge([self.shard(20)] * 5, rows, 5)['status'], 'passed')


class Resources(unittest.TestCase):
    """The sampler's text → per-second host and per-role figures, so a slow stage names the resource that moved."""
    V, G = 'a' * 64, 'b' * 64

    def text(self):
        def tick(t, cpu, valhalla_usage, throttled, faults, gen_usage, extra='', stall='unavailable', host='unavailable'):
            return (f't {t}\ncpu  {cpu}\np {host}\nm MemAvailable: 1000 Cached: 500 \n' + extra +
                    f'c {self.V} usage_usec={valhalla_usage} throttled_usec={throttled} nr_throttled=1 pgmajfault={faults} file=4096 current=8192 stall_usec={stall}\n'
                    f'c {self.G} usage_usec={gen_usage} throttled_usec=0 nr_throttled=0 pgmajfault=0 file=0 current=10\n')
        names = f'n {self.V} /maps-staging-valhalla-1\nn {self.G} /p13-gen-20261213t072055z-healthy-0\n'
        # The host and valhalla report CPU pressure, the third valhalla reading is lost and the generator has none.
        return (tick('100.0', '100 0 100 700 0 0 0 100 0 0', 1_000_000, 0, 0, 0, names, stall=5_000, host=1_000_000)
                + tick('101.0', '200 0 200 1300 100 0 0 200 0 0', 2_500_000, 20_000, 3, 200_000, stall=305_000, host=1_250_000)
                + tick('102.0', '300 0 300 2000 100 0 0 300 0 0', 3_000_000, 20_000, 3, 400_000))

    def test_deltas_name_each_role_and_the_host(self):
        out = shared.resources(self.text(), dict(first=(100.0, 101.0)))
        first = out['first']
        self.assertEqual(first['samples'], 1)
        self.assertEqual(first['host']['steal_pct']['mean'], 10.0)
        self.assertEqual(first['host']['iowait_pct']['mean'], 10.0)
        self.assertEqual(first['host']['busy_pct']['mean'], 30.0)
        self.assertEqual(first['roles']['valhalla']['cores']['mean'], 1.5)
        self.assertEqual(first['roles']['valhalla']['throttled_ms_per_s']['mean'], 20.0)
        self.assertEqual(first['roles']['valhalla']['major_faults'], 3)
        self.assertEqual(first['roles']['generator']['cores']['mean'], 0.2)
        self.assertEqual(first['mem_available_min'], 1000 * 1024)
        self.assertEqual(out['all']['samples'], 2)
        self.assertEqual(out['all']['roles']['valhalla']['cores']['max'], 1.5)
        self.assertEqual(out['all']['roles']['valhalla']['throttled_ms_per_s']['mean'], 10.0)

    def test_cpu_pressure_is_reported_where_read_and_unavailable_elsewhere_never_zero(self):
        out = shared.resources(self.text(), dict(first=(100.0, 101.0), second=(101.0, 102.0)))
        self.assertEqual(out['first']['host']['stall_ms_per_s'], dict(mean=250.0, max=250.0))
        self.assertEqual(out['first']['roles']['valhalla']['stall_ms_per_s'], dict(mean=300.0, max=300.0))
        self.assertIsNone(out['first']['roles']['generator']['stall_ms_per_s'])
        self.assertIsNone(out['second']['host']['stall_ms_per_s'])
        self.assertIsNone(out['second']['roles']['valhalla']['stall_ms_per_s'])

    def test_a_role_with_one_unread_container_has_no_pressure_total(self):
        """The generator is ten containers: the sum of those that answered would understate its waiting."""
        def tick(t, first, second):
            return (f't {t}\ncpu  {int(t)} 0 0 {int(t)} 0 0 0 0\nn x /p14-gen-run-0\nn y /p14-gen-run-1\n'
                    f'c x usage_usec=0 stall_usec={first}\nc y usage_usec=0 stall_usec={second}\n')
        both = shared.resources(tick(100.0, 1000, 2000) + tick(101.0, 4000, 6000))
        self.assertEqual(both['all']['roles']['generator']['stall_ms_per_s']['mean'], 7.0)
        one = shared.resources(tick(100.0, 1000, 'unavailable') + tick(101.0, 4000, 'unavailable'))
        self.assertIsNone(one['all']['roles']['generator']['stall_ms_per_s'])

    def test_the_sampler_reads_cpu_pressure_and_names_a_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name, pressure in (('a' * 64, 'some avg10=0.00 avg60=0.00 avg300=0.00 total=4321\nfull avg10=0.00 total=9\n'), ('b' * 64, None)):
                scope = tmp/'system.slice'/f'docker-{name}.scope'
                scope.mkdir(parents=True)
                if pressure:
                    (scope/'cpu.pressure').write_text(pressure)
            (tmp/'docker').write_text('#!/bin/sh\necho /x\n')  # never the real Docker
            (tmp/'docker').chmod(0o755)
            script = shared.SAMPLER.replace('/sys/fs/cgroup', str(tmp))
            subprocess.run(['sh', '-c', script, 'sh', str(tmp/'out'), '1'], check=True, env=dict(os.environ, PATH=f"{tmp}:{os.environ['PATH']}"), timeout=30)
            lines = (tmp/'out').read_text().splitlines()
        self.assertIn('p unavailable', lines, 'no host file here')
        stalls = {line.split()[1][0]: line.split()[-1] for line in lines if line.startswith('c ')}
        self.assertEqual(stalls, dict(a='stall_usec=4321', b='stall_usec=unavailable'))

    def test_roles_and_an_empty_window(self):
        self.assertEqual([shared.role(n) for n in ('/maps-staging-valhalla-1', '/maps-staging-public-api-2', '/p13-cand-x-healthy', '/p13-gen-x-b-0', '/p14-gen-x-b-0', '/x')],
                         ['valhalla', 'public-api', 'candidate', 'generator', 'generator', 'other'])
        self.assertIsNone(shared.resources(self.text(), dict(none=(500.0, 600.0)))['none'])
        self.assertIsNone(shared.resources('')['all'])

    def test_the_sampler_is_valid_sh_and_runs_beside_every_stage(self):
        done = subprocess.run(['sh', '-n'], input=shared.SAMPLER, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        for name in ('p13_oracle.py', 'p14_oracle.py'):
            self.assertIn("'sampler.sh': (load.SAMPLER.encode(), 0o555)", (ROOT/'scripts/performance'/name).read_text(), name)
        self.assertIn('sampler.sh {run.dir}/results/{name}-samples.txt', (ROOT/'scripts/performance/oracle_load.py').read_text())

if __name__ == '__main__':
    unittest.main()
