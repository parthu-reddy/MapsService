#!/usr/bin/env python3
"""Record verified W04 evidence and explicit scoped reuse of prior proofs."""
from pathlib import Path
import argparse,collections,datetime,hashlib,json,sys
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
 if v.get('errors'):raise ValueError('report errors '+str(p))
 return v

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',type=Path,required=True);ap.add_argument('--regressions',type=Path,required=True);ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args()
 paths={'native':a.native.resolve(),'regressions':a.regressions.resolve()};reports={k:read(p) for k,p in paths.items()}
 for k,v in reports['regressions']['reports'].items():paths[k]=ROOT/v;reports[k]=read(paths[k])
 expected={'native':10,'identity':7,'permissions':10,'delivery':13,'ingestion':9,'postal':10,'quality':11,'osm':8,'jobs':10,'lifecycle':8,'hygiene':5}
 for k,n in expected.items():
  if reports[k].get('status')!='passed' or len(reports[k].get('cases_passed',[]))!=n:raise ValueError('inventory '+k)
 if reports['regressions'].get('status')!='passed' or set(paths)!=set(expected)|{'regressions','database','ci','identity-browser-root','identity-browser-subpath'}:raise ValueError('collector inventory')
 if reports['database'].get('outcome')!='passed_database_foundation' or len(reports['database']['integration_cases_passed'])!=6:raise ValueError('database inventory')
 if reports['ci'].get('passed') is not True:raise ValueError('CI failed')
 for k in ['identity-browser-root','identity-browser-subpath']:
  r=reports[k];stats=r.get('stats',{})
  if r.get('status')!='passed' or stats.get('expected')!=10 or any(stats.get(v,0) for v in ['unexpected','skipped','flaky']):raise ValueError('rendered inventory '+k)
 controls=collections.Counter({('cli-doctor',1):1,('cli-up',1):2,('cli-fixtures',1):1,('cli-reset',1):1,('signal-documented-fixtures',130):1})
 if collections.Counter((c['name'],c['exit_code']) for c in reports['lifecycle']['commands'] if c.get('exit_code',0))!=controls:raise ValueError('lifecycle controls')
 for k,r in reports.items():
  for c in r['commands']:
   code=c.get('exit_code',0)
   if code and not(k=='hygiene' and c.get('name')=='forced-input-guard' and code==1) and not(k=='lifecycle' and(c.get('name'),code)in controls):raise ValueError('failed command '+k)
 text=(paths['native'].parent/'native.stdout').read_text()
 for marker in ['real_https_response_lost_after_commit=true','observed actual SQL lock waiters for revoke-before-replay denial']:
  if marker not in text:raise ValueError('native evidence marker missing')
 baselinepath=a.baseline.resolve();baselinepath.relative_to(ROOT/'evidence/P05/controls-baseline');baseline=json.loads(baselinepath.read_text())
 for name,h in baseline.items():
  if sha(baselinepath.parent/(name+'.snapshot'))!=h:raise ValueError('baseline bytes changed')
 if (ROOT/'Makefile').read_bytes()!=(baselinepath.parent/'Makefile.snapshot').read_bytes()+b'\n.PHONY: controls-test\ncontrols-test:\n\t$(PYTHON) scripts/implementation/probe_controls.py\n':raise ValueError('unexpected Makefile change')
 for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/name)!=baseline[name]:raise ValueError('original changed')
 trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json';tracker=json.loads(trackerpath.read_text());state=json.loads(statepath.read_text());cp=json.loads(cppath.read_text());work={w['id']:w for w in tracker['work_packages']}
 if any(work[k]['status']!='locally_verified' for k in work['P05-W04']['dependencies']):raise ValueError('prerequisites')
 now=datetime.datetime.now(datetime.timezone.utc).isoformat();stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P05/controls-acceptance'/stamp;audit.mkdir(parents=True)
 inputs={};artifacts={}
 for k,r in reports.items():
  inputs.update(r['inputs_sha256']);artifacts[str(paths[k].relative_to(ROOT))]=sha(paths[k])
  for name,h in r['artifacts_sha256'].items():artifacts[str((paths[k].parent/name).relative_to(ROOT))]=h
 for p in [baselinepath,*[baselinepath.parent/(k+'.snapshot') for k in baseline]]:artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in [Path(__file__),ROOT/'Makefile',ROOT/'docs/development/MUTATION-CONTROLS.md',ROOT/'config/contracts/controls.v1.json',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 reuse=('W04 adds append-only audit/outbox trigger migration 0007, trusted actor/key/command-bound transactional mutation receipts, at-least-once sink dispatch and request admission controls. Access Create/Apply/Grant/Revoke acquire the same current actor/resource locks and now insert the same audit UUID into an atomic outbox; old callers are not implicitly idempotent. BFF/configured discovery and shared delivery handlers add pre-identity origin/body/network guards; general scaffold API dispatch adds peer-IP quotas; the JSON decoder bounds wire/expanded bytes before parsing. A single hostile-origin test expectation changes from 400 to 403, migration-count/future-version tests advance by one, the native protocol fault suite declares a 600/minute fixture identity budget, and Makefile only appends controls-test. Fresh seven-case provider, ten-case permission, thirteen-case delivery, six-case database, all affected data/job/lifecycle/build suites and twenty root/subpath rendered identity cells verify the changed boundaries. Frontend, OpenAPI, dependency locks, originals, earlier SQL migrations, source/engine implementations, existing data/releases and browser selectors are unchanged. Prior foundation/editor/TLS/telemetry/resource/source/engine results are reused only in that unchanged scope, not as fresh native or rendered acceptance. Current CI verifies all existing HTTP schema and telemetry assertions. No complete feature, source rights, physical-device, deployment or production acceptance is claimed.')
 prepared=[]
 for group in ['work_packages','scenarios']:
  for identifier,row in state[group].items():
   if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];old=json.loads(p.read_text());drift={k:dict(before=h,after=sha(ROOT/k)) for k,h in old['inputs_sha256'].items() if sha(ROOT/k)!=h}
   if not drift:continue
   if set(drift)-set(baseline):raise ValueError('unexpected prior drift '+identifier+str(drift))
   for k,v in drift.items():
    if baseline[k]!=v['before']:raise ValueError('unrecognized baseline '+identifier+' '+k)
   for item in old['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('prior artifact changed')
   context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(p),changed_inputs=drift,baseline=str(baselinepath.relative_to(ROOT)),current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   new={**old,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**old['inputs_sha256'],**{k:v['after'] for k,v in drift.items()},rel:sha(context)},'artifacts':[*old['artifacts'],dict(path=rel,sha256=sha(context)),*[dict(path=str(v.relative_to(ROOT)),sha256=sha(v)) for v in paths.values()]],'limitations':[*old['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,new,new['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,identifier,row,p,new))
 history=[]
 for folder in ['evidence/P05/controls-runs','evidence/P05/controls-development','evidence/P05/controls-regressions']:
  for p in (ROOT/folder).glob('*/report.json'):
   if p.resolve() in paths.values():continue
   history.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
   if 'controls-development' in p.parts:
    for child in p.parent.iterdir():
     if child.is_file():artifacts[str(child.relative_to(ROOT))]=sha(child)
   for name,h in json.loads(p.read_text()).get('artifacts_sha256',{}).items():
    if sha(p.parent/name)!=h:raise ValueError('historical artifact drift')
    artifacts[str((p.parent/name).relative_to(ROOT))]=h
 # Failed children referenced by retained collectors remain evidence in their
 # own scope, even though their original inputs differ from current source.
 for rel in list(history):
  old=json.loads((ROOT/rel).read_text())
  for childrel in old.get('reports',{}).values():
   child=ROOT/childrel
   if child.resolve() in paths.values():continue
   value=json.loads(child.read_text());artifacts[childrel]=sha(child)
   if childrel not in history:history.append(childrel)
   for name,h in value.get('artifacts_sha256',{}).items():
    if sha(child.parent/name)!=h:raise ValueError('historical child artifact drift')
    artifacts[str((child.parent/name).relative_to(ROOT))]=h
 limitations=[
 'Shared Go application boundary engineering only. Tiny isolated SQL documents and real HTTPS/Keycloak/BFF/PostGIS verify writes, audit, retry and controls. Product geometry/metadata/saved-route mutation adapters and their rendered editing flows remain with their owners; no new feature endpoint is mounted by default.',
 'Ten native inventories include actual lost HTTPS response after commit, simultaneous duplicates, current-grant replay and both SQL-observed revoke/replay orders, post-event receipt failure rollback, redacted canaries, CSRF/CORS/body denial and service isolation. Ordinary controls tests independently cover wire and expanded compressed/uncompressed L-1/L/L+1, CORS allowlists, pre-parser rejection, real short-window quota reset, spoofing and bounded memory state. No full P05 scenario is newly accepted.',
 'Receipt values contain only event/resource/revision/epoch and never cached domain bytes. Legacy mutations are audited but become idempotent only when their trusted adapters adopt Mutate. Existing export queue transport is not a general domain mutation adapter; enqueue/result authorization remains W03 and its feature-specific job lifecycle audit/invalidation integration remains with the owning features.',
 'Outbox is durable at-least-once delivery: sink failures retain pending rows and attempts; a delivery followed by commit failure can redeliver the same UUID. The local consumer oracle deduplicates UUIDs. No real external sink or production retention policy is configured. Receipt archival cannot silently reuse keys.',
 'Budgets are explicit single-process windows, not multi-replica/distributed quotas or rated capacity. Socket peer IP is authoritative; an ingress proxy shares its network budget until deployment-owned trusted-client attribution is implemented. Health/metrics remain independent; W03 machine-client durable quotas are separate. The actual reset test uses an 80 ms policy, not a production minute-capacity claim.',
 'Current scaffold bodies are bounded at 4096 wire/expanded bytes. Larger frozen geometry and metadata byte/complexity budgets must be applied by owning feature adapters. CORS defaults to the exact application origin with explicit extra read origins through the constructor. Cookie mutations still require current-session CSRF proof.',
 'An initial browser collector failed before its first journey because sandboxed Chromium launch aborted with SIGABRT/EPERM. The normal permission path was used to run the explicitly authorized owned browser fixture outside that sandbox; the original report and private trace remain retained. The real-provider fault inventory initially exhausted the production identity-flow quota while intentionally testing many failures; its retained failed run is separate from the rerun with an explicit 600/minute fixture budget. Session polling uses the network quota, preserving the tighter login/callback/logout flow quota. Default-rate rejection remains independently tested. The development test first found changed hostile-origin status and an early global-body guard obscuring route telemetry. The status oracle now expects 403 and body admission sits in the parsing/auth boundaries, preserving existing operation telemetry. Failed evidence is retained. An intermediate ten-case run is ineligible because inputs were edited before its collector finished; its input-drift failure is retained, followed by a fresh current full native run.',reuse]
 manifest=dict(schema_version=1,id='P05-W04',status='passed',scope='Shared redacted transactional mutation audit/outbox, durable current-authority retry receipts and bounded CSRF/CORS/network/actor/body admission with actual native and rendered identity regressions.',command=['make','controls-test'],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(errors))
 def save(p,v):
  p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():d=p.parent/'history';d.mkdir(exist_ok=True);(d/(stamp+'-'+sha(p)[:12]+'.json')).write_bytes(p.read_bytes())
  p.write_text(json.dumps(v,indent=2)+'\n')
 for group,identifier,row,p,new in prepared:
  save(p,new)
  if group=='work_packages':row.update(input_sha256=new['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
  else:row.update(run_id=stamp,evidence_kind='current_controls_native_browser_migration_regressions_and_explicit_unchanged_scope_reuse')
 target=ROOT/work['P05-W04']['evidence_target'];save(target,manifest)
 work['P05-W04'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Ten native actual HTTPS/BFF/PostGIS inventories verify shared redacted atomic audit/outbox, actor-bound idempotent retries, lost response, both revoke/replay orders and CSRF/CORS/body denial. Current rate/body unit boundaries, twenty rendered identity cells and affected native/build regressions pass. Feature adapters and whole-unit/production acceptance remain open.')
 state['work_packages']['P05-W04']=dict(id='P05-W04',status='locally_verified',input_sha256=inputs,evidence=[str(target.relative_to(ROOT)),str(paths['native'].relative_to(ROOT))],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=now)
 ci_index=next(i for i,c in enumerate(reports['ci']['commands']) if '-json' in c['argv']);events=[json.loads(line) for line in (paths['ci'].parent/(str(ci_index)+'.stdout')).read_text().splitlines() if line.startswith('{')];methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
 state.update(updated_at_utc=now,last_validated_at_utc=now,current_work_package_id='P05-W05',controls_evidence=str(paths['native'].relative_to(ROOT)),controls_acceptance=str(target.relative_to(ROOT)),controls_regressions=str(paths['regressions'].relative_to(ROOT)),application_service_tests_executed=methods,identity_evidence=str(paths['identity'].relative_to(ROOT)),identity_browser_evidence=[str(paths[k].relative_to(ROOT)) for k in ['identity-browser-root','identity-browser-subpath']])
 fields={'foundation_current_ci_evidence':'ci','foundation_database_evidence':'database','foundation_lifecycle_evidence':'lifecycle','foundation_hygiene_evidence':'hygiene','permissions_evidence':'permissions','delivery_evidence':'delivery','ingestion_staging_evidence':'ingestion','postal_import_evidence':'postal','quality_evidence':'quality','osm_input_evidence':'osm','ingestion_jobs_evidence':'jobs'}
 for k,name in fields.items():state[k]=str(paths[name].relative_to(ROOT))
 cp.update(current_task_id='P05-W05',updated_at_utc=now,next_safe_action='Continue P05-W05: current revocation/inactive-account/cache isolation and session failure/private-state clearing UX with existing real rendered controls and isolated fixtures. W01-W04 are locally verified shared engineering, owning feature/product/full scenario and source gates remain open. Preserve originals, uploads, failed evidence, previews and releases; source follow-up stays parked; no national builds or paid provisioning.')
 for k in [*fields,'controls_evidence','controls_acceptance','controls_regressions','identity_evidence','identity_browser_evidence']:cp[k]=state[k]
 cp['foundation_ci_evidence']=state['foundation_current_ci_evidence']
 for p,v in [(trackerpath,tracker),(statepath,state),(cppath,cp)]:p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
 receipt=dict(accepted='P05-W04',recorded_at_utc=now,native_cases=10,rendered_identity_cells=20,go_top_level_methods=methods,current_reports={k:str(p.relative_to(ROOT)) for k,p in paths.items()},refreshed_prior_manifests=len(prepared),historical_attempts=history,whole_unit_accepted=False,new_scenarios_accepted=[],next_work='P05-W05');(audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
