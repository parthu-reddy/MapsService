#!/usr/bin/env python3
"""Freeze a bounded complete-neighbour sample from the selected postal original.

The full existing verified range index supplies ALL bbox-contact candidates for
10 targets. Only these targets can claim complete adjacency; surrounding rows
are context, not complete national coverage. No source repair or simplification.
"""
from pathlib import Path
import argparse,csv,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/sources')]
from postal_pair_oracles import compare,sha,require,Refusal
from shapely.geometry import shape


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.absolute();require(out==out.resolve()and out.is_relative_to(ROOT/'evidence')and not out.exists(),'UNSAFE_OUTPUT');out.mkdir(parents=True);at=time.monotonic()
 parent=ROOT/'evidence/acceptance/source-reference-math/20261103T005959.348378Z/postal-first/report.json';old=json.loads(parent.read_text())
 decision=ROOT/'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/postal-source-validity-decision-2026-11-03.json';accepted=json.loads(decision.read_text());require(accepted['source_validity_accepted']and accepted['followup_closed'],'DECISION_REQUIRED')
 indexpath=ROOT/old['source']['index'];require(sha(indexpath)==old['source']['index_sha256'],'INDEX_CHANGED');index=json.loads(indexpath.read_text());source=ROOT/old['source']['source']['path'];require(sha(source)==accepted['source_sha256']==index['source_sha256'],'SOURCE_CHANGED')
 targets=sorted({c[k]for c in old['pairs']for k in ['left','right']});by={r['postal_code']:r for r in index['rows']}
 touches=lambda a,b:a[0]<=b[2]and a[2]>=b[0]and a[1]<=b[3]and a[3]>=b[1]
 selected=[r for r in index['rows']if any(touches(r['bounds'],by[c]['bounds'])for c in targets)]
 require(len(selected)<=128 and sum(r['vertices']for r in selected)<=20000,'SAMPLE_BUDGET')
 features={};receipts={}
 with source.open('rb')as stream:
  for row in selected:
   stream.seek(row['offset']);raw=stream.read(row['bytes']);require(hashlib.sha256(raw).hexdigest()==row['feature_sha256'],'FEATURE_CHANGED');features[row['postal_code']]=json.loads(raw);receipts[row['postal_code']]=row
 geometries={c:shape(f['geometry'])for c,f in features.items()};neighbors={c:[]for c in targets};checks={};checked=set()
 for target in targets:
  for code in sorted(features):
   if code==target or not touches(by[target]['bounds'],by[code]['bounds']):continue
   key=tuple(sorted([target,code]))
   if key not in checks:
    # Existing oracles remain reusable for exact repeated source pairs. New
    # pairs need their own independent decimal and WGS84 reference checks.
    prior=next((c for c in old['pairs']if tuple(sorted([c['left'],c['right']]))==key),None)
    if prior is not None:result=dict(prior,reference_reused=True)
    else:result=compare(features[key[0]]['geometry'],features[key[1]]['geometry'])
    checks[key]=result
   result=checks[key]
   require(result['relation']not in ['OVERLAP_DEFECT','CONTAINS','WITHIN','IDENTICAL','INVALID_GEOMETRY'],'TARGET_QUALITY_DEFECT')
   if result['relation']in ['EDGE_NEIGHBOUR','POINT_CONTACT']:
    neighbors[target].append(dict(postal_code=code,relation=result['relation'],shared_border_m=result['shared_boundary_m']))
   require(time.monotonic()-at<=180,'REFERENCE_TIME_BUDGET')
 # Directory stays its distinct role; never infer office status/coordinates.
 selection=json.loads((ROOT/'config/data-source-selection.json').read_text());entry=next(x for x in selection['sources']if x['id']=='postal-office-directory')['files'][0];directory=ROOT/entry['path'];require(sha(directory)==entry['sha256'],'DIRECTORY_CHANGED');offices={c:[]for c in features};directory_only=None
 with directory.open(newline='')as stream:
  for number,row in enumerate(csv.DictReader(stream),1):
   code=row['pincode'].strip()
   if code in offices:offices[code].append(dict(source_office_id=str(number),postal_code=code,name=row['officename'],status='unknown'))
   elif directory_only is None and code=='500001':directory_only=dict(postal_code=code,source_office_id=str(number),name=row['officename'],status='unknown')
 require(directory_only is not None and all(offices[c]for c in targets),'DIRECTORY_REFERENCE_REQUIRED')
 coverage=dict(scope='bounded_full_neighbor_sample',source_sha256=accepted['source_sha256'],complete_targets=targets,context_codes=sorted(set(features)-set(targets)),country_coverage_complete=False)
 (out/'coverage.json').write_text(json.dumps(coverage,sort_keys=True)+'\n');coverage_sha=sha(out/'coverage.json')
 acceptance=dict(release_id='70303000-0000-4000-8000-000000000001',decision_sha256=sha(decision),boundary_sha256=accepted['source_sha256'],directory_sha256=entry['sha256'],coverage_sha256=coverage_sha)
 payload=dict(scope='bounded_actual_source_neighbor_acceptance',acceptance=acceptance,decision_path=str(decision.relative_to(ROOT)),source_sha256=accepted['source_sha256'],target_codes=targets,features=[dict(postal_code=c,feature=f,receipt=receipts[c],offices=offices[c])for c,f in sorted(features.items())],expected_neighbors=neighbors,pairs=old['pairs'],directory_only=directory_only,coverage=coverage,
 pair_checks=[dict(v,left=k[0],right=k[1])for k,v in checks.items()],input_sha256={str(p.relative_to(ROOT)):sha(p)for p in [Path(__file__).resolve(),parent,decision,indexpath,source,directory,ROOT/'scripts/sources/postal_pair_oracles.py']})
 (out/'india.json').write_text(json.dumps(payload,indent=2)+'\n');(out/'acceptance.json').write_text(json.dumps(acceptance,indent=2)+'\n')
 report=dict(status='passed',operation='postal_india_sample_references',stage='complete',run_id=out.name,elapsed_seconds=time.monotonic()-at,complete_targets=len(targets),context_and_target_features=len(features),vertices=sum(r['vertices']for r in selected),independently_reviewed_pairs=len(checks),directed_neighbor_observations=sum(map(len,neighbors.values())),country_coverage_complete=False,source_validity_followup_reopened=False,inputs_sha256=payload['input_sha256'],artifacts_sha256={p.name:sha(p)for p in out.iterdir()if p.is_file()})
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ['inputs_sha256','artifacts_sha256']}))
if __name__=='__main__':
 try:main()
 except Exception as error:
  report=dict(status='failed',operation='postal_india_sample_references',stage='prepare',run_id='bounded-reference',error_kind=str(error)if isinstance(error,Refusal)else'REFERENCE_UNAVAILABLE')
  if '--output'in sys.argv:
   path=Path(sys.argv[sys.argv.index('--output')+1]).absolute()
   if path.is_relative_to(ROOT/'evidence')and path==path.resolve()and path.is_dir():(path/'report.json').write_text(json.dumps(report,indent=2)+'\n')
  print(json.dumps(report));raise SystemExit(1)
