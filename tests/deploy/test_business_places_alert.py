"""The alert for our own places: it fires when they are hidden or old, and never passes on an answer it cannot read."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import business_places_alert as alert  # noqa: E402


def answer(state):
    return json.dumps(dict(places=[], total=0, state=state)).encode()


class Alert(unittest.TestCase):
    def run_with(self, reader):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = alert.main(['--host', 'maps.test'], reader)
        return code, json.loads(out.getvalue())['state']

    def test_what_it_makes_of_each_answer(self):
        for status, body, want in ((200, answer('current'), (0, 'current')), (404, b'', (1, 'no_services_door')), (503, b'{}', (1, 'hidden')),
                                   (200, answer('list_kept'), (1, 'list_kept')), (200, answer('other'), (1, 'unreadable')), (200, b'<html>', (1, 'unreadable')),
                                   (200, b'[]', (1, 'unreadable')), (200, b'{"state":"current"}', (1, 'unreadable')), (500, answer('current'), (1, 'unreadable'))):
            with self.subTest((status, body)):
                self.assertEqual(self.run_with(lambda _: (status, body)), want)

    def test_no_answer_is_a_finding(self):
        def refuse(_):
            raise ConnectionRefusedError
        self.assertEqual(self.run_with(refuse), (1, 'unreachable'))

    def test_the_daily_run_asks_even_when_the_certificate_failed(self):
        text = (ROOT/'.github/workflows/certificate-alert.yml').read_text()
        self.assertIn('- if: always()\n        run: python3 scripts/deploy/business_places_alert.py\n', text)
        # The words that the edge says are the words that the alert knows.
        handler = (ROOT/'internal/businessplaces/handler.go').read_text()
        for word in ('"current"', '"list_kept"', '"PLACES_UNAVAILABLE"'):
            self.assertIn(word, handler)


if __name__ == '__main__':
    unittest.main()
