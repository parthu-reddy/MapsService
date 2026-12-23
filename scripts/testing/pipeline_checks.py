#!/usr/bin/env python3
"""Prove that a phase of docs/implementation-plan/FasterPipeline did what its validation.md says. Read-only: GitHub is
only asked with GET.

    python3 scripts/testing/pipeline_checks.py phase1
    python3 scripts/testing/pipeline_checks.py phase1 --tree <checkout> --evidence <checkout>/evidence/deploy/oracle-staging
    python3 scripts/testing/pipeline_checks.py phase2 --run <ID> [--run <ID>] [--node-modules <checkout>/apps/web/node_modules]
    python3 scripts/testing/pipeline_checks.py phase3 --run <publish run ID>
    python3 scripts/testing/pipeline_checks.py phase4 --run <publish run ID of the ship> --window <window receipt>
    python3 scripts/testing/pipeline_checks.py phase5 --receipt <deploy receipt> [--receipt <deploy receipt> ...]
    python3 scripts/testing/pipeline_checks.py phase6 --measure HEAD --after <record of mutation_verdicts.py collect>
    python3 scripts/testing/pipeline_checks.py phase6 --record <preflight record> (five times) --after <record>

phase6 also runs preflights, a ship and a planted-defect run, all over scratch repositories or disposable copies.

Prints PASS or FAIL and a short reason for every check and exits 0 only when all pass. A missing input or a question
GitHub does not answer is a FAIL, never a pass or a skip. Reasons hold names from this repository and numbers only.

A later phase adds its checks as functions `check(context) -> reason` (raise Fail to refuse) and one PHASES entry.
"""
import argparse
import ast
import collections
import concurrent.futures
import contextlib
import datetime as dt
import functools
import hashlib
import importlib
import io
import itertools
import json
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import types
import weakref
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/deploy'), str(ROOT/'scripts/dev'), str(ROOT/'scripts/testing')]
import image_inputs  # noqa: E402
import mutation_verdicts  # noqa: E402
import pins  # noqa: E402
import pipeline_report as report  # noqa: E402
import publish_plan  # noqa: E402
import preflight  # noqa: E402
import test_inventory as inventory  # noqa: E402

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
        self.answers, self.logs, self.sources = {}, {}, {}  # what GitHub and git said, so each is asked once
        self.fingerprints = {}

    @functools.cached_property
    def receipts(self):
        """[(file name, document)] of every --receipt, each of a deploy that passed."""
        found = []
        for path in self.args.receipt:
            name = report.safe(path.name)
            document = load(path, lambda held: json.loads(held.read_text()), name)
            if not isinstance(document, dict) or document.get('kind') != 'deploy':
                raise Fail(f'{name} is not a deploy receipt')
            if document.get('passed') is not True:
                raise Fail(f'{name}: the deploy did not pass')
            found.append((name, document))
        return found

    @functools.cached_property
    def ship(self):
        """--ship, or the newest passed publishing one. A ship that ended with nothing to ship published nothing."""
        if self.args.ship:
            named = load(self.args.ship, load_ship, 'ship')
            if named['nothing_to_ship']:
                raise Fail('that ship had nothing to ship, so it published and deployed nothing')
            return named
        found, unreadable = report.read_receipts(self.args.evidence/'ship', '*-ship.json', load_ship)
        good = [s for s in found if s['passed'] and not s['skip_publish'] and not s['nothing_to_ship']]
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
    return explained(json.loads(context.deploy['path'].read_text()))


def explained(document):
    """Whether the parts of a deploy receipt add up to its time."""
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
    """(attempt, {seconds, jobs, pins_seconds, checks_seconds, pins_ended}) of a passed run's latest attempt, from the raw
    run and job answers."""
    path = f'{report.API}/actions/runs/{int(run_id)}'
    run = report.answer(ask, ['api', path])
    jobs = report.answer(ask, ['api', f'{path}/jobs?per_page=100'])['jobs']
    if (run['status'], run['conclusion']) != ('completed', 'success'):
        raise Fail(f'run {int(run_id)} did not pass on GitHub')
    ran = {report.job_name(j['name']): seconds_between(j['started_at'], j['completed_at'])
           for j in jobs if j['conclusion'] != 'skipped'}
    if not ran:
        raise Fail(f'GitHub lists no job of run {int(run_id)}')
    started = run['run_started_at']

    def ended(name):
        """When this attempt's job of that name succeeded, or None."""
        found = [j['completed_at'] for j in jobs if j['name'] == name and j['conclusion'] == 'success'
                 and seconds_between(started, j['started_at']) >= 0]
        return found[0] if found else None

    pins_ended, verified = ended('pins'), ended('checks / verify')
    return run['run_attempt'], dict(
        seconds=seconds_between(started, run['updated_at']), jobs=ran, pins_ended=pins_ended,
        pins_seconds=pins_ended and seconds_between(started, pins_ended),
        checks_seconds=verified and seconds_between(started, verified))


def agrees(what, said, held, run_id):
    if said != held:
        raise Fail(f'{what}: report says {said} s, GitHub run {int(run_id)} gives {held} s')


def report_matches_github(context):
    ship = context.ship
    name = 'foundation' if ship['skip_publish'] else 'publish'
    run_id = next((s['run_id'] for s in ship['stages'] if s['name'] == name), None)
    if not run_id:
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
    entry = entries[0]

    def held_like_github(run_id, among):
        """(the report's attempt, GitHub's times of it)."""
        attempt, raw = github_times(context.ask, run_id)
        found = [r for r in among if (r['run_id'], r['attempt']) == (run_id, attempt)]
        if len(found) != 1:
            raise Fail(f'the report does not hold run {int(run_id)} as this ship ran it')
        return found[0], raw

    def same_jobs(held, raw, run_id):
        fields = ['seconds', 'jobs'] + (['pins_seconds', 'checks_seconds'] if held['kind'] == 'publish' else [])
        if any(held[f] != raw[f] for f in fields):
            raise Fail(f'{held["kind"]}: job times of run {int(run_id)} differ from GitHub')

    if ship['skip_publish']:
        # Without a publish the ship may rest on a run made before an earlier ship, so it is looked for under every ship.
        held, raw = held_like_github(run_id, [r for e in result['ships'] for r in e['runs'] or []])
        checked = raw['seconds' if held['kind'] == 'checks' else 'checks_seconds']
        if checked is None:
            raise Fail(f'run {int(run_id)} holds no checks that passed')
        if held['kind'] == 'checks' and held in (entry['runs'] or []):
            agrees('checks', entry['checks_seconds'], checked, run_id)
        same_jobs(held, raw, run_id)
        return f'checks {checked} s equal GitHub (no publish in this ship)'
    held, raw = held_like_github(run_id, entry['runs'] or [])
    if raw['pins_ended'] is None:
        raise Fail(f'run {int(run_id)} has no successful pins job')
    agrees('publish', entry['publish_seconds'], raw['seconds'], run_id)
    same_jobs(held, raw, run_id)
    agrees('pins', entry['pins_seconds'], raw['pins_seconds'], run_id)
    agrees('wait for the deploy', entry['waits']['publish_to_deploy_seconds'],
           seconds_between(raw['pins_ended'], entry['deploy_started']), run_id)
    checked = raw['checks_seconds']
    if checked is None:
        raise Fail('the publish run of this ship holds no checks that passed')
    agrees('checks', entry['checks_seconds'], checked, run_id)
    return f'checks {checked} s, pins {raw["pins_seconds"]} s, publish {raw["seconds"]} s equal GitHub'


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


# ---------------------------------------------------------------- phase 2

PLAN2 = 'docs/implementation-plan/FasterPipeline/Phase2_FastChecks'
WORKFLOW = '.github/workflows/foundation.yml'
NODE_TEST = re.compile(r'(?:tests/(?:map|performance)/[A-Za-z0-9_-]+\.test|scripts/testing/browser_scopes)\.mjs')
DOTTED = re.compile(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*')
BUDGET_SECONDS = 240


def given_runs(context):
    runs = context.args.run
    if len(runs) > 2 or len(set(runs)) != len(runs) or min(runs) <= 0:
        raise Fail('--run takes one run ID, or two different ones')
    return runs


def checked_module(context, relative, name):
    """A script of the checkout under test. Compiled here, so no cached bytecode can stand in for it."""
    path = context.root/relative
    if not path.is_file():
        raise Fail(f'{relative} is missing')
    module, saved = types.ModuleType(name), list(sys.path)
    module.__file__ = str(path)
    try:
        exec(compile(path.read_text(), str(path), 'exec'), module.__dict__)
    finally:
        sys.path[:] = saved
    return module


def checked_ci(context):
    return checked_module(context, 'scripts/dev/ci.py', 'ci_checked')


def recorded_tests(context):
    try:
        held = json.loads((context.root/PLAN2/'tests-before.json').read_text())
        suites = set(inventory.PYTHON_SUITES)
        if not (suites <= set(held['python']) and suites | {'node'} <= set(held['skipped'])
                and held['node'] and held['go_stages']):
            raise KeyError
    except (OSError, ValueError, KeyError, TypeError):
        raise Fail('tests-before.json is missing or unreadable')
    return held


def raw_run(context, run_id):
    """(run, jobs) of the latest attempt of a passed run, as GitHub answers them."""
    held = context.answers.get(run_id)
    if not held:
        path = f'{report.API}/actions/runs/{run_id}'
        run = report.answer(context.ask, ['api', path])
        jobs = report.answer(context.ask, ['api', f'{path}/jobs?per_page=100'])['jobs']
        if (run['status'], run['conclusion']) != ('completed', 'success'):
            raise Fail(f'run {run_id} did not pass on GitHub')
        if not any(j['conclusion'] != 'skipped' for j in jobs):
            raise Fail(f'GitHub lists no job of run {run_id}')
        held = context.answers[run_id] = run, jobs
    return held


def stage_records(context, run_id):
    """[(job number, record)] for every foundation_ci line naming a stage, from the log of each job that ran."""
    found = []
    for job in raw_run(context, run_id)[1]:
        if job['conclusion'] == 'skipped':
            continue
        job_id = int(job['id'])
        if job_id not in context.logs:
            context.logs[job_id] = context.ask(['api', f'{report.API}/actions/jobs/{job_id}/logs'])
        for line in context.logs[job_id].splitlines():
            text = line.lstrip('\ufeff').partition(' ')[2]
            if not text.startswith('{'):
                continue
            try:
                record = json.loads(text)
            except ValueError:
                continue
            if isinstance(record, dict) and record.get('operation') == 'foundation_ci' and isinstance(record.get('stage'), str):
                found.append((job_id, record))
    return found


def source_at(context, run_id):
    """The files of the run's own commit."""
    commit = raw_run(context, run_id)[0]['head_sha']
    if not re.fullmatch(r'[0-9a-f]{40}', str(commit)):
        raise Fail(f'run {run_id} has no commit')
    if commit not in context.sources:
        folder = tempfile.mkdtemp(prefix='pipeline-checks-')
        weakref.finalize(context, shutil.rmtree, folder, ignore_errors=True)
        try:
            inventory.exported(commit, folder)
        except (OSError, subprocess.SubprocessError):
            raise Fail(f'commit {commit[:9]} of run {run_id} cannot be read here; fetch it')
        tree = Path(folder)/'tree'
        inventory.link_modules(tree, context.args.node_modules or context.root/'apps/web/node_modules')
        context.sources[commit] = tree
    return context.sources[commit]


def source_titles(context, run_id, places):
    """Counter of the titles behind {(file, line): how often it ran}. Tests made in a loop share their line, so a line
    must have run exactly as often as the source makes a test there."""
    tree, titles, listed = source_at(context, run_id), collections.Counter(), {}
    for (file, line), count in sorted(places.items()):
        if file not in listed:
            try:
                made = inventory.node_places(tree, file)
            except (SystemExit, OSError, subprocess.SubprocessError):
                raise Fail(f'{file} at the commit of run {run_id} cannot be listed (apps/web packages: --node-modules)')
            listed[file] = collections.defaultdict(list)
            for at, title in made:
                listed[file][at].append(title)
        there = listed[file].get(line, [])
        if len(there) != count:
            raise Fail(f'run {run_id}: {file}:{line} ran {count} tests and the source there makes {len(there)}')
        titles.update(there)
    return titles


def node_place(row, run_id):
    file, line = row[0], row[1]
    if not NODE_TEST.fullmatch(str(file)) or type(line) is not int or line <= 0:
        raise Fail(f'run {run_id}: a Node line names no repository test')
    return file, line


def dotted(name, run_id):
    if not DOTTED.fullmatch(str(name)):
        raise Fail(f'run {run_id}: a Python line holds something that is not a test id')
    return name


def some(names):
    names = sorted(names)
    return ', '.join(names[:3]) + (f' and {len(names) - 3} more' if len(names) > 3 else '')


def same_tests(context):
    before, ci, said = recorded_tests(context), checked_ci(context), []
    stages = list(dict.fromkeys([*ci.STAGES, *before['go_stages']]))
    for run_id in given_runs(context):
        finished, python, places = collections.defaultdict(list), {s: {} for s in inventory.PYTHON_SUITES}, {}
        twice = set()
        for job, record in stage_records(context, run_id):
            stage = record['stage']
            if 'exit_code' in record:
                finished[stage].append(record['exit_code'])
            if 'test_seconds' not in record:
                continue
            if stage in python:
                for test in record['test_seconds']:
                    if python[stage].setdefault(dotted(test, run_id), job) != job:
                        twice.add(test)
            else:
                for row in record['test_seconds']:
                    place = node_place(row, run_id)
                    jobs = places.setdefault(place, collections.Counter())
                    jobs[job] += 1
                    if len(jobs) > 1:
                        twice.add(f'{place[0]}:{place[1]}')
        wrong = [s for s in stages if finished[s] != [0]]
        if wrong:
            raise Fail(f'run {run_id}: not finished with exit code 0 in exactly one job: {", ".join(wrong)}')
        if twice:
            raise Fail(f'run {run_id}: in more than one job: {some(twice)}')
        added = replaced = 0
        for suite in inventory.PYTHON_SUITES:
            lost = set(before['python'][suite]) - set(python[suite])
            # A test that went with the code it tested names what checks that now. Anything else missing is a lost test.
            retired = {t: set(names) for t, names in before.get('replaced', {}).get(suite, {}).items() if t in lost}
            lost -= {t for t, names in retired.items() if names and names <= set(python[suite])}
            if lost:
                raise Fail(f'run {run_id}: {len(lost)} recorded {suite} tests did not run: {some(lost)}')
            new = set(python[suite]) - set(before['python'][suite])
            if new or retired:
                try:
                    present = set(inventory.python_tests(source_at(context, run_id), suite))
                except (SystemExit, subprocess.SubprocessError):
                    raise Fail(f'tests/{suite} at the commit of run {run_id} cannot be listed')
                if new - present:
                    raise Fail(f'run {run_id}: not in the source of its commit: {some(new - present)}')
                if present & set(retired):
                    raise Fail(f'run {run_id}: recorded as replaced, but still in the source: {some(present & set(retired))}')
                replaced += len(retired)
            added += len(new)
        ran = source_titles(context, run_id, {place: sum(jobs.values()) for place, jobs in places.items()})
        recorded = collections.Counter(title for titles in before['node'].values() for title in titles)
        lost = recorded - ran
        if lost:
            files = {file for file, titles in before['node'].items() if set(titles) & set(lost)}
            raise Fail(f'run {run_id}: {sum(lost.values())} recorded Node tests did not run, from {some(files)}')
        said.append(f'run {run_id}: {sum(map(len, python.values()))} Python and {sum(ran.values())} Node tests; added '
                    f'since: {added} Python, {sum((ran - recorded).values())} Node; replaced: {replaced}')
    return f'{"; ".join(said)}; every recorded test or its named replacements ran, {len(stages)} stages once each'


def workflow(context, path):
    try:
        out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))',
                              str(context.root/path)], capture_output=True, text=True, check=True, timeout=60).stdout
        document = dict(json.loads(out))
        dict(document['jobs'])
        return document
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        raise Fail(f'the {Path(path).stem.split("-")[0]} workflow is missing or unreadable')


def workflow_jobs(context, path=WORKFLOW):
    return workflow(context, path)['jobs']


def every_stage_once(context):
    ci = checked_ci(context)
    grouped = collections.Counter(stage for stages in ci.GROUPS.values() for stage in stages)
    wrong = [s for s in ci.STAGES if grouped[s] != 1] + [s for s in grouped if s not in ci.STAGES]
    if wrong:
        raise Fail(f'not in exactly one group: {", ".join(wrong)}')
    home = {stage: name for name, stages in ci.GROUPS.items() for stage in stages}
    if home.get('http-contract') is None or home.get('http-contract') != home.get('go-race'):
        raise Fail('http-contract is not in the group of go-race, whose observations it reads')
    run = collections.Counter()
    for name, job in workflow_jobs(context).items():
        for step in job['steps']:
            command = step.get('run', '')
            if 'scripts/dev/ci.py' not in command:
                continue
            given = re.fullmatch(r'python3 scripts/dev/ci\.py --group ("\$GROUP"|[a-z0-9-]+)', command.strip())
            if not given:
                raise Fail(f'job {report.safe(name)} runs ci.py without naming one group')
            if given[1] != '"$GROUP"':
                run[given[1]] += 1
                continue
            for shard in job['strategy']['matrix']['shard']:
                run[step['env']['GROUP'].replace('${{ matrix.shard }}', str(shard))] += 1
    wrong = [g for g in ci.GROUPS if run[g] != 1]
    if wrong or set(run) - set(ci.GROUPS):
        raise Fail(f'the workflow does not run each group in exactly one job: {some(wrong) or "it runs an unknown group"}')
    return f'{len(ci.STAGES)} stages, each in one of {len(ci.GROUPS)} groups; the workflow runs each group once'


def verify_is_strict(context):
    jobs = workflow_jobs(context)
    verify = jobs.pop('verify', None)
    if not verify or not jobs:
        raise Fail('the workflow has no verify job, or no group job')
    if sorted(verify.get('needs', [])) != sorted(jobs):
        raise Fail('verify does not need exactly the group jobs')
    if verify.get('if') != '${{ always() }}':
        raise Fail('verify does not always run')
    for name, job in [*jobs.items(), ('verify', verify)]:
        if any('continue-on-error' in part for part in (job, *job['steps'])):
            raise Fail(f'job {report.safe(name)} continues on error, so its failure reads as success')
    steps = [s for s in verify['steps'] if 'run' in s]
    if len(steps) != 1 or 'if' in steps[0] or steps[0].get('env') != {'NEEDS': '${{ toJSON(needs) }}'}:
        raise Fail('verify is not one unconditional step judging the needs context')

    def passed(results):
        needs = {job: dict(result=result, outputs={}) for job, result in results.items()}
        return subprocess.run(['bash', '-e', '-c', steps[0]['run']], cwd=context.root, capture_output=True, timeout=60,
                              env=dict(os.environ, NEEDS=json.dumps(needs), PYTHONDONTWRITEBYTECODE='1')).returncode == 0

    every = dict.fromkeys(jobs, 'success')
    if not passed(every):
        raise Fail('verify fails even when every group succeeded')
    for job in jobs:
        for result in ('failure', 'cancelled', 'skipped', '', None):
            results = {name: value for name, value in every.items() if name != job}
            if result is not None:
                results[job] = result
            if passed(results):
                said = 'missing' if result is None else result or 'empty'
                raise Fail(f'verify passes when {report.safe(job)} is {said}')
    return f'verify fails for each of {len(jobs)} jobs failed, cancelled, skipped, empty or missing; passes when all succeed'


def no_new_skips(context):
    before, ci, said = recorded_tests(context), checked_ci(context), []
    for run_id in given_runs(context):
        lists = collections.defaultdict(list)
        for _, record in stage_records(context, run_id):
            if 'test_seconds' in record:
                lists[record['stage']].append(record.get('skipped'))
        total, places = 0, collections.Counter()
        for stage in (*ci.UNITTEST_STAGES, *ci.TIMED_NODE_STAGES):
            if not lists[stage] or not all(isinstance(found, list) for found in lists[stage]):
                raise Fail(f'run {run_id}: {stage} recorded no list of skipped tests')
            skipped = [row for found in lists[stage] for row in found]
            total += len(skipped)
            if stage in ci.UNITTEST_STAGES:
                new = {dotted(test, run_id) for test in skipped} - set(before['skipped'][stage])
                if new:
                    raise Fail(f'run {run_id}: {stage} skips tests that ran before: {some(new)}')
            else:
                places.update(node_place(row, run_id) for row in skipped)
        allowed = collections.Counter(before['skipped']['node'])
        if places and (not allowed or source_titles(context, run_id, places) - allowed):
            raise Fail(f'run {run_id}: Node tests skip that ran before: {some(f"{f}:{n}" for f, n in places)}')
        said.append(f'run {run_id}: {total} skipped')
    return f'{"; ".join(said)}; none that ran before'


def within_budget(context):
    runs = given_runs(context)
    if len(runs) != 2:
        raise Fail('needs two runs, one --run each')
    commits, said = set(), []
    for run_id in runs:
        run, jobs = raw_run(context, run_id)
        if run['run_attempt'] != 1:
            raise Fail(f'run {run_id} did not pass on its first attempt')
        ran = [j for j in jobs if j['conclusion'] != 'skipped']
        verdict = [j for j in ran if j['name'] == report.VERDICT_JOB and j['conclusion'] == 'success']
        if len(verdict) != 1:
            raise Fail(f'run {run_id} has no successful verify job')
        seconds = seconds_between(min(j['started_at'] for j in ran), verdict[0]['completed_at'])
        if seconds > BUDGET_SECONDS:
            raise Fail(f'run {run_id} took {seconds} s, over {BUDGET_SECONDS} s')
        commits.add(run['head_sha'])
        said.append(f'{seconds} s')
    if len(commits) != 1:
        raise Fail('the two runs are on different commits')
    listed = report.list_runs(context.ask, 'foundation.yml')
    times = sorted(row['_'] for row in listed if row['id'] in runs)
    if len(times) != 2:
        raise Fail('the two runs are not both in the list of foundation.yml runs')
    between = [row['id'] for row in listed if row['id'] not in runs and times[0] <= row['_'] <= times[1]]
    if between:
        raise Fail(f'not consecutive: {len(between)} other runs were created between them')
    return f'{" and ".join(said)}, within {BUDGET_SECONDS} s; consecutive first attempts on one commit'


def phase2_arguments(parser):
    parser.add_argument('--run', type=int, action='append', required=True, help='a hosted foundation-checks run ID')
    parser.add_argument('--node-modules', type=Path, help='apps/web packages for listing tests (default: this checkout\'s)')


# ---------------------------------------------------------------- phase 3

PUBLISH_WORKFLOW = '.github/workflows/publish-images.yml'
PIN_COMMIT = 'Pin Maps images from publish-images run {}'
ALWAYS = ('gate', 'checks / verify', 'pins', 'cleanup')  # jobs of every publish, whatever it builds
REQUIRED_NEEDS = ('checks', 'gate')  # pins never run without these, not even when they are skipped
CONDITION = re.compile(r"\s+|&&|!=|==|!|\(|\)|'[^']*'|needs\.\*\.result|needs\.[A-Za-z_][\w-]*\.(?:result|outputs\.[A-Za-z_]\w*)"
                       r"|cancelled|contains|,")


def runs(job, results, outputs, cancelled=False):
    '''Whether GitHub runs a job with these results of the jobs it needs. Only what publish-images uses; anything else
    refuses, so a new shape of condition cannot be read as something it is not.'''
    unreadable = Fail('a job condition uses something this check cannot evaluate')
    needs = job.get('needs', [])
    needs = [needs] if isinstance(needs, str) else list(needs)
    if not set(needs) <= set(results):
        raise unreadable
    text = str(job.get('if', '')).strip()
    if text.startswith('${{') and text.endswith('}}'):
        text = text[3:-2].strip()
    tokens, at = [], 0
    while at < len(text):
        found = CONDITION.match(text, at)
        if not found:
            raise unreadable
        at = found.end()
        if not found[0].isspace():
            tokens.append(found[0])
    status = 'cancelled' in tokens
    success = all(results[name] == 'success' for name in needs)
    if not tokens:
        return success

    def take(expected=None):
        if not tokens or expected not in (None, tokens[0]):
            raise unreadable
        return tokens.pop(0)

    def primary():
        token = take()
        if token.startswith("'"):
            return token[1:-1]
        if token == 'cancelled':
            take('(')
            take(')')
            return cancelled
        if token == 'contains':
            take('(')
            take('needs.*.result')
            take(',')
            wanted = take()
            take(')')
            if not wanted.startswith("'"):
                raise unreadable
            return wanted[1:-1] in [results[name] for name in needs]
        parts = token.split('.')
        if len(parts) < 3 or parts[1] not in needs:
            raise unreadable
        return results[parts[1]] if parts[2] == 'result' else outputs.get(parts[1], {}).get(parts[3], '')

    def comparison():
        if tokens[:1] == ['!']:
            take()
            return not comparison()
        value = primary()
        if tokens[:1] not in (['=='], ['!=']):
            return value
        operator, other = take(), primary()
        if not (isinstance(value, str) and isinstance(other, str)):
            raise unreadable
        return (value.casefold() == other.casefold()) == (operator == '==')  # GitHub ignores case

    value = bool(comparison())
    while tokens:
        take('&&')
        value = bool(comparison()) and value
    return value and (status or success)


def git_bytes(context, *argv):
    return subprocess.run(['git', '-C', str(context.root), *argv], capture_output=True, check=True, timeout=60).stdout


def here(context, commit):
    if not pins.COMMIT.fullmatch(str(commit)):
        raise Fail('not a full commit')
    try:
        git_bytes(context, 'cat-file', '-e', f'{commit}^{{commit}}')
    except subprocess.CalledProcessError:
        raise Fail(f'commit {commit[:9]} is not here; fetch it')
    return commit


def committed(context, commit, path):
    try:
        return git_bytes(context, 'show', f'{commit}:{path}')
    except subprocess.CalledProcessError:
        raise Fail(f'commit {commit[:9]} has no {path}')


def fingerprints_at(context, commit):
    if commit not in context.fingerprints:
        here(context, commit)
        try:
            context.fingerprints[commit] = image_inputs.fingerprints(commit, context.root)
        except image_inputs.InputError as failure:
            raise Fail(f'the fingerprints of commit {commit[:9]} cannot be computed ({failure.code})')
    return context.fingerprints[commit]


def pin_at(context, commit, name):
    try:
        return pins.parse(name, committed(context, commit, f'deploy/pins/{name}.env').decode())
    except pins.PinError as failure:
        raise Fail(f'a pin at commit {commit[:9]} cannot be read ({failure})')


def images_config(context, commit):
    return json.loads(committed(context, commit, image_inputs.CONFIG))


def fingerprints_current(context):
    found, failures = pins.load(context.root/'deploy/pins')
    if failures:
        raise Fail('; '.join(failures))
    stale = [name for name, pin in found.items() if fingerprints_at(context, pin['commit']).get(name) != pin['inputs']]
    if stale:
        raise Fail(f'inputs differ from the fingerprint of the pin\'s own commit: {", ".join(stale)}')
    return f'{len(found)} pins hold the fingerprint of their own commit ({len({p["commit"] for p in found.values()})} commits)'


def given_run(context):
    if len(context.args.run) != 1 or context.args.run[0] <= 0:
        raise Fail('--run takes exactly one publish run ID')
    return context.args.run[0]


def should_build(context, run_id):
    '''(head commit, {image: its job names}) of what the run had to build, from the repository as the run saw it and not
    from the plan or the log the run itself wrote.'''
    run, jobs = raw_run(context, run_id)
    head = here(context, run['head_sha'])
    gate = [j for j in jobs if j['name'] == 'gate' and j['conclusion'] == 'success']
    if len(gate) != 1:
        raise Fail(f'run {run_id} has no successful gate job')
    decided = dt.datetime.fromisoformat(gate[0]['completed_at'])
    config, now = images_config(context, head), fingerprints_at(context, head)
    built = {}
    for name, entry in config['images'].items():
        pin = pin_at(context, head, name)
        age = decided - dt.datetime.fromisoformat(pin['built'])
        due = entry['system_packages'] and not dt.timedelta(0) <= age < dt.timedelta(days=config['refresh_days'])
        if now[name] == pin['inputs'] and not due:
            continue
        built[name] = (['gateway'] if 'commits' in entry else ['mirror'] if 'mirror' in entry else
                       [publish_plan.part(name, platform) for platform in entry['platforms']])
    return head, built


def only_changed_built(context):
    run_id = given_run(context)
    head, built = should_build(context, run_id)
    jobs = raw_run(context, run_id)[1]
    for name in ALWAYS:
        if [j['conclusion'] for j in jobs if j['name'] == name] != ['success']:
            raise Fail(f'run {run_id}: {name} did not succeed exactly once')
    expected = collections.Counter(job for names in built.values() for job in names)
    if any(job.startswith(f'{name}--') for name, names in built.items() if len(names) > 1 for job in names):
        expected['join'] = 1
    # The other `checks / ` jobs are the foundation checks, not builds; `checks / verify` above judges them.
    ran = [j for j in jobs if j['conclusion'] != 'skipped' and j['name'] not in ALWAYS
           and not j['name'].startswith(report.CALLED)]
    if any(j['conclusion'] != 'success' for j in ran):
        raise Fail(f'run {run_id}: a build job did not succeed')
    ran = collections.Counter(report.safe(j['name']) for j in ran)
    more, less = ran - expected, expected - ran
    if more:
        raise Fail(f'run {run_id} built more than its inputs and refresh explain: {some(more.elements())} (an image asked '
                   'for by hand or missing from the registry is also built)')
    if less:
        raise Fail(f'run {run_id} did not build: {some(less.elements())}')
    return f'run {run_id} built {", ".join(sorted(built)) or "no image"}, as its inputs and refresh require'


def unchanged_pins_untouched(context):
    run_id = given_run(context)
    head, built = should_build(context, run_id)
    since = raw_run(context, run_id)[0]['created_at']  # run_started_at is the latest attempt's, maybe after the pins
    rows = report.answer(context.ask, ['api', f'{report.API}/commits?sha=main&path=deploy/pins&since={since}&per_page=100'])
    if len(rows) >= 100:
        raise Fail('GitHub lists 100 commits of the pins since the run, so the list may be cut')
    title = PIN_COMMIT.format(run_id)
    mine = [row['sha'] for row in rows if row['commit']['message'].split('\n')[0] == title]
    if not built:
        if mine:
            raise Fail(f'run {run_id} had nothing to build but has {len(mine)} pin commits')
        return f'run {run_id} built no image and has no pin commit'
    if len(mine) != 1:
        raise Fail(f'run {run_id} has {len(mine)} pin commits, expected 1')
    commit = here(context, mine[0])
    changed = git_bytes(context, 'diff', '--name-only', '--no-renames', f'{commit}^', commit, '--',
                        'deploy/pins').decode().split()
    wanted = {f'deploy/pins/{name}.env' for name in built}
    if set(changed) != wanted:
        raise Fail(f'the pin commit changed {len(changed)} pin files, not exactly those of {some(built)}')
    for name in pins.IMAGES:
        path = f'deploy/pins/{name}.env'
        if name not in built:
            if committed(context, commit, path) != committed(context, head, path):
                raise Fail(f'{name} was not built, but its pin differs from the one the run started with')
            continue
        pin = pin_at(context, commit, name)
        if pin['commit'] != head:
            raise Fail(f'the new pin of {name} names another commit than the run built')
        if pin['inputs'] != fingerprints_at(context, head)[name]:
            raise Fail(f'the new pin of {name} holds other inputs than the commit the run built')
    return f'pin commit {commit[:9]} changed only {some(built)}; the other {len(pins.IMAGES) - len(built)} pins kept every byte'


def pins_skipped_unless_all_succeeded(context):
    jobs = workflow_jobs(context, PUBLISH_WORKFLOW)
    job = jobs.get('pins') or {}
    needs = job.get('needs', [])
    for name in REQUIRED_NEEDS:
        if name not in needs:
            raise Fail(f'the pins job does not need {name}')
    every = dict.fromkeys(needs, 'success')
    for name in needs:
        for result in ('failure', 'cancelled'):
            if runs(job, dict(every, **{name: result}), {}):
                raise Fail(f'the pins job runs when {report.safe(name)} is {result}')
    for name in REQUIRED_NEEDS:
        if runs(job, dict(every, **{name: 'skipped'}), {}):
            raise Fail(f'the pins job runs when {name} is skipped')
    others = [name for name in needs if name not in REQUIRED_NEEDS]
    for count in range(len(others) + 1):
        for skipped in itertools.combinations(others, count):
            if not runs(job, dict(every, **dict.fromkeys(skipped, 'skipped')), {}):
                raise Fail(f'the pins job does not run when the planned jobs succeed and {some(skipped) or "none"} are skipped')
    return len(needs)


def settle_writes_nothing(context, name, platforms):
    '''The real `publish_plan.py settle` on a copy, for one image planned alone. Returns how many answers were refused.'''
    with tempfile.TemporaryDirectory(prefix='pipeline-checks-') as raw:
        copy = Path(raw)
        for folder in ('scripts/deploy', 'config/deploy', 'deploy/pins'):
            shutil.copytree(context.root/folder, copy/folder, ignore=shutil.ignore_patterns('__pycache__'))
        folder, digests = copy/'deploy/pins', copy/'digests'
        digests.mkdir()

        def held():
            return {path.name: path.read_bytes() for path in sorted(folder.iterdir())}

        before = held()
        plan = dict(commit='c' * 40, built='2026-01-01T00:00:00Z', pins={n: (folder/f'{n}.env').read_text() for n in pins.IMAGES},
                    build={name: dict(reason='check', tag='c' * 40, source='MapsService@' + 'c' * 40, inputs='d' * 64,
                                      platforms=platforms)})
        (copy/'plan.json').write_text(json.dumps(plan))
        answers = [publish_plan.part(name, platform) for platform in platforms]
        answers += [f'{name}--index'] if len(platforms) > 1 else []

        def settle(given):
            for path in digests.iterdir():
                path.unlink()
            for answer, text in given.items():
                (digests/answer).write_text(text)
            return subprocess.run([sys.executable, str(copy/'scripts/deploy/publish_plan.py'), 'settle', '--plan',
                                   str(copy/'plan.json'), '--digests', str(digests)], capture_output=True, timeout=60,
                                  env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')).returncode

        full = {answer: f'sha256:{"a" * 64}\n' for answer in answers}
        code, after = settle(full), held()
        if code or [path for path in before if after.get(path) != before[path]] != [f'{name}.env'] or set(after) != set(before):
            raise Fail(f'settle with every answer of {name} did not change exactly its pin')
        for path, content in before.items():
            (folder/path).write_bytes(content)
        for answer in answers:
            for said, given in (('missing', {a: d for a, d in full.items() if a != answer}),
                                ('empty', dict(full, **{answer: '\n'}))):
                if settle(given) == 0:
                    raise Fail(f'settle succeeds with the answer {answer} {said}')
                if held() != before:
                    raise Fail(f'settle wrote a pin with the answer {answer} {said}')
        return 2 * len(answers)


def pins_fail_closed(context):
    needed = pins_skipped_unless_all_succeeded(context)
    config = json.loads((context.root/image_inputs.CONFIG).read_text())['images']
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        refused = sum(pool.map(lambda name: settle_writes_nothing(context, name, config[name]['platforms']), pins.IMAGES))
    return (f'pins is skipped when any of its {needed} needed jobs fails or is cancelled; settle refused {refused} missing or '
            f'empty answers over {len(pins.IMAGES)} images and wrote nothing')


def refresh_due(context):
    commit = git_bytes(context, 'rev-parse', 'HEAD').decode().strip()
    config, prints = images_config(context, commit), fingerprints_at(context, commit)
    system = {name for name, entry in config['images'].items() if entry['system_packages']}
    built = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
    due = built + dt.timedelta(days=config['refresh_days'])
    with tempfile.TemporaryDirectory(prefix='pipeline-checks-') as raw:
        for name in pins.IMAGES:
            values = dict(TAG=commit, DIGEST='sha256:' + 'a' * 64, SOURCE=f'MapsService@{commit}', COMMIT=commit,
                          INPUTS=prints[name], BUILT=built.strftime(publish_plan.TIME))
            (Path(raw)/f'{name}.env').write_text(''.join(f'{name.upper()}_{key}={value}\n' for key, value in values.items()))

        def planned(now):
            plan = publish_plan.decide(commit, exists=lambda *_: True, now=now, root=context.root, pins_dir=Path(raw))
            return set(plan['build'])

        early, late = planned(due - dt.timedelta(seconds=1)), planned(due)
    if early:
        raise Fail(f'one second before {config["refresh_days"]} days these are already planned: {some(early)}')
    if late != system:
        raise Fail(f'at {config["refresh_days"]} days the plan is not exactly the images with system packages: '
                   f'{some(late ^ system)} differ')
    return f'nothing one second before {config["refresh_days"]} days; {len(system)} images with system packages at it'


def phase3_arguments(parser):
    parser.add_argument('--run', type=int, action='append', required=True, help='a hosted publish-images run ID')


# ---------------------------------------------------------------- phase 4

# validation.md also lists scan_reported. It is left out: the vulnerability scan is on hold by the user's decision.
CALLED_CHECKS = './' + WORKFLOW
PINS_BUDGET_SECONDS = 300
DEPLOY_GAP_SECONDS = 30
CLOCK_SKEW_SECONDS = 5  # the deploy receipt's time is this Mac's, the end of `pins` GitHub's
RECORDED_RUN = 700  # the run ID ship.follow is given over the recorded job lists
PASSING_COMMIT = 'a' * 40


def read_only(permissions):
    if isinstance(permissions, dict):
        return all(value in ('read', 'none') for value in permissions.values())
    return permissions == 'read-all'


def pins_need_everything(context):
    document = workflow(context, PUBLISH_WORKFLOW)
    jobs = document['jobs']
    if (jobs.get('checks') or {}).get('uses') != CALLED_CHECKS:
        raise Fail('the checks job does not call the foundation checks')
    needs = (jobs.get('pins') or {}).get('needs', [])
    missing = set(jobs) - set(needs) - {'pins', 'cleanup'}
    if missing:
        raise Fail(f'the pins job does not need {some(report.safe(name) for name in missing)}')
    pins_skipped_unless_all_succeeded(context)  # being needed is not enough: its result must also be asked for
    top = document.get('permissions')
    if not read_only(top):
        raise Fail('the workflow does not give its jobs read permissions only')
    writers = [report.safe(name) for name, job in jobs.items() if not read_only(job.get('permissions', top))]
    if writers != ['pins']:
        raise Fail(f'only pins may have a write permission, and these have one: {some(writers) or "none"}')
    return f'pins needs checks and all {len(needs) - 1} other jobs before it; only pins can write'


def exact_commit(context):
    gate = workflow_jobs(context, PUBLISH_WORKFLOW).get('gate') or {}
    found = [step for step in gate.get('steps', []) if (step.get('env') or {}).get('COMMIT') == '${{ inputs.commit }}']
    if len(found) != 1 or 'run' not in found[0]:
        raise Fail('the gate job has no one script that is given the commit input')
    if 'if' in found[0] or 'continue-on-error' in found[0] or 'continue-on-error' in gate:
        raise Fail('the commit check of the gate job can be passed over')

    def passed(commit, ref='refs/heads/main'):
        env = dict(os.environ, COMMIT=commit, GITHUB_SHA=PASSING_COMMIT, GITHUB_REF=ref)
        return subprocess.run(['bash', '-e', '-c', found[0]['run']], cwd=context.root, env=env, capture_output=True,
                              timeout=60).returncode == 0

    if not passed(PASSING_COMMIT):
        raise Fail('the gate refuses the commit of its own run on main')
    for what, given in (('another commit', ('b' * 40,)), ('a short commit', (PASSING_COMMIT[:9],)),
                        ('an empty commit', ('',)), ('another branch', (PASSING_COMMIT, 'refs/heads/other'))):
        if passed(*given):
            raise Fail(f'the gate passes with {what}')
    return 'the gate passes only for the commit of its run on main, not another, short or empty one or another branch'


def followed(context, name):
    """ship.follow of the checkout under test over the recorded job list `name`, on a clock that only its sleeps move.
    Returns (jobs, offset of a job's time, seconds it took, its answer, its failure, poll, cancel times)."""
    ship = checked_module(context, 'scripts/deploy/ship.py', 'ship_checked')
    jobs = json.loads((context.fixtures/f'{name}.json').read_text())['jobs']
    start = min(dt.datetime.fromisoformat(job['startedAt']) for job in jobs)

    def offset(stamp):
        return (dt.datetime.fromisoformat(stamp) - start).total_seconds()

    now, cancelled = [0.0], []

    def view():
        """What `gh run view` says now: the jobs that have started, those still running without a conclusion."""
        seen = []
        for job in jobs:
            if offset(job['startedAt']) > now[0]:
                continue
            done = offset(job['completedAt']) <= now[0]
            seen.append(job if done else dict(job, status='in_progress', conclusion='', completedAt=None))
        over = len(seen) == len(jobs) and all(job['status'] == 'completed' for job in seen)
        failed = any(job['conclusion'] == 'failure' for job in jobs)
        return dict(status='completed' if over else 'in_progress', jobs=seen,
                    conclusion=('failure' if failed else 'success') if over else '')

    def command(argv, check=True):
        if argv[:4] == ['gh', 'run', 'view', str(RECORDED_RUN)]:
            return json.dumps(view())
        if argv == ['gh', 'run', 'cancel', str(RECORDED_RUN)]:
            cancelled.append(now[0])
            return ''
        raise Fail('follow ran a command other than viewing or cancelling its run')

    def sleep(seconds):
        now[0] += seconds
        if now[0] > 24 * 3600:
            raise Fail('follow never ends')

    ship.run = command
    try:
        answer, failure = ship.follow(RECORDED_RUN, sleep=sleep, clock=lambda: now[0]), None
    except ship.Failed as stopped:
        answer, failure = None, stopped
    return jobs, offset, now[0], answer, failure, ship.POLL, cancelled


def first_failure_stops(context):
    jobs, offset, took, _, failure, poll, cancelled = followed(context, 'follow_failed')
    first = min((job for job in jobs if job['conclusion'] == 'failure'), key=lambda job: offset(job['completedAt']))
    failed_at = offset(first['completedAt'])
    if not failure or failure.kind != 'publish_images_failed':
        raise Fail('follow does not fail the publish when a job fails')
    if not failed_at <= took <= failed_at + poll:
        raise Fail(f'follow ended {took - failed_at:.0f} s after the first failed job, over one poll of {poll} s')
    if f'{first["name"]} in run' not in str(failure):
        raise Fail('follow does not name the first failed job')
    if len(cancelled) != 1:
        raise Fail(f'follow cancelled the run {len(cancelled)} times, not once')
    said = f'the first failed job is named and the run cancelled {took - failed_at:.0f} s after it'

    jobs, offset, took, answer, failure, poll, cancelled = followed(context, 'follow_passed')
    pinned_at = offset(next(job for job in jobs if job['name'] == 'pins')['completedAt'])
    if failure or answer != RECORDED_RUN or cancelled:
        raise Fail('follow does not go on with the run when pins succeeded')
    if not pinned_at <= took <= pinned_at + poll:
        raise Fail(f'follow went on {took - pinned_at:.0f} s after pins succeeded, over one poll of {poll} s')
    return f'{said}; it goes on {took - pinned_at:.0f} s after pins, while cleanup still runs'


def pins_job(context, run_id):
    """The `pins` job of the run's latest attempt, succeeded. The run itself may still be at its cleanup."""
    jobs = report.answer(context.ask, ['api', f'{report.API}/actions/runs/{run_id}/jobs?per_page=100'])['jobs']
    found = [job for job in jobs if job['name'] == 'pins' and job['conclusion'] == 'success']
    if len(found) != 1:
        raise Fail(f'run {run_id} has no successful pins job')
    return found[0]


def deploy_after_pins(context):
    run_id, ship = given_run(context), context.ship
    if ship['skip_publish']:
        raise Fail('that ship published nothing')
    if next((s['run_id'] for s in ship['stages'] if s['name'] == 'publish'), None) != run_id:
        raise Fail('--run is not the publish run of that ship')
    deploy = context.deploy
    gap = seconds_between(pins_job(context, run_id)['completed_at'], deploy['started'])
    if gap < -CLOCK_SKEW_SECONDS:
        raise Fail(f'the deploy started {-gap} s before pins ended')
    if gap > DEPLOY_GAP_SECONDS:
        raise Fail(f'the deploy started {gap} s after pins ended, over {DEPLOY_GAP_SECONDS} s')
    return f'the deploy started {gap} s after pins ended'


def within_budget_pins(context):
    run_id = given_run(context)
    run = report.answer(context.ask, ['api', f'{report.API}/actions/runs/{run_id}'])
    attempt = run['run_attempt']
    if attempt != 1:
        raise Fail(f'run {run_id} was run again, so it is no first attempt')
    seconds = seconds_between(run['created_at'], pins_job(context, run_id)['completed_at'])
    if seconds > PINS_BUDGET_SECONDS:
        raise Fail(f'run {run_id} took {seconds} s to the end of pins, over {PINS_BUDGET_SECONDS} s')
    return f'{seconds} s from the creation of run {run_id} to the end of pins, first attempt'


within_budget_pins.__name__ = 'within_budget'  # the printed name; phase 2 holds the function of that name


def private_again(context):
    if not context.args.window:
        raise Fail('no window receipt given')
    window = load(context.args.window, lambda path: json.loads(path.read_text()), 'window')
    if not isinstance(window, dict) or (window.get('schema_version'), window.get('kind')) != (1, 'window'):
        raise Fail('that is not a window receipt')
    if window.get('confirmed_private') is not True or not window.get('closed'):
        raise Fail('the window receipt has no time read back as private')
    opened, closed = report.when(window.get('opened')), report.when(window['closed'])
    if not opened <= context.ship['_'] <= closed:
        raise Fail('that window does not belong to the ship: the ship did not start while it was open')
    return f'read back as private {int((closed - opened).total_seconds())} s after the window opened'


def phase4_arguments(parser):
    parser.add_argument('--run', type=int, action='append', required=True, help="the ship's publish-images run ID")
    parser.add_argument('--evidence', type=Path, default=ROOT/report.EVIDENCE, help='the folder holding stack/ and ship/')
    parser.add_argument('--ship', type=Path, help='a ship receipt (default: the newest passed publishing one)')
    parser.add_argument('--deploy', type=Path, help='a deploy receipt (default: the one belonging to that ship)')
    parser.add_argument('--window', type=Path, help='the window receipt of that ship (ship_public.py)')


# ---------------------------------------------------------------- phase 5

PLAN5 = 'docs/implementation-plan/FasterPipeline/Phase5_DeployOnlyWhatChanged'
COMPOSE_FILES = ('compose.production.json', 'compose.cloudflare.json')
CONTAINER = re.compile(r'/maps-staging-([a-z0-9-]+)-1')
INSTALLER = 'secrets-init'  # copies the secrets and exits on every rollout: nothing follows it, and it has no mounts check
BUDGETS_MS = {'app-only': 150_000, 'no-change': 60_000}


def compose_services(context):
    '''service -> dict(image, after: the services it follows). Read here from the compose files, not through
    service_inputs, which decided the restarts these checks judge.'''
    found = {}
    for file in COMPOSE_FILES:
        for name, spec in json.loads((context.root/'deploy'/file).read_text())['services'].items():
            held = found.setdefault(name, dict(image='', after=set()))
            held['image'] = spec.get('image') or held['image']
            held['after'].update(spec.get('depends_on') or {})
            for value in (spec.get('environment') or {}).values():
                held['after'].update(re.findall(r'//(?:[^/@\s]*@)?([A-Za-z0-9_.-]+)', str(value or '')))
    for name, held in found.items():
        held['after'] = held['after'] & set(found) - {name, INSTALLER}
    return found


def field(document, name, kind):
    value = document.get(name)
    if type(value) is not kind:
        raise Fail(f'no usable {name}')
    return value


def container_ids(document, name, services):
    '''{service: container ID}'''
    found = {}
    for container, held in field(document, name, dict).items():
        match = CONTAINER.fullmatch(container)
        if not match or match[1] not in services or not isinstance(held, str) or not held:
            raise Fail(f'{name} holds something that is not a container of a compose service')
        found[match[1]] = held
    return found


def labels(document, name, services):
    '''{service: dict(now, started)}: the inputs it needs, and those in the label it was started with.'''
    rows = field(document, name, dict)
    if set(rows) != set(services):
        raise Fail(f'{name} does not hold exactly the compose services')
    for row in rows.values():
        if not (isinstance(row, dict) and isinstance(row.get('now'), dict) and 'definition' in row['now']
                and isinstance(row.get('started', False), (dict, type(None)))):
            raise Fail(f'{name} has a service without its inputs')
    return rows


def rollout(document, services):
    '''What the deploy found and did. `changes` is service -> its own inputs that differ between the label it ran with
    and what the deploy needed. Of `after:*` only what was stale before the deploy counts: who follows a restart made by it
    is worked out from the compose files.'''
    before = container_ids(document, 'containers_before', services)
    after = container_ids(document, 'containers_after', services)
    if set(after) != set(services):
        raise Fail(f'containers_after lacks {some(set(services) - set(after))}')
    ran, needs = labels(document, 'inputs_before', services), labels(document, 'inputs_after', services)
    changes = {}
    for name in services:
        started, now = ran[name]['started'], needs[name]['now']
        keys = ({'no_label'} if name not in before or not started else
                {key for key in {*started, *now} if not key.startswith('after:') and started.get(key) != now.get(key)}
                # A container it follows was already replaced before this deploy, by hand or by a rollout that stopped.
                | {key for key in started if key.startswith('after:')
                   and started[key] != before.get(key.removeprefix('after:'), 'absent')[:12]})
        if keys:
            changes[name] = keys
    moved = {name for name in services if before.get(name) != after[name]}
    return types.SimpleNamespace(before=before, after=after, needs=needs, changes=changes, moved=moved)


def deploy_kind(document, services, found):
    '''no-change, app-only or other, from what changed: nothing a receipt says about itself names its kind.'''
    stages = field(document, 'stages', dict)
    if not found.changes and not found.moved and all(stages.get(n) == 'reused' for n in ('configure', 'pull', 'up')):
        return 'no-change'
    if found.changes and all(keys == {'definition'} and re.match(r'\$\{MAPS_APP_IMAGE[:}]', services[name]['image'])
                             for name, keys in found.changes.items()):
        return 'app-only'
    return 'other'


def each_receipt(context, judge):
    '''[(file name, judge(document))] over every receipt; whatever one lacks is refused under its name.'''
    found = []
    for name, document in context.receipts:
        try:
            found.append((name, judge(document)))
        except Fail as failure:
            raise Fail(f'{name}: {failure}')
        except (KeyError, TypeError, ValueError, AttributeError):
            raise Fail(f'{name}: lacks a field this check needs')
    return found


def restarts_match(context):
    services = compose_services(context)

    def judge(document):
        found = rollout(document, services)
        must = set(found.changes)
        while more := {n for n in services if n not in must and services[n]['after'] & must}:
            must |= more
        if found.moved != must:
            raise Fail(f'restarted but should not: {some(found.moved - must) or "none"}; '
                       f'should have and did not: {some(must - found.moved) or "none"}')
        if field(document, 'recreated', list) != sorted(f'/maps-staging-{name}-1' for name in found.moved):
            raise Fail('recreated differs from the containers whose ID changed')
        if set(field(document, 'restart_reasons', dict)) != found.moved:
            raise Fail('restart_reasons names other services than the containers whose ID changed')
        behind = [name for name, row in found.needs.items() if row['started'] != row['now']]
        if behind:
            raise Fail(f'after the deploy the label is not what is needed now: {some(behind)}')
        return ', '.join(sorted(found.moved)) or 'nothing'

    return '; '.join(f'{name} restarted {said}' for name, said in each_receipt(context, judge)) + ', as the inputs require'


def mounts_are_current(context):
    wanted = sorted(set(compose_services(context)) - {INSTALLER})

    def judge(document):
        held = field(document, 'checks', dict)
        bad = [name for name in wanted if held.get(f'mounts:{name}') is not True]
        if bad:
            raise Fail(f'no passing mounts check for {some(bad)}')
        if field(document, 'mounts_differ', dict):
            raise Fail('mounts_differ is not empty')

    return f'{len(each_receipt(context, judge))} receipts: all {len(wanted)} services see the deployed files'


def database_kept(context):
    services = compose_services(context)

    def judge(document):
        found = rollout(document, services)
        if 'database' not in found.changes and found.before.get('database') != found.after['database']:
            raise Fail('the database was replaced though its own inputs did not change')
        if deploy_kind(document, services, found) != 'app-only':
            return False
        if document['stages'].get('up') != 'done':
            raise Fail('an app-only deploy whose up stage is not done')
        if field(document, 'checks', dict).get('migrations_applied') is not True:
            raise Fail('an app-only deploy without migrations_applied')
        return True

    app = [name for name, app_only in each_receipt(context, judge) if app_only]
    if not app:
        raise Fail('no app-only deploy among the receipts')
    return f'same database container, up done and migrations applied in the app-only {", ".join(app)}'


def same_checks(context):
    try:
        baseline = json.loads((context.root/PLAN5/'deploy-before.json').read_text())['checks']
        if not baseline or not all(isinstance(name, str) for name in baseline):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise Fail('deploy-before.json is missing or unreadable')
    services = compose_services(context)
    known = {*baseline, 'migrations_applied', *(f'{kind}:{name}' for kind in ('inputs', 'mounts') for name in services)}

    def judge(document):
        held = field(document, 'checks', dict)
        missing = set(baseline) - set(held)
        if missing:
            raise Fail(f'{len(missing)} checks of the baseline deploy are missing: {some(missing)}')
        failing = [name for name, value in held.items() if value is not True]
        if failing:
            named = [name for name in failing if name in known]
            raise Fail(f'{len(failing)} checks did not pass: {some(named) or "none that this repository names"}')

    return f'{len(each_receipt(context, judge))} receipts have all {len(baseline)} baseline checks, and every check passed'


def one_secrets_pass(context):
    def judge(document):
        for name in ('secrets_passes', 'ca_key_copies'):
            if field(document, name, int) != 1:
                raise Fail(f'{name} is not 1')
        searched = field(document, 'beside_ms', dict).get('ca_key_search')
        if type(searched) is not int or searched < 0:
            raise Fail('the CA key search has no time beside the pull')
        parts = field(document, 'stage_ms', dict)
        missing = [p for p in ('secrets_vault', 'secrets_certificates', 'ca_key_search_wait') if p not in parts]
        if missing:
            raise Fail(f'stage_ms lacks {", ".join(missing)}')
        if 'up_secrets' in parts:
            raise Fail('up made its own secrets pass (up_secrets)')

    return f'{len(each_receipt(context, judge))} receipts: one secrets pass, one CA key copy, searched beside the pull'


def within_budget_ms(context):
    services = compose_services(context)

    def judge(document):
        explained(document)
        return deploy_kind(document, services, rollout(document, services)), document['elapsed_ms']

    found = each_receipt(context, judge)
    over = [f'{name} ({kind}) took {ms} ms, over {BUDGETS_MS[kind]} ms' for name, (kind, ms) in found
            if kind in BUDGETS_MS and ms > BUDGETS_MS[kind]]
    if over:
        raise Fail('; '.join(over))
    missing = [kind for kind in BUDGETS_MS if kind not in [held for _, (held, _) in found]]
    if missing:
        raise Fail(f'no {" and no ".join(missing)} deploy among the receipts')
    return '; '.join(f'{name} {kind} {ms} ms' for name, (kind, ms) in found)


within_budget_ms.__name__ = 'within_budget'  # the printed name; phase 2 holds the function of that name


def phase5_arguments(parser):
    parser.add_argument('--receipt', type=Path, action='append', required=True, help='a deploy receipt of stack.py deploy')


# ---------------------------------------------------------------- phase 6

PLAN6 = 'docs/implementation-plan/FasterPipeline/Phase6_FewerFailedShips'
PREFLIGHT_BUDGET_SECONDS = 75
PREFLIGHT_RUNS = 5
MARK_GH = '''#!/bin/sh
echo "$*" >> "{log}"
'''
# What a scratch repository's foundation test writes while it runs: its process and the folder it runs in.
SEEN = "Path(os.environ['PREFLIGHT_MARKER']).write_text(f'{os.getpid()}\\n{os.getcwd()}\\n')"


def scratch_tests(context, name):
    '''A test module of the checkout under test, imported for its scratch repositories.'''
    folder = context.root/'tests/deploy'
    if not (folder/f'{name}.py').is_file():
        raise Fail(f'tests/deploy/{name}.py is missing')
    sys.path.insert(0, str(folder))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(str(folder))


@contextlib.contextmanager
def preflight_box(context):
    '''One scratch repository of test_preflight.py, with what that test patches, removed afterwards.'''
    box = scratch_tests(context, 'test_preflight').Scratch()
    try:
        box.setUp()
        yield box
    finally:
        box.doCleanups()


def shipped(context, box, sha):
    '''(how ship() of the scratch repository ended, the gh commands it or anything it started made). `gh` on PATH is a
    recorder, so a call by any route is seen.'''
    ship = scratch_tests(context, 'test_preflight').ship
    remote_repo, tools, log = box.tmp/'origin.git', box.tmp/'bin', box.tmp/'gh.log'
    subprocess.run(['git', 'init', '--quiet', '--bare', str(remote_repo)], check=True, capture_output=True)
    box.git('remote', 'add', 'origin', str(remote_repo))
    box.git('push', '--quiet', 'origin', 'HEAD:main')
    tools.mkdir()
    (tools/'gh').write_text(MARK_GH.format(log=log))
    (tools/'gh').chmod(0o755)
    said = io.StringIO()
    with mock.patch.dict(os.environ, PATH=f"{tools}{os.pathsep}{os.environ['PATH']}"), \
            mock.patch.object(ship, 'ROOT', box.repo), mock.patch.object(ship, 'nothing_to_ship', return_value=None), \
            mock.patch.object(ship, 'refuse_measurement'), contextlib.redirect_stderr(said), \
            contextlib.redirect_stdout(said):
        try:
            ship.ship(skip_publish=False)
            ended = 'passed'
        except ship.Failed as failure:
            ended = failure.kind
    calls = log.read_text().splitlines() if log.exists() else []
    return ended, calls, said.getvalue()


def judge_catches(observed):
    '''observed: {case: (how the ship ended, gh calls, what it printed)}. `clean` proves that a gh call is seen.'''
    ended, calls, _ = observed['clean']
    if not any(call.startswith('workflow run') for call in calls):
        raise Fail('a ship of a clean commit made no gh call that was seen, so "none" would show nothing')
    for case, check in (('forbidden file', 'repository-guard'), ('failing foundation test', 'foundation'),
                        ('test that reads an ignored file', 'foundation')):
        ended, calls, said = observed[case]
        if ended != 'preflight_failed' or f'preflight failed: {check} (check_failed)' not in said:
            raise Fail(f'{case}: the ship was not stopped by the {check} check of the preflight')
        if calls:
            raise Fail(f'{case}: {len(calls)} gh calls were made')
    return ('a forbidden file, a failing foundation test and a test reading an ignored file each stopped the ship with '
            'no gh call; a clean commit reached the dispatch')


def preflight_catches(context):
    tests = scratch_tests(context, 'test_preflight')
    cases = {'clean': {}, 'forbidden file': {'deploy/made.pem': 'x'},
             'failing foundation test': {'tests/foundation/test_made.py': tests.test_file('self.fail()')},
             'test that reads an ignored file': {'tests/foundation/test_made.py':
                                                 tests.test_file("Path('ignored.json').read_text()")}}
    observed = {}
    for case, files in cases.items():
        with preflight_box(context) as box:
            box.repo.mkdir()
            (box.repo/'ignored.json').write_text('{}')  # in the working folder of every case, never committed
            observed[case] = shipped(context, box, box.commit(files))
    return judge_catches(observed)


def preflight_record(path):
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        raise Fail(f'--record {report.safe(path.name)} is missing or unreadable')
    return record


def judge_records(records, known):
    '''The median of five whole preflight runs of one commit. `known(commit)` raises when it is not a real commit.'''
    if len(records) != PREFLIGHT_RUNS:
        raise Fail(f'{len(records)} preflight records given, {PREFLIGHT_RUNS} are needed')
    for record in records:
        seconds, whole = (record.get('seconds'), record.get('elapsed_seconds')) if isinstance(record, dict) else (0, 0)
        if (not isinstance(record, dict) or record.get('kind') != 'preflight' or record.get('passed') is not True
                or not isinstance(seconds, dict) or set(seconds) != set(preflight.CHECKS)):
            raise Fail('a record is not one of a passed preflight with all its checks')
        if type(whole) not in (int, float) or whole < max(seconds.values()) or whole <= 0:
            raise Fail('a record has no usable elapsed_seconds (made before preflight.py recorded it)')
    if len({record.get('commit') for record in records}) != 1:
        raise Fail('the records are of different commits')
    if len({record.get('finished') for record in records}) != PREFLIGHT_RUNS:
        raise Fail('the same run is given more than once')
    commit = known(records[0]['commit'])
    times = sorted(record['elapsed_seconds'] for record in records)
    median = statistics.median(times)
    said = f'{PREFLIGHT_RUNS} runs on {commit[:9]}: {", ".join(f"{t:g}" for t in times)} s, median {median:g} s'
    if median > PREFLIGHT_BUDGET_SECONDS:
        raise Fail(f'{said}, over {PREFLIGHT_BUDGET_SECONDS} s')
    return f'{said}, within {PREFLIGHT_BUDGET_SECONDS} s'


def measured(context, ref):
    '''Five fresh preflights of `ref`, each recorded in a folder of its own, so none reuses an earlier pass.'''
    try:
        commit = git_bytes(context, 'rev-parse', '--verify', f'{ref}^{{commit}}').decode().strip()
    except subprocess.CalledProcessError:
        raise Fail('--measure names no commit')
    records = []
    for number in range(1, PREFLIGHT_RUNS + 1):
        folder = Path(tempfile.mkdtemp(prefix='pipeline-checks-preflight-'))
        with mock.patch.object(preflight, 'RECORDS', folder):
            if not preflight.preflight(commit):
                raise Fail(f'preflight run {number} of {PREFLIGHT_RUNS} failed; its logs are in {folder}')
            records.append(json.loads(preflight.record_path(commit).read_text()))
        shutil.rmtree(folder)
    return records


def preflight_quick(context):
    if context.args.record and context.args.measure:
        raise Fail('give --record or --measure, not both')
    if context.args.record:
        records = [preflight_record(path) for path in context.args.record]
    elif context.args.measure:
        records = measured(context, context.args.measure)
    else:
        raise Fail(f'no --record given ({PREFLIGHT_RUNS} preflight records of one commit), nor --measure')
    return judge_records(records, lambda commit: here(context, commit))


def alive(pid):
    '''Still there after 10 s, far less than the check sleeps. A killed process answers until launchd has cleared it, some 20 ms.'''
    end = time.monotonic() + 10
    while time.monotonic() < end:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        time.sleep(0.05)
    return True


def judge_cleanup(observed, signals):
    '''observed: {case: dict(ran_in (the folder the checks ran in, or None), outside (it was not the repository itself),
    left [copies still there], running (a check outlived it), expected (it ended as it should))}.'''
    wanted = ['success', 'failure', *signals]
    if sorted(observed) != sorted(wanted):
        raise Fail(f'not every case ran: {", ".join(sorted(observed))}')
    for case in wanted:
        found = observed[case]
        if not (found['ran_in'] and found['outside']):
            raise Fail(f'{case}: no check was seen to run in a temporary copy, so nothing shows that one was removed')
        if not found['expected']:
            raise Fail(f'{case}: the preflight did not end as that case ends')
        if found['left'] or found['running']:
            raise Fail(f'{case}: left {len(found["left"])} copies' + (' and a running check' if found['running'] else ''))
    return f'no copy and no check left after {", ".join(wanted)}'


def observe_cleanup(context, case):
    tests = scratch_tests(context, 'test_preflight')
    with preflight_box(context) as box:
        def seen():
            text = box.marker.read_text() if box.marker.exists() else ''
            return text.split('\n') if text.count('\n') == 2 else None

        interrupted = case not in ('success', 'failure')
        body = SEEN + {'success': '', 'failure': '\nself.fail()'}.get(case, '\ntime.sleep(60)')
        sha = box.commit({'tests/foundation/test_made.py': tests.test_file(body)})
        running = False
        if not interrupted:
            with contextlib.redirect_stderr(io.StringIO()):
                expected = preflight.preflight(sha) is (case == 'success')
            marked = seen()
        else:
            number = getattr(signal, case)
            process = subprocess.Popen(
                [sys.executable, '-c', tests.DRIVER, str(context.root/'scripts/deploy'), str(box.repo), sha, 'preflight'],
                env=dict(os.environ, TMPDIR=str(box.work)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                end = time.monotonic() + 60
                while not seen() and process.poll() is None and time.monotonic() < end:
                    time.sleep(0.05)
                marked = seen()
                process.send_signal(number)
                expected = process.wait(timeout=60) == -number
            finally:
                if process.poll() is None:
                    process.kill()
            running = bool(marked) and alive(int(marked[0]))
        folder = Path(marked[1]) if marked else None
        left = [str(path) for path in box.work.glob('maps-preflight-*/*')]
        if folder and folder.exists() and folder != box.repo:
            left.append(str(folder))
        return dict(ran_in=folder, outside=bool(folder) and folder != box.repo, left=left, running=running,
                    expected=expected)


def preflight_cleans_up(context):
    signals = [number.name for number in preflight.SIGNALS]
    return judge_cleanup({case: observe_cleanup(context, case) for case in ('success', 'failure', *signals)}, signals)


def judge_ships(observed):
    '''observed: {case: dict(ended ('nothing', 'went on' or an error), stages, dispatched, deployed)}.'''
    documents, served = observed['documents'], observed['served']
    if documents['dispatched'] or documents['deployed']:
        raise Fail('a commit of documents only was dispatched or deployed')
    if documents['ended'] != 'nothing' or documents['stages'] != ['fetch', 'plan']:
        raise Fail(f'a commit of documents only did not end after the plan: {", ".join(documents["stages"])}')
    if served['ended'] == 'nothing' or not (served['dispatched'] or served['deployed']):
        raise Fail('a commit of one served file ended with no dispatch and no deploy')
    return 'a commit of documents ended after the plan with no dispatch or deploy; one served file went on to the dispatch'


def ship_over(context, box, sha):
    '''ship() of one commit of test_ship_plan.py's scratch repository: the real plan, everything that changes faked.'''
    ship = scratch_tests(context, 'test_ship_plan').ship
    commands, deployed, receipt = [], [], ship.Receipt(False)

    def command(argv, check=True):
        commands.append(argv)
        if argv[0] == 'gh':
            raise ship.Failed('command_failed', 'observed')
        return ''

    with mock.patch.object(ship, 'run', command), mock.patch.object(ship, 'full_sha', return_value=sha), \
            mock.patch.object(ship, 'refuse_measurement'), mock.patch.object(ship.ship_plan, 'plan', box.plan), \
            mock.patch.object(ship.preflight, 'preflight', return_value=True), \
            mock.patch.object(ship, 'deploy', lambda: deployed.append(sha)), \
            mock.patch.object(ship, 'subprocess', types.SimpleNamespace(
                run=lambda *a, **k: types.SimpleNamespace(returncode=0), Popen=None)), \
            contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        try:
            ship.ship(False, receipt)
            ended = 'nothing' if receipt.nothing_to_ship else 'went on'
        except ship.Failed as failure:
            ended = failure.kind
    return dict(ended=ended, stages=[s['name'] for s in receipt.stages],
                dispatched=any(argv[:3] == ['gh', 'workflow', 'run'] for argv in commands), deployed=bool(deployed))


def nothing_to_ship(context):
    tests = scratch_tests(context, 'test_ship_plan')
    with tempfile.TemporaryDirectory(prefix='pipeline-checks-') as folder:
        box = tests.Scratch(Path(folder).resolve())
        box.plan(box.base, FAKE_RECORD='1')  # what the made-up server holds is the base commit
        commits = dict(documents=box.change('docs/made.md', 'words\n'),
                       served=box.change('deploy/Caddyfile.cloudflare', '# changed\n'))
        return judge_ships({case: ship_over(context, box, sha) for case, sha in commits.items()})


def verdict_record(path, option):
    if path is None:
        raise Fail(f'no {option} given: a record of mutation_verdicts.py collect')
    try:
        record = json.loads(path.read_text())
        if not record or not all(isinstance(row['sha256'], str) and isinstance(row['verdicts'], dict) and row['verdicts']
                                 for row in record.values()):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise Fail(f'the {option} record is missing or unreadable')
    return record


def same_verdicts(context):
    after = verdict_record(context.args.after, '--after')
    before = verdict_record(context.args.before or context.root/PLAN6/'verdicts-before.json', '--before')
    current = {str(path.relative_to(context.root)): path for path in mutation_verdicts.specs(context.root)}
    defects = {f"{name}:{entry['name']}" for name, path in current.items() for entry in json.loads(path.read_text())}
    allowed = sorted(set(context.args.allow_missing))
    if set(allowed) - defects:
        raise Fail(f'--allow-missing names no defect: {", ".join(sorted(set(allowed) - defects))}')
    gone = {f'{name}:{defect}' for name, row in before.items() for defect in row['verdicts']} - defects
    if gone:
        raise Fail(f'{len(gone)} defects of the recorded run are no longer in a spec: {some(gone)}')
    outdated = [name for name, row in after.items()
             if name not in current or row['sha256'] != mutation_verdicts.sha(current[name].read_bytes())]
    if outdated:
        raise Fail(f'the --after record is of another version of: {some(outdated)}')
    differences, new = mutation_verdicts.compare(before, after, allowed, context.root)
    named = f'not run, by name: {", ".join(allowed) or "none"}'
    if differences:
        raise Fail(f'{len(differences)} differences, the first: {"; ".join(differences[:3])}; {named}')
    compared = sum(len(row['verdicts']) for row in before.values())
    return f'{compared} recorded verdicts are unchanged and {len(new)} new defects are killed; {named}'


WATCHED = 'scripts/testing/mutation_verdicts.py'
# Run by the planted-defect run in its copy. Unmutated it passes; with the defect it says so and waits to be let go.
HOLD = '''import os, sys, time
from pathlib import Path
watched, marker, go = sys.argv[1:4]
if not Path(watched).read_text().startswith('# planted'):
    sys.exit(0)
Path(marker + '.part').write_text(os.getcwd())
os.rename(marker + '.part', marker)
end = time.monotonic() + 120
while not Path(go).exists() and time.monotonic() < end:
    time.sleep(0.05)
sys.exit('planted_seen')
'''


def tracked_hashes(context):
    found = {}
    for name in git_bytes(context, 'ls-files', '-z').split(b'\0'):
        path = context.root/os.fsdecode(name)
        if name:
            data = (os.fsencode(os.readlink(path)) if path.is_symlink() else
                    path.read_bytes() if path.is_file() else None)
            found[os.fsdecode(name)] = 'absent' if data is None else hashlib.sha256(data).hexdigest()
    return found


def judge_untouched(before, during, after):
    for when, held in (('while a defect was planted', during), ('after the run', after)):
        changed = [name for name in {*before, *held} if before.get(name) != held.get(name)]
        if changed:
            raise Fail(f'{len(changed)} tracked files differed {when}: {some(changed)}')
    return f'{len(before)} tracked files held the same bytes before, while a defect was planted in a copy, and after'


def checkout_untouched(context):
    for needed in ('scripts/testing/mutate.py', WATCHED):
        if not (context.root/needed).is_file():
            raise Fail(f'{needed} is missing')
    first = (context.root/WATCHED).read_text().split('\n')[0] + '\n'
    with tempfile.TemporaryDirectory(prefix='pipeline-checks-') as raw:
        folder = Path(raw).resolve()
        marker, go, out = folder/'marker', folder/'go', folder/'out'
        spec = folder/'spec.json'
        spec.write_text(json.dumps([dict(name='planted', file=WATCHED, old=first, new='# planted\n', expect='planted_seen',
                                         command=[sys.executable, '-c', HOLD, WATCHED, str(marker), str(go)])]))
        before = tracked_hashes(context)
        with open(folder/'run.log', 'w') as log:
            process = subprocess.Popen([sys.executable, str(context.root/'scripts/testing/mutate.py'), str(spec),
                                        '--out', str(out)], cwd=context.root, stdout=log, stderr=subprocess.STDOUT)
        try:
            end = time.monotonic() + 300
            while not marker.exists() and process.poll() is None and time.monotonic() < end:
                time.sleep(0.05)
            if not marker.exists():
                raise Fail('the planted-defect run never ran its defect')
            during, copy = tracked_hashes(context), Path(marker.read_text())
            go.touch()
            code = process.wait(timeout=300)
        finally:
            if process.poll() is None:
                process.terminate()  # mutate.py then stops its commands and removes its copies
                process.wait(timeout=60)
        if code or copy == context.root:
            raise Fail('the planted-defect run did not kill its defect in a copy')
        return judge_untouched(before, during, tracked_hashes(context))


def phase6_arguments(parser):
    parser.add_argument('--record', type=Path, action='append', help='a preflight record; give five of one commit')
    parser.add_argument('--measure', metavar='REF', help='run five fresh preflights of this commit instead')
    parser.add_argument('--before', type=Path, help=f'verdicts before the change (default: {PLAN6}/verdicts-before.json)')
    parser.add_argument('--after', type=Path, help='verdicts now, from mutation_verdicts.py collect')
    parser.add_argument('--allow-missing', metavar='SPEC:NAME', action='append', default=[],
                        help='a defect that was not run')


# phase name -> (adds its options, its checks in the order of its validation.md)
PHASES = {
    'phase1': (phase1_arguments, (ship_receipt_complete, deploy_time_explained, report_matches_github,
                                  failures_are_counted, receipts_listed)),
    'phase2': (phase2_arguments, (same_tests, every_stage_once, verify_is_strict, no_new_skips, within_budget)),
    'phase3': (phase3_arguments, (fingerprints_current, only_changed_built, unchanged_pins_untouched, pins_fail_closed,
                                  refresh_due)),
    'phase4': (phase4_arguments, (pins_need_everything, exact_commit, first_failure_stops, deploy_after_pins,
                                  within_budget_pins, private_again)),
    'phase5': (phase5_arguments, (restarts_match, mounts_are_current, database_kept, same_checks, one_secrets_pass,
                                  within_budget_ms)),
    'phase6': (phase6_arguments, (preflight_catches, preflight_quick, preflight_cleans_up, nothing_to_ship,
                                  same_verdicts, checkout_untouched)),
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
