#!/usr/bin/env python3
"""Record W05 shared engineering evidence; retain prior proof versions and scope."""
from pathlib import Path
import argparse,datetime,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 p.resolve().relative_to(ROOT/'evidence');v=json.loads(p.read_text())
 for name,h in v['inputs_sha256'].items():
  if sha(ROOT/name)!=h:raise ValueError('input drift '+name)
 for name,h in v['artifacts_sha256'].items():
  if sha(p.parent/name)!=h:raise ValueError('artifact drift '+name)
 for field in ['build_sha256','private_browser_artifacts_sha256']:
  for name,h in v.get(field,{}).items():
   if sha(ROOT/name)!=h:raise ValueError('build/private artifact drift '+name)
 if v.get('errors'):raise ValueError('report errors '+str(p))
 return v

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ['native','browser-root','browser-subpath','regressions','baseline','preflight']:ap.add_argument('--'+name,type=Path,required=True)
 a=ap.parse_args();paths={k:getattr(a,k.replace('-','_')).resolve() for k in ['native','browser-root','browser-subpath','regressions','preflight']};reports={k:read(p) for k,p in paths.items()}
 for k,rel in reports['regressions']['reports'].items():paths[k]=ROOT/rel;reports[k]=read(paths[k])
 expected={'native':5,'identity':7,'permissions':10,'delivery':13,'controls':10,'ingestion':9,'postal':10,'quality':11,'osm':8,'jobs':10,'lifecycle':8,'hygiene':5}
 if set(paths)!=set(expected)|{'regressions','preflight','database','ci','identity-browser-root','identity-browser-subpath','foundation-browser','browser-root','browser-subpath'}:raise ValueError('collector inventory')
 for k,n in expected.items():
  if reports[k].get('status')!='passed' or len(reports[k].get('cases_passed',[]))!=n:raise ValueError('inventory '+k)
 if reports['database'].get('outcome')!='passed_database_foundation' or len(reports['database']['integration_cases_passed'])!=6:raise ValueError('database inventory')
 if reports['preflight']['status']!='passed' or reports['regressions']['status']!='passed' or reports['ci'].get('passed') is not True:raise ValueError('regressions/CI failed')
 for k,n in [('browser-root',5),('browser-subpath',5),('identity-browser-root',10),('identity-browser-subpath',10),('foundation-browser',70)]:
  r=reports[k];stats=r.get('stats',{})
  if not(r.get('status')=='passed' or r.get('outcome')=='passed_foundation_browser_e2e') or stats.get('expected')!=n or any(stats.get(v,0) for v in ['unexpected','skipped','flaky']):raise ValueError('rendered inventory '+k)
 for k,base in [('browser-root','/'),('browser-subpath','/maps-service/'),('identity-browser-root','/'),('identity-browser-subpath','/maps-service/')]:
  if reports[k]['selection']['base']!=base or len(reports[k]['selection']['projects'])!=5:raise ValueError('browser selection '+k)
 if len({paths[k] for k in ['browser-root','browser-subpath','identity-browser-root','identity-browser-subpath','foundation-browser']})!=5:raise ValueError('duplicate rendered proof')
 baselinepath=a.baseline.resolve();baselinepath.relative_to(ROOT/'evidence/P05/session-baseline');baseline=json.loads(baselinepath.read_text())
 for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/name)!=baseline[name]:raise ValueError('original changed')
 if (ROOT/'Makefile').read_bytes()!=(baselinepath.parent/'Makefile.snapshot').read_bytes()+b'\n.PHONY: session-recovery-test\nsession-recovery-test:\n\t$(PYTHON) scripts/implementation/probe_session_recovery.py\n':raise ValueError('unexpected Makefile change')
 trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json';tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());cp=json.loads(cppath.read_text());work={w['id']:w for w in tracker['work_packages']}
 if any(work[k]['status']!='locally_verified' for k in work['P05-W05']['dependencies']):raise ValueError('prerequisites')
 now=datetime.datetime.now(datetime.timezone.utc).isoformat();stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P05/session-acceptance'/stamp;audit.mkdir(parents=True)
 inputs={};artifacts={}
 for k,r in reports.items():
  inputs.update(r['inputs_sha256']);artifacts[str(paths[k].relative_to(ROOT))]=sha(paths[k])
  for name,h in r['artifacts_sha256'].items():artifacts[str((paths[k].parent/name).relative_to(ROOT))]=h
 for p in [baselinepath,*baselinepath.parent.glob('*.snapshot')]:artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in [Path(__file__),ROOT/'Makefile',ROOT/'docs/development/SESSION-RECOVERY.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 reuse=('W05 adds a current-account callback for explicitly composed BFF/domain adapters and access.Store.Active, plus a browser SessionProvider/controller that polls current session and registered private-grant probes with cleanup, bounded cancellation and generation fencing. Default binaries remain identity-only with no domain routes. One observed stale-cookie recovery bug is fixed in BFF login: a cookie absent from the pruned session store is expired and a new login starts without a prior-session binding; live-session callback, logout/replay and account-swap guards remain in force. Account/main now use the provider; a new product-page outage test exposed a stale notice after successful anonymous recovery, now cleared and displayed in a bounded panel with ten additional foundation browser cells; no OpenAPI/schema, dependency lock, existing migration, data parser, engine, source artifact or active release changes. Five fresh recovery native inventories, ten rendered synthetic recovery cells at root/subpath, seven provider, ten permission, thirteen delivery and ten mutation/control native inventories, twenty rendered identity cells, seventy foundation cells, lifecycle/CI/packaging checks verify the changed boundaries. Exact-current database and data/job reports may be reused after input/artifact hash verification. Prior editor/TLS/telemetry/resource/source/engine proofs retain only their unchanged scope. Product feature adapters, organisation switching, provider-only disable synchronization, distributed sessions, recovery fencing, full scenario variants, physical/source/production acceptance remain open.')
 prepared=[]
 for group in ['work_packages','scenarios']:
  for identifier,row in state[group].items():
   if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];old=json.loads(p.read_text());drift={k:dict(before=h,after=sha(ROOT/k)) for k,h in old['inputs_sha256'].items() if sha(ROOT/k)!=h}
   if not drift:continue
   if set(drift)-set(baseline):raise ValueError('unexpected prior drift '+identifier)
   for k,v in drift.items():
    if baseline[k]!=v['before']:raise ValueError('unrecognized baseline '+identifier+' '+k)
   for item in old['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('prior artifact changed')
   context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(p),changed_inputs=drift,baseline=str(baselinepath.relative_to(ROOT)),current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   new={**old,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**old['inputs_sha256'],**{k:v['after'] for k,v in drift.items()},rel:sha(context)},'artifacts':[*old['artifacts'],dict(path=rel,sha256=sha(context)),*[dict(path=str(v.relative_to(ROOT)),sha256=sha(v)) for v in paths.values()]],'limitations':[*old['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,new,new['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,identifier,row,p,new))
 history=[]
 for folder in ['evidence/P05/session-recovery-runs','evidence/P05/session-e2e','evidence/P05/session-regressions']:
  for p in (ROOT/folder).glob('*/report.json'):
   if p.resolve() in paths.values():continue
   history.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
   for name,h in json.loads(p.read_text()).get('artifacts_sha256',{}).items():
    if sha(p.parent/name)!=h:raise ValueError('historical artifact drift')
    artifacts[str((p.parent/name).relative_to(ROOT))]=h
 # Failed children of retained collectors keep their own immutable raw proof.
 for rel in list(history):
  prior=json.loads((ROOT/rel).read_text())
  for childrel in prior.get('reports',{}).values():
   child=ROOT/childrel
   if child.resolve() in paths.values():continue
   value=json.loads(child.read_text());artifacts[childrel]=sha(child)
   if childrel not in history:history.append(childrel)
   for name,h in value.get('artifacts_sha256',{}).items():
    if sha(child.parent/name)!=h:raise ValueError('historical child artifact drift')
    artifacts[str((child.parent/name).relative_to(ROOT))]=h
 limitations=[reuse,
 'The eight-second clearing bound is five-second polling plus a three-second total deadline in a responsive visible document. Hidden/offline events clear immediately; suspended browsers cannot guarantee timers. Private bytes already delivered cannot be retracted. Polling is activity under the existing idle policy; absolute expiry does not slide.',
 'Rendered recovery exercises use production Account/SessionProvider plus a test-only synthetic preview/draft and rendered operator fault controls over actual BFF/PostGIS delivery. Resource seeding is integration setup; operator fault actions are not end-user permission-management flows. The delayed authorized response is a controlled test-transport fault. Actual map/overlay/edit/search adapters must adopt the cleanup/read/probe contract. No new full P05 scenario is accepted.',
 'Draft recovery is memory-only while the same page and account remain open and current resource access is reverified. Full-page login, reload or tab close discards it. Nothing is copied to browser persistent storage, URLs or public APIs. Complete rendered product editing/draft flows remain open.',
 'AccountActive wiring is set before serving a composed domain adapter. Identity-only deployments can omit it; domain transactions still validate current authority. Disabled application actor rows invalidate cookies; provider-only disable must be synchronized by an operator-owned integration. Existing local sessions can remain valid during issuer outage under current policy, account, expiry and grants. Local policy/account unavailability fails closed.',
 'First setup/launch failures and selective development attempts remain separate from full current root/subpath inventories. A real stale-cookie reauthentication failure was fixed and checked natively and through rendered provider login. A targeted foundation HTTP fault test also exposed a stale notice after successful anonymous recovery; its first failure is retained, followed by the corrected bounded notice panel and 70-cell foundation inventory. An intermediate five-cell recovery run was invalidated for input drift after a final hidden/offline read guard was edited during execution, then the client was frozen. The ephemeral Check account button disappeared after automatic online recovery; the test now observes the intended automatic recovery instead of clicking a vanished control. A separate fixture account-switch attempt was rejected by provider SSO; the corrected exercise follows the provider’s rendered logout confirmation before signing in as another actor. Raw failure traces/video and complete browser material remain private with exact hashes; early synthetic failure screenshots, explicit cleared-state screenshots and redacted network/console attachments are reviewable.',
 'No source admission, all-India build/import, paid provisioning, publication, whole-unit completion or production readiness. Existing original source documents, upload resources, previews and releases are preserved.'
 ]
 manifest=dict(schema_version=1,id='P05-W05',status='passed',scope='Shared session/current-account revocation and private-state recovery engineering over actual isolated HTTPS/Keycloak/BFF/PostGIS and rendered synthetic recovery exercise.',command=['make','session-recovery-test'],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(errors))
 def save(p,v):
  p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():d=p.parent/'history';d.mkdir(exist_ok=True);(d/(stamp+'-'+sha(p)[:12]+'.json')).write_bytes(p.read_bytes())
  p.write_text(json.dumps(v,indent=2)+'\n')
 for group,identifier,row,p,new in prepared:
  save(p,new)
  if group=='work_packages':row.update(input_sha256=new['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
  else:row.update(run_id=stamp,evidence_kind='current_session_native_browser_regressions_and_explicit_unchanged_scope_reuse')
 target=ROOT/work['P05-W05']['evidence_target'];save(target,manifest)
 work['P05-W05'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Five actual native recovery inventories and ten rendered synthetic recovery cells verify grant revocation, actor/issuer isolation, account disable, policy failure, expiry/login recovery and private-state cleanup/fencing. Current affected native, identity/foundation browser and build regressions pass. Feature adapters/full scenario/whole-unit/production acceptance remain open.')
 state['work_packages']['P05-W05']=dict(id='P05-W05',status='locally_verified',input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),str(paths['native'].relative_to(ROOT))],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
 ci_index=next(i for i,c in enumerate(reports['ci']['commands']) if '-json' in c['argv']);events=[json.loads(line) for line in (paths['ci'].parent/(str(ci_index)+'.stdout')).read_text().splitlines() if line.startswith('{')];methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
 state.update(updated_at_utc=now,last_validated_at_utc=now,current_work_package_id='P06-W01',active_unit_id='OG08',session_recovery_evidence=str(paths['native'].relative_to(ROOT)),session_recovery_acceptance=str(target.relative_to(ROOT)),session_recovery_regressions=str(paths['regressions'].relative_to(ROOT)),session_recovery_browser_evidence=[str(paths[k].relative_to(ROOT)) for k in ['browser-root','browser-subpath']],application_service_tests_executed=methods,identity_evidence=str(paths['identity'].relative_to(ROOT)),identity_browser_evidence=[str(paths[k].relative_to(ROOT)) for k in ['identity-browser-root','identity-browser-subpath']])
 fields={'foundation_current_ci_evidence':'ci','foundation_database_evidence':'database','foundation_lifecycle_evidence':'lifecycle','foundation_hygiene_evidence':'hygiene','foundation_browser_evidence':'foundation-browser','permissions_evidence':'permissions','delivery_evidence':'delivery','controls_evidence':'controls','ingestion_staging_evidence':'ingestion','postal_import_evidence':'postal','quality_evidence':'quality','osm_input_evidence':'osm','ingestion_jobs_evidence':'jobs'}
 for k,name in fields.items():state[k]=str(paths[name].relative_to(ROOT))
 state['foundation_browser_e2e'].update(report=state['foundation_browser_evidence'],passed=70,kind='fresh_full_foundation_inventory_after_session_recovery_change')
 cp.update(current_task_id='P06-W01',updated_at_utc=now,next_safe_action='Read OG08 PublicMapHosting plan/checklist/validation and exact P06-W01 prerequisites, then implement reproducible regional tile schema/profile on tiny owned fixtures. P05-W01-W05 are locally verified shared engineering only; OG05 full feature/scenario acceptance remains open. P04-W06 still waits on source admission/P01-W05. Preserve originals, uploads, failed evidence, previews and active releases; source follow-up stays parked; no national builds or paid provisioning.')
 for k in [*fields,'session_recovery_evidence','session_recovery_acceptance','session_recovery_regressions','session_recovery_browser_evidence','identity_evidence','identity_browser_evidence']:cp[k]=state[k]
 cp['foundation_ci_evidence']=state['foundation_current_ci_evidence']
 for p,v in [(trackerpath,tracker),(statepath,state),(cppath,cp)]:p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
 receipt=dict(accepted='P05-W05',recorded_at_utc=now,native_cases=5,rendered_recovery_cells=10,rendered_identity_cells=20,rendered_foundation_cells=70,go_top_level_methods=methods,current_reports={k:str(p.relative_to(ROOT)) for k,p in paths.items()},refreshed_prior_manifests=len(prepared),historical_attempts=history,whole_unit_accepted=False,new_scenarios_accepted=[],next_work='P06-W01');(audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
