"""P14-T020: the VM-side scale drill against a fake docker, and the recorder's gates, each failing alone."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import scale_drill  # noqa: E402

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
            out = json.dumps([dict(State=dict(Running=v['running'], Pid=1), Image='sha256:a', Mounts=[],
                                   Config=dict(Labels={'com.docker.compose.container-number': str(v['number']), 'com.docker.compose.config-hash': 'h'}))])
        elif argv[:2] == ['docker', 'kill']:
            self.containers[argv[-1]]['running'] = False
        elif argv[:2] == ['docker', 'start']:
            self.containers[argv[-1]]['running'] = True
        elif argv[:3] == ['docker', 'network', 'disconnect']:
            self.containers[argv[-1]]['disconnected'] = True
        elif argv[:3] == ['docker', 'network', 'connect']:
            self.containers[argv[-1]]['disconnected'] = False
        elif argv[:2] == ['docker', 'logs']:
            v = self.containers[argv[-1]]
            out = '' if v['disconnected'] else '"msg":"service listening"\n"msg":"request_completed"\n'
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


def replica(cid, service, **extra):
    return dict(dict(id=cid, service=service, running=True, image='sha256:a', config_hash='h', mounts=[]), **extra)


def lines_fixture():
    start = 0
    lines = []
    planned = dict(zip(record.ACTIONS, (120, 210, 360, 420, 480, 600, 660, 780)))
    for action, s in planned.items():
        lines.append(dict(event='action', action=action, planned_ms=start + s * 1000, started_ms=start + s * 1000 + 100, done_ms=start + s * 1000 + 1000,
                          error_kind=None, replica='e2'))
    for t in range(0, 900, 5):
        replicas = [replica('e1', 'edge', requests=5, listening=True, received=t), replica('v1', 'valhalla', received=t * 100)]
        if 121 <= t <= 210:
            replicas.append(replica('e2', 'edge', requests=0, listening=False, received=0))
        elif 210 < t < 780:
            replicas.append(replica('e2', 'edge', requests=5, listening=True, received=t))
        if 481 <= t < 600:
            replicas.append(replica('v2', 'valhalla', received=(t - 480) * 2000))
        lines.append(dict(event='replicas', t=t, replicas=replicas, error_kind=None))
    lines.append(dict(event='stopped', actions=8, error_kind=None, replicas=[replica('e1', 'edge'), replica('v1', 'valhalla')]))
    return lines


def fixture():
    report = dict(procedure='P14-T020', stage='drill', seconds=900, validation_sha256=record.sha_file(record.VALIDATION), errors=[], cleanup='removed',
                  assertions=dict(ok=True, serving_never_restarted=False), guard=dict(tripped=[]), before=dict(release='r'), after=dict(release='r'),
                  cleanup_after=dict(cleanup=dict(remaining=dict(areas=0))))
    results = [dict(acl=dict(rows=[dict(status=404, correct=True)] * 10),
                    readback=dict(complete=True, lost=0, rows=[dict(correct=True)]),
                    replays=dict(rows=[dict(unanswered=k == 0, correct=True) for k in range(3)])) for _ in range(6)]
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
        self.assertEqual(verdict(report, results, lines, rows), ([], ['autoscale_oscillation']))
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
        self.alone('g1_every_action_ran_on_time', lambda r, s, l, w: action(l, 'valhalla_restore').update(started_ms=666_000))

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

    def test_g3_an_added_valhalla_without_traffic(self):
        def change(r, s, lines, w):
            for x in lines:
                for rep in x.get('replicas') or []:
                    if rep['id'] == 'v2':
                        rep['received'] = 10
        self.alone('g3_added_replicas_received_traffic', change)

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
