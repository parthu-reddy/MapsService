#!/usr/bin/env python3
"""Prove that a phase of docs/implementation-plan/FasterPipeline did what its validation.md says. Read-only: GitHub is
only asked with GET.

    python3 scripts/testing/pipeline_checks.py phase1
    python3 scripts/testing/pipeline_checks.py phase1 --tree <checkout> --evidence <checkout>/evidence/deploy/oracle-staging
    python3 scripts/testing/pipeline_checks.py phase2 --run <ID> [--run <ID>] [--node-modules <checkout>/apps/web/node_modules]

Prints PASS or FAIL and a short reason for every check and exits 0 only when all pass. A missing input or a question
GitHub does not answer is a FAIL, never a pass or a skip. Reasons hold names from this repository and numbers only.

A later phase adds its checks as functions `check(context) -> reason` (raise Fail to refuse) and one PHASES entry.
"""
import argparse
import ast
import collections
import datetime as dt
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import weakref
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/deploy'), str(ROOT/'scripts/dev')]
import pipeline_report as report  # noqa: E402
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


def checked_ci(context):
    """scripts/dev/ci.py of the checkout under test. Compiled here, so no cached bytecode can stand in for it."""
    path = context.root/'scripts/dev/ci.py'
    if not path.is_file():
        raise Fail('scripts/dev/ci.py is missing')
    module, saved = types.ModuleType('ci_checked'), list(sys.path)
    module.__file__ = str(path)
    try:
        exec(compile(path.read_text(), str(path), 'exec'), module.__dict__)
    finally:
        sys.path[:] = saved
    return module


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


def workflow_jobs(context):
    try:
        out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))',
                              str(context.root/WORKFLOW)], capture_output=True, text=True, check=True, timeout=60).stdout
        return dict(json.loads(out)['jobs'])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        raise Fail('the foundation workflow is missing or unreadable')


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


# phase name -> (adds its options, its checks in the order of its validation.md)
PHASES = {
    'phase1': (phase1_arguments, (ship_receipt_complete, deploy_time_explained, report_matches_github,
                                  failures_are_counted, receipts_listed)),
    'phase2': (phase2_arguments, (same_tests, every_stage_once, verify_is_strict, no_new_skips, within_budget)),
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
