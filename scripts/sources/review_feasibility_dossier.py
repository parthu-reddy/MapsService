#!/usr/bin/env python3
"""P01-T017: review dated actual samples and honest geographic/cost gaps.

No raw source reparse, acquisition, build, admission, activation or Java work.
Existing exact-source canaries and measured native receipts retain their scope.
"""
from pathlib import Path
import argparse, datetime as dt, hashlib, io, json, shutil, sys, time, unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests/contract')]
from source_intake import feasibility_findings,admission_errors
from test_source_intake import SourceIntakeTests


def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--dossier',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
 report=dict(status='failed',errors=[],operation='source_feasibility_review',stage='verify',run_id=out.name,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256={},production_ready=False)
 def observe(p,snapshot=False):
  p=p.resolve();n=str(p.relative_to(ROOT))
  with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
  report['inputs_sha256'][n]=h
  if snapshot:
   q=out/'sources'/(n+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
  return h
 try:
  dossier=a.dossier.resolve();dossier.relative_to(ROOT/'evidence');observe(dossier,True);d=json.loads(dossier.read_text());assert d['scenario']=='P01-T017'
  for n in d['evidence_inputs']:observe(ROOT/n,True)
  for n in [str(Path(__file__).relative_to(ROOT)),'tools/source_intake.py','tools/phase0_contracts.py','tests/contract/test_source_intake.py',*[str(p.relative_to(ROOT)) for p in (ROOT/'contracts/schemas').glob('*.json')]]:observe(ROOT/n,True)
  source=json.loads((ROOT/d['source']['manifest']).read_text());assert not source['synthetic'] and not source['production_admitted'];assert observe(ROOT/source['original_object_uri'])==source['sha256']==d['source']['sha256']
  assert source['bytes']==(ROOT/source['original_object_uri']).stat().st_size==1711013503
  receipt=json.loads((ROOT/d['evidence_inputs'][1]).read_text());original=next(f for f in receipt['files'] if f['sha256']==source['sha256']);date=original['pbf_header']['osmosis_replication_timestamp'];assert date==source['source_effective_at']==d['source']['source_effective_at']=='2026-10-18T20:25:06Z'
  assert original['copy_verified'] and original['publisher_match']=='matched_published_md5'
  age=(dt.datetime.fromisoformat(d['as_of_utc'])-dt.datetime.fromisoformat(date.replace('Z','+00:00'))).total_seconds();assert abs(age-d['source']['age_seconds'])<.001 and age>13*86400
  source_blockers=admission_errors(ROOT,source);assert source_blockers and source['authority_gate']==source['permission_gate']==source['technical_quality_gate']=='pending'
  base=ROOT/'evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z';oracle=json.loads((base/'national-multicity-source-oracle.json').read_text());qa=json.loads((base/'national-country-archive-qa.json').read_text());assert oracle['source_sha256']==qa['source_sha256']==source['sha256'];assert qa['status']=='passed_native_archive_semantics' and qa['tiles']==869854 and qa['rejected_display_geometries']==1816
  expected={'metro':('osm:node:3401391999',[77.590082,12.9767936]),'mountain':('osm:node:273658993',[74.8204443,34.0747444]),'coast':('osm:node:3233393892',[80.2807978,13.0800915]),'island':('osm:node:293673885',[92.7390448,11.6645348])}
  assert len(d['samples'])==4 and set(d['sampled_strata'])==set(expected)
  for sample in d['samples']:
   stratum=sample['stratum'];f=sample['source_feature'];identity,position=expected[stratum];assert f['id']==identity and f['location']==position and sample['source_effective_at']==date
   assert f==next(v for v in oracle['features'] if v['id']==identity) and identity in qa['independent_position_oracles']
  findings=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[s['source_feature']['location'] for s in d['samples']],coverage_roles=[],claimed_strata=d['claimed_strata'],sampled_strata=d['sampled_strata']);assert findings==['UNSAMPLED_STRATUM:rural'] and d['deliberately_omitted_strata']==['rural']
  resource=json.loads((base/'resource-observation.json').read_text());build=json.loads((ROOT/'.tools/national/india-basemap/20261028T143938.192467Z/build.json').read_text());cost=d['measured_cost_inputs'];assert build['source_sha256']==source['sha256'] and build['archive_bytes']==resource['basemap_archive_bytes']==cost['basemap_archive_bytes'];assert resource['sealed_cache_bytes']==cost['sealed_cache_bytes'];assert cost['raw_plus_archive_plus_cache_bytes']==source['bytes']+cost['basemap_archive_bytes']+cost['sealed_cache_bytes'];assert build['memory_peak_bytes']==cost['cgroup_build_peak_bytes'] and build['elapsed_seconds']==cost['split_final_stage_elapsed_seconds'];assert len(cost['unknowns'])>=6 and resource['unmeasured_full_stack_operands']==12
  decision=d['decision'];assert not any(decision[k] for k in ['national_complete','currentness_accepted','source_admitted','production_ready']);assert d['currentness']['freshness']=='not_accepted_as_current' and d['currentness']['latest_publisher_status']=='not_checked_or_claimed_in_this_run'
  SourceIntakeTests.evidence_root=out/'test-observations';suite=unittest.TestSuite([SourceIntakeTests('test_17_unsampled_geography_and_unknown_costs_stay_explicit')]);stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(out/'selected-test.log').write_text(stream.getvalue());assert result.wasSuccessful() and result.testsRun==1
  report.update(status='passed',original='P01-T017',source_blockers=source_blockers,negative_findings=findings,actual_samples=d['samples'],source_age_days=age/86400,scope='Complete original dated-source/geographic/cost feasibility comparison only. Actual source/QA observations remain dated and sparse; deliberately omitted rural and uncertain currentness/funding prevent national completeness. No source admission, new national parse/build, Java or production acceptance.',original_assertions={'preconditions:0':'Hash-verified authorised original PBF/manifest/header/receipt, source admission gates pending. Synthetic source-test fixtures labelled and never promoted.','preconditions:1':'Dated actual typed-ID/name/coordinate samples for metro/mountain/coast/island and deliberate rural omission; expected coordinates independently frozen and checked against retained original-source oracle and full archive QA.','preconditions:2':'Actual1.711GB PBF and invoked source-dossier review/source test exist; existing outputs retained, no unavailable mandatory prerequisite or new national build.','steps:0':'Actual original snapshot age and each sparse sample compared with source/QA identities and measured raw/archive/cache/buildmemory/timing; sixunmeasured production cost/HA/scratch operands explicit.','expected:0':'Rural omission detected; all four area/accuracy/feature freshness limitations explicit; snapshot date cannot become current from download/buildtime. Production cost unrated and national_completefalse.'})
 except Exception as e:report['errors'].append(str(e) if isinstance(e,(ValueError,AssertionError)) else type(e).__name__)
 report.update(stage='complete',elapsed_seconds=time.monotonic()-start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),error_kind='none' if report['status']=='passed' else 'source_review_failed');report['artifacts_sha256']={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
