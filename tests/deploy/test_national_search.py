"""Phase 12 H12a, national Nominatim build driver (scripts/deploy/national_search.py): admission, the build container's
limits and isolation, the recipe identity, data transport over plain ssh (CP-094) and the sealed manifest. The real
build is checked by its own receipts in evidence/deploy/oracle-staging/national-search/."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_search  # noqa: E402
import national_services  # noqa: E402

CONFIG = json.loads((ROOT/'config/deploy/national-search.json').read_text())
DONE = '{"placex_rows" : 12, "pending_rows" : 0, "search_name_rows" : 9, "database_bytes" : 4096}\n'


class Driver(unittest.TestCase):
    def test_only_the_admitted_source_is_built(self):
        self.assertEqual(national_search.load_config()['source_sha256'], CONFIG['source_sha256'])
        other = copy.deepcopy(CONFIG)
        other['source_sha256'] = 'b' * 64
        path = ROOT/'.tools/test-national-search.json'
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(other))
        try:
            with self.assertRaisesRegex(national_search.Refused, 'not admitted'):
                national_search.load_config(path)
        finally:
            path.unlink()

    def test_build_container_is_isolated_and_limited(self):
        script = national_search.start_script(CONFIG, 'a' * 16)
        b = CONFIG['build']
        for part in ('--network none', f"--cpus {b['cpus']} --cpu-shares 128", f"--memory {b['memory_bytes']}", f"--memory-swap {b['memory_bytes']}",
                     f"--label {national_search.LABEL}=", f"{national_search.SOURCE}:/input/source.osm.pbf:ro", CONFIG['engine_image']):
            self.assertIn(part, script)
        # It refuses to start below the reserve plus the watchdog margin, and never replaces a running or foreign container.
        self.assertIn(f"-gt {b['reserve_bytes'] + (2 << 30)}", script)
        self.assertIn('already_running', script)
        self.assertIn('not_owned', script)
        self.assertNotIn('maps-staging', script)

    def test_recipe_covers_the_job_limits_and_image_not_the_description(self):
        base = national_search.recipe_sha256(CONFIG)
        described = dict(CONFIG, description='another description')
        self.assertEqual(national_search.recipe_sha256(described), base)
        for change in (lambda c: c['build'].update(threads=3), lambda c: c.update(engine_image='x'), lambda c: c.update(source_sha256='c' * 64)):
            changed = copy.deepcopy(CONFIG)
            change(changed)
            self.assertNotEqual(national_search.recipe_sha256(changed), base)

    def test_data_goes_over_plain_ssh_never_as_the_remote_script(self):
        # remote.run sends `input` instead of the script (CP-094); the job script must travel over `ssh ... cat`.
        with mock.patch('subprocess.run', return_value=mock.Mock(returncode=0)) as run, mock.patch('remote.run') as remote_run:
            national_search.send_bytes(dict(ssh_key_path='/k', user='u', host='h'), national_search.JOB_VM, b'#!/bin/bash\n')
        remote_run.assert_not_called()
        argv, kwargs = run.call_args[0][0], run.call_args[1]
        self.assertIn(f'cat > {national_search.JOB_VM}.tmp', argv[-1])
        self.assertEqual(kwargs['input'], b'#!/bin/bash\n')

    def test_seal_refuses_an_incomplete_build(self):
        manifest = json.loads(national_search.manifest_bytes(CONFIG, DONE))
        self.assertEqual(manifest, dict(version=1, source_sha256=CONFIG['source_sha256'], recipe_sha256=national_search.recipe_sha256(CONFIG),
                                        engine_version='5.3.2', placex_rows=12, search_name_rows=9, database_bytes=4096))
        for done in (DONE.replace('"pending_rows" : 0', '"pending_rows" : 3'), DONE.replace('"search_name_rows" : 9', '"search_name_rows" : 0')):
            with self.assertRaisesRegex(national_search.Refused, 'not complete'):
                national_search.manifest_bytes(CONFIG, done)

    def test_release_pins_the_sealed_manifest_of_the_same_source(self):
        path = ROOT/'.tools/test-search-manifest.json'
        path.parent.mkdir(exist_ok=True)
        data = national_search.manifest_bytes(CONFIG, DONE)
        path.write_bytes(data)
        try:
            config = dict(osm_source_sha256=CONFIG['source_sha256'])
            search = national_services.search_config(config, path)
            self.assertEqual(search, dict(engine_url='http://nominatim:8080', manifest=national_search.MANIFEST_VM,
                                          manifest_sha256=national_search.hashlib.sha256(data).hexdigest()))
            with self.assertRaisesRegex(national_services.Refused, 'another OSM source'):
                national_services.search_config(dict(osm_source_sha256='c' * 64), path)
        finally:
            path.unlink()
        with self.assertRaisesRegex(national_services.Refused, 'not sealed'):
            national_services.search_config(config, path)


class PlaceCases(unittest.TestCase):
    def test_the_retained_corpus_holds_these_cases_each_point_well_inside_its_box(self):
        corpus = json.loads(national_search.CORPUS.read_text())
        self.assertEqual(corpus['places'], national_search.place_cases())
        for case in corpus['places']:
            west, south, east, north = case['bbox']
            self.assertTrue(west + .009 < case['lon'] < east - .009 and south + .009 < case['lat'] < north - .009, case)
            self.assertLess(max(east - west, north - south), .25, case)


if __name__ == '__main__':
    unittest.main()
