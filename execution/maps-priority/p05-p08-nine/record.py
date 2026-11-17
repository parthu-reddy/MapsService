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
REVIEW = Path('execution/maps-priority/p05-p08-nine')
PLAN = Path('execution/CURRENT-BATCH.json')
STATE = Path('execution/STATE.json')
CHECKPOINT = Path('execution/CHECKPOINT.json')
SCOPE = 'Original procedure passed on the owned synthetic Caddy, Java IdentityService, Java ApiGateway, Go edge and PostGIS composition.'
LIMITATIONS = ['Owned synthetic inputs and desktop Chromium. P08 uses the self-authored hole/island coverage fixture, not actual India coverage. P05-T024 disables the account in the Java Identity database because no admin actor exists in the composition.']
SPEC = 'tests/e2e/maps-live/p05-authorization.spec.ts'
FINAL_GREP = 'original (P05-T0(01|03|14|15|17|21|23|24|29|30|31)|P08-T0(26|32|33|36))'
REGRESSIONS = {'P05-T001','P05-T003','P05-T014','P05-T015','P05-T017','P05-T021'}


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



ATTACH = {'p05-t023-observations':['P05-T023'],'p05-t024-observations':['P05-T024'],'p05-t030-observations':['P05-T030'],
          'p05-t031-observations':['P05-T031'],'p08-t026-observations':['P08-T026'],'p08-t032-observations':['P08-T032'],
          'p08-t033-observations':['P08-T033'],'p05-t029-p08-t036-observations':['P05-T029','P08-T036'],'p05-observations':None}


def read_runs(stack, browsers, ids):
    owned = load(stack/'result.json')
    images = load(stack/'images.json')
    assert owned['stack_exit'] == owned['browser_exit'] == 0
    assert owned['cleanup'] == {'volume': 0, 'network': 0, 'containers': 0}
    assert len(browsers) == 1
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
            sids = ATTACH[receipt['name']] or [re.search(r'original (P05-T\d{3}) ', spec['title']).group(1)]
            body = json.loads(base64.b64decode(receipt['body']))
            for sid in sids:
                assert sid in spec['title'] and (sid in ids or sid in REGRESSIONS) and sid not in found
                found[sid] = (result, body, browser.name)
    assert set(found) == set(ids) | REGRESSIONS, sorted(set(ids) | REGRESSIONS - set(found))
    matrices = [v[1]['fixture'] for v in found.values() if 'fixture' in v[1]]
    assert len(matrices) == len(found) and all(item == matrices[0] for item in matrices)
    matrix = matrices[0]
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
               'scripts/e2e/maps_session.py','internal/edge/areas.go','internal/identity/java_relay.go',
               'internal/identity/java_client.go','internal/delivery/handler.go','internal/delivery/jobs.go',
               'internal/delivery/person_jobs.go','internal/delivery/delegated_jobs.go','internal/access/access.go',
               'internal/access/export.go','internal/platform/database/sql/migrations/0034_delivery_job_relay.sql',
               'config/contracts/delivery.v1.json']
    sources += ['internal/delivery/job_list.go','internal/delivery/job_audit.go','internal/access/mutation.go','internal/areas/saved_http.go',
                'internal/areas/revisions.go','internal/publicmaps/hosting.go','tests/fixtures/areas/geometry.json','tests/e2e/maps-live.config.ts',
                'tests/map/session-controller.test.mjs','apps/web/src/session-controller.ts','apps/web/src/areas/AreaStudio.tsx',
                'apps/web/src/areas/useSavedAreas.tsx','apps/web/src/map/SaveSelection.tsx','apps/web/src/map/SavedRoutePanel.tsx',
                'apps/web/src/metadata/useMetadata.tsx','apps/web/src/roads/RoadPanel.tsx']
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
                 'stack_reports':[ref(stack/'images.json'),ref(stack/'result.json')],
                 'actor_matrix':matrix,'fixture_cleanup':owned['cleanup'],
                 'regressions':{sid:{'status':'passed','browser_run':found[sid][2]} for sid in sorted(REGRESSIONS)},
                 'red_checks':[ref(p) for p in sorted(REVIEW.glob('red-*.json'))],
                 'retained_failures':[ref(p) for p in sorted(REVIEW.glob('first-failure*.json'))],
                 'production_ready':False})
    texts = {}
    profile = 'Verified original procedure using the real MFA publisher and scoped worker on the owned Java/Go fixture.'
    for target in plan['targets']:
        sid = target['scenario_id']
        if sid not in ids:
            continue
        check, validation = Path(rows[sid]['checklist_path']), Path(rows[sid]['validation_path'])
        for doc in (check, validation):
            texts.setdefault(doc, doc.read_text())
        result, observed, run_id = found[sid]
        evidence_dir = Path('evidence/'+sid[:3]+'/scenarios')/sid/'p05-p08-nine'
        observation = evidence_dir/'observations.json'
        manifest = evidence_dir/'manifest.json'
        assert not manifest.exists()
        dump(observation, observed)
        start = datetime.fromisoformat(result['startTime'].replace('Z','+00:00'))
        dump(manifest, {'schema_version':1,'id':sid,'status':'passed','scope':SCOPE,
                         'command':['python3','.tools/p05-complete/run.py',FINAL_GREP],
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
    assert counts == {'current_passed':453,'new_passed':114,'remaining':54}
    projection = REVIEW/'REMAINING.json'
    dump(projection, {'counts':counts,'ledger':str(ledger_path),
                       'remaining_procedures':[{'scenario_id':r['scenario_id'],'owner':r['owner'],'status':r['status']}
                                               for r in ledger['rows'] if r['status']!='passed'],
                       'production_ready':False})
    next_action = 'Batch maps-p05-p08-nine closed nine originals. P13-T025 stays a separate task on P13-W03/P13-W06; choose the next dependency-ready original batch from REMAINING.json.'
    for record in [state, checkpoint]:
        record['current_maps_remaining_projection'] = str(projection)
        record['next_safe_action'] = next_action
        record['current_maps_p05_p08_nine'] = {'status':'complete_pending_finish','checkpoint':str(REVIEW/'CHECKPOINT.json'),'counts':counts,'open':[]}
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
