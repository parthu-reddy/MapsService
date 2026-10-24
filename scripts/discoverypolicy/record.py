#!/usr/bin/env python3
"""Record P11-W03 scoped proof; retain W02 originals and the routing checkpoint."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
 t=p.with_name(p.name+'.policy-tmp');t.write_text(json.dumps(v,indent=2)+'\n');os.replace(t,p)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',required=True);ap.add_argument('--frozen',required=True);ap.add_argument('--baseline',required=True);a=ap.parse_args()
 native_path=ROOT/a.native;native=json.loads(native_path.read_text());frozen_path=ROOT/a.frozen;frozen=json.loads(frozen_path.read_text())
 if not any(c['name']=='cleanup' and c['exit_code']==0 for c in native['commands']):raise ValueError('owned native fixture was not removed')
 if native['status']!='passed' or len(native['cases_passed'])!=12 or not native['inputs_unchanged'] or not native['native_log_privacy_passed']:raise ValueError('native inventories/privacy incomplete')
 if frozen['status']!='passed' or not frozen['current_discovery_database_inputs_match'] or not frozen['shared_dependencies_preserved']:raise ValueError('private-copy regressions/isolation incomplete')
 inputs=dict(native['inputs_sha256'])
 for p in [*sorted((ROOT/'scripts/discoverypolicy').glob('*.py')),ROOT/'scripts/discovery/frozen_regressions.py',ROOT/'docs/development/DISCOVERY-CANDIDATE.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 originals={'Self-Hosted Maps Server Prompt.md':'ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b','maps-deep-research-report.md':'d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82'}
 for n,h in originals.items():
  if sha(ROOT/n)!=h:raise ValueError('original source changed '+n)
  inputs[n]=h
 for n,h in inputs.items():
  if sha(ROOT/n)!=h:raise ValueError('current source differs '+n)
 for n,h in frozen['frozen_source_sha256'].items():
  if n.startswith(('internal/discovery/','internal/searchindex/','internal/postal/','internal/ingestion/','internal/platform/database/','internal/platform/httpapi/')) and sha(ROOT/n)!=h:raise ValueError('frozen shared source differs '+n)
 artifacts={};reports={'native':native_path,'frozen':frozen_path,**{k:ROOT/v for k,v in frozen['reports'].items()}}
 for k,p in reports.items():
  r=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
  if k in ('ci','lifecycle','hygiene'):
   if k=='ci' and not r['passed']:raise ValueError('CI failed')
   if k!='ci' and r['status']!='passed':raise ValueError(k+' failed')
   for n,h in r['inputs_sha256'].items():
    if sha(ROOT/n)!=h:raise ValueError('regression input drift '+n)
    artifacts[n]=h
  for n,h in r.get('artifacts_sha256',{}).items():
   if Path(n).name=='.DS_Store':continue
   q=p.parent/n
   if sha(q)!=h:raise ValueError('artifact changed '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  if rel:=r.get('source_relocation'):
   q=ROOT/rel['original_report'];artifacts[str(q.relative_to(ROOT))]=sha(q)
 for n,h in native['retained_files_sha256'].items():
  p=ROOT/native['runtime_directory']/n
  if sha(p)!=h:raise ValueError('native artifact changed '+n)
  artifacts[str(p.relative_to(ROOT))]=h
 failures=[]
 for p in sorted((ROOT/'evidence/P11/policy-runs').glob('*/report.json')):
  r=json.loads(p.read_text())
  if r['status']!='failed':continue
  failures.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
  for n,h in r['artifacts_sha256'].items():
   q=p.parent/n
   if Path(n).name=='.DS_Store':continue
   if sha(q)!=h:raise ValueError('first failure changed')
   artifacts[str(q.relative_to(ROOT))]=h
 # Preserve the shared-regression failure and original selective retry.
 for base in ['policy-supervisor-review','frozen-regressions']:
  for p in sorted((ROOT/'evidence/P11'/base).glob('*/report.json')):
   if p.parent.name < Path(a.baseline).name or p==frozen_path:continue
   r=json.loads(p.read_text())
   if base=='frozen-regressions' and r.get('status')!='failed':continue
   artifacts[str(p.relative_to(ROOT))]=sha(p)
   if r.get('status')=='failed':failures.append(str(p.relative_to(ROOT)))
   for n,h in r.get('artifacts_sha256',{}).items():
    if Path(n).name=='.DS_Store':continue
    q=p.parent/n
    if sha(q)!=h:raise ValueError('retained shared regression changed')
    artifacts[str(q.relative_to(ROOT))]=h
   for folder in ['ci-runs','lifecycle-commands','repository-hygiene']:
    for q in (p.parent/'_source/evidence/P03'/folder).glob('*/*'):
     if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
 now=dt.datetime.now(dt.timezone.utc).isoformat();run=ROOT/'evidence/P11/policy-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 shared={n:(ROOT/n).read_bytes() for n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json']}
 state=json.loads(shared['execution/STATE.json']);cp=json.loads(shared['execution/CHECKPOINT.json']);tracker=json.loads(shared['docs/implementation-plan/PLAN-TRACKER.json'])
 for n,raw in shared.items():(run/Path(n).name).write_bytes(raw)
 # W02's existing native/API inventories are re-executed by this run on the
 # expanded owned corpus. Refresh only this owner's proof; routing owns its
 # concurrent source/evidence changes and is not rewritten here.
 previous=ROOT/'evidence/P11/P11-W02/manifest.json';old=json.loads(previous.read_text());backup=run/'previous-P11-W02.json';shutil.copyfile(previous,backup)
 baseline=json.loads((ROOT/a.baseline/'inputs.json').read_text());allowed=set(baseline)|{'docs/development/DISCOVERY-CANDIDATE.md'}
 drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in old['inputs_sha256'].items() if sha(ROOT/n)!=h}
 if set(drift)-allowed:raise ValueError('unexpected W02 drift '+str(set(drift)-allowed))
 for n,v in drift.items():
  if n in baseline and baseline[n]!=v['before']:raise ValueError('baseline differs '+n)
  if n=='docs/development/DISCOVERY-CANDIDATE.md':
   prior=(ROOT/n).read_text().split('\n## P11-W03 presentation and coverage policy\n')[0]
   if hashlib.sha256(prior.encode()).hexdigest()!=v['before']:raise ValueError('developer doc changed beyond appended policy')
   (run/'previous-developer-doc.md').write_text(prior)

 for item in old['artifacts']:
  if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('historical W02 artifact changed')
 note='P11-W03 re-executes all eight W02 native/API inventories and adds four policy inventories using an expanded tiny owned corpus. The new current-source response adds language labels and explicit unassessed confidence/nearest-source reverse semantics; nearby centres and bbox queries enforce coverage before returning fully covered canonical results. Earlier W02 source/artifacts and this exact predecessor manifest remain retained. Current discovery/shared database inputs match the private-copy full CI/lifecycle/packaging. Foreign routing code is certified only at that frozen composition, with no current routing/browser or whole-workspace claim.'
 context=run/'predecessor-refresh.json';write(context,dict(changed_inputs=drift,previous_manifest_sha256=sha(backup),reports={k:str(p.relative_to(ROOT)) for k,p in reports.items()},scope=note))
 extra=[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,context,*reports.values()]]
 old.update(finished_at_utc=now,inputs_sha256={**old['inputs_sha256'],**inputs},artifacts=old['artifacts']+extra,limitations=old['limitations']+[note])
 if e:=evidence_errors(ROOT,old,old['inputs_sha256']):raise ValueError('refreshed W02 proof invalid '+str(e))
 artifacts[str(backup.relative_to(ROOT))]=sha(backup);artifacts[str(context.relative_to(ROOT))]=sha(context)
 scope='Verified inactive P11-W03 maps/API slice: full canonical coverage with holes/gaps/inclusive edges/shared-region union, inside-input/outside-native-result rejection, bounded language labels and stable identity, explicit unassessed confidence/unverified reverse address, language-bound POI cursors and independent metric oracles at two latitudes. Product/source/private/corpus/rendered/full scenario acceptance stays open.'
 target=ROOT/'evidence/P11/P11-W03/manifest.json'
 if target.exists():raise ValueError('canonical W03 already exists; preserve it explicitly')
 proof=dict(schema_version=1,id='P11-W03',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,'The political-display mutation in the native fixture is post-freeze on a separate base release; it is release-isolation evidence, not a pre-freeze political-source admission test. Full source/original geographic acceptance stays open. The lifecycle preservation snapshots in the second and third private copies failed under overlapping disposable fixtures; the second snapshot included the fourth owned native test container; its authorized cleanup caused Unrelated container disappeared after all eight functional cases passed. That run remains failed. The first private-copy CI failure occurred before the supervisor child printed child-ready within its unchanged 0.8-second fixture timeout; the same original test passed on a separate selective retry. Its original failure is retained and the timing-sensitive test is unchanged. A subsequent source-artifact label correction is recorded in the owner implementation; historical passing native responses remain unchanged. Inactive owned synthetic native/API engineering only. Full work package remains in_progress. No original scenario pass, actual India coverage/source rights, reviewed 1000-query corpus, relevance/typo tuning, rendered language/route selection, private ACL, physical-device or production acceptance. No mounted product or source follow-up is activated. Confidence is unassessed; address components remain source facts and unknown dates remain null. Language preference changes presentation only, not native relevance. Original W02/P11 failed evidence remains unchanged. First W03 failures: '+', '.join(failures)])
 if e:=evidence_errors(ROOT,proof,inputs):raise ValueError('W03 proof invalid '+str(e))
 for n,raw in shared.items():
  if (ROOT/n).read_bytes()!=raw:raise ValueError('shared state changed during preparation; no mutation applied')
 write(previous,old);state['work_packages']['P11-W02']['input_sha256']=old['inputs_sha256']
 target.parent.mkdir(parents=True,exist_ok=True);write(target,proof)
 record=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P11-W03']=dict(id='P11-W03',status='in_progress',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=record,scope=scope)
 state['updated_at_utc']=now;state['search_policy_evidence']={k:str(p.relative_to(ROOT)) for k,p in reports.items()}
 w=next(w for w in tracker['work_packages'] if w['id']=='P11-W03');w.update(status='in_progress',execution_note=scope,maps_implementation=record,last_validated_at_utc=now)
 cp.setdefault('parallel_maps_work',{})['P11-W03']=dict(unit_id='OG15',status='maps_slice_verified',evidence_path=str(target.relative_to(ROOT)),next_safe_action='P11-W04 reviewed corpus/relevance work; actual judged corpus remains a separate gate. Preserve main routing ownership and maps-first identity deferral.')
 cp['updated_at_utc']=now
 for n,v in [('execution/STATE.json',state),('docs/implementation-plan/PLAN-TRACKER.json',tracker),('execution/CHECKPOINT.json',cp)]:
  if (ROOT/n).read_bytes()!=shared[n]:raise ValueError('concurrent shared write; inspect partial recording before retry')
  write(ROOT/n,v)
 write(run/'receipt.json',dict(status='passed',scope=scope,full_work_package_status='in_progress',main_checkpoint_preserved=cp['current_task_id'],failures=failures,reports={k:str(p.relative_to(ROOT)) for k,p in reports.items()},new_original_scenarios_passed=0))
 print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((run/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()
