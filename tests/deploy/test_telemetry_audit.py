"""P15-T008's log and metric judges (scripts/security/telemetry_audit.py): each class is found, and no report holds a value."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/security'))
import telemetry_audit as t  # noqa: E402

SECRETS = {
    'jwt': 'token eyJhbGciOiJFUzI1NiJ9.eyJzdWIiOiJxcXFxIn0.c2ln',
    'bearer': 'Authorization: Bearer abcdefghijklmnop',
    'cookie': 'Cookie: __Secure-maps_session=abcdefghijkl',
    'private_key': '-----BEGIN EC ' + 'PRIVATE KEY-----',
    'dsn_password': 'dial postgres://relay:hunter2@database:5432/maps',
    'phone': 'sent to 9876501234 now',
    'email': 'user someone@example.com',
    'coordinates': '{"lat":12.971612,"lon":77.594623}',
    'request_query': 'GET /search?q=Indiranagar HTTP/1.1',
    'sql_values': 'DETAIL:  Key (name)=(Secret Home) already exists.',
}


class Audit(unittest.TestCase):
    def test_each_class_is_found_and_its_value_is_not_reported(self):
        self.assertEqual(set(SECRETS), set(t.CLASSES))
        for name, line in SECRETS.items():
            with self.subTest(name=name):
                report = t.audit_lines([line])
                self.assertIn(name, report['classes'])
                text = json.dumps(report)
                for value in ('eyJ', 'abcdef', 'hunter2', '98765', 'someone', '971612', 'Indiranagar', 'Secret', 'Home'):
                    self.assertNotIn(value, text)

    def test_ordinary_lines_are_clean(self):
        for line in ('{"time":"2026-12-24T01:02:03.123456789Z","level":"INFO","msg":"http_request","request_id":"0123456789abcdef0123456789abcdef","duration_ms":12.3456}',
                     'time=2026-12-24T01:02:03Z level=WARN msg=recovery_reconcile_failed scope=areas elapsed_ms=71.12345',
                     'LOG:  checkpoint complete: wrote 12 buffers (0.1%); write=1.2345 s, sync=0.0012 s, total=77.12345 s',
                     'epoch 1766518400 took 1766518401 ms'):
            with self.subTest(line=line[:30]):
                self.assertEqual(t.audit_lines([line])['classes'], {})

    def test_coordinates_in_either_order(self):
        for line in ('77.594623,12.971612', 'locations=[12.9716,77.5946]'):
            self.assertIn('coordinates', t.audit_lines([line])['classes'])

    def test_canaries_are_named_in_every_encoding(self):
        for line in ('x=CANARY 7 "a"', 'x=CANARY%207%20%22a%22', 'x=CANARY+7+%22a%22', '{"x":"CANARY 7 \\"a\\""}'):
            with self.subTest(line=line):
                report = t.audit_lines([line], {'address': 'CANARY 7 "a"'})
                self.assertEqual(report['canaries'], {'address': 1})
                self.assertNotIn('CANARY', json.dumps(report))

    def test_metric_labels(self):
        good = '# HELP x\nhttp_requests_total{operation="search",status="2xx"} 7\nhttp_seconds_bucket{le="0.0025"} 1\n'
        self.assertEqual(t.metric_findings(good)[0], [])
        for value, finding in (('01234567-89ab-4def-8123-456789abcdef', 'op:identifier'), ('12.971612', 'op:coordinate_like'),
                               ('/search?q=x', 'op:free_text'), ('Secret Home', 'op:free_text')):
            with self.subTest(value=value):
                self.assertIn(finding, t.metric_findings(f'm{{op="{value}"}} 1')[0])
        many = '\n'.join(f'm{{op="a{n}"}} 1' for n in range(201))
        self.assertIn('op:unbounded', t.metric_findings(many)[0])


if __name__ == '__main__':
    unittest.main()
