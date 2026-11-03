#!/usr/bin/env python3
"""Build per-procedure current proof closures for the declared nine Maps targets."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--batch',type=Path,required=True);ap.add_argument('--registry',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);plan=json.loads(a.batch.read_text());registry=json.loads(a.registry.read_text());start=time.monotonic();accepted={};errors=[]
 def read_report(name):
  path=(ROOT/name).resolve();path.relative_to(ROOT/'evidence')
  if name in accepted:return accepted[name]
  data=json.loads(path.read_text());assert not data.get('errors') and (data.get('status')=='passed' or str(data.get('outcome','')).startswith('passed_')),name
  inputs={};artifacts={name:sha(path)};moves=[]
  for n,h in data['inputs_sha256'].items():
   source=ROOT/n
   if sha(source)!=h:
    assert name in registry['external_test_identities'] and n=='internal/roads/performance_native_integration_test.go',('unexpected_drift',name,n)
    replacement=ROOT/registry['canary_external_test_snapshot'];assert sha(replacement)==h
    identity_path=registry['external_test_identities'][name];identity=json.loads((ROOT/identity_path).read_text());expected=data['binary_sha256'] if isinstance(data['binary_sha256'],str) else data['binary_sha256']['routing.test'];assert identity['status']=='passed' and identity['current_sha256']==identity['executed_sha256']==expected;artifacts[identity_path]=sha(ROOT/identity_path)
    for q,want in identity['artifacts_sha256'].items():item=(ROOT/identity_path).parent/q;assert sha(item)==want;artifacts[str(item.relative_to(ROOT))]=want
    inputs[str(replacement.relative_to(ROOT))]=h;inputs[n]=sha(source);moves.append(dict(path=n,historical_sha256=h,snapshot=str(replacement.relative_to(ROOT)),current_binary_identity=identity_path))
   else:inputs[n]=h
  rows=data.get('artifacts')
  if rows is None:rows=[dict(path=str((path.parent/n).relative_to(ROOT)),sha256=h) for n,h in data['artifacts_sha256'].items()]
  for row in rows:assert sha(ROOT/row['path'])==row['sha256'],row['path'];artifacts[row['path']]=row['sha256']
  nested=[data.get('routing_report'),data.get('browser_report'),*data.get('browser_reports',[])]
  for child in nested:
   if not child:continue
   child=child if child.endswith('/report.json') else child+'/report.json';part=read_report(child);inputs.update(part['inputs']);artifacts.update(part['artifacts']);moves.extend(part['moves'])
  stats=data.get('stats');
  if stats:assert stats.get('expected',0)>0 and not any(stats.get(k,0) for k in ['unexpected','skipped','flaky']),name
  result=dict(inputs=inputs,artifacts=artifacts,moves=moves,data=data);accepted[name]=result;return result
 try:
  # Check every original defining dimension against actual retained observations.
  road=read_report(registry['roads']);rroot=Path(registry['roads']).parent/'results'
  load=json.loads((ROOT/rroot/'mixed-actor-pool.json').read_text());tuning=json.loads((ROOT/rroot/'tuning-comparison.json').read_text());fresh=json.loads((ROOT/rroot/'freshness-report.json').read_text())
  assert road['data']['restart_recovery_passed'] and len(road['data']['integration_cases_passed'])>=29
  assert load['clients']==24 and load['revocation_concurrent_clients']==25 and load['actual_private_document_oracle'] and load['revoked_reads_denied']==24
  assert load['pool_max']==4 and load['pool_total']<=4 and load['pool_acquired_final']==0 and load['pool_cancelled_acquires']>=1 and load['dense_vertices']==4097
  assert 3.13e6<load['dense_area_m2']<3.15e6 and load['dense_plan'] and load['product_statement_timeout_ms']==5000 and load['product_lock_timeout_ms']==3000
  assert tuning['before']==tuning['after'] and len(tuning['before']['independent_match'])==2 and all(tuning['before']['independent_authority'].values()) and tuning['before']['independent_geo']['covers_center']
  assert fresh['real_job_success']['status']=='succeeded' and fresh['failed_attempt']['status']=='failed' and fresh['after']['last_success_at']==fresh['before']['last_success_at'] and fresh['after']['latest_attempt_status']=='failed' and fresh['recent_acquisition']['source_age_state']=='stale'
  times=[fresh['clocks'][k] for k in ['source_effective_at','source_publication_at','acquired_at','activated_at']];assert len(set(times))==4
  freshness=read_report(registry['freshness']);assert any(any(str(v).endswith('/freshness.config.ts') for v in c['argv']) for c in freshness['data']['commands'])
  terrain=read_report(registry['terrain']);assert terrain['data']['stats']['expected']==2
  pixel_files=list((ROOT/Path(registry['terrain']).parent).rglob('dem-independent-pixels.json'));assert len(pixel_files)==1;pixels=json.loads(pixel_files[0].read_text());assert sum(p['pixels'] for p in pixels['observations'])==131072 and all(p['maximum_error_m']<=.050001 for p in pixels['observations']) and pixels['void_status']==503 and pixels['overzoom_status']==404
  client=read_report(registry['client']);client_packet=json.loads((ROOT/Path(registry['client']).parent/'review.json').read_text());assert not client_packet['old_evidence_decision']['eligible'] and client_packet['current_evidence_decision']['eligible'] and not client_packet['current_evidence_decision']['capacity_rated'];assert client_packet['total_network_body_bytes']>0 and client_packet['decoded_body_bytes']>0
  canary=read_report(registry['canary']);canary_raw=json.loads((ROOT/Path(registry['canary']).parent/'object-proof/canary.json').read_text());assert {r['fault'] for r in canary_raw['observations']}=={'wrong_path','private_field','stale_release'} and all(r['decision']['status']==200 and not r['decision']['eligible'] and r['promotion_vetoed'] for r in canary_raw['observations']);assert canary_raw['compatible_native_rollback_ms']>0 and len(canary_raw['current_user_tables_preserved'])>=50 and set(canary_raw['useful_services'])=={'graph','tiles','search','postal'}
  country=read_report(registry['country']);assert 'CountryHintNeverExpandsProductFootprint' in country['data']['cases_passed'];policy=json.loads((ROOT/Path(registry['country']).parent/'results/policy.json').read_text())['country_product_disagreement'];assert policy['native_country']=='in' and policy['excluded_source_id']=='osm:node:110' and not policy['forward']['features'] and policy['country_query_override_refused'];route=accepted[country['data']['routing_report']];assert len(route['data']['browser_reports'])==2
  for child in route['data']['browser_reports']:assert accepted[child]['data']['stats']['expected']==1
  identities=ROOT/registry['canary_binary_identity'];identity=json.loads(identities.read_text());assert identity['status']=='passed';extra={registry['canary_binary_identity']:sha(identities)}
  for n,h in identity['artifacts_sha256'].items():p=identities.parent/n;assert sha(p)==h;extra[str(p.relative_to(ROOT))]=h
  component_map={'P13-T008':['roads','freshness'],'P14-T009':['roads'],'P14-T010':['roads'],'P14-T011':['roads'],'P14-T012':['client'],'P14-T024':['client'],'P15-T028':['canary'],'XC-T015':['country'],'P12-T007':['terrain']}
  for target in plan['targets']:
   identity=target['scenario_id'];inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),str(a.registry.resolve().relative_to(ROOT)):sha(a.registry)};artifacts={};moves=[]
   for key in component_map[identity]:part=accepted[registry[key]];inputs.update(part['inputs']);artifacts.update(part['artifacts']);moves.extend(part['moves'])
   if identity=='P15-T028':artifacts.update(extra)
   payload=dict(status='passed',errors=[],operation='maps_nine_original_review',stage='criterion_review',run_id=out.name,scenario_id=identity,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],exact_external_test_reuse=moves,scope=target['implementation_scope'],production_ready=False)
   write(out/(identity+'.json'),payload)
  write(out/'report.json',dict(status='passed',errors=[],scenario_ids=[t['scenario_id'] for t in plan['targets']],accepted_reports=list(accepted),duration_seconds=time.monotonic()-start,production_ready=False))
 except (OSError,ValueError,AssertionError,KeyError,TypeError) as e:
  import traceback; (out/"failure.txt").write_text(traceback.format_exc()); errors.append(str(e) or type(e).__name__);write(out/'report.json',dict(status='failed',errors=errors,accepted_reports=list(accepted),production_ready=False))
 print(json.dumps(dict(status='failed' if errors else 'passed',evidence=str((out/'report.json').relative_to(ROOT)),errors=errors)));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
