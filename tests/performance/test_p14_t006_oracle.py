"""P14-T006 controller pieces (execution/maps-priority/p14-t006-oracle, Phase1_Tooling/validation.md): the stepped
schedule the controller and the generator share, the ten-shard partition at every step, the stage script with its
10 s sampler and safety guard, the guard itself and the controller's stepped assertions, and the per-minute tile
latency tool that reads a run's files (MapTileLatency). Shared fixtures come from test_p14_oracle.py and
test_p14_t007_oracle.py."""
import copy
import gzip
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'tests/performance'))
import oracle_load as shared  # noqa: E402
import p14_oracle as oracle  # noqa: E402
import stress_guard as guard  # noqa: E402
import tile_latency  # noqa: E402
import test_p14_oracle as base  # noqa: E402
import test_p14_t007_oracle as soak  # noqa: E402

T006 = oracle.PROCEDURES['P14-T006']
FULL = [[30, 1], [300, 1], [120, 1.5], [120, 2], [180, 2.5], [600, 1]]


class Procedure(unittest.TestCase):
    def test_the_procedure_is_the_frozen_plan_and_the_generator_profile_says_the_same(self):
        self.assertEqual((T006['full_stage'], T006['full_seconds'], T006['keep_rows']), ('stress', 1320, False))
        self.assertEqual(T006['validation'], 'execution/maps-priority/p14-t006-oracle/Phase3_StepStress/validation.md')
        self.assertEqual(T006['users'], tuple(range(481, 491)), 'ten load users, one per shard (T3)')
        self.assertEqual(oracle.mix(T006), oracle.mix(base.T005), 'the adopted baseline mix (T1)')
        placement = T006['placement']
        self.assertEqual((placement['shards'], placement['warmup_seconds']), (10, 30))
        self.assertGreater(placement['shards'] * placement['max_in_flight'], 512, "the generator can hold more than the gateway's 512-connection pool (T5)")
        self.assertEqual(oracle.step_plan(T006, 1320), FULL)
        out = base.node("import {PROFILES} from %s;const p=PROFILES['p14-t006'];console.log(JSON.stringify([p.mix,p.shards,p.users,p.timeoutMs,p.maxLagMs,"
                        "p.maxDurationMs,p.fullStage,p.stages,p.steps,{first_ms:p.acl.firstMs,step_ms:p.acl.shardStepMs,every_ms:p.acl.everyMs},p.readbackPaceMs]));"
                        % json.dumps(base.GENERATOR))
        self.assertEqual(json.loads(out.strip().splitlines()[-1]),
                         [oracle.mix(T006), placement['shards'], len(T006['users']), placement['timeout_ms'], placement['max_lag_ms'], 1350000, 'stress',
                          ['bounded', 'stress', 'owned-test'], FULL, T006['acl'], 100])

    def test_a_bounded_stage_keeps_the_multipliers_and_scales_the_lengths(self):
        self.assertEqual(oracle.step_plan(T006, 264), [[30, 1], [60, 1], [24, 1.5], [24, 2], [36, 2.5], [120, 1]])
        self.assertEqual(oracle.step_plan(T006, 5), [[30, 1], [1, 1], [1, 1.5], [1, 2], [1, 2.5], [1, 1]])
        self.assertRaisesRegex(RuntimeError, 'stress_steps_too_short', oracle.step_plan, T006, 4)
        self.assertIsNone(oracle.step_plan(base.T005, 1800), 'single-rate procedures unchanged')

    def test_the_controllers_schedule_is_the_generators_offer_for_offer(self):
        count, at = oracle.offer_schedule(T006, 1350)
        self.assertEqual(count, 396000)
        self.assertEqual(sum(oracle.expected_kinds(T006, 1350).values()), 396000)
        firsts = [0, 6600, 72600, 112200, 165000, 264000]
        self.assertEqual([at(g) for g in firsts], [0, 30000, 330000, 450000, 570000, 750000], 'each step starts on its boundary')
        probe = sorted({g + d for g in firsts for d in (-1, 0, 1, 7, 219) if 0 <= g + d < count} | {395999})
        for seconds in (1350, 294):
            count, at = oracle.offer_schedule(T006, seconds)
            plan = oracle.step_plan(T006, seconds - 30)
            out = base.node("import {schedule} from %s;const [plan,gs]=JSON.parse(process.argv[1]);const s=schedule(220,plan,%d);"
                            "console.log(JSON.stringify([s.count,gs.filter(g=>g<s.count).map(g=>[s.at(g),s.step(g)])]));"
                            % (json.dumps(base.GENERATOR), seconds * 1000), json.dumps([plan, probe]))
            got_count, got = json.loads(out.strip().splitlines()[-1])
            self.assertEqual(got_count, count, seconds)
            for (instant, step), g in zip(got, [g for g in probe if g < count]):
                self.assertAlmostEqual(instant, at(g), places=6, msg=(seconds, g))
                self.assertEqual(plan[step][1], plan[max(k for k in range(len(plan)) if sum(round(220 * m * n) for n, m in plan[:k]) <= g)][1], (seconds, g))

    def test_the_parser_takes_only_lengths_the_steps_fit(self):
        with mock.patch.object(sys, 'argv', ['p14_oracle.py']):
            for argv in (['--procedure', 'P14-T006', '--seconds', '4'], ['--procedure', 'P14-T006', '--seconds', '1321']):
                with self.assertRaises(SystemExit), mock.patch('sys.stderr'):
                    oracle.main(argv)


class Partition(unittest.TestCase):
    def test_the_ten_shards_partition_the_stepped_schedule_under_the_gateways_rate_at_every_step(self):
        """CP-112 at the bounded and full lengths: the generator accepts each shard's configuration (steps included) and
        the shards together offer every offer of the single stepped schedule once, each signed-in offer on its user's
        shard, each shard under the gateway's 100/s per client in every step, even the 2.5x hold."""
        placement = T006['placement']
        public = oracle.cases(base.ready(), base.POSTAL, oracle.mix(T006))
        lengths = (('bounded', 264), ('stress', 1320))
        configs = [oracle.shard_config(T006, public, base.ready(), stage, seconds + 30, 'run', base.CA, 1765600000000, k)
                   for stage, seconds in lengths for k in range(placement['shards'])]
        script = ("import {mixedLoad,assignment,schedule} from %s;import {readFileSync} from 'node:fs';const configs=JSON.parse(readFileSync(0,'utf8'));let refused=0;const seen={};"
                  "for(const c of configs){try{await mixedLoad(c,{signal:AbortSignal.abort()});}catch(e){if(/invalid/.test(e.message)){refused++;console.log(e.message);}}"
                  "const a=assignment(c.cycle,c.users,c.shard.count),p=schedule(c.rps,c.steps,c.seconds*1000),s=seen[c.stage]??={count:p.count,mine:0,users:{},max:0};"
                  "const per=c.steps.map(()=>0);for(let g=0;g<p.count;g++){const x=a(g);if(x.shard!==c.shard.index)continue;s.mine++;per[p.step(g)]++;"
                  "if(x.user!==undefined)s.users[x.user]=c.shard.index;}"
                  "c.steps.forEach(([n],i)=>{s.max=Math.max(s.max,per[i]/n);});}"
                  "console.log('refused='+refused);console.log('seen='+JSON.stringify(seen));") % json.dumps(base.GENERATOR)
        out = base.node(script, stdin=json.dumps(configs))
        self.assertIn('refused=0', out, out)
        seen = json.loads(out.split('seen=', 1)[1].splitlines()[0])
        for stage, seconds in lengths:
            self.assertEqual(seen[stage]['mine'], seen[stage]['count'], stage)
            self.assertEqual(seen[stage]['count'], oracle.offer_schedule(T006, seconds + 30)[0], stage)
            self.assertLess(seen[stage]['max'], 100, stage)
            self.assertGreater(seen[stage]['max'], 50, 'the 2.5x hold is offered (550/s over ten shards)')
            self.assertEqual(seen[stage]['users'], {str(u): k for k, u in enumerate(T006['users'])}, 'one user per shard')
        self.assertEqual([c['steps'] for c in configs[-1:]], [FULL])


class StageScript(unittest.TestCase):
    def test_the_stress_stage_starts_its_ten_second_sampler_and_the_guard_on_the_runs_label(self):
        files = soak.stage_files('stress', [[]] * 10)
        files['results/stress-stress-guard.jsonl.gz'] = gzip.compress(b'{"event": "started"}\n')
        run = soak.FakeRun(files)
        with tempfile.TemporaryDirectory() as out:
            shared.run_stage(run, Path(out), 'stress', 1350, T006['placement'], lambda shard, at: b'{}', 'p14-gen', command=oracle.shard_command,
                             mounts=oracle.shard_mounts(run), side=T006['side'], keep_rows=False)
            self.assertTrue((Path(out)/'stress-stress-guard.jsonl.gz').exists(), 'the guard\'s lines are fetched')
        script = run.uploaded['stage-stress.sh'][0].decode()
        length = script.split('sh /vm/r7/sampler.sh /vm/r7/results/stress-samples.txt ', 1)[1].split()[0]  # the stage's own sampler length
        self.assertIn(f'python3 /vm/r7/soak-sampler.py /vm/r7/results/stress-soak-samples.jsonl {length} 10 &', script)
        self.assertIn(f'python3 /vm/r7/stress-guard.py /vm/r7/results/stress-stress-guard.jsonl {length} maps.p14-oracle=R7 2048 5120 &', script)
        self.assertNotIn('{label}', script)
        self.assertLess(script.index('gzip -f /vm/r7/results/stress-stress-guard.jsonl'), script.index('gzip -f /vm/r7/results/stress-samples.txt'))
        self.assertEqual(script.count('docker run'), 10)
        self.assertEqual(sorted(oracle.SIDE_SCRIPTS), ['build-drill.py', 'cache-drill.py', 'scale-drill.py', 'soak-sampler.py', 'stress-guard.py'])
        self.assertTrue(all((ROOT/path).exists() for path in oracle.SIDE_SCRIPTS.values()))


class TileLatency(unittest.TestCase):
    """scripts/performance/tile_latency.py on a made-up run: one tile a second, so a minute is 60 tiles, not 12,000."""

    def folder(self, out, slow=(), short=(), lost_shard=False, decoded=2000, captured=None):
        run = Path(out)/'run'
        run.mkdir()
        (run/'report.json').write_text(json.dumps(dict(start_at_epoch_ms=1_000_000_000, **({'readiness': dict(tile_decoded_bytes=captured)} if captured else {}))))
        shards = [[] for _ in range(tile_latency.SHARDS)]
        for minute in tile_latency.MINUTES:
            for s in range(minute, minute+(40 if minute in short else 60)):
                elapsed = 200 if minute in slow and s % 10 == 0 else 20  # 6 of 60: just over the 5% that p95 allows
                shards[s % len(shards)].append(json.dumps(dict(endpoint='map', scheduled_ms=s*1000, offered_elapsed_ms=elapsed,
                    dispatch_lag_ms=0, verification_ms=1, status=200, bytes=1000*(1+s % 7), case=1, **({'decoded_bytes': size} if (size := decoded[s % 2] if isinstance(decoded, tuple) else decoded) else {})), separators=(',', ':')))
        for k, lines in enumerate(shards[:-1] if lost_shard else shards):
            (run/f'stress-{k}-responses.jsonl.gz').write_bytes(gzip.compress(('\n'.join(lines)+'\n').encode()))
        samples = ['n g /maps-staging-gateway-1']
        for s in range(1352):
            samples += [f't {1_000_000+s}', f'cpu  {s*100+s % 3} 0 0 {s*300} 0 0 0 0', f'c g usage_usec={s*500_000}']
        (run/'stress-samples.txt.gz').write_bytes(gzip.compress(('\n'.join(samples)+'\n').encode()))

    def judged(self, **fault):
        with tempfile.TemporaryDirectory() as out, mock.patch.object(tile_latency, 'TILES_PER_MINUTE', 60), \
                mock.patch.object(sys, 'argv', ['tile_latency.py', 'run', '--runs', out]), mock.patch('sys.stdout', new_callable=io.StringIO) as printed:
            self.folder(out, **fault)
            return tile_latency.main(), json.loads(printed.getvalue())

    def test_a_fast_run_passes_and_a_slow_minute_is_named(self):
        code, out = self.judged()
        self.assertEqual((code, out['minutes_over_target'], out['recovered_window_p95_ms']), (0, [], 20))
        code, out = self.judged(slow=(930,))
        self.assertEqual((code, out['minutes_over_target']), (1, [930]))
        self.assertEqual(out['recovered_window_p95_ms'], 20, 'one slow minute does not move the whole window')

    def test_the_check_cost_uses_the_captured_size_and_is_unavailable_without_one(self):
        # 1 ms per 500,000-byte tile is 2 ms per decoded MB: from each row (old runs) or from the capture by case.
        for sizes in (dict(decoded=500_000), dict(decoded=None, captured=[7, 500_000])):
            code, out = self.judged(**sizes)
            self.assertEqual((code, out['generator_check']['ms_per_decoded_mb']), (0, 2.0), sizes)
        # No size anywhere, one tile in two without a size (never counted as 0), or no tile big enough to time.
        for sizes in (dict(decoded=None), dict(decoded=(500_000, None)), dict(decoded=2000)):
            code, out = self.judged(**sizes)
            self.assertEqual((code, out['generator_check'], out['minute_miss_risk']['without_generator_check']), (0, 'unavailable', 'unavailable'), sizes)

    def test_a_missing_shard_or_a_short_minute_cannot_be_judged(self):
        code, out = self.judged(lost_shard=True)
        self.assertEqual((code, out['error']), (2, 'FileNotFoundError'))
        code, out = self.judged(short=(1050,))
        self.assertEqual((code, out['error'], out['detail']), (2, 'ValueError', 'minute 1050: 40 answered tiles'))


def guard_lines(*lines):
    return gzip.compress(b''.join(json.dumps(x).encode() + b'\n' for x in lines))


class Guard(unittest.TestCase):
    START = {'gateway': (0, False, True), 'postgres': (2, False, True), 'routing': (0, True, True), 'tiles': (0, False, False)}
    FLOORS = (2048 << 20, 5120 << 20)
    OK = (4096 << 20, 9000 << 20)

    def test_each_limit_is_named_when_crossed_and_nothing_else(self):
        self.assertEqual(guard.breaches(*self.OK, dict(self.START), self.START, self.FLOORS), [])
        self.assertEqual(guard.breaches(*self.OK, None, self.START, self.FLOORS), [], 'a second that reads no containers judges the host only')
        cases = {
            'memory_available_below_floor': lambda m, d, s: ((2047 << 20), d, s),
            'disk_available_below_floor': lambda m, d, s: (m, (5119 << 20), s),
            'serving_stopped:gateway': lambda m, d, s: (m, d, dict(s, gateway=(0, False, False))),
            'serving_stopped:tiles': lambda m, d, s: (m, d, {k: v for k, v in s.items() if k != 'tiles'}),
            'serving_restarted:postgres': lambda m, d, s: (m, d, dict(s, postgres=(3, False, True))),
            'serving_oom_killed:gateway': lambda m, d, s: (m, d, dict(s, gateway=(0, True, True))),
        }
        for name, change in cases.items():
            self.assertEqual(guard.breaches(*change(*self.OK, dict(self.START)), self.START, self.FLOORS), [name], name)
        self.assertEqual(guard.breaches(2048 << 20, 5120 << 20, dict(self.START), self.START, self.FLOORS), [], 'the floor itself is allowed')

    def test_a_trip_kills_the_generators_once_and_a_quiet_run_stops_on_its_time_or_sigterm(self):
        def drive(memory, seconds=30, term_at=None):
            now, killed = [0.0], []
            readings = iter(memory)
            handlers = {}
            with tempfile.TemporaryDirectory() as folder, mock.patch.object(guard.signal, 'signal', lambda sig, fn: handlers.update({sig: fn})):
                def sleep(s):
                    now[0] += s
                    if term_at is not None and now[0] >= term_at:
                        handlers[guard.signal.SIGTERM]()
                guard.main([folder + '/g.jsonl', str(seconds), 'maps.p14-oracle=R1'], sleep=sleep, clock=lambda: now[0],
                           read_host=lambda: (next(readings, 4096 << 20), 9000 << 20), read_serving=lambda: dict(self.START),
                           kill=lambda label: killed.append(label) or 10)
                data = Path(folder + '/g.jsonl').read_bytes()
            return [json.loads(x) for x in data.splitlines()], killed, oracle.guard_facts(gzip.compress(data))
        lines, killed, facts = drive([4096 << 20] * 12 + [1000 << 20])
        self.assertEqual(killed, ['maps.p14-oracle=R1'])
        self.assertEqual(lines[-1]['event'], 'tripped')
        self.assertEqual((lines[-1]['reasons'], lines[-1]['generators_killed']), (['memory_available_below_floor'], 10))
        self.assertEqual(facts['tripped'], ['memory_available_below_floor'])
        self.assertFalse(facts['stopped'], 'a tripped guard ends without a clean stop')
        self.assertEqual((facts['started'], facts['services'], facts['watches'], facts['memory_available_min']), (True, 4, 1, 1000 << 20))
        lines, killed, facts = drive([4096 << 20] * 5 + [3000 << 20])
        self.assertEqual((killed, [x['event'] for x in lines]), ([], ['started', 'watch', 'watch', 'watch', 'stopped']))
        self.assertEqual((facts['tripped'], facts['stopped'], facts['memory_available_min']), ([], True, 3000 << 20))
        lines, killed, facts = drive([], seconds=600, term_at=25)
        self.assertEqual([x['event'] for x in lines], ['started', 'watch', 'watch', 'stopped'], 'SIGTERM stops it within a second')
        text = Path(guard.__file__).read_text()
        self.assertNotIn('print(', text, 'the guard writes only its own lines')

    def test_an_unreadable_serving_set_is_named_and_fails_the_run(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(guard.signal, 'signal'):
            guard.main([folder + '/g.jsonl', '0', 'l'], sleep=lambda s: None, clock=lambda: 0.0, read_host=lambda: self.OK, read_serving=dict,
                       kill=lambda label: 0)
            facts = oracle.guard_facts(gzip.compress(Path(folder + '/g.jsonl').read_bytes()))
        self.assertEqual((facts['started'], facts['services'], facts['stopped']), (False, 0, True))


def passing_stress(seconds=264):
    """A complete P14-T006 stage as the controller sees it (no rows held: the recorder judges every row)."""
    public = oracle.cases(base.ready(), base.POSTAL, oracle.mix(T006))
    run = base.passing()
    total = seconds + 30
    kinds = oracle.expected_kinds(T006, total)
    names = sorted({c['endpoint'] for v in public.values() for c in v} | {e for kind in oracle.mix(T006) for e in oracle.SIGNED_BY_KIND.get(kind, ())})
    stage = run[1]
    stage.update(kinds=kinds, offered=sum(kinds.values()), completed=sum(kinds.values()), rows=sum(kinds.values()), setup=[dict(correct=True)] * 40,
                 endpoints={n: dict(run[1]['endpoints'].get(n) or next(iter(run[1]['endpoints'].values()))) for n in names})
    keepers = {f'bounded-{k}': dict(next(iter(run[3].values()))) for k in range(10)}
    results = []
    for k in range(10):
        offsets = oracle.acl_offsets_ms(T006, k, total * 1000)
        acl = [dict(probe=oracle.ACL_PROBES[j % 4], user=T006['users'][k], status=404, correct=True, scheduled_ms=o) for j, o in enumerate(offsets)]
        results.append(dict(acl=dict(rows=acl), readback=dict(complete=True, lost=0, rows=[dict(status=200, correct=True)] * 3)))
    rows = [dict(kind='write', user=u, status_class='2xx', correct=True) for u in T006['users'] for _ in range(total // 10)]
    samples = dict(lines=seconds // 10 + 2, in_window=seconds // 10, max_gap_s=10.0, errors=0)
    facts = dict(started=True, services=14, tripped=[], stopped=True, watches=seconds // 10, memory_available_min=8 << 30, disk_available_min=40 << 30)
    return [T006, stage, rows, keepers, public, *run[5:9], seconds, results, samples, facts]


class EvaluateStress(unittest.TestCase):
    def test_a_complete_stage_passes_the_controllers_assertions(self):
        ok, assertions = base.evaluate(*passing_stress())
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])
        for name in ('acl_probes_complete_without_breach', 'acknowledged_writes_read_back', 'schedule_offered_exactly', 'soak_samples_complete', 'safety_limits_held'):
            self.assertIn(name, assertions)
        self.assertNotIn('acl_sample_correct', assertions, 'a probe refused at saturation is the recorder\'s to judge (T7)')
        self.assertNotIn('all_offered_work_correct', assertions, 'refusals and budgets are the recorder\'s (T10)')

    def test_each_stepped_assertion_fails_on_its_own_defect(self):
        cases = {
            'schedule_offered_exactly': lambda r: r[1].update(rows=r[1]['rows'] - 1),
            'every_endpoint_answered': lambda r: r[1]['endpoints']['search_places'].update(offered=0),
            'soak_samples_complete': lambda r: r[11].update(max_gap_s=31.0),
            'acl_probes_complete_without_breach': lambda r: r[10][3]['acl']['rows'][2].update(status=200),
            'acknowledged_writes_read_back': lambda r: r[10][1]['readback'].update(lost=1),
            'safety_limits_held': lambda r: r[12].update(tripped=['memory_available_below_floor']),
            'mix_offered_as_declared': lambda r: r[1]['kinds'].update(map=r[1]['kinds']['map'] - 1),
        }
        for name, change in cases.items():
            run = passing_stress()
            change(run)
            ok, assertions = base.evaluate(*run)
            self.assertFalse(ok, name)
            self.assertEqual([k for k, v in assertions.items() if not v], [name], name)
        for change in (lambda r: r[10][3]['acl']['rows'].pop(), lambda r: r[10].pop()):
            run = passing_stress()
            change(run)
            self.assertFalse(base.evaluate(*run)[1]['acl_probes_complete_without_breach'])
        run = passing_stress()
        for row in run[10][4]['acl']['rows'][:5]:
            row.update(status=429, correct=False)
        self.assertTrue(base.evaluate(*run)[0], 'a probe refused under saturation is not a breach')
        for samples in (None, dict(lines=20, in_window=24, max_gap_s=10.0, errors=0), dict(lines=30, in_window=26, max_gap_s=10.0, errors=1)):
            run = passing_stress()
            run[11] = copy.deepcopy(samples)
            self.assertFalse(base.evaluate(*run)[1]['soak_samples_complete'], samples)
        for change in (dict(started=False), dict(services=11), dict(stopped=False), None):
            run = passing_stress()
            run[12] = None if change is None else dict(run[12], **change)
            self.assertFalse(base.evaluate(*run)[1]['safety_limits_held'], change)

    def test_unsent_signed_offers_are_counted_per_kind_and_never_judged_as_endpoints(self):
        # T14 (calibration 20261218T002145Z): 266 area_read and 92 write offers went unsent at saturation and carried
        # their kind as the endpoint; both endpoint assertions failed by construction.
        run = passing_stress()
        run[1]['endpoints'].update(area_read=dict(offered=266, correct=0, measured=0, classes={'unsent': 266}, p50_ms=None, p95_ms=None, p99_ms=None, max_ms=None),
                                   write=dict(offered=92, correct=0, measured=0, classes={'unsent': 92}, p50_ms=None, p95_ms=None, p99_ms=None, max_ms=None))
        ok, assertions = base.evaluate(*run)
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])
        self.assertEqual(oracle.UNSENT_LABELS, {'area_read', 'write'}, 'relation is its own endpoint; its unsent rows stay on it')
        for change in (lambda e: e['area_read']['classes'].update(unsent=265, timeout=1), lambda e: e.update(map_extra=dict(e['map'])),
                       lambda e: e.pop('area_get'), lambda e: e['write'].update(offered=0, classes={})):
            changed = copy.deepcopy(run)
            change(changed[1]['endpoints'])
            self.assertFalse(base.evaluate(*changed)[1]['every_endpoint_answered'], change)


if __name__ == '__main__':
    unittest.main()
