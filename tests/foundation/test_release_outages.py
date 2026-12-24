"""Recovery after a fault command takes effect but its acknowledgement fails."""
import importlib.util
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('owned_outages', ROOT/'scripts/releasecomposition/outages.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
probe_spec = importlib.util.spec_from_file_location('owned_composition', ROOT/'scripts/releasecomposition/probe.py')
probe = importlib.util.module_from_spec(probe_spec)
probe_spec.loader.exec_module(probe)


class FakeController(module.OutageController):
    def __init__(self, directory, fail):
        super().__init__(directory, 'owned-graph', 'owned-search', 'owned-run')
        self.fail = fail
        self.physical_graph = False
        self.physical_search = False
        self.actions = []

    def owner(self, name):
        if self.fail == 'owner':
            raise ValueError('owner changed')

    def command(self, argv):
        operation = argv[1]
        if operation in {'pause', 'unpause'}:
            self.physical_graph = operation == 'pause'
            self.actions.append(operation)
            if self.fail == 'graph' and operation == 'pause':
                self.fail = None
                raise TimeoutError('acknowledgement lost after actual pause')
        return str(self.physical_graph).lower()

    def search_restart(self):
        self.physical_search=False
        self.actions.append('CONT')

    def search_signal(self, operation):
        if operation != 'discover':
            self.physical_search = operation == 'STOP'
            self.actions.append(operation)
            if self.fail == 'search' and operation == 'STOP':
                self.fail = None
                raise TimeoutError('probe failed after actual stop')
        return [123, 'fixed-start-ticks']


class OwnedFaultRecovery(unittest.TestCase):
    def lost_ack(self, fault):
        with tempfile.TemporaryDirectory() as directory:
            controller = FakeController(Path(directory)/'control', fault)
            controller.start()
            request = controller.directory/'request-1.json'
            temporary = request.with_suffix('.tmp')
            temporary.write_text(json.dumps(dict(id=1, state=fault)))
            temporary.replace(request)
            end = time.monotonic()+5
            ack = controller.directory/'ack-1.json'
            while not ack.exists() and time.monotonic()<end:
                time.sleep(.01)
            try:
                self.assertTrue(ack.exists())
                self.assertEqual(json.loads(ack.read_text())['status'], 'failed')
            finally:
                with self.assertRaises(RuntimeError):
                    controller.close()
            self.assertFalse(controller.physical_graph)
            self.assertFalse(controller.physical_search)
            result = json.loads((controller.directory/'controller.json').read_text())
            self.assertEqual(result['status'], 'failed')
            self.assertTrue(result['graph_resumed'] and result['search_resumed'])
            return controller.actions

    def test_search_recovers_when_stop_succeeded_but_probe_failed(self):
        self.assertEqual(self.lost_ack('search'), ['STOP', 'CONT'])

    def test_graph_recovers_when_pause_succeeded_but_ack_failed(self):
        self.assertEqual(self.lost_ack('graph'), ['pause', 'unpause'])

    def test_unknown_state_and_changed_owner_never_signal(self):
        with tempfile.TemporaryDirectory() as directory:
            controller = FakeController(Path(directory)/'control', None)
            with self.assertRaises(ValueError):
                controller.state('private-arbitrary-command')
            controller.fail = 'owner'
            with self.assertRaises(ValueError):
                controller.state('both')
            self.assertEqual(controller.actions, [])
            self.assertFalse(controller.paused or controller.suspended)


class SharedMachine(unittest.TestCase):
    def test_only_a_container_this_run_named_counts_as_taken_away(self):
        before = {'a' * 64: 'ours', 'b' * 64: 'their-probe', 'c' * 64: 'stays'}
        removal = [{'argv': ['docker', 'rm', '--force', 'ours']}, {'argv': ['go', 'test', 'their-probe']}]
        self.assertEqual(probe.taken_away(before, ['c' * 64], removal), (['ours'], ['their-probe']))
        self.assertEqual(probe.taken_away(before, ['c' * 64], [{'argv': ['docker', 'stop', 'b' * 12]}]), (['their-probe'], ['ours']))
        self.assertEqual(probe.taken_away(before, list(before), removal), ([], []))

    def test_a_directions_run_without_every_native_case_lends_no_graph(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(probe, 'ROOT', Path(folder)):
            report = Path(folder)/'evidence/P09/directions-runs/one/report.json'
            report.parent.mkdir(parents=True)
            document = {'engine_image': 'engine@sha256:1', 'candidate_files_sha256': {}, 'profile_corpus_cases': 90,
                        'cases_passed': ['NativeAlternativesAndPathNarratives', 'OrderedRepeatedStopsAndEveryValidatedMode',
                                         'DistinctFailuresAndShortRoutes', 'NativeTimeoutEngineStopAndRecovery']}
            report.write_text(json.dumps(document))
            self.assertEqual(probe.directions_graph('one')['runtime_directory'], '.tools/P09/directions/one')
            report.write_text(json.dumps(document | {'cases_passed': document['cases_passed'][:3]}))
            with self.assertRaises(ValueError):
                probe.directions_graph('one')


if __name__ == '__main__':
    unittest.main()
