"""Validate the owned P05 browser runs and reconcile accepted procedure state."""
import base64
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path.cwd()
REVIEW = Path('execution/maps-priority/p05-p03-nine')
PLAN = Path('execution/CURRENT-BATCH.json')
STATE = Path('execution/STATE.json')
CHECKPOINT = Path('execution/CHECKPOINT.json')
SCOPE = 'Original procedure passed on the owned synthetic Caddy, Java IdentityService, Java ApiGateway, Go edge and PostGIS composition.'
LIMITATIONS = ['Owned synthetic inputs and desktop Chromium on one local review composition; not production readiness.',
 'P05-T005..T008 forged credentials are produced by the owned-fixture tool internal/identity/fixture_credential_test.go, which re-signs a live relay\'s own claims with one targeted change; Identity does not issue them.',
 'P05-T009 rotation is a configuration change plus restart, as documented in IdentityService docs/maps-identity.md; there is no live key reload.',
 'P03-T008 stops one dependency at a time inside the owned Compose project; it does not cover host or network partitions.']
SPEC = 'tests/e2e/maps-live/p05-authorization.spec.ts'
FINAL_GREP = ['original P05-T00[5-7]|original P05-T013|original P05-T027','original P05-T008','original P05-T009','original P03-T0']
REGRESSIONS = set()


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ref(path):
    return {'path': str(path), 'sha256': sha(path)}


def dump(path, value, indent=2):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=indent, ensure_ascii=False)+'\n')


def specs(suites):
    for suite in suites:
        yield from suite.get('specs', [])
        yield from specs(suite.get('suites', []))


def package_provenance(images):
    result = {}
    for name, info in images['java'].items():
        jar = ROOT.parent/info['repository']/'target'/(
            {'identity': 'identity-service', 'gateway': 'api-gateway'}[name]+'-0.0.1-SNAPSHOT.jar'
        )
        assert sha(jar) == info['jar_sha256'], name
        with zipfile.ZipFile(jar) as archive:
            result[name] = {
                Path(lib).name: hashlib.sha256(archive.read(lib)).hexdigest()
                for lib in archive.namelist() if re.search(r'/((?:common-[^/]+|spring-security-crypto)[^/]*)\.jar$', lib)
            }
    return result



REGRESSION_RUNS = ['evidence/integration/java-identity/browser/20261117T160014.680392Z','evidence/integration/java-identity/browser/20261117T160945.801333Z']
ATTACH = {f'{s.lower()}-observations':[s] for s in ['P05-T005','P05-T006','P05-T007','P05-T008','P05-T009','P05-T013','P05-T027','P03-T008','P03-T010']}


def read_runs(stack, browsers, ids):
    owned = load(stack/'result.json')
    images = load(stack/'images-final.json')
    assert owned['stack_exit'] == owned['browser_exit'] == 0
    assert owned['cleanup'] == {'volume': 0, 'network': 0, 'sentinel': 0, 'containers': 0}
    assert [r['exit'] for r in owned['browser_runs']] == [0]*len(browsers) and [r['grep'] for r in owned['browser_runs']] == FINAL_GREP
    assert len(browsers) == 4
    found = {}
    for browser in browsers:
        runtime = load(browser/'report.json')
        assert runtime['status'] == 'passed' and not runtime['errors'] and not runtime['certificate_exception']
        assert runtime['inputs_sha256'][SPEC] == sha(SPEC)
        assert all(runtime['docker_images'][name] == item['image_id'] for name, item in (images['java']|images['go']).items())
        entries = list(specs(load(browser/'playwright.json')['suites']))
        assert runtime['passed_cells'] == len(entries)
        for spec in entries:
            test, = spec['tests']
            result, = test['results']
            assert result['status'] == 'passed', spec['title']
            receipt, = (a for a in result['attachments'] if a['name'] in ATTACH)
            sids = ATTACH[receipt['name']]
            body = json.loads(base64.b64decode(receipt['body']))
            for sid in sids:
                assert sid in spec['title'] and (sid in ids or sid in REGRESSIONS) and sid not in found
                found[sid] = (result, body, browser.name)
    assert set(found) == set(ids) | REGRESSIONS, sorted(set(ids) | REGRESSIONS - set(found))
    p05 = [sid for sid in found if sid.startswith('P05')]
    # Each P05 browser group ran the same shared-actor beforeAll; every group's matrix must carry the full actor set.
    matrices = [found[sid][1]['fixture'] for sid in p05]
    assert len(matrices) == len(p05) == 7
    matrix = matrices[0]
    for m in matrices:
        assert set(m['actors']) == set(matrix['actors']) and m['publisher'] == {**matrix['publisher'],'request_ids':m['publisher']['request_ids']}
    for sid in ['P03-T008','P03-T010']:
        env = found[sid][1]['environment']
        assert env['images']['edge'] == images['go']['edge']['image_id'] and env['images']['identity'] == images['java']['identity']['image_id']
        sentinel = found[sid][1]['sentinel']
        if sid == 'P03-T008':
            assert sentinel['matches_recorded'] is True and all(v['sentinel_unchanged'] and not v['manual_data_deletion'] for v in found[sid][1]['variants'].values())
            assert set(found[sid][1]['variants']) == {'identity','identity-database','database'}
        else:
            assert sentinel['before'] == sentinel['after'] and sentinel['before']['matches_recorded'] is True
    assert set(matrix['actors']) == {'anonymous','viewer','editor-a','editor-b','publisher','revoked','machine'}
    assert matrix['subjects_distinct'] == 5 and matrix['revoked_session_replay'] == 401
    publisher, machine = matrix['publisher'], matrix['machine']
    assert publisher['otp_only'] == 404 and publisher['otp_and_password'] == 200 and publisher['publication'] == 'published'
    assert machine['scope'] == 'jobs:execute' and machine['executed'] == machine['result_visible_to_initiator'] == 200
    assert machine['grant_revoked'] == machine['java_session_revoked'] == 404
    assert machine['expected_document'] is True
    assert machine['denied_results'] == 0 and machine['successful_completion_audits'] == 1
    return owned, images, found, matrix


def main(stack, browsers):
    plan = load(PLAN)
    ids = [t['scenario_id'] for t in plan['targets'] if not t.get('blocker')]
    blocked = [t['scenario_id'] for t in plan['targets'] if t.get('blocker')]
    assert blocked == []
    owned, images, found, matrix = read_runs(stack, browsers, ids)
    ledger_path = Path(plan['ledger_path'])
    ledger, state, checkpoint = map(load, (ledger_path, STATE, CHECKPOINT))
    rows = {row['scenario_id']: row for row in ledger['rows']}
    assert all(rows[sid]['status'] != 'passed' for sid in ids)
    assert {key: ledger[key] for key in plan['baseline_counts']} == plan['baseline_counts']
    sources = [SPEC, 'tests/e2e/maps-live/fixtures.ts', 'tests/e2e/package-lock.json',
               'scripts/e2e/maps_session.py','internal/identity/java_relay.go','internal/identity/java_store.go',
               'internal/identity/java_readiness.go','internal/identity/java_client.go','internal/identity/fixture_credential_test.go',
               'internal/platform/server/server.go','cmd/maps-edge/main.go','internal/access/access.go','internal/publicmaps/hosting.go',
               'internal/mapassets/assets.go','tests/e2e/maps-live.config.ts']
    sources += [str(p) for p in sorted((REVIEW/'harness').glob('*.snapshot'))]
    inputs = {file: sha(file) for file in sources}
    proof = REVIEW/'VERIFICATION.json'
    import subprocess
    head = subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip()
    go_diff = subprocess.run(['git','diff','--name-only',images['maps_head'],head,'--','internal','cmd','go.mod','go.sum','deploy','config'],capture_output=True,text=True,check=True).stdout.split()
    assert go_diff == [], go_diff
    runtime = {'evidence_commit':head,'go_images_built_at':images['maps_head'],'go_and_config_paths_changed_since_image_build':go_diff,
               'web_bundle':'built from the evidence commit working tree at stack start; served bytes in the browser report served_web_sha256'}
    dump(proof, {'status':'passed','scope':SCOPE,'verified_procedures':ids,'runtime_source':runtime,
                 'reviewed_go_source_sha256':inputs,'java':images['java'],'go':images['go'],
                 'packaged_shared_libraries_sha256':package_provenance(images),
                 'browser_reports':[ref(browser/'report.json') for browser in browsers],
                 'browser_result_details':[ref(browser/'playwright.json') for browser in browsers],
                 'stack_reports':[ref(stack/'images.json'),ref(stack/'images-final.json'),ref(stack/'result.json')],
                 'regression_runs':[ref(Path(p)/'playwright.json') for p in REGRESSION_RUNS],
                 'actor_matrix':matrix,'fixture_cleanup':owned['cleanup'],
                 'regressions':{'scope':'P05/P08 shared-actor suite (23 passed) plus P05-T010/T012/T025 in a separate group after a sign-in budget 429 from the regression grouping','runs':REGRESSION_RUNS},
                 'red_checks':[ref(p) for p in sorted(REVIEW.glob('red-*.json'))],
                 'retained_failures':[ref(p) for p in sorted(REVIEW.glob('first-failure*.json'))],
                 'production_ready':False})
    texts = {}
    profile = 'Verified original procedure on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS fixture (P05 targets with the shared MFA publisher and scoped worker matrix).'
    for target in plan['targets']:
        sid = target['scenario_id']
        if sid not in ids:
            continue
        check, validation = Path(rows[sid]['checklist_path']), Path(rows[sid]['validation_path'])
        for doc in (check, validation):
            texts.setdefault(doc, doc.read_text())
        result, observed, run_id = found[sid]
        evidence_dir = Path('evidence/'+sid[:3]+'/scenarios')/sid/'p05-p03-nine'
        observation = evidence_dir/'observations.json'
        manifest = evidence_dir/'manifest.json'
        assert not manifest.exists()
        dump(observation, observed)
        start = datetime.fromisoformat(result['startTime'].replace('Z','+00:00'))
        dump(manifest, {'schema_version':1,'id':sid,'status':'passed','scope':SCOPE,
                         'command':['P0508_BUDGET=1200','python3','.tools/p0503-nine/run.py',*FINAL_GREP],
                         'started_at_utc':start.isoformat(),'finished_at_utc':(start+timedelta(milliseconds=result['duration'])).isoformat(),
                         'inputs_sha256':inputs,'artifacts':[ref(observation),ref(proof)],'limitations':LIMITATIONS})
        rows[sid].update(status='passed',decision=SCOPE,verified_receipt=str(manifest))
        previous = state['scenarios'].get(sid)
        state['scenarios'][sid] = {'status':'passed','scope':SCOPE,'evidence_path':str(manifest),'run_id':run_id}
        if previous:
            state['scenarios'][sid]['previous_state'] = previous
        target.pop('blocker',None)
        target['remaining_work'] = [profile]
        target.setdefault('supporting_reports', []).append(ref(proof))
        for key, mapping in target['acceptance_mapping'].items():
            checks = mapping.pop('remaining_checks', [])
            if checks:
                mapping.setdefault('existing_coverage', []).append(profile if key=='preconditions:0' else f'Current original-procedure assertions passed. See {manifest}.')
        texts[check], changed = re.subn(r'- \[ \] `'+sid+r'`([^\n]*)',lambda m:'- [x] `'+sid+'`'+m[1],texts[check])
        assert changed == 1, sid
        texts[validation], changed = re.subn(r'(### '+sid+r'[^\n]*\n\n)\*\*Status:\*\*[^\n]+?(?= \*\*Category:\*\*)',
            lambda m:m[1]+'**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../'+str(manifest)+').',texts[validation])
        assert changed == 1, sid

    count = len(ids)
    ledger['current_passed'] += count
    ledger['new_passed'] += count
    ledger['remaining'] -= count
    counts = {key: ledger[key] for key in plan['baseline_counts']}
    assert counts == {'current_passed':462,'new_passed':123,'remaining':45}
    projection = REVIEW/'REMAINING.json'
    dump(projection, {'counts':counts,'ledger':str(ledger_path),
                       'remaining_procedures':[{'scenario_id':r['scenario_id'],'owner':r['owner'],'status':r['status']}
                                               for r in ledger['rows'] if r['status']!='passed'],
                       'production_ready':False})
    next_action = 'Batch maps-p05-p03-nine closed nine originals (P05-T005..T009, P05-T013, P05-T027, P03-T008, P03-T010). Choose the next dependency-ready original batch from REMAINING.json.'
    for record in [state, checkpoint]:
        record['current_maps_remaining_projection'] = str(projection)
        record['next_safe_action'] = next_action
        record['current_maps_p05_p03_nine'] = {'status':'complete_pending_finish','checkpoint':str(REVIEW/'CHECKPOINT.json'),'counts':counts,'open':[]}
    plan['status']='unfinished'
    dump(ledger_path,ledger)
    dump(STATE,state)
    dump(CHECKPOINT,checkpoint)
    dump(PLAN,plan,indent=1)
    dump(REVIEW/'CHECKPOINT.json',{'status':'unfinished','batch_id':plan['batch_id'],'counts':counts,'original_passes_added':count,
                                  'closed_targets':ids,'remaining_targets':[],'verification':str(proof),
                                  'finish':str(REVIEW/'finish.json'),'production_ready':False})
    for doc, text in texts.items():
        doc.write_text(text)
    print(json.dumps(counts))


if __name__ == '__main__':
    main(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
