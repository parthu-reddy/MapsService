"""scripts/deploy/ship.py: every wait is bounded, looks runs up by the full sha, and fails with a named error_kind.

On 5 December 2026 a shell chain asked `gh run list -c <short sha>`, which gh never matches, and waited four hours."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/deploy'))
import ship  # noqa: E402

SHA = 'd291e50cc4ea21c536370541cf11a1a5e934da1a'


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def gh(sequence):
    """A fake `ship.run` returning each listing in turn (the last one repeats)."""
    calls = []

    def fake(argv, check=True):
        calls.append(argv)
        return json.dumps(sequence[min(len(calls)-1, len(sequence)-1)])
    return fake, calls


class Wait(unittest.TestCase):
    def call(self, sequence, deadline=600, after=None):
        clock = Clock()
        fake, calls = gh(sequence)
        with mock.patch.object(ship, 'run', fake):
            return ship.wait('foundation.yml', SHA, deadline, after, clock.sleep, clock), calls

    def test_a_short_sha_is_refused_before_gh_is_asked(self):
        with self.assertRaises(AssertionError):
            ship.runs('foundation.yml', SHA[:9])

    def test_the_lookup_passes_the_full_sha(self):
        done = [{'databaseId': 7, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-05T23:47:27Z'}]
        run_id, calls = self.call([done])
        self.assertEqual(run_id, 7)
        self.assertEqual(calls[0][calls[0].index('--commit')+1], SHA)

    def test_no_run_appearing_fails_as_missing_not_forever(self):
        with self.assertRaises(ship.Failed) as caught:
            self.call([[]])
        self.assertEqual(caught.exception.kind, 'foundation_missing')

    def test_a_run_that_never_finishes_times_out(self):
        running = [{'databaseId': 8, 'status': 'in_progress', 'conclusion': '', 'createdAt': '2026-12-05T23:47:27Z'}]
        with self.assertRaises(ship.Failed) as caught:
            self.call([running], deadline=300)
        self.assertEqual(caught.exception.kind, 'foundation_timeout')

    def test_a_failed_run_fails(self):
        failed = [{'databaseId': 9, 'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-05T23:47:27Z'}]
        with self.assertRaises(ship.Failed) as caught:
            self.call([failed])
        self.assertEqual(caught.exception.kind, 'foundation_failed')

    def test_runs_before_the_dispatch_are_ignored(self):
        old = {'databaseId': 1, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-05T23:18:16Z'}
        new = {'databaseId': 2, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-06T04:00:00Z'}
        run_id, _ = self.call([[old], [old, new]], after='2026-12-06T03:59:00Z')
        self.assertEqual(run_id, 2)


class Capabilities(unittest.TestCase):
    def test_every_required_capability_must_be_available(self):
        # The live shape of 6 December 2026: capabilities sit under `features`.
        doc = {'api_version': 'v1', 'release': None, 'features': {
            'postal': {'available': True}, 'routing': {'available': True},
            'search': {'available': False, 'reason': 'DATA_RELEASE_UNAVAILABLE'}}}
        with self.assertRaises(ship.Failed) as caught:
            ship.capabilities(lambda url: json.dumps(doc))
        self.assertEqual(caught.exception.kind, 'capability_unavailable')
        self.assertIn('search', str(caught.exception))

    def test_available_capabilities_pass(self):
        features = {name: {'available': True} for name in ship.REQUIRED}
        self.assertEqual(ship.capabilities(lambda url: json.dumps({'features': features})), features)

    def test_the_request_names_a_client_and_http_errors_are_named(self):
        seen = []

        def refuse(request, timeout):
            seen.append(request.get_header('User-agent'))
            raise ship.urllib.error.HTTPError(request.full_url, 403, 'Forbidden', {}, None)
        with mock.patch.object(ship.urllib.request, 'urlopen', refuse):
            with self.assertRaises(ship.Failed) as caught:
                ship.capabilities()
        self.assertEqual(seen, [ship.USER_AGENT])  # never the default Python-urllib agent Cloudflare refuses
        self.assertEqual((caught.exception.kind, str(caught.exception)), ('capabilities_http', 'capabilities_http: 403'))

if __name__ == '__main__':
    unittest.main()
