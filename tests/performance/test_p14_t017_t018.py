"""P14-T017 (cache drill) and P14-T018 (build drill): the VM side scripts, the controller's helpers and both recorders.

Side scripts run with fake clocks, readers and processes (no VM). Each recorder judges a synthetic run of record that
passes every gate of its Phase3 validation.md; each gate is then shown failing on its own planted defect while every
other gate holds. Planted defects in the code under test: tests/performance/mutations/p14_t017.json, p14_t018.json.
"""
import copy
import gzip
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import build_drill  # noqa: E402
import cache_drill  # noqa: E402
import p14_oracle  # noqa: E402


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R17 = load('execution/maps-priority/p14-t017-oracle/record.py', 'p14_t017_record_test')
R18 = load('execution/maps-priority/p14-t018-oracle/record.py', 'p14_t018_record_test')
TARGETS = {t['id']: t for t in json.loads((ROOT/'config/contracts/workloads.v1.json').read_text())['latency_targets']}
START = 1_800_000_000
GIB = 1 << 30


class Clock:
    """A fake clock that only moves when the script sleeps (or a fake job runs)."""
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(seconds, 0.01)


def lines_of(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


# ------------------------------------------------------------------ P14-T017 side script and controller
class CacheDrillScript(unittest.TestCase):
    def run_drill(self, instants, drop=None, readings=None):
        clock, out = Clock(START), tempfile.NamedTemporaryFile(suffix='.jsonl', delete=False).name
        caches = iter([(10 * GIB, GIB), (GIB // 4, GIB // 8)] * len(instants))
        cache_drill.main([out, '400', str(START * 1000), ','.join(map(str, instants))], sleep=clock.sleep, clock=clock, read_cache=lambda: next(caches),
                         drop_cache=drop or (lambda: None), read_databases=readings or (lambda: (dict(maps=dict(connections_by_state=dict(active=2), max_connections=100),
                                                                                                          nominatim=dict(connections_by_state=dict(idle=3), max_connections=40)), [])))
        return lines_of(out)

    def test_each_drop_lands_fifteen_seconds_before_its_burst_and_the_databases_are_read_every_second_around_it(self):
        at = [60000, 200000]
        lines = self.run_drill(at)
        drops = [x for x in lines if x['event'] == 'drop']
        self.assertEqual([x['planned_ms'] for x in drops], [START * 1000 + t - 15000 for t in at])
        self.assertTrue(all(x['error_kind'] is None and x['started_ms'] - x['planned_ms'] < 1000 and x['done_ms'] <= START * 1000 + at[i] for i, x in enumerate(drops)))
        for d in range(2):
            readings = [x for x in lines if x['event'] == 'databases' and x['drill'] == d]
            self.assertGreaterEqual(len(readings), 120)
            self.assertLessEqual(len(readings), 142)
        self.assertEqual(lines[-1], dict(lines[-1], event='stopped', drops=2))
        facts = p14_oracle.cache_drill_facts(gzip.compress('\n'.join(json.dumps(x) for x in lines).encode()), START * 1000, at)
        self.assertTrue(facts['started'] and facts['stopped'])
        self.assertTrue(all(x['dropped'] and x['done_before_burst'] and x['readings'] >= 120 and x['reading_errors'] == 0 for x in facts['drills']))
        self.assertEqual(facts['drills'][0]['databases']['maps'], dict(readings=facts['drills'][0]['readings'], max_client_connections=2, max_connections=100))

    def test_the_page_cache_excludes_shared_memory(self):
        text = 'MemTotal: 100 kB\nBuffers: 5 kB\nCached: 80 kB\nShmem: 30 kB\n'
        with mock.patch('builtins.open', mock.mock_open(read_data=text)):
            self.assertEqual(cache_drill.page_cache(), (50 * 1024, 5 * 1024))

    def test_a_drop_planned_between_two_readings_starts_on_its_instant(self):
        # the drop's plan falls 400 ms after a reading begins
        drops = [x for x in self.run_drill([60400, 200700]) if x['event'] == 'drop']
        self.assertEqual(len(drops), 2)
        self.assertTrue(all(x['started_ms'] - x['planned_ms'] < 50 for x in drops), [x['started_ms'] - x['planned_ms'] for x in drops])

    def test_a_failed_drop_and_a_failed_reading_are_finite_classes_never_messages(self):
        def boom():
            raise PermissionError('/proc/sys/vm/drop_caches secret detail')
        lines = self.run_drill([60000], drop=boom, readings=lambda: (_ for _ in ()).throw(OSError('host detail')))
        drop = next(x for x in lines if x['event'] == 'drop')
        self.assertEqual(drop['error_kind'], 'unexpected_PermissionError')
        self.assertTrue(all(x['errors'] == ['unexpected_OSError'] for x in lines if x['event'] == 'databases'))
        self.assertNotIn('detail', json.dumps(lines))
        facts = p14_oracle.cache_drill_facts(gzip.compress('\n'.join(json.dumps(x) for x in lines).encode()), START * 1000, [60000])
        self.assertFalse(facts['drills'][0]['dropped'])
        self.assertGreater(facts['drills'][0]['reading_errors'], 0)

    def test_a_session_answers_over_one_open_process_and_reopens_after_a_failure(self):
        # `cat`-like stand-ins for `docker exec -i ... psql`: the first answers twice, the second never, the third ends.
        answer = [sys.executable, '-uc', "import sys\nfor _ in sys.stdin: print('{\"max_connections\": 40}')"]
        silent, ended = [sys.executable, '-uc', 'import sys; sys.stdin.read()'], [sys.executable, '-c', '']
        real, opened = cache_drill.subprocess.Popen, []

        def popen(argv, **kwargs):
            opened.append(argv)
            return real(script[0], **kwargs)
        session = cache_drill.Session('nominatim', 'u', 'nominatim', 'select 1', host='/tmp')
        with mock.patch.object(cache_drill, 'service', side_effect=lambda name: container[0]), mock.patch.object(cache_drill.subprocess, 'Popen', popen):
            script, container = [answer], ['c1']
            self.assertEqual([session.read(), session.read()], [dict(max_connections=40)] * 2)
            self.assertEqual(opened, [['docker', 'exec', '-i', 'c1', 'psql', '-X', '-At', '-h', '/tmp', '-U', 'u', '-d', 'nominatim']])
            session.close()
            for script[0], kinds in ((silent, {'no_answer'}), (ended, {'session_ended', 'unexpected_BrokenPipeError'})):
                with self.assertRaises(cache_drill.ReadFailed) as caught:
                    session.read(timeout=0.3)
                self.assertIn(str(caught.exception), kinds)
                self.assertIsNone(session.process)
            script[0] = answer
            self.assertEqual(cache_drill.databases(dict(nominatim=session)), (dict(nominatim=dict(max_connections=40)), []))
            session.close()
            container[0] = None
            self.assertEqual(cache_drill.databases(dict(nominatim=session)), (dict(nominatim=None), ['nominatim:not_running']))

    def test_the_controller_and_the_generator_place_the_drills_alike(self):
        procedure = p14_oracle.PROCEDURES['P14-T017']
        self.assertEqual(p14_oracle.drill_instants(procedure, 1500), [330000, 730000, 1130000])  # p14-t017.test.mjs drillInstants
        self.assertEqual(R17.instants(1500), p14_oracle.drill_instants(procedure, 1500))
        self.assertEqual((procedure['full_stage'], procedure['full_seconds'], procedure['profile']), ('drill', 1500, 'p14-t017'))
        self.assertIn(('cache-drill.py', 'cache-drill.jsonl', '{at}', '{drills}'), procedure['side'])


# ------------------------------------------------------------------ P14-T017 recorder
SECONDS17 = 1500
AT17 = R17.instants(SECONDS17)


def run17():
    start_ms = START * 1000
    drops = [dict(event='drop', drill=d, planned_ms=start_ms + t - 2000, started_ms=start_ms + t - 1990, done_ms=start_ms + t - 1800,
                  cached_before=10 * GIB, cached_after=GIB, error_kind=None) for d, t in enumerate(AT17)]
    readings = [dict(event='databases', drill=d, errors=[], databases=dict(maps=dict(connections_by_state=dict(active=2, idle=1), max_connections=100),
                                                                          nominatim=dict(connections_by_state=dict(active=3), max_connections=40)))
                for d in range(3) for _ in range(130)]
    results = []
    for k in range(R17.SHARDS):
        burst = []
        for d in range(3):
            for kind, n in R17.BURST.items():
                for i in range(n):
                    endpoint = 'area_get' if kind == 'area_get' else kind
                    ok = dict(drill=d, kind=kind, endpoint=endpoint, index=i, status=200, status_class='2xx', refusal_code=None, correct=True,
                              cache_control='private, no-store' if kind == 'area_get' else 'public, max-age=60', set_cookie=False)
                    if kind == 'map' and i == 0:
                        burst.append(dict(ok, attempt=0, status=429, status_class='4xx', refusal_code='RATE_LIMITED', correct=False, cache_control=None))
                        burst.append(dict(ok, attempt=1))
                    else:
                        burst.append(dict(ok, attempt=0))
        acl = [dict(probe='acl_area_get_foreign', scheduled_ms=t + 5000 + 10000 * j, status=404, refusal_code='NOT_FOUND', correct=True) for t in AT17 for j in range(3)]
        results.append(dict(drills=dict(instants_ms=AT17, rows=burst), acl=dict(rows=acl), readback=dict(complete=True, lost=0, rows=[1, 2])))
    rows = [dict(scheduled_ms=s * 1000 + 500, kind=kind, endpoint=endpoint, status=200, correct=True, offered_elapsed_ms=ms)
            for s in range(30, 30 + SECONDS17) for kind, endpoint, ms in (('map', 'map', 40), ('postal', 'postal_neighbours', 60))]
    containers = dict(database='0:a', nominatim='0:b', gateway='0:c')
    report = dict(stage='drill', seconds=SECONDS17, stages=dict(drill=dict(start_epoch=START)), before=dict(release='r1', containers=containers),
                  after=dict(release='r1', containers=dict(containers)), guard=dict(tripped=[]), cleanup_after=dict(cleanup=dict(remaining=dict(containers=0, folders=0))),
                  cloudflare_check=dict(private_anonymous_status=401, private_cache_status='DYNAMIC', public_tile_matches_capture=True))
    return dict(report=report, results=results, lines=drops + readings, rows=rows)


def gates17(run):
    return R17.gates_for(run['report'], run['results'], run['lines'], iter(run['rows']), TARGETS, SECONDS17)[0]


def break17_g1(run):
    run['lines'][1]['started_ms'] += 5000
    run['lines'][1]['done_ms'] = run['lines'][1]['started_ms'] + 100


def break17_g1_cache(run):
    run['lines'][0]['cached_after'] = run['lines'][0]['cached_before']


def break17_g2(run):
    for result in run['results']:
        rows = result['drills']['rows']
        result['drills']['rows'] = [x for x in rows if x['status'] != 429]
        for x in result['drills']['rows']:
            x['attempt'] = 0


def break17_g3(run):
    row = run['results'][2]['drills']['rows'][-1]
    row.update(status=502, status_class='5xx', correct=False)


def break17_g3_retry(run):
    rows = run['results'][0]['drills']['rows']
    rows.append(dict(rows[-1], attempt=1))   # re-sent after a 200


def break17_g4(run):
    run['lines'][5]['databases']['maps']['connections_by_state']['active'] = 97


def break17_g4_restart(run):
    run['report']['after']['containers']['nominatim'] = '1:b'
break17_g4_restart.also = ['g9_safety_release_and_cleanup']   # a restarted container also changes the serving set


def break17_g5(run):
    for row in run['rows']:
        if AT17[0] <= row['scheduled_ms'] < AT17[0] + 10000 and row['kind'] == 'map':
            row.update(status=504, correct=False)


def break17_g6(run):
    for row in run['rows']:
        if row['scheduled_ms'] >= AT17[2] + 130000 and row['endpoint'] == 'postal_neighbours':
            row['offered_elapsed_ms'] = 500


def break17_g6_shed(run):
    for row in run['rows']:     # explicit refusals of rated traffic after the impact window: not a recovery
        if row['scheduled_ms'] >= AT17[2] + 130000 and row['kind'] == 'map' and row['scheduled_ms'] % 3000 == 500:
            row.update(status=503, refusal_code='TILE_BUSY', correct=False)


def break17_g6_next_drop(run):
    for row in run['rows']:     # shed in the last seconds before the next drop: still steady, the cache is whole
        if AT17[1] - 25000 <= row['scheduled_ms'] < AT17[1] - 15000 and row['kind'] == 'map':
            row.update(status=503, refusal_code='TILE_BUSY', correct=False)


def break17_g7(run):
    run['results'][3]['acl']['rows'][0].update(status=200, correct=False)


def break17_g7_mixed(run):
    next(x for x in run['results'][1]['drills']['rows'] if x['kind'] == 'postal' and x['status'] == 200)['set_cookie'] = True


def break17_g7_storable(run):
    next(x for x in run['results'][1]['drills']['rows'] if x['kind'] == 'search' and x['status'] == 200)['cache_control'] = 'private, max-age=60'


def break17_g7_cloudflare(run):
    run['report']['cloudflare_check']['private_cache_status'] = 'HIT'


def break17_g8(run):
    run['results'][4]['readback']['lost'] = 1


def break17_g9(run):
    run['report']['guard']['tripped'] = ['memory']


def break17_g9_cleanup(run):
    run['report']['cleanup_after']['cleanup']['remaining']['containers'] = 1


DEFECTS17 = {
    'g1_cache_dropped_before_every_burst': (break17_g1, break17_g1_cache),
    'g2_stampede_exceeded_admission_and_was_shed': (break17_g2,),
    'g3_burst_answers_correct_or_explicitly_shed': (break17_g3, break17_g3_retry),
    'g4_databases_never_collapsed': (break17_g4, break17_g4_restart),
    'g5_impact_windows_correct_and_explicit': (break17_g5,),
    'g6_reference_and_recovery_within_budgets': (break17_g6, break17_g6_shed, break17_g6_next_drop),
    'g7_no_private_public_mixing': (break17_g7, break17_g7_mixed, break17_g7_storable, break17_g7_cloudflare),
    'g8_no_acknowledged_write_lost': (break17_g8,),
    'g9_safety_release_and_cleanup': (break17_g9, break17_g9_cleanup),
}


class Recorder17(unittest.TestCase):
    def test_a_clean_drill_passes_every_gate(self):
        gates = gates17(run17())
        self.assertEqual(sorted(gates), sorted(DEFECTS17))
        self.assertTrue(all(gates.values()), gates)

    def test_each_gate_fails_alone_on_its_own_defect(self):
        base = run17()
        for gate, defects in DEFECTS17.items():
            for defect in defects:
                with self.subTest(defect=defect.__name__):
                    run = copy.deepcopy(base)
                    defect(run)
                    gates = gates17(run)
                    self.assertEqual([k for k, v in gates.items() if not v], [gate] + getattr(defect, 'also', []))

    def test_a_private_burst_read_must_say_private_and_no_store(self):
        # K10 set the private burst to 0 for the run of record; the check stays correct if it is ever re-enabled.
        row = dict(drill=0, kind='area_get', endpoint='area_get', index=0, attempt=0, status=200, correct=True, set_cookie=False)
        judge = lambda cc: R17.judge_bursts([dict(drills=dict(rows=[dict(row, cache_control=cc)]))], [0])[0]['private_mixed']  # noqa: E731
        self.assertEqual([judge('private, no-store'), judge('private, max-age=60'), judge('public, max-age=60'), judge(None)], [0, 1, 1, 1])

    def test_a_run_that_is_not_the_frozen_drill_is_not_recordable(self):
        report = dict(stage='drill', seconds=1500, validation_sha256='v', errors=[], assertions=dict(a=True), drills=dict(instants_ms=AT17))
        with mock.patch.object(R17, 'sha_file', return_value='v'):
            self.assertEqual(R17.recordable(report, 1500, False), [])
            self.assertEqual(R17.recordable(dict(report, seconds=600), 600, False), ['not_the_full_drill_stage', 'drill_instants_differ'])
            self.assertEqual(R17.recordable(dict(report, assertions=dict(a=False)), 1500, False), ['controller_assertions_failed:a'])
            self.assertEqual(R17.recordable(dict(report, errors=[1]), 1500, False), ['controller_errors'])
            self.assertEqual(R17.recordable(report, 1500, True), ['scaled_is_for_bounded_runs'])
        with mock.patch.object(R17, 'sha_file', return_value='w'):
            self.assertEqual(R17.recordable(report, 1500, False), ['validation_changed_since_the_run'])


# ------------------------------------------------------------------ P14-T018 side script and controller
class FakeProcess:
    def __init__(self, clock, seconds, stdout, code, folder):
        self.clock, self.until, self.stdout, self.returncode_final, self.returncode, self.folder = clock, clock.now + seconds, stdout, code, None, folder
        Path(folder).mkdir(parents=True, exist_ok=True)
        (Path(folder)/'memory-peak.txt').write_text('3000000000\n')
        (Path(folder)/'memory-events.txt').write_text('low 0\noom_kill 0\n')
        (Path(folder)/'scratch.bin').write_bytes(b'x' * 1000)
        self.signals = []

    def poll(self):
        if self.clock.now >= self.until:
            self.returncode = self.returncode_final
        return self.returncode

    def send_signal(self, sig):
        self.signals.append(sig)
        self.returncode = -15

    def communicate(self, timeout=None):
        return self.stdout, None


class BuildDrillScript(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir/'work').mkdir()

    def run_drill(self, jobs, outcomes, seconds=4000):
        clock, out, made = Clock(START), self.dir/'drill.jsonl', []
        plan = dict(binary='/b', source='/s', water='/w', profile='/p', work=str(self.dir/'work'),
                    jobs=[dict(name=n, expect=e, offset_s=o, policy=f'/{n}.json', policy_sha256='a' * 64, approval=f'/{n}.approval.json') for n, e, o in jobs])
        (self.dir/'plan.json').write_text(json.dumps(plan))

        def popen(argv, **_):
            name = Path(argv[argv.index('--output') + 1]).name
            made.append(argv)
            return FakeProcess(clock, *outcomes[name], argv[argv.index('--output') + 1])
        build_drill.main([str(out), str(seconds), str(START * 1000), str(self.dir/'plan.json')], sleep=clock.sleep, clock=clock, popen=popen,
                         read_cgroup=lambda: dict(cpu_usage_usec=1, memory_current=2 * GIB, memory_max=str(4 * GIB), cpu_max='100000 100000', cpu_weight='1'),
                         read_free=lambda path: 80 * GIB)
        return lines_of(out), made

    def test_each_job_starts_on_its_offset_once_is_sampled_and_its_folder_removed(self):
        built = json.dumps(dict(run_id='x', result=dict(archive_sha256='f' * 64, archive_bytes=3 * GIB, activated=False)))
        lines, made = self.run_drill([('candidate', 'complete', 630), ('exhaust_disk', 'disk', 2000)],
                                     dict(candidate=(900, 'log line\n' + built + '\n', 0),
                                          exhaust_disk=(60, json.dumps(dict(status='rejected', code='JOB_DISK_QUOTA', activated=False)) + '\n', 1)))
        self.assertEqual(len(made), 2, 'one start per job, never a retry')
        self.assertEqual(made[0][1:], ['--source', '/s', '--water', '/w', '--profile', '/p', '--output', str(self.dir/'work/candidate'), '--policy', '/candidate.json',
                                       '--policy-sha256', 'a' * 64, '--approval', '/candidate.approval.json'])
        starts = {x['job']: x for x in lines if x['event'] == 'start'}
        self.assertTrue(all(abs(starts[j]['started_ms'] - (START + o) * 1000) < 1000 for j, o in (('candidate', 630), ('exhaust_disk', 2000))))
        exits = {x['job']: x for x in lines if x['event'] == 'exit'}
        self.assertEqual(exits['candidate']['result'], dict(status='built', code=None, activated=False, archive_bytes=3 * GIB))
        self.assertEqual(exits['exhaust_disk']['result'], dict(status='rejected', code='JOB_DISK_QUOTA', activated=False, archive_bytes=None))
        self.assertEqual((exits['candidate']['memory_peak'], exits['candidate']['oom_kills'], exits['candidate']['workspace_peak']), (3000000000, 0, 1000 + len('3000000000\n') + len('low 0\noom_kill 0\n')))
        self.assertTrue(all(x['remaining'] is False for x in lines if x['event'] == 'removed'))
        self.assertFalse((self.dir/'work/candidate').exists())
        self.assertGreaterEqual(sum(1 for x in lines if x['event'] == 'sample' and x['job'] == 'candidate'), 900 // 5 - 1)
        facts = p14_oracle.build_drill_facts(gzip.compress('\n'.join(json.dumps(x) for x in lines).encode()))
        self.assertEqual(sorted(facts['jobs']), ['candidate', 'exhaust_disk'])
        self.assertTrue(all(j['started'] and j['removed'] is True and j['exit'] for j in facts['jobs'].values()))
        self.assertEqual(facts['jobs']['candidate']['caps'], [['100000 100000', str(4 * GIB), '1']])

    def test_a_job_still_running_at_the_window_end_is_stopped_and_a_later_one_skipped(self):
        lines, made = self.run_drill([('candidate', 'complete', 10), ('exhaust_memory', 'memory', 200)], dict(candidate=(5000, '', 0)), seconds=100)
        self.assertEqual(len(made), 1)
        exit_line = next(x for x in lines if x['event'] == 'exit')
        self.assertEqual((exit_line['exit_code'], exit_line['result']['status']), (-15, 'none'))
        self.assertIn(dict(event='skipped', job='exhaust_memory', reason='window_ended'), [{k: v for k, v in x.items() if k != 't'} for x in lines])

    def test_the_builder_is_found_by_the_label_it_really_carries(self):
        # run.go labels the container maps-national-<run id>: the drill's job name never matched, so no cap was ever read
        # (P14-T018 calibration, 18 Dec 2026).
        self.assertIn('"mapsservice.national.job=" + name', (ROOT/'internal/nationaltiles/run.go').read_text())
        for ids, found in (('', False), ('a' * 64, True), ('a' * 64 + '\n' + 'b' * 64, False)):
            with mock.patch.object(build_drill, 'run', return_value=mock.Mock(stdout=ids)) as run:
                self.assertEqual(build_drill.builder_cgroup() is not None, found)
            self.assertEqual(run.call_args.args[0][-1], 'label=mapsservice.national.job')

    def test_a_result_code_that_is_not_a_finite_code_is_dropped(self):
        self.assertEqual(build_drill.result_line(json.dumps(dict(status='rejected', code='/opt/maps secret', activated=False)))['code'], None)
        self.assertEqual(build_drill.result_line('no json at all')['status'], 'none')


class BuildController(unittest.TestCase):
    def test_a_calibration_needs_a_finished_build_and_its_caps(self):
        def facts(status='built', code=None, caps=([1, 2],), memory='ENGINE_MEMORY_LIMIT', kills=0, disk='JOB_DISK_QUOTA', held=None):
            return dict(jobs=dict(candidate=dict(caps=list(caps), exit=dict(result=dict(status=status, code=code))), m=dict(ended(memory, kills), at_memory_limit=held), d=ended(disk)))

        def ended(code, kills=0):
            return dict(exit=dict(result=dict(status='rejected', code=code), oom_kills=kills))
        exhaust = [dict(name='m', expect='memory'), dict(name='d', expect='disk')]
        p14_oracle.require_built(facts(), exhaust)
        p14_oracle.require_built(facts(memory='ENGINE_BUILD_FAILED', kills=1), exhaust)
        p14_oracle.require_built(facts(memory='CANCELLED_OR_DEADLINE', held=0.97), exhaust)
        for bad, text in ((facts('rejected', 'MEMORY_MEASUREMENT_INVALID'), 'calibration_not_built:MEMORY_MEASUREMENT_INVALID'),
                          (facts(caps=()), 'calibration_caps_not_read'), (dict(jobs={}), 'calibration_not_built'),
                          (facts(memory='CANCELLED_OR_DEADLINE', held=0.5), 'calibration_m_not_contained:CANCELLED_OR_DEADLINE'), (facts(disk=None), 'calibration_d_not_contained')):
            with self.assertRaisesRegex(RuntimeError, text):
                p14_oracle.require_built(bad, exhaust)

    def test_the_preflight_refuses_a_workspace_on_the_databases_volume(self):
        import contextlib
        import io
        import os
        real = os.stat
        for same, free, water, fits in ((False, 30 * GIB, 'abc', True), (True, 30 * GIB, 'abc', False), (False, 27 * GIB, 'abc', False), (False, 30 * GIB, 'other', False)):
            with self.subTest(same=same, free=free, water=water), tempfile.TemporaryDirectory() as folder:
                data, work, out = folder, folder + '/w', io.StringIO()
                done = lambda argv, **_: mock.Mock(returncode=0, stdout='abc  x\n' if argv[0] == 'sha256sum' else '')  # noqa: E731
                stat = lambda path, **k: mock.Mock(st_dev=2 if path == work and not same else 1) if path in (data, work) else real(path, **k)  # noqa: E731
                with mock.patch('subprocess.run', done), mock.patch('os.stat', stat), mock.patch('os.makedirs'), \
                        mock.patch('os.statvfs', return_value=mock.Mock(f_bavail=free, f_frsize=1, f_blocks=40 * GIB)), \
                        mock.patch('builtins.open', mock.mock_open(read_data='MemAvailable: 1 kB\n')), mock.patch('sys.argv', ['-', 's', 'abc', 'w', water, 'i', data, work, str(28 * GIB)]), \
                        contextlib.redirect_stdout(out):
                    exec(compile(p14_oracle.BUILD_PREFLIGHT, 'preflight', 'exec'), {})
                self.assertIs(json.loads(out.getvalue().split('=', 1)[1])['fits'], fits)

    FROZEN = dict(json.loads((ROOT/'execution/maps-priority/p14-t018-oracle/build-plan.json').read_text()), candidate_timeout_s=1800)

    def test_every_policy_is_inside_the_decoder_bounds_and_the_adopted_same_host_caps(self):
        policies = p14_oracle.build_policies(self.FROZEN, 1800)
        self.assertEqual(sorted(policies), ['candidate', 'exhaust_disk', 'exhaust_memory'])
        pin = p14_oracle.planetiler_image()
        for name, p in policies.items():
            with self.subTest(name):
                # internal/nationaltiles/policy.go DecodePolicy bounds
                self.assertEqual(p['engine_image'], pin)
                self.assertTrue(512 << 20 <= p['memory_bytes'] <= 4 * GIB and 128 <= p['heap_mib'] and (p['heap_mib'] << 20) <= p['memory_bytes'] - (256 << 20))
                self.assertTrue(1 <= p['cpus'] <= 2 and p['disk_bytes'] <= 40 * GIB and 16 <= p['archive_bytes'] <= min(12 * GIB, p['disk_bytes']))
                self.assertTrue(8 * GIB <= p['minimum_host_free_bytes'] <= 32 * GIB and 1 <= p['timeout_seconds'] <= 5400 and p['local_development_only'] is True)
                # production-workload.v1.json build_isolation: at most 1 CPU, 4 GiB and 20 GiB of scratch
                self.assertTrue(p['cpus'] == 1 and p['memory_bytes'] <= 4 * GIB and p['disk_bytes'] <= 20 * GIB)
        self.assertRegex(p['water_sha256'], '^[0-9a-f]{64}$')
        self.assertEqual(policies['candidate']['profile_sha256'], p14_oracle.load.sha(p14_oracle.BUILD_PROFILE))
        self.assertLess(policies['exhaust_memory']['memory_bytes'], policies['candidate']['memory_bytes'])
        self.assertLess(policies['exhaust_disk']['disk_bytes'], policies['candidate']['disk_bytes'])

    def test_the_approval_binds_the_policy_and_never_authorises_production(self):
        raw = json.dumps(p14_oracle.build_policies(self.FROZEN, 1800)['candidate']).encode()
        a = p14_oracle.build_approval(raw, 'Reviewer Name')
        self.assertEqual((a['schema_version'], a['source_use'], a['source_use_reviewed'], a['resource_limits_authorized'], a['production_authorized']),
                         (1, 'inactive_local_basemap_development', True, True, False))
        self.assertEqual(a['policy_sha256'], p14_oracle.hashlib.sha256(raw).hexdigest())
        self.assertEqual(a['source_sha256'], json.loads(raw)['source_sha256'])

    def test_jobs_follow_the_frozen_plan_and_the_run_length_waits_for_the_calibration(self):
        self.assertEqual(p14_oracle.build_jobs(self.FROZEN, 30), [('candidate', 'complete', 630), ('exhaust_memory', 'memory', 2550), ('exhaust_disk', 'disk', 3150)])
        self.assertEqual(p14_oracle.build_seconds(self.FROZEN), 600 + 1800 + 120 + 600 + 600 + 300)
        self.assertIsNone(p14_oracle.build_seconds(dict(self.FROZEN, candidate_timeout_s=None)))
        self.assertEqual(R18.seconds_of(self.FROZEN), p14_oracle.build_seconds(self.FROZEN))


# ------------------------------------------------------------------ P14-T018 recorder
class ExhaustedVariant(unittest.TestCase):
    def test_a_deadline_counts_only_for_memory_held_at_its_own_proved_limit(self):
        limit = 512 << 20
        memory, disk = dict(expect='memory', memory_bytes=limit), dict(expect='disk')

        def job(code, seen=(), cap=limit, kills=0):
            return dict(exit=dict(result=dict(code=code), oom_kills=kills), memory=list(seen), caps={('100000 100000', str(cap), '1')})
        held, slack = [limit] * 9 + [0], [limit] * 8 + [0, 0]
        for variant, j, want in ((memory, job('ENGINE_MEMORY_LIMIT'), True), (memory, job('ENGINE_BUILD_FAILED', kills=1), True), (disk, job('JOB_DISK_QUOTA'), True),
                                 (memory, job('CANCELLED_OR_DEADLINE', held), True), (memory, job('CANCELLED_OR_DEADLINE', slack), False),
                                 (memory, job('CANCELLED_OR_DEADLINE'), False), (memory, job('CANCELLED_OR_DEADLINE', held, cap=4 * GIB), False),
                                 (memory, job('ENGINE_BUILD_FAILED', held), False), (disk, job('CANCELLED_OR_DEADLINE', held), False)):
            self.assertIs(R18.exhausted(variant, j), want, j)


FROZEN18 = BuildController.FROZEN
JOBS18 = dict(candidate=(630, 2000), exhaust_memory=(2550, 2700), exhaust_disk=(3150, 3250))


def samples18(gateway_cores=1.0):
    out = []
    for s in range(0, 700):
        out += [f't {START + s}.0', f'cpu {100 * s} 0 {100 * s} {1000 * s} 0 0 0 0', 'n g1 /maps-staging-gateway-1', 'n p0 /p14-gen-0', 'n b1 /candidate',
                f'c g1 usage_usec={int(gateway_cores * 1e6 * s)}', f'c p0 usage_usec={int(3e6 * s)}']
    return '\n'.join(out) + '\n'


def run18():
    start_ms, lines = START * 1000, [dict(event='started')]
    for job, (a, b) in JOBS18.items():
        lines.append(dict(event='start', job=job, planned_ms=start_ms + a * 1000, started_ms=start_ms + a * 1000))
        cap = str(4 * GIB) if job == 'candidate' else str(GIB)
        lines += [dict(event='sample', job=job, builder=dict(cpu_max='100000 100000', memory_max=cap, cpu_weight='1', memory_current=GIB)) for _ in range(3)]
        result = dict(candidate=dict(status='built', code=None, activated=False, archive_bytes=3 * GIB),
                      exhaust_memory=dict(status='rejected', code='ENGINE_MEMORY_LIMIT', activated=False, archive_bytes=None),
                      exhaust_disk=dict(status='rejected', code='JOB_DISK_QUOTA', activated=False, archive_bytes=None))[job]
        lines.append(dict(event='exit', t=START + b, job=job, exit_code=0 if job == 'candidate' else 1, result=result, memory_peak=3 * GIB, oom_kills=0,
                          workspace_peak=15 * GIB, seconds=b - a))
        lines.append(dict(event='removed', job=job, remaining=False))
    lines.append(dict(event='stopped'))
    rows = [dict(scheduled_ms=s * 1000 + 500, kind=kind, endpoint=endpoint, status=200, correct=True, offered_elapsed_ms=ms)
            for s in range(30, 4050) for kind, endpoint, ms in (('map', 'map', 40), ('postal', 'postal_neighbours', 60))]
    results = [dict(acl=dict(rows=[dict(probe='acl_area_get_foreign', scheduled_ms=60000, status=404, refusal_code='NOT_FOUND')]),
                    readback=dict(complete=True, lost=0, rows=[1])) for _ in range(R18.SHARDS)]
    containers = dict(database='0:a', nominatim='0:b')
    report = dict(stage='build', stages=dict(build=dict(start_epoch=START)), build_preflight=dict(work_on_its_own_volume=True, work_free=36 * GIB, work_free_fraction=0.8, data_free_fraction=0.4),
                  before=dict(release='r1', containers=containers), after=dict(release='r1', containers=dict(containers)), guard=dict(tripped=[]),
                  build_guard=dict(tripped=[]), build_cleanup=dict(folder=0, containers=0), cleanup_after=dict(cleanup=dict(remaining=dict(containers=0))),
                  capacity=dict(data_folders=dict(search=1), maps_database=dict(total=10, indexes=4), search_database=dict(total=100, indexes=40),
                                images_in_use_bytes=5, images_retained_bytes=2, images_retained=1, replicas=dict(gateway=1)))
    return dict(report=report, results=results, lines=lines, rows=rows, samples=samples18())


def gates18(run):
    return R18.gates_for(run['report'], run['results'], run['lines'], iter(run['rows']), run['samples'], TARGETS, FROZEN18)[0]


def job_line(run, job, event):
    return next(x for x in run['lines'] if x.get('job') == job and x['event'] == event)


def break18_g1(run):
    run['report']['build_preflight']['data_free_fraction'] = 0.15


def break18_g1_volume(run):
    run['report']['build_preflight']['work_on_its_own_volume'] = False


def break18_g1_work(run):
    run['report']['build_preflight']['work_free'] = 27 * GIB


def break18_g1_busy(run):
    run['samples'] = samples18(gateway_cores=3.0)


def break18_g2(run):
    job_line(run, 'candidate', 'exit')['workspace_peak'] = 21 * GIB


def break18_g2_oom(run):
    job_line(run, 'candidate', 'exit')['oom_kills'] = 1


def break18_g2_caps(run):
    job_line(run, 'candidate', 'sample')['builder']['cpu_max'] = 'max 100000'


def break18_g2_weight(run):
    job_line(run, 'candidate', 'sample')['builder']['cpu_weight'] = '100'


def break18_g2_activated(run):
    job_line(run, 'candidate', 'exit')['result']['activated'] = True


def break18_g3(run):
    for row in run['rows']:
        if 700000 <= row['scheduled_ms'] < 1900000 and row['endpoint'] == 'postal_neighbours':
            row['offered_elapsed_ms'] = 75    # 25% above the baseline's 60 ms, still under the 120 ms target


def break18_g3_429(run):
    next(r for r in run['rows'] if r['scheduled_ms'] > 1000000)['status'] = 429


def break18_g4(run):
    job_line(run, 'exhaust_memory', 'exit')['result'].update(status='other', code=None)


def break18_g4_disk(run):
    job_line(run, 'exhaust_disk', 'exit').update(exit_code=0)


def break18_g4_serving(run):
    for row in run['rows']:
        if 3150000 <= row['scheduled_ms'] < 3200000 and row['kind'] == 'map':
            row.update(status=503)


def break18_g5(run):
    run['report']['after']['release'] = 'r2'


def break18_g5_lost(run):
    run['results'][2]['readback']['lost'] = 1


def break18_g6(run):
    i = run['lines'].index(job_line(run, 'exhaust_disk', 'start'))
    run['lines'].insert(i + 1, dict(run['lines'][i]))       # a second start: a retry


def break18_g6_cleanup(run):
    run['report']['build_cleanup']['folder'] = 1


def break18_g7(run):
    run['report']['build_guard']['tripped'] = ['disk']


def break18_g8(run):
    run['report']['capacity']['search_database'] = None


DEFECTS18 = {
    'g1_eligible_at_start': (break18_g1, break18_g1_volume, break18_g1_work, break18_g1_busy),
    'g2_candidate_built_within_caps': (break18_g2, break18_g2_oom, break18_g2_caps, break18_g2_weight, break18_g2_activated),
    'g3_serving_interference_bounded_during_candidate': (break18_g3, break18_g3_429),
    'g4_exhaustion_contained': (break18_g4, break18_g4_disk, break18_g4_serving),
    'g5_active_release_intact': (break18_g5, break18_g5_lost),
    'g6_no_automatic_retry_and_cleaned': (break18_g6, break18_g6_cleanup),
    'g7_guards_held': (break18_g7,),
    'g8_capacity_report_complete': (break18_g8,),
}


class Recorder18(unittest.TestCase):
    def test_a_clean_build_drill_passes_every_gate_and_reports_capacity_without_a_price(self):
        run = run18()
        gates, derived = R18.gates_for(run['report'], run['results'], run['lines'], iter(run['rows']), run['samples'], TARGETS, FROZEN18)
        self.assertEqual(sorted(gates), sorted(DEFECTS18))
        self.assertTrue(all(gates.values()), gates)
        self.assertEqual(derived['baseline_serving_utilisation'], 0.25, 'the generator and the builder are not serving')
        self.assertIsNone(derived['capacity_report']['price'])
        self.assertEqual(derived['capacity_report']['scratch_peak_bytes'], 15 * GIB)

    def test_each_gate_fails_alone_on_its_own_defect(self):
        base = run18()
        for gate, defects in DEFECTS18.items():
            for defect in defects:
                with self.subTest(defect=defect.__name__):
                    run = copy.deepcopy(base)
                    defect(run)
                    gates = gates18(run)
                    self.assertEqual([k for k, v in gates.items() if not v], [gate])

    def test_a_run_that_is_not_the_frozen_build_stage_is_not_recordable(self):
        seconds = R18.seconds_of(FROZEN18)
        report = dict(stage='build', seconds=seconds, validation_sha256='v', build_plan=dict(frozen_sha256='v'), errors=[], assertions=dict(a=True))
        with mock.patch.object(R18.DRILL, 'sha_file', return_value='v'):
            self.assertEqual(R18.recordable(report, FROZEN18, False), [])
            self.assertEqual(R18.recordable(dict(report, seconds=600), FROZEN18, False), ['not_the_full_build_stage'])
            self.assertEqual(R18.recordable(report, dict(FROZEN18, candidate_timeout_s=None), False), ['not_the_full_build_stage'])
            self.assertEqual(R18.recordable(dict(report, assertions=dict(a=False)), FROZEN18, False), ['controller_assertions_failed:a'])
        with mock.patch.object(R18.DRILL, 'sha_file', side_effect=lambda path: 'w' if str(path).endswith('build-plan.json') else 'v'):
            self.assertEqual(R18.recordable(report, FROZEN18, False), ['build_plan_changed_since_the_run'])


if __name__ == '__main__':
    unittest.main()
