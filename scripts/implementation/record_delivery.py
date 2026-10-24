#!/usr/bin/env python3
"""Admit shared W03 engineering evidence and version affected prior proofs."""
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',type=Path,required=True);ap.add_argument('--regressions',type=Path,required=True);ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args()
    paths={'native':a.native.resolve(),'regressions':a.regressions.resolve()};reports={k:read(v) for k,v in paths.items()}
    for name,p in reports['regressions']['reports'].items():paths[name]=(ROOT/p).resolve();reports[name]=read(paths[name])
    expected={'permissions':10,'ingestion':9,'postal':10,'quality':11,'osm':8,'jobs':10,'lifecycle':8,'hygiene':5,'native':13}
    for name,n in expected.items():
        if reports[name].get('status')!='passed' or len(reports[name].get('cases_passed',[]))!=n:raise ValueError('incomplete '+name+' inventory')
    if reports['regressions'].get('status')!='passed' or set(reports['regressions']['reports'])!=set(expected)-{'native'}|{'database','ci'}:raise ValueError('incomplete regressions')
    if reports['database'].get('outcome')!='passed_database_foundation' or len(reports['database']['integration_cases_passed'])!=6:raise ValueError('database inventory')
    if reports['ci'].get('passed') is not True:raise ValueError('CI failed')
    controls=Counter({('cli-doctor',1):1,('cli-up',1):2,('cli-fixtures',1):1,('cli-reset',1):1,('signal-documented-fixtures',130):1})
    if Counter((c['name'],c['exit_code']) for c in reports['lifecycle']['commands'] if c.get('exit_code',0))!=controls:raise ValueError('unexpected lifecycle control outcome')
    for name,r in reports.items():
        for c in r['commands']:
            if c.get('exit_code',0) and not (name=='hygiene' and c.get('name')=='forced-input-guard' and c['exit_code']==1) and not (name=='lifecycle' and (c.get('name'),c['exit_code']) in controls):raise ValueError('failed command '+name)

    if 'observed actual HTTP revoke-before-projection denial and projection-before-revoke snapshot' not in (paths['native'].parent/'native.stdout').read_text():raise ValueError('missing real response lock ordering')
    baseline_path=a.baseline.resolve();baseline_path.relative_to(ROOT/'evidence/P05/representation-baseline');baseline=json.loads(baseline_path.read_text())
    required={'Makefile','internal/edge/handler.go','internal/access/access.go','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'}
    if set(baseline)!=required:raise ValueError('unexpected baseline input set')
    def saved(p):
        path=baseline_path.parent/p
        return Path(str(path)+'.snapshot') if path.suffix=='.go' else path
    for p,h in baseline.items():
        if sha(saved(p))!=h:raise ValueError('retained baseline bytes differ')
    suffix=b'\n.PHONY: delivery-test\ndelivery-test:\n\t$(PYTHON) scripts/implementation/probe_delivery.py\n'
    if (ROOT/'Makefile').read_bytes()!=(baseline_path.parent/'Makefile').read_bytes()+suffix:raise ValueError('unexpected Makefile edit')
    # Ensure the original migrations were never edited. Current DB/data suites
    # include the new forward migration, while source/native proofs pin originals.
    statepath=ROOT/'execution/STATE.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';state=json.loads(statepath.read_text());tracker=json.loads(trackerpath.read_text());work={w['id']:w for w in tracker['work_packages']}
    if any(work[d]['status']!='locally_verified' for d in work['P05-W03']['dependencies']):raise ValueError('prerequisite incomplete')
    inputs={};artifacts={}
    for name,r in reports.items():
        inputs.update(r['inputs_sha256']);artifacts[str(paths[name].relative_to(ROOT))]=sha(paths[name])
        for p,h in r['artifacts_sha256'].items():artifacts[str((paths[name].parent/p).relative_to(ROOT))]=h
    for p in [baseline_path,baseline_path.parent/'snapshot-renames.json',*[saved(k) for k in baseline]]:artifacts[str(p.relative_to(ROOT))]=sha(p)
    for p,h in reports['native']['original_source_sha256'].items():
        if sha(ROOT/p)!=h:raise ValueError('original source changed')
        inputs[p]=h
    for p in [Path(__file__),ROOT/'Makefile',ROOT/'docs/development/DELIVERY-AUTHORIZATION.md',ROOT/'config/contracts/delivery.v1.json']:inputs[str(p.relative_to(ROOT))]=sha(p)
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=datetime.datetime.now(datetime.timezone.utc).isoformat();audit=ROOT/'evidence/P05/delivery-acceptance'/stamp;audit.mkdir(parents=True)
    reuse=('W03 adds shared Go representation handlers, private-only history, filtered locked pages, encrypted actor/query-bound cursors, forward migration 0006 for durable export jobs and operator-provisioned machine worker credentials, and explicit in-process edge composition. Default binaries keep resource adapters unmounted; the old edge handler delegates to that same composition with no resource adapter. Current CI and the explicit default/composed route test verify the existing route contract. Actual current ten-case BFF/PostGIS permission, six-case database, all affected data/job/lifecycle/build suites verify the modified authority code and forward migration. Only retained baseline versions of access.go, edge handler, migration-count/future-version test expectations and appended Makefile target differ in prior proofs. Auth protocol handlers, existing SQL migrations, frontend/OpenAPI, dependency locks, parser/source/engine implementations and live releases are unchanged. Prior browser/provider/TLS/telemetry/resource/engine proofs are reused within their original scope; no fresh rendered journey, actual feature adapter, source admission or production acceptance is claimed.')
    prepared=[]
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={p:dict(before=h,after=sha(ROOT/p)) for p,h in prior['inputs_sha256'].items() if sha(ROOT/p)!=h}
            if not drift:continue
            if set(drift)-required:raise ValueError('unexpected prior drift '+identifier+str(drift))
            for p in drift:
                if drift[p]['before']!=baseline[p]:raise ValueError('unrecognized baseline '+identifier+' '+p)
            for item in prior['artifacts']:
                if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('prior artifact changed')
            context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs=drift,baseline=str(baseline_path.relative_to(ROOT)),current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
            value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{p:d['after'] for p,d in drift.items()},rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,value))
    history=[]
    for folder in ['evidence/P05/delivery-runs','evidence/P05/delivery-regressions']:
        for path in (ROOT/folder).glob('*/report.json'):
            if path.resolve() in paths.values():continue
            history.append(str(path.relative_to(ROOT)));artifacts[str(path.relative_to(ROOT))]=sha(path);prior=json.loads(path.read_text())
            for p,h in prior['artifacts_sha256'].items():
                if sha(path.parent/p)!=h:raise ValueError('historical artifact changed')
                artifacts[str((path.parent/p).relative_to(ROOT))]=h
    limitations=[
      'Shared representation engineering only: the actual reusable Go handler runs over HTTPS with real BFF sessions and native least-privilege PostGIS. Tiny SQL projection/revision/canonical-polygon fixtures supply the domain implementation. Feature-specific geometry/metadata/overlay/search schemas and their UI/OpenAPI integrations remain with owning units; default binaries do not mount a domain adapter or activate data.',
      '13 native inventories verify API/tile/export/history/list/search/job and machine boundaries, including decoded actual PostGIS MVT and observed SQL lock barriers for both response/revoke orders. This supports T014-T020/T031 but does not close their complete owning-feature/end-to-end/direct-network or general audit/outbox variants; no new full scenario is accepted.',
      'Machine scope is only jobs:execute and cannot read user content, status or downloads. Actual credential expiry uses a short real deadline; minute-window reset is an explicitly operator-controlled fixture timestamp, not a minute-long real-time capacity benchmark. Quotas are shared per client across rotation. No production machine credential or provisioning endpoint is supplied.',
      'Current actor/grant/epoch is checked under locks before buffered response emission, worker execution and downloads. An already-authorized snapshot may finish after a later revoke. Stored queued delegation expires; logout/signing-revocation during a running operation, restored-security reconciliation and browser private-state clearing remain W05/P13. No claim that delivered bytes can be erased.',
      'Current handler responses use private,no-store even for their safe public projection; existing immutable public map/tile hosting is a separate owner. No private engine or static artifact route is created. General mutation audit/outbox/idempotency, CSRF/CORS/actor-rate/payload policy remains W04. Queue creation uses existing current-session origin+CSRF verification.',
      'The first lifecycle/CI regression failed because retained baseline .go snapshots under evidence were discovered as incomplete packages by Go ./.... Exact bytes were renamed to .go.snapshot with matching hashes; the failed collector, lifecycle and CI reports remain immutable. Current lifecycle/CI/packaging are rerun, and individually passing native reports are reused only after exact input/artifact verification.',
      'The initial 12-case run passed. Code review found untested queued-status nullable result_type handling and a revoke-during-page candidate omission; both were fixed. A 13-case run then passed; a final changed-test run adds inclusive page/query/zoom boundaries. Earlier runs remain distinct from current acceptance.',reuse]
    accepted=dict(schema_version=1,id='P05-W03',status='passed',scope='Shared current-authority Go representations, private history, visibility-filtered pagination, durable export reauthorization, and scoped machine-worker expiry/revocation/rotation/quotas, with actual HTTPS/BFF/PostGIS engineering evidence.',command=['make','delivery-test'],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
    if errors:=evidence_errors(ROOT,accepted,inputs):raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():d=path.parent/'history';d.mkdir(exist_ok=True);(d/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='current_delivery_native_migration_regressions_and_explicit_unchanged_scope_reuse')
    target=ROOT/work['P05-W03']['evidence_target'];save(target,accepted)
    work['P05-W03'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='13 native shared-handler inventories verify real HTTPS/BFF/PostGIS authorization across API/MVT/list/search/export/history/jobs, both response/revoke orders, and scoped machine expiry/revocation/rotation with per-client quotas. Owning feature adapters, complete scenario/product/production acceptance remain open.')
    state['work_packages']['P05-W03']=dict(id='P05-W03',status='locally_verified',input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),str(paths['native'].relative_to(ROOT))],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
    ci_index=next(i for i,c in enumerate(reports['ci']['commands']) if '-json' in c['argv']);events=[json.loads(line) for line in (paths['ci'].parent/(str(ci_index)+'.stdout')).read_text().splitlines() if line.startswith('{')];methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='Continue P05-W04: redacted transactional audit/outbox, idempotent mutation behavior, CSRF/CORS and actor-rate/payload controls. W01-W03 are locally verified within explicit engineering scopes; W05 waits on W04. Owning feature adapters/full scenario acceptance remain open. P04-W06 waits on P01-W05/source admission; source follow-up stays parked. Preserve originals/uploads, failed evidence, previews, active releases and unrelated resources; no national build or paid provisioning.'
    state.update(updated_at_utc=now,current_work_package_id='P05-W04',delivery_evidence=str(paths['native'].relative_to(ROOT)),delivery_acceptance=str(target.relative_to(ROOT)),delivery_regressions=str(paths['regressions'].relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_database_evidence=str(paths['database'].relative_to(ROOT)),foundation_lifecycle_evidence=str(paths['lifecycle'].relative_to(ROOT)),foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)),permissions_evidence=str(paths['permissions'].relative_to(ROOT)),application_service_tests_executed=methods)
    for key,name in [('ingestion_staging_evidence','ingestion'),('postal_import_evidence','postal'),('quality_evidence','quality'),('osm_input_evidence','osm'),('ingestion_jobs_evidence','jobs')]:state[key]=str(paths[name].relative_to(ROOT))
    cppath=ROOT/'execution/CHECKPOINT.json';cp=json.loads(cppath.read_text());cp.update(current_task_id='P05-W04',updated_at_utc=now,next_safe_action=next_action)
    for k in ['delivery_evidence','delivery_acceptance','delivery_regressions','foundation_database_evidence','foundation_lifecycle_evidence','foundation_hygiene_evidence','permissions_evidence','ingestion_staging_evidence','postal_import_evidence','quality_evidence','osm_input_evidence','ingestion_jobs_evidence']:cp[k]=state[k]
    cp['foundation_ci_evidence']=state['foundation_current_ci_evidence']
    trackerpath.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');statepath.write_text(json.dumps(state,indent=2)+'\n');cppath.write_text(json.dumps(cp,indent=2)+'\n')
    receipt=dict(accepted='P05-W03',recorded_at_utc=now,native_cases=13,go_top_level_methods=methods,current_reports={k:str(p.relative_to(ROOT)) for k,p in paths.items()},refreshed_prior_manifests=len(prepared),historical_attempts=history,whole_unit_accepted=False,new_scenarios_accepted=[],next_work='P05-W04');(audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
