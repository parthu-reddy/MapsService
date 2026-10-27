#!/usr/bin/env python3
"""Verify a reviewed checklist decision ledger; never apply completion guesses."""
from pathlib import Path
import argparse, collections, datetime as dt, hashlib, json, os, re, signal, socket, subprocess, sys, time, urllib.request
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
from work_dashboard import env, GO, write
from fixture_diagnostics import stage_event
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, cause):
    if not condition:
        raise RuntimeError(cause)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', required=True, type=Path)
    parser.add_argument('--documents-only', action='store_true')
    args = parser.parse_args()
    audit = args.evidence.resolve()
    require(audit.is_relative_to(ROOT/'evidence/planning/checklist-reconciliation'), 'audit_path_invalid')
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = audit/'verification'/rid
    out.mkdir(parents=True)
    started = time.monotonic()
    report = dict(status='running', run_id=rid, operation='checklist_reconciliation', scope='Document/evidence reconciliation and read-only dashboard projection only. No application/source/India/device/production acceptance is promoted.', commands=[], errors=[], production_ready=False)
    processes, logs = [], []
    install_cancellation()

    def call(name, argv, timeout=120, cwd=ROOT, extra=None):
        at = time.monotonic()
        stage_event(out, rid, name, 'started', operation='checklist_reconciliation')
        try:
            p = owned_run([str(x) for x in argv], cwd=cwd, env=dict(env(), **(extra or {})), timeout=timeout, grace=5)
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as failure:
            stdout, stderr, code = failure.stdout or '', failure.stderr or '', 124
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors='replace')
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors='replace')
        (out/(name+'.stdout')).write_text(stdout)
        (out/(name+'.stderr')).write_text(stderr)
        report['commands'].append(dict(name=name, argv=[str(x) for x in argv], exit_code=code, elapsed_seconds=round(time.monotonic()-at, 3)))
        stage_event(out, rid, name, 'passed' if code == 0 else 'failed', operation='checklist_reconciliation', elapsed_seconds=time.monotonic()-at, error_kind='none' if code == 0 else 'command_failed')
        write(out/'report.json', report)
        require(code == 0, name+'_failed')

    try:
        baseline = json.loads((audit/'baseline.json').read_text())
        decisions = json.loads((audit/'decisions.json').read_text())
        applied = json.loads((audit/'applied.json').read_text())
        proofs = json.loads((audit/'proof-index.json').read_text())
        report['audit_inputs_sha256'] = {name: sha(audit/name) for name in ['baseline.json', 'decisions.json', 'applied.json', 'proof-index.json']}
        require(len(decisions['decisions']) == baseline['unchecked_count'] == 909, 'decision_count_mismatch')
        original = {e['id']: e for e in baseline['entries']}
        require(len(original) == 909 and set(original) == {e['id'] for e in decisions['decisions']}, 'decision_coverage_mismatch')
        tracker = json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        old_tracker = json.loads((audit/'before/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text())
        require(tracker == old_tracker, 'original_tracker_changed')
        state = json.loads((ROOT/'execution/STATE.json').read_text())
        old_state = json.loads((audit/'before/execution/STATE.json.snapshot').read_text())
        for field in ['work_packages', 'scenarios', 'external_gates']:
            require(state[field] == old_state[field], 'original_acceptance_changed')
        counts = collections.Counter()
        for unit in tracker['implementation_units']:
            name = unit['checklist_path']
            old = (audit/'before'/(name+'.snapshot')).read_text()
            current = (ROOT/name).read_text()
            old_lines, lines = old.splitlines(), current.splitlines()
            checked = [l for l in lines if re.match(r'^\s*- \[[xX]\]', l)]
            remaining_checked = iter(checked)
            require(all(any(x == l for x in remaining_checked) for l in old_lines if re.match(r'^\s*- \[[xX]\]', l)), 'checked_history_changed')
            require(re.findall(r'`((?:P\d{2}|XC)-T\d{3})`', old) == re.findall(r'`((?:P\d{2}|XC)-T\d{3})`', current), 'original_scenario_ids_changed')
            for pattern in [r'^- \[[ xX]\] \*\*(P\d{2}-W\d{2})', r'^\s*- \[ \] `((?:P\d{2}|XC)-T\d{3})`']:
                require(re.findall(pattern, old, re.M) == re.findall(pattern, current, re.M), 'original_gate_changed')
            require(sha(ROOT/unit['validation_path']) == baseline['inputs_sha256'][unit['validation_path']], 'validation_requirements_changed')
            for line in lines:
                if match := re.match(r'^\s*- \[([ xX])\]', line):
                    counts['open' if match[1] == ' ' else 'checked'] += 1
        for entry in decisions['decisions']:
            source = original[entry['id']]
            require(entry['original_lines'] == source['original_lines'], 'entry_source_changed')
            location = applied['locations'][entry['id']]
            lines = (ROOT/location['path']).read_text().splitlines()
            actual = [lines[n-1] for n in location['output_lines']]
            if entry['action'] == 'consolidated_scope_note':
                anchor = entry.get('target_anchor', 'remaining-unit-acceptance')
                require(len(actual) == 1 and 'Historical scope limit:' in actual[0] and '#'+anchor in actual[0], 'scope_note_untracked')
                if anchor == 'primary-scenario-execution':
                    require('## Primary scenario execution' in lines and any(re.match(r'^- \[ \] `P\d{2}-T\d{3}`', l) for l in lines), 'scope_note_scenario_gate_missing')
                else:
                    require(any('- [ ] Final whole-unit acceptance review:' in l for l in lines), 'scope_note_gate_missing')
                continue
            require(len(actual) == len(entry['parts']), 'entry_parts_mismatch')
            for part, line in zip(entry['parts'], actual):
                require(('- [x] ' if part['checked'] else '- [ ] ') in line and part['text'] in line, 'entry_completion_mismatch')
                if part['checked']:
                    require(bool(entry['evidence']), 'completion_without_evidence')
                    for name in entry['evidence']:
                        proof = proofs[name]
                        require(sha(ROOT/name) == proof['sha256'], 'proof_bytes_changed')
                        require(proof['status'] == 'passed' or proof.get('outcome') == 'passed_supporting_editor_checks', 'proof_not_passed')
                        require(not proof.get('errors'), 'proof_has_errors')
            if source['text'].startswith(('`', '**P')):
                require(entry['action'] == 'retained_remaining', 'original_acceptance_promoted')
        require(counts['open'] == 827 and counts['checked'] == 895, 'checklist_counts_mismatch')
        report['document_review'] = dict(original_entries=909, decisions=dict(collections.Counter(e['action'] for e in decisions['decisions'])), original_unchecked_scenarios=464, original_open_packages=69, counts=dict(counts), all_checked_history_preserved=True, original_tracker_scenarios_gates_preserved=True, original_validation_requirements_preserved=True, marked_completion_proofs_checked=True)
        # Reuse the built/previously browser-verified implementation only if every
        # code/test/toolchain-lock input still has its exact recorded bytes.
        prior_name = 'evidence/P03/work-dashboard/20261026T165957.603089Z/report.json'
        prior = json.loads((ROOT/prior_name).read_text())
        require(prior['status'] == 'passed', 'dashboard_prerequisite_unpassed')
        code_inputs = {n: h for n, h in prior['inputs_sha256'].items() if not n.startswith(('docs/', 'phased-plan/'))}
        require(all(sha(ROOT/name) == digest for name, digest in code_inputs.items()), 'dashboard_implementation_changed')
        report['reused_implementation'] = dict(report=prior_name, sha256=sha(ROOT/prior_name), exact_code_test_lock_inputs=code_inputs, note='Retained original seven-cell implementation scope; changed checklist data is verified separately below.')
        inputs = [ROOT/name for name in baseline['inputs_sha256'] if name.endswith(('/checklist.md', '/plan.md', '/validation.md', '/implementation.md'))]
        inputs += [Path(__file__), audit/'decisions.json', audit/'applied.json']
        report['inputs_sha256'] = {str(p.relative_to(ROOT)): sha(p) for p in inputs}
        write(out/'report.json', report)
        if not args.documents_only:
            call('focused-race', [GO, 'test', '-race', '-count=1', '-timeout=60s', '-v', './internal/workdashboard', './cmd/maps-work-dashboard'], 90)
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            origin = 'http://127.0.0.1:'+str(port)
            log = (out/'server.log').open('w')
            logs.append(log)
            server = subprocess.Popen([str(ROOT/'.tools/work-dashboard/maps-work-dashboard'), '--root', str(ROOT), '--port', str(port)], cwd=ROOT, env=env(), stdout=log, stderr=log, start_new_session=True)
            processes.append(server)
            report['owned_pids'] = [server.pid]
            for _ in range(100):
                require(server.poll() is None, 'server_startup_failed')
                try:
                    with urllib.request.urlopen(origin+'/healthz', timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.05)
            else:
                raise RuntimeError('readiness_timeout')
            with urllib.request.urlopen(origin+'/api/snapshot', timeout=15) as response:
                raw = response.read()
                snapshot = json.loads(raw)
            (out/'snapshot.json').write_bytes(raw)
            require(snapshot['counts']['checklist_open'] == 827 and snapshot['counts']['checklist_checked'] == 895 and snapshot['counts']['pending'] == 69, 'snapshot_counts_mismatch')
            report['source_inputs_sha256'] = snapshot['inputs_sha256']
            call('browser', ['node', ROOT/'tests/e2e/node_modules/@playwright/test/cli.js', 'test', '--config', ROOT/'tests/e2e/work-dashboard.config.ts', '--grep', 'open original|@narrow'], 200, cwd=ROOT/'tests/e2e', extra={'MAPS_E2E_RUN_DIR': str(out/'browser'), 'MAPS_WORK_DASHBOARD_ORIGIN': origin, 'PLAYWRIGHT_BROWSERS_PATH': str(ROOT/'.tools/playwright-browsers')})
            stats = json.loads((out/'browser/playwright.json').read_text())['stats']
            require(stats['expected'] == 3 and stats['unexpected'] == 0 and stats['skipped'] == 0 and stats['flaky'] == 0, 'browser_inventory_incomplete')
            report['browser_stats'] = stats
        call('contracts-check', ['make', 'contracts-check'])
        call('repository-guard', ['python3', 'scripts/dev/repository_guard.py'])
        call('diff-check', ['git', 'diff', '--check'])
        report['status'] = 'passed'
    except Exception as failure:
        report['status'] = 'failed'
        cause = str(failure) if isinstance(failure, RuntimeError) and re.fullmatch(r'[a-z0-9_]+', str(failure)) else 'verification_failed'
        report['errors'].append(cause)
    finally:
        for process in reversed(processes):
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=3)
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        for log in logs:
            log.close()
        if any(sha(ROOT/name) != digest for name, digest in report.get('inputs_sha256', {}).items()):
            report['status'] = 'failed'
            report['errors'].append('source_drift')
        report['elapsed_seconds'] = round(time.monotonic()-started, 3)
        stage_event(out, rid, 'final', report['status'], operation='checklist_reconciliation', elapsed_seconds=report['elapsed_seconds'], error_kind='none' if report['status'] == 'passed' else 'verification_failed')
        report['artifacts_sha256'] = {str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file() and p.name != 'report.json'}
        write(out/'report.json', report)
    print(json.dumps(dict(status=report['status'], evidence=str((out/'report.json').relative_to(ROOT)), errors=report['errors'], elapsed_seconds=report['elapsed_seconds']), indent=2))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
