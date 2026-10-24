#!/usr/bin/env python3
"""Admit scoped P03-T018 and current regressions; preserve canonical history."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['telemetry','ci','rejections','tls','recovery','browser','lifecycle','hygiene']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--prior-failure', type=Path, action='append', default=[])
    args = parser.parse_args()
    records, paths = {}, {}
    predicates = dict(telemetry=lambda d:d.get('status')=='passed' and len(d['cases_passed'])==5,
                      ci=lambda d:d.get('passed') is True,
                      rejections=lambda d:d.get('passed') is True and len(d['commands'])==2 and all(c['exit_code'] for c in d['commands']),
                      tls=lambda d:d.get('outcome')=='passed_bounded_https_and_infrastructure_recovery' and d['https_observations'].get('internal_metrics_publicly_denied') is True and d['after_recovery_observations'].get('internal_metrics_publicly_denied') is True,
                      recovery=lambda d:d.get('outcome')=='passed_infrastructure_dependency_recovery',
                      browser=lambda d:d.get('outcome')=='passed_foundation_browser_e2e' and d['selection']['kind']=='full_foundation_inventory' and d['stats']['expected']==60 and not any(d['stats'][k] for k in ['unexpected','skipped','flaky']),
                      lifecycle=lambda d:d.get('status')=='passed' and len(d['cases_passed'])==8,
                      hygiene=lambda d:d.get('status')=='passed' and len(d['cases_passed'])==5)
    for name in predicates:
        path = getattr(args, name).resolve()
        path.relative_to(ROOT/'evidence/P03')
        record = json.loads(path.read_text())
        if record.get('errors') or not predicates[name](record):
            raise ValueError('Incomplete/failed '+name+' evidence')
        for relative, digest in record['inputs_sha256'].items():
            if sha(ROOT/relative) != digest:
                raise ValueError('Changed current '+name+' input '+relative)
        for relative, digest in record['artifacts_sha256'].items():
            if sha(path.parent/relative) != digest:
                raise ValueError('Changed current '+name+' artifact '+relative)
        paths[name], records[name] = path, record

    telemetry = records['telemetry']
    if not telemetry.get('independent_volume_preserved') or not telemetry.get('original_sources_and_locks_preserved') or telemetry.get('actual_process_http_requests')!=16:
        raise ValueError('Missing actual-process/privacy preservation proof')
    if [p['phase'] for p in records['recovery']['phases']] != ['initial','database-down','database-up','cache-down','cache-up','cancelled']:
        raise ValueError('Missing dependency recovery phase')
    # CI and the integration-tag compilation cover unchanged DB code. The six
    # native W04 cases are intentionally reused; this continuation changed no SQL,
    # DB/credential capability or migration operator implementation.
    allowed = {'internal/edge/handler.go','internal/spatial/handler.go','internal/routing/handler.go',
               'internal/platform/httpapi/http.go','internal/platform/server/server.go',
               'contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts',
               'deploy/Caddyfile.production.example','scripts/dev/prepare_stack.py',
               'scripts/implementation/probe_tls_recovery.py','Makefile','docs/development/README.md'}
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit = ROOT/'evidence/P03/telemetry-records'/stamp
    audit.mkdir(parents=True)
    tracker_path, state_path = ROOT/'docs/implementation-plan/PLAN-TRACKER.json', ROOT/'execution/STATE.json'
    tracker, state = json.loads(tracker_path.read_text()), json.loads(state_path.read_text())
    work = {row['id']:row for row in tracker['work_packages']}
    inputs, artifacts = {str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),
                         'docs/development/README.md':sha(ROOT/'docs/development/README.md')}, {}
    for name, record in records.items():
        path = paths[name]
        inputs.update(record['inputs_sha256'])
        inputs[str(path.relative_to(ROOT))] = sha(path)
        artifacts[str(path.relative_to(ROOT))] = sha(path)
        for relative, digest in record['artifacts_sha256'].items():
            artifacts[str((path.parent/relative).relative_to(ROOT))] = digest
    failures = []
    for path in args.prior_failure:
        path = path.resolve()
        path.relative_to(ROOT/'evidence/P03')
        prior = json.loads(path.read_text())
        if not prior.get('errors'):
            raise ValueError('Expected a preserved failed attempt')
        artifacts[str(path.relative_to(ROOT))] = sha(path)
        for relative, digest in prior['artifacts_sha256'].items():
            child = path.parent/relative
            if sha(child) != digest:
                raise ValueError('Preserved failure artifact changed')
            artifacts[str(child.relative_to(ROOT))] = digest
        failures.append(str(path.relative_to(ROOT)))
    limitations = ['Local foundation telemetry only; JSON request/server and child handler spans are not distributed DB/engine traces or remote collector acceptance.',
                   'The ordinary CI schema checks include one explicitly injected synthetic panic endpoint alongside 50 foundation HTTP observations.',
                   'Six unchanged native W04 database cases are reused; current race tests and integration-tag compilation pass. Other named regressions were actually rerun.',
                   'Original telemetry-oracle and browser environment/diagnostic failures are retained. Only the separately recorded fresh 60-cell browser run is accepted.',
                   'No source admission, identity/data recovery, authentication redirects, physical constrained-resource/device or production acceptance. OG04 remains in progress.']
    prepared, changes = [], []
    for group in ['work_packages','scenarios']:
        for identifier, row in state[group].items():
            if row.get('status') not in ['locally_verified','passed'] or not row.get('evidence_path'):
                continue
            path = ROOT/row['evidence_path']
            prior = json.loads(path.read_text())
            drift = {relative for relative, digest in prior['inputs_sha256'].items() if sha(ROOT/relative)!=digest}
            if not drift:
                continue
            if not identifier.startswith('P03-') or not drift <= allowed:
                raise ValueError('Unrelated acceptance drift '+identifier+': '+str(sorted(drift)))
            for item in prior['artifacts']:
                if sha(ROOT/item['path']) != item['sha256']:
                    raise ValueError('Historical evidence changed '+item['path'])
            context = dict(id=identifier, previous_manifest_sha256=sha(path), changed_inputs=sorted(drift),
                           current_reports={name:str(p.relative_to(ROOT)) for name,p in paths.items()},
                           reused_evidence='W04 SQL/database/native role and migration cases are unchanged and reused; all application HTTP/readiness/TLS/lifecycle/hygiene and rendered foundation boundaries have current regressions.')
            context_path = audit/(identifier+'-refresh.json')
            context_path.write_text(json.dumps(context,indent=2)+'\n')
            relative = str(context_path.relative_to(ROOT))
            proof = {**prior, 'finished_at_utc':now, 'command':['python3',*sys.argv],
                     'inputs_sha256':{**prior['inputs_sha256'],**inputs,relative:sha(context_path)},
                     'artifacts':[dict(path=p,sha256=d) for p,d in sorted({**{a['path']:a['sha256'] for a in prior['artifacts']},**artifacts,relative:sha(context_path)}.items())],
                     'limitations':[*prior['limitations'],*limitations]}
            issues = evidence_errors(ROOT, proof, proof['inputs_sha256'])
            if issues:
                raise ValueError(str(issues))
            prepared.append((group,identifier,row,path,proof))
            changes.append(context)
    target = ROOT/'evidence/P03/scenarios/P03-T018/manifest.json'
    proof = dict(schema_version=1,id='P03-T018',status='passed',scope='Native request/server and child-handler spans, safe error correlation, finite internal metrics, synthetic private-canary rejection on actual HTTP success/error/panic/cancel/concurrent paths and three real loopback services.',
                 command=['make','telemetry-test'],started_at_utc=telemetry['started_at_utc'],finished_at_utc=now,
                 inputs_sha256=inputs,artifacts=[dict(path=p,sha256=d) for p,d in sorted(artifacts.items())],limitations=limitations)
    issues = evidence_errors(ROOT, proof, inputs)
    if issues:
        raise ValueError(str(issues))

    def save(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            history = path.parent/'history'
            history.mkdir(exist_ok=True)
            (history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')

    for group, identifier, row, path, value in prepared:
        save(path, value)
        if group=='work_packages':
            row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now)
            work[identifier]['last_validated_at_utc'] = now
        else:
            row.update(run_id=stamp,evidence_kind='current_scoped_regressions_with_explicit_database_evidence_reuse')
    save(target, proof)
    state['scenarios']['P03-T018'] = dict(status='passed',scope='engineering_request_telemetry_privacy',evidence_path=str(target.relative_to(ROOT)),run_id=paths['telemetry'].parent.name)
    go_events = [json.loads(line) for line in (paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
    methods = sum(e.get('Action')=='pass' and 'Test' in e and '/' not in e['Test'] for e in go_events)
    observations = len((paths['ci'].parent/'http-observations.jsonl').read_text().splitlines())
    next_action = 'Continue remaining OG04 P03-T019 constrained-resource variants using isolated bounded fixtures; keep full T008 ready identity/data recovery and T010 auth redirects open until owning P04/P05 integrations. P04-W01/P05-W01 are dependency-eligible. Source follow-up stays parked; preserve originals, sources, existing previews, failures and active releases. No whole-unit lessons file or production readiness is due.'
    state.update(updated_at_utc=now,current_work_package_id='P03-W06',foundation_request_telemetry_evidence=str(paths['telemetry'].relative_to(ROOT)),
                 foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_readiness_recovery_evidence=str(paths['recovery'].relative_to(ROOT)),
                 foundation_lifecycle_evidence=str(paths['lifecycle'].relative_to(ROOT)),foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)),
                 foundation_lifecycle_cases_passed=8,application_service_tests_executed=methods,application_http_responses_validated=observations,
                 foundation_browser_e2e=dict(report=str(paths['browser'].relative_to(ROOT)),passed=60,kind='fresh_full_foundation_inventory_after_preserved_environment_failures',physical_device_acceptance=False,application_state_injection=False))
    checkpoint_path = ROOT/'execution/CHECKPOINT.json'
    checkpoint = json.loads(checkpoint_path.read_text())
    checkpoint.update(updated_at_utc=now,current_task_id='P03-W06',next_safe_action=next_action,
                      foundation_request_telemetry_evidence=state['foundation_request_telemetry_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'],
                      foundation_readiness_recovery_evidence=state['foundation_readiness_recovery_evidence'],foundation_tls_and_restart_evidence=str(paths['tls'].relative_to(ROOT)),
                      foundation_lifecycle_evidence=state['foundation_lifecycle_evidence'],foundation_hygiene_evidence=state['foundation_hygiene_evidence'],foundation_browser_evidence=str(paths['browser'].relative_to(ROOT)))
    checkpoint['failed_checks'] = [x for x in checkpoint['failed_checks'] if not x.startswith('OG04 whole-unit acceptance')]
    checkpoint['failed_checks'].append('OG04 whole-unit acceptance remains open: T008 ready identity/data integration, T010 authentication redirects and isolated constrained-resource T019 variants. T018 native telemetry privacy is locally verified.')
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n')
    state_path.write_text(json.dumps(state,indent=2)+'\n')
    checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    (audit/'receipt.json').write_text(json.dumps(dict(recorded_at_utc=now,command=sys.argv,accepted_scenario='P03-T018',refreshes=changes,
                                                   prior_failures=failures,go_top_level_tests=methods,http_schema_checks=observations,browser_cells=60,
                                                   reused_unchanged_native_database_cases=6,whole_unit_accepted=False),indent=2)+'\n')
    print(json.dumps(dict(evidence=str(audit.relative_to(ROOT)),accepted='P03-T018',refreshed=len(prepared),go_tests=methods,http_checks=observations,whole_unit_accepted=False),indent=2))


if __name__ == '__main__':
    main()
