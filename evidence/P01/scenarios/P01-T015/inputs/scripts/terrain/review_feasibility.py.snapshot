#!/usr/bin/env python3
"""Verify P01-T015 negative feasibility without admitting or activating a DEM.

Reuses exact source-intake and actual raster receipts, then checks the existing
Go raster/HTTP and browser capability-parser boundaries. No browser replay,
provider mutation, Java operation, download or source-admission change.
"""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, shutil, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/testing'),str(ROOT/'scripts/implementation')]
from owned_process import run,install_cancellation
from go_closure import project_inputs
from review_maps_core import audit_manifest
from audit_prerequisites import ObservedFiles


def main():
 install_cancellation();ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--review',type=Path,required=True);ap.add_argument('--source-tests',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);start=time.monotonic();files=ObservedFiles(ROOT)
 report=dict(status='failed',operation='dem_feasibility_review',stage='verify',run_id=out.name,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),errors=[],commands=[],inputs_sha256={},production_ready=False,source_admitted=False)
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly -p=2')
 go=ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'
 def observe(p):
  p=p.resolve();n=str(p.relative_to(ROOT));report['inputs_sha256'][n]=files.sha(n)
  q=out/'sources'/(n+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
 def call(stage,argv):
  tick=time.monotonic();r=run(list(map(str,argv)),cwd=ROOT,env=env,timeout=90,grace=2);(out/(stage+'.stdout')).write_text(r.stdout);(out/(stage+'.stderr')).write_text(r.stderr);report['commands'].append(dict(operation='dem_feasibility_review',stage=stage,run_id=out.name,argv=list(map(str,argv)),exit_code=r.returncode,elapsed_seconds=time.monotonic()-tick,error_kind='none' if not r.returncode else 'assertion_failed'))
  if r.returncode:raise ValueError('verification_failed:'+stage)
  return r.stdout
 try:
  observe(Path(__file__));observe(ROOT/'scripts/dev/owned_process.py');observe(ROOT/'go.mod');observe(ROOT/'go.sum');observe(go)
  for p in project_inputs(ROOT,go,env,['./internal/terrain'],report):observe(p)
  for n in ['tests/map/terrain.test.mjs','apps/web/src/map/terrain.ts','apps/web/src/map/release.ts','scripts/testing/audit_prerequisites.py','scripts/implementation/review_maps_core.py']:observe(ROOT/n)
  review=a.review.resolve();review.relative_to(ROOT/'evidence');observe(review);d=json.loads(review.read_text());assert d['scenario']=='P01-T015' and not d['decision']['source_admitted'] and not d['decision']['terrain_candidate_available']
  candidate=d['actual_candidate'];assert files.sha(candidate['original'])==candidate['sha256'];report['inputs_sha256'][candidate['original']]=candidate['sha256']
  previous=ROOT/'evidence/acceptance/next18/20261030T040914.109098Z/dem-source-review/review.json';observe(previous);old=json.loads(previous.read_text())
  for n,h in old['inspected_existing_evidence_sha256'].items():assert files.sha(n)==h;report['inputs_sha256'][n]=h
  primary=review.parent/'current-primary/receipt.json';observe(primary)
  for doc in json.loads(primary.read_text())['documents']:assert files.sha(doc['path'])==doc['sha256'];report['inputs_sha256'][doc['path']]=doc['sha256']
  src=a.source_tests.resolve();src.relative_to(ROOT/'evidence');manifest=json.loads(src.read_text());assert not audit_manifest(files,manifest);assert manifest['status']=='passed';observe(src)
  report['inputs_sha256'].update(manifest['inputs_sha256'])
  observations=json.loads((src.parent/'observations.json').read_text());assert observations['passed'] and observations['tests_executed']==18 and observations['production_source_admissions']==0
  detail=src.parent/'scenarios/P01-T015/observations.json';observe(detail);negative=json.loads(detail.read_text())['details'];assert len(negative['missing_each_required_field'])==7 and len(negative['palette_only_findings'])==7
  for n in ['encoding','coverage','resolution','derivative_rights','source_cost']:assert d['review'][n]
  assert d['review']['coverage']['voids']['source_nodata_tag']=='not_declared';assert d['review']['source_cost']['combined_original_and_f32_bytes']==41962096+51840000
  native=call('terrain-race',[go,'test','-race','-count=1','-json','./internal/terrain']);events=[json.loads(l) for l in native.splitlines() if l.startswith('{')];passed=[e['Test'] for e in events if e.get('Action')=='pass' and 'Test' in e];assert all(n in passed for n in d['fixtures']['raster_oracles']+d['fixtures']['http_oracles']);assert not any(e.get('Action')=='fail' for e in events)
  model=call('terrain-model',['node','--test','--test-concurrency=1','tests/map/terrain.test.mjs']);assert 'pass 5' in model and 'fail 0' in model
  assert not files.stable_errors()
  report.update(status='passed',scope='Full original P01-T015 negative feasibility review: actual candidate encoding/footprint/resolution/conditional derivative use/cost reviewed; documented owned void/uncovered fixtures and seven missing-field/palette refusals; actual Go source/HTTP fences and TypeScript parser verified. DEM admission, surveyed accuracy, terrain-present variants and production remain open.',original='P01-T015',source_test_methods=18,go_passed_cases=passed,model_methods=5,original_assertions={'preconditions:0':'Retained exact original/terms/receipts; synthetic fixtures explicitly owned and never admitted.','preconditions:1':'Owned2x2Float32 grid specifies reference datum, no-data sentinel, valid zero and uncovered point; original raster/HTTP oracles check all.','preconditions:2':'Actual retained Copernicus TIFF and original Go/TypeScript/source commands exist; no invented source or tool.','steps:0':'Review dossier covers encoding, exact sample-centre bounds, native spacing/datum/model/epoch limitations, conditional derivative rights/notices and actual bounded conversion/storage costs.','expected:0':'Seven absent-field refusals, palette-only rejection, void/uncovered/admission HTTP503 without partialPNG, and client capability rejection all pass. Actual candidate stays unadmitted/unavailable.'})
 except Exception as e:report['errors'].append(str(e) if isinstance(e,(ValueError,AssertionError)) else type(e).__name__)
 report.update(stage='complete',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),elapsed_seconds=time.monotonic()-start,error_kind='none' if report['status']=='passed' else 'feasibility_verification_failed');report['artifacts_sha256']={str(p.relative_to(out)):files.sha(str(p.relative_to(ROOT))) for p in out.rglob('*') if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
