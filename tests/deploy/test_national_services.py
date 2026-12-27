"""Phase 12, national services shipment: admission, pins, PIN adjacency, VM state parsing and the release configuration
(scripts/deploy/national_services.py). Tiny owned fixtures; the real 5.5 GB shipment is checked by its own receipts."""
import copy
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
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_services  # noqa: E402
import stack  # noqa: E402

OSM = 'ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06'
POSTAL = 'fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947'

OVERTURE = 'f943576886599c4ec37a5c73e16aaf0a852a029f407b3b8881538980680c0bd1'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def square(code, x0, y0, x1, y1):
    return dict(type='Feature', properties=dict(Pincode=code),
                geometry=dict(type='Polygon', coordinates=[[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]))


class Fixture:
    """Every input national-services.json names, as tiny files. The postal source's real hash is admitted, so the fixture
    admits its own bytes by patching POSTAL_ADMITTED_SOURCES to the fixture's hash."""

    def __init__(self, folder):
        f = Path(folder)
        graph = f/'graph'
        (graph/'tiles/0/000').mkdir(parents=True)
        tile = b'graph tile'
        (graph/'tiles/0/000/001.gph').write_bytes(tile)
        recipe = b'{"recipe": 1}'
        (graph/'valhalla.json').write_bytes(recipe)
        rows = [dict(path='tiles/0/000/001.gph', bytes=len(tile), sha256=sha(tile))]
        build = json.dumps(dict(status='native_graph_built_pending_route_qa', source_sha256=OSM, recipe_sha256=sha(recipe),
                                graph_manifest_sha256=sha(json.dumps(rows).encode()), files=rows)).encode()
        (graph/'build.json').write_bytes(build)
        for name in ('serving.json', 'access.bin', 'qa.json', 'corpus.json'):
            (f/name).write_bytes(name.encode())
        source = json.dumps(dict(type='FeatureCollection', features=[
            square('560001', 77, 12, 77.1, 12.1), square('560002', 77.1, 12, 77.2, 12.1), square('560003', 77.2, 12.1, 77.3, 12.2),
            square('560004', 78, 12, 78.1, 12.1)])).encode()
        (f/'boundaries.geojson').write_bytes(source)
        index = json.dumps(dict(version=1, source_sha256=sha(source))).encode()
        (f/'index.json').write_bytes(index)
        self.search_manifest = f/'search-manifest.json'
        self.search_manifest.write_text(json.dumps(dict(version=1, source_sha256=OSM, recipe_sha256='d'*64)))
        self.postal_sha = sha(source)
        self.config = dict(
            osm_source_sha256=OSM, osm_notice='© OpenStreetMap contributors, ODbL 1.0',
            routing=dict(graph_directory=str(graph), build_sha256=sha(build), graph_manifest_sha256=sha(json.dumps(rows).encode()),
                         serving_file=str(f/'serving.json'), serving_sha256=sha(b'serving.json'), access_file=str(f/'access.bin'),
                         access_sha256=sha(b'access.bin'), qa_file=str(f/'qa.json'), qa_sha256=sha(b'qa.json'),
                         corpus_file=str(f/'corpus.json'), corpus_sha256=sha(b'corpus.json')),
            postal=dict(source_file=str(f/'boundaries.geojson'), source_sha256=sha(source), index_file=str(f/'index.json'),
                        index_sha256=sha(index), notice='PIN boundaries, CC0 1.0'))
        (f/'suggest').mkdir()
        (f/'suggest/suggest.idx').write_bytes(b'index')
        manifest = json.dumps(dict(source_sha256=OSM, overture_sha256=OVERTURE, index_sha256=sha(b'index'))).encode()
        (f/'suggest/manifest.json').write_bytes(manifest)
        self.config['suggest'] = dict(directory=str(f/'suggest'), manifest_sha256=sha(manifest), overture_sha256=OVERTURE, notice='Places: Overture Maps Foundation')
        self.path = f/'national-services.json'
        self.write()
        self.out = f/'out'

    def write(self, config=None):
        self.path.write_text(json.dumps(config or self.config))

    def prepare(self):
        with mock.patch.object(national_services.stack_build, 'POSTAL_ADMITTED_SOURCES', frozenset({self.postal_sha})):
            return national_services.prepare(self.path, self.out)


class Prepare(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.fixture = Fixture(self.folder.name)

    def test_shipment_lists_every_pinned_file_at_its_vm_path(self):
        record = self.fixture.prepare()
        shipment = json.loads((self.fixture.out/'shipment.json').read_text())
        data = national_services.DATA
        self.assertEqual(sorted(shipment['files']), sorted([
            f'{data}/routing/graph/build.json', f'{data}/routing/graph/valhalla.json', f'{data}/routing/graph/tiles/0/000/001.gph',
            f'{data}/routing/valhalla-serving.json', f'{data}/routing/access-index.bin', f'{data}/routing/route-qa.json',
            f'{data}/routing/corpus.json', f'{data}/postal/boundaries.geojson', f'{data}/postal/index.json',
            f'{data}/postal/adjacency.json', f'{data}/suggest/manifest.json', f'{data}/suggest/suggest.idx']))
        for vm, digest in shipment['files'].items():
            self.assertEqual(sha(Path(shipment['sources'][vm]).read_bytes()), digest, vm)
        self.assertEqual((record['files'], record['pins_with_edges']), (12, 2))

    def test_adjacency_is_exact_shared_segments_then_vertex_contacts(self):
        self.fixture.prepare()
        table = json.loads((self.fixture.out/'adjacency.json').read_text())
        self.assertEqual((table['version'], table['algorithm'], table['source_sha256']), (1, 'exact-shared-segment-v1', self.fixture.postal_sha))
        contacts = table['contacts']
        self.assertEqual(sorted(contacts), ['560001', '560002', '560003'])  # 560004 touches nothing
        self.assertEqual([(r['postal_code'], r['relation']) for r in contacts['560002']], [('560001', 'EDGE_NEIGHBOUR'), ('560003', 'POINT_CONTACT')])
        border = contacts['560001'][0]['shared_border_m']
        self.assertAlmostEqual(border, 0.1*3.141592653589793/180*6371008.8, delta=0.01)  # one 0.1 degree meridian segment
        self.assertEqual(contacts['560003'], [dict(postal_code='560002', relation='POINT_CONTACT', shared_border_m=0)])

    def test_a_source_that_is_not_admitted_is_refused_before_any_output(self):
        with self.assertRaisesRegex(national_services.Refused, 'postal source is not admitted'):
            national_services.prepare(self.fixture.path, self.fixture.out)  # the fixture's own hash is not in the real set
        config = copy.deepcopy(self.fixture.config)
        config['osm_source_sha256'] = 'b'*64
        self.fixture.write(config)
        with self.assertRaisesRegex(national_services.Refused, 'OSM source is not admitted'):
            self.fixture.prepare()
        config = copy.deepcopy(self.fixture.config)
        config['suggest']['overture_sha256'] = 'b'*64
        self.fixture.write(config)
        with self.assertRaisesRegex(national_services.Refused, 'Overture source is not admitted'):
            self.fixture.prepare()
        self.assertFalse((self.fixture.out/'shipment.json').exists())

    def test_a_file_that_differs_from_its_pin_is_refused(self):
        Path(self.fixture.config['routing']['access_file']).write_bytes(b'changed')
        with self.assertRaisesRegex(national_services.Refused, 'does not match its pin'):
            self.fixture.prepare()
        self.assertFalse((self.fixture.out/'shipment.json').exists())

    def test_inputs_from_another_source_are_refused(self):
        graph = Path(self.fixture.config['routing']['graph_directory'])
        build = json.loads((graph/'build.json').read_text())
        build['source_sha256'] = 'c'*64
        (graph/'build.json').write_text(json.dumps(build))
        config = copy.deepcopy(self.fixture.config)
        config['routing']['build_sha256'] = sha((graph/'build.json').read_bytes())
        self.fixture.write(config)
        with self.assertRaisesRegex(national_services.Refused, 'routing build names another source'):
            self.fixture.prepare()

    def test_a_type_ahead_index_of_another_source_is_refused(self):
        folder = Path(self.fixture.config['suggest']['directory'])
        manifest = json.dumps(dict(json.loads((folder/'manifest.json').read_text()), overture_sha256='c'*64)).encode()
        (folder/'manifest.json').write_bytes(manifest)
        config = copy.deepcopy(self.fixture.config)
        config['suggest']['manifest_sha256'] = sha(manifest)
        self.fixture.write(config)
        with self.assertRaisesRegex(national_services.Refused, 'type-ahead index was built from another source'):
            self.fixture.prepare()

    def test_unchanged_files_are_not_hashed_again_and_a_rewritten_one_is(self):
        self.fixture.prepare()
        cache = json.loads((self.fixture.out/'hash-cache.json').read_text())
        access = self.fixture.config['routing']['access_file']
        cache[access][2] = 'f'*64  # a cached hash is trusted while size and mtime are unchanged
        (self.fixture.out/'hash-cache.json').write_text(json.dumps(cache))
        with self.assertRaisesRegex(national_services.Refused, 'does not match its pin'):
            self.fixture.prepare()
        stat = os.stat(access)
        os.utime(access, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1))
        self.fixture.prepare()


class Push(unittest.TestCase):
    SHIPMENT = dict(files={'/opt/maps/data/national/a': 'a'*64, '/opt/maps/data/national/b': 'b'*64})

    def test_vm_state_names_missing_differing_and_unlisted_files(self):
        reply = ('/opt/maps/data/national/a: FAILED\n/opt/maps/data/national/b: FAILED open or read\n'
                 '--extra--\n/opt/maps/data/national/a\n/opt/maps/data/national/old.gph\n')
        with mock.patch('remote.ssh_argv', return_value=['ssh']), mock.patch('subprocess.run', return_value=mock.Mock(returncode=0)) as sent, \
                mock.patch('remote.run', return_value=reply) as run:
            bad, extra = national_services.remote_state({}, self.SHIPMENT)
        self.assertEqual(bad, ['/opt/maps/data/national/a', '/opt/maps/data/national/b'])
        self.assertEqual(extra, ['/opt/maps/data/national/old.gph'])
        # The manifest is data on a plain ssh cat, never the script remote.run executes.
        self.assertEqual(sent.call_args.kwargs['input'], f"{'a'*64}  /opt/maps/data/national/a\n{'b'*64}  /opt/maps/data/national/b\n".encode())
        self.assertNotIn('input', run.call_args.kwargs)

    def test_deletion_lists_are_encoded_and_bounded_to_the_data_directory(self):
        with mock.patch('remote.run') as run:
            national_services.remove({}, ['/opt/maps/data/national/x; reboot', '/opt/maps/data/national/y'], 'test')
        script = run.call_args.args[1]
        self.assertNotIn('reboot', script)
        self.assertNotIn('input', run.call_args.kwargs)
        for outside in (['/opt/maps/runtime/compose.env'], ['/opt/maps/data/national/../basemap/basemap.mbtiles']):
            with self.assertRaises(national_services.Refused), mock.patch('remote.run') as run:
                national_services.remove({}, outside, 'test')
            run.assert_not_called()

    def test_a_verified_vm_sends_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'shipment.json').write_text(json.dumps(dict(self.SHIPMENT, sources={})))
            with mock.patch('remote.load_target', return_value={}), mock.patch('remote.run', return_value='--extra--\n'), \
                    mock.patch('remote.ssh_argv', return_value=['ssh']), mock.patch('subprocess.run', return_value=mock.Mock(returncode=0)), \
                    mock.patch('subprocess.Popen') as popen:
                record = national_services.push(folder)
        popen.assert_not_called()
        self.assertEqual((record['sent_bytes'], record['removed_unlisted']), (0, 0))

    def push_over(self, replies):
        """Push the two files to a server whose checks answer with these replies in turn; return what happened, in order."""
        events, answers = [], iter(replies)

        def run(target, script, operation, stage, **kwargs):
            events.append((stage, script))
            return next(answers) if stage in ('verify', 'verify_sent') else str(1 << 40) if stage == 'space' else ''
        with tempfile.TemporaryDirectory() as folder:
            sources = {}
            for vm in self.SHIPMENT['files']:
                sources[vm] = str(Path(folder)/Path(vm).name)
                Path(sources[vm]).write_text('x')
            (Path(folder)/'shipment.json').write_text(json.dumps(dict(self.SHIPMENT, sources=sources)))
            process = mock.MagicMock()
            process.__enter__.return_value.wait.return_value = 0
            with mock.patch('remote.load_target', return_value={}), mock.patch('remote.run', side_effect=run), \
                    mock.patch('remote.ssh_argv', return_value=['ssh']), mock.patch.object(national_services.tarfile, 'open'), \
                    mock.patch('subprocess.Popen', side_effect=lambda *a, **k: events.append(('tar', '')) or process), \
                    mock.patch.object(national_services, 'send', side_effect=lambda t, path, data: events.append((path, data.decode()))):
                try:
                    national_services.push(folder)
                except national_services.Refused:
                    events.append(('refused', ''))
        return events

    def test_only_what_was_sent_is_verified_again_and_the_list_is_written_last(self):
        # The running release service refuses its graph from the moment a pinned file is replaced until it is restarted, so
        # hashing the other 5 GB once more would only make that longer.
        a, b = self.SHIPMENT['files']
        events = self.push_over([f'{a}: FAILED\n--extra--\n{a}\n{b}\n', f'{a}: OK\n'])
        names = [name for name, _ in events]
        again = dict(events)['verify_sent']
        self.assertIn(a, again)
        self.assertNotIn(b, again)
        self.assertLess(names.index('tar'), names.index('verify_sent'))
        self.assertEqual(names[-1], national_services.MANIFEST)
        self.assertEqual(events[-1][1], national_services.manifest_text(self.SHIPMENT))

    def test_a_list_on_the_server_means_that_its_files_were_verified(self):
        # A deploy sends nothing when the list is the wanted one, so a push that fails must not leave it there.
        a, b = self.SHIPMENT['files']
        for said in (f'{a}: FAILED\n', ''):  # a check that could not run says nothing
            events = self.push_over([f'{a}: FAILED\n--extra--\n{a}\n{b}\n', said])
            self.assertEqual(events[-1][0], 'refused')
            self.assertNotIn(national_services.MANIFEST, [name for name, _ in events])

    def test_a_rollback_brings_back_the_files_of_the_earlier_image(self):
        # A release image accepts only the serving file and the type-ahead index of its own version: the earlier one with a
        # newer file, or the reverse, does not start, and directions and search stay away.
        def text(sha, build='g', index='old'):
            return json.dumps(dict(routing=dict(serving_file='runtime/valhalla-serving.json', serving_sha256=sha, build_sha256=build),
                                   suggest=dict(directory=f'index/{index}', manifest_sha256=hashlib.sha256(index.encode()).hexdigest()), other='kept'))
        old, new = (hashlib.sha256(name).hexdigest() for name in (b'old', b'new'))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'runtime').mkdir()
            (root/'index/old').mkdir(parents=True)
            (root/'index/old/manifest.json').write_text('old')
            serving, config = root/'runtime/valhalla-serving.json', root/'config.json'
            with mock.patch.multiple(national_services, ROOT=root, CONFIG=config), \
                    mock.patch.object(national_services, 'prepare') as prepare:
                def start():
                    prepare.reset_mock()
                    serving.write_text('new')
                    config.write_text(text(new))
                start()
                national_services.restore_serving(text(new))  # the same file: nothing to do
                prepare.assert_not_called()
                for wanted in (text(old), text(old, 'another graph')):  # no kept copy; a copy, but for another graph
                    with self.assertRaises(national_services.Refused):
                        national_services.restore_serving(wanted)
                    self.assertEqual((serving.read_text(), json.loads(config.read_text())), ('new', json.loads(text(new))))
                    prepare.assert_not_called()
                    national_services.valhalla_serving.kept(old, serving).write_text('old')
                national_services.restore_serving(text(old))
                self.assertEqual((serving.read_text(), json.loads(config.read_text())), ('old', json.loads(text(old))))
                self.assertEqual(national_services.valhalla_serving.kept(new, serving).read_text(), 'new')
                prepare.assert_called_once()
                start()
                national_services.valhalla_serving.kept(old, serving).write_text('damaged')
                with self.assertRaises(national_services.Refused):
                    national_services.restore_serving(text(old))
                # Only the index differs.
                config.write_text(text(new, index='newer'))
                prepare.reset_mock()
                with self.assertRaisesRegex(national_services.Refused, 'type-ahead index'):
                    national_services.restore_serving(text(new, index='gone'))
                self.assertEqual(json.loads(config.read_text()), json.loads(text(new, index='newer')))
                prepare.assert_not_called()
                national_services.restore_serving(text(new))
                self.assertEqual(json.loads(config.read_text()), json.loads(text(new)))
                prepare.assert_called_once()

    def test_the_check_of_what_was_sent_runs_for_real(self):
        a, b = self.SHIPMENT['files']
        script = dict(self.push_over([f'{a}: FAILED\n--extra--\n{a}\n{b}\n', f'{a}: OK\n']))['verify_sent']
        with tempfile.TemporaryDirectory() as folder:
            good = Path(folder)/'good'
            good.write_text('x')
            script = script.replace(a, str(good))
            for sha, said in ((hashlib.sha256(b'x').hexdigest(), f'{good}: OK\n'), ('0'*64, f'{good}: FAILED\n')):
                done = subprocess.run(['bash', '-s'], input='set -euo pipefail\n' + script.replace('a'*64, sha), capture_output=True, text=True)
                self.assertEqual((done.returncode, done.stdout), (0, said))

    def test_a_deploy_pushes_only_when_the_servers_list_differs(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'shipment.json').write_text(json.dumps(self.SHIPMENT))
            wanted = national_services.manifest_text(self.SHIPMENT)
            for listed, pushed in ((wanted, False), ('', True), (wanted.replace('a'*64, 'c'*64), True)):
                with mock.patch('remote.run', return_value=listed), \
                        mock.patch.object(national_services, 'push', return_value=dict(sent_bytes=9)) as push:
                    national_services.deliver({}, folder)
                self.assertIs(push.called, pushed)


class ReleaseConfig(unittest.TestCase):
    def test_production_configuration_names_only_shipped_files(self):
        with tempfile.TemporaryDirectory() as folder:
            fixture = Fixture(folder)
            fixture.prepare()
            shipment = json.loads((fixture.out/'shipment.json').read_text())
            config = national_services.release_config(shipment, fixture.config, 'd'*64, search_manifest=fixture.search_manifest)
            sealed = sha(fixture.search_manifest.read_bytes())
        self.assertEqual((config['version'], config['mode'], config['listen']), (1, 'production', '0.0.0.0:8794'))
        national = config['national']
        self.assertEqual(national['routing']['engine_url'], 'http://valhalla:8002')
        paths = [national['routing'][k] for k in ('directory', 'serving_file', 'access_file', 'corpus_file', 'qa_file')]
        paths += [national['postal']['geometry']['source'], national['postal']['geometry']['index'], national['postal']['adjacency']]
        for path in paths:
            self.assertTrue(path.startswith(national_services.DATA + '/'), path)
        self.assertEqual(national['postal']['adjacency_sha256'], shipment['files'][national['postal']['adjacency']])
        self.assertEqual(national['suggest'], dict(directory=national_services.DATA + '/suggest', manifest_sha256=shipment['files'][national_services.DATA + '/suggest/manifest.json']))
        self.assertEqual(national['overture_notice'], fixture.config['suggest']['notice'])
        self.assertEqual(national['basemap_release'], 'd'*64)
        assets = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['assets']
        self.assertEqual(national['assets_url'], 'http://assets:'+assets['environment']['MAPS_LISTEN_ADDR'].rsplit(':', 1)[1])
        self.assertEqual(national['search'], dict(engine_url='http://nominatim:8080', manifest='/opt/maps/data/search/manifest.json',
                                                  manifest_sha256=sealed))



class ValhallaEngine(unittest.TestCase):
    """The release service runs CountryEngineSlots engine operations at once; Valhalla needs a worker thread and a
    CPU for each, and memory for each thread's own tile cache (scripts/national/valhalla_serving.py)."""

    def test_engine_threads_cpus_and_memory_match_the_release_service(self):
        import re
        go = (ROOT/'internal/routinggraph/regional.go').read_text()
        slots = re.search(r'^const CountryEngineSlots = (\d+)$', go, re.M)
        self.assertIsNotNone(slots)
        slots = int(slots.group(1))
        valhalla = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['valhalla']
        self.assertEqual(valhalla['entrypoint'], ['valhalla_service'])
        self.assertEqual(valhalla['command'], ['/runtime/valhalla.json', str(slots)])
        self.assertGreaterEqual(valhalla['cpus'], slots)
        memory = re.fullmatch(r'(\d+)m', valhalla['mem_limit'])
        self.assertIsNotNone(memory)
        # Every graph reader fills its own cache (never synchronized: that crashed 3.9.3), and each thread holds a reader in
        # its loki and its thor stage, so slots x readers x cache must fit with room for the searches' working memory and
        # the process: at least 2 GiB spare. 1 GiB was too little: after the eight-hour soak of 24 December 2026 the engine
        # reached its 2 GiB limit with 4 x 256 MiB caches (execution/maps-priority/p14-t007-oracle/VALHALLA-MEMORY.md).
        country = (ROOT/'internal/countryrouting/country.go').read_text()
        cache = re.search(r'^const ServingCacheBytes = 1 << (\d+)$', country, re.M)
        readers = re.search(r'^const ReadersPerEngineThread = (\d+)$', country, re.M)
        self.assertIsNotNone(cache)
        self.assertIsNotNone(readers)
        self.assertGreaterEqual(int(readers.group(1)), 2, 'valhalla_service gives every worker thread a loki and a thor graph reader')
        self.assertGreaterEqual(int(memory.group(1)) << 20, slots * int(readers.group(1)) * (1 << int(cache.group(1))) + (2 << 30))

    def test_one_replica_is_derived_from_the_slots_and_the_threads_and_is_what_compose_runs(self):
        """The release service is the engine's only client and sends it at most CountryEngineSlots operations at once; one
        replica has that many worker threads, so a second only splits the same requests and adds cold tile caches."""
        self.assertEqual(national_services.engine_replicas(), 1)
        self.assertEqual(national_services.engine_replicas_declared(), national_services.engine_replicas())
        with tempfile.TemporaryDirectory() as folder:
            def derive(slots, threads):
                regional, compose = Path(folder)/'regional.go', Path(folder)/'compose.json'
                regional.write_text(f'package routinggraph\n\nconst CountryEngineSlots = {slots}\n')
                compose.write_text(json.dumps(dict(services=dict(valhalla=dict(command=['/runtime/valhalla.json', threads])))))
                return national_services.engine_replicas(regional, compose)
            self.assertEqual((derive(2, '2'), derive(4, '2'), derive(3, '2'), derive(1, '4')), (1, 2, 2, 1))
            for slots, threads in ((2, '0'), (2, 'x'), ('', '2')):
                with self.assertRaises(ValueError):
                    derive(slots, threads)
        # Nothing on the VM changes the count: no replica policy is shipped or installed.
        with tempfile.TemporaryDirectory() as runtime, mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                mock.patch.object(stack, 'release_config', return_value='{}'):
            files = stack.managed(stack.load_config(), None, {})
        self.assertFalse([path for path in files if 'autoscale' in path or 'scaling-policy' in path])
        self.assertTrue(stack.configure_checks.__code__.co_names.count('engine_replicas_declared'))

    def test_freed_search_memory_is_reused_not_returned_to_the_kernel(self):
        """Each search frees its per-tile edge status and label arrays. glibc returning that memory to the kernel made
        every route fault in ~25 MiB of fresh pages (6,367 faults, 91 ms CPU against 64 ms; P13-T011 O3), a state that
        depended on heap history. Fixed thresholds keep it in the process."""
        valhalla = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['valhalla']
        tunables = dict(item.split('=', 1) for item in valhalla['environment']['GLIBC_TUNABLES'].split(':'))
        self.assertEqual(tunables, {'glibc.malloc.trim_threshold': str(128 << 20), 'glibc.malloc.mmap_threshold': str(32 << 20)})


if __name__ == '__main__':
    unittest.main()
