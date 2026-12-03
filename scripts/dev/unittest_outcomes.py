#!/usr/bin/env python3
"""Run one unittest directory verbosely and record each test's outcome by test id only.

usage: unittest_outcomes.py TEST_DIRECTORY OUTCOMES_JSON

scripts/dev/ci.py prints these ids to the hosted log so a reader can see which tests ran, were skipped or failed. An id
is module.Class.method from test source; failure text, skip reasons and test output stay in the local stderr file.
Exit 1 when any test failed or errored, or when nothing ran.
"""
import json
import sys
import unittest
from pathlib import Path

FINAL = ('failed', 'error', 'unexpected_success')


class Outcomes(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = {}

    def record(self, test, outcome):
        # A failed subtest marks its test; a later success report for the same test never hides it.
        if self.outcomes.get(test.id()) not in FINAL:
            self.outcomes[test.id()] = outcome

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'ok')

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, 'skipped')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'failed')

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'error')

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.record(test, 'failed' if issubclass(err[0], test.failureException) else 'error')

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.record(test, 'expected_failure')

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.record(test, 'unexpected_success')


def main(directory, destination):
    suite = unittest.defaultTestLoader.discover(directory, top_level_dir=directory)
    result = unittest.TextTestRunner(verbosity=2, resultclass=Outcomes).run(suite)
    Path(destination).write_text(json.dumps(result.outcomes, indent=1, sort_keys=True) + '\n')
    return not (result.wasSuccessful() and result.testsRun)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    raise SystemExit(main(*sys.argv[1:]))
