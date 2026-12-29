"""P14 controller (scripts/performance/p14_oracle.py: P14-T005 and P14-T004) and shard keeper (p14_keeper.py).

Coverage map (Phase 3 checklist): the generator's own behaviour per endpoint is in p14-t005.test.mjs; P13-T011's profile
and the shared merge/sampler are in mixed-public-load.test.mjs and test_p13_oracle.py. This file adds what the P14
controller and keeper bring: the mix taken from the workload file, the configurations the controller writes at the
lengths it runs them (CP-112), every assertion of a run evaluated from its own numbers, the session keeper's refresh
cadence and its redaction, and the evidence scrubber. P14-T004 adds: the source smoke's mix read from the workload file, its
ten-shard configurations at its lengths, the ACL probe instants shared with the generator, and the smoke's assertions
(Phase4_Smoke/validation.md), each failing on its own defect while 429s are reported, not failed."""
import base64
import contextlib
import copy
import gzip
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'tests/performance'))
import oracle_load as shared  # noqa: E402
import p14_keeper as keeper  # noqa: E402
import p14_oracle as oracle  # noqa: E402
import test_load_users as phase2  # noqa: E402  (its FakeEdge answers as the Go session handlers do)

GENERATOR = (ROOT/'scripts/performance/mixed-public-load.mjs').as_uri()
CA = '-----BEGIN CERTIFICATE-----x'
T005, T004, T007 = oracle.PROCEDURES['P14-T005'], oracle.PROCEDURES['P14-T004'], oracle.PROCEDURES['P14-T007']


def node(script, *args, stdin=None):
    done = subprocess.run(['node', '--input-type=module', '-e', script, *args], input=stdin, capture_output=True, text=True, timeout=300)
    return done.stdout + done.stderr


def ready():
    tiles = [dict(path='/public/' + 'a' * 64 + f'/tiles/14/{i}/0.mvt', sha256='b' * 64, stored_sha256='e' * 64, decoded_bytes=1000 + i, xyz=[14, i, 0]) for i in range(3)]
    base = '/api/v1/release/v1/sets/x/'
    services = dict(postal=base + 'postal/', search=base + 'search/', graph=base + 'graph/')
    postal = {'560016': dict(status=200, sha256='c' * 64, body=dict(postal_code='560016', release=dict(release_id='r1')))}
    routes = [dict(name=f'c{i}', body=dict(locations=[]), status=200, code=None, distance_m=1000.0 + i) for i in range(oracle.MIN_ROUTE_CASES)]
    routes += [dict(name='far', body=dict(locations=[]), status=200, code=None, distance_m=60000.0), dict(name='off', body={}, status=422, code='NO_NEARBY_ROAD', distance_m=None)]
    return dict(release='rel', dynamic_releases=['rel'], tile_release_count=1, tile_release=None, tile_statuses={'200': 3}, services=services, tiles=tiles, postal=postal, routes=routes)


POSTAL = [('560016', 77.66, 12.99)]


class Workload(unittest.TestCase):
    def test_the_mix_is_the_workload_file_and_the_generator_profile(self):
        """A kind dropped from either side (planted defect: mix_drops_an_endpoint) fails here."""
        mix = oracle.mix(T005)
        self.assertEqual(mix, dict(map=200, postal=6, route=5, search=4, area_read=3, write=1, relation=1))
        self.assertEqual(oracle.mix(T004), dict(map=425, postal=50, route=20, write=5), 'the source smoke (production-workload validation.source_500_rps_smoke)')
        for procedure in (T005, T004, T007):
            placement = procedure['placement']
            out = node("import {PROFILES} from %s;const p=PROFILES[%s];console.log(JSON.stringify([p.mix,p.maxBodyBytes,p.shards,p.users,p.timeoutMs,p.maxLagMs,p.maxDurationMs,p.acl?{first_ms:p.acl.firstMs,step_ms:p.acl.shardStepMs,every_ms:p.acl.everyMs}:null]));"
                       % (json.dumps(GENERATOR), json.dumps(procedure['profile'])))
            self.assertEqual(json.loads(out.strip().splitlines()[-1]),
                             [oracle.mix(procedure), oracle.MAX_BODY_BYTES, placement['shards'], len(procedure['users']), placement['timeout_ms'], placement['max_lag_ms'],
                              (procedure['full_seconds'] + (0 if procedure is T004 else 60)) * 1000, procedure['acl']], procedure['id'])
        self.assertEqual(oracle.mix(T007), mix, 'the soak runs the adopted small_pilot mix (S2)')
        self.assertEqual((T007['users'], T007['full_seconds'], T007['full_stage'], T007['placement']['warmup_seconds']), (T005['users'], 28800, 'soak', 30))
        self.assertEqual((T004['placement']['warmup_seconds'], T004['full_seconds'], T004['full_stage']), (0, 60, 'smoke'), 'no warm-up (E3)')
        self.assertEqual(oracle.load_users.USERS, tuple(range(481, 491)), 'ten load users (E5)')
        self.assertEqual(T005['users'], (481, 482, 483, 484, 485, 486))
        for procedure in (T005, T004):
            rates = oracle.mix(procedure)
            self.assertEqual(oracle.load_users.WRITE_LOADS[procedure['id']], (rates['write'] + rates.get('relation', 0), procedure['users']), procedure['id'])
        self.assertLessEqual(T004['placement']['shards'] * T004['placement']['max_in_flight'], 512, "inside the gateway's backend pool (E6)")
        cyc = shared.cycle(mix)
        self.assertEqual(len(cyc), 220)
        self.assertEqual({k: cyc.count(k) for k in mix}, mix)
        self.assertEqual(shared.cycle(dict(map=40, route=1)), ['route'] + ['map'] * 40, "P13-T011's cycle")

    def test_inputs_are_seeded_and_broad(self):
        # A stand-in corpus with the four car cases: the retained corpus lives under the ignored evidence/ (CP-110).
        corpus = dict(cases=[dict(id=n, locations=[dict(lon=77.0, lat=12.0), dict(lon=77.001, lat=12.0)]) for n in oracle.CORPUS_ROUTES])
        self.assertEqual(oracle.route_candidates(corpus=corpus), oracle.route_candidates(corpus=corpus), 'the same seed draws the same pairs')
        names = [c['name'] for c in oracle.route_candidates(corpus=corpus)]
        self.assertEqual(len(names), len(oracle.CORPUS_ROUTES) + len(oracle.CITIES) * oracle.ROUTE_PAIRS_PER_CITY)
        self.assertEqual(len(oracle.tile_requests()), len(oracle.CITIES) * len(oracle.TILE_ZOOMS) * 12, 'a 4x3 viewport per city and zoom (D23)')
        self.assertEqual(sorted({z for z, _, _ in oracle.tile_requests()}), [10, 11, 12, 13, 14])
        self.assertEqual(oracle.tile_xy(77.5946, 12.9716, 14), (11723, 7596))
        search = oracle.search_cases('/s/')
        self.assertEqual([c['endpoint'] for c in search[:3]], ['search_text', 'search_reverse', 'search_places'])
        self.assertEqual(len(search), 3 * 20)

    def test_cases_take_fixed_answers_from_readiness_and_refuse_an_unusable_capture(self):
        cases = oracle.cases(ready(), POSTAL, oracle.mix(T005))
        self.assertEqual(sorted(oracle.cases(ready(), POSTAL, oracle.mix(T004))), ['map', 'postal', 'route'], 'the smoke has no search cases')
        self.assertEqual([c['endpoint'] for c in cases['postal']], ['postal_code', 'postal_neighbours', 'postal_point'])
        self.assertEqual(cases['postal'][0]['check'], dict(type='postal_code', code='560016', sha256='c' * 64))
        self.assertEqual([c['check'] for c in cases['map']], [dict(type='stored_sha256', sha256='e' * 64)] * 3, 'the generator checks the stored bytes')
        self.assertEqual(oracle.readiness_report(ready(), cases)['tile_decoded_bytes'], [1000, 1001, 1002], 'in case order')
        self.assertIn('release_id=r1&include_geometry=true&format=geojson&include_corners=false&limit=16', cases['postal'][1]['path'])
        self.assertEqual(len(cases['route']), oracle.MIN_ROUTE_CASES + 1, 'refused candidates are left out')
        self.assertEqual(sorted({c['endpoint'] for c in cases['route']}), ['route_long', 'route_short'])
        for change in (lambda r: r.update(dynamic_releases=['rel', 'other']), lambda r: r.update(tile_release_count=2),
                       lambda r: r['postal']['560016'].update(status=404), lambda r: r.update(routes=r['routes'][:5]),
                       lambda r: r['tiles'][1].update(decoded_bytes=oracle.MAX_BODY_BYTES + 1)):
            capture = ready()
            change(capture)
            with self.assertRaises(RuntimeError):
                oracle.cases(capture, POSTAL, oracle.mix(T005))

    def test_a_route_answered_503_is_named_in_the_report(self):
        capture = ready()
        capture['routes'].append(dict(name='down', body={}, status=503, code='GRAPH_UNAVAILABLE', distance_m=None))
        report = oracle.readiness_report(capture, oracle.cases(capture, POSTAL, oracle.mix(T005)))
        self.assertEqual(report['routes_unavailable'], {'down': 'GRAPH_UNAVAILABLE'}, 'a refusal (422) is not an outage')
        self.assertEqual(oracle.readiness_report(ready(), {})['routes_unavailable'], {})

    def capture(self, tile, encoding):
        """READINESS as the VM runs it, against a fake origin that answers the one tile with these bytes."""
        sent, printed = [], io.StringIO()
        answers = {'/api/v1/release/v1/context': dict(release='rel', services=dict(postal='v1/p/', search='v1/s/', graph='v1/g/')),
                   '/assets/a/release.json': dict(tilejson='tiles.json'), '/assets/a/tiles.json': dict(tiles=['t/{z}/{x}/{y}.mvt']),
                   '/api/v1/release/v1/g/capabilities': dict(graph_release='g', coverage_snapshot='c', profile_gate='p')}

        class Origin:
            def __init__(self, host, timeout):
                pass

            def request(self, method, path, body, headers):
                sent.append((path, headers.get('Accept-Encoding')))
                self.path = path

            def getresponse(self):
                is_tile = self.path.endswith('.mvt')
                raw = tile if is_tile else json.dumps(answers[self.path]).encode()
                headers = [('Content-Encoding', encoding)] if is_tile and encoding else []
                return types.SimpleNamespace(status=200, read=lambda: raw, getheaders=lambda: headers)

            def close(self):
                pass
        spec = dict(host='maps.example', ca_file='ca', asset_release='/assets/a/release.json', pace_s=0, tiles=[[14, 1, 2]], postal=[], routes=[])
        context = types.SimpleNamespace(verify_flags=0, wrap_socket=lambda *a, **k: None)
        with mock.patch('ssl.create_default_context', return_value=context), mock.patch('socket.create_connection'), \
                mock.patch('http.client.HTTPSConnection', Origin), mock.patch.object(sys, 'argv', ['-', base64.b64encode(json.dumps(spec).encode()).decode()]), \
                mock.patch('sys.stdout', printed):
            exec(compile(oracle.READINESS, 'readiness', 'exec'), {})
        return json.loads(printed.getvalue().split('ready=', 1)[1]), sent

    def test_readiness_decodes_each_tile_once_and_records_both_hashes_and_the_size(self):
        body = b'tile' * 500
        stored = gzip.compress(body)
        ready_, sent = self.capture(stored, 'gzip')
        self.assertEqual(ready_['tiles'], [dict(path='/assets/a/t/14/1/2.mvt', stored_sha256=hashlib.sha256(stored).hexdigest(),
                                                sha256=hashlib.sha256(body).hexdigest(), decoded_bytes=2000, xyz=[14, 1, 2])])
        self.assertIn(('/assets/a/t/14/1/2.mvt', 'gzip'), sent, 'asked as the generator asks')
        for tile, encoding, error in ((b'not gzip at all', 'gzip', gzip.BadGzipFile), (body, None, AssertionError), (stored, 'br', AssertionError)):
            with self.assertRaises(error):
                self.capture(tile, encoding)

    def test_the_cloudflare_check_compares_the_decoded_hot_tile_with_its_capture(self):
        body = b'hot tile'
        tile = dict(path='/t.mvt', sha256=hashlib.sha256(body).hexdigest(), stored_sha256=hashlib.sha256(b'other bytes').hexdigest())

        def opener(served):
            def answer(request, timeout):
                reply = mock.MagicMock(status=200, headers={'Content-Encoding': 'gzip'})
                reply.read.return_value = gzip.compress(served, 1)
                reply.__enter__.return_value = reply
                return reply
            return types.SimpleNamespace(open=answer)
        self.assertTrue(oracle.cloudflare_check('h', 'a', tile, opener(body))['public_tile_matches_capture'], 'recompressed is the same tile')
        self.assertFalse(oracle.cloudflare_check('h', 'a', tile, opener(b'another'))['public_tile_matches_capture'])

    def test_a_drill_checks_the_captured_hot_tile_through_cloudflare_when_finished_or_resumed(self):
        """finish() itself, on both routes to it; only the VM, the network and the stage's fact readers are stubbed."""
        drill = oracle.PROCEDURES['P14-T017']
        stage, capture = drill['full_stage'], ready()
        public = oracle.cases(capture, POSTAL, oracle.mix(drill))
        hot = dict(path=capture['tiles'][0]['path'], sha256=capture['tiles'][0]['sha256'])
        run = types.SimpleNamespace(id='R17', started=0.0, remove=lambda: None, fetch=lambda name, _: json.dumps(
            dict(area=dict(id='area-1')) if name == 'results/acl-0.json' else dict(cases=public)))
        checked = []

        def check(host, area_id, tile):
            checked.append((host, area_id, tile))
            return dict(public_tile_matches_capture=True)

        def summary():
            return dict(status='passed', start_epoch=1000.0, resources={}, row_facts=dict(writes_by_user={}))

        def report():
            return dict(procedure=drill['id'], stage=stage, seconds=drill['full_seconds'], errors=[], before={}, cleanup_before={},
                        readiness=oracle.readiness_report(capture, public))
        facts = ('keeper_facts', 'guard_facts', 'cache_drill_facts', 'build_drill_facts', 'soak_sample_facts', 'writes_per_user_per_minute')
        with tempfile.TemporaryDirectory() as tmp, mock.patch.multiple(oracle, cloudflare_check=check, evaluate=lambda *a: (True, {}),
                                                                       **{name: mock.MagicMock(return_value={}) for name in facts}), \
                mock.patch.object(oracle.load_users, 'run_vm', lambda command: {}), \
                mock.patch.multiple(oracle.load, Run=lambda *a: run, wait_stage=lambda *a: None, collect_stage=lambda *a, **k: (summary(), [], {}),
                                    active_data=lambda *a: {}, public_hostname=lambda: 'maps.test', log=lambda *a, **k: None), \
                mock.patch.dict(drill, runs=Path(tmp)), contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(oracle, 'ROOT', Path(tmp)):
            out = Path(tmp)/'R17'
            out.mkdir()
            for k in range(drill['placement']['shards']):
                (out/f'{stage}-{k}-load-result.json').write_text('{}')
            for _, output, *_ in drill['side']:
                (out/f'{stage}-{output}.gz').write_bytes(b'')
            finished = report()
            oracle.finish(drill, run, out, finished, 'maps.test', public, summary(), {})
            self.assertEqual(finished['cloudflare_check'], dict(public_tile_matches_capture=True))
            oracle.launched(out, report(), 1)
            oracle.resume(drill, 'R17')
            resumed = json.loads((out/'report.json').read_text())
            self.assertEqual((resumed['errors'], resumed['cloudflare_check']), ([], dict(public_tile_matches_capture=True)))
        self.assertEqual(checked, [('maps.test', 'area-1', hot)] * 2)

    def test_the_generator_accepts_every_shard_configuration_the_controller_writes_at_its_lengths(self):
        """Each shard at the bounded and rated lengths plus the warm-up, and the shards together partition the single
        schedule: every offer once, each signed-in offer on its user's shard, each shard under 100/s (CP-112)."""
        self.shards_partition(T005, (('bounded', 150), ('rated', 1800)), 100)
        self.assertEqual(oracle.expected_kinds(T005, 1830)['write'], 1830)

    def test_the_smoke_configurations_partition_the_schedule_at_half_the_gateway_window(self):
        """P14-T004 (E4): ten shards at 20 s and the 60 s smoke, each under 51 offers/s, each with the ACL folder."""
        configs = self.shards_partition(T004, (('bounded', 20), ('smoke', 60)), 51)
        self.assertTrue(all(c['aclDir'] == '/results' for c in configs))
        self.assertEqual(oracle.expected_kinds(T004, 60), dict(map=25500, postal=3000, route=1200, write=300))

    def test_acl_probe_instants_are_the_generators(self):
        out = node("import {aclOffsets} from %s;console.log(JSON.stringify([[0,9].map(i=>[aclOffsets(i,60000,'p14-t004'),aclOffsets(i,20000,'p14-t004')]),"
                   "[0,5].map(i=>[aclOffsets(i,28830000,'p14-t007'),aclOffsets(i,1230000,'p14-t007')])]));" % json.dumps(GENERATOR))
        self.assertEqual(json.loads(out.strip().splitlines()[-1]), [[[oracle.acl_offsets_ms(T004, i, 60000), oracle.acl_offsets_ms(T004, i, 20000)] for i in (0, 9)],
                                                                    [[oracle.acl_offsets_ms(T007, i, 28830000), oracle.acl_offsets_ms(T007, i, 1230000)] for i in (0, 5)]])
        self.assertEqual(oracle.expected_acl_probes(T004, 60000), 100, 'Phase4_Smoke/validation.md item 12')
        self.assertEqual(oracle.expected_acl_probes(T005, 60000), 0)
        self.assertEqual(oracle.expected_acl_probes(T007, 28830000), 3 * 480 + 3 * 479, 'one probe a minute per shard over the soak: shards 0-2 fit 480, shards 3-5 fit 479 (S5)')

    def shards_partition(self, procedure, lengths, max_rate):
        placement = procedure['placement']
        public = oracle.cases(ready(), POSTAL, oracle.mix(procedure))
        configs = [oracle.shard_config(procedure, public, ready(), stage, seconds + placement['warmup_seconds'], 'run', CA, 1765600000000, k)
                   for stage, seconds in lengths for k in range(placement['shards'])]
        # configs go on stdin: Linux caps one argument at 128 KiB (foundation-checks run 49230866846)
        script = ("import {mixedLoad,assignment} from %s;import {readFileSync} from 'node:fs';const configs=JSON.parse(readFileSync(0,'utf8'));let refused=0;const seen={};"
                  "for(const c of configs){try{await mixedLoad(c,{signal:AbortSignal.abort()});}catch(e){if(/invalid/.test(e.message)){refused++;console.log(e.message);}}"
                  "const a=assignment(c.cycle,c.users,c.shard.count),n=Math.ceil(c.rps*c.seconds),s=seen[c.stage]??={count:n,mine:0,users:{},bad:0};let mine=0;"
                  "for(let g=0;g<n;g++){const x=a(g);if(x.shard!==c.shard.index)continue;mine++;if(x.user!==undefined){s.users[x.user]=c.shard.index;}}"
                  "s.mine+=mine;s.max=Math.max(s.max??0,mine/c.seconds);}"
                  "console.log('refused='+refused);console.log('seen='+JSON.stringify(seen));") % json.dumps(GENERATOR)
        out = node(script, stdin=json.dumps(configs))
        self.assertIn('refused=0', out, out)
        seen = json.loads(out.split('seen=', 1)[1].splitlines()[0])
        for stage, seconds in lengths:
            self.assertEqual(seen[stage]['mine'], seen[stage]['count'], stage)
            self.assertLess(seen[stage]['max'], max_rate, stage)
            self.assertEqual(seen[stage]['users'], {str(u): k for k, u in enumerate(procedure['users'])}, 'one user per shard')
        self.assertEqual(configs[-1]['seconds'], lengths[-1][1] + placement['warmup_seconds'])
        return configs


class Containers(unittest.TestCase):
    def setUp(self):
        self.run = type('R', (), dict(id='20261214T050000Z', dir='/opt/maps/p14-t005/runs/20261214T050000Z', label=oracle.LABEL))()

    def test_each_shard_is_a_capped_client_with_its_keeper_its_secrets_and_a_private_state(self):
        names, script = shared.generator_script(self.run, 'bounded', 180, oracle.PLACEMENT, 'p14-gen', oracle.shard_command,
                                                oracle.shard_mounts(self.run), oracle.SHARD_EXTRA)
        self.assertEqual(len(names), 6)
        for part in ('--network maps-staging_ingress', '--cpus 0.3', '--memory 256m', '--memory-swap 256m', '--pids-limit 96', '--read-only',
                     '--cap-drop ALL', '--user 65534:65534', '--tmpfs /state:rw,size=1m,mode=0700,uid=65534,gid=65534', f'--label {oracle.LABEL}={self.run.id}',
                     'dst=/secrets,readonly', 'dst=/origin.crt,readonly', 'dst=/keeper.json,readonly', oracle.load.GENERATOR_IMAGE):
            self.assertEqual(script.count(part), 6, part)
        for k in range(6):
            self.assertIn(f'src={self.run.dir}/secrets-bounded-{k},dst=/secrets', script)
            self.assertIn(f'/results/bounded-{k}-sessions.jsonl', script)
        command = oracle.shard_command('bounded-0')
        self.assertLess(command.index('p14_keeper.py'), command.index('/node '), 'the keeper starts first')
        self.assertTrue(command.endswith("code=$?; kill -TERM $k; wait $k; exit $code'"), "the generator's exit is the shard's")
        done = subprocess.run(['bash', '-n'], input=script, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_shard_that_stopped_early_still_leaves_its_error_and_keeper_log_in_evidence(self):
        # The first live run (20261214T060456Z) lost every shard's keeper log: shard 0 never wrote its summary, and the
        # first missing file ended the fetch.
        import gzip
        from unittest import mock

        class Run:
            id, dir, label = 'R1', '/vm/r1', 'maps.p14-oracle'
            files = {'results/bounded-samples.txt.gz': gzip.compress(b''), 'config-bounded-0.json': json.dumps(dict(shard=dict(startAtEpochMs=1000))).encode(),
                     'results/bounded-0-stderr.txt': b'{"error_kind":"setup_failed"}\n', 'results/bounded-0-sessions.jsonl': b'{"population":"keeper"}\n',
                     'results/bounded-1-stdout.txt': b'', 'results/bounded-1-stderr.txt': b'', 'results/bounded-1-sessions.jsonl': b'',
                     'results/bounded-1-load-result.json': json.dumps(dict(status='passed', offered=0, completed=0)).encode(),
                     'results/bounded-1-responses.jsonl.gz': gzip.compress(b''), 'results/bounded-1-host-config.json': b'{}'}

            scripts, uploaded = [], {}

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

        with tempfile.TemporaryDirectory() as out:
            summary, _, extras = shared.run_stage(Run(), Path(out), 'bounded', 1, dict(oracle.PLACEMENT, shards=2), lambda shard, at: b'{}', 'p14-gen',
                                                  mounts=oracle.shard_mounts(Run()), shard_files=('sessions.jsonl',))
            self.assertEqual((Path(out)/'bounded-0-stderr.txt').read_bytes(), Run.files['results/bounded-0-stderr.txt'])
            self.assertEqual(extras['bounded-0']['sessions.jsonl'], Run.files['results/bounded-0-sessions.jsonl'])
        self.assertEqual(summary['status'], 'failed')
        launch = dict(Run.scripts)['bounded_launch']
        self.assertIn('setsid -f sh /vm/r1/stage-bounded.sh', launch, 'the stage runs detached from the ssh session')
        self.assertIn('< /dev/null', launch)
        self.assertTrue(Run.uploaded['stage-bounded.sh'][0].decode().rstrip().endswith('gzip -f /vm/r1/results/bounded-samples.txt'),
                        'the stage ends by writing the file wait_stage looks for')
        self.assertEqual((summary['start_epoch'], summary['controller_lost_polls']), (1.0, 0))
        self.assertEqual(summary['missing_files'], ['bounded-0-stdout.txt', 'bounded-0-load-result.json', 'bounded-0-responses.jsonl.gz', 'bounded-0-host-config.json'])
        # only an absent file (exit 3 of the remote test) is tolerated; an ssh failure still stops the run
        run = shared.Run.__new__(shared.Run)
        run.target, run.dir = None, '/vm/r1'
        with mock.patch.object(shared.remote, 'ssh_argv', return_value=['ssh']):
            for code, missing_ok, expected in ((3, True, None), (3, False, RuntimeError), (255, True, RuntimeError), (0, True, b'x')):
                with mock.patch.object(shared.subprocess, 'run', return_value=subprocess.CompletedProcess([], code, b'x' if code == 0 else b'', b'')):
                    if expected is RuntimeError:
                        self.assertRaises(RuntimeError, run.fetch, 'results/f', 's', missing_ok=missing_ok)
                    else:
                        self.assertEqual(run.fetch('results/f', 's', missing_ok=missing_ok), expected)

    def test_a_lost_connection_is_waited_out_until_the_stage_ends_or_its_deadline(self):
        # run 20261215T104510Z: the Mac's network dropped 11 minutes into the rated run and the controller died while the
        # stage went on to the end on the VM.
        class Run:
            id, dir, operation, started = 'R1', '/vm/r1', 'p14_oracle', 0.0

            def __init__(self, answers):
                self.answers = list(answers)

            def sh(self, script, stage, timeout=300, retain_stderr=True):
                self.last = script
                answer = self.answers.pop(0)
                if isinstance(answer, Exception):
                    raise answer
                return answer
        now, naps = [0.0], []

        def sleep(seconds):
            naps.append(seconds)
            now[0] += seconds
        run = Run([shared.remote.RemoteError('ssh_unavailable'), shared.remote.RemoteError('send_failed'), 'running\n', 'ended\n'])
        with mock.patch('builtins.print'):
            self.assertEqual(shared.wait_stage(run, 'rated', 600, sleep=sleep, clock=lambda: now[0]), 2)
        self.assertIn('test -e /vm/r1/results/rated-samples.txt.gz', run.last)
        self.assertEqual(naps, [30, 30, 30])
        run = Run(['running\n'] * 30)
        self.assertRaisesRegex(RuntimeError, 'stage_did_not_finish', shared.wait_stage, run, 'rated', 90, sleep=sleep, clock=lambda: now[0])
        self.assertEqual(shared.stage_deadline(1830, oracle.PLACEMENT), 1830 + oracle.PLACEMENT['start_lead_seconds'] + 600)

    def test_only_a_run_cut_off_during_its_stage_is_resumable(self):
        cut = dict(stage='rated', passed=False, errors=[dict(stage='rated', error_kind='RemoteError', detail=None)])
        self.assertTrue(oracle.resumable(cut))
        for label, report in (('finished', dict(cut, stages={})), ('passed', dict(cut, passed=True)),
                              ('before the stage', dict(cut, errors=[dict(stage='readiness', error_kind='RemoteError', detail=None)])),
                              ('a check failed, not the connection', dict(cut, errors=[dict(stage='rated', error_kind='RuntimeError', detail='x')]))):
            self.assertFalse(oracle.resumable(report), label)

    def test_the_runner_carries_the_browser_sources_and_the_keeper(self):
        files = oracle.runner_files()
        for name in ('runner/scripts/performance/mixed-public-load.mjs', 'runner/scripts/performance/web-validators.mjs',
                     'runner/scripts/performance/p14_keeper.py', 'runner/scripts/performance/load_users_vm.py',
                     'runner/apps/web/src/map/directions.ts', 'runner/apps/web/src/areas/saved.ts', 'runner/apps/web/src/auth-lifecycle.ts'):
            self.assertIn(name, files)

    def test_keeper_configuration_owns_one_user_and_reaches_caddy_as_the_shard(self):
        base = dict(host='h', origin='https://h', issuer='https://i', dev_otp_base='https://d', ca_file='/x', users=[1], state_dir='/x', connect='127.0.0.1')
        for procedure in (T005, T004):
            configs = [oracle.keeper_config(procedure, base, k, 600) for k in range(procedure['placement']['shards'])]
            self.assertEqual([c['users'] for c in configs], [[u] for u in procedure['users']])
            for c in configs:
                self.assertEqual((c['connect'], c['state_dir'], c['ca_file'], c['subjects_file']), ('proxy', '/state', '/origin.crt', '/secrets/subjects.json'))
                self.assertEqual(c['interval_seconds'], 15)


def evaluate(procedure, stage, rows, *rest):
    """The controller's evaluate with the stage's row facts computed from `rows` as the single pass computes them (the
    fixtures below list only the rows the facts need)."""
    writes = {}
    for r in rows:
        if r['kind'] in ('write', 'relation'):
            writes[r['user']] = writes.get(r['user'], 0) + 1
    facts = dict(rows=stage.get('rows', len(rows)), writes_by_user=writes, incorrect_2xx=sum(1 for r in rows if r.get('status_class') == '2xx' and not r.get('correct')),
                 unnamed_429=sum(1 for r in rows if r.get('status_class') == '429' and not r.get('refusal_code')))
    return oracle.evaluate(procedure, dict(stage, row_facts=facts), *rest)


def passing():
    endpoints = {name: dict(offered=10, completed=10, correct=10, failed=0, unsent=0, measured=8, p50_ms=1.0, p95_ms=2.0, p99_ms=3.0, max_ms=4.0,
                            classes={'2xx': 10}, refusals={})
                 for name in ('map', 'postal_code', 'postal_neighbours', 'postal_point', 'route_short', 'route_long', 'search_text', 'search_reverse',
                              'search_places') + oracle.SIGNED_ENDPOINTS}
    total = 150 + oracle.PLACEMENT['warmup_seconds']
    kinds = oracle.expected_kinds(T005, total)
    stage = dict(status='passed', offered=sum(kinds.values()), completed=sum(kinds.values()), failed=0, unsent=0, kinds=kinds, endpoints=endpoints,
                 logical_actors=25, setup=[dict(correct=True)] * 24)
    rows = [dict(kind='write', user=u) for u in T005['users'] for _ in range(30)]
    keepers = {f'bounded-{k}': dict(passes=12, failed_passes=0, shed_then_passed=0, secret_refusals=0, sign_ins=1, max_sign_ins_per_hour=1, users=['h'], refreshes=2, max_refresh_gap_s=170.0, stopped=True)
               for k in range(6)}
    clean = dict(error_kind=None, cleanup=dict(ok=True, subjects=6, deleted=200, remaining={'owned': 0, 'spatial.area_records': 0}))
    data = dict(release='r', containers={'release': '0:t'})
    return [T005, stage, rows, keepers, oracle.cases(ready(), POSTAL, oracle.mix(T005)), data, copy.deepcopy(data), copy.deepcopy(clean), copy.deepcopy(clean), 150]


class Evaluate(unittest.TestCase):
    def test_a_complete_run_passes_every_named_assertion(self):
        ok, assertions = evaluate(*passing())
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])

    def test_each_failure_fails_its_own_assertion(self):
        cases = {
            'all_offered_work_correct': lambda r: r[1].update(unsent=1),
            'mix_offered_as_declared': lambda r: r[1]['kinds'].update(relation=r[1]['kinds']['relation'] - 1),
            'every_endpoint_answered_correctly': lambda r: r[1]['endpoints'].pop('relation'),
            'per_endpoint_statistics': lambda r: r[1]['endpoints']['search_places'].update(p99_ms=None),
            'actors': lambda r: r[1].update(logical_actors=24),
            'setup_correct': lambda r: r[1].update(setup=[dict(correct=True)] * 23 + [dict(correct=False)]),
            'per_user_write_rate_within_quota': lambda r: r[2].extend([dict(kind='relation', user=481)] * 3000),
            'every_shard_kept_its_session': lambda r: r[3]['bounded-3'].update(failed_passes=1),
            'sign_ins_within_budget': lambda r: r[3]['bounded-1'].update(sign_ins=15, max_sign_ins_per_hour=15),
            'session_refreshed_within_3_minutes': lambda r: r[3]['bounded-5'].update(max_refresh_gap_s=181.0),
            'cleanup_after_left_zero': lambda r: r[8]['cleanup']['remaining'].update(owned=1),
            'cleanup_before_left_zero': lambda r: r[7].update(error_kind='remote_timeout'),
            'writes_were_removed': lambda r: r[8]['cleanup'].update(deleted=3),
            'active_release_unchanged': lambda r: r[6].update(release='r2'),
            'serving_never_restarted': lambda r: r[6]['containers'].update(release='1:t'),
        }
        for name, change in cases.items():
            run = passing()
            change(run)
            ok, assertions = evaluate(*run)
            self.assertFalse(ok, name)
            self.assertFalse(assertions[name], name)

    def test_an_endpoint_failure_inside_a_passing_total_still_fails(self):
        run = passing()
        run[1]['endpoints']['note_get'].update(correct=9, failed=1)
        self.assertFalse(evaluate(*run)[1]['every_endpoint_answered_correctly'])


def passing_smoke():
    """A complete P14-T004 smoke as the controller sees it: 60 s, ten shards, every answer 2xx and correct, 100 correct
    ACL probes and a complete read-back."""
    public = oracle.cases(ready(), POSTAL, oracle.mix(T004))
    names = sorted({c['endpoint'] for v in public.values() for c in v}) + ['area_create', 'area_update', 'note_create']
    kinds = oracle.expected_kinds(T004, 60)
    endpoints = {n: dict(kind='write' if n in ('area_create', 'area_update', 'note_create') else 'map' if n == 'map' else 'postal' if n.startswith('postal') else 'route',
                         offered=10, completed=10, correct=10, failed=0, unsent=0, measured=10, p50_ms=1.0, p95_ms=2.0, p99_ms=3.0, max_ms=4.0,
                         classes={'2xx': 10}, refusals={}) for n in names}
    total = sum(kinds.values())
    stage = dict(status='passed', offered=total, rows=total, completed=total, failed=0, unsent=0, kinds=kinds, endpoints=endpoints, logical_actors=25,
                 setup=[dict(correct=True)] * 40)
    rows = [dict(kind='write', user=u, status_class='2xx', correct=True) for u in T004['users'] for _ in range(30)] + \
           [dict(kind='map', status_class='2xx', correct=True)] * 5
    keepers = {f'smoke-{k}': dict(passes=6, failed_passes=0, shed_then_passed=0, secret_refusals=0, sign_ins=1, max_sign_ins_per_hour=1, users=['h'], refreshes=2, max_refresh_gap_s=60.0, stopped=True)
               for k in range(10)}
    results = []
    for k in range(10):
        offsets = oracle.acl_offsets_ms(T004, k, 60000)
        acl = [dict(probe=oracle.ACL_PROBES[j % 4], user=T004['users'][k], status=401 if j % 4 == 3 else 404, correct=True, scheduled_ms=o)
               for j, o in enumerate(offsets)]
        back = dict(complete=True, lost=0, uncertain=0, unacknowledged_creates=0, rows=[dict(target='area', status=200, correct=True)] * 6)
        results.append(dict(acl=dict(rows=acl), readback=back))
    clean = dict(error_kind=None, cleanup=dict(ok=True, subjects=10, deleted=500, remaining={'owned': 0}))
    data = dict(release='r', containers={'release': '0:t'})
    return [T004, stage, rows, keepers, public, data, copy.deepcopy(data), copy.deepcopy(clean), copy.deepcopy(clean), 60, results]


class EvaluateSmoke(unittest.TestCase):
    """Phase4_Smoke/validation.md, as the controller computes it."""
    def test_a_complete_smoke_passes_and_429s_are_reported_not_failed(self):
        ok, assertions = evaluate(*passing_smoke())
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])
        self.assertNotIn('all_offered_work_correct', assertions, 'a 429 is reported, not failed (validation item 9)')
        run = passing_smoke()
        run[1]['endpoints']['route_short']['classes'] = {'2xx': 7, '429': 3}
        run[2] += [dict(kind='route', status_class='429', refusal_code='ROUTING_BUSY', correct=False)] * 3
        ok, assertions = evaluate(*run)
        self.assertTrue(ok, [k for k, v in assertions.items() if not v])

    def test_each_gate_fails_on_its_own_defect(self):
        def klass(name, cls, n=1):
            return lambda r: r[1]['endpoints'][name]['classes'].update({'2xx': 10 - n, cls: n})
        cases = {
            'source_zero_5xx': klass('map', '5xx'),
            'every_offer_answered': klass('postal_point', 'timeout'),
            'no_dropped_iterations': lambda r: (r[1].update(unsent=1), klass('map', 'unsent')(r)),
            'no_incorrect_2xx': lambda r: r[2].append(dict(kind='map', status_class='2xx', correct=False)),
            'no_unexpected_4xx': klass('area_update', '4xx'),
            'every_429_named': lambda r: r[2].append(dict(kind='route', status_class='429', refusal_code=None)),
            'dynamic_5xx_timeout_fraction_below_0_005': klass('postal_code', 'timeout', 5),
            'schedule_offered_exactly': lambda r: r[1].update(rows=r[1]['rows'] - 1),
            'every_endpoint_answered': lambda r: r[1]['endpoints'].pop('note_create'),
            'acl_sample_correct': lambda r: r[10][4]['acl']['rows'][2].update(correct=False, status=200),
            'acknowledged_writes_read_back': lambda r: r[10][7]['readback'].update(lost=1),
            'mix_offered_as_declared': lambda r: r[1]['kinds'].update(write=299),
            'setup_correct': lambda r: r[1].update(setup=[dict(correct=True)] * 24),
            'per_user_write_rate_within_quota': lambda r: r[10][0]['acl']['rows'].extend([dict(probe='acl_area_put_foreign', user=481, correct=True)] * 11),
            'every_shard_kept_its_session': lambda r: r[3].pop('smoke-9'),
            'cleanup_after_left_zero': lambda r: r[8]['cleanup']['remaining'].update(owned=2),
        }
        for name, change in cases.items():
            run = passing_smoke()
            change(run)
            ok, assertions = evaluate(*run)
            self.assertFalse(ok, name)
            self.assertFalse(assertions[name], name)

    def test_zero_5xx_is_not_met_while_any_offer_lacks_a_status(self):
        # validation item 7: a timeout, a transport error or a dropped iteration could have been a 5xx
        for cls in ('timeout', 'transport', 'unsent'):
            run = passing_smoke()
            run[1]['endpoints']['map']['classes'] = {'2xx': 9, cls: 1}
            self.assertFalse(evaluate(*run)[1]['source_zero_5xx'], cls)

    def test_a_missing_probe_or_an_incomplete_read_back_fails(self):
        for label, change in (('a shard sent one probe fewer', lambda r: r[10][3]['acl']['rows'].pop()),
                              ('a shard wrote no ACL block', lambda r: r[10][5].pop('acl')),
                              ('read-back stopped early', lambda r: r[10][2]['readback'].update(complete=False)),
                              ('a read-back answer failed', lambda r: r[10][1]['readback']['rows'].append(dict(status=503, correct=False)))):
            run = passing_smoke()
            change(run)
            self.assertFalse(evaluate(*run)[0], label)

    def test_the_report_carries_this_folders_validation_hash(self):
        self.assertEqual(T004['validation'], 'execution/maps-priority/p14-t004-oracle/Phase4_Smoke/validation.md')
        self.assertTrue((ROOT/T004['validation']).exists())
        self.assertIsNone(T005['validation'])


class Keeper(unittest.TestCase):
    """The keeper runs the Phase 2 sign-in code against the Go handlers' fake and prints only redacted events."""
    def run_keeper(self, passes=3, interval=15, expires=None):
        folder = tempfile.mkdtemp()
        config = dict(phase2.config(folder + '/state', users=(481,)), connect='proxy', subjects_file=folder + '/subjects.json', interval_seconds=interval,
                      max_seconds=interval * passes)
        Path(folder + '/subjects.json').write_text(json.dumps({'481': phase2.SUBJECTS[481]}))
        Path(folder + '/keeper.json').write_text(json.dumps(config))
        clock = [1_000_000.0]
        fakes = []

        def factory(c):
            fakes.append(phase2.FakeEdge(c))
            if expires:
                fakes[-1].expires = expires
            return fakes[-1]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = keeper.main([folder + '/keeper.json'], edge_factory=factory, clock=lambda: clock[0],
                               sleep=lambda s: clock.__setitem__(0, clock[0] + s))
        return code, out.getvalue(), fakes[0], folder

    def test_sessions_are_kept_for_the_generator_and_nothing_secret_is_printed(self):
        code, text, fake, folder = self.run_keeper()
        self.assertEqual(code, 0)
        rows = [json.loads(line) for line in text.splitlines()]
        sessions = json.loads(Path(folder + '/state/sessions.json').read_text())
        self.assertEqual(list(sessions), ['481'])
        self.assertTrue(sessions['481']['csrf'] and sessions['481']['cookies'])
        secrets = [phase2.vm.phone(481), phase2.OTP, phase2.SUBJECTS[481], sessions['481']['csrf'], *sessions['481']['cookies'].values()]
        for secret in secrets:
            self.assertNotIn(secret, text)
        self.assertNotIn('secret_in_output', text)
        endpoints = [r['endpoint'] for r in rows if r.get('population') == 'session']
        for name in ('session_read', 'otp', 'dev_otp_lookup', 'login'):
            self.assertIn(name, endpoints)
        passes = [r for r in rows if r.get('population') == 'keeper' and 'pass' in r]
        self.assertEqual(len(passes), 3)
        self.assertEqual([u['reused'] for p in passes for u in p['users']], [False, True, True], 'signed in once, then kept')
        self.assertEqual(rows[-1].get('event'), 'stopped')

    def test_the_idle_clock_is_refreshed_within_three_minutes_and_a_sign_in_comes_before_the_absolute_expiry(self):
        """The fake reports the real staging behaviour (D15): expires_at is the earlier of last activity + 300 s and
        sign-in + 900 s; domain requests do not move it. Answers take up to the generator's 5 s timeout plus margin:
        run 20261214T062717Z refreshed 185.3 s apart when /session and /activity each took about 4 s under load."""
        for latency in (0.5, 4.0, 7.0):
            with self.subTest(latency=latency):
                self.refresh_cadence(latency)

    def refresh_cadence(self, latency):
        events, now = [], [0.0]

        class Edge(phase2.FakeEdge):
            def route(self, method, path, cookies, headers, body):
                # The server stamps its idle clock when a request arrives; the keeper sees the answer `latency` later.
                arrived = now[0]
                now[0] += latency
                status, out, raw, set_cookies = super().route(method, path, cookies, headers, body)
                session = self.session_of(cookies)
                if path == '/api/v1/maps-session/login' and status == 200:
                    session = self.sessions[[v for k, v in set_cookies if 'maps-load=' in v][0].split('=', 1)[1].split(';')[0]]
                    session.update(signed=arrived, active=arrived)
                if path == '/api/v1/maps-session/activity' and session and status == 200:
                    session['active'] = arrived
                if path in ('/api/v1/maps-session/activity', '/api/v1/maps-session/login') and status == 200:
                    events.append((path.rsplit('/', 1)[1], now[0]))
                if path == '/api/v1/maps-session/session' and session and 'signed' in session:
                    expires = min(session['active'] + 300, session['signed'] + 900)
                    if now[0] >= expires:
                        del self.sessions[cookies.values['__Host-maps-load']]
                        return super().route(method, path, phase2.vm.Cookies(), headers, body)
                    view = json.loads(raw)
                    stamp = phase2.vm.time.strftime('%Y-%m-%dT%H:%M:%S', phase2.vm.time.gmtime(expires)) + '.000000000Z'
                    raw = json.dumps(dict(view, expires_at=stamp)).encode()
                return status, out, raw, set_cookies
        folder = tempfile.mkdtemp()
        config = dict(phase2.config(folder + '/state', users=(481,)), connect='proxy', subjects_file=folder + '/subjects.json', interval_seconds=15, max_seconds=1830)
        Path(folder + '/subjects.json').write_text(json.dumps({'481': phase2.SUBJECTS[481]}))
        Path(folder + '/keeper.json').write_text(json.dumps(config))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            keeper.main([folder + '/keeper.json'], edge_factory=Edge, clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))
        refresh = [t for _, t in events]
        gaps = [b - a for a, b in zip(refresh, refresh[1:])]
        self.assertTrue(gaps and max(gaps) <= oracle.SESSION_GAP_S, gaps)
        logins = [t for kind, t in events if kind == 'login']
        self.assertEqual(len(logins), 3, 'a 30-minute run signs in three times')
        self.assertTrue(all(b - a < 900 for a, b in zip(logins, logins[1:])), 'each sign-in comes before the absolute expiry')
        facts = oracle.keeper_facts(out.getvalue(), 1830)
        self.assertEqual((facts['sign_ins'], facts['failed_passes']), (3, 0))
        self.assertLessEqual(facts['max_refresh_gap_s'], oracle.SESSION_GAP_S)

    def test_a_refused_session_request_is_logged_with_the_code_of_the_hop_that_refused(self):
        phone = phase2.vm.phone(481)
        proxy = b'{"error":{"code":"PROXY_SESSION_BUSY","message":"The Maps service is busy. Retry later.","request_id":"r"}}'
        for raw, code in ((proxy, 'PROXY_SESSION_BUSY'), (b'{"code":"AUTHORITY_UNAVAILABLE"}', 'AUTHORITY_UNAVAILABLE'),
                          (b'', None), (b'<html>', None), (b'[]', None), (b'{"error":"PROXY_SESSION_BUSY"}', None),
                          (json.dumps(dict(code=phone)).encode(), None), (json.dumps(dict(code='FREE ' + phone)).encode(), None),
                          (json.dumps(dict(code='A' * 41)).encode(), None)):
            with self.subTest(raw=raw):
                rows = []

                class Refusing:
                    def maps(self, *_):
                        return 503, {}, raw
                status, _, got = keeper.Counted(Refusing(), rows.append).maps('GET', '/api/v1/maps-session/session', phase2.vm.Cookies())
                self.assertEqual((status, got), (503, raw), 'the answer itself is passed on unchanged')
                self.assertEqual([(r['endpoint'], r['status'], r['refusal_code']) for r in rows], [('session_read', 503, code)])
                facts = oracle.keeper_facts(json.dumps(dict(population='session', t=1.0, **rows[0])), 10)
                self.assertEqual(facts['endpoints']['session_read']['refusals'], {code or 'unnamed': 1})

    def test_an_answered_or_unreachable_session_request_carries_no_refusal_code(self):
        rows = []

        class Answering:
            def maps(self, *_):
                return 200, {}, b'{"code":"NOT_A_REFUSAL"}'

        class Unreachable:
            def maps(self, *_):
                raise phase2.vm.Failure('maps_unreachable')
        keeper.Counted(Answering(), rows.append).maps('GET', '/api/v1/maps-session/session', None)
        with self.assertRaises(phase2.vm.Failure):
            keeper.Counted(Unreachable(), rows.append).maps('GET', '/api/v1/maps-session/session', None)
        self.assertEqual([(r['status'], 'refusal_code' in r) for r in rows], [(200, False), (None, False)])

    def test_a_registry_that_does_not_match_the_users_stops_the_keeper(self):
        folder = tempfile.mkdtemp()
        config = dict(phase2.config(folder + '/state', users=(481,)), connect='proxy', subjects_file=folder + '/subjects.json', interval_seconds=15, max_seconds=30)
        Path(folder + '/subjects.json').write_text(json.dumps({'482': phase2.SUBJECTS[482]}))
        Path(folder + '/keeper.json').write_text(json.dumps(config))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(keeper.main([folder + '/keeper.json'], edge_factory=phase2.FakeEdge), 1)

    def test_the_edge_reaches_caddy_at_the_configured_address(self):
        seen = []
        original = keeper.vm.socket.create_connection
        keeper.vm.socket.create_connection = lambda address, timeout=None: seen.append(address) or (_ for _ in ()).throw(OSError())
        try:
            edge = keeper.vm.Edge.__new__(keeper.vm.Edge)
            edge.host, edge.connect, edge.context = 'maps.labouffe.in', 'proxy', type('C', (), dict(wrap_socket=lambda self, s, **k: s))()
            with self.assertRaises(OSError):  # the stub refuses the connection after recording its address
                edge.maps('GET', '/api/v1/maps-session/session', keeper.vm.Cookies())
        finally:
            keeper.vm.socket.create_connection = original
        self.assertEqual(seen, [('proxy', 443)])


class Evidence(unittest.TestCase):
    def test_scrub_masks_addresses_and_refuses_a_phone(self):
        text = b'{"peer":"10.0.3.7","v6":"fd00:1::7","when":"2026-12-14T04:12:18Z","p95":12.5,"version":"24.16.0"}'
        out = oracle.scrub(text)
        self.assertNotIn(b'10.0.3.7', out)
        self.assertNotIn(b'fd00:1::7', out)
        self.assertEqual(out.count(b'ip-masked'), 2)
        for kept in (b'2026-12-14T04:12:18Z', b'12.5', b'24.16.0'):
            self.assertIn(kept, out)
        phone = oracle.load_users.phones()[0].encode()
        for leaked in (b'{"n":"' + phone + b'"}', b'tel:+91' + phone, b'91' + phone + b'\n', b'phone=' + phone + b'&x'):
            with self.assertRaises(RuntimeError, msg=leaked):
                oracle.scrub(leaked)
        # A phone-shaped run inside another number is not a phone (run 20261215T012935Z refused its rows for one).
        for number in (b'"elapsed_ms":3993.4' + phone + b'25', b'"elapsed_ms":7' + phone + b'.5', b'"t":17' + phone + b'3'):
            self.assertEqual(oracle.scrub(number), number)

    def test_a_session_check_counts_as_shed_only_when_refused_by_name_and_then_passed(self):
        def facts(*kinds):
            return oracle.keeper_facts('\n'.join(json.dumps({'population': 'keeper', 'pass': i, 'error_kind': k, 't': float(i)}) for i, k in enumerate(kinds)), 10.0)
        for kinds, failed, shed in (((None, 'session_status_503', None), 1, 1), ((None, 'session_status_503'), 1, 0),
                                    (('session_status_503', 'session_status_503', None), 2, 1), (('session_status_401', None), 1, 0)):
            self.assertEqual((facts(*kinds)['failed_passes'], facts(*kinds)['shed_then_passed']), (failed, shed), kinds)

    def test_keeper_facts_measure_the_gap_to_the_end_of_the_window(self):
        lines = [dict(population='session', endpoint='login', status=200, t=0.0), dict(population='session', endpoint='activity', status=200, t=170.0),
                 dict(population='session', endpoint='activity', status=403, t=200.0),
                 dict(population='keeper', t=0.0, users=[dict(subject_hash='h', reused=False)], error_kind=None, **{'pass': 0}),
                 dict(population='keeper', event='stopped', t=400.0)]
        text = '\n'.join(json.dumps(x) for x in lines)
        facts = oracle.keeper_facts(text, 300.0)
        self.assertEqual((facts['refreshes'], facts['max_refresh_gap_s'], facts['sign_ins'], facts['stopped']), (2, 170.0, 1, True))
        self.assertEqual(oracle.keeper_facts(text, 400.0)['max_refresh_gap_s'], 230.0, 'a failed refresh does not count')


class RecordedAnswers(unittest.TestCase):
    def test_the_fixture_holds_only_good_answers_and_an_error_answer_is_refused(self):
        public = json.loads(oracle.FIXTURE.read_text())['public']
        self.assertEqual(oracle.refused_answers(public), {})
        public['search_places'] = dict(public['search_places'], status=504, body=dict(code='UPSTREAM_TIMEOUT'))
        self.assertEqual(oracle.refused_answers(public), {'search_places': 504})


if __name__ == '__main__':
    unittest.main()
