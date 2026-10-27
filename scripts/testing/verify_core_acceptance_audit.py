#!/usr/bin/env python3
"""Validate coverage-audit integrity and omissions; never accept application behavior."""
from pathlib import Path
from collections import Counter
import argparse,copy,datetime as dt,hashlib,json,re,sys,time
ROOT=Path(__file__).resolve().parents[2]

def load(path):return json.loads(path.read_text())
def digest(raw):return hashlib.sha256(raw).hexdigest()
def core_rows(root,tracker):
 cases={c['id']:c for f in tracker['scenario_catalogues'] for c in load(root/'docs/implementation-plan'/f)['cases']};target={};future=[]
 for u in tracker['implementation_units']:
  for n,line in enumerate((root/u['checklist_path']).read_text().splitlines(),1):
   m=re.match(r'^\s*- \[ \] `(P\d{2}-T\d{3}|XC-T\d{3})`',line)
   if not m:continue
   case=cases[m[1]]
   if case['applicability']=='core':
    if m[1] in target:raise ValueError('duplicate_core_checklist_row')
    target[m[1]]={'case':case,'owner':u['id'],'checklist_path':u['checklist_path'],'checklist_line':n}
   else:future.append(m[1])
 return target,future

class Context:
 def __init__(self,root,evidence):
  self.root=root.resolve();self.evidence=evidence.resolve();self.tracker=load(root/'docs/implementation-plan/PLAN-TRACKER.json');self.state=load(root/'execution/STATE.json');self.baseline=load(evidence/'baseline.json');self.decisions=load(evidence/'review-decisions.json');self.tests={r['key']:r for r in load(evidence/'test-source-index.json')};self.target,self.future=core_rows(root,self.tracker);self.cache={};self.observed={};self.publication=load(evidence/'publication-metadata-changes.json') if (evidence/'publication-metadata-changes.json').is_file() else {}
 def path(self,name):
  if not isinstance(name,str) or Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('unsafe_source_reference')
  p=(self.root/name).resolve();p.relative_to(self.root)
  return p
 def sha(self,name):
  p=self.path(name);s=p.stat();key=(str(p),s.st_size,s.st_mtime_ns,s.st_ctime_ns)
  if key not in self.cache:self.cache[key]=digest(p.read_bytes())
  self.observed.setdefault(name,self.cache[key]);return self.cache[key]
 def stable(self):return all(self.sha(n)==h for n,h in list(self.observed.items()))

def verify(report,ctx):
 errors=[]
 def check(condition,code):
  if not condition:errors.append(code)
 rows=report.get('scenarios',[]);byid={r.get('id'):r for r in rows if isinstance(r,dict)}
 check(len(rows)==len(byid)==len(ctx.target) and set(byid)==set(ctx.target),'core_rows_exact_once')
 check(report.get('acceptance_promotions')==0 and report.get('application_tests_executed')==0 and report.get('production_ready') is False,'no_acceptance_promotion')
 check(report.get('publication_metadata_sha256')==(ctx.sha(str((ctx.evidence/'publication-metadata-changes.json').relative_to(ctx.root))) if ctx.publication else None),'publication_metadata_bound')
 check(report.get('audit_decisions_sha256')==ctx.sha(str((ctx.evidence/'review-decisions.json').relative_to(ctx.root))) and report.get('source_index_sha256')==ctx.sha(str((ctx.evidence/'test-source-index.json').relative_to(ctx.root))),'review_inputs_bound')
 check(report.get('counts',{}).get('future_scenarios_excluded')==len(ctx.future),'future_scope_separate')
 counts=Counter();assertcounts=Counter();alltest=set();expected_assertions=0
 for cid,target in ctx.target.items():
  row=byid.get(cid)
  if not row:continue
  case=target['case'];review=ctx.decisions['scenarios'][cid];assertions=row.get('assertions',[]);expected_assertions+=len(case['expected']);counts[review['disposition']]+=1
  check(row.get('accepted') is False and row.get('active_full_scenario_status')=='pending' and all(a.get('fully_accepted') is False and a.get('runtime_reexecuted') is False for a in assertions),'no_acceptance_promotion')
  check(row.get('applicability')=='core' and row.get('owner')==target['owner'],'owner_and_core_scope')
  check(row.get('required_preconditions')==case['preconditions'] and row.get('required_steps')==case['steps'],'all_context_and_steps_preserved')
  check([a.get('required_result') for a in assertions]==case['expected'] and [a.get('id') for a in assertions]==[f'{cid}/A{i:02d}' for i in range(1,len(case['expected'])+1)],'all_required_assertions_preserved')
  check(row.get('scenario_definition_sha256')==digest(json.dumps(case,sort_keys=True,ensure_ascii=False).encode()),'scenario_definition_hash')
  check(row.get('recorded_execution_state')==ctx.state.get('scenarios',{}).get(cid,{}),'historical_scenario_result_scope_preserved')
  check(row.get('checklist_source')=={'path':target['checklist_path'],'line':target['checklist_line']},'checklist_location_current')
  check(row.get('review_disposition')==review['disposition'] and row.get('remaining_gap')==review['remaining_gap'] and bool(row.get('next_action')),'review_and_gap_explicit')
  allowed=set(k for p in review['profiles'] for k in ctx.decisions['profiles'][p]['tests']);mapped=row.get('existing_test_keys',[]);check(set(mapped)==allowed and len(mapped)==len(set(mapped)),'reviewed_test_binding_exact');alltest.update(mapped)
  for a in assertions:
   assertcounts[a.get('assessment')]+=1;check(a.get('remaining_gap')==review['remaining_gap'] and bool(a.get('context_to_complete')),'assertion_gap_and_context_explicit')
   for loc in a.get('source_assertion_locators',[]):
    key=loc.get('test_key');test=ctx.tests.get(key)
    if not test or key not in allowed:errors.append('unreviewed_assertion_locator');continue
    check(loc.get('path')==test['path'] and test['start_line']<=loc.get('start_line',0)<=loc.get('assertion_line',0)<=loc.get('end_line',0)<=test['end_line'],'source_locator_inside_reviewed_test')
    lines=ctx.path(test['path']).read_text().splitlines();chunk='\n'.join(lines[loc['start_line']-1:loc['end_line']]);check(loc.get('excerpt')==chunk and loc.get('excerpt_sha256')==digest(chunk.encode()),'source_locator_exact_bytes')
 refs=report.get('test_references',{});check(set(refs)==alltest,'test_reference_inventory_exact')
 for key,v in refs.items():
  original=ctx.tests.get(key)
  if not original:errors.append('unknown_test_reference');continue
  check(all(v.get(k)==original.get(k) for k in ['path','name','start_line','end_line','source_sha256','body_sha256','parser','subtests']),'exact_source_method_reference')
  check(ctx.sha(v['path'])==v['source_sha256'],'mapped_test_source_hash_current')
  raw=ctx.path(v['path']).read_text() if v.get('parser')=='reviewed_check_program' else '\n'.join(ctx.path(v['path']).read_text().splitlines()[v['start_line']-1:v['end_line']]);check(digest(raw.encode())==v['body_sha256'],'mapped_test_body_hash')
  check(v.get('test_execution_claimed') is False,'no_test_execution_inferred')
  for p in v.get('supporting_run_reports',[]):
   check(ctx.sha(p['path'])==p['sha256'],'supporting_run_metadata_hash')
   check(p.get('full_report_closure_revalidated') is False and p.get('reuse_authorized') is False,'supporting_metadata_not_full_reuse')
   d=load(ctx.path(p['path']));inp=d.get('inputs_sha256',d.get('input_sha256',{}))
   if p.get('exact_test_file_digest_in_report'):check(isinstance(inp,dict) and v['source_sha256'] in inp.values(),'recorded_test_file_digest_exists')
   if p.get('mapped_method_or_subcase_observed'):
    text=json.dumps(d.get('cases_passed',d.get('cases',d.get('methods',[]))));check(v['name'] in text or any(len(x)>8 and x in text for x in v.get('subtests',[])),'recorded_method_or_subcase_exists')
 for name,v in report.get('canonical_proof_references',{}).items():
  check(name==v.get('path') and ctx.sha(name)==v['sha256'],'canonical_metadata_hash_current');check(v.get('scope_is_full_scenario_acceptance') is False,'canonical_scope_not_promoted')
 check(report.get('counts',{}).get('core_scenarios')==len(ctx.target) and report['counts'].get('required_result_paragraphs')==expected_assertions,'audit_counts_exact')
 check(report.get('counts',{}).get('dispositions')==dict(sorted(counts.items())) and report['counts'].get('assertion_assessments')==dict(sorted(assertcounts.items())),'audit_summary_matches_rows')
 check(len(report.get('next_nine_scenario_reviews',[]))==len(set(report.get('next_nine_scenario_reviews',[])))==9 and set(report.get('next_nine_scenario_reviews',[]))<=set(ctx.target),'bounded_next_batch')
 conditional=set(ctx.tracker.get('identity_gateway_reuse',{}).get('scenario_dispositions',{}));check(not(conditional&set(byid)),'conditional_oidc_not_mandatory')
 # Only the audit publication's own supporting prose may change; acceptance input bytes cannot.
 allowed_metadata={'PROGRESS.md','docs/development/COMMON-PITFALLS.md','phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/checklist.md','phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/implementation.md'}
 for name,h in ctx.baseline['inputs_sha256'].items():
  if ctx.sha(name)==h:continue
  change=ctx.publication.get(name,{})
  check(name in allowed_metadata and change.get('before_sha256')==h and change.get('after_sha256')==ctx.sha(name),'original_audit_inputs_preserved')
  old=ctx.evidence/'before'/(name+'.snapshot');check(old.is_file() and digest(old.read_bytes())==h,'original_metadata_snapshot_preserved')
  before_lines=iter(ctx.path(name).read_text().splitlines());check(all(any(current==oldline for current in before_lines) for oldline in old.read_text().splitlines()),'publication_keeps_original_document_lines')
  if name.endswith('/checklist.md'):
   before=re.findall(r'^\s*- \[[ xX]\].*$',old.read_text(),re.M);after=re.findall(r'^\s*- \[[ xX]\].*$',ctx.path(name).read_text(),re.M);check(before==after,'original_checkbox_history_preserved')
 check(report.get('java_test_sources',[])==ctx.decisions.get('java_test_sources',[]),'java_candidate_inventory_exact')
 reuse=ctx.tracker['confirmed_user_decisions']['identity_gateway_reuse'];external_roots=[Path(reuse[k]).resolve() for k in ['identity_service_path','api_gateway_path']]
 for ext in report.get('java_test_sources',[]):
  path=Path(ext['path']).resolve();allowed=path.suffix=='.java' and any(path.is_relative_to(root) for root in external_roots);check(allowed,'java_source_boundary')
  if allowed:check(digest(path.read_bytes())==ext['sha256'],'java_source_candidate_unchanged')
 check(ctx.stable(),'audit_sources_stable_during_validation')
 return sorted(set(errors))

def negative_controls(report,ctx):
 controls=[]
 def trial(name,expected,mutate):
  value=copy.deepcopy(report);mutate(value);errors=verify(value,ctx);controls.append({'name':name,'expected_rejection':expected,'passed':expected in errors,'observed_rejections':errors})
 trial('omitted_core_scenario','core_rows_exact_once',lambda r:r['scenarios'].pop())
 trial('omitted_required_assertion','all_required_assertions_preserved',lambda r:r['scenarios'][0]['assertions'].pop())
 trial('false_acceptance_promotion','no_acceptance_promotion',lambda r:r['scenarios'][0].update(accepted=True))
 trial('altered_required_step','all_context_and_steps_preserved',lambda r:r['scenarios'][0].update(required_steps=['Changed step']))
 def source_tamper(r):next(iter(r['test_references'].values()))['source_sha256']='0'*64
 trial('stale_test_source_identity','mapped_test_source_hash_current',source_tamper)
 def extra_future(r):
  row=copy.deepcopy(r['scenarios'][0]);row.update(id=ctx.future[0],applicability='future_extension');r['scenarios'].append(row)
 trial('future_scope_mixed_into_core','core_rows_exact_once',extra_future)
 return controls

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('audit',type=Path);p.add_argument('--negative-controls',action='store_true');p.add_argument('--output',type=Path);a=p.parse_args();clock=time.monotonic();run_id=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
 try:
  path=a.audit.resolve();path.relative_to(ROOT);report=load(path);e=(ROOT/report['source_evidence_directory']).resolve();e.relative_to(ROOT/'evidence');ctx=Context(ROOT,e);errors=verify(report,ctx);controls=negative_controls(report,ctx) if a.negative_controls and not errors else [];errors+=['negative_control_failed'] if any(not c['passed'] for c in controls) else []
  result={'passed':not errors,'operation':'core_acceptance_coverage_audit','stage':'verify','run_id':run_id,'elapsed_seconds':round(time.monotonic()-clock,3),'errors':errors,'negative_controls':controls,'core_rows':len(ctx.target),'required_result_paragraphs':sum(len(x['case']['expected']) for x in ctx.target.values()),'acceptance_promotions':0,'application_tests_executed':0,'scope':'Audit artifact/source/evidence identity only; no product acceptance or semantic-completeness claim.'};code=int(bool(errors))
 except (OSError,ValueError,KeyError,TypeError):result={'passed':False,'operation':'core_acceptance_coverage_audit','stage':'verify','run_id':run_id,'error_kind':'audit_contract_or_input_failure','elapsed_seconds':round(time.monotonic()-clock,3),'acceptance_promotions':0};code=1
 if a.output:
  output=a.output.resolve();output.relative_to(ROOT/'evidence');output.parent.mkdir(parents=True,exist_ok=True)
  with output.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2));return code
if __name__=='__main__':raise SystemExit(main())
