"""Reissue active P05/P08 receipts after the PR 24 review runtime checks."""
from datetime import datetime, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

submitted = Path('execution/maps-priority/p05-p08-nine')
review = Path('execution/maps-priority/pr-24-review')
plan_path = Path('execution/CURRENT-BATCH.json')
proof = review/'VERIFICATION.json'
spec = importlib.util.spec_from_file_location('submitted_recorder', submitted/'record.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
load, dump, ref = original.load, original.dump, original.ref
tested = '31a7fb5ab30b1a03cdb2c6f7aebcf347a3cf3137'
scope = 'Original procedure reverified on the owned synthetic Caddy, Java IdentityService, Java ApiGateway, Go edge and PostGIS composition.'

def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()

def main(stack, browser, native):
    plan = load(plan_path)
    ledger_path = Path(plan['ledger_path'])
    ledger = load(ledger_path)
    ids = [target['scenario_id'] for target in plan['targets']]
    owned, images, found, matrix = original.read_runs(stack, [browser], ids)
    browser_report = load(browser/'report.json')
    historical = load(submitted/'VERIFICATION.json')
    assert all(ref(Path(item['path'])) == item for key in ('browser_reports', 'browser_result_details', 'stack_reports') for item in historical[key])
    assert images['java'] == historical['java']
    assert images['maps_head'] == tested and not images['maps_dirty_paths']
    assert not git('diff', '--name-only', images['maps_head'], tested, '--', 'internal', 'cmd', 'go.mod', 'go.sum', 'deploy', 'config')
    managed_sources = {}
    for path, sha in browser_report['inputs_sha256'].items():
        if path.startswith('.tools/'):
            continue
        assert ref(Path(path))['sha256'] == sha, path
        assert hashlib.sha256(subprocess.check_output(['git', 'show', f'{tested}:{path}'])).hexdigest() == sha, path
        managed_sources[path] = sha
    native_report = load(native/'report.json')
    assert native_report['status'] == 'passed'
    native_log = native/'native-integration.stdout'
    for suffix in ('', '/GET', '/PUT'):
        assert '--- PASS: TestNativeAreaRevisions/SavedResponsesSerializeAuthorizationBeforeFirstByte'+suffix+' (' in native_log.read_text()
    native_source = 'internal/areas/revisions_native_integration_test.go'
    assert native_report['inputs_sha256'][native_source] == ref(Path(native_source))['sha256']
    assert not git('diff', '--name-only', tested, '--', 'apps/web', 'internal', 'tests', 'scripts/e2e')
    replay = found['P05-T031'][1]['replay_authorised_before_revoke']
    assert replay['revoke_blocked_by_snapshot_reader'] and replay['response_pending_at_barrier'] and replay['status'] == 200
    assert found['P08-T036'][1]['expired_save']['api_status'] == 401
    assert found['P05-T030'][1]['authenticated_sql_query_statuses'] == [400, 400]
    assert found['P08-T033'][1]['timeline']['delivered_held_response'] > found['P08-T033'][1]['timeline']['revoked']
    inputs = {path: ref(Path(path))['sha256'] for path in historical['reviewed_go_source_sha256']}
    inputs.update({native_source: ref(Path(native_source))['sha256'],
                   'internal/areas/saved_view.go': ref(Path('internal/areas/saved_view.go'))['sha256'],
                   'internal/areas/overlay.go': ref(Path('internal/areas/overlay.go'))['sha256'],
                   'internal/access/page.go': ref(Path('internal/access/page.go'))['sha256']})
    for path in (review/'harness').iterdir():
        inputs[str(path)] = ref(path)['sha256']
    dump(proof, {
        'status': 'passed', 'scope': scope, 'reviewed_commit': tested, 'verified_procedures': ids,
        'backend_production_source_changes_since_image_build': [],
        'go_images_built_at': images['maps_head'], 'go': images['go'], 'java': images['java'],
        'packaged_shared_libraries_sha256': historical['packaged_shared_libraries_sha256'],
        'browser_and_web_source_sha256': managed_sources, 'receipt_inputs_sha256': inputs,
        'submitted_verification': ref(submitted/'VERIFICATION.json'),
        'browser_reports': [ref(browser/'report.json'), ref(browser/'playwright.json')],
        'stack_reports': [ref(stack/'images.json'), ref(stack/'result.json')],
        'native_reports': [ref(native/'report.json'), ref(native_log)],
        'actor_matrix': matrix, 'fixture_cleanup': owned['cleanup'],
        'regressions': sorted(original.REGRESSIONS),
        'distinct_browser_tests': browser_report['passed_cells'],
        'local_checks': [ref(p) for p in sorted((review/'checks').iterdir())],
        'production_ready': False,
    })
    rows = {row['scenario_id']: row for row in ledger['rows']}
    state_path, checkpoint_path = Path('execution/STATE.json'), Path('execution/CHECKPOINT.json')
    state, checkpoint = load(state_path), load(checkpoint_path)
    for target in plan['targets']:
        sid = target['scenario_id']
        row = rows[sid]
        assert row['status'] == 'passed'
        previous_receipt = row['verified_receipt']
        evidence = Path(previous_receipt).parent.with_name('pr-24-review')
        observations = evidence/'observations.json'
        manifest = evidence/'manifest.json'
        result, seen, run_id = found[sid]
        dump(observations, seen)
        start = datetime.fromisoformat(result['startTime'].replace('Z', '+00:00'))
        dump(manifest, {
            'schema_version': 1, 'id': sid, 'status': 'passed', 'scope': scope,
            'command': ['env', 'P0508_BUDGET=670', 'python3', '.tools/pr24-review/run.py', original.FINAL_GREP],
            'started_at_utc': start.isoformat(),
            'finished_at_utc': (start+timedelta(milliseconds=result['duration'])).isoformat(),
            'inputs_sha256': inputs, 'artifacts': [ref(observations), ref(proof)],
            'limitations': original.LIMITATIONS,
        })
        row.update(decision=scope, verified_receipt=str(manifest))
        previous = state['scenarios'][sid]
        state['scenarios'][sid] = dict(status='passed', evidence_path=str(manifest), scope=scope, run_id=run_id, previous_state=previous)
        target['supporting_reports'] = [ref(proof)]
        for mapping in target['acceptance_mapping'].values():
            mapping['existing_coverage'] = [text.replace(previous_receipt, str(manifest)) for text in mapping['existing_coverage']]
        target['remaining_work'] = ['Recorded original acceptance in '+str(manifest)+'.']
        validation = Path(row['validation_path'])
        text, changes = re.subn(r'(### '+sid+r'[^\n]*\n\n[^\n]*)'+re.escape(previous_receipt),
                                lambda m: m[1]+str(manifest), validation.read_text())
        assert changes == 1, sid
        validation.write_text(text)
    counts = {key: ledger[key] for key in plan['baseline_counts']}
    assert counts == {'current_passed': 453, 'new_passed': 114, 'remaining': 54}
    next_action = 'Nine P05/P08 originals reverified in PR #24. P13-T025 stays separate on P13-W03/P13-W06. Select the next dependency-ready originals from the current remaining-work projection.'
    for file, content in [(state_path, state), (checkpoint_path, checkpoint)]:
        content['next_safe_action'] = next_action
        content['current_maps_p05_p08_nine'] = dict(status='complete', checkpoint=str(review/'CHECKPOINT.json'), counts=counts, open=[])
        dump(file, content)
    dump(review/'CHECKPOINT.json', dict(status='complete', batch_id=plan['batch_id'], counts=counts,
         original_passes_added=len(ids), closed_targets=ids, remaining_targets=[], verification=str(proof),
         finish=str(review/'finish.json'), production_ready=False))
    plan.update(status='complete', review=str(review/'DECISIONS.md'))
    dump(plan_path, plan, indent=1)
    dump(ledger_path, ledger)

if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
