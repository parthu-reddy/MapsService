"""P14-T007 controller pieces (execution/maps-priority/p14-t007-oracle, Phase1_Tooling/validation.md): the soak procedure,
rows streamed instead of held, a fetch that survives a broken transfer, a run that a dead controller leaves resumable,
the slow sampler and the controller's soak assertions. Shared fixtures come from test_p14_oracle.py."""
import copy
import gzip
import hashlib
import json
import os
import subprocess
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
import soak_sampler as sampler  # noqa: E402
import test_p14_oracle as base  # noqa: E402

T007 = oracle.PROCEDURES['P14-T007']


def row(g, kind='map', user=None, **extra):
    out = dict(offer=g, kind=kind, endpoint=extra.pop('endpoint', kind), logical_actor=g % 25, scheduled_ms=g * 10.0, offered_elapsed_ms=float(g % 7 + 1),
               status_class='2xx', status=200, correct=True)
    if user is not None:
        out['user'] = user
    out.update(extra)
    return out


class FakeRun:
    """A run folder on the 'VM' held in memory; fetch_to can be told to break its first transfers."""
    id, dir, label, operation, started = 'R7', '/vm/r7', 'maps.p14-oracle', 'p14_oracle', 0.0

    def __init__(self, files):
        self.files, self.scripts, self.uploaded = files, [], {}

    def sh(self, script, stage, timeout=300, retain_stderr=True):
        self.scripts.append((stage, script))
        return '1000\n' if stage.endswith('_clock') else 'ended\n' if stage.endswith('_wait') else ''

    def upload(self, files, stage):
        self.uploaded.update(files)

    def fetch(self, path, stage, missing_ok=False):
        if path in self.files:
            return self.files[path]
        if missing_ok:
            return None
        raise RuntimeError('fetch_failed:' + stage)

    def fetch_to(self, path, dest, stage, missing_ok=False):
        data = self.fetch(path, stage, missing_ok)
        if data is None:
            return None
        Path(dest).write_bytes(data)
        return hashlib.sha256(data).hexdigest()


def stage_files(name, rows_by_shard, samples=b''):
    files = {f'results/{name}-samples.txt.gz': gzip.compress(b''), f'config-{name}-0.json': json.dumps(dict(shard=dict(startAtEpochMs=1000))).encode(),
             f'results/{name}-soak-samples.jsonl.gz': gzip.compress(samples)}
    for k, rows in enumerate(rows_by_shard):
        files.update({f'results/{name}-{k}-stdout.txt': b'', f'results/{name}-{k}-stderr.txt': b'', f'results/{name}-{k}-host-config.json': b'{}',
                      f'results/{name}-{k}-load-result.json': json.dumps(dict(status='passed', offered=len(rows), completed=len(rows))).encode(),
                      f'results/{name}-{k}-responses.jsonl.gz': gzip.compress(b''.join(json.dumps(r).encode() + b'\n' for r in rows))})
    return files


class StreamedRows(unittest.TestCase):
    def test_streamed_rows_merge_exactly_as_held_rows_and_reach_evidence_unchanged(self):
        rows = [[row(g, 'write' if g % 9 == 0 else 'map', user=481 if g % 9 == 0 else None, endpoint='area_create' if g % 9 == 0 else 'map')
                 for g in range(k, 300, 2)] for k in range(2)]
        rows[1][3].update(status_class='429', status=429, correct=False, refusal_code=None)
        rows[0][5].update(correct=False)
        placement = dict(T007['placement'], shards=2, warmup_seconds=1)
        held, streamed = [], []
        for keep, bucket in ((True, held), (False, streamed)):
            with tempfile.TemporaryDirectory() as out:
                run = FakeRun(stage_files('bounded', rows))
                summary, got, _ = shared.collect_stage(run, Path(out), 'bounded', placement, side=T007['side'], keep_rows=keep)
                evidence = [json.loads(line) for k in range(2) for line in gzip.decompress((Path(out)/f'bounded-{k}-responses.jsonl.gz').read_bytes()).splitlines()]
                self.assertEqual(sorted(os.listdir(out)), sorted(os.listdir(out)), out)
                self.assertFalse(any(name.startswith('.') for name in os.listdir(out)), 'no partial fetch is left behind')
                self.assertTrue((Path(out)/'bounded-soak-samples.jsonl.gz').exists(), 'the side sampler is fetched')
                bucket.append((summary, got, evidence))
        (summary_held, rows_held, evidence_held), (summary_streamed, rows_streamed, evidence_streamed) = held[0], streamed[0]
        self.assertIsNone(rows_streamed, 'keep_rows=False holds no rows')
        self.assertEqual(rows_held, [r for shard in rows for r in shard])
        self.assertEqual(evidence_streamed, evidence_held)
        self.assertEqual(summary_streamed, summary_held)
        self.assertEqual(summary_held, dict(shared.merge([json.loads(FakeRun(stage_files('b', rows)).files[f'results/b-{k}-load-result.json']) for k in range(2)],
                                                         rows_held, 2, 1000), missing_files=[], resources=summary_held['resources'], start_epoch=1.0,
                                            controller_lost_polls=0, row_facts=summary_held['row_facts']))
        self.assertEqual(summary_held['row_facts'], dict(rows=300, writes_by_user={481: 34}, incorrect_2xx=1, unnamed_429=1))

    def test_a_broken_transfer_is_fetched_again_and_a_persistent_one_stops_the_run(self):
        run = shared.Run.__new__(shared.Run)
        run.target, run.dir = None, '/vm/r7'
        data = b'rows'
        digest = hashlib.sha256(data).hexdigest().encode() + b'  /vm/r7/results/f\n'

        def answers(sequence):
            calls = iter(sequence)

            def fake(argv, **kwargs):
                code, payload = next(calls)
                if 'stdout' in kwargs:
                    kwargs['stdout'].write(payload)
                    return subprocess.CompletedProcess(argv, code, None, None)
                return subprocess.CompletedProcess(argv, code, payload, b'')
            return fake
        naps = []
        with tempfile.TemporaryDirectory() as out, mock.patch.object(shared.remote, 'ssh_argv', return_value=['ssh']):
            dest = Path(out)/'f.gz'
            # first transfer cut short (wrong digest), the second whole
            with mock.patch.object(shared.subprocess, 'run', side_effect=answers([(0, digest), (0, b'ro'), (0, digest), (0, data)])):
                self.assertEqual(run.fetch_to('results/f', dest, 's', sleep=naps.append), hashlib.sha256(data).hexdigest())
            self.assertEqual(dest.read_bytes(), data)
            self.assertEqual(naps, [20])
            with mock.patch.object(shared.subprocess, 'run', side_effect=answers([(3, b'')])):
                self.assertIsNone(run.fetch_to('results/g', Path(out)/'g', 's', missing_ok=True))
            with mock.patch.object(shared.subprocess, 'run', side_effect=answers([(255, b'')] * 5)):
                self.assertRaisesRegex(RuntimeError, 'fetch_failed', run.fetch_to, 'results/h', Path(out)/'h', 's', sleep=naps.append)
            self.assertFalse((Path(out)/'h.part').exists())


class StageScript(unittest.TestCase):
    def test_the_soak_stage_runs_its_slow_sampler_and_ends_on_the_file_wait_looks_for(self):
        run = FakeRun(stage_files('soak', [[], [], [], [], [], []]))
        launched = []
        with tempfile.TemporaryDirectory() as out:
            shared.run_stage(run, Path(out), 'soak', 28800, T007['placement'], lambda shard, at: b'{}', 'p14-gen', command=oracle.shard_command,
                             mounts=oracle.shard_mounts(run), side=T007['side'], keep_rows=False, on_launch=launched.append)
        script = run.uploaded['stage-soak.sh'][0].decode()
        self.assertIn('python3 /vm/r7/soak-sampler.py /vm/r7/results/soak-soak-samples.jsonl ', script)
        self.assertLess(script.index('gzip -f /vm/r7/results/soak-soak-samples.jsonl'), script.index('gzip -f /vm/r7/results/soak-samples.txt'))
        self.assertTrue(script.rstrip().endswith('gzip -f /vm/r7/results/soak-samples.txt'))
        self.assertEqual(launched, [1000 + T007['placement']['start_lead_seconds'] * 1000], 'the provisional report learns the start instant')
        self.assertIn('timeout 30030 docker run', script, 'each shard may run 20 minutes past its window for the read-back')
        self.assertEqual(script.count('-e NODE_OPTIONS=--max-old-space-size=128 '), 6, 'every soak shard caps its heap below 256 MiB (S14)')
        rated = FakeRun(stage_files('rated', [[]] * 6))
        with tempfile.TemporaryDirectory() as out:
            shared.run_stage(rated, Path(out), 'rated', 1800, oracle.PLACEMENT, lambda shard, at: b'{}', 'p14-gen', command=oracle.shard_command,
                             mounts=oracle.shard_mounts(rated))
        self.assertNotIn('NODE_OPTIONS', rated.uploaded['stage-rated.sh'][0].decode(), 'P14-T005 unchanged')
        self.assertEqual(shared.stage_deadline(28830, T007['placement']), 28830 + 90 + 1200 + 300)
        self.assertEqual(shared.stage_deadline(1830, oracle.PLACEMENT), 1830 + 90 + 600, 'P14-T005 unchanged')
        self.assertEqual(shared.stage_deadline(1830, oracle.PLACEMENT, wrap=lambda g, a: g), 1830 + 90 + 1200, 'P13 unchanged')


class DeadController(unittest.TestCase):
    def test_a_run_whose_controller_died_while_the_stage_ran_is_resumable_and_only_once(self):
        with tempfile.TemporaryDirectory() as out:
            report = dict(stage='soak', procedure='P14-T007', errors=[])
            oracle.launched(Path(out), report, 123)
            saved = json.loads((Path(out)/'report.json').read_text())
            self.assertEqual((saved['state'], saved['start_at_epoch_ms']), ('stage_running', 123))
            self.assertTrue(oracle.resumable(saved))
            held = oracle.controller_lock(Path(out))
            self.assertIsNotNone(held)
            code = subprocess.run([sys.executable, '-c', 'import sys;sys.path.insert(0,%r);import p14_oracle as o;from pathlib import Path;'
                                   'print(o.controller_lock(Path(%r)) is None)' % (str(ROOT/'scripts/performance'), out)], capture_output=True, text=True)
            self.assertEqual(code.stdout.strip(), 'True', 'a second controller is refused while the first holds the lock')
            held.close()
            again = oracle.controller_lock(Path(out))
            self.assertIsNotNone(again, 'the lock goes with its holder')
            again.close()
        self.assertFalse(oracle.resumable(dict(stage='soak', errors=[], passed=False)), 'never launched')
        self.assertFalse(oracle.resumable(dict(stage='soak', errors=[], state='stage_running', stages={})), 'already finished')

    def test_resume_refuses_while_the_controller_lives_and_names_a_silent_death(self):
        seen = {}

        class Stop(Exception):
            pass

        def stop(*args, **kwargs):
            raise Stop
        # The VM side is faked for the whole test, so a broken lock fails here instead of waiting on the real VM.
        with tempfile.TemporaryDirectory() as out, mock.patch.dict(T007, runs=Path(out)), \
                mock.patch.object(oracle.load, 'Run', lambda *a: FakeRun({})), mock.patch.object(oracle.load, 'wait_stage', stop), \
                mock.patch.object(oracle, 'close', lambda run, out, report: seen.update(report)), mock.patch.object(oracle, 'fail', lambda report, stage, error: None):
            folder = Path(out)/'R7'
            folder.mkdir()
            oracle.launched(folder, dict(stage='soak', procedure='P14-T007', errors=[], seconds=28800), 1)
            held = oracle.controller_lock(folder)
            with self.assertRaisesRegex(SystemExit, 'controller_still_running'):
                oracle.resume(T007, 'R7')
            self.assertEqual(seen, {}, 'nothing was resumed while the controller lived')
            held.close()
            oracle.resume(T007, 'R7')
            self.assertEqual(seen['interrupted'], [dict(stage='soak', error_kind='ControllerStopped', detail=None)])
            self.assertNotIn('state', seen)


class Keeper(unittest.TestCase):
    def test_the_sign_in_budget_is_judged_per_sliding_hour_over_eight_hours(self):
        rows = [dict(population='keeper', t=t, users=[dict(reused=False, subject_hash='h')], **{'pass': k}) for k, t in enumerate(range(0, 8 * 3600, 780))]  # every 13 minutes
        rows += [dict(population='session', t=t, endpoint='login', status=200) for t in range(0, 8 * 3600, 780)]
        facts = oracle.keeper_facts('\n'.join(json.dumps(r) for r in rows), 8 * 3600)
        self.assertEqual((facts['sign_ins'], facts['max_sign_ins_per_hour']), (37, 5))
        burst = rows + [dict(population='keeper', t=100 + k, users=[dict(reused=False, subject_hash='h')], **{'pass': 100 + k}) for k in range(10)]
        self.assertEqual(oracle.keeper_facts('\n'.join(json.dumps(r) for r in burst), 8 * 3600)['max_sign_ins_per_hour'], 15)


class SlowSamples(unittest.TestCase):
    def test_samples_are_counted_inside_the_window_with_the_longest_gap_and_errors(self):
        lines = [dict(t=1000.0 + 60 * k, containers={}, errors=[]) for k in range(121)]
        data = gzip.compress(b''.join(json.dumps(x).encode() + b'\n' for x in lines))
        self.assertEqual(oracle.soak_sample_facts(data, (1030.0, 1030.0 + 7200)), dict(lines=121, in_window=120, max_gap_s=60.0, errors=0))
        holed = [x for k, x in enumerate(lines) if not 50 <= k < 54]
        holed[3]['errors'] = ['database:database_query_failed']
        data = gzip.compress(b''.join(json.dumps(x).encode() + b'\n' for x in holed) + b'{"t": 1')
        self.assertEqual(oracle.soak_sample_facts(data, (1030.0, 1030.0 + 7200)), dict(lines=117, in_window=116, max_gap_s=300.0, errors=2))

    def test_the_sampler_counts_sockets_and_processes_without_printing_an_address(self):
        with tempfile.TemporaryDirectory() as proc:
            for pid, (fds, threads) in {'7': (5, 3), '8': (2, 1)}.items():
                os.makedirs(f'{proc}/{pid}/fd')
                for k in range(fds):
                    Path(f'{proc}/{pid}/fd/{k}').write_text('')
                Path(f'{proc}/{pid}/status').write_text(f'Name:\tx\nThreads:\t{threads}\n')
            os.makedirs(f'{proc}/7/net')
            head = '  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n'
            Path(f'{proc}/7/net/tcp').write_text(head + ''.join(
                f'   {k}: 0100007F:{port:04X} 0A00000A:{peer:04X} {state} 00000000:00000000 00:00000000 00000000     0        0 1\n'
                for k, (port, peer, state) in enumerate([(8080, 0, '0A'), (8080, 51000, '01'), (8080, 51001, '01'), (41000, 5432, '01'), (41001, 8081, '06')])))
            Path(f'{proc}/7/net/tcp6').write_text(head)
            self.assertEqual(sampler.tcp_counts(proc, '7'), dict(established_in=2, established_out=1, time_wait=1, listen=1))
            self.assertEqual(sampler.process_counts(proc, ['7', '8', '9']), dict(fds=7, threads=4))
        self.assertEqual(sampler.service_of('/maps-staging-gateway-1'), 'gateway')
        self.assertIsNone(sampler.service_of('/p14-gen-r7-soak-0'))
        self.assertEqual(sampler.keyed('anon 10\nshmem 2\nbad x\n'), dict(anon=10, shmem=2))

    def test_the_sampler_writes_whole_lines_until_its_time_or_sigterm(self):
        with tempfile.TemporaryDirectory() as folder:
            now = [0.0]
            with mock.patch.object(sampler, 'sample', lambda *_: dict(t=now[0], containers={}, errors=[])), mock.patch.object(sampler.signal, 'signal'):
                sampler.main([folder + '/s.jsonl', '300', '60'], sleep=lambda s: now.__setitem__(0, now[0] + s), clock=lambda: now[0])
            lines = [json.loads(x) for x in Path(folder + '/s.jsonl').read_text().splitlines()]
            self.assertEqual([x['t'] for x in lines], [0.0, 60.0, 120.0, 180.0, 240.0])
            text = Path(sampler.__file__).read_text()
            self.assertNotIn('remote_address', text)
            self.assertNotIn('print(', text, 'the sampler writes only its own lines')


def container(cid, service, pid=1, restarts=0, created='2026-12-01', project='maps-staging'):
    """The Docker Engine's answer for one container, as far as the sampler reads it."""
    return dict(Id=cid, Name=f'/{project}-{service}-1', Created=created, RestartCount=restarts, State=dict(Pid=pid),
                Config=dict(Labels={'com.docker.compose.project': project, 'com.docker.compose.service': service}))


class SamplerCost(unittest.TestCase):
    """The sampler shares the serving VM's CPU: a sample starts no process and never asks the Engine for its list."""
    def session(self, script, sql='q'):
        """A session whose 'psql' is a local shell script; each opening is counted in self.opened."""
        self.opened, self.up = 0, True
        real = subprocess.Popen

        def popen(argv, **kw):
            self.opened += 1
            self.argv = argv
            return real(['sh', '-c', script], **kw)
        for patch in (mock.patch.object(sampler.subprocess, 'Popen', popen), mock.patch.object(sampler, 'SQL', sql),
                      mock.patch.object(sampler.Engine, 'running', lambda engine, service: [container('db1', service)] if self.up else [])):
            patch.start()
            self.addCleanup(patch.stop)
        session = sampler.Session()
        self.addCleanup(session.close)
        return session

    def test_one_database_session_answers_every_sample(self):
        session = self.session('n=0; while read -r q; do n=$((n+1)); echo "{\\"n\\": $n}"; done')
        self.assertEqual([session.database() for _ in range(3)], [(dict(n=1), None), (dict(n=2), None), (dict(n=3), None)])
        self.assertEqual(self.opened, 1)
        self.assertEqual(self.argv[:4], ['docker', 'exec', '-i', 'db1'])
        process = session.process
        session.close()
        self.assertEqual(process.returncode, 0, 'psql ended at the end of its input and was not killed')

    def test_a_session_that_ended_is_replaced_within_the_sample(self):
        session = self.session('while read -r q; do echo "{\\"ok\\": 1}"; done')
        session.database()
        session.process.kill()
        session.process.wait()
        self.assertEqual(session.database(), (dict(ok=1), None))
        self.assertEqual(self.opened, 2)

    def test_a_failed_query_is_an_error_and_the_next_sample_starts_afresh(self):
        session = self.session('read -r q; exit 3')
        self.assertEqual(session.database(), (None, 'database_query_failed'))
        self.assertIsNone(session.process)
        self.assertIn('ON_ERROR_STOP=1', sampler.Session.ARGV[2], 'a failed query must end psql, or the read waits for its timeout')
        self.up = False
        self.assertEqual(session.database(), (None, 'database_not_running'))

    def test_a_late_answer_is_never_read_as_the_next_samples(self):
        session = self.session('read -r q; sleep 0.4; echo "{\\"late\\": 1}"; read -r q')
        with mock.patch.object(sampler, 'TIMEOUT_S', 0.1), self.assertRaises(TimeoutError):
            session.database()
        self.assertIsNone(session.process)

    def test_containers_are_found_by_cgroup_and_only_the_projects_are_counted(self):
        with tempfile.TemporaryDirectory() as root:
            for cid in ('old', 'new', 'db', 'gone', 'gen'):
                os.makedirs(f'{root}/docker-{cid}.scope')
                Path(f'{root}/docker-{cid}.scope/pids.current').write_text('4\n')
            os.makedirs(f'{root}/ssh.service')
            answers = dict(old=container('old', 'valhalla', restarts=2, created='2026-12-01'), new=container('new', 'valhalla', created='2026-12-02'),
                           db=container('db', 'database', created='2026-11-01'), gen=container('gen', 'gen', project='p14'))
            asked = []

            def get(engine, path):
                asked.append(path)
                return answers.get(path.split('/')[2])
            with mock.patch.object(sampler.Engine, 'get', get):
                group = root + '/docker-{id}.scope'
                out, error = sampler.containers(proc=root, cgroup=group)
                self.assertIsNone(error)
                self.assertEqual({k: (v['restarts'], v['pids']) for k, v in out.items()}, dict(valhalla=(2, 4), database=(0, 4)))
                self.assertEqual(sorted(asked), sorted(f'/containers/{c}/json' for c in ('old', 'new', 'db', 'gone', 'gen')), 'never the list')
                self.assertEqual([c['Id'] for c in sampler.Engine().running(cgroup=group)], ['new', 'old', 'db'])
                self.assertEqual([c['Id'] for c in sampler.Engine().running('database', group)], ['db'])
                answers.clear()
                self.assertEqual(sampler.containers(proc=root, cgroup=group), ({}, 'docker_ps_empty'))


def passing_soak(seconds=600):
    """A complete P14-T007 run as the controller sees it."""
    public = oracle.cases(base.ready(), base.POSTAL, oracle.mix(T007))
    run = base.passing()
    total = seconds + 30
    kinds = oracle.expected_kinds(T007, total)
    stage = run[1]
    stage.update(kinds=kinds, offered=sum(kinds.values()), completed=sum(kinds.values()), rows=sum(kinds.values()))
    results = []
    for k in range(6):
        offsets = oracle.acl_offsets_ms(T007, k, total * 1000)
        acl = [dict(probe=oracle.ACL_PROBES[j % 4], user=T007['users'][k], correct=True, scheduled_ms=o) for j, o in enumerate(offsets)]
        results.append(dict(acl=dict(rows=acl), readback=dict(complete=True, lost=0, rows=[dict(status=200, correct=True)] * 3),
                            heap=dict(size_limit_bytes=176 << 20, used_bytes=60 << 20)))
    soak = dict(lines=seconds // 60 + 2, in_window=seconds // 60, max_gap_s=60.0, errors=0)
    return [T007, stage, run[2], run[3], public, *run[5:9], seconds, results, soak]


class Schedule(unittest.TestCase):
    def test_at_eight_hours_the_six_shards_partition_the_single_schedule_and_the_generator_accepts_every_configuration(self):
        """CP-112 at the length the controller really runs: the generator validates each shard's 28,830 s configuration
        (maxDurationMs) and the shards together offer the single schedule, each under the gateway's 100/s per client."""
        configs = base.Workload.shards_partition(self, T007, (('bounded', 1200), ('soak', 28800)), 100)
        self.assertEqual(configs[-1]['seconds'], 28830)
        self.assertEqual(sum(oracle.expected_kinds(T007, 28830).values()), 6342600)


class Placement(unittest.TestCase):
    def test_a_soak_shard_has_the_processor_time_to_send_every_offer_and_the_rated_runs_keep_theirs(self):
        self.assertEqual(oracle.SOAK_PLACEMENT['generator_cpus'], '1', 'at 0.3 the quota ran out in every late second (S23)')
        self.assertEqual(oracle.PLACEMENT['generator_cpus'], '0.3', 'P14-T005 unchanged')
        self.assertEqual(oracle.SOAK_PLACEMENT['max_lag_ms'], oracle.PLACEMENT['max_lag_ms'], 'the lateness limit is not relaxed')

    def test_each_sample_records_the_shared_memory_postgres_reserved(self):
        self.assertIn("'shared_memory_bytes', pg_size_bytes(current_setting('shared_memory_size'))", sampler.SQL)


class EvaluateSoak(unittest.TestCase):
    def test_a_complete_soak_passes_the_controllers_assertions(self):
        ok, assertions = base.evaluate(*passing_soak())
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])
        self.assertNotIn('all_offered_work_correct', assertions, 'errors and budgets are the recorder\'s (S10)')

    def test_each_soak_assertion_fails_on_its_own_defect(self):
        cases = {
            'schedule_offered_exactly': lambda r: r[1].update(rows=r[1]['rows'] - 1),
            'every_endpoint_answered': lambda r: r[1]['endpoints'].pop('relation'),
            'soak_samples_complete': lambda r: r[11].update(max_gap_s=181.0),
            'acl_sample_correct': lambda r: r[10][2]['acl']['rows'].pop(),
            'acknowledged_writes_read_back': lambda r: r[10][1]['readback'].update(lost=1),
            'sign_ins_within_budget': lambda r: r[3]['bounded-0'].update(sign_ins=40, max_sign_ins_per_hour=15),
            'generator_heap_capped': lambda r: r[10][4]['heap'].update(size_limit_bytes=4 << 30),  # node sized its heap from the VM
        }
        for name, change in cases.items():
            run = passing_soak()
            change(run)
            ok, assertions = base.evaluate(*run)
            self.assertFalse(ok, name)
            self.assertFalse(assertions[name], name)
        run = passing_soak()
        run[3]['bounded-0'].update(sign_ins=37, max_sign_ins_per_hour=5)
        self.assertTrue(base.evaluate(*run)[0], 'many sign-ins over eight hours are within the hourly budget')
        for missing in (None, dict(lines=3, in_window=3, max_gap_s=60.0, errors=0), dict(lines=12, in_window=10, max_gap_s=60.0, errors=1)):
            run = passing_soak()
            run[11] = copy.deepcopy(missing)
            self.assertFalse(base.evaluate(*run)[1]['soak_samples_complete'], missing)

    def test_only_the_full_length_is_the_soak_and_its_validation_is_this_plans(self):
        self.assertEqual((T007['full_stage'], T007['full_seconds']), ('soak', 28800))
        self.assertEqual(T007['validation'], 'execution/maps-priority/p14-t007-oracle/Phase3_Soak/validation.md')
        self.assertFalse(T007['keep_rows'])
        with mock.patch.object(sys, 'argv', ['p14_oracle.py']):
            for argv in (['--procedure', 'P14-T007', '--seconds', '28801'], ['--procedure', 'P14-T007', '--seconds', '0']):
                with self.assertRaises(SystemExit), mock.patch('sys.stderr'):
                    oracle.main(argv)


if __name__ == '__main__':
    unittest.main()
