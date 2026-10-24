#!/usr/bin/env python3
"""Admit the W02 matrix only; preserve failures, proof versions and other gates."""
from pathlib import Path
import argparse,datetime,hashlib,json,sys
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(path):
    path.resolve().relative_to(ROOT/'evidence');r=json.loads(path.read_text())
    for p,h in r['inputs_sha256'].items():
        if sha(ROOT/p)!=h:raise ValueError('input drift '+p)
    for p,h in r['artifacts_sha256'].items():
        if sha(path.parent/p)!=h:raise ValueError('artifact drift '+p)
    if r.get('errors'):raise ValueError('report has errors')
    return r
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native',type=Path,required=True);p.add_argument('--regressions',type=Path,required=True);args=p.parse_args()
    paths={'native':args.native.resolve(),'regressions':args.regressions.resolve()};reports={k:read(v) for k,v in paths.items()}
    for name,path in reports['regressions']['reports'].items():paths[name]=(ROOT/path).resolve();reports[name]=read(paths[name])
    if reports['native'].get('status')!='passed' or len(reports['native'].get('cases_passed',[]))!=10 or not reports['native'].get('originals_preserved'):raise ValueError('incomplete native matrix')
    if reports['regressions'].get('status')!='passed' or set(reports['regressions']['reports'])!={'database','ingestion','postal','quality','osm','jobs','lifecycle','hygiene','ci'}:raise ValueError('incomplete regressions')
    if reports['database'].get('outcome')!='passed_database_foundation' or len(reports['database']['integration_cases_passed'])!=6:raise ValueError('database inventory')
    for name,number in [('ingestion',9),('postal',10),('quality',11),('osm',8),('jobs',10),('hygiene',5)]:
        if reports[name].get('status')!='passed' or len(reports[name].get('cases_passed',[]))!=number:raise ValueError(name+' inventory')
    if reports['lifecycle'].get('status')!='passed' or len(reports['lifecycle'].get('cases_passed',[]))!=8 or reports['ci'].get('passed') is not True:raise ValueError('lifecycle/CI incomplete')
    expected_lifecycle=Counter({('cli-doctor',1):1,('cli-up',1):2,('cli-fixtures',1):1,('cli-reset',1):1,('signal-documented-fixtures',130):1})
    if Counter((c['name'],c['exit_code']) for c in reports['lifecycle']['commands'] if c.get('exit_code',0))!=expected_lifecycle:raise ValueError('unexpected lifecycle negative-control inventory')
    for name,r in reports.items():
        for c in r['commands']:
            if c.get('exit_code',0) and not (name=='hygiene' and c.get('name')=='forced-input-guard' and c['exit_code']==1) and not (name=='lifecycle' and (c['name'],c['exit_code']) in expected_lifecycle):raise ValueError('command failure '+name)
    native=(paths['native'].parent/'native.stdout').read_text()
    for marker in ['observed two database lock waiters','edit held resource lock through domain commit']:
        if marker not in native:raise ValueError('missing observed lock ordering')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=datetime.datetime.now(datetime.timezone.utc).isoformat();audit=ROOT/'evidence/P05/permission-acceptance'/stamp;audit.mkdir(parents=True)
    statepath=ROOT/'execution/STATE.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';state=json.loads(statepath.read_text());tracker=json.loads(trackerpath.read_text());work={r['id']:r for r in tracker['work_packages']}
    if any(work[d]['status']!='locally_verified' for d in work['P05-W02']['dependencies']):raise ValueError('prerequisite incomplete')
    inputs={};artifacts={}
    for name,r in reports.items():
        inputs.update(r['inputs_sha256']);artifacts[str(paths[name].relative_to(ROOT))]=sha(paths[name])
        for path,h in r['artifacts_sha256'].items():artifacts[str((paths[name].parent/path).relative_to(ROOT))]=h
    for p,h in reports['native']['original_source_sha256'].items():
        if sha(ROOT/p)!=h:raise ValueError('original source changed')
        inputs[p]=h
    for path in [Path(__file__),ROOT/'Makefile',ROOT/'docs/development/PERMISSIONS.md']:inputs[str(path.relative_to(ROOT))]=sha(path)
    history=[]
    for folder in ['evidence/P05/permission-runs','evidence/P05/permission-regressions']:
        for path in (ROOT/folder).glob('*/report.json'):
            if path.resolve() in paths.values():continue
            history.append(str(path.relative_to(ROOT)));artifacts[str(path.relative_to(ROOT))]=sha(path)
            prior=json.loads(path.read_text())
            for p,h in prior['artifacts_sha256'].items():
                if sha(path.parent/p)!=h:raise ValueError('historical artifact changed')
                artifacts[str((path.parent/p).relative_to(ROOT))]=h
    # Exact permissible edits to previously hashed inputs; the SQL migration
    # and new packages are additive and exercised in the current native runs.
    suffix=b'\n.PHONY: permissions-test\npermissions-test:\n\t$(PYTHON) scripts/implementation/probe_permissions.py\n'
    make=(ROOT/'Makefile').read_bytes()
    if not make.endswith(suffix):raise ValueError('unexpected Makefile shape')
    baseline={'Makefile':hashlib.sha256(make[:-len(suffix)]).hexdigest()}
    file='internal/platform/database/database_test.go';baseline[file]=hashlib.sha256((ROOT/file).read_text().replace('len(migrations) != 5','len(migrations) != 4').encode()).hexdigest()
    file='internal/platform/database/native_integration_test.go';old=(ROOT/file).read_text()
    for after,before in [('result.Versions != 5','result.Versions != 4'),('applied != 5','applied != 4'),('!= "5"','!= "4"'),('migration{6, "0006_injected_failure.sql"','migration{5, "0005_injected_failure.sql"'),('intentional migration 0006 failed','intentional migration 0005 failed'),("VALUES(6,'0006_unknown.sql'","VALUES(5,'0005_unknown.sql'"),('WHERE version=6','WHERE version=5'),('migration{6, "0006_cancel.sql"','migration{2, "0002_cancel.sql"')]:old=old.replace(after,before)
    baseline[file]=hashlib.sha256(old.encode()).hexdigest()
    reuse='W02 adds the spatial authority migration 0005, a Go permission primitive and an opaque BFF-principal adapter. Original migrations, login/session handlers, application routes, OpenAPI, frontend, dependency locks and existing parser/engine code are unchanged. Current six-case database and affected ingestion/postal/quality/OSM/jobs/lifecycle/hygiene/CI regressions exercise the new migrated build. Only the appended Makefile target and migration-count/future-version native assertions change previously hashed inputs. Prior browser, identity protocol, TLS/readiness, telemetry, resource-failure and engine evidence is reused in its original scope; no fresh rendered or production acceptance is claimed. Domain permissions are verified through a labelled native fixture adapter; product routes remain for W03 and their owning integrations.'
    prepared=[]
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if group=='work_packages' and identifier=='P05-W02':continue # Replaced below, with its previous proof version retained.
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={p:dict(before=h,after=sha(ROOT/p)) for p,h in prior['inputs_sha256'].items() if sha(ROOT/p)!=h}
            if not drift:continue
            if set(drift)-set(baseline):raise ValueError('unexpected prior drift '+identifier+str(drift))
            for p in drift:
                if drift[p]['before']!=baseline[p]:raise ValueError('unrecognised prior input '+identifier+' '+p)
            for artifact in prior['artifacts']:
                if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('prior artifact changed')
            context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs=drift,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
            value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{p:d['after'] for p,d in drift.items()},rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,value))
    limitations=[
      'W02 native spatial authority engineering only. Real BFF sessions and nonprivileged database logins exercise tiny synthetic domain documents. The HTTP fixture is compiled only with integration tests and is never mounted by a product binary. No rendered user journey or P08 geometry/API completion is claimed.',
      'T001-T004 and T023 have supporting matrix/lock evidence at this primitive boundary; complete owning product endpoints, alternate representations and W05 revocation/session scenarios remain open. No new full scenario is marked passed.',
      'Publication here changes only a synthetic authority record and redacted transactional journal. General idempotent audit/outbox, CSRF/CORS/limits, machine clients, jobs/alternate paths, recovery reconciliation and client state clearing remain with W03-W05/P13. Real publication remains gated by G-PUBLICATION-RETENTION and source rights.',
      'Approvals are separate trusted operator database state, not provider claims. No production authority or support policy is provisioned. The verified-principal interface is an in-process boundary; no cross-service identity protocol is implied.',
      'Grant revocation and writes serialize through locked authority/resource rows and actual SQL wait barriers. Session logout/key-revocation races within an already-running domain transaction await the W05 protocol. Domain callbacks must be bounded and transactional; side effects or already-delivered bytes cannot be rolled back.',
      'Initial missing-grant error handling, parent test-helper failure and a malformed statistics-barrier fixture are retained as failed attempts. A stale migration-count assertion failed the first database regression. Passing inventories remain separate from those failures.',reuse]
    limitations.insert(-1,'Final review corrected anonymous private-versus-missing read status disclosure. The fresh native inventory compares both 404 bodies/statuses and passes all ten cases. The earlier locally accepted matrix and inventory-reconciled proof remain historical; current lifecycle/CI/packaging are rerun, and unchanged database/data reports are reused only after exact input/artifact verification.')
    accepted=dict(schema_version=1,id='P05-W02',status='passed',scope='Trusted current application scopes, issuer+subject ownership, explicit grants, separate MFA publisher entitlement and atomic domain/authority effects; actual BFF/PostGIS synthetic native matrix.',command=[sys.executable,'scripts/implementation/probe_permissions.py'],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,accepted,inputs):raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():history=path.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='current_permission_native_migration_regressions_and_explicit_unchanged_scope_reuse')
    target=ROOT/work['P05-W02']['evidence_target'];save(target,accepted)
    work['P05-W02'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Ten actual BFF/PostGIS native matrix cases verify current approvals, issuer+subject ownership, explicit grants, separate MFA publisher entitlement and both revoke/edit lock orderings on synthetic domain documents. Product endpoint/representation/session recovery and whole-unit acceptance remain open.')
    state['work_packages']['P05-W02']=dict(id='P05-W02',status='locally_verified',input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),str(paths['native'].relative_to(ROOT))],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
    ci_index=next(i for i,c in enumerate(reports['ci']['commands']) if '-json' in c['argv']);events=[json.loads(line) for line in (paths['ci'].parent/(str(ci_index)+'.stdout')).read_text().splitlines() if line.startswith('{')];methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='Continue P05-W03: authorisation across API/tile/search/export/history/jobs and scoped machine-client access when needed. P05-W02 primitive is locally verified; product routes, protected mutation variants, full scenarios and cross-service trusted identity remain open. W04 is also eligible. P04-W06/source admission stays blocked, source follow-up parked. Preserve originals/uploads, failed evidence, previews and active resources; no national build, paid provisioning or production publication.'
    state.update(updated_at_utc=now,current_work_package_id='P05-W03',permissions_evidence=str(paths['native'].relative_to(ROOT)),permissions_acceptance=str(target.relative_to(ROOT)),permissions_regressions=str(paths['regressions'].relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_database_evidence=str(paths['database'].relative_to(ROOT)),foundation_lifecycle_evidence=str(paths['lifecycle'].relative_to(ROOT)),foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)),application_service_tests_executed=methods)
    for key,name in [('ingestion_staging_evidence','ingestion'),('postal_import_evidence','postal'),('quality_evidence','quality'),('osm_input_evidence','osm'),('ingestion_jobs_evidence','jobs')]:state[key]=str(paths[name].relative_to(ROOT))
    cp_path=ROOT/'execution/CHECKPOINT.json';cp=json.loads(cp_path.read_text());cp.update(current_task_id='P05-W03',updated_at_utc=now,next_safe_action=next_action,permissions_evidence=state['permissions_evidence'],permissions_acceptance=state['permissions_acceptance'],permissions_regressions=state['permissions_regressions'],foundation_ci_evidence=state['foundation_current_ci_evidence'])
    for key in ['foundation_database_evidence','foundation_lifecycle_evidence','foundation_hygiene_evidence','ingestion_staging_evidence','postal_import_evidence','quality_evidence','osm_input_evidence','ingestion_jobs_evidence']:cp[key]=state[key]
    trackerpath.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');statepath.write_text(json.dumps(state,indent=2)+'\n');cp_path.write_text(json.dumps(cp,indent=2)+'\n')
    receipt=dict(accepted='P05-W02',recorded_at_utc=now,native_cases=10,go_top_level_methods=methods,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},refreshed_prior_manifests=len(prepared),historical_attempts=history,whole_unit_accepted=False,new_scenarios_accepted=[],next_work='P05-W03')
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
