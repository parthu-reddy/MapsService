"""Distinct benchmark evidence/rating contract; generic hash contracts stay in their owner."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('benchmark_evidence', ROOT / 'scripts/performance/benchmark_evidence.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


class BenchmarkEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.clock = '2026-11-01T00:00:00+00:00'
        self.data = ['owned %d' % n for n in range(12)]
        self.write('source', {'fixture':True})
        self.write('data', self.data)
        self.write('config', dict(seed=11, delay_ms=0, fault='none'))
        self.raw = dict(schema_version=1, command=['node', '--max-old-space-size=128', 'worker', 'config', 'data', 'raw'], seed=11,
            started_at_utc=self.clock, finished_at_utc=self.clock, status='passed',
            client_limits=dict(mode='sequential', concurrency=1, timeout_ms=1000, response_bytes=16384, measured_requests=12, warmup_requests=2, node_heap_mib=128),
            rows=[dict(id=n, warmup=i < 2, started_at_utc=self.clock, finished_at_utc=self.clock, elapsed_ms=1,
                status=200, response_sha256=hashlib.sha256(self.data[n].encode()).hexdigest(), visibility='public', correct=True, secure=True)
                for i,n in enumerate([0, 1] + [(i + 11) % 12 for i in range(12)])],
            latency=dict(samples_ms=[1]*12, count=12, p50_ms=1, p95_ms=1, p99_ms=1, max_ms=1))
        self.write('raw', self.raw)
        self.index = dict(schema_version=1, scope='local_http_diagnostic', command=self.raw['command'], summary_p95_ms=1, latency_limit_ms=1000,
            context=dict(git_commit='a'*40, sources=[self.ref('source')], data=self.ref('data'),
                environment=dict(node_version='v24.16.0'), host_limits=dict(enforced=False)), config=self.ref('config'), raw=self.ref('raw'))

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value))

    def ref(self, name):
        return dict(path=name, sha256=verifier.digest(self.root/name))

    def evaluate(self, index=None):
        return verifier.evaluate(self.root, self.index if index is None else index)

    def test_complete_evidence_is_eligible_only_for_its_declared_diagnostic(self):
        result = self.evaluate()
        self.assertTrue(result['eligible'])
        self.assertFalse(result['capacity_rated'])
        self.assertFalse(result['production_ready'])

    def test_each_missing_required_operand_and_stale_artifact_refuses(self):
        for field in ['context', 'config', 'raw', 'command', 'summary_p95_ms', 'latency_limit_ms']:
            index = copy.deepcopy(self.index)
            del index[field]
            with self.subTest(field=field):
                self.assertFalse(self.evaluate(index)['eligible'])
        (self.root/'raw').write_text('{}')
        self.assertFalse(self.evaluate()['eligible'])

    def test_correctness_and_security_failures_override_fast_complete_percentiles(self):
        for field in ['correct', 'secure']:
            raw = copy.deepcopy(self.raw)
            raw['status'] = 'failed'
            raw['rows'][3][field] = False
            raw['rows'][3]['response_sha256' if field == 'correct' else 'visibility'] = '0'*64 if field == 'correct' else 'private'
            self.write('raw', raw)
            index = copy.deepcopy(self.index)
            index['raw'] = self.ref('raw')
            result = self.evaluate(index)
            self.assertFalse(result['eligible'])
            self.assertIn('correctness_failure' if field == 'correct' else 'security_failure', result['reasons'])

    def test_altered_histograms_omitted_rows_and_false_pass_summary_refuse(self):
        for mutate in [lambda r:r['rows'].pop(), lambda r:r['latency'].update(p95_ms=0),
                       lambda r:r['latency'].update(samples_ms=[0]*12),
                       lambda r:r['rows'][3].update(response_sha256='0'*64),
                       lambda r:r['rows'][0].update(elapsed_ms=float('nan'))]:
            raw = copy.deepcopy(self.raw)
            mutate(raw)
            self.write('raw', raw)
            index = copy.deepcopy(self.index)
            index['raw'] = self.ref('raw')
            self.assertFalse(self.evaluate(index)['eligible'])

    def test_unsafe_paths_and_symlinks_cannot_supply_evidence(self):
        for name in ['../outside', '/private/anything']:
            index = copy.deepcopy(self.index)
            index['raw']['path'] = name
            self.assertFalse(self.evaluate(index)['eligible'])
        (self.root/'linked').symlink_to(self.root/'raw')
        index = copy.deepcopy(self.index)
        index['raw']['path'] = 'linked'
        self.assertFalse(self.evaluate(index)['eligible'])

    def test_malformed_nested_shapes_refuse_without_exposing_exception_text(self):
        for field, value in [('started_at_utc', None), ('rows', [None]), ('latency', [])]:
            raw = copy.deepcopy(self.raw)
            raw[field] = value
            self.write('raw', raw)
            index = copy.deepcopy(self.index)
            index['raw'] = self.ref('raw')
            self.assertFalse(self.evaluate(index)['eligible'])

    def test_cli_retains_first_refusal_and_cannot_overwrite_it(self):
        index, output = self.root/'index.json', self.root/'decision.json'
        index.write_text('{}')
        argv = [sys.executable, str(ROOT/'scripts/performance/benchmark_evidence.py'), str(index), '--output', str(output)]
        first = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(2, first.returncode)
        saved = output.read_bytes()
        self.assertFalse(json.loads(saved)['eligible'])
        second = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(1, second.returncode)
        self.assertEqual(saved, output.read_bytes())
        self.assertEqual('', first.stderr + second.stderr)
        self.assertNotIn(str(self.root), second.stdout)


if __name__ == '__main__':
    unittest.main()
