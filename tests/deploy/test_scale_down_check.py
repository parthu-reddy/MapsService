"""The scale-down check passes only on a throughout-200 release context, and holds the rollout lock."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import scale_down_check as check  # noqa: E402


def report(answers, samples=100, removed=('maps-staging-valhalla-2',)):
    return dict(removed=list(removed), targets=dict(context=dict(answers=answers, samples=samples)))


class Verdict(unittest.TestCase):
    def test_only_an_unbroken_context_passes(self):
        self.assertTrue(check.verdict(report({'200': 100})))
        for bad in (report({'200': 89, '503': 64}), report({'200': 99, 'TimeoutError': 1}), report({'200': 3}, samples=3),
                    report({'200': 100}, removed=())):
            with self.subTest(bad):
                self.assertFalse(check.verdict(bad))


class Script(unittest.TestCase):
    def test_the_lock_is_held_before_the_replicas_change(self):
        script = check.script('maps.example')
        self.assertLess(script.index('flock'), script.index('python3 -'))
        compile(check.PROBE, 'probe', 'exec')


if __name__ == '__main__':
    unittest.main()
