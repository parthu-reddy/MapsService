"""Readiness/stage logs preserve actionable causes without private error text."""
from contextlib import redirect_stderr
from pathlib import Path
import importlib.util
import io
import json
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('fixture_diagnostics', ROOT / 'scripts/implementation/fixture_diagnostics.py')
diagnostics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostics)


class FixtureDiagnostics(unittest.TestCase):
    def test_deadline_records_safe_cause_attempts_and_elapsed(self):
        events = []
        secret = 'private-token-and-metadata-7921'
        with patch.object(diagnostics.time, 'monotonic', side_effect=[0, 0, 0, .5, 1, 1]), \
             patch.object(diagnostics.time, 'sleep'), \
             patch.object(diagnostics.urllib.request, 'urlopen', side_effect=urllib.error.HTTPError(secret, 503, secret, {}, None)):
            with self.assertRaises(diagnostics.ProviderStartupError) as caught:
                diagnostics.wait_for_discovery(secret, 1, lambda event, **fields: events.append(dict(event=event, **fields)))
        value = caught.exception.diagnostic
        self.assertEqual(value, dict(budget_seconds=1, attempts=1, last_error_kind='http_status', last_http_status=503, elapsed_seconds=1))
        self.assertEqual([e['event'] for e in events], ['started', 'deadline_exceeded'])
        self.assertNotIn(secret, json.dumps(events) + str(caught.exception))

    def test_ready_preserves_response_without_logging_body(self):
        events = []
        response = unittest.mock.MagicMock()
        response.__enter__.return_value = response
        response.status = 200
        response.read.return_value = b'private-discovery-fixture-7921'
        with patch.object(diagnostics.urllib.request, 'urlopen', return_value=response):
            raw, value = diagnostics.wait_for_discovery('http://owned.invalid', 75, lambda event, **fields: events.append(dict(event=event, **fields)))
        self.assertEqual(raw, b'private-discovery-fixture-7921')
        self.assertEqual(value['attempts'], 1)
        self.assertEqual(value['last_error_kind'], 'none')
        self.assertEqual([e['event'] for e in events], ['started', 'ready'])
        self.assertNotIn(raw.decode(), json.dumps(events))

    def test_stage_is_live_json_and_retained_with_run_identity(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(io.StringIO()) as stream:
            diagnostics.stage_event(Path(folder), 'owned-run-01', 'native', 'completed', exit_code=2, elapsed_seconds=.5)
            retained = (Path(folder) / 'progress.jsonl').read_text()
            self.assertEqual(retained, stream.getvalue())
            value = json.loads(retained)
            self.assertEqual({k: value[k] for k in ['run_id', 'stage', 'event', 'exit_code', 'elapsed_seconds']}, dict(run_id='owned-run-01', stage='native', event='completed', exit_code=2, elapsed_seconds=.5))
        with patch.object(Path, 'open', side_effect=OSError('private-error-canary-7921')), redirect_stderr(io.StringIO()) as stream:
            failed = diagnostics.stage_event(Path('/unused-owned-folder'), 'owned-run-02', 'cleanup', 'started')
            self.assertEqual(failed, ['file'])
            self.assertEqual(json.loads(stream.getvalue())['diagnostic_sink_failures'], ['file'])
            self.assertNotIn('private-error-canary-7921', stream.getvalue())


if __name__ == '__main__':
    unittest.main()
