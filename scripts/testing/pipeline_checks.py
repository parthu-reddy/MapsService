#!/usr/bin/env python3
"""Prove that a phase of docs/implementation-plan/FasterPipeline did what its validation.md says. Read-only: GitHub is
only asked with GET.

    python3 scripts/testing/pipeline_checks.py phase1
    python3 scripts/testing/pipeline_checks.py phase1 --tree <checkout> --evidence <checkout>/evidence/deploy/oracle-staging

Prints PASS or FAIL and a short reason for every check and exits 0 only when all pass. A missing input or a question
GitHub does not answer is a FAIL, never a pass or a skip. Reasons hold names from this repository and numbers only.

A later phase adds its checks as functions `check(context) -> reason` (raise Fail to refuse) and one PHASES entry.
"""
import argparse
import ast
import datetime as dt
import functools
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import pipeline_report as report  # noqa: E402

SHIP_SOURCE = ROOT/'scripts/deploy/ship.py'
FIXTURES = ROOT/'tests/deploy/fixtures/pipeline'


class Fail(Exception):
    """A check did not hold. The text is printed, so it never repeats what a receipt or GitHub said."""


# ---------------------------------------------------------------- the stages ship() runs, read from its source

def stage_calls(node):
    return [c for c in ast.walk(node)
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == 'stage']


def ship_stages(source, skip_publish):
    """[(name, waits)] in the order ship() runs them for that mode. Any shape this cannot read is a Fail, so a change to
    ship() cannot quietly shorten the list: a stage under a new condition, a loop or an exception handler refuses."""
    unreadable = Fail('the stages of ship() cannot be read from scripts/deploy/ship.py')
    functions = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'ship']
    if len(functions) != 1:
        raise unreadable

    def walk(statements, skip):
        found = []
        for node in statements:
            if not stage_calls(node):
                continue
            if isinstance(node, ast.If) and not stage_calls(node.test):
                if not (isinstance(node.test, ast.Name) and node.test.id == 'skip_publish'):
                    raise unreadable
                found += walk(node.body if skip else node.orelse, skip)
            elif isinstance(node, ast.Try) and not any(map(stage_calls, node.handlers + node.orelse + node.finalbody)):
                found += walk(node.body, skip)
            elif isinstance(node, (ast.Expr, ast.Assign, ast.Return)) and len(stage_calls(node)) == 1:
                call = stage_calls(node)[0]
                if node.value is not call or len(call.args) < 2 or not isinstance(call.args[1], ast.Constant):
                    raise unreadable
                waits = any(k.arg == 'waits' and isinstance(k.value, ast.Constant) and k.value.value is True
                            for k in call.keywords)
                found.append((call.args[1].value, waits, call.lineno))
            else:
                raise unreadable
        return found

    modes = {skip: walk(functions[0].body, skip) for skip in (False, True)}
    if {line for found in modes.values() for *_, line in found} != {c.lineno for c in stage_calls(functions[0])}:
        raise unreadable
    return [(name, waits) for name, waits, _ in modes[bool(skip_publish)]]


# ---------------------------------------------------------------- what a run of the checks looks at

def load_ship(path):
    document = json.loads(path.read_text())
    return dict(report.read_ship(path), finished=report.when(document['finished']), path=path)


def load_deploy(path):
    return dict(report.read_deploy(path), path=path)


def load(path, reader, what):
    if not path.is_file():
        raise Fail(f'{what} receipt not found')
    try:
        return reader(path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, report.Unknown):
        raise Fail(f'{what} receipt unreadable')


class Context:
    """The inputs of one run. A receipt is looked for when a check first needs it, and each check refuses on its own."""

    def __init__(self, args, ask=report.gh, root=ROOT, cache=None, fixtures=FIXTURES):
        self.args, self.ask, self.root, self.cache, self.fixtures = args, ask, root, cache, fixtures

    @functools.cached_property
    def ship(self):
        """--ship, or the newest passed publishing one."""
        if self.args.ship:
            return load(self.args.ship, load_ship, 'ship')
        found, unreadable = report.read_receipts(self.args.evidence/'ship', '*-ship.json', load_ship)
        good = [s for s in found if s['passed'] and not s['skip_publish']]
        newest = good[-1]['path'].name if good else ''
        if any(name > newest for name in unreadable):
            raise Fail('a ship receipt newer than the last good one is unreadable')
        if not good:
            raise Fail('no passed publishing ship receipt' if found else 'no ship receipt')
        return good[-1]

    @functools.cached_property
    def deploy(self):
        """--deploy, or the one passed deploy receipt that started while that ship ran."""
        def belongs(deploy, ship):
            return ship['_'] <= deploy['_'][0] <= ship['finished']

        if self.args.deploy:
            deploy = load(self.args.deploy, load_deploy, 'deploy')
            try:
                ship = self.ship
            except Fail:
                ship = None  # the deploy can still be judged alone; the ship's own checks refuse
            if ship and not belongs(deploy, ship):
                raise Fail('that deploy receipt does not belong to the ship')
        else:
            ship = self.ship
            found, unreadable = report.read_receipts(self.args.evidence/'stack', '*-deploy.json', load_deploy)
            mine = [d for d in found if d['passed'] and belongs(d, ship)]
            if len(mine) != 1:
                raise Fail(f'{len(mine)} passed deploy receipts belong to the ship, {len(unreadable)} unreadable')
            deploy = mine[0]
        if not deploy['passed']:
            raise Fail('the deploy did not pass')
        return deploy


# ---------------------------------------------------------------- phase 1

def ship_receipt_complete(context):
    ship = context.ship
    if not ship['passed']:
        raise Fail('the ship did not pass')
    wanted = ship_stages(SHIP_SOURCE.read_text(), ship['skip_publish'])
    expected = [name for name, _ in wanted]
    names = [s['name'] for s in ship['stages']]
    if names != expected:
        missing = [name for name in expected if name not in names]
        other = sum(name not in expected for name in names)
        raise Fail(f'stages differ from ship(): {len(names)} recorded, {len(expected)} expected, '
                   f'missing [{", ".join(missing)}], {other} unknown')
    for (name, waits), stage in zip(wanted, ship['stages']):
        if not stage['seconds'] >= 0:
            raise Fail(f'stage {name} has no seconds')
        if waits and not (stage['run_id'] or 0) > 0:
            raise Fail(f'stage {name} has no run ID')
    return f'all {len(expected)} stages with seconds; run IDs on {", ".join(n for n, waits in wanted if waits)}'


def deploy_time_explained(context):
    document = json.loads(context.deploy['path'].read_text())
    elapsed, parts = document.get('elapsed_ms'), document.get('stage_ms')
    if type(elapsed) is not int or elapsed <= 0:
        raise Fail('the deploy receipt has no elapsed_ms')
    if not isinstance(parts, dict) or not parts or any(type(v) is not int or v < 0 for v in parts.values()):
        raise Fail('the deploy receipt has no usable stage_ms')
    total = sum(parts.values())
    said = f'stages explain {total} of {elapsed} ms ({total * 100 / elapsed:.1f}%)'
    if total * 100 < elapsed * 95:
        raise Fail(f'{said}, under 95%')
    if total > elapsed:
        raise Fail(f'{said}, more than the whole')
    return said


def seconds_between(first, last):
    """This check's own arithmetic on GitHub's times, so it does not judge the report by the report's."""
    return int((dt.datetime.fromisoformat(last) - dt.datetime.fromisoformat(first)).total_seconds())


def github_times(ask, run_id):
    """(attempt, seconds, {job: seconds}) of a passed run's latest attempt, from the raw run and job answers."""
    path = f'{report.API}/actions/runs/{int(run_id)}'
    run = report.answer(ask, ['api', path])
    jobs = report.answer(ask, ['api', f'{path}/jobs?per_page=100'])['jobs']
    if (run['status'], run['conclusion']) != ('completed', 'success'):
        raise Fail(f'run {int(run_id)} did not pass on GitHub')
    ran = {report.safe(j['name']): seconds_between(j['started_at'], j['completed_at'])
           for j in jobs if j['conclusion'] != 'skipped'}
    if not ran:
        raise Fail(f'GitHub lists no job of run {int(run_id)}')
    return run['run_attempt'], seconds_between(run['run_started_at'], run['updated_at']), ran


def report_matches_github(context):
    ship = context.ship
    wanted = {'checks': 'foundation'} if ship['skip_publish'] else {'checks': 'foundation', 'publish': 'publish'}
    run_ids = {}
    for kind, name in wanted.items():
        run_ids[kind] = next((s['run_id'] for s in ship['stages'] if s['name'] == name), None)
        if not run_ids[kind]:
            raise Fail(f'the ship receipt has no run ID for {name}')
    if not (context.args.evidence/'stack').is_dir():
        raise Fail('no deploy receipts under --evidence')
    result = report.build(context.args.evidence, ask=context.ask, cache=context.cache)
    if result['problems']:
        raise Fail('; '.join(result['problems']))
    entries = [e for e in result['ships']
               if any((r['started'], r['commit']) == (ship['started'], ship['commit']) for r in e['ship_receipts'])]
    if len(entries) != 1 or not entries[0]['deployed']:
        raise Fail('the report has no deployed ship holding this ship receipt')
    entry, said = entries[0], []
    for kind, run_id in run_ids.items():
        attempt, seconds, jobs = github_times(context.ask, run_id)
        headline, mine = entry[f'{kind}_seconds'], seconds
        if headline != mine:
            raise Fail(f'{kind}: report says {headline} s, GitHub run {run_id} gives {mine} s')
        listed = [r for r in entry['runs'] or [] if (r['run_id'], r['attempt']) == (run_id, attempt)]
        if len(listed) != 1 or (listed[0]['seconds'], listed[0]['jobs']) != (seconds, jobs):
            raise Fail(f'{kind}: job times of run {run_id} differ from GitHub')
        said.append(f'{kind} {seconds} s')
    return f'{", ".join(said)} equal GitHub' + (' (no publish in this ship)' if ship['skip_publish'] else '')


# The recorded runs of tests/deploy/fixtures/pipeline: their real run IDs, the workflow, and one file per attempt.
RECORDED = ((50984589262, 'foundation.yml', ('refused_checks',)),
            (51017506342, 'foundation.yml', ('failed_checks',)),
            (50425286535, 'foundation.yml', ('retried_1', 'retried_2', 'retried_3')),
            (51019973941, 'foundation.yml', ('clean_checks',)),
            (51022069134, 'publish-images.yml', ('clean_publish',)))
REFUSED = [(50425286535, 1), (50425286535, 2), (50984589262, 1)]
FAILED = [(51017506342, 1)]
PASSED = [(50425286535, 3), (51019973941, 1), (51022069134, 1)]


class Recorded:
    """Answers the report's questions from the fixtures."""

    def __init__(self, folder):
        self.folder, self.lists, self.attempts, self.logs = folder, {}, {}, {}
        for run_id, workflow, names in RECORDED:
            for number, name in enumerate(names, 1):
                held = self.attempts[run_id, number] = json.loads((folder/f'{name}.json').read_text())
                if (folder/f'{name}.log').is_file():
                    self.logs[held['jobs']['jobs'][0]['id']] = (folder/f'{name}.log').read_text()
            run = held['run']
            self.lists.setdefault(workflow, []).append(dict(
                databaseId=run_id, status=run['status'], conclusion=run['conclusion'], headSha=run['head_sha'],
                createdAt=self.attempts[run_id, 1]['run']['run_started_at'], attempt=len(names)))

    def __call__(self, argv):
        if argv[:2] == ['run', 'list']:
            return json.dumps(self.lists[argv[argv.index('-w') + 1]])
        parts = argv[1].split('?')[0].split('/')[3:]
        if parts[0] == 'check-runs':
            return (self.folder/'refused_checks.annotations.json').read_text()
        if parts[1] == 'jobs':
            return self.logs[int(parts[2])]
        return json.dumps(self.attempts[int(parts[2]), int(parts[4])]['jobs' if parts[-1] == 'jobs' else 'run'])


def failures_are_counted(context):
    with tempfile.TemporaryDirectory() as folder:
        evidence = Path(folder)
        (evidence/'stack').mkdir()
        (evidence/'stack/20261222T093738Z-deploy.json').write_text(json.dumps(dict(
            started='20261222T093158Z', passed=True, pins_sha256='recorded')))
        result = report.build(evidence, ask=Recorded(context.fixtures))
    ship = result['ships'][-1]
    found = {}
    for run in ship['runs'] or []:
        found.setdefault(run['outcome'], []).append((run['run_id'], run['attempt']))
    found = {outcome: sorted(runs) for outcome, runs in found.items()}
    expected = dict(refused=REFUSED, failed=FAILED, passed=PASSED)
    counts = (ship['refused_runs'], ship['failed_runs'])
    if found != expected or counts != (len(REFUSED), len(FAILED)) or result['problems']:
        said = ', '.join(f'{len(runs)} {outcome}' for outcome, runs in sorted(found.items()))
        raise Fail(f'on the recorded runs the report finds {said or "nothing"}; expected '
                   f'{len(REFUSED)} refused, {len(FAILED)} failed, {len(PASSED)} passed')
    return f'recorded runs: {len(REFUSED)} refused and {len(FAILED)} failed, each the expected attempt'


def receipts_listed(context):
    held = context.root/report.RECEIPTS_FILE
    fresh = report.receipts_text(report.scan_receipts(context.root, context.args.tree.resolve()))
    if not held.is_file():
        raise Fail('receipts.json is missing')
    if fresh != held.read_text():
        raise Fail('receipts.json differs from a fresh scan')
    return f'receipts.json equals a fresh scan ({len(json.loads(fresh)["manifests"])} manifests)'


def phase1_arguments(parser):
    parser.add_argument('--evidence', type=Path, default=ROOT/report.EVIDENCE, help='the folder holding stack/ and ship/')
    parser.add_argument('--tree', type=Path, default=ROOT, help='the checkout holding evidence/')
    parser.add_argument('--ship', type=Path, help='a ship receipt (default: the newest passed publishing one)')
    parser.add_argument('--deploy', type=Path, help='a deploy receipt (default: the one belonging to that ship)')


# phase name -> (adds its options, its checks in the order of its validation.md)
PHASES = {
    'phase1': (phase1_arguments, (ship_receipt_complete, deploy_time_explained, report_matches_github,
                                  failures_are_counted, receipts_listed)),
}


def run_check(check, context):
    """(passed, reason). Whatever goes wrong refuses; only this module's and the report's own words are repeated."""
    try:
        return True, check(context)
    except (Fail, report.Unknown) as failure:
        return False, str(failure)
    except Exception as failure:
        return False, f'could not be checked ({type(failure).__name__})'


def main(argv=None, **context):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    phases = parser.add_subparsers(dest='phase', required=True)
    for name, (arguments, _) in PHASES.items():
        arguments(phases.add_parser(name))
    args = parser.parse_args(argv)
    shared = Context(args, **{'cache': ROOT/report.CACHE, **context})
    passed = True
    for check in PHASES[args.phase][1]:
        ok, reason = run_check(check, shared)
        passed = passed and ok
        print(f'{"PASS" if ok else "FAIL"} {check.__name__}: {reason}')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
