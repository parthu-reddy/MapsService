"""P14-T020: the VM-side scale drill against a fake docker, and the recorder's gates, each failing alone."""
import base64
import copy
import fcntl
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import autoscale  # noqa: E402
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


def policy_fixture():
    report = dict(fixture()[0], procedure='P14-T020P', stage='policy', seconds=1200,
                  validation_sha256=record.sha_file(record.POLICY_VALIDATION), stages=dict(policy=dict(start_epoch=0)))
    results = [fixture()[1][0] for _ in range(10)]
    decisions = [dict(service=s, reason=reason, t=low / 1000 + 100, stage='scaled') for s in ('valhalla',) for reason, low, _ in record.EXPECTED]
    lines = []
    for t in range(0, 1230, 5):
        replicas = [replica('e1', 'edge', requests=5, listening=True, received=t), replica('v1', 'valhalla', received=t)]
        if 320 <= t < 660:
            replicas += [replica('v2', 'valhalla', received=t * 1000)]
        lines.append(dict(event='replicas', t=t, replicas=replicas))
    lines += [dict(event='policy', decisions=decisions),
              dict(event='stopped', actions=0, error_kind=None, replicas=[replica('e1', 'edge'), replica('v1', 'valhalla')])]
    return report, results, lines, fixture()[3]


class PolicyGates(unittest.TestCase):
    def failed(self, report, results, lines, rows):
        return sorted(k for k, v in record.policy_gates(report, results, lines, rows)[0].items() if not v)

    def alone(self, gate, change):
        report, results, lines, rows = copy.deepcopy(policy_fixture())
        change(report, results, lines, rows)
        self.assertEqual(self.failed(report, results, lines, rows), [gate])

    def decisions(self, lines):
        return next(x for x in lines if x.get('event') == 'policy')['decisions']

    def test_a_clean_policy_run_holds_every_gate(self):
        self.assertEqual(self.failed(*policy_fixture()), [])

    def test_p1_a_flap_in_the_hold_step(self):
        self.alone('p1_policy_scaled_with_load_and_only_then', lambda r, s, l, w: self.decisions(l)[1].update(t=500))

    def test_p1_a_missing_scale_down(self):
        self.alone('p1_policy_scaled_with_load_and_only_then', lambda r, s, l, w: self.decisions(l).pop())

    def test_p2_changes_inside_the_cooldown(self):
        def change(r, s, lines, w):
            mine = self.decisions(lines)
            mine[1].update(t=809)
            mine[2].update(t=811)
        self.alone('p2_policy_stable_within_bounds', change)

    def test_p2_three_replicas(self):
        self.alone('p2_policy_stable_within_bounds', lambda r, s, l, w: l[100]['replicas'].extend(
            [replica('v3', 'valhalla'), replica('v4', 'valhalla')]))

    def test_an_edge_the_policy_added_breaks_its_bound_and_its_decision_list(self):
        report, results, lines, rows = copy.deepcopy(policy_fixture())
        lines[100]['replicas'].append(replica('e2', 'edge'))
        self.assertEqual(self.failed(report, results, lines, rows), ['p2_policy_stable_within_bounds', 'p3_added_replicas_compatible_and_used'])

    def test_p3_an_added_replica_without_traffic(self):
        def change(r, s, lines, w):
            for x in lines:
                for rep in x.get('replicas') or []:
                    if rep['id'] == 'v2':
                        rep['received'] = 0
        self.alone('p3_added_replicas_compatible_and_used', change)

    def test_p4_the_policy_leaves_two_edges(self):
        self.alone('p4_baseline_restored_by_policy', lambda r, s, l, w: l[-1]['replicas'].append(replica('e2', 'edge')))

    def test_shared_invariants_fail_the_policy_run_too(self):
        self.alone('p_no_acknowledged_write_lost', lambda r, s, l, w: s.__setitem__(0, dict(s[0], readback=dict(complete=True, lost=1, rows=[dict(correct=True)]))))


class Calibration(unittest.TestCase):
    def test_demand_is_the_median_cpu_over_the_limit_in_the_first_window(self):
        def line(t, edge, valhalla):
            return dict(event='replicas', t=t, replicas=[dict(id='e1', service='edge', cpu_seconds=edge),
                                                         dict(id='v1', service='valhalla', cpu_seconds=valhalla)])
        lines = [line(t, 0.05 * t if t <= 115 else 9 * t, 0.4 * t) for t in range(0, 400, 5)]
        got = record.demand(lines, 0)
        self.assertEqual({s: round(v, 4) for s, v in got.items()}, dict(edge=0.1, valhalla=0.2))


class Policy(unittest.TestCase):
    SETTINGS = dict(interval_seconds=5, up_window_seconds=30, down_window_seconds=90, cooldown_seconds=60)
    RULE = dict(min=1, max=2, cpu_limit=0.5, up_above=0.10, down_below=0.06)

    def drive(self, demands, running=1, may_grow=True, policy=None):
        policy = policy or autoscale.Policy(self.RULE, self.SETTINGS)
        out = []
        for i, demand in enumerate(demands):
            target, reason = policy.step(5 * i, running, demand, may_grow)
            if reason:
                out.append((5 * i, reason, target))
                running = target
        return out

    def test_sustained_demand_adds_one_and_sustained_quiet_removes_it(self):
        got = self.drive([0.3] * 20 + [0.01] * 30)
        self.assertEqual([(r, t) for _, r, t in got], [('up', 2), ('down', 1)])
        self.assertGreaterEqual(got[0][0], 25)
        self.assertGreaterEqual(got[1][0], 100 + 70)

    def test_a_short_spike_changes_nothing(self):
        self.assertEqual(self.drive([0.01] * 20 + [0.3] + [0.01] * 20), [])

    def test_demand_between_the_thresholds_holds(self):
        self.assertEqual([r for _, r, _ in self.drive([0.3] * 12 + [0.08] * 60)], ['up'])

    def test_noise_around_the_up_threshold_cannot_flap_faster_than_the_cooldown(self):
        got = self.drive(([0.5] * 7 + [0.0] * 20) * 6)
        self.assertTrue(all(b[0] - a[0] >= 60 for a, b in zip(got, got[1:])), got)

    def test_never_above_max_or_without_memory(self):
        self.assertEqual([t for _, _, t in self.drive([0.9] * 80)], [2])
        self.assertEqual(self.drive([0.9] * 40, may_grow=False), [])

    def test_a_lost_replica_is_brought_back(self):
        policy = autoscale.Policy(self.RULE, self.SETTINGS)
        self.drive([0.3] * 12, policy=policy)
        self.assertEqual(policy.step(65, 1, 0.3), (2, 'restore'))

    def test_the_deployed_policy_file_is_bounded_and_has_a_hold_band(self):
        settings = json.loads((ROOT/'config/deploy/scaling-policy.json').read_text())
        self.assertEqual(sorted(settings['services']), ['edge', 'valhalla'])
        self.assertEqual({s: (r['min'], r['max']) for s, r in settings['services'].items()}, dict(edge=(1, 1), valhalla=(1, 2)))
        for rule in settings['services'].values():
            self.assertLess(rule['down_below'], rule['up_above'])


class FakeHost:
    def __init__(self):
        self.running = dict(edge=['e1'], valhalla=['v1'])
        self.cpu, self.scaled, self.locked, self.now = {}, [], False, 0.0

    def ids(self, service):
        return list(self.running[service])

    def cpu_seconds(self, cid):
        return self.cpu.get(cid, 0.0)

    def mem_available_mib(self):
        return 9000

    def scale(self, service, count):
        if self.locked:
            return False
        self.scaled.append((service, count))
        self.running[service] = [f'{service[0]}{n}' for n in range(1, count + 1)]
        return True


class Controller(unittest.TestCase):
    # Fixed here, not the deployed file: calibration changes that file's thresholds.
    SETTINGS = dict(Policy.SETTINGS, mem_available_min_mib=4096, services=dict(edge=Policy.RULE, valhalla=dict(Policy.RULE, cpu_limit=2.0)))

    def run_ticks(self, host, ticks, cores, controller=None):
        lines = []
        controller = controller or autoscale.Controller(self.SETTINGS, host, clock=lambda: host.now)
        controller.write = lines.append
        for _ in range(ticks):
            for service, used in cores.items():
                for cid in host.running[service]:
                    host.cpu[cid] = host.cpu.get(cid, 0.0) + 5 * used / len(host.running[service])
            controller.tick()
            host.now += 5
        return lines

    def test_demand_is_summed_over_replicas_so_adding_one_does_not_lower_it(self):
        host = FakeHost()
        lines = self.run_ticks(host, 60, dict(edge=0.10, valhalla=0.0))  # 0.2 of one replica's 0.5 CPU
        self.assertEqual(host.scaled, [('edge', 2)])
        self.assertEqual([x['reason'] for x in lines], ['up'])

    def test_demand_between_the_thresholds_is_held_with_two_replicas(self):
        host = FakeHost()
        controller = autoscale.Controller(self.SETTINGS, host, clock=lambda: host.now)
        self.run_ticks(host, 30, dict(edge=0.10, valhalla=0.0), controller)
        self.run_ticks(host, 60, dict(edge=0.04, valhalla=0.0), controller)  # 0.08 in all, 0.04 a replica
        self.assertEqual(host.scaled, [('edge', 2)])

    def test_a_held_rollout_lock_defers_and_retries(self):
        host = FakeHost()
        host.locked = True
        lines = self.run_ticks(host, 20, dict(edge=0.10, valhalla=0.0))
        self.assertEqual(host.scaled, [])
        self.assertTrue(lines and all(x['error_kind'] == 'rollout_lock_held' for x in lines))

    def test_a_stopped_stack_is_left_alone(self):
        host = FakeHost()
        host.running = dict(edge=[], valhalla=[])
        self.assertEqual(self.run_ticks(host, 20, dict(edge=0.0, valhalla=0.0)), [])
        self.assertEqual(host.scaled, [])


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
        self.assertTrue(p14_oracle.PROCEDURES['P14-T020P'].get('scale'))


class PolicyRun(unittest.TestCase):
    def test_the_policy_steps_match_the_generator_and_never_exceed_the_rated_load(self):
        procedure = p14_oracle.PROCEDURES['P14-T020P']
        steps = p14_oracle.step_plan(procedure, 1200)
        self.assertEqual(steps, [[30, 0.5], [180, 0.5], [180, 1], [180, 0.75], [240, 0.5], [180, 1], [240, 0.5]])
        self.assertIn('steps:[' + ','.join(f'[{n},{m}]' for n, m in steps) + ']}', (ROOT/'scripts/performance/mixed-public-load.mjs').read_text())
        self.assertEqual(max(m for _, m in steps), 1)
        self.assertEqual(p14_oracle.step_plan(p14_oracle.PROCEDURES['P14-T006'], 1350)[0], [30, 1])


class TwoRuns(unittest.TestCase):
    def test_the_verdict_needs_the_policy_run_and_judges_it(self):
        drill, policy = fixture(), policy_fixture()
        real = record.load_run
        record.load_run = lambda run, shards: copy.deepcopy(drill if run == 'd' else policy)
        try:
            self.assertEqual(record.evaluate_run('d')[2], ['autoscale_oscillation'])
            problems, gates, missing, _ = record.evaluate_run('d', 'p')
            self.assertEqual((problems, missing, all(gates.values())), ([], [], True))
            self.assertEqual((len([g for g in gates if g.startswith('g')]), len([g for g in gates if g.startswith('p')])), (12, 9))
            policy[2][-1]['replicas'].append(replica('e2', 'edge'))
            self.assertFalse(record.evaluate_run('d', 'p')[1]['p4_baseline_restored_by_policy'])
            # Each run is checked against its own validation file: Phase 4 for drill, Phase 3 for policy.
            self.assertNotEqual(record.VALIDATION, record.POLICY_VALIDATION)
            self.assertEqual(p14_oracle.PROCEDURES['P14-T020']['validation'], str(record.VALIDATION))
            self.assertEqual(p14_oracle.PROCEDURES['P14-T020P']['validation'], str(record.POLICY_VALIDATION))
            self.assertEqual(record.sha_file(record.POLICY_VALIDATION), '8ed3aed1a8b7e506bef6f85310eb78a7a632d4460a49d2721cba290d12426f32')
            drill[0]['validation_sha256'] = record.sha_file(record.POLICY_VALIDATION)
            self.assertEqual(record.evaluate_run('d', 'p')[0], ['validation_changed_since_the_run'])
            drill[0]['validation_sha256'] = record.sha_file(record.VALIDATION)
            policy[0]['validation_sha256'] = record.sha_file(record.VALIDATION)
            self.assertEqual(record.evaluate_run('d', 'p')[0], ['validation_changed_since_the_run'])
        finally:
            record.load_run = real


class HostLock(unittest.TestCase):
    def test_a_change_waits_for_the_rollout_lock(self):
        calls = []

        def run(argv, **kwargs):
            calls.append(argv)
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        with tempfile.TemporaryDirectory() as tmp:
            lock = str(Path(tmp)/'lock')
            host = autoscale.Host('docker compose', run=run, lock=lock)
            with open(lock, 'a') as held:
                fcntl.flock(held, fcntl.LOCK_EX)
                self.assertFalse(host.scale('edge', 2))
            self.assertEqual(calls, [])
            self.assertTrue(host.scale('edge', 2))
        self.assertIn('edge=2', calls[0])
        self.assertIn('--no-recreate', calls[0])


class Deployment(unittest.TestCase):
    def test_the_stack_ships_and_starts_the_policy_after_and_part_of_the_boot_unit(self):
        self.assertIn('PartOf=maps-stack.service', stack.SCALE_UNIT)
        self.assertIn('After=maps-stack.service', stack.SCALE_UNIT)
        self.assertIn(f'{stack.SERVER_REPO}/deploy/autoscale.py {stack.SERVER_REPO}/deploy/scaling-policy.json', stack.SCALE_UNIT)
        script = stack.up_script('tools')
        self.assertIn(base64.b64encode(stack.SCALE_UNIT.encode()).decode(), script)
        self.assertIn('systemctl restart maps-autoscale.service', script)
        self.assertGreater(script.index('systemctl restart maps-autoscale'), script.index('applied-generation'))

    def test_the_identity_probe_takes_one_edge_replica(self):
        self.assertIn('ps -q edge | head -1', stack.IDENTITY_PROBE)


class Drill(unittest.TestCase):
    def test_observe_mode_acts_on_nothing_and_copies_only_the_policy_lines(self):
        fake = FakeDocker()
        journal = '\n'.join(['not json', json.dumps(dict(operation='autoscale', service='edge', reason='up', t=1.0, stage='scaled', secret='x'))])
        base = fake.__call__

        def run(argv, timeout):
            if argv[0] == 'journalctl':
                return SimpleNamespace(returncode=0, stdout=journal, stderr='')
            return base(argv, timeout)
        clock = Clock()
        docker = scale_drill.Docker('compose', run=run)
        docker.received = lambda pid: 0
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'o.jsonl'
            scale_drill.main([str(path), '60', '0', '', 'observe'], docker=docker, sleep=clock.sleep, clock=clock)
            lines = [json.loads(x) for x in path.read_text().splitlines()]
        self.assertFalse([x for x in lines if x['event'] == 'action'])
        self.assertFalse([c for c in fake.calls if c[0] == 'compose' or c[:2] == ['systemctl', 'stop']])
        decision = next(x for x in lines if x['event'] == 'policy')['decisions']
        self.assertEqual([(d['service'], d['reason']) for d in decision], [('edge', 'up')])
        self.assertNotIn('secret', decision[0])

    def test_the_policy_unit_is_stopped_for_the_plan_and_started_after(self):
        fake = FakeDocker()
        drive(fake, seconds=150)
        verbs = [c[1] for c in fake.calls if c[0] == 'systemctl']
        self.assertEqual(verbs, ['stop', 'start'])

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
    planned = dict(zip(record.ACTIONS, (120, 210, 362, 420, 480, 600, 660, 780)))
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
        if 481 <= t < 600:
            replicas.append(replica('v2', 'valhalla', received=(t - 480) * 2000))
        lines.append(dict(event='replicas', t=t, replicas=replicas, error_kind=None))
    lines.append(dict(event='stopped', actions=8, error_kind=None, replicas=[replica('e1', 'edge'), replica('v1', 'valhalla')]))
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
        self.assertEqual(record.recordable(report, record.POLICY_SID, record.POLICY_STAGE, record.POLICY_SECONDS), ['not_the_full_policy_stage'])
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
