#!/usr/bin/env python3
"""Run one unittest directory verbosely and record each test's outcome and seconds by test id only.

usage: unittest_outcomes.py [--jobs=N] TEST_DIRECTORY OUTCOMES_JSON

--jobs=N runs the directory's test files N at a time, each in a process of its own, and writes one record of all of them.
A file whose process ends without its record, or that holds no test, fails the run. Use it only for a suite whose files
share nothing and measure no time: the deploy and foundation tests, which spend their time waiting for short processes.

The file is {"tests": {id: {"outcome": word, "seconds": number}}, "fixtures": {module.Class: seconds}}. A test's
seconds include setUp, tearDown and its cleanups; fixtures are the class and module set-up and tear-down around them.

scripts/dev/ci.py prints these ids to the hosted log so a reader can see which tests ran, were skipped or failed. An id
is module.Class.method from test source; failure text, skip reasons and test output stay in the local stderr file.
Exit 1 when any test failed or errored, or when nothing ran.
"""
import argparse
import concurrent.futures
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

FINAL = ('failed', 'error', 'unexpected_success')


class Outcomes(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = {}
        self.seconds = {}
        self.fixtures = {}
        self._started = 0.0

    def startTest(self, test):
        super().startTest(test)
        self._started = time.monotonic()

    def stopTest(self, test):
        self.seconds[test.id()] = self.seconds.get(test.id(), 0.0) + time.monotonic() - self._started
        super().stopTest(test)

    def add_fixture(self, cls, seconds):
        if cls is not None:
            name = f'{cls.__module__}.{cls.__qualname__}'
            self.fixtures[name] = self.fixtures.get(name, 0.0) + seconds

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


class TimedSuite(unittest.TestSuite):
    """Times the fixtures unittest runs between tests, which no result method is told about. These four methods are
    private to unittest.suite; tests/foundation/test_ci_diagnostics.py fails if they stop being called."""

    def _timed(self, result, cls, call, *args):
        started = time.monotonic()
        try:
            call(*args)
        finally:
            result.add_fixture(cls, time.monotonic() - started)

    def _handleClassSetUp(self, test, result):
        self._timed(result, test.__class__, super()._handleClassSetUp, test, result)

    def _handleModuleFixture(self, test, result):
        self._timed(result, test.__class__, super()._handleModuleFixture, test, result)

    def _tearDownPreviousClass(self, test, result):
        previous = getattr(result, '_previousTestClass', None)
        self._timed(result, previous, super()._tearDownPreviousClass, test, result)

    def _handleModuleTearDown(self, result):
        previous = getattr(result, '_previousTestClass', None)
        self._timed(result, previous, super()._handleModuleTearDown, result)


def run(directory, destination, pattern='test*.py'):
    loader = unittest.TestLoader()
    loader.suiteClass = TimedSuite
    suite = loader.discover(directory, pattern, top_level_dir=directory)
    result = unittest.TextTestRunner(verbosity=2, resultclass=Outcomes).run(suite)
    tests = {test: {'outcome': outcome, 'seconds': result.seconds.get(test, 0.0)}
             for test, outcome in result.outcomes.items()}
    Path(destination).write_text(json.dumps({'tests': tests, 'fixtures': result.fixtures}, indent=1, sort_keys=True) + '\n')
    return not (result.wasSuccessful() and result.testsRun)


def run_side_by_side(directory, destination, jobs):
    # The largest files first: they take the longest, and none should start last.
    files = sorted(Path(directory).glob('test*.py'), key=lambda path: -path.stat().st_size)
    tests, fixtures, failed = {}, {}, not files
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        def one(path):
            record = Path(folder)/f'{path.stem}.json'
            done = subprocess.run([sys.executable, __file__, f'--file={path.name}', directory, str(record)],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
            return done, json.loads(record.read_text()) if record.exists() else None
        for path, (done, record) in zip(files, pool.map(one, files)):
            print(f'== {path.name}: exit {done.returncode}\n{done.stdout}', file=sys.stderr, flush=True)
            failed = failed or done.returncode != 0 or record is None
            tests.update((record or {}).get('tests', {}))
            fixtures.update((record or {}).get('fixtures', {}))
    Path(destination).write_text(json.dumps({'tests': tests, 'fixtures': fixtures}, indent=1, sort_keys=True) + '\n')
    return failed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--file', default='test*.py', help=argparse.SUPPRESS)
    parser.add_argument('directory')
    parser.add_argument('destination')
    args = parser.parse_args()
    raise SystemExit(run_side_by_side(args.directory, args.destination, args.jobs) if args.jobs > 1
                     else run(args.directory, args.destination, args.file))
