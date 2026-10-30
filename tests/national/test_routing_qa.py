"""Distinct read-only output admission guards; no graph building or server mocks."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('routing_qa', ROOT / 'scripts/national/verify_routing.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


def raw(value):
    return json.dumps(value, separators=(',', ':')).encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


class RoutingQA(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.build = self.root / 'graph'
        (self.build / 'tiles/2/000/001').mkdir(parents=True)
        self.recipe = b'{"only":"identity fixture, no native graph claim"}'
        (self.build / 'valhalla.json').write_bytes(self.recipe)
        graph = b'authored immutable graph identity fixture'
        (self.build / 'tiles/2/000/001/002.gph').write_bytes(graph)
        self.policy = self.root / 'policy.json'
        self.policy.write_bytes(raw({'version': 'local-country-routing-v1', 'engine_image': qa.IMAGE,
                                    'local_development_only': True, 'max_files': 5, 'disk_bytes': 1048576,
                                    'source_sha256': 'a' * 64, 'recipe_sha256': digest(self.recipe)}))
        files = [{'path': 'tiles/2/000/001/002.gph', 'bytes': len(graph), 'sha256': digest(graph)}]
        self.receipt = {'status': 'native_graph_built_pending_route_qa', 'run_id': 'owned',
                        'activated': False, 'production_admitted': False,
                        'source_sha256': 'a' * 64, 'recipe_sha256': digest(self.recipe),
                        'policy_sha256': qa.sha(self.policy), 'files': files,
                        'graph_bytes': len(graph), 'graph_manifest_sha256': digest(raw(files))}
        self.save()
        (self.build / 'native-exit.json').write_bytes(raw({'run_id': 'owned', 'exit_code': 0,
                                                       'oom_killed': False, 'running_before_cleanup': False}))

    def save(self):
        (self.build / 'build.json').write_bytes(raw(self.receipt))

    def verify(self):
        return qa.verify_graph(self.build, qa.sha(self.build / 'build.json'), self.policy, qa.sha(self.policy))

    def samples(self):
        return {'schema_version': 1, 'scope': 'public_source_samples', 'source_sha256': 'a' * 64,
                'cases': [{'id': profile, 'profile': profile,
                           'locations': [{'lon': 77.6002, 'lat': 12.9701}, {'lon': 77.6018, 'lat': 12.9709}],
                           'min_metres': 190, 'max_metres': 201, 'expected_way_ids': ['9001']}
                          for profile in sorted(qa.PROFILES)]}

    def test_complete_graph_is_readonly_and_pins_are_required(self):
        before = {str(p.relative_to(self.build)): qa.sha(p) for p in self.build.rglob('*') if p.is_file()}
        self.assertEqual(self.verify()['graph_bytes'], 41)
        self.assertEqual(before, {str(p.relative_to(self.build)): qa.sha(p) for p in self.build.rglob('*') if p.is_file()})
        for build_sha, policy_sha in [('b' * 64, qa.sha(self.policy)), (qa.sha(self.build / 'build.json'), 'b' * 64)]:
            with self.assertRaisesRegex(qa.Refusal, 'INPUT_IDENTITY_CHANGED'):
                qa.verify_graph(self.build, build_sha, self.policy, policy_sha)

    def test_native_failure_or_activation_never_becomes_verified(self):
        for name in ['activated', 'production_admitted']:
            self.receipt[name] = True
            self.save()
            with self.assertRaisesRegex(qa.Refusal, 'BUILD_IDENTITY_CHANGED'):
                self.verify()
            self.receipt[name] = False
        self.save()
        (self.build / 'failure.json').write_text('{}')
        with self.assertRaisesRegex(qa.Refusal, 'FAILED_BUILD'):
            self.verify()
        (self.build / 'failure.json').unlink()
        native = self.build / 'native-exit.json'
        data = json.loads(native.read_text())
        data['oom_killed'] = True
        native.write_bytes(raw(data))
        with self.assertRaisesRegex(qa.Refusal, 'NATIVE_BUILD_FAILED'):
            self.verify()

    def test_full_tree_rejects_extra_missing_changed_and_linked_files(self):
        file = self.build / self.receipt['files'][0]['path']
        original = file.read_bytes()
        extra = file.with_name('003.gph')
        extra.write_bytes(original)
        with self.assertRaisesRegex(qa.Refusal, 'GRAPH_INVENTORY_CHANGED'):
            self.verify()
        extra.unlink()
        file.write_bytes(b'x' * len(original))
        with self.assertRaisesRegex(qa.Refusal, 'GRAPH_IDENTITY_CHANGED'):
            self.verify()
        file.unlink()
        with self.assertRaisesRegex(qa.Refusal, 'UNSAFE_INPUT'):
            self.verify()
        file.symlink_to(self.build / 'valhalla.json')
        with self.assertRaisesRegex(qa.Refusal, 'UNSAFE_INPUT'):
            self.verify()

    def test_source_way_corpus_is_pinned_profile_complete_and_bounded(self):
        path = self.root / 'corpus.json'
        samples = self.samples()
        path.write_bytes(raw(samples))
        self.assertEqual(len(qa.corpus(path, qa.sha(path), 'a' * 64)['cases']), 4)
        variants = [lambda d: d.update(source_sha256='b' * 64),
                    lambda d: d['cases'].pop(),
                    lambda d: d['cases'].append(copy.deepcopy(d['cases'][0])),
                    lambda d: d['cases'][0].update(expected_way_ids=[]),
                    lambda d: d['cases'][0].update(profile='motorcycle'),
                    lambda d: d['cases'][0].update(locations=[{'lon': 0, 'lat': 0}]),
                    lambda d: d['cases'][0].update(min_metres=202),
                    lambda d: d['cases'][0].update(unknown=True)]
        for mutate in variants:
            data = copy.deepcopy(samples)
            mutate(data)
            path.write_bytes(raw(data))
            with self.assertRaises(qa.Refusal):
                qa.corpus(path, qa.sha(path), 'a' * 64)
        path.write_bytes(raw(samples))
        with self.assertRaisesRegex(qa.Refusal, 'INPUT_IDENTITY_CHANGED'):
            qa.corpus(path, 'c' * 64, 'a' * 64)

    def test_duplicate_keys_are_rejected_before_using_a_pinned_document(self):
        path = self.root / 'duplicate.json'
        path.write_text('{"source":"first","source":"second"}')
        with self.assertRaisesRegex(qa.Refusal, 'INVALID_DOCUMENT'):
            qa.document(path, 65536, qa.sha(path))


if __name__ == '__main__':
    unittest.main()
