"""The public window always closes: on publish, on failure, on silence, and only when GitHub confirms it."""
import json
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/deploy'))
import ship_public  # noqa: E402


def stage(name, **extra):
    return json.dumps({'operation': 'ship', 'stage': name, **extra})+'\n'


class Window(unittest.TestCase):
    def closes(self, lines, window=60):
        seen, at = [], []

        def feed():
            for line in lines:
                seen.append(line)
                yield line
        self.assertTrue(ship_public.supervise(feed(), lambda: at.append(len(seen)) or True, window))
        self.assertEqual(len(at), 1)
        return at[0]

    def test_closes_at_publish_before_the_deploy_output(self):
        for extra in ({}, {'error_kind': 'publish_images_failed'}):
            with self.subTest(extra=extra):
                self.assertEqual(self.closes([stage('foundation'), stage('dispatch'), stage('publish', **extra), stage('capabilities')]), 3)

    def test_closes_when_ship_stops_early(self):
        self.assertEqual(self.closes([stage('foundation', error_kind='foundation_failed'), 'ship failed\n']), 2)
        self.assertEqual(self.closes([]), 0)

    def test_closes_at_the_deadline_while_ship_is_silent(self):
        closed = threading.Event()

        def silent():
            self.assertTrue(closed.wait(5), 'still public after the deadline')
            yield 'late\n'
        self.assertTrue(ship_public.supervise(silent(), lambda: closed.set() or True, 0.05))

    def test_closes_when_interrupted(self):
        closed = []

        def interrupted():
            yield stage('foundation')
            raise SystemExit(130)
        with self.assertRaises(SystemExit):
            ship_public.supervise(interrupted(), lambda: closed.append(1) or True)
        self.assertEqual(closed, [1])

    def test_private_means_github_says_so(self):
        for answers, expected in ((['PUBLIC', 'PRIVATE'], True), (['PUBLIC']*ship_public.TRIES, False)):
            with self.subTest(answers=answers):
                left = list(answers)

                def call(*argv):
                    return SimpleNamespace(stdout=left.pop(0) if argv[1] == 'view' else '')
                self.assertIs(ship_public.change('private', call, lambda _: None), expected)


if __name__ == '__main__':
    unittest.main()
