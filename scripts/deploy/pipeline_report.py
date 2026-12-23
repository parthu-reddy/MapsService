#!/usr/bin/env python3
"""Show, for every ship, how long each stage took and what it waited for. Read-only: GitHub is only asked with GET.

    python3 scripts/deploy/pipeline_report.py --last 5            # a table
    python3 scripts/deploy/pipeline_report.py --last 5 --json
    python3 scripts/deploy/pipeline_report.py --receipts          # rewrite Phase1_Measure/receipts.json
    python3 scripts/deploy/pipeline_report.py --receipts --check  # fail if it differs from a fresh scan

A ship is one passed deploy receipt with everything since the deploy before it: foundation-checks and publish-images
runs (every attempt), failed deploys and ship receipts. What GitHub does not answer is `unknown`, never zero or passed.
A run is `refused` only when GitHub shows that no step of any of its jobs ran; it is never counted as a failed one.
Only names, numbers and identifiers are kept: no host, address, key or log text.

foundation-checks runs one job per group of scripts/dev/ci.py and a `verify` job that judges them; older runs did it all
in one job (also named `verify`). Both are read. Stage seconds are measured inside their own job, so jobs that ran side
by side add up to more than the run took: `span_seconds` is the wall time, from the first job's start to the end of
`verify`. `setup_seconds` is per job, from its start to its first check. `unreported` names the group jobs whose stages
the report does not have.

publish-images calls foundation-checks as its job `checks`, so a publish run also lists jobs `checks / <name>`. They are
read the same way, with the names without that prefix. `pins_seconds` runs from the run's start to the end of its `pins`
job, the moment a ship goes on; `checks_seconds` of a publish run to the end of `checks / verify`. A ship takes
its checks time from its publish run, whatever else ran beside it. Runs from before have neither and are read as they are.
"""
import argparse
import concurrent.futures
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = 'evidence/deploy/oracle-staging'
CACHE = '.tools/pipeline-report-cache'
RECEIPTS_FILE = 'docs/implementation-plan/FasterPipeline/Phase1_Measure/receipts.json'
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
STATE = 'execution/STATE.json'
WORKFLOWS = {'checks': 'foundation.yml', 'publish': 'publish-images.yml'}
LIST_LIMIT = 300
CACHE_FORMAT = 3  # raise when what an attempt record holds changes
PARALLEL = 8
API = 'repos/{owner}/{repo}'  # gh fills these from the checkout
SAFE = re.compile(r'[A-Za-z0-9_.:-]{1,80}')
CI_STAGE = re.compile(r'[a-z][a-z0-9-]{0,40}')
BILLING = ('spending limit', 'account payments have failed')
CI_STEP = 'Run python3 scripts/dev/ci.py'  # in a group job followed by ` --group NAME`
# The checks foundation-checks runs as steps of their own. What a job does before its first check is its setup.
CHECK_STEPS = ('Verify concurrent relay admission on disposable PostgreSQL', 'Run npm --prefix tests/e2e run typecheck')
VERDICT_JOB = 'verify'
CALLED = 'checks / '  # how GitHub names the jobs of the called foundation-checks workflow in a publish run
PINS_JOB = 'pins'
# Folders whose change reaches the server (approximate: judged by folder). Without a publish the images stay, and only
# what the deploy itself builds or copies can go live.
SERVED = ('cmd/', 'internal/', 'proxy/', 'contracts/', 'go.mod', 'go.sum')
DEPLOYED = ('apps/web/', 'deploy/', 'config/', 'scripts/deploy/')
UNSERVED = re.compile(r'(_test\.go|\.test\.tsx?|\.md)$|(^|/)testdata/|^deploy/pins/')
PINS_AUTHOR = 'github-actions[bot]@users.noreply.github.com'
# Files the faster-pipeline plan changes; --receipts names the evidence manifests that pin them.
CHANGED = ('.github/workflows/foundation.yml', '.github/workflows/publish-images.yml', 'deploy/compose.production.json',
           'scripts/deploy/pins.py', 'scripts/deploy/remote.py', 'scripts/deploy/ship.py', 'scripts/deploy/ship_public.py',
           'scripts/deploy/stack.py', 'scripts/dev/ci.py', 'scripts/testing/mutate.py',
           'tests/performance/p14-load.test.mjs')


class Unknown(Exception):
    """GitHub, git or a file did not answer in the shape expected."""


def gh(argv):
    try:
        result = subprocess.run(['gh', *argv], cwd=ROOT, capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        raise Unknown('gh_unavailable')
    if result.returncode:
        raise Unknown('gh_failed')  # stderr can name hosts, so it is not repeated
    return result.stdout


def git(argv):
    result = subprocess.run(['git', *argv], cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        raise Unknown('git_failed')
    return result.stdout


def when(text):
    """A GitHub (2026-12-22T09:16:16Z) or receipt (20261222T091616Z) UTC time."""
    for form in ('%Y-%m-%dT%H:%M:%SZ', '%Y%m%dT%H%M%SZ'):
        try:
            return dt.datetime.strptime(text, form).replace(tzinfo=dt.timezone.utc)
        except (ValueError, TypeError):
            pass
    raise Unknown('bad_time')


def between(first, last):
    return None if first is None or last is None else int((when(last) - when(first)).total_seconds())


def safe(value):
    if value is None:
        return None
    return value if isinstance(value, str) and SAFE.fullmatch(value) else 'unprintable'


def job_name(name):
    if isinstance(name, str) and name.startswith(CALLED):
        return CALLED + safe(name[len(CALLED):])
    return safe(name)


def answer(ask, argv):
    try:
        return json.loads(ask(argv))
    except ValueError:
        raise Unknown('malformed')


# ---------------------------------------------------------------- GitHub

def list_runs(ask, workflow):
    rows = answer(ask, ['run', 'list', '-w', workflow, '-L', str(LIST_LIMIT), '--json',
                        'databaseId,status,conclusion,createdAt,headSha,attempt'])
    try:
        return [dict(id=int(r['databaseId']), status=str(r['status']), conclusion=str(r['conclusion']),
                     created=r['createdAt'], sha=str(r['headSha']), attempt=int(r['attempt']), _=when(r['createdAt']))
                for r in rows]
    except (KeyError, TypeError, ValueError):
        raise Unknown('malformed')


def ci_stages(log, step_started):
    """({stage: seconds}, [failed stage]) from ci.py's one JSON line per finished stage. Nothing else is read."""
    seconds, failed, previous = {}, [], step_started and when(step_started)
    for line in log.splitlines():
        stamp, _, text = line.lstrip('\ufeff').partition(' ')
        if not text.startswith('{'):
            continue
        try:
            record = json.loads(text)
            if record['operation'] != 'foundation_ci' or 'exit_code' not in record:
                continue
            name, code = record['stage'], record['exit_code']
            at = dt.datetime.strptime(stamp[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=dt.timezone.utc)
        except (ValueError, KeyError, TypeError):
            continue
        if not isinstance(name, str) or not CI_STAGE.fullmatch(name):
            continue
        seconds[name] = int((at - previous).total_seconds()) if previous else None
        previous = at
        if code != 0:
            failed.append(name)
    return seconds, failed


def is_ci_step(name):
    return name == CI_STEP or name.startswith(CI_STEP + ' --group ')


def read_checks(ask, jobs):
    """What the group jobs of one foundation-checks attempt say together. A run of one job is read as that one group.
    Stage seconds are None (unknown) when a log that should be there is not, or two jobs report one stage."""
    seconds, failed, setup, unreported, lost = {}, [], {}, [], False
    for job in [j for j in jobs if j['name'] != VERDICT_JOB] or jobs:
        name = safe(job['name'])
        ran = [s for s in job['steps'] if s['conclusion'] in ('success', 'failure', 'cancelled')]
        check = next((s for s in ran if is_ci_step(s['name']) or s['name'] in CHECK_STEPS), None)
        setup[name] = between(job['started_at'], check['started_at']) if check else None
        step = next((s for s in ran if is_ci_step(s['name']) and s['conclusion'] != 'cancelled'), None)
        found, bad = {}, []
        if step:
            try:  # logs expire; the run's outcome and times stay known without them
                found, bad = ci_stages(ask(['api', f'{API}/actions/jobs/{int(job["id"])}/logs']), step['started_at'])
            except Unknown:
                lost = True
        if not found or seconds.keys() & found.keys():
            unreported.append(name)
            lost = lost or bool(found)
        seconds.update(found)
        failed += [stage for stage in bad if stage not in failed]
    return dict(stage_seconds=None if lost else seconds, stages=failed, setup_seconds=setup, unreported=unreported)


def own(job, run_started):
    """Whether this attempt ran the job. One carried over (only failed jobs were run again) started before it."""
    return bool(job['started_at']) and when(job['started_at']) >= when(run_started)


def to_end_of(run_started, jobs, name, results=('success',)):
    """Seconds from the attempt's start to the end of its job `name`, or None when it did not end that way."""
    ends = [j['completed_at'] for j in jobs if j['name'] == name and j['conclusion'] in results and own(j, run_started)]
    return between(run_started, ends[0]) if ends else None


def span_seconds(run_started, jobs):
    """Wall time from the first job's start to the end of `verify`, or None when `verify` did not finish. A job carried
    over from an earlier attempt (only failed jobs were run again) started before this attempt and does not count."""
    starts = [j['started_at'] for j in jobs if j['steps'] and own(j, run_started)]
    ends = [j['completed_at'] for j in jobs
            if j['name'] == VERDICT_JOB and j['steps'] and j['conclusion'] in ('success', 'failure')]
    return between(min(starts), ends[0]) if starts and ends else None


def read_attempt(ask, kind, run_id, number):
    """One attempt of one run, reduced to names, numbers and an outcome."""
    run = answer(ask, ['api', f'{API}/actions/runs/{run_id}/attempts/{number}'])
    listed = answer(ask, ['api', f'{API}/actions/runs/{run_id}/attempts/{number}/jobs?per_page=100'])
    try:
        status, conclusion = run['status'], run['conclusion']
        record = dict(kind=kind, run_id=run_id, attempt=number, commit=run['head_sha'], created=run['run_started_at'],
                      seconds=None, queued_seconds=None, outcome=None, jobs={}, failed=[], stages=[],
                      stage_seconds={}, refused_reason=None, span_seconds=None, setup_seconds={}, unreported=[],
                      checks_seconds=None, pins_seconds=None)
        jobs = listed['jobs']
        called = []
        if kind == 'publish':
            called = [dict(j, name=j['name'][len(CALLED):]) for j in jobs if j['name'].startswith(CALLED)]
            record['pins_seconds'] = to_end_of(run['run_started_at'], jobs, PINS_JOB)
            record['checks_seconds'] = to_end_of(run['run_started_at'], called, VERDICT_JOB)
        ran = [j for j in jobs if j['conclusion'] != 'skipped']
        for job in ran:
            record['jobs'][job_name(job['name'])] = between(job['started_at'], job['completed_at'])
        if status != 'completed':
            record['outcome'] = 'running'
            return record
        record['seconds'] = between(run['run_started_at'], run['updated_at'])
        starts = [job['started_at'] for job in ran if job['steps']]
        record['queued_seconds'] = between(run['run_started_at'], min(starts)) if starts else None
        if conclusion == 'success':
            record['outcome'] = 'passed'
        elif conclusion == 'cancelled':
            record['outcome'] = 'cancelled'
        elif ran and all(job['steps'] == [] and not job['runner_id'] for job in ran):
            record['outcome'] = 'refused'
        elif ran:
            record['outcome'] = 'failed'
        else:
            raise Unknown('no_jobs')
        if record['outcome'] == 'refused':
            record['refused_reason'] = 'unstated'
            for job in ran:
                notes = answer(ask, ['api', f'{API}/check-runs/{int(job["id"])}/annotations'])
                if any(word in note['message'] for note in notes for word in BILLING):
                    record['refused_reason'] = 'billing'
        for job in ran:
            if record['outcome'] == 'failed' and job['conclusion'] not in ('success', 'cancelled'):
                step = next((s for s in job['steps'] if s['conclusion'] == 'failure'), None)
                record['failed'].append(dict(job=job_name(job['name']), step=step and int(step['number'])))
        if kind == 'checks':
            called = jobs
        if called:
            record.update(read_checks(ask, called))
            record['span_seconds'] = span_seconds(run['run_started_at'], called)
        return record
    except (KeyError, TypeError, ValueError, AttributeError):
        raise Unknown('malformed')


def read_run(ask, kind, row, cache):
    """Every attempt of one listed run. A completed run whose attempts were all read is cached by run ID."""
    held = cache and cache/f'run-{row["id"]}.json'
    if held and row['status'] == 'completed':
        try:
            stored = json.loads(held.read_text())
            if (stored['format'], stored['attempt']) == (CACHE_FORMAT, row['attempt']):
                return stored['attempts']
        except (OSError, ValueError, KeyError, TypeError):
            pass
    attempts = []
    for number in range(1, row['attempt'] + 1):
        try:
            attempts.append(read_attempt(ask, kind, row['id'], number))
        except Unknown:
            attempts.append(dict(kind=kind, run_id=row['id'], attempt=number, commit=row['sha'], created=row['created'],
                                 outcome='unknown', seconds=None, queued_seconds=None, jobs={}, failed=[], stages=[],
                                 stage_seconds={}, refused_reason=None, span_seconds=None, setup_seconds={},
                                 unreported=[], checks_seconds=None, pins_seconds=None))
    if held and row['status'] == 'completed' and \
            all(a['outcome'] not in ('unknown', 'running') and a['stage_seconds'] is not None for a in attempts):
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile('w', dir=cache, delete=False, suffix='.tmp') as partial:
            json.dump(dict(format=CACHE_FORMAT, attempt=row['attempt'], attempts=attempts), partial)
        os.replace(partial.name, held)
    return attempts


# ---------------------------------------------------------------- receipts of ships and deploys

def read_deploy(path):
    """One deploy receipt. Receipts written before stage timing have no elapsed_ms or stage_ms."""
    document = json.loads(path.read_text())
    finished, started = path.name.split('-')[0], document['started']
    elapsed, parts = document.get('elapsed_ms'), document.get('stage_ms')
    return dict(started=started, finished=finished, passed=document['passed'] is True,
                pins=str(document['pins_sha256']), failed_stage=safe(document.get('failed_stage')),
                seconds=between(started, finished) if elapsed is None else elapsed / 1000,
                stage_seconds=None if parts is None else {safe(k): v / 1000 for k, v in parts.items()},
                recreated=len(document['recreated']) if 'recreated' in document else None,
                _=(when(started), when(finished)))


def read_ship(path):
    document = json.loads(path.read_text())
    if document['schema_version'] != 1 or document['kind'] != 'ship':
        raise ValueError('not a ship receipt')
    commit = document['commit']
    return dict(started=document['started'], commit=commit if commit is None else safe(commit),
                seconds=document['elapsed_ms'] / 1000, passed=document['passed'] is True,
                skip_publish=document['skip_publish'] is True, error_kind=safe(document['error_kind']),
                # Receipts written before P6.2 have no such key: every one of them went on to deploy or failed.
                nothing_to_ship=document.get('nothing_to_ship') is True,
                stages=[dict(name=safe(s['name']), seconds=s['elapsed_ms'] / 1000,
                             run_id=None if s['run_id'] is None else int(s['run_id']),
                             error_kind=safe(s['error_kind'])) for s in document['stages']],
                _=when(document['started']))


def read_receipts(folder, pattern, reader):
    found, unreadable = [], []
    for path in sorted(folder.glob(pattern)):
        try:
            found.append(reader(path))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, Unknown):
            unreadable.append(path.name)
    return sorted(found, key=lambda r: r['_']), unreadable


# ---------------------------------------------------------------- joining

def oldest_served(run_git, base, head, published):
    """(sha, committed) of the oldest commit in base..head that changes something served, or None when there is none."""
    log = run_git(['log', '--format=%x00%H %ct %ae', '--name-only', f'{base}..{head}'])
    folders = DEPLOYED + (SERVED if published else ())
    oldest = None
    for block in log.split('\x00')[1:]:
        lines = block.split('\n')
        sha, stamp, author = lines[0].split(' ', 2)
        if author == PINS_AUTHOR:
            continue
        if any(p.startswith(folders) and not UNSERVED.search(p) for p in lines[1:] if p):
            if oldest is None or int(stamp) < oldest[1]:
                oldest = (sha, int(stamp))
    return oldest


def windows(deploys):
    """[(after, up to, passed deploy or None)]: a ship owns what started after the previous passed deploy started."""
    passed = [d for d in deploys if d['passed']]
    edges = [None] + [d['_'][0] for d in passed]
    return [(edges[i], edges[i + 1], d) for i, d in enumerate(passed)] + [(edges[-1], None, None)]


def inside(moment, after, upto):
    return (after is None or moment > after) and (upto is None or moment <= upto)


def facts(deploys, listed, ships):
    """Per window: whether it published and which commit it served. A publish run still at its cleanup, or that failed there,
    did not pass as a whole; a ship that went on from its pins says so in its receipt."""
    out, pins = [], None
    for after, upto, deploy in windows(deploys):
        rows = {k: None if v is None else [r for r in v if inside(r['_'], after, upto)] for k, v in listed.items()}
        published = [r for r in rows['publish'] or [] if r['status'] == 'completed' and r['conclusion'] == 'success']
        changed = deploy is not None and pins is not None and deploy['pins'] != pins
        commit = max(published, key=lambda r: r['_'])['sha'] if published else None
        shipped = [s['commit'] for s in ships if s['passed'] and not s['skip_publish'] and not s['nothing_to_ship']
                   and inside(s['_'], after, upto)]
        if not published and shipped:
            commit = shipped[-1]
        out.append(dict(after=after, upto=upto, deploy=deploy, rows=rows, publishing=bool(published or shipped) or changed,
                        publish_commit=commit))
        pins = deploy['pins'] if deploy else pins
    return out


def covered(rows, listed, after):
    """False when the run list was cut off before this window began."""
    return rows is not None and (len(listed) < LIST_LIMIT or (after is not None and min(r['_'] for r in listed) <= after))


def build(evidence, ask=gh, run_git=git, cache=None, last=None):
    deploys, bad_deploys = read_receipts(evidence/'stack', '*-deploy.json', read_deploy)
    ships, bad_ships = read_receipts(evidence/'ship', '*-ship.json', read_ship)
    listed, problems = {}, []
    for kind, workflow in WORKFLOWS.items():
        try:
            listed[kind] = list_runs(ask, workflow)
        except Unknown as failure:
            listed[kind] = None
            problems.append(f'{workflow} runs unknown: {failure}')
    groups = facts(deploys, listed, ships)
    if not groups[-1]['deploy'] and not any(groups[-1]['rows'].values()) and \
            not any(inside(s['_'], groups[-1]['after'], None) and not s['nothing_to_ship'] for s in ships):
        groups.pop()
    previous = None  # commit of the publishing deploy before this ship
    for group in groups:
        group['base'] = previous
        if group['deploy'] and group['publishing']:
            previous = group['publish_commit']  # None when unknown: later ranges are unknown too
    if last:
        groups = groups[-last:]
    wanted = [(kind, row) for group in groups for kind, rows in group['rows'].items() for row in rows or []]
    with concurrent.futures.ThreadPoolExecutor(PARALLEL) as pool:
        read = list(pool.map(lambda pair: read_run(ask, pair[0], pair[1], cache), wanted))
    attempts = {row['id']: result for (_, row), result in zip(wanted, read)}
    report = [ship_entry(g, listed, attempts, deploys, ships, run_git) for g in groups]
    return dict(schema_version=1, problems=problems, unreadable_receipts=bad_deploys + bad_ships, ships=report)


def ship_entry(group, listed, attempts, deploys, ships, run_git):
    deploy, after, upto = group['deploy'], group['after'], group['upto']
    known = all(covered(group['rows'][k], listed[k], after) for k in WORKFLOWS)
    runs = sorted((a for rows in group['rows'].values() for r in rows or [] for a in attempts[r['id']]),
                  key=lambda a: (a['created'], a['attempt']))
    mine = [s for s in ships if inside(s['_'], after, upto)]
    failed_deploys = [d for d in deploys if not d['passed'] and inside(d['_'][0], after, upto)]
    good = {k: next((a for a in reversed(runs) if a['kind'] == k and a['outcome'] == 'passed'), None) for k in WORKFLOWS}
    published = group['publishing']
    # The publish run whose pins this ship could take: the newest whose `pins` succeeded, whatever happened to it later.
    pinned = next((a for a in reversed(runs) if a['kind'] == 'publish' and a['pins_seconds'] is not None),
                  good['publish'])
    # The ship waited for these checks. A foundation-checks run started beside it, by hand, held nothing up.
    checked_in_publish = bool(pinned) and pinned['checks_seconds'] is not None
    commit = group['publish_commit']
    if not published:
        commit = next((s['commit'] for s in reversed(mine) if s['commit'] and not s['nothing_to_ship']), None) or \
            (good['checks'] and good['checks']['commit'])
    complete = known and not any(a['outcome'] == 'unknown' for a in runs)
    oldest, commit_status = None, 'unknown'
    if group['base'] and commit:
        try:
            oldest = oldest_served(run_git, group['base'], commit, published)
            commit_status = 'found' if oldest else 'none'
        except (Unknown, ValueError, IndexError):
            pass
    end = {k: good[k] and after_seconds(good[k]) for k in WORKFLOWS}
    pins_seconds = pinned and pinned['pins_seconds']
    taken = end['publish'] if pins_seconds is None else later(pinned['created'], pins_seconds)
    return dict(
        deploy_started=deploy and deploy['started'], deploy_finished=deploy and deploy['finished'],
        deployed=deploy is not None, published=published, commit=commit,
        oldest_commit=oldest and oldest[0], oldest_commit_status=commit_status,
        commit_to_live_seconds=oldest and deploy and int(when(deploy['finished']).timestamp()) - oldest[1],
        refused_runs=sum(a['outcome'] == 'refused' for a in runs) if complete else None,
        failed_runs=sum(a['outcome'] == 'failed' for a in runs) if complete else None,
        checks_seconds=pinned['checks_seconds'] if checked_in_publish else good['checks'] and good['checks']['seconds'],
        checks_in_publish=checked_in_publish,
        publish_seconds=good['publish'] and good['publish']['seconds'],
        pins_seconds=pins_seconds,
        deploy_seconds=deploy and deploy['seconds'],
        deploy_stage_seconds=deploy and deploy['stage_seconds'],
        recreated=deploy and deploy['recreated'],
        waits=dict(checks_to_publish_seconds=between(end['checks'], good['publish'] and good['publish']['created']),
                   publish_to_deploy_seconds=between(taken, deploy and deploy['started'])),
        runs=runs if known else None,
        failed_deploys=[dict(started=d['started'], stage=d['failed_stage'], seconds=d['seconds']) for d in failed_deploys],
        ship_receipts=[{k: v for k, v in s.items() if k != '_'} for s in mine])


def after_seconds(attempt):
    """The GitHub time an attempt finished."""
    return None if attempt['seconds'] is None else later(attempt['created'], attempt['seconds'])


def later(moment, seconds):
    return (when(moment) + dt.timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')


def table(report):
    def cell(value):
        return '?' if value is None else str(round(value))
    head = ['deployed (UTC)', 'commit', 'pub', 'refused', 'failed', 'checks s', 'pins s', 'publish s', 'deploy s',
            'wait pub s', 'wait dep s', 'to live h']
    rows = [head]
    for ship in report['ships']:
        live = ship['commit_to_live_seconds']
        rows.append([ship['deploy_started'] or 'not yet', (ship['commit'] or '?')[:9], 'yes' if ship['published'] else 'no',
                     cell(ship['refused_runs']), cell(ship['failed_runs']),
                     cell(ship['checks_seconds']), cell(ship['pins_seconds']) if ship['published'] else '-',
                     cell(ship['publish_seconds']) if ship['published'] else '-',
                     cell(ship['deploy_seconds']) if ship['deployed'] else '-',
                     cell(ship['waits']['checks_to_publish_seconds'])
                     if ship['published'] and not ship['checks_in_publish'] else '-',
                     cell(ship['waits']['publish_to_deploy_seconds']) if ship['published'] and ship['deployed'] else '-',
                     f'{live / 3600:.1f}' if live is not None else '-' if ship['oldest_commit_status'] == 'none' else '?'])
    widths = [max(len(r[i]) for r in rows) for i in range(len(head))]
    lines = ['  '.join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
    for ship in report['ships']:
        for run in ship['runs'] or []:
            if run['outcome'] in ('passed',):
                continue
            what = run['refused_reason'] or ', '.join(run['stages'] or []) or \
                ', '.join(f'{f["job"]} step {f["step"]}' for f in run['failed']) or ''
            if run['unreported'] and run['outcome'] != 'refused':
                what += f'; no stages from {", ".join(run["unreported"])}'
            lines.append(f'  {run["kind"]} run {run["run_id"]} attempt {run["attempt"]}: {run["outcome"]} {what}'.rstrip())
        lines += [f'  deploy at {d["started"]}: failed in {d["stage"]}' for d in ship['failed_deploys']]
    for ship in report['ships'][-1:]:
        for run in ship['runs'] or []:
            if run['outcome'] == 'passed':
                lines.append(f'  latest {run["kind"]} run {run["run_id"]}: {run["seconds"]} s; jobs ' +
                             ', '.join(f'{k} {v}' for k, v in run['jobs'].items()))
                if run['kind'] == 'checks' or run['setup_seconds']:
                    lines.append(f'    first job to verify {"?" if run["span_seconds"] is None else run["span_seconds"]} s; '
                                 'setup ' + ', '.join(f'{k} {"?" if v is None else v}'
                                                      for k, v in run['setup_seconds'].items()))
                if run['unreported']:
                    lines.append('    no stages from ' + ', '.join(run['unreported']))
                if run['stage_seconds']:
                    lines.append('    stages ' + ', '.join(f'{k} {v}' for k, v in run['stage_seconds'].items()))
        if ship['deploy_stage_seconds']:
            lines.append('    deploy parts ' + ', '.join(f'{k} {v:.0f}' for k, v in ship['deploy_stage_seconds'].items()))
    lines += report['problems'] + [f'unreadable receipt: {n}' for n in report['unreadable_receipts']]
    lines.append('"pins s" is publish run start to the end of its pins job. "wait pub" is checks done to publish started '
                 '("-" when the checks ran inside it); "wait dep" is pins done to deploy started.')
    lines.append('"to live" runs from the oldest commit that changed a served folder (approximate) to the deploy receipt.')
    return '\n'.join(lines)


# ---------------------------------------------------------------- P1.3: evidence manifests pinning the changed files

def scan_receipts(root, tree):
    """Which canonical evidence manifests pin a file in CHANGED, as review_maps_core.audit_manifest reads a pin: an
    inputs_sha256 key or an artifact path. `root` holds the ledger and STATE.json, `tree` holds evidence/."""
    sys.path.insert(0, str(ROOT/'scripts/implementation'))
    from review_maps_core import Files
    if not (tree/'evidence').is_dir():
        raise Unknown('evidence tree absent')
    ledger = json.loads((root/LEDGER).read_text())
    state = json.loads((root/STATE).read_text())
    rows = {r['verified_receipt']: r for r in ledger['rows'] if r.get('verified_receipt')}
    recorded = {v['evidence_path'] for group in ('work_packages', 'scenarios') for v in state[group].values()
                if v.get('evidence_path')}
    names = set(rows) | recorded
    for pattern in ('evidence/*/*/manifest.json', 'evidence/*/scenarios/*/manifest.json'):
        names |= {p.relative_to(tree).as_posix() for p in tree.glob(pattern)}
    evidence, tracked = Files(tree), Files(root)
    pinned = {target: [] for target in CHANGED}
    manifests = {}
    for name in sorted(names):
        try:
            source = evidence if name.startswith('evidence/') else tracked
            document = json.loads(source.path(name).read_text())
            inputs = document.get('inputs_sha256') if isinstance(document, dict) else None
            paths = set(inputs or {}) | {a['path'] for a in document.get('artifacts') or [] if isinstance(a, dict)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # One the ledger or STATE.json relies on must not drop out of the list unnoticed.
            raise Unknown(f'unreadable manifest {name}')
        hits = [t for t in CHANGED if t in paths]
        for target in hits:
            pinned[target].append(name)
        if hits:
            row = rows.get(name)
            manifests[name] = dict(ledger_row=row and row['scenario_id'], ledger_status=row and row['status'],
                                   in_state=name in recorded)
    return dict(
        schema_version=1,
        scope=('Manifests named by the ledger or STATE.json, plus evidence/<phase>/<id>/manifest.json and '
               'evidence/<phase>/scenarios/<id>/manifest.json. Copies kept inside run folders are not listed. A file '
               'bound to a .snapshot copy is not a pin.'),
        ledger=LEDGER,
        files={t: dict(pinned=len(found), current_ledger_rows=sum(manifests[n]['ledger_row'] is not None for n in found),
                       in_state=sum(manifests[n]['in_state'] for n in found), manifests=found)
               for t, found in sorted(pinned.items())},
        manifests=manifests)


def receipts_text(document):
    """One line per manifest, so a change reads as one line."""
    def one(value):
        return json.dumps(value, sort_keys=True)
    files = ',\n'.join(
        f'    {one(t)}: {{"pinned": {f["pinned"]}, "current_ledger_rows": {f["current_ledger_rows"]}, '
        f'"in_state": {f["in_state"]}, "manifests": [' +
        ','.join(f'\n      {one(n)}' for n in f['manifests']) + ']}' for t, f in document['files'].items())
    manifests = ',\n'.join(f'    {one(n)}: {one(v)}' for n, v in document['manifests'].items())
    head = ',\n'.join(f'  {one(k)}: {one(document[k])}' for k in ('schema_version', 'scope', 'ledger'))
    return f'{{\n{head},\n  "files": {{\n{files}\n  }},\n  "manifests": {{\n{manifests}\n  }}\n}}\n'


def receipts(root, tree, check):
    fresh, held = receipts_text(scan_receipts(root, tree)), root/RECEIPTS_FILE
    if check:
        if not held.is_file() or held.read_text() != fresh:
            print(f'{RECEIPTS_FILE} differs from a fresh scan', file=sys.stderr)
            return 1
        print(f'{RECEIPTS_FILE} matches a fresh scan')
        return 0
    held.write_text(fresh)
    for target, found in json.loads(fresh)['files'].items():
        print(f'{found["pinned"]:4} pinned {found["current_ledger_rows"]:3} ledger rows  {target}')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--evidence', type=Path, default=ROOT/EVIDENCE, help='the folder holding stack/ and ship/')
    parser.add_argument('--last', type=int, help='only the newest N ships')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--receipts', action='store_true', help='write receipts.json instead of reporting')
    parser.add_argument('--check', action='store_true', help='with --receipts: compare, write nothing')
    parser.add_argument('--tree', type=Path, default=ROOT, help='with --receipts: the checkout holding evidence/')
    args = parser.parse_args(argv)
    try:
        if args.receipts:
            return receipts(ROOT, args.tree.resolve(), args.check)
        if not (args.evidence/'stack').is_dir():
            raise Unknown('no deploy receipts under --evidence')
        report = build(args.evidence, cache=ROOT/CACHE, last=args.last)
    except (Unknown, OSError, ValueError, KeyError) as failure:
        print(f'pipeline_report: {type(failure).__name__}: {failure}', file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2) if args.json else table(report))
    return 1 if report['problems'] else 0


if __name__ == '__main__':
    sys.exit(main())
