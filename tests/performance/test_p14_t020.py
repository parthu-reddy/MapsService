"""P14-T020: the VM-side scale drill against a fake docker, and the recorder's gates, each failing alone."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_services  # noqa: E402
import p14_oracle  # noqa: E402
import scale_drill  # noqa: E402
import stack  # noqa: E402

spec = importlib.util.spec_from_file_location('p14_t020_record', ROOT/'execution/maps-priority/p14-t020-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)


class FakeDocker:
    """Just enough of `docker` and `docker compose` for the drill: replicas per service, networks, start, kill."""
    def __init__(self):
        self.n = 0
        self.containers = {}
        self.calls = []
        for service in ('edge', 'valhalla'):
            self.create(service, 1, True)

    def create(self, service, number, running):
        self.n += 1
        cid = f'c{self.n}'.ljust(64, '0')
        self.containers[cid] = dict(service=service, number=number, running=running, disconnected=False)
        return cid

    def __call__(self, argv, timeout):
        self.calls.append(argv)
        out = ''
        if argv[:2] == ['docker', 'ps']:
            service = argv[-2 if argv[-1] == '-a' else -1].rsplit('=', 1)[1]
            out = '\n'.join(c for c, v in self.containers.items() if v['service'] == service and (v['running'] or argv[-1] == '-a'))
        elif argv[:2] == ['docker', 'inspect']:
            v = self.containers[argv[2]]
            out = json.dumps([dict(State=dict(Running=v['running'], Pid=1, FinishedAt=v.get('finished_at', '0001-01-01T00:00:00Z')), Image='sha256:a', Mounts=[],
                                   Config=dict(Labels={'com.docker.compose.container-number': str(v['number']), 'com.docker.compose.config-hash': 'h'}))])
        elif argv[:2] == ['docker', 'kill']:
            v = self.containers[argv[-1]]
            if not v['running']:
                return SimpleNamespace(returncode=1, stdout='', stderr='container is not running')
            v['running'] = False
            v['finished_at'] = '2026-12-20T03:00:00.123456789Z'
        elif argv[:2] == ['docker', 'start']:
            self.containers[argv[-1]]['running'] = True
        elif argv[:3] == ['docker', 'network', 'disconnect']:
            self.containers[argv[-1]]['disconnected'] = True
        elif argv[:3] == ['docker', 'network', 'connect']:
            self.containers[argv[-1]]['disconnected'] = False
        elif argv[:2] == ['docker', 'logs']:
            v = self.containers[argv[-1]]
            out = '' if v['disconnected'] else '2026/12/19 02:43:58 INFO service listening service=edge operation=service_startup stage=listen\n{"msg":"request_completed"}\n'
        elif argv[0] == 'compose':
            start = '--no-start' not in argv
            for i, a in enumerate(argv):
                if a == '--scale':
                    service, want = argv[i + 1].split('=')
                    have = [c for c, v in self.containers.items() if v['service'] == service]
                    for number in range(len(have) + 1, int(want) + 1):
                        self.create(service, number, start)
                    for c in have[int(want):]:
                        del self.containers[c]
                    if start:
                        for c, v in self.containers.items():
                            if v['service'] == service:
                                v['running'] = True
        return SimpleNamespace(returncode=0, stdout=out, stderr='')


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def drive(fake, seconds=900):
    clock = Clock()
    docker = scale_drill.Docker('compose', run=fake)
    docker.received = lambda pid: int(clock.now * 1000)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'drill.jsonl'
        scale_drill.main([str(path), str(seconds), str(int(clock.now * 1000))], docker=docker, sleep=clock.sleep, clock=clock)
        return [json.loads(line) for line in path.read_text().splitlines()]


class GuardReplicas(unittest.TestCase):
    def test_a_stopped_replica_is_not_the_service_stopped_in_either_order(self):
        import stress_guard
        up, down = 'edge 0 false true', 'edge 0 false false'
        start = stress_guard.fold([up])
        for lines in ([up, down], [down, up]):
            self.assertEqual(stress_guard.breaches(9 << 30, 9 << 30, stress_guard.fold(lines), start, (0, 0)), [])
        self.assertEqual(stress_guard.breaches(9 << 30, 9 << 30, stress_guard.fold([down, down]), start, (0, 0)), ['serving_stopped:edge'])
        self.assertEqual(stress_guard.breaches(9 << 30, 9 << 30, stress_guard.fold([up, 'edge 3 false true']), start, (0, 0)), ['serving_restarted:edge'])
        self.assertEqual(stress_guard.breaches(9 << 30, 9 << 30, stress_guard.fold([up, 'edge 0 true true']), start, (0, 0)), ['serving_oom_killed:edge'])


class EdgeLog(unittest.TestCase):
    def test_the_listener_line_of_the_real_edge_is_recognised_and_a_request_alone_is_not(self):
        real = '2026/12/19 02:43:58 INFO service listening service=edge operation=service_startup stage=listen run_id=X duration_seconds=0.2\n'
        def docker(text):
            return scale_drill.Docker('c', run=lambda argv, timeout: SimpleNamespace(returncode=0, stdout=text, stderr=''))
        self.assertEqual(docker(real + '{"msg":"request_completed"}\n').edge_log('c', 0), (1, True))
        self.assertEqual(docker('{"msg":"request_completed"}\n').edge_log('c', 0), (1, False))


class Placeholders(unittest.TestCase):
    def test_every_procedure_that_names_the_compose_command_fills_it(self):
        for sid, procedure in p14_oracle.PROCEDURES.items():
            named = any('{compose}' in arg for entry in procedure['side'] for arg in entry)
            self.assertEqual(named, bool(procedure.get('scale')), sid)
        self.assertTrue(p14_oracle.PROCEDURES['P14-T020'].get('scale'))


class Deployment(unittest.TestCase):
    def test_the_identity_probe_takes_one_edge_replica(self):
        self.assertIn('ps -q edge | head -1', stack.IDENTITY_PROBE)


class Drill(unittest.TestCase):
    def test_every_action_runs_in_order_and_the_baseline_returns(self):
        fake = FakeDocker()
        lines = drive(fake)
        self.assertEqual([x['action'] for x in lines if x['event'] == 'action'], list(record.ACTIONS))
        self.assertTrue(all(x['error_kind'] is None for x in lines if x['event'] == 'action'))
        self.assertEqual(sorted(v['service'] for v in fake.containers.values() if v['running']), ['edge', 'valhalla'])
        self.assertTrue(record.judge_actions(lines))
        self.assertTrue(record.judge_replicas(lines)['unready_ok'])
        self.assertTrue(record.judge_baseline(lines))
        self.assertFalse([c for c in fake.calls if c[0] == 'systemctl'])
        scaled = [a.split('=')[0] for c in fake.calls if c[0] == 'compose' for a in c if '=' in a and not a.startswith('-')]
        self.assertEqual(set(scaled), {'edge'})  # Valhalla is sampled, never scaled
        self.assertTrue(all('valhalla' in {r['service'] for r in x['replicas']} for x in lines if x['event'] == 'replicas'))

    def test_the_added_edge_replica_is_started_without_its_identity_network(self):
        fake = FakeDocker()
        drive(fake, seconds=150)
        verbs = [(c[1], c[2]) if c[0] == 'docker' else (c[0], 'no-start' if '--no-start' in c else 'up') for c in fake.calls]
        order = [v for v in verbs if v in (('compose', 'no-start'), ('network', 'disconnect')) or v[0] == 'start']
        self.assertEqual([v[0] for v in order[:3]], ['compose', 'network', 'start'])

    def test_a_drill_cut_short_restores_one_replica_and_the_network(self):
        fake = FakeDocker()
        lines = drive(fake, seconds=150)  # ends with the unready replica still disconnected
        self.assertEqual(sorted(v['service'] for v in fake.containers.values()), ['edge', 'valhalla'])
        self.assertTrue(any(c[:3] == ['docker', 'network', 'connect'] for c in fake.calls))
        self.assertIsNone(lines[-1]['error_kind'])

    def test_edge_victim_is_chosen_early_with_no_samples_until_kill_and_kill_times_recorded(self):
        fake = FakeDocker()
        clock = Clock()
        timed = []

        def recording_run(argv, timeout):
            timed.append((round((clock.now - 1000.0) * 1000), argv))
            return fake(argv, timeout)
        docker = scale_drill.Docker('compose', run=recording_run)
        docker.received = lambda pid: int(clock.now * 1000)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'drill.jsonl'
            scale_drill.main([str(path), '900', str(int(clock.now * 1000))], docker=docker, sleep=clock.sleep, clock=clock)
            lines = [json.loads(line) for line in path.read_text().splitlines()]
        kill = action(lines, 'edge_kill')
        start_ms = lines[0]['start_ms']
        self.assertEqual(kill['planned_ms'] - start_ms, 362_000)
        self.assertEqual(kill['started_ms'], kill['planned_ms'])
        self.assertEqual(kill['kill_started_ms'], kill['planned_ms'])
        self.assertEqual(kill['killed_at_ms'], scale_drill.rfc3339_ms('2026-12-20T03:00:00.123456789Z'))
        self.assertIsNone(scale_drill.rfc3339_ms('0001-01-01T00:00:00Z'))
        self.assertIsNone(scale_drill.rfc3339_ms(''))
        # No replica sample starts between 355 s and 362 s.
        sample_offsets = [x['t'] * 1000 - start_ms for x in lines if x['event'] == 'replicas']
        self.assertFalse([t for t in sample_offsets if 355_000 <= t < 362_000], sample_offsets)
        # Victim was chosen at 355 s; at 362 s edge_kill runs only docker kill (followed by docker inspect for FinishedAt),
        # before the post-kill replica sample starts.
        at_kill = [argv for t, argv in timed if t == 362_000]
        self.assertEqual(at_kill[0][:4], ['docker', 'kill', '--signal', 'KILL'])
        self.assertTrue(at_kill[0][4].startswith(kill['replica']))
        self.assertEqual(at_kill[1], ['docker', 'inspect', at_kill[0][4]])
        self.assertTrue(all(argv[:2] != ['docker', 'kill'] for t, argv in timed if 355_000 <= t < 362_000))
        self.assertTrue(any(t == 355_000 and argv[:2] == ['docker', 'logs'] for t, argv in timed), 'victim selected at 355 s')
        # If the pre-selected victim stops running before 362 s, edge_kill fails loudly.
        fake2 = FakeDocker()
        base = fake2.__call__

        def stop_before_kill(argv, timeout):
            if argv[:2] == ['docker', 'kill']:
                fake2.containers[argv[-1]]['running'] = False
            return base(argv, timeout)
        clock2 = Clock()
        docker2 = scale_drill.Docker('compose', run=stop_before_kill)
        docker2.received = lambda pid: int(clock2.now * 1000)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'drill.jsonl'
            scale_drill.main([str(path), '370', str(int(clock2.now * 1000))], docker=docker2, sleep=clock2.sleep, clock=clock2)
            lines2 = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(action(lines2, 'edge_kill')['error_kind'], 'unexpected_RuntimeError')
        self.assertFalse(record.judge_actions(lines2))


def replica(cid, service, **extra):
    return dict(dict(id=cid, service=service, running=True, image='sha256:a', config_hash='h', mounts=[]), **extra)


def lines_fixture():
    start = 0
    lines = []
    planned = dict(zip(record.ACTIONS, (120, 210, 362, 420, 780)))
    for action, s in planned.items():
        extra = dict(kill_started_ms=start + s * 1000, killed_at_ms=start + s * 1000 + 100) if action == 'edge_kill' else {}
        lines.append(dict(event='action', action=action, planned_ms=start + s * 1000, started_ms=start + s * 1000 + 100, done_ms=start + s * 1000 + 1000,
                          error_kind=None, replica='e2', **extra))
    for t in range(0, 900, 5):
        replicas = [replica('e1', 'edge', requests=5, listening=True, received=t), replica('v1', 'valhalla', received=t * 100)]
        if 121 <= t <= 210:
            replicas.append(replica('e2', 'edge', requests=0, listening=False, received=0))
        elif 210 < t < 780:
            replicas.append(replica('e2', 'edge', requests=5, listening=True, received=t))
        lines.append(dict(event='replicas', t=t, replicas=replicas, error_kind=None))
    lines.append(dict(event='stopped', actions=5, error_kind=None, replicas=[replica('e1', 'edge'), replica('v1', 'valhalla')]))
    return lines


def fixture():
    report = dict(procedure='P14-T020', stage='drill', seconds=900, validation_sha256=record.sha_file(record.VALIDATION), errors=[], cleanup='removed',
                  assertions=dict(ok=True, serving_never_restarted=False), guard=dict(tripped=[]), before=dict(release='r'), after=dict(release='r'),
                  cleanup_after=dict(cleanup=dict(deleted=6, remaining=dict(areas=0))))
    results = [dict(created=1,
                    acl=dict(rows=[dict(status=404, correct=True)] * 10),
                    readback=dict(complete=True, lost=0, rows=[dict(correct=True)]),
                    volley=dict(rows=[dict(endpoint='note_create', status=200, unanswered=False)]),
                    replays=dict(rows=[dict(unanswered=k == 0, correct=True, endpoint='note_create', volley=k == 0,
                                            original_status=503 if k == 0 else 200, status=200, refusal_code=None,
                                            sent_ms=362_050 if k == 0 else 10_000, ended_ms=362_150 if k == 0 else 10_050) for k in range(3)]))
               for _ in range(6)]
    rows = [dict(kind=kind, status=200, correct=True, scheduled_ms=t * 1000) for t in range(0, 930) for kind in ('map', 'postal')]
    return report, results, lines_fixture(), rows


def verdict(report, results, lines, rows):
    gates, missing, _ = record.gates_for(report, results, lines, rows)
    return sorted(k for k, v in gates.items() if not v), missing


def action(lines, name):
    return next(x for x in lines if x.get('action') == name)


def sample_replicas(lines, t):
    return next(x for x in lines if x.get('event') == 'replicas' and x['t'] == t)['replicas']


class Gates(unittest.TestCase):
    def test_a_clean_run_holds_every_gate_but_stays_incomplete(self):
        report, results, lines, rows = fixture()
        self.assertEqual(verdict(report, results, lines, rows), ([], []))
        self.assertEqual(record.recordable(report), [])
        self.assertEqual(record.verdict_of([], dict(a=True), ['autoscale_oscillation']), 'incomplete')
        self.assertEqual(record.verdict_of([], dict(a=True), []), 'passed')
        self.assertEqual(record.verdict_of([], dict(a=False), []), 'failed')
        self.assertEqual(record.verdict_of(['x'], dict(a=True), []), 'not_recordable')

    def alone(self, gate, change):
        report, results, lines, rows = copy.deepcopy(fixture())
        change(report, results, lines, rows)
        self.assertEqual(verdict(report, results, lines, rows)[0], [gate])

    def test_g1_a_late_action(self):
        self.alone('g1_every_action_ran_on_time', lambda r, s, l, w: action(l, 'edge_restore').update(started_ms=426_000))

    def test_g1_a_failed_action(self):
        self.alone('g1_every_action_ran_on_time', lambda r, s, l, w: action(l, 'edge_restore').update(error_kind='unexpected_RuntimeError'))

    def test_g2_an_unready_replica_that_served(self):
        self.alone('g2_unready_replica_served_nothing', lambda r, s, l, w: sample_replicas(l, 150)[-1].update(requests=1))

    def test_g2_an_unready_replica_that_listened(self):
        self.alone('g2_unready_replica_served_nothing', lambda r, s, l, w: sample_replicas(l, 150)[-1].update(listening=True))

    def test_g3_a_ready_edge_replica_without_traffic(self):
        def change(r, s, lines, w):
            for x in lines:
                for rep in x.get('replicas') or []:
                    if x.get('event') == 'replicas' and rep['id'] == 'e2' and x['t'] >= 210:
                        rep['requests'] = 0
        self.alone('g3_added_replicas_received_traffic', change)

    def test_g10_a_second_valhalla_left_running(self):
        self.alone('g10_baseline_restored', lambda r, s, l, w: l[-1]['replicas'].append(replica('v2', 'valhalla')))

    def evaluated(self, change=lambda lines: None):
        drill = fixture()
        change(drill[2])
        with mock.patch.object(record, 'load_run', lambda run, shards: copy.deepcopy(drill)):
            problems, gates, missing, not_applicable, _ = record.evaluate_run('d')
        return record.verdict_of(problems, gates, missing), missing, not_applicable

    def test_oscillation_is_not_applicable_with_one_engine_replica(self):
        counts = dict(derived=1, compose=1, sampled_in_run=1)
        self.assertEqual(self.evaluated(), ('passed', [], dict(autoscale_oscillation=dict(engine_replicas=counts))))

    def test_oscillation_applies_when_the_code_allows_two_engine_replicas(self):
        with tempfile.TemporaryDirectory() as folder:
            regional = Path(folder)/'regional.go'
            regional.write_text('package routinggraph\n\nconst CountryEngineSlots = 4\n')
            derived = national_services.engine_replicas(regional)
        self.assertEqual(derived, 2)
        with mock.patch.object(national_services, 'engine_replicas', return_value=derived):
            self.assertEqual(self.evaluated(), ('incomplete', ['autoscale_oscillation'], {}))

    def test_oscillation_applies_when_compose_runs_two_or_names_no_count(self):
        for declared in (2, None):
            with mock.patch.object(national_services, 'engine_replicas_declared', return_value=declared):
                self.assertEqual(self.evaluated(), ('incomplete', ['autoscale_oscillation'], {}))

    def test_oscillation_applies_when_the_run_ever_had_a_second_engine(self):
        for running in (True, False):
            self.assertEqual(self.evaluated(lambda lines: sample_replicas(lines, 500).append(replica('v2', 'valhalla', running=running, received=1))),
                             ('incomplete', ['autoscale_oscillation'], {}))

    def test_g4_a_replica_of_another_image(self):
        self.alone('g4_replicas_compatible', lambda r, s, l, w: sample_replicas(l, 500)[-1].update(image='sha256:b'))

    def test_g5_errors_over_budget(self):
        self.alone('g5_errors_within_budget', lambda r, s, l, w: [x.update(status=500, correct=False) for x in w[:20] if x['kind'] == 'postal'])

    def test_g5_one_incorrect_answer(self):
        self.alone('g5_errors_within_budget', lambda r, s, l, w: w[0].update(correct=False))

    def test_g5_explicit_refusals_are_not_errors(self):
        report, results, lines, rows = fixture()
        for x in rows[:40]:
            x.update(status=429, correct=False, refusal_code='BUSY')
        self.assertEqual(verdict(report, results, lines, rows)[0], [])

    def test_g6_a_failure_after_scale_down(self):
        self.alone('g6_recovered_after_scale_down', lambda r, s, l, w: w[-1].update(status=503, correct=False, refusal_code='BUSY'))

    def test_g7_a_private_answer_served_to_a_stranger(self):
        self.alone('g7_acl_never_disabled', lambda r, s, l, w: s[0]['acl']['rows'].__setitem__(0, dict(status=200, correct=False)))

    def test_g8_a_lost_write(self):
        self.alone('g8_no_acknowledged_write_lost', lambda r, s, l, w: s[2]['readback'].update(lost=1))

    def test_g9_a_replay_that_committed_twice(self):
        self.alone('g9_replayed_writes_commit_once', lambda r, s, l, w: s[1]['replays']['rows'][1].update(correct=False))

    def test_g9_too_few_replays(self):
        self.alone('g9_replayed_writes_commit_once', lambda r, s, l, w: [x['replays'].update(rows=x['replays']['rows'][:1]) for x in s])

    def test_g10_two_edges_left_running(self):
        self.alone('g10_baseline_restored', lambda r, s, l, w: l[-1]['replicas'].append(replica('e2', 'edge')))

    def test_g11_a_tripped_guard(self):
        self.alone('g11_safety_release_and_cleanup', lambda r, s, l, w: r['guard'].update(tripped=['memory']))

    def test_g12_one_extra_resource_fails(self):
        self.alone('g12_no_duplicate_resource', lambda r, s, l, w: r['cleanup_after']['cleanup'].update(deleted=7))

    def test_in_flight_window_accepts_overlap_and_rejects_late_early_or_wrong_replay(self):
        report, results, lines, rows = fixture()
        gates, missing, derived = record.gates_for(report, results, lines, rows)
        self.assertTrue(all(gates.values()))
        self.assertEqual(missing, [])
        self.assertEqual(derived['kill_started_ms'], 362_000)
        self.assertEqual(derived['killed_at_ms'], 362_100)
        self.assertEqual(len(derived['in_flight_writes']), 6)
        self.assertEqual(derived['volley'], dict(rows=6, unanswered=0, statuses={'200': 6}))
        # Boundary values: sent_ms == killed_at_ms - 20 and ended_ms == kill_started_ms pass.
        for r in results:
            r['replays']['rows'][0].update(sent_ms=362_080, ended_ms=362_000)
        self.assertEqual(record.gates_for(report, results, lines, rows)[1], [])
        # Sent too late (killed_at_ms - 19): rejected.
        for r in results:
            r['replays']['rows'][0].update(sent_ms=362_081, ended_ms=362_150)
        self.assertEqual(record.gates_for(report, results, lines, rows)[1], ['in_flight_write_replay'])
        # Ended before kill started (kill_started_ms - 1): rejected.
        for r in results:
            r['replays']['rows'][0].update(sent_ms=361_900, ended_ms=361_999)
        self.assertEqual(record.gates_for(report, results, lines, rows)[1], ['in_flight_write_replay'])
        # In window but replay wrong: rejected from in_flight_writes and fails g9.
        for r in results:
            r['replays']['rows'][0].update(sent_ms=362_050, ended_ms=362_150, correct=False)
        gates, missing, derived = record.gates_for(report, results, lines, rows)
        self.assertFalse(gates['g9_replayed_writes_commit_once'])
        self.assertEqual(missing, ['in_flight_write_replay'])
        self.assertEqual(derived['in_flight_writes'], [])

    def test_no_lost_answer_leaves_the_in_flight_variant_unexecuted(self):
        report, results, lines, rows = fixture()
        for r in results:
            for x in r['replays']['rows']:
                x['unanswered'] = False
        self.assertIn('in_flight_write_replay', verdict(report, results, lines, rows)[1])

    def test_recordable_refuses_each_problem(self):
        for change, expected in ((dict(seconds=100), 'not_the_full_drill_stage'), (dict(validation_sha256='x'), 'validation_changed_since_the_run'),
                                 (dict(errors=[1]), 'controller_errors'), (dict(cleanup='kept_for_resume'), 'run_folder_not_removed'),
                                 (dict(assertions=dict(acl=False)), 'controller_assertions_failed:acl')):
            report = dict(fixture()[0], **change)
            self.assertEqual(record.recordable(report), [expected])


if __name__ == '__main__':
    unittest.main()
