#!/usr/bin/env python3
"""Render a reviewed core-scenario coverage audit; never change acceptance state."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,datetime as dt,hashlib,json,re,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/lib'))
from files import sha256 as sha

def read(path):return json.loads(path.read_text())
def tokens(text):
 text=re.sub(r'([a-z])([A-Z])',r'\1 \2',text).lower()
 words=set(re.findall(r'[a-z][a-z0-9_]{2,}',text))
 aliases={'revoked':'revocation','revoke':'revocation','denied':'deny','denial':'deny','grants':'grant','permissions':'permission','boundaries':'boundary','coordinates':'coordinate','polygons':'polygon','types':'type','layers':'layer','sources':'source','keys':'key','bytes':'byte','values':'value','unchanged':'preserve','preserves':'preserve','immutable':'preserve','retained':'retain','retention':'retain','withdrawn':'withdrawal','controls':'control','paths':'path','records':'record','versions':'version','requests':'request','responses':'response','release_id':'release'}
 return {aliases.get(w,w) for w in words if w not in {'the','and','with','from','this','that','for','are','not','each','actual','test','nil','err','error','fatal','true','false','want','got','must','only','before','after','under','have','has','its','one','does','can','rather','than','all'}}

def passing(report):
 status=report.get('status')
 return (status is True or isinstance(status,str) and (status=='passed' or status.startswith('passed_') or status=='verified_in_scope')) and not report.get('errors')

def baseline_matches(evidence,baseline):
 publication=read(evidence/'publication-metadata-changes.json') if (evidence/'publication-metadata-changes.json').is_file() else {}
 allowed={'PROGRESS.md','docs/development/COMMON-PITFALLS.md','phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/checklist.md','phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/implementation.md'}
 for name,digest in baseline['inputs_sha256'].items():
  if sha(ROOT/name)==digest:continue
  change=publication.get(name,{});old=evidence/'before'/(name+'.snapshot')
  if name not in allowed or change.get('before_sha256')!=digest or change.get('after_sha256')!=sha(ROOT/name) or not old.is_file() or sha(old)!=digest:return False
 return True

def generate(evidence,output):
 start=time.monotonic();baseline=read(evidence/'baseline.json');inputs=read(evidence/'scenario-inputs.json');decisions=read(evidence/'review-decisions.json');testindex=read(evidence/'test-source-index.json');tests={r['key']:r for r in testindex};proofs=read(evidence/'work-proof-index.json');runs=read(evidence/'run-report-index.json');owners=read(evidence/'owner-documents.json');tracker=read(ROOT/'docs/implementation-plan/PLAN-TRACKER.json');state=read(ROOT/'execution/STATE.json')
 if not baseline_matches(evidence,baseline):raise ValueError('audit_input_changed')
 used_keys={k for profile in decisions['profiles'].values() for k in profile['tests']};source_hashes={tests[k]['path']:tests[k]['source_sha256'] for k in used_keys}
 for name,digest in source_hashes.items():
  if sha(ROOT/name)!=digest:raise ValueError('mapped_test_source_changed')
 # Add explicitly observed method lists without reading raw runtime logs or secrets.
 for proof in proofs.values():
  for artifact in proof['manifest']['artifacts']:
   name=artifact['path']
   if not name.endswith('/observations.json') or name in runs:continue
   p=ROOT/name
   if not p.is_file() or p.stat().st_size>2_000_000:continue
   try:d=read(p)
   except (ValueError,UnicodeError):continue
   if isinstance(d,dict) and isinstance(d.get('methods'),list):runs[name]={'path':name,'sha256':sha(p),'status':d.get('status',d.get('passed','unknown')),'scope':d.get('scope',''),'errors':d.get('errors',[]),'cases_passed':d['methods'],'commands':[],'input_sha256':{}}
 # Existing passing reports indexed by exact file digest. A digest alone never proves execution.
 byhash=defaultdict(list)
 for name,report in runs.items():
  if passing(report):
   values=report.get('input_sha256',{})
   if isinstance(values,dict):
    for digest in set(values.values()):byhash[digest].append(name)
 cache={};source_lines={n:(ROOT/n).read_text().splitlines() for n in source_hashes}
 def anchors(test,query):
  lines=source_lines[test['path']];terms=tokens(query);ranked=[]
  for a in test['assertion_lines']:
   lo=max(test['start_line'],a['line']-2);hi=min(test['end_line'],a['line']+1);text='\n'.join(lines[lo-1:hi]);score=len(terms&tokens(text))
   if score:ranked.append((score,a['line'],lo,hi,text))
  return sorted(ranked,key=lambda v:(-v[0],v[1]))[:1]
 def evidence_for(test):
  key=test['key']
  if key in cache:return cache[key]
  choices=[]
  # Prefer observed named methods/subcases, then exact-input source records. Raw logs are not inferred.
  candidate_names=set(byhash.get(test['source_sha256'],[]))
  if test['path']=='tests/contract/test_source_intake.py':candidate_names.add('evidence/P01/tool-tests/20261019T053132.646517Z/observations.json')
  for name in candidate_names:
   report=runs.get(name)
   if not report or not passing(report):continue
   labels=report.get('cases_passed',[]);labeltext=json.dumps(labels)
   method_seen=test['name'] in labeltext or any(len(x)>8 and x in labeltext for x in test.get('subtests',[]))
   current_input=test['source_sha256'] in (report.get('input_sha256',{}).values() if isinstance(report.get('input_sha256'),dict) else [])
   if not method_seen and not current_input:continue
   stamps=re.findall(r'20\d{6}T\d{6}',name);stamp=stamps[-1] if stamps else ''
   choices.append(((method_seen,current_input,stamp),{'path':name,'sha256':report['sha256'],'recorded_status':report['status'],'declared_scope':str(report.get('scope',''))[:1800],'mapped_method_or_subcase_observed':method_seen,'exact_test_file_digest_in_report':current_input,'full_report_closure_revalidated':False,'reuse_authorized':False}))
  cache[key]=[x[1] for x in sorted(choices,key=lambda x:(*x[0],x[1]['path']),reverse=True)[:2]]
  return cache[key]
 rows=[];testrefs={};proofrefs={};rowcounts=Counter();assertcounts=Counter()
 for item in inputs:
  case=item['scenario'];cid=case['id'];review=decisions['scenarios'][cid];mapped=list(dict.fromkeys(k for p in review['profiles'] for k in decisions['profiles'][p]['tests']));claims=[decisions['profiles'][p]['support'] for p in review['profiles']];required_context=[v for v in case['preconditions'] if not v.startswith(('The phase implementation and a concrete recorded command','Real feature/fixtures and a recorded invocation'))]
  assertions=[]
  for j,text in enumerate(case['expected'],1):
   locators=[]
   for key in mapped:
    test=tests[key]
    for score,line,lo,hi,excerpt in anchors(test,case['title']+' '+text):locators.append((score,{'test_key':key,'path':test['path'],'start_line':lo,'end_line':hi,'assertion_line':line,'excerpt':excerpt,'excerpt_sha256':hashlib.sha256(excerpt.encode()).hexdigest(),'selection':'lexical locator within an explicitly reviewed capability binding; not a proof of semantic completeness'}))
   locators=[v for _,v in sorted(locators,key=lambda x:-x[0])[:2]]
   assessment='partial_source_support' if locators else 'no_direct_assertion_anchor'
   # The source outcome may be entirely present, but procedure/context acceptance is still pending.
   if review['disposition']=='review_existing_evidence_now' and locators:assessment='existing_contract_candidate'
   assertions.append({'id':f'{cid}/A{j:02d}','required_result':text,'assessment':assessment,'mapped_capability_support':claims,'source_assertion_locators':locators,'remaining_gap':review['remaining_gap'],'context_to_complete':required_context,'runtime_reexecuted':False,'fully_accepted':False});assertcounts[assessment]+=1
  for key in mapped:
   if key not in testrefs:
    test=tests[key];testrefs[key]={k:test[k] for k in ['key','path','name','start_line','end_line','source_sha256','body_sha256','parser','subtests']};testrefs[key].update(declared_skip=test.get('declared_skip',False),supporting_run_reports=evidence_for(test),test_source_inspected=True,test_execution_claimed=False)
  canonical=[]
  for wid in case['work_package_ids']:
   proof=proofs.get(wid)
   if not proof:continue
   m=proof['manifest'];name=proof['path'];canonical.append(name)
   proofrefs[name]={'path':name,'sha256':proof['sha256'],'id':wid,'status':m['status'],'declared_scope':m['scope'],'limitations':m['limitations'],'scope_is_full_scenario_acceptance':False,'full_closure_revalidated_this_audit':False}
  row={'id':cid,'title':case['title'],'owner':item['owner'],'phase_id':case['phase_id'],'category':case['category'],'applicability':'core','requirement_ids':case['requirement_ids'],'requested_feature_ids':case['requested_feature_ids'],'work_package_ids':case['work_package_ids'],'checklist_source':{'path':item['checklist_path'],'line':item['checklist_line']},'validation_source':owners[item['owner']]['unit']['validation_path']+'#'+cid.lower(),'scenario_definition_sha256':hashlib.sha256(json.dumps(case,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'required_preconditions':case['preconditions'],'required_steps':case['steps'],'assertions':assertions,'review_disposition':review['disposition'],'review_notes':review['notes'],'existing_test_keys':mapped,'canonical_supporting_proofs':canonical,'remaining_gap':review['remaining_gap'],'next_action':('Review exact-current evidence before adding tests. ' if review['disposition']=='review_existing_evidence_now' else 'Extend the mapped suite when its boundary is appropriate. ' if mapped else 'Prepare an isolated check only after resolving the named prerequisite; no direct implementation test was identified in this reviewed inventory. ')+review['remaining_gap'],'recorded_execution_state':state.get('scenarios',{}).get(cid,{}),'active_full_scenario_status':'pending','accepted':False}
  if item['owner']=='OG05':row['identity_scope']='Revised Java/Go path pending; any old passed scenario state remains historical Go/Keycloak scope.'
  rows.append(row);rowcounts[review['disposition']]+=1
 # Separate prerequisite scheduling from original completion dependencies.
 bywork={w['id']:w for w in tracker['work_packages']}
 for row in rows:
  seen=set();pending=list(row['work_package_ids']);gates=set()
  while pending:
   wid=pending.pop()
   if wid in seen:continue
   seen.add(wid);w=bywork[wid];gates.update(w.get('external_gates',[]));pending+=w['dependencies']
  row['original_completion_prerequisites']=[{'id':wid,'status':bywork[wid]['status']} for wid in sorted(seen-set(row['work_package_ids'])) if bywork[wid]['status']!='locally_verified'];row['transitive_external_gate_ids']=sorted(gates);row['prerequisite_semantics']='Original full-completion graph; does not prohibit independent bounded fixture/source-evidence review under the maps-first overrides.'
 next_batch=['P01-T002','P01-T007','P01-T009','P01-T011','P01-T012','P01-T014','P01-T018','P07-T005','P07-T006']
 verified_integrity=evidence/'reuse-integrity/report.json';reuse=read(verified_integrity) if verified_integrity.is_file() else None
 if reuse:
  for m in reuse.get('manifests',[]):
   if m['path'] in proofrefs:proofrefs[m['path']]['full_closure_revalidated_this_audit']=m['declared_integrity']=='passed'
 report={'schema_version':1,'audit_date':'2026-10-27','scope':'Source/assertion/evidence coverage audit of currently unchecked core scenarios. Not application test execution or full acceptance.','source_evidence_directory':str(evidence.relative_to(ROOT)),'baseline_path':str((evidence/'baseline.json').relative_to(ROOT)),'publication_metadata_sha256':sha(evidence/'publication-metadata-changes.json') if (evidence/'publication-metadata-changes.json').is_file() else None,'audit_decisions_sha256':sha(evidence/'review-decisions.json'),'source_index_sha256':sha(evidence/'test-source-index.json'),'production_ready':False,'acceptance_promotions':0,'application_tests_executed':0,'counts':{'core_scenarios':len(rows),'required_result_paragraphs':sum(len(r['assertions']) for r in rows),'preconditions':sum(len(r['required_preconditions']) for r in rows),'procedure_steps':sum(len(r['required_steps']) for r in rows),'owners':len({r['owner'] for r in rows}),'mapped_test_blocks':len(testrefs),'mapped_maps_test_source_files':len(source_hashes),'future_scenarios_excluded':36,'conditional_oidc_scenarios_excluded':1,'dispositions':dict(sorted(rowcounts.items())),'assertion_assessments':dict(sorted(assertcounts.items()))},'source_locator_limit':'Assertion excerpts are locators inside manually reviewed capability bindings. Token overlap selects a nearby source condition; it never proves complete semantic coverage, procedure execution, environment, current code/toolchain closure or acceptance.','proof_reuse_limit':'Run metadata/file-digest links are support only. Named cases and current source hashes do not establish complete scenario variants. Only the explicitly selected prerequisite audit revalidates complete canonical closures; even those do not authorize automatic acceptance.','next_nine_scenario_reviews':next_batch,'selected_reuse_integrity':{'path':str(verified_integrity.relative_to(ROOT)),'status':reuse.get('status') if reuse else 'pending','acceptance':False,'test_commands_executed':0},'conditional_scenarios':tracker.get('identity_gateway_reuse',{}).get('scenario_dispositions',{}),'deferred_variant_policy':tracker['confirmed_user_decisions'].get('english_search_scope',{}),'java_test_sources':decisions['java_test_sources'],'maps_test_sources_sha256':source_hashes,'test_references':testrefs,'canonical_proof_references':proofrefs,'scenarios':rows}
 output.mkdir(parents=True,exist_ok=False);(output/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');(output/'review-decisions.json').write_bytes((evidence/'review-decisions.json').read_bytes());(output/'owners').mkdir()
 relative_root='../../../..';summary=['# Core acceptance coverage audit — 27 October 2026','',f"Reviewed **{len(rows)} core scenarios**, **{report['counts']['required_result_paragraphs']} expected-result paragraphs**, **{report['counts']['procedure_steps']} procedural steps** and **{report['counts']['preconditions']} preconditions**. The 36 future rows and conditional P05-T032 are outside this active audit. **No scenario was marked passed and no application test was rerun.**",'', 'This is a coverage and closure backlog. Existing bounded/native/rendered fixture assertions are distinguished from missing source admission, actual Java identity, product adapters, physical devices and deployment/capacity/recovery signoff. Each detail preserves its exact original expected result and procedure context.','', 'The lexical source excerpt is a navigation aid within an explicitly reviewed capability. It is not proof of full semantic coverage. Read the complete test and supporting scope; verify complete current inputs before reusing a result.','', '[Complete machine-readable audit](audit.json) · [Reviewed capability bindings](review-decisions.json)','', '## Dispositions','', '| Next work | Scenarios |','| --- | ---: |']
 labels={'review_existing_evidence_now':'Review existing exact-current evidence first','extend_existing_coverage':'Extend/reconcile existing bounded coverage','wait_for_java_integration':'Wait for combined Java/product integration','wait_for_source_review':'Resolve source/coverage/DEM review','wait_for_physical_device':'Obtain physical/assistive observations','wait_for_operator_environment':'Resolve deployed workload/version/resources','implement_then_test':'Finish identified implementation','deferred_scope_variants':'Keep deferred language variants explicit','wait_for_dependency':'Resolve original essential prerequisite','final_acceptance_gate':'Complete final security/policy/dossier gate'}
 for k,n in sorted(rowcounts.items()):summary.append(f'| {labels[k]} | {n} |')
 summary+=['','## Next bounded review batch','', 'Review these nine scenarios using the two existing source-intake/postal-graph proofs. The full selected hash audit is linked in `audit.json`; it does not close any scenario automatically. Keep scenarios needing a missing variant open.','',', '.join('`'+x+'`' for x in next_batch)+'.','', 'The first seven share `make source-tests`; the last two share `python3 scripts/postalgraph/probe.py`. Those commands are candidate reusable entry points, not instructions to rerun already valid evidence blindly. Source-admission/source parsing or national builds are not needed for this fixture evidence review.','', '## Findings that affect reuse','', '- Java identity scenarios retain historical Go/Keycloak results only. The combined trusted principal/session/product path still needs new acceptance.','- The 27 October isochrone expansion/contour-control continuation supersedes older unsupported-isochrone notes. Matching with active controls remains explicitly unavailable.','- The latest 1.69-second 25×25 tiny/shared-volume matrix result is distinct from the older 16.4-second canonical summary and from deployed capacity.','- Physical mobile, source admission, DEM and operator workload/backup/canary gates cannot be closed by local fixtures.','- Missing direct source anchors are explicitly reported; a missing mapping is not proof that no other test exists.','', '## Owner detail','', '| Owner | Scenarios | Detailed rows |','| --- | ---: | --- |']
 for uid in sorted({r['owner'] for r in rows}):
  group=[r for r in rows if r['owner']==uid];name=owners[uid]['unit']['name'];summary.append(f'| {uid} {name} | {len(group)} | [{uid} audit](owners/{uid}.md) |');lines=[f'# {uid} — {name} acceptance coverage','', '[Back to summary](../summary.md)','']
  for row in group:
   lines += [f"<a id=\"{row['id'].lower()}\"></a>",f"## {row['id']} — {row['title']}",'',f"**Disposition:** {labels[row['review_disposition']]}. **Full acceptance:** pending.",'',f"Owning procedure: [{row['id']}]({relative_root}/../{row['validation_source']}).",'', '**Remaining gap:** '+row['remaining_gap'],'','**Existing test blocks:**','']
   if not row['existing_test_keys']:lines.append('No direct implementation check mapped in the reviewed inventory; this is not a claim that no test can exist elsewhere.')
   for key in row['existing_test_keys']:
    test=testrefs[key];lines.append(f"- `{test['name']}` — [{test['path']}:{test['start_line']}]({relative_root}/../{test['path']}); source and evidence locators are in `audit.json`.")
   lines+=['','**Required context:**','',*['- '+x for x in row['required_preconditions']],'','**Procedure still requiring complete evidence:**','',*[str(i)+'. '+x for i,x in enumerate(row['required_steps'],1)],'']
   for assertion in row['assertions']:
    lines += [f"**{assertion['id']} — {assertion['assessment']}**",'',assertion['required_result'],'']
    for loc in assertion['source_assertion_locators']:lines.append(f"- Source locator: [{loc['path']}:{loc['assertion_line']}]({relative_root}/../{loc['path']}). Partial source support; no full procedure pass inferred.")
    if not assertion['source_assertion_locators']:lines.append('- No direct assertion anchor identified in the mapped blocks; retain this outcome as an explicit verification gap.')
    lines+=['','Missing for full acceptance: '+assertion['remaining_gap'],'']
   if row['canonical_supporting_proofs']:lines+=['**Retained scoped proof:**','',*['- ['+p+']('+relative_root+'/../'+p+')' for p in row['canonical_supporting_proofs']],'']
  (output/'owners'/f'{uid}.md').write_text('\n'.join(lines)+'\n')
 summary+=['','## Verification and limits','', 'Run the reusable verifier against `audit.json`. It checks exact target IDs, every original expected paragraph/precondition/step, source locators/hashes, evidence-file identities and unchanged acceptance state, plus negative controls for omissions and false promotion. It does not execute the product or prove semantic completeness.','', '```sh','python3 scripts/testing/verify_core_acceptance_audit.py \\',f'  {str((output/"audit.json").relative_to(ROOT))} --negative-controls','```','']
 (output/'summary.md').write_text('\n'.join(summary)+'\n')
 # The original execution/checklist/source bytes must remain stable throughout generation.
 if not baseline_matches(evidence,baseline):raise ValueError('audit_inputs_changed_during_generation')
 return {'passed':True,'operation':'core_acceptance_coverage_audit','stage':'render','elapsed_seconds':round(time.monotonic()-start,3),'counts':report['counts'],'output':str(output.relative_to(ROOT)),'acceptance_promotions':0}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();started=time.monotonic()
 try:
  e=a.evidence.resolve();o=a.output.resolve();e.relative_to(ROOT/'evidence');o.relative_to(ROOT);
  if not (o.is_relative_to(ROOT/'docs/testing/acceptance-audit') or o.is_relative_to(e)):raise ValueError('output_boundary')
  result=generate(e,o);result['run_id']=e.name;code=0
 except (OSError,ValueError,KeyError,TypeError):result={'passed':False,'operation':'core_acceptance_coverage_audit','stage':'render','error_kind':'audit_contract_or_input_failure','elapsed_seconds':round(time.monotonic()-started,3),'acceptance_promotions':0};code=1
 print(json.dumps(result,indent=2));return code
if __name__=='__main__':raise SystemExit(main())
